"""Keep snapshots in the project's bucket, and bring one back.

    python -m sazips.store keep data/snapshots/2026-11-30      store a snapshot under the day it was pulled
    python -m sazips.store fetch 2026-11-30 data/snapshots     bring that day's snapshot back, into data/snapshots/2026-11-30
    python -m sazips.store has 2026-11-30                      say whether the bucket holds that day (default: today)

The bucket is `sazips-snapshots`, object storage in the project's Cloudflare account, reached through the S3 interface
it offers. It holds one folder a day:

    <day>/snapshot.json            which pull the day holds: the checksum of its manifest. Created once, never replaced
    <day>/<pull>/manifest.json     that pull's manifest, as the pull wrote it
    <day>/<pull>/<table>           every table of that pull

`<pull>` is the first 16 characters of the checksum of the pull's manifest, so the folder a pull is sent to is its own
and nobody else's: a manifest fixes every table's checksum, and a table that does not match it is not sent. Two pulls
of one day can be sent at once and neither touches the other's tables.

A stored snapshot is never changed. Which pull is the day's is settled by one write: `snapshot.json` is created only
if the day has none, and the bucket's host lets at most one such write succeed. A pull that loses is refused, and what
it sent is read by nobody. Each object is read back after it is sent and must come back as it went. `snapshot.json`
goes up last, so the bucket holds a day only once every table is there, which is the rule a pull keeps on disk.
`fetch` checks the manifest against `snapshot.json` and each table against the manifest as it arrives, and writes the
manifest last.

`snapshot` is what the job calls (`python -m sazips.job <folder> --bucket`): the day's snapshot, fetched if the bucket
holds it, and pulled and kept if it does not. So the city is asked at most once a day, and everything built from a day
is built from the same pull. Only today's can be pulled: the city's files are read as they stand now.

The key comes from the environment and is never printed: CLOUDFLARE_ACCOUNT_ID, R2_ACCESS_KEY_ID and
R2_SECRET_ACCESS_KEY. The standard library only.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import hmac
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path, PurePosixPath

from . import pull
from .snapshot import Snapshot, SnapshotError

BUCKET = "sazips-snapshots"
HOST = "{account}.r2.cloudflarestorage.com"
REGION, SERVICE = "auto", "s3"      # the host takes "auto" for the region
ENVIRONMENT = ("CLOUDFLARE_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY")
USER_AGENT = "sa-zips-store/1 (+https://sazips.com)"
KINDS = {".csv": "text/csv", ".json": "application/json"}
COMMIT = "snapshot.json"    # in a day's folder: which pull the day holds


class StoreError(Exception):
    """The bucket cannot be used, or what it holds is not what was stored."""


class NotStored(StoreError):
    """The bucket holds no snapshot for the day asked for."""


def encoded(text: str, keep: str = "") -> str:
    return urllib.parse.quote(text, safe=keep + "-_.~")


def authorization(method: str, host: str, path: str, query: dict, headers: dict, payload: str, stamp: str,
                  key: str, secret: str, region: str = REGION, service: str = SERVICE) -> str:
    """The `Authorization` header for one request, by AWS Signature Version 4, which the bucket's S3 interface asks for.

    `headers` are the ones signed beside the host, `payload` is the SHA-256 of the body as hex, and `stamp` is the
    time as `20261130T143000Z`. The secret is used to sign and is in nothing this returns.
    """
    signed = {name.lower(): " ".join(str(value).split()) for name, value in {"host": host, **headers}.items()}
    names = ";".join(sorted(signed))
    request = "\n".join([
        method, encoded(path, "/"), "&".join(f"{encoded(name)}={encoded(str(value))}" for name, value in sorted(query.items())),
        "".join(f"{name}:{signed[name]}\n" for name in sorted(signed)), names, payload])
    scope = f"{stamp[:8]}/{region}/{service}/aws4_request"
    to_sign = "\n".join(["AWS4-HMAC-SHA256", stamp, scope, hashlib.sha256(request.encode()).hexdigest()])
    signing = ("AWS4" + secret).encode()
    for part in (stamp[:8], region, service, "aws4_request"):
        signing = hmac.new(signing, part.encode(), hashlib.sha256).digest()
    signature = hmac.new(signing, to_sign.encode(), hashlib.sha256).hexdigest()
    return f"AWS4-HMAC-SHA256 Credential={key}/{scope},SignedHeaders={names},Signature={signature}"


def refusal(error: urllib.error.HTTPError) -> str:
    """Why the bucket refused, in its own words: the code and message of its reply, and nothing else from it."""
    try:
        body = error.read().decode("utf-8", "replace")
    except Exception:   # noqa: BLE001: the reply's body is a courtesy; the status is enough
        body = ""
    said = [found.group(1) for tag in ("Code", "Message") if (found := re.search(f"<{tag}>([^<]*)</{tag}>", body))]
    return f"HTTP {error.code}" + (f", {': '.join(said)}" if said else "")


class Bucket:
    """The project's bucket. `get` gives an object's bytes, or None when the bucket holds no such object."""

    def __init__(self, name: str, account: str, key: str, secret: str, tries: int = 3, pause: float = 5.0,
                 timeout: float = 120.0, sleep=time.sleep, open=urllib.request.urlopen, now=None):
        self.name, self.host, self.key, self.secret = name, HOST.format(account=account), key, secret
        self.tries, self.pause, self.timeout, self.sleep, self.open = tries, pause, timeout, sleep, open
        self.now = now or (lambda: datetime.datetime.now(datetime.timezone.utc))

    @classmethod
    def from_environment(cls, name: str = BUCKET, environment=None, **options) -> "Bucket":
        environment = os.environ if environment is None else environment
        missing = [variable for variable in ENVIRONMENT if not environment.get(variable)]
        if missing:
            raise StoreError(f"the bucket's key is not set: {', '.join(missing)} must be in the environment. "
                             "In a GitHub job they come from the repository's secrets.")
        account, key, secret = (environment[variable].strip() for variable in ENVIRONMENT)
        return cls(name, account, key, secret, **options)

    def send(self, method: str, key: str, data: bytes = b"", new: bool = False) -> bytes | None:
        """One request. None from a GET of an object the bucket does not hold, and from a PUT that may only create
        (`new`) when the object is already there."""
        path = f"/{self.name}/{key}"
        digest = hashlib.sha256(data).hexdigest()
        failure = None
        for attempt in range(self.tries):
            stamp = self.now().strftime("%Y%m%dT%H%M%SZ")
            signed = {"x-amz-content-sha256": digest, "x-amz-date": stamp}
            if new:     # the host commits this write only if the bucket holds no such object, and lets one writer win
                signed["if-none-match"] = "*"
            headers = {**signed, "User-Agent": USER_AGENT,
                       "Authorization": authorization(method, self.host, path, {}, signed, digest, stamp, self.key, self.secret)}
            if method == "PUT":
                headers["Content-Type"] = KINDS.get(PurePosixPath(key).suffix, "application/octet-stream")
            request = urllib.request.Request(f"https://{self.host}{encoded(path, '/')}", method=method, headers=headers,
                                             data=data if method == "PUT" else None)
            try:
                with self.open(request, timeout=self.timeout) as response:
                    return response.read()
            except urllib.error.HTTPError as error:
                why = refusal(error)
                if error.code == 404 and method == "GET" and "NoSuchBucket" not in why:
                    return None     # the bucket is there and holds no such object
                if error.code == 412 and new:
                    return None     # the object is already there, and it was left as it is
                if error.code < 500 and error.code not in (408, 429):   # refused: asking again changes nothing
                    raise StoreError(f"the bucket refused to {method} {key} ({why}). If the key was refused, check "
                                     f"the three values it is made of: {', '.join(ENVIRONMENT)}.") from None
                failure = f"HTTP {error.code}"
            except OSError as error:
                failure = error
            if attempt < self.tries - 1:
                self.sleep(self.pause)
        raise StoreError(f"the bucket did not answer after {self.tries} tries to {method} {key}: {failure}")

    def get(self, key: str) -> bytes | None:
        return self.send("GET", key)

    def put(self, key: str, data: bytes, new: bool = False) -> bool:
        """Send an object. With `new`, only if the bucket holds none by that name: False when it does, and nothing is changed."""
        return self.send("PUT", key, data, new) is not None


def a_day(text: str) -> str:
    """The day a snapshot is filed under, checked: it names a folder in the bucket and on disk."""
    try:
        text = text.strip()     # a day typed into a form can carry a space
        if len(text) != 10:
            raise ValueError
        return datetime.date.fromisoformat(text).isoformat()
    except (AttributeError, TypeError, ValueError):
        raise StoreError(f"{text!r} is not a day: a snapshot is filed under the day it was pulled, as YYYY-MM-DD") from None


def has(bucket, day: str) -> bool:
    """Whether the bucket holds a snapshot for the day: a pull has been settled as the day's."""
    return bucket.get(f"{a_day(day)}/{COMMIT}") is not None


