"""Keeping snapshots in the project's bucket (sazips/store.py).

No test reaches the bucket or asks the city anything. The bucket here is a shelf in memory, the host is a stand-in
for `urlopen`, and the snapshots are the made-up city's (tests/test_pull.py).
"""

import contextlib
import hashlib
import io
import json
import os
import re
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

from sazips import job, pull, store
from sazips.site import build as site
from sazips.snapshot import Snapshot, SnapshotError
from tests import test_job, test_pull

WORKFLOW = Path(__file__).parent.parent / ".github" / "workflows" / "build-site.yml"
DAY = "2026-11-29"      # the day the made-up city's snapshot is pulled
quiet = lambda line: None


class Shelf:
    """A stand-in for the bucket: what it holds, every object sent to it in order, and every object asked for.

    Like the bucket's host, it lets a write that may only create succeed once. `before` runs just ahead of a write to
    a named object, which is how another writer is put in the middle of this one.
    """

    def __init__(self, held=None):
        self.held, self.sent, self.asked, self.back, self.before = dict(held or {}), [], [], {}, {}

    def get(self, key):
        self.asked.append(key)
        return self.back.get(key, self.held.get(key))

    def put(self, key, data, new=False):
        for name, step in list(self.before.items()):
            if key.endswith(name):
                del self.before[name]
                step()
        if new and key in self.held:
            return False
        self.sent.append(key)
        self.held[key] = data
        return True


def where(snapshot):
    """The folder in the bucket a snapshot is sent to: under its day, named for its manifest's checksum."""
    return f"{snapshot.pulled}/{hashlib.sha256((snapshot.folder / 'manifest.json').read_bytes()).hexdigest()[:16]}"


def another_pull(folder, day=DAY):
    """A second pull dated the same day, after the city added an offense: a different snapshot."""
    later = test_pull.City(test_pull.OFFENSES + test_job.EARLIER[0] + [test_pull.offense("2026-10-30", "78201", "Arson", "PROPERTY", "R99")],
                           test_pull.CALLS + test_job.EARLIER[1])
    return Snapshot.load(pull.pull(folder, later.ask, day, say=quiet))


def city():
    return test_pull.City(test_pull.OFFENSES + test_job.EARLIER[0], test_pull.CALLS + test_job.EARLIER[1])


def never(query):
    raise AssertionError("the city was asked")


def tables(folder):
    folder = Path(folder)
    return {path.relative_to(folder).as_posix(): path.read_bytes() for path in sorted(folder.rglob("*.csv"))}


class TheSignature(unittest.TestCase):
    """Amazon publishes worked examples of Signature Version 4 for S3, with a key made up for them. The bucket's host
    checks a request the same way, so a signer that gets these right signs what the host expects."""

    KEY, SECRET = "AKIAIOSFODNN7EXAMPLE", "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
    HOST, STAMP = "examplebucket.s3.amazonaws.com", "20130524T000000Z"
    EMPTY = hashlib.sha256(b"").hexdigest()

    def sign(self, method, path, query, headers, payload):
        return store.authorization(method, self.HOST, path, query, {**headers, "x-amz-content-sha256": payload, "x-amz-date": self.STAMP},
                                   payload, self.STAMP, self.KEY, self.SECRET, region="us-east-1")

    def test_getting_an_object(self):
        self.assertEqual(self.sign("GET", "/test.txt", {}, {"range": "bytes=0-9"}, self.EMPTY),
                         "AWS4-HMAC-SHA256 Credential=AKIAIOSFODNN7EXAMPLE/20130524/us-east-1/s3/aws4_request,"
                         "SignedHeaders=host;range;x-amz-content-sha256;x-amz-date,"
                         "Signature=f0e8bdb87c964420e857bd35b5d6ed310bd44f0170aba48dd91039c6036bdb41")

    def test_putting_an_object_whose_name_must_be_encoded(self):
        payload = hashlib.sha256(b"Welcome to Amazon S3.").hexdigest()
        signed = self.sign("PUT", "/test$file.text", {}, {"date": "Fri, 24 May 2013 00:00:00 GMT", "x-amz-storage-class": "REDUCED_REDUNDANCY"}, payload)
        self.assertTrue(signed.endswith("Signature=98ad721746da40c64f1a55b78f14c238d841ea1380cd77a1b5971af0ece108bd"), signed)

    def test_a_request_with_a_query(self):
        self.assertTrue(self.sign("GET", "/", {"prefix": "J", "max-keys": "2"}, {}, self.EMPTY)
                        .endswith("Signature=34b48302e7b5fa45bde8084f4b7868a86f0a534bc59db6670ed5711ef69dc6f7"))
        self.assertTrue(self.sign("GET", "/", {"lifecycle": ""}, {}, self.EMPTY)
                        .endswith("Signature=fea454ca298b7da1c68078a5d1bdbfbbe0d65c699e0f91ac7a200a0136783543"))

    def test_the_secret_is_not_in_the_header(self):
        self.assertNotIn(self.SECRET, self.sign("GET", "/test.txt", {}, {}, self.EMPTY))


