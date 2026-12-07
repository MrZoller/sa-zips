"""Hold the corrections log to its word: "Entries are not edited or removed."

    python -m sazips.kept <base commit>

An entry of the corrections log is written from files that are kept in the repository: a revision note and the full
list of changed counts beside it, under `published/revisions/`, and an entry written by hand, under
`published/entries/` (sazips/corrections.py). The log's own page says an entry is never edited or removed, and that a
new entry corrects one that is wrong.

This asks git which of those files the base commit holds, and whether the working tree still holds each as it was,
byte for byte. A new file is what a new entry is, and is fine. A file that was changed or removed is named, and the
command ends badly. Every pull request and every change to main is checked this way (.github/workflows/tests.yml).

It is a check and not a lock: the owner can still merge a change that fails it. It reads nothing but the two folders,
changes nothing, and uses the standard library and git only.
"""
import argparse
import subprocess
import sys

KEPT = ("published/revisions", "published/entries")       # where an entry's files are, as sazips/corrections.py reads them
NO_COMMIT = "0" * 40                                      # what GitHub gives for "before" when there was no commit before
WHY = "An entry of the corrections log is not edited or removed: if one is wrong, a new entry corrects it."


class KeptError(Exception):
    """git could not answer: the base commit is not in this copy of the repository, or this is not one."""


def git(repo, base: str, *asked) -> list:
    """What git answers about the two folders at the base commit, as a list. Each thing it lists ends in a zero byte, so
    a name is read whole whatever it holds."""
    try:
        done = subprocess.run(["git", "-C", str(repo), *asked, "-z", base, "--", *KEPT], capture_output=True)
    except OSError as error:
        raise KeptError(f"git could not be run: {error}") from None
    if done.returncode:
        said = done.stderr.decode("utf-8", "replace").strip().splitlines()
        raise KeptError(f"git could not compare with {base}: {said[-1] if said else 'it gave no reason'}")
    return [name for name in done.stdout.decode("utf-8", "surrogateescape").split("\0") if name]


def touched(repo, base: str) -> tuple:
    """(the files of entries the base commit holds, those the working tree has changed, those it no longer has)."""
    held = git(repo, base, "ls-tree", "-r", "--name-only")
    # Each answer is a letter and then a name: M for a file whose bytes differ, D for one that is gone, T for one that
    # became something other than a file, A for one the base did not hold. A rename is said as one gone and one new.
    said = git(repo, base, "diff", "--no-renames", "--name-status")
    status = dict(zip(said[1::2], said[0::2]))
    changed = sorted(name for name in held if status.get(name, "")[:1] in ("M", "T"))
    removed = sorted(name for name in held if status.get(name, "")[:1] == "D")
    return held, changed, removed


def report(held: list, changed: list, removed: list) -> list:
    """What the check says, in fixed lines."""
    if changed or removed:
        return [*(f"{name} was changed." for name in changed), *(f"{name} was removed." for name in removed), WHY]
    if not held:
        return ["No entry of the corrections log is on file yet, so there is none to leave alone."]
    return [f"Each of the {len(held)} files of the corrections log's entries is as it was."]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Check that no entry of the corrections log was edited or removed since a commit.")
    parser.add_argument("base", help="the commit to compare the working tree with: a pull request's base, or main as it was before a change")
    parser.add_argument("--repo", default=".", help="the repository's working tree (default: here)")
    args = parser.parse_args(argv)
    if args.base == NO_COMMIT:
        print("There is no earlier commit to compare with.")
        return 0
    try:
        held, changed, removed = touched(args.repo, args.base)
    except KeptError as error:
        print(error, file=sys.stderr)
        return 2
    for line in report(held, changed, removed):
        print(line, file=sys.stderr if changed or removed else sys.stdout)
    return 1 if changed or removed else 0


if __name__ == "__main__":
    raise SystemExit(main())