def commit(day: str, manifest: bytes, tables: dict) -> bytes:
    """What `snapshot.json` says: the day, and the checksum of the manifest of the pull the day holds. The same pull
    always gives the same bytes, so two of them can be told apart by comparing."""
    return (json.dumps({"pulled": day, "manifest": hashlib.sha256(manifest).hexdigest(), "tables": len(tables),
                        "bytes": sum(was["bytes"] for was in tables.values())}, sort_keys=True, indent=1) + "\n").encode()


def place(day: str, manifest_sha: str) -> str:
    """The folder a pull is sent to: under its day, named for its manifest's checksum."""
    return f"{day}/{manifest_sha[:16]}"


def sent(bucket, key: str, data: bytes, day: str) -> None:
    """Send an object and read it back: it must come back as it went."""
    bucket.put(key, data)
    if bucket.get(key) != data:
        raise StoreError(f"{key} did not come back from the bucket as it was sent. The day was not settled, so the bucket holds no snapshot for {day}. Run again.")


def keep(bucket, folder, say=print) -> bool:
    """Store a snapshot under the day it was pulled. False when the bucket already held it.

    Only a whole snapshot is stored, as it was pulled: it is read through `Snapshot.load`, which checks every table.
    Raises StoreError when the bucket holds another pull for the day, whether it was there before or was settled while
    this one was being sent.
    """
    snapshot = Snapshot.load(folder)
    day = a_day(snapshot.pulled)
    manifest = (snapshot.folder / pull.MANIFEST).read_bytes()
    ours = commit(day, manifest, snapshot.tables)
    another = StoreError(f"the bucket already holds another snapshot for {day}, and a stored snapshot is never changed. "
                         f"Build from the stored one: python -m sazips.job <folder> --bucket --day {day}")
    there = bucket.get(f"{day}/{COMMIT}")
    if there is not None:
        if there != ours:
            raise another
        say(f"the bucket already holds the snapshot of {day}: nothing was sent")
        return False
    folder_there = place(day, hashlib.sha256(manifest).hexdigest())
    for name, was in snapshot.tables.items():
        data = (snapshot.folder / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != was["sha256"]:
            raise StoreError(f"{name} changed while the snapshot was being stored. The day was not settled, so the bucket holds no snapshot for {day}. Pull again.")
        sent(bucket, f"{folder_there}/{name}", data, day)
    sent(bucket, f"{folder_there}/{pull.MANIFEST}", manifest, day)
    if not bucket.put(f"{day}/{COMMIT}", ours, new=True):
        # Someone settled the day while this pull was being sent. Its tables are in their own folder and were not touched.
        if bucket.get(f"{day}/{COMMIT}") != ours:
            raise another
        say(f"the bucket already holds the snapshot of {day}: it was settled while this was being sent")
        return False
    say(f"stored the snapshot of {day} in the bucket: {len(snapshot.tables)} tables, {sum(was['bytes'] for was in snapshot.tables.values()):,} bytes")
    return True


def fetch(bucket, day: str, folder, say=print) -> Path:
    """Bring a day's snapshot back into `<folder>/<day>` and return that folder. Raises NotStored if the bucket holds none.

    The manifest is checked against `snapshot.json`, and every table against the manifest as it arrives. The manifest
    is written last.
    """
    day = a_day(day)
    settled = bucket.get(f"{day}/{COMMIT}")
    if settled is None:
        raise NotStored(f"the bucket holds no snapshot for {day}")
    try:
        said = json.loads(settled)
        pulled, manifest_sha = said["pulled"], said["manifest"]
        if not re.fullmatch(r"[0-9a-f]{64}", manifest_sha):
            raise ValueError
    except (ValueError, KeyError, TypeError):
        raise StoreError(f"{day}/{COMMIT} in the bucket cannot be read: it does not name a pull") from None
    if pulled != day:
        raise StoreError(f"{COMMIT} stored under {day} is of a pull dated {pulled}")
    there = place(day, manifest_sha)
    manifest = bucket.get(f"{there}/{pull.MANIFEST}")
    if manifest is None:
        raise StoreError(f"{there}/{pull.MANIFEST} is named by {day}/{COMMIT} and is not in the bucket")
    if hashlib.sha256(manifest).hexdigest() != manifest_sha:
        raise StoreError(f"{there}/{pull.MANIFEST} is not as it was stored: its checksum is not the one in {day}/{COMMIT}")
    try:
        listed = json.loads(manifest)
        if listed["pulled"] != day:
            raise ValueError
        sums = {name: was["sha256"] for name, was in dict(listed["tables"]).items()}
    except (ValueError, KeyError, TypeError):
        raise StoreError(f"the manifest stored for {day} cannot be read as that day's snapshot") from None
    out = Path(folder) / day
    out.mkdir(parents=True, exist_ok=True)
    (out / pull.MANIFEST).unlink(missing_ok=True)   # on disk too, a snapshot has a manifest only once it is whole
    for name, sha in sums.items():
        parts = PurePosixPath(name)
        if parts.is_absolute() or ".." in parts.parts or not parts.parts:
            raise StoreError(f"the manifest stored for {day} names a table outside the snapshot: {name!r}")
        data = bucket.get(f"{there}/{name}")
        if data is None:
            raise StoreError(f"{there}/{name} is in the stored manifest and not in the bucket")
        if hashlib.sha256(data).hexdigest() != sha:
            raise StoreError(f"{there}/{name} is not as it was stored: its checksum is not the manifest's")
        path = out.joinpath(*parts.parts)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    (out / pull.MANIFEST).write_bytes(manifest)
    say(f"fetched the snapshot of {day} from the bucket: {len(sums)} tables. The city was asked nothing")
    return out


def snapshot(bucket, folder, ask, day: str | None = None, say=print) -> Path:
    """The day's snapshot in `<folder>/<day>`: fetched if the bucket holds it, and pulled and kept if it does not.

    `ask` is the city's service (`pull.Service().ask`) or a stand-in. It is asked nothing when the bucket holds the day.
    With no day, today in San Antonio. A day that is not today and not in the bucket cannot be had.
    """
    today = pull.today()
    day = a_day(day or today)
    try:
        return fetch(bucket, day, folder, say)
    except NotStored:
        if day != today:
            raise NotStored(f"the bucket holds no snapshot for {day}, and only today's ({today}) can be pulled: "
                            "the city's files are read as they stand now") from None
    out = pull.pull(folder, ask, day, say)
    keep(bucket, out, say)
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Keep snapshots of the city's files in the project's bucket, and bring one back.")
    parser.add_argument("--bucket", default=BUCKET, help=f"the bucket's name (default: {BUCKET})")
    actions = parser.add_subparsers(dest="action", required=True)
    keeping = actions.add_parser("keep", help="store a snapshot under the day it was pulled")
    keeping.add_argument("folder", help="the snapshot: a dated folder with its manifest")
    fetching = actions.add_parser("fetch", help="bring a day's snapshot back")
    fetching.add_argument("day", help="the day it was pulled, YYYY-MM-DD")
    fetching.add_argument("folder", help="where snapshots are kept; it goes in a folder named for the day")
    asking = actions.add_parser("has", help="say whether the bucket holds a day's snapshot")
    asking.add_argument("day", nargs="?", help="the day, YYYY-MM-DD (default: today in San Antonio)")
    args = parser.parse_args(argv)
    try:
        bucket = Bucket.from_environment(args.bucket)
        if args.action == "keep":
            keep(bucket, args.folder)
        elif args.action == "fetch":
            fetch(bucket, args.day, args.folder)
        else:
            day = a_day(args.day or pull.today())
            print(f"the bucket holds {'a' if has(bucket, day) else 'no'} snapshot for {day}")
    except (StoreError, SnapshotError) as error:
        print(error, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