class Reply:
    def __init__(self, body=b""):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *given):
        return False

    def read(self):
        return self.body


def refused(code, body=b""):
    return urllib.error.HTTPError("https://bucket", code, "refused", {}, io.BytesIO(body))


class Host:
    """A stand-in for `urlopen`: it gives its replies in turn, raising the ones that are errors, and keeps each request."""

    def __init__(self, *replies):
        self.replies, self.requests = list(replies), []

    def __call__(self, request, timeout):
        self.requests.append(request)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return Reply(reply)


def headers(request):
    return {name.lower(): value for name, value in request.header_items()}


class TheBucket(unittest.TestCase):
    SECRET = "a-secret-that-must-never-be-printed"

    def bucket(self, host, **options):
        import datetime
        clock = iter(datetime.datetime(2026, 11, 30, 14, 30, second, tzinfo=datetime.timezone.utc) for second in range(60))
        return store.Bucket("sazips-snapshots", "0123abc", "the-key-id", self.SECRET, open=host, sleep=options.pop("sleep", lambda s: None),
                            now=lambda: next(clock), **options)

    def test_a_get_is_signed_for_the_buckets_host_and_the_objects_path(self):
        host = Host(b"zip,month,count\n")
        self.assertEqual(self.bucket(host).get("2026-11-29/calls/2026-10/waits.csv"), b"zip,month,count\n")
        request, = host.requests
        self.assertEqual((request.get_method(), request.full_url, request.data),
                         ("GET", "https://0123abc.r2.cloudflarestorage.com/sazips-snapshots/2026-11-29/calls/2026-10/waits.csv", None))
        sent, empty = headers(request), hashlib.sha256(b"").hexdigest()
        self.assertEqual((sent["x-amz-date"], sent["x-amz-content-sha256"]), ("20261130T143000Z", empty))
        self.assertEqual(sent["authorization"], store.authorization(
            "GET", "0123abc.r2.cloudflarestorage.com", "/sazips-snapshots/2026-11-29/calls/2026-10/waits.csv", {},
            {"x-amz-content-sha256": empty, "x-amz-date": "20261130T143000Z"}, empty, "20261130T143000Z", "the-key-id", self.SECRET))
        self.assertIn("Credential=the-key-id/20261130/auto/s3/aws4_request,SignedHeaders=host;x-amz-content-sha256;x-amz-date,", sent["authorization"])

    def test_a_put_carries_the_body_and_is_signed_over_its_checksum(self):
        host, body = Host(b"", b""), b"zip,month,count\n78201,2026-10,4\n"
        bucket = self.bucket(host)
        bucket.put("2026-11-29/offenses.csv", body)
        bucket.put("2026-11-29/manifest.json", b"{}")
        table, manifest = host.requests
        self.assertEqual((table.get_method(), table.data), ("PUT", body))
        self.assertEqual(headers(table)["x-amz-content-sha256"], hashlib.sha256(body).hexdigest())
        self.assertEqual((headers(table)["content-type"], headers(manifest)["content-type"]), ("text/csv", "application/json"))

    def test_a_write_that_may_only_create_says_so_to_the_host_under_the_signature(self):
        host = Host(b"")
        self.assertTrue(self.bucket(host).put("2026-11-29/snapshot.json", b"{}", new=True))
        sent = headers(host.requests[0])
        self.assertEqual(sent["if-none-match"], "*")
        self.assertIn("SignedHeaders=host;if-none-match;x-amz-content-sha256;x-amz-date,", sent["authorization"])

    def test_a_write_that_may_only_create_changes_nothing_when_the_object_is_there(self):
        host = Host(refused(412, b"<Error><Code>PreconditionFailed</Code></Error>"))
        self.assertFalse(self.bucket(host).put("2026-11-29/snapshot.json", b"{}", new=True))
        self.assertEqual(len(host.requests), 1)

    def test_an_ordinary_write_carries_no_condition_and_a_412_to_it_is_a_refusal(self):
        host = Host(b"", refused(412, b"<Error><Code>PreconditionFailed</Code></Error>"))
        bucket = self.bucket(host)
        self.assertTrue(bucket.put("2026-11-29/abc/offenses.csv", b"x"))
        self.assertNotIn("if-none-match", headers(host.requests[0]))
        with self.assertRaises(store.StoreError):
            bucket.put("2026-11-29/abc/offenses.csv", b"x")

    def test_an_object_the_bucket_does_not_hold_is_none(self):
        self.assertIsNone(self.bucket(Host(refused(404, b"<Error><Code>NoSuchKey</Code></Error>"))).get("2026-11-29/manifest.json"))

    def test_a_bucket_that_is_not_there_is_a_refusal_so_no_pull_is_made_for_it(self):
        host = Host(refused(404, b"<Error><Code>NoSuchBucket</Code><Message>The specified bucket does not exist.</Message></Error>"))
        with self.assertRaises(store.StoreError) as stopped:
            self.bucket(host).get("2026-11-29/manifest.json")
        self.assertIn("HTTP 404, NoSuchBucket: The specified bucket does not exist.", str(stopped.exception))

    def test_a_refusal_is_not_asked_twice_and_says_why_in_the_buckets_words(self):
        body = (b"<Error><Code>SignatureDoesNotMatch</Code><Message>The request signature we calculated does not match.</Message>"
                b"<AWSAccessKeyId>the-key-id</AWSAccessKeyId><StringToSign>AWS4-HMAC-SHA256...</StringToSign></Error>")
        host = Host(refused(403, body))
        with self.assertRaises(store.StoreError) as stopped:
            self.bucket(host).get("2026-11-29/manifest.json")
        said = str(stopped.exception)
        self.assertEqual(len(host.requests), 1)
        self.assertIn("HTTP 403, SignatureDoesNotMatch: The request signature we calculated does not match.", said)
        self.assertIn("CLOUDFLARE_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY", said)
        for private in (self.SECRET, "the-key-id", "StringToSign"):
            self.assertNotIn(private, said)

    def test_a_put_to_an_object_that_is_not_there_is_a_refusal_not_a_none(self):
        with self.assertRaises(store.StoreError):
            self.bucket(Host(refused(404, b"<Error><Code>NoSuchBucket</Code></Error>"))).put("2026-11-29/offenses.csv", b"x")

    def test_a_failure_is_tried_again_with_a_fresh_stamp(self):
        host, slept = Host(refused(503), urllib.error.URLError("reset"), b"there"), []
        self.assertEqual(self.bucket(host, sleep=slept.append, pause=5.0).get("2026-11-29/offenses.csv"), b"there")
        self.assertEqual(slept, [5.0, 5.0])
        self.assertEqual([headers(request)["x-amz-date"] for request in host.requests], ["20261130T143000Z", "20261130T143001Z", "20261130T143002Z"])

    def test_a_bucket_that_never_answers_stops_the_work(self):
        host = Host(refused(500), refused(502), refused(429))
        with self.assertRaises(store.StoreError) as stopped:
            self.bucket(host).put("2026-11-29/offenses.csv", b"x")
        self.assertIn("did not answer after 3 tries to PUT 2026-11-29/offenses.csv: HTTP 429", str(stopped.exception))
        self.assertNotIn(self.SECRET, str(stopped.exception))

    def test_the_key_comes_from_the_environment(self):
        bucket = store.Bucket.from_environment(environment={"CLOUDFLARE_ACCOUNT_ID": " 0123abc\n", "R2_ACCESS_KEY_ID": "id", "R2_SECRET_ACCESS_KEY": "s"})
        self.assertEqual((bucket.name, bucket.host, bucket.key, bucket.secret), ("sazips-snapshots", "0123abc.r2.cloudflarestorage.com", "id", "s"))

    def test_a_part_of_the_key_that_is_not_set_is_named_and_no_value_is_printed(self):
        with self.assertRaises(store.StoreError) as stopped:
            store.Bucket.from_environment(environment={"CLOUDFLARE_ACCOUNT_ID": "0123abc", "R2_ACCESS_KEY_ID": "", "R2_SECRET_ACCESS_KEY": self.SECRET})
        self.assertIn("R2_ACCESS_KEY_ID must be in the environment", str(stopped.exception))
        self.assertNotIn(self.SECRET, str(stopped.exception))
        self.assertNotIn("0123abc", str(stopped.exception))


