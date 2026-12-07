"""The corrections log says its entries are not edited or removed. This checks the check that holds it to that."""
import contextlib
import io
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from sazips import kept
from sazips.site import build

REPO = Path(__file__).resolve().parent.parent
NOTE, FULL, BY_HAND = "published/revisions/2026-12-03.json", "published/revisions/2026-12-03.csv", "published/entries/2026-12-10-a-count.toml"


class ARepository(unittest.TestCase):
    """A small repository of its own for each test, with one pull's note, its full list, and one entry written by hand."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name)
        self.git("init", "-q", "-b", "main")
        self.write("published/site.toml", 'snapshot = "2026-12-03"\n')
        self.write(NOTE, '{"published": "2026-11-30", "pulled": "2026-12-03"}\n')
        self.write(FULL, "table,zip,month,before,after\noffenses,78201,2026-10,336,326\n")
        self.write(BY_HAND, 'kind = "correction"\nday = "2026-12-10"\n')
        self.base = self.commit("three files of two entries")

    def git(self, *arguments) -> str:
        env = {**os.environ, "GIT_AUTHOR_NAME": "A test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
               "GIT_COMMITTER_NAME": "A test", "GIT_COMMITTER_EMAIL": "test@example.invalid", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}
        return subprocess.run(["git", "-C", str(self.repo), *arguments], check=True, capture_output=True, text=True, env=env).stdout.strip()

    def write(self, name: str, text: str) -> None:
        (self.repo / name).parent.mkdir(parents=True, exist_ok=True)
        (self.repo / name).write_text(text, encoding="utf-8")

    def commit(self, said: str) -> str:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", said)
        return self.git("rev-parse", "HEAD")

    def check(self, base=None) -> tuple:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = kept.main([base or self.base, "--repo", str(self.repo)])
        return code, out.getvalue(), err.getvalue()


class EntriesAreLeftAlone(ARepository):
    def test_nothing_touched_passes_and_says_how_many_files_it_held_to(self):
        self.assertEqual(self.check(), (0, "Each of the 3 files of the corrections log's entries is as it was.\n", ""))

    def test_a_new_entry_is_fine(self):
        """A month's proposal adds a note and its list, and a correction is a new file written by hand."""
        self.write("published/revisions/2027-01-04.json", "{}\n")
        self.write("published/revisions/2027-01-04.csv", "table,zip,month,before,after\n")
        self.write("published/entries/2027-01-09-a-rule.toml", 'kind = "rule"\n')
        self.assertEqual(self.check()[0], 0)                    # not yet committed
        self.commit("a month, and a rule change")
        self.assertEqual(self.check(), (0, "Each of the 3 files of the corrections log's entries is as it was.\n", ""))

    def test_the_record_and_everything_else_may_change(self):
        self.write("published/site.toml", 'snapshot = "2027-01-04"\n')
        self.write("published/notes.txt", "not an entry\n")
        self.write("sazips/kept.py", "pass\n")
        self.commit("the record moves")
        self.assertEqual(self.check()[0], 0)

    def test_an_entry_that_was_changed_is_named_and_fails(self):
        self.write(NOTE, '{"published": "2026-11-30", "pulled": "2026-12-04"}\n')
        self.commit("a note is edited")
        self.assertEqual(self.check(), (1, "", f"{NOTE} was changed.\n{kept.WHY}\n"))

    def test_one_byte_is_a_change(self):
        self.write(BY_HAND, 'kind = "correction"\nday = "2026-12-10"\n\n')         # one more empty line
        self.assertEqual(self.check(), (1, "", f"{BY_HAND} was changed.\n{kept.WHY}\n"))        # and it need not be committed to count

    def test_an_entry_that_was_removed_is_named_and_fails(self):
        (self.repo / FULL).unlink()
        self.commit("a full list is taken away")
        self.assertEqual(self.check(), (1, "", f"{FULL} was removed.\n{kept.WHY}\n"))

    def test_an_entry_moved_to_another_name_was_removed(self):
        """An address on the log must not move either: the file the entry links to is at its name."""
        self.git("mv", BY_HAND, "published/entries/2026-12-11-a-count.toml")
        self.commit("an entry gets another day")
        self.assertEqual(self.check(), (1, "", f"{BY_HAND} was removed.\n{kept.WHY}\n"))

    def test_every_file_touched_is_named_changed_ones_first(self):
        self.write(FULL, "table,zip,month,before,after\n")
        self.write(NOTE, "{}\n")
        (self.repo / BY_HAND).unlink()
        self.write("published/revisions/2027-01-04.json", "{}\n")
        self.commit("three at once, and a new one")
        self.assertEqual(self.check()[2].splitlines(), [f"{FULL} was changed.", f"{NOTE} was changed.", f"{BY_HAND} was removed.", kept.WHY])

    def test_what_is_compared_is_the_base_and_not_the_commit_before(self):
        """A change made two commits back and one made now are both changes since the base."""
        self.write(NOTE, "{}\n")
        self.commit("first")
        self.write("published/site.toml", 'snapshot = "2027-01-04"\n')
        later = self.commit("second")
        self.assertEqual(self.check()[0], 1)
        self.assertEqual(self.check(later)[0], 0)               # and from the later commit nothing has changed

    def test_an_entry_edited_and_put_back_is_as_it_was(self):
        before = (self.repo / NOTE).read_text(encoding="utf-8")
        self.write(NOTE, "{}\n")
        self.commit("edited")
        self.write(NOTE, before)
        self.commit("put back")
        self.assertEqual(self.check()[0], 0)