class Keeping(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.snapshot = test_job.made_up(Path(self.folder.name) / "pulled")
        self.there = where(self.snapshot)

    def test_every_table_goes_to_the_pulls_own_folder_and_the_day_is_settled_last(self):
        shelf, said = Shelf(), []
        self.assertTrue(store.keep(shelf, self.snapshot.folder, said.append))
        here = tables(self.snapshot.folder)
        self.assertEqual(shelf.sent[-2:], [f"{self.there}/manifest.json", f"{DAY}/snapshot.json"])
        self.assertEqual(sorted(shelf.sent[:-2]), sorted(f"{self.there}/{name}" for name in here))
        self.assertEqual({key: data for key, data in shelf.held.items() if key.endswith(".csv")}, {f"{self.there}/{name}": data for name, data in here.items()})
        manifest = (self.snapshot.folder / "manifest.json").read_bytes()
        self.assertEqual(shelf.held[f"{self.there}/manifest.json"], manifest)
        self.assertEqual(json.loads(shelf.held[f"{DAY}/snapshot.json"]),
                         {"pulled": DAY, "manifest": hashlib.sha256(manifest).hexdigest(), "tables": len(here), "bytes": sum(map(len, here.values()))})
        self.assertFalse(any("held.json" in key for key in shelf.held))     # the pull's own note is not part of the snapshot
        self.assertEqual(said, [f"stored the snapshot of {DAY} in the bucket: {len(here)} tables, {sum(map(len, here.values())):,} bytes"])

    def test_each_object_is_read_back_and_one_that_comes_back_changed_stops_the_keeping(self):
        for name in ("calls.csv", "manifest.json"):
            with self.subTest(name=name):
                shelf = Shelf()
                shelf.back[f"{self.there}/{name}"] = b"zip,month,count\n"
                with self.assertRaises(store.StoreError) as stopped:
                    store.keep(shelf, self.snapshot.folder, quiet)
                self.assertIn(f"{self.there}/{name} did not come back from the bucket as it was sent", str(stopped.exception))
                self.assertNotIn(f"{DAY}/snapshot.json", shelf.held)        # so the bucket holds no snapshot for the day
                self.assertFalse(store.has(shelf, DAY))

    def test_a_day_the_bucket_already_holds_is_left_alone(self):
        shelf, said = Shelf(), []
        store.keep(shelf, self.snapshot.folder, quiet)
        shelf.sent.clear()
        self.assertFalse(store.keep(shelf, self.snapshot.folder, said.append))
        self.assertEqual((shelf.sent, said), ([], [f"the bucket already holds the snapshot of {DAY}: nothing was sent"]))

    def test_another_pull_for_a_day_already_stored_is_refused_and_sends_nothing(self):
        shelf = Shelf()
        store.keep(shelf, self.snapshot.folder, quiet)
        before = dict(shelf.held)
        with self.assertRaises(store.StoreError) as stopped:
            store.keep(shelf, another_pull(Path(self.folder.name) / "again").folder, quiet)
        self.assertIn(f"already holds another snapshot for {DAY}, and a stored snapshot is never changed", str(stopped.exception))
        self.assertEqual(shelf.held, before)

    def test_a_snapshot_changed_since_its_pull_is_not_stored(self):
        with open(self.snapshot.folder / "offenses.csv", "a") as handle:
            handle.write("78201,2026-10,1\n")
        shelf = Shelf()
        with self.assertRaises(SnapshotError):
            store.keep(shelf, self.snapshot.folder, quiet)
        self.assertEqual((shelf.sent, shelf.asked), ([], []))

    def test_a_pull_that_is_not_whole_is_not_stored(self):
        (self.snapshot.folder / "manifest.json").unlink()
        shelf = Shelf()
        with self.assertRaises(SnapshotError):
            store.keep(shelf, self.snapshot.folder, quiet)
        self.assertEqual(shelf.sent, [])


class TwoWritersAtOnce(unittest.TestCase):
    """Two pulls of one day sent at the same time. Each goes to a folder of its own, and one write settles the day."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.first = test_job.made_up(Path(self.folder.name) / "first")
        self.second = another_pull(Path(self.folder.name) / "second")
        self.shelf = Shelf()

    def fetched(self):
        with tempfile.TemporaryDirectory() as back:
            out = store.fetch(self.shelf, DAY, back, quiet)
            Snapshot.load(out)      # every table is as its manifest says
            return tables(out), (out / "manifest.json").read_bytes()

    def test_the_two_pulls_are_different_snapshots_sent_to_different_folders(self):
        self.assertNotEqual(tables(self.first.folder)["offenses.csv"], tables(self.second.folder)["offenses.csv"])
        self.assertNotEqual(where(self.first), where(self.second))

    def test_a_pull_that_another_overtakes_is_refused_and_the_one_stored_is_whole(self):
        # While the first pull is still sending its tables, the second sends all of its own and settles the day.
        self.shelf.before["areas.csv"] = lambda: store.keep(self.shelf, self.second.folder, quiet)
        with self.assertRaises(store.StoreError) as stopped:
            store.keep(self.shelf, self.first.folder, quiet)
        self.assertIn(f"already holds another snapshot for {DAY}, and a stored snapshot is never changed", str(stopped.exception))
        self.assertEqual(self.fetched(), (tables(self.second.folder), (self.second.folder / "manifest.json").read_bytes()))

    def test_a_pull_that_finishes_first_is_not_touched_by_one_still_sending(self):
        # The second pull has checked the day and begun sending when the first sends everything and settles the day.
        self.shelf.before["areas.csv"] = lambda: store.keep(self.shelf, self.first.folder, quiet)
        with self.assertRaises(store.StoreError):
            store.keep(self.shelf, self.second.folder, quiet)
        stored = {key: data for key, data in self.shelf.held.items() if key.startswith(where(self.first) + "/")}
        self.assertEqual(stored, {**{f"{where(self.first)}/{name}": data for name, data in tables(self.first.folder).items()},
                                  f"{where(self.first)}/manifest.json": (self.first.folder / "manifest.json").read_bytes()})
        self.assertEqual(self.fetched(), (tables(self.first.folder), (self.first.folder / "manifest.json").read_bytes()))

    def test_the_day_is_settled_by_whoever_creates_it_even_at_the_last_moment(self):
        # Both have sent every table. The second settles the day just as the first is about to.
        self.shelf.before["snapshot.json"] = lambda: store.keep(self.shelf, self.second.folder, quiet)
        with self.assertRaises(store.StoreError):
            store.keep(self.shelf, self.first.folder, quiet)
        self.assertEqual(self.fetched()[0], tables(self.second.folder))

    def test_the_same_snapshot_sent_twice_at_once_is_stored_once(self):
        said = []
        self.shelf.before["snapshot.json"] = lambda: store.keep(self.shelf, self.first.folder, quiet)
        self.assertFalse(store.keep(self.shelf, self.first.folder, said.append))
        self.assertEqual(said, [f"the bucket already holds the snapshot of {DAY}: it was settled while this was being sent"])
        self.assertEqual(self.fetched()[0], tables(self.first.folder))

    def test_what_a_writer_that_stopped_partway_left_is_not_a_snapshot_and_is_in_nobodys_way(self):
        self.shelf.back[f"{where(self.first)}/reports.csv"] = b"spoiled"     # the first stops partway: one table does not come back
        with self.assertRaises(store.StoreError):
            store.keep(self.shelf, self.first.folder, quiet)
        self.assertFalse(store.has(self.shelf, DAY))
        self.shelf.back.clear()
        self.assertTrue(store.keep(self.shelf, self.second.folder, quiet))
        self.assertEqual(self.fetched()[0], tables(self.second.folder))


class Fetching(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.snapshot = test_job.made_up(Path(self.folder.name) / "pulled")
        self.shelf, self.there = Shelf(), where(self.snapshot)
        store.keep(self.shelf, self.snapshot.folder, quiet)
        self.back = Path(self.folder.name) / "fetched"

    def stored_manifest(self, change):
        """Change the stored manifest, and name the changed one in the day's snapshot.json, as a writer of it would."""
        manifest = json.loads(self.shelf.held[f"{self.there}/manifest.json"])
        change(manifest)
        changed = json.dumps(manifest).encode()
        there = store.place(DAY, hashlib.sha256(changed).hexdigest())
        for key in [key for key in self.shelf.held if key.startswith(self.there + "/")]:
            self.shelf.held[there + key[len(self.there):]] = self.shelf.held.pop(key)
        self.shelf.held[f"{there}/manifest.json"] = changed
        self.shelf.held[f"{DAY}/snapshot.json"] = store.commit(DAY, changed, manifest["tables"])
        self.there = there

    def test_a_stored_snapshot_comes_back_as_it_was_pulled(self):
        said = []
        out = store.fetch(self.shelf, DAY, self.back, said.append)
        self.assertEqual(out, self.back / DAY)
        self.assertEqual(tables(out), tables(self.snapshot.folder))
        self.assertEqual((out / "manifest.json").read_bytes(), (self.snapshot.folder / "manifest.json").read_bytes())
        self.assertEqual(Snapshot.load(out).editions, self.snapshot.editions)
        self.assertEqual(said, [f"fetched the snapshot of {DAY} from the bucket: {len(tables(out))} tables. The city was asked nothing"])

    def test_a_day_the_bucket_does_not_hold(self):
        with self.assertRaises(store.NotStored) as stopped:
            store.fetch(self.shelf, "2026-11-28", self.back, quiet)
        self.assertEqual(str(stopped.exception), "the bucket holds no snapshot for 2026-11-28")
        self.assertFalse(self.back.exists())

    def test_a_table_that_is_not_as_it_was_stored_stops_the_fetch_and_leaves_no_snapshot(self):
        self.shelf.held[f"{self.there}/reports.csv"] += b"78201,2026-10,1\n"
        with self.assertRaises(store.StoreError) as stopped:
            store.fetch(self.shelf, DAY, self.back, quiet)
        self.assertIn(f"{self.there}/reports.csv is not as it was stored", str(stopped.exception))
        self.assertFalse((self.back / DAY / "manifest.json").exists())
        with self.assertRaises(SnapshotError):
            Snapshot.load(self.back / DAY)

    def test_a_manifest_that_is_not_the_one_the_day_was_settled_on_is_refused(self):
        self.shelf.held[f"{self.there}/manifest.json"] = (another_pull(Path(self.folder.name) / "again").folder / "manifest.json").read_bytes()
        with self.assertRaises(store.StoreError) as stopped:
            store.fetch(self.shelf, DAY, self.back, quiet)
        self.assertIn(f"{self.there}/manifest.json is not as it was stored: its checksum is not the one in {DAY}/snapshot.json", str(stopped.exception))
        self.assertFalse((self.back / DAY).exists())

    def test_a_fetch_over_an_earlier_one_that_failed_leaves_no_manifest_from_it(self):
        store.fetch(self.shelf, DAY, self.back, quiet)
        del self.shelf.held[f"{self.there}/areas.csv"]
        with self.assertRaises(store.StoreError) as stopped:
            store.fetch(self.shelf, DAY, self.back, quiet)
        self.assertIn(f"{self.there}/areas.csv is in the stored manifest and not in the bucket", str(stopped.exception))
        self.assertFalse((self.back / DAY / "manifest.json").exists())

    def test_a_manifest_missing_from_the_bucket(self):
        del self.shelf.held[f"{self.there}/manifest.json"]
        with self.assertRaises(store.StoreError) as stopped:
            store.fetch(self.shelf, DAY, self.back, quiet)
        self.assertIn(f"{self.there}/manifest.json is named by {DAY}/snapshot.json and is not in the bucket", str(stopped.exception))

    def test_a_manifest_that_names_a_table_outside_the_snapshot_is_refused(self):
        for name in ("../offenses.csv", "/tmp/offenses.csv", "calls/../../offenses.csv"):
            with self.subTest(name=name):
                self.stored_manifest(lambda manifest: manifest["tables"].update({name: {"bytes": 1, "sha256": "0" * 64}}))
                with tempfile.TemporaryDirectory() as fresh, self.assertRaises(store.StoreError) as stopped:
                    store.fetch(self.shelf, DAY, fresh, quiet)
                self.assertIn("names a table outside the snapshot", str(stopped.exception))
                self.stored_manifest(lambda manifest: manifest["tables"].pop(name))

    def test_a_day_settled_on_a_pull_of_another_day_is_refused(self):
        for key in [key for key in self.shelf.held]:
            self.shelf.held[key.replace(DAY, "2026-11-30", 1)] = self.shelf.held[key]
        with self.assertRaises(store.StoreError) as stopped:
            store.fetch(self.shelf, "2026-11-30", self.back, quiet)
        self.assertIn("snapshot.json stored under 2026-11-30 is of a pull dated 2026-11-29", str(stopped.exception))
        self.stored_manifest(lambda manifest: manifest.update(pulled="2026-11-28"))
        self.shelf.held[f"{DAY}/snapshot.json"] = self.shelf.held[f"{DAY}/snapshot.json"].replace(b"2026-11-28", DAY.encode())
        with self.assertRaises(store.StoreError) as stopped:
            store.fetch(self.shelf, DAY, self.back, quiet)
        self.assertIn(f"the manifest stored for {DAY} cannot be read as that day's snapshot", str(stopped.exception))

    def test_a_snapshot_json_that_names_no_pull_is_refused(self):
        for body in (b"<html>not found</html>", b"{}", json.dumps({"pulled": DAY, "manifest": "../../elsewhere"}).encode(), b"[1, 2]"):
            with self.subTest(body=body):
                self.shelf.held[f"{DAY}/snapshot.json"] = body
                with self.assertRaises(store.StoreError) as stopped:
                    store.fetch(self.shelf, DAY, self.back, quiet)
                self.assertIn(f"{DAY}/snapshot.json in the bucket cannot be read: it does not name a pull", str(stopped.exception))

    def test_a_day_typed_with_a_space_around_it_is_still_the_day(self):
        self.assertEqual(store.fetch(self.shelf, f" {DAY}\n", self.back, quiet), self.back / DAY)

    def test_a_day_must_be_a_day_before_the_bucket_is_asked_anything(self):
        for day in ("2026-11", "20261129", "../2026-11-29", "2026-11-29/..", "2026-13-01", "today", ""):
            with self.subTest(day=day):
                shelf = Shelf()
                with self.assertRaises(store.StoreError) as stopped:
                    store.fetch(shelf, day, self.back, quiet)
                self.assertIn("is not a day", str(stopped.exception))
                self.assertEqual(shelf.asked, [])


class TheDaysSnapshot(unittest.TestCase):
    """What the job asks for: the day's snapshot, from the bucket if it is there and from the city if it is not."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        today = mock.patch.object(pull, "today", return_value=DAY)
        today.start()
        self.addCleanup(today.stop)

    def test_today_is_pulled_and_kept_when_the_bucket_does_not_hold_it(self):
        shelf = Shelf()
        out = store.snapshot(shelf, self.folder.name, city().ask, say=quiet)
        self.assertEqual(out, Path(self.folder.name) / DAY)
        self.assertEqual(shelf.held[f"{where(Snapshot.load(out))}/manifest.json"], (out / "manifest.json").read_bytes())
        self.assertTrue(store.has(shelf, DAY))

    def test_a_second_run_the_same_day_is_built_from_the_same_pull_and_asks_the_city_nothing(self):
        shelf = Shelf()
        first = store.snapshot(shelf, Path(self.folder.name) / "first", city().ask, say=quiet)
        shelf.sent.clear()
        second = store.snapshot(shelf, Path(self.folder.name) / "second", never, say=quiet)
        self.assertEqual(shelf.sent, [])
        self.assertEqual(tables(second), tables(first))
        self.assertEqual((second / "manifest.json").read_bytes(), (first / "manifest.json").read_bytes())

    def test_a_day_the_bucket_holds_is_fetched_whatever_today_is(self):
        shelf = Shelf()
        store.snapshot(shelf, Path(self.folder.name) / "first", city().ask, say=quiet)
        with mock.patch.object(pull, "today", return_value="2026-12-08"):
            out = store.snapshot(shelf, Path(self.folder.name) / "later", never, day=DAY, say=quiet)
        self.assertEqual(Snapshot.load(out).pulled, DAY)

    def test_a_day_that_is_not_today_and_not_in_the_bucket_cannot_be_had(self):
        shelf = Shelf()
        with self.assertRaises(store.NotStored) as stopped:
            store.snapshot(shelf, self.folder.name, never, day="2026-11-01", say=quiet)
        self.assertIn("the bucket holds no snapshot for 2026-11-01, and only today's (2026-11-29) can be pulled", str(stopped.exception))
        self.assertEqual(shelf.sent, [])

    def test_a_pull_overtaken_by_another_run_stops_the_job_and_the_next_run_builds_from_the_one_stored(self):
        shelf = Shelf()
        other = another_pull(Path(self.folder.name) / "other")
        shelf.before["snapshot.json"] = lambda: store.keep(shelf, other.folder, quiet)
        with self.assertRaises(store.StoreError) as stopped:
            store.snapshot(shelf, Path(self.folder.name) / "first", city().ask, say=quiet)
        self.assertIn(f"Build from the stored one: python -m sazips.job <folder> --bucket --day {DAY}", str(stopped.exception))
        again = store.snapshot(shelf, Path(self.folder.name) / "second", never, say=quiet)
        self.assertEqual(tables(again), tables(other.folder))

    def test_a_pull_that_is_not_whole_is_not_kept(self):
        changing = city()
        # After the calls are counted by zip and month, the city adds a call to September (tests/test_pull.py).
        changing.after[8] = lambda held: held.records[pull.FILES["calls"]["resource"]].append(test_pull.call("2026-09-09 09:00:00.000", "78201", "Burglary"))
        shelf = Shelf()
        with self.assertRaisesRegex(pull.PullError, "the city's files changed while they were read"):
            store.snapshot(shelf, self.folder.name, changing.ask, say=quiet)
        self.assertEqual(shelf.sent, [])
        self.assertFalse(store.has(shelf, DAY))


class TheCommands(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.shelf, self.named = Shelf(), []
        for patch in (mock.patch.object(pull, "today", return_value=DAY),
                      mock.patch.object(store.Bucket, "from_environment", side_effect=lambda name=store.BUCKET: self.named.append(name) or self.shelf)):
            patch.start()
            self.addCleanup(patch.stop)

    def job(self, argv, ask):
        built, said, failed = [], io.StringIO(), io.StringIO()
        with mock.patch.object(pull, "Service", return_value=mock.Mock(ask=ask)), contextlib.redirect_stdout(said), contextlib.redirect_stderr(failed), \
                mock.patch.object(job, "build", lambda snapshot, month, out, latest, fonts: built.append((snapshot.folder, month)) or (0, "")):
            try:
                code = job.main(argv)
            except SystemExit as stopped:   # the command line itself was refused
                code = stopped.code
        return code, built, said.getvalue(), failed.getvalue()

    def test_the_job_with_the_bucket_pulls_keeps_and_builds_from_the_pull(self):
        code, built, said, _ = self.job([self.folder.name, "--bucket", "--month", "2026-10"], city().ask)
        self.assertEqual((code, built, self.named), (0, [(Path(self.folder.name) / DAY, "2026-10")], ["sazips-snapshots"]))
        self.assertTrue(store.has(self.shelf, DAY))
        self.assertIn(f"stored the snapshot of {DAY} in the bucket", said)

    def test_the_job_builds_from_a_day_the_bucket_holds_and_asks_the_city_nothing(self):
        self.job([str(Path(self.folder.name) / "first"), "--bucket"], city().ask)
        with mock.patch.object(pull, "today", return_value="2026-12-08"):
            code, built, said, _ = self.job([str(Path(self.folder.name) / "later"), "--bucket", "--day", DAY, "--all"], never)
        self.assertEqual((code, built), (0, [(Path(self.folder.name) / "later" / DAY, "2026-09"), (Path(self.folder.name) / "later" / DAY, "2026-10")]))
        self.assertIn("The city was asked nothing", said)
        self.assertIn(f"as pulled on {DAY}", said)

    def test_the_job_stops_when_the_bucket_cannot_be_used(self):
        code, built, _, failed = self.job([self.folder.name, "--bucket", "--day", "2026-11-01"], never)
        self.assertEqual((code, built), (2, []))
        self.assertIn("the bucket holds no snapshot for 2026-11-01", failed)

    def test_the_job_says_which_part_of_the_key_is_not_set(self):
        with mock.patch.object(store.Bucket, "from_environment", side_effect=store.StoreError("the bucket's key is not set: R2_ACCESS_KEY_ID must be in the environment.")):
            code, built, _, failed = self.job([self.folder.name, "--bucket"], never)
        self.assertEqual((code, built), (2, []))
        self.assertIn("R2_ACCESS_KEY_ID", failed)

    def test_a_bucket_can_be_named(self):
        self.job([self.folder.name, "--bucket", "another-bucket"], city().ask)
        self.assertEqual(self.named, ["another-bucket"])

    def test_a_day_needs_the_bucket_and_a_folder_on_this_machine_needs_neither(self):
        for argv, why in (([self.folder.name, "--day", DAY], "--day names a snapshot in the bucket"),
                          ([self.folder.name, "--snapshot", self.folder.name, "--bucket"], "leave --bucket and --day out")):
            with self.subTest(argv=argv[1:]):
                code, built, _, failed = self.job(argv, never)
                self.assertEqual((code, built, self.named), (2, [], []))
                self.assertIn(why, failed)

    def store(self, argv):
        said, failed = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(said), contextlib.redirect_stderr(failed):
            code = store.main(argv)
        return code, said.getvalue().strip(), failed.getvalue().strip()

    def test_keep_fetch_and_has_from_the_command_line(self):
        pulled = test_job.made_up(Path(self.folder.name) / "pulled")
        self.assertEqual(self.store(["has"]), (0, f"the bucket holds no snapshot for {DAY}", ""))
        self.assertEqual(self.store(["keep", str(pulled.folder)])[0], 0)
        self.assertEqual(self.store(["has", DAY]), (0, f"the bucket holds a snapshot for {DAY}", ""))
        code, said, _ = self.store(["fetch", DAY, str(Path(self.folder.name) / "back")])
        self.assertEqual(code, 0)
        self.assertEqual(tables(Path(self.folder.name) / "back" / DAY), tables(pulled.folder))
        self.assertEqual(self.store(["fetch", "2026-11-01", self.folder.name]), (2, "", "the bucket holds no snapshot for 2026-11-01"))
        self.assertEqual(self.store(["keep", self.folder.name])[0], 2)     # not a snapshot: it has no manifest
        self.assertEqual(self.store(["--bucket", "another-bucket", "has"])[0], 0)
        self.assertEqual(self.named[-1], "another-bucket")


class TheJobStartedByHand(unittest.TestCase):
    """The workflow is read as text: these hold it to the code it runs."""

    def setUp(self):
        self.text = WORKFLOW.read_text(encoding="utf-8")

    def test_it_hands_the_store_every_part_of_the_buckets_key_and_names_its_bucket(self):
        for variable in store.ENVIRONMENT:
            self.assertIn(f"{variable}: ${{{{ secrets.{variable} }}}}", self.text)
        self.assertIn(f"BUCKET: {store.BUCKET}\n", self.text)

    def test_it_fetches_the_typefaces_the_site_serves_at_the_version_the_maps_were_measured_from(self):
        packages = {name.split("/")[0] for name in site.FONTS}
        pinned = dict(re.findall(r"@fontsource-variable/([a-z-]+)@(\d+\.\d+\.\d+)", self.text))
        self.assertEqual(set(pinned), packages)
        render = json.loads((WORKFLOW.parent.parent.parent / "scripts" / "render" / "package.json").read_text())["dependencies"]
        for package, version in pinned.items():
            self.assertEqual(render[f"@fontsource-variable/{package}"], f"^{version}")

    def test_the_tool_that_is_handed_the_upload_token_is_fetched_at_one_exact_version(self):
        self.assertRegex(self.text, r"\n  WRANGLER: wrangler@\d+\.\d+\.\d+\n")
        self.assertEqual(set(re.findall(r"npx --yes (\S+)", self.text)), {'"$WRANGLER"'})

    def test_it_can_only_upload_a_preview(self):
        self.assertEqual(re.findall(r"--branch[ =](\S+)", self.text), ["preview"])
        self.assertEqual(re.findall(r"--production-branch[ =](\S+)", self.text), ["main"])
        self.assertEqual(len(re.findall(r"pages deploy", self.text)), 1)

    def test_it_is_started_by_hand_or_checked_on_a_pull_request_and_never_runs_a_forks_code_with_the_keys(self):
        self.assertIn("workflow_dispatch:", self.text)
        self.assertNotIn("pull_request_target", self.text)
        self.assertNotIn("schedule:", self.text)
        self.assertIn("github.event.pull_request.head.repo.full_name == github.repository", self.text)

    def test_what_is_typed_when_it_is_started_reaches_the_shell_only_through_the_environment(self):
        for line in self.text.splitlines():
            if "${{ inputs." in line:
                self.assertRegex(line, r"^\s+[A-Z_]+: \$\{\{ inputs\.[a-z_]+ \}\}$", line)


if __name__ == "__main__":
    unittest.main()