class WhenThereIsNothingToCompare(ARepository):
    def test_with_no_entry_on_file_it_passes_and_says_so(self):
        self.git("rm", "-q", "-r", "published/revisions", "published/entries")
        empty = self.commit("as the site is before its first proposal")
        self.assertEqual(self.check(empty), (0, "No entry of the corrections log is on file yet, so there is none to leave alone.\n", ""))

    def test_with_no_commit_before_it_passes(self):
        self.assertEqual(self.check(kept.NO_COMMIT), (0, "There is no earlier commit to compare with.\n", ""))

    def test_a_base_it_cannot_find_is_an_error_of_its_own(self):
        """Not a pass, and not the answer that an entry was touched: the check could not be made."""
        code, out, err = self.check("0123456789abcdef0123456789abcdef01234567")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("git could not compare with 0123456789abcdef0123456789abcdef01234567: ", err)
        self.assertNotIn(kept.WHY, err)
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stderr(io.StringIO()) as said:
            self.assertEqual(kept.main([self.base, "--repo", folder]), 2)
        self.assertIn("git could not compare with", said.getvalue())


class WhatIsKept(unittest.TestCase):
    def test_the_two_folders_are_the_ones_the_log_is_written_from(self):
        self.assertEqual(sorted(kept.KEPT), sorted(str(folder.relative_to(build.REPOSITORY)) for folder in (build.REVISIONS, build.ENTRIES)))

    def test_it_says_what_the_page_says(self):
        """The reason the check gives is the log's own promise, in the page's words."""
        said = build.sentences.Words.load("en").raw("ui.corrections.works.erased")
        self.assertEqual(said, {"term": "Nothing is erased", "text": "Entries are not edited or removed. If an entry is wrong, a new entry corrects it."})
        self.assertEqual(kept.WHY, "An entry of the corrections log is not edited or removed: if one is wrong, a new entry corrects it.")

    def test_every_pull_request_and_every_change_to_main_is_checked(self):
        body = (REPO / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8")
        self.assertRegex(body, r"(?m)^on:\n  pull_request:\n  push:\n    branches: \[main\]\n")
        step = next(step for step in body.split("\n      - name: ")[1:] if step.startswith("Every entry of the corrections log is left as it was"))
        # The base is the pull request's, or main as it was before the change. It reaches the shell through the environment.
        self.assertIn("          BASE: ${{ github.event.pull_request.base.sha || github.event.before }}\n", step)
        self.assertNotIn("${{", step.split("run: |")[1])
        # The job's copy of the code holds one commit, so the base is fetched first, unless there was no commit before.
        self.assertIn('          if [ "$BASE" != "0000000000000000000000000000000000000000" ]; then\n'
                      '            git fetch --no-tags --depth=1 origin "$BASE"\n          fi\n          python3 -m sazips.kept "$BASE"\n', step)
        self.assertIn(f'"{kept.NO_COMMIT}"', step)
        self.assertEqual(len(re.findall(r"sazips\.kept", body)), 1)


if __name__ == "__main__":
    unittest.main()
