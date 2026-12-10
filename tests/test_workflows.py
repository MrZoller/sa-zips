"""The jobs GitHub runs, and the two scripts they call.

The workflows are read as text and held to the code they run. The scripts are run for real, against stand-ins: a
made-up `npx` in place of Cloudflare's tool, a made-up `gh` in place of GitHub's, and a repository on this machine
in place of the one on GitHub. Nothing here reaches a network.
"""

import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from sazips import glossary, monthly, names, readback, store
from sazips.site import build as site

REPO = Path(__file__).parent.parent
WORKFLOWS = REPO / ".github" / "workflows"
UPLOAD, OPEN = REPO / "scripts" / "upload_site.sh", REPO / "scripts" / "open_proposal.sh"
BUILDS = ("build-site.yml", "edition.yml", "publish.yml")       # the three that build the site


def text(name):
    return (WORKFLOWS / name).read_text(encoding="utf-8")


class TheWorkflows(unittest.TestCase):
    def test_each_that_builds_hands_the_store_every_part_of_the_buckets_key_and_names_its_bucket(self):
        for name in BUILDS:
            with self.subTest(name=name):
                for variable in store.ENVIRONMENT:
                    self.assertIn(f"{variable}: ${{{{ secrets.{variable} }}}}", text(name))
                self.assertIn(f"BUCKET: {store.BUCKET}\n", text(name))

    def test_each_that_builds_fetches_the_typefaces_at_the_version_the_maps_were_measured_from(self):
        packages = {name.split("/")[0] for name in site.FONTS}
        render = json.loads((REPO / "scripts" / "render" / "package.json").read_text())["dependencies"]
        for name in BUILDS:
            with self.subTest(name=name):
                pinned = dict(re.findall(r"@fontsource-variable/([a-z-]+)@(\d+\.\d+\.\d+)", text(name)))
                self.assertEqual(set(pinned), packages)
                for package, version in pinned.items():
                    self.assertEqual(render[f"@fontsource-variable/{package}"], f"^{version}")

    def test_the_site_is_uploaded_only_through_the_script_and_only_the_rebuild_publishes(self):
        uploads = {}
        for path in sorted(WORKFLOWS.glob("*.yml")):
            body = path.read_text(encoding="utf-8")
            for word in ("npx", "wrangler", "pages deploy", "--branch"):      # Cloudflare's tool is the script's to run
                self.assertNotIn(word, re.sub(r"(?m)^\s*#.*$", "", body), (path.name, word))
            uploads[path.name] = []
            for line in body.splitlines():          # each time the script is run: for which project, and what it is told
                if "scripts/upload_site.sh " in line and not line.lstrip().startswith("#"):       # not the path that starts the check
                    project, told = re.search(r'(PROJECT="\$SPANISH_PROJECT" )?scripts/upload_site\.sh (.*)$', line).groups()
                    uploads[path.name].append((project or "", told.removesuffix(')"') if '="$(' in line else told))
        # Each of the three asks where each project serves its previews, then uploads the Spanish site and the English one, each
        # to its own project. The job started by hand and the proposal upload previews, each under one name. The job started by
        # hand has its check too, which makes and uploads nothing. Since launch the rebuild that follows a merge publishes.
        spanish, english = 'PROJECT="$SPANISH_PROJECT" ', ""
        where = [(english, "--host"), (spanish, "--host")]
        both = lambda name: [(spanish, f'"$RUNNER_TEMP/site-es" {name}'), (english, f'"$RUNNER_TEMP/site" {name}')]
        self.assertEqual({name: found for name, found in uploads.items() if found},
                         {"build-site.yml": [(english, "--check"), (spanish, "--check"), *where, *both("preview")],
                          "edition.yml": [*where, *both('"$PREVIEW"')],
                          "publish.yml": [*where, (spanish, '--publish "$RUNNER_TEMP/site-es"'), (english, '--publish "$RUNNER_TEMP/site"')]})
        # No other job can publish: the word is in the rebuild alone, and a preview cannot take the published branch's name.
        for path in sorted(WORKFLOWS.glob("*.yml")):
            if path.name != "publish.yml":
                self.assertNotIn("--publish", path.read_text(encoding="utf-8"), path.name)
                self.assertNotRegex(path.read_text(encoding="utf-8"), r"upload_site\.sh .*\bmain\b", path.name)
        # The one name that is not fixed in the workflow is the proposal's own, which the code makes.
        self.assertIn("PREVIEW: ${{ steps.month.outputs.preview }}", text("edition.yml"))
        self.assertTrue(monthly.preview("2026-11").startswith("edition-"))
        # The Spanish site's project is named once in each, and the English one's is the script's own.
        for name in BUILDS:
            self.assertEqual(re.findall(r"(?m)^  SPANISH_PROJECT: (\S+)$", text(name)), ["sazips-es"], name)
        self.assertIn('\nPROJECT="${PROJECT:-sazips}"\n', UPLOAD.read_text())

    def test_each_that_builds_builds_both_sites_and_tells_each_where_the_other_will_be(self):
        """A preview's address is its name and its project's own address at the host. Each job asks the host for the two before it
        builds, and each site's pages are told the other's. The name is the one the site is then uploaded under. The rebuild
        publishes, since launch, so it tells each site the other's own address."""
        told = {"build-site.yml": "preview"}
        for name, preview in told.items():
            body = text(name)
            self.assertIn('--out "$RUNNER_TEMP/site" --spanish "$RUNNER_TEMP/site-es"', body, name)
            self.assertIn(f'--english-at "https://{preview}.$ENGLISH" --spanish-at "https://{preview}.$SPANISH"', body, name)
        body = text("publish.yml")
        self.assertIn('--out "$RUNNER_TEMP/site" --spanish "$RUNNER_TEMP/site-es"', body)
        self.assertIn('--english-at "$ENGLISH_SITE" --spanish-at "$SPANISH_SITE"', body)
        self.assertEqual((re.findall(r"(?m)^  ENGLISH_SITE: (\S+)$", body), re.findall(r"(?m)^  SPANISH_SITE: (\S+)$", body)),
                         ([site.SITES["en"]], [site.SITES["es"]]))
        self.assertNotIn("staging", re.sub(r"(?m)^\s*#.*$", "", body))       # no preview's address is left in what it runs
        # The proposal names its own preview for its month, so it is told the two hosts and makes the two addresses itself.
        body = text("edition.yml")
        self.assertIn('options+=(--spanish "$RUNNER_TEMP/site-es" --english-previews "$ENGLISH" --spanish-previews "$SPANISH")', body)
        self.assertEqual(site.site_address(f"https://{monthly.preview('2026-11')}.sazips-es.pages.dev"), "https://edition-2026-11.sazips-es.pages.dev")
        for name in BUILDS:
            body = text(name)
            steps = body.split("\n      - name: ")[1:]
            names = [step.splitlines()[0] for step in steps]
            where = names.index("Ask where each project serves its previews")
            building = next(index for index, step in enumerate(steps) if "-m sazips.job" in step or "-m sazips.monthly" in step)
            uploading = next(index for index, step in enumerate(steps) if re.search(r'scripts/upload_site\.sh (--publish )?"\$RUNNER_TEMP/site"', step))
            self.assertLess(where, building, name)
            self.assertLess(building, uploading, name)
            # What Cloudflare answered reaches the shell through the environment, and each answer is read into a name of its own
            # first, so that a question that fails fails the step.
            self.assertIn('          english="$(scripts/upload_site.sh --host)"\n          spanish="$(PROJECT="$SPANISH_PROJECT" scripts/upload_site.sh --host)"\n', steps[where], name)
            self.assertIn("          ENGLISH: ${{ steps.where.outputs.english }}\n          SPANISH: ${{ steps.where.outputs.spanish }}\n", steps[building], name)
            self.assertNotIn("steps.where.outputs", re.sub(r"(?m)^          [A-Z]+: \$\{\{ steps\.where\.outputs\.[a-z]+ \}\}$", "", body), name)
            # The Spanish site is uploaded first, so that the English pages' link to it opens a page from the start.
            upload = steps[uploading]
            first = re.search(r'PROJECT="\$SPANISH_PROJECT" scripts/upload_site\.sh (--publish )?"\$RUNNER_TEMP/site-es"', upload)
            second = re.search(r'          scripts/upload_site\.sh (--publish )?"\$RUNNER_TEMP/site"', upload)
            self.assertLess(first.start(), second.start(), name)

    def test_the_tool_that_is_handed_the_upload_token_is_fetched_at_one_exact_version(self):
        script = UPLOAD.read_text()
        self.assertRegex(script, r'\nWRANGLER="\$\{WRANGLER:-wrangler@\d+\.\d+\.\d+\}"\n')
        self.assertEqual(set(re.findall(r"npx --yes (\S+)", script)), {'"$WRANGLER"'})

    def test_the_job_started_by_hand_is_started_by_hand_or_checked_on_a_pull_request(self):
        body = text("build-site.yml")
        self.assertIn("workflow_dispatch:", body)
        self.assertNotIn("schedule:", body)
        self.assertIn("github.event.pull_request.head.repo.full_name == github.repository", body)
        # On a pull request it only asks: about each of the two projects, and it makes neither and uploads nothing.
        check = body[body.index("\n  check:\n"):body.index("\n  build:\n")]
        self.assertEqual(re.findall(r"upload_site\.sh (\S+)", check), ["--check", "--check"])
        self.assertIn('          scripts/upload_site.sh --check\n          PROJECT="$SPANISH_PROJECT" scripts/upload_site.sh --check\n', check)

    def test_no_job_runs_a_forks_code_with_the_keys(self):
        for path in WORKFLOWS.glob("*.yml"):
            self.assertNotIn("pull_request_target", path.read_text(), path.name)
        for name in ("edition.yml", "publish.yml"):      # these two are never run for a pull request at all
            self.assertNotIn("pull_request", text(name))

    def test_what_is_typed_when_a_job_is_started_reaches_the_shell_only_through_the_environment(self):
        for path in WORKFLOWS.glob("*.yml"):
            for line in path.read_text().splitlines():
                if "${{ inputs." in line:
                    self.assertRegex(line, r"^\s+[A-Z_]+: \$\{\{ inputs\.[a-z_]+ \}\}$", (path.name, line))

    def test_the_months_edition_runs_each_evening_after_the_watch_or_by_hand(self):
        body = text("edition.yml")
        self.assertEqual(re.findall(r"(?m)^  ([a-z_]+):$", body[body.index("\non:\n"):body.index("\npermissions:\n")]), ["schedule", "workflow_dispatch"])
        watch, evening = (re.search(r'cron: "(\d+) (\d+) \* \* \*"', text(name)).groups() for name in ("data-watch.yml", "edition.yml"))
        self.assertEqual(watch[1], evening[1])                          # the same hour,
        self.assertGreaterEqual(int(evening[0]) - int(watch[0]), 20)    # with time for the watch to finish and save its record
        self.assertNotIn("gh workflow run", text("data-watch.yml"))     # the watch starts nothing: its record is read

    def test_the_months_edition_goes_on_only_when_a_month_is_due_and_may_write_only_a_branch_a_pull_request_and_an_issue(self):
        body = text("edition.yml")
        self.assertIn("\npermissions:\n  contents: read\n", body)
        self.assertEqual(re.findall(r"(?m)^      ([a-z-]+): write", body), ["contents", "pull-requests", "issues"])
        self.assertNotIn("git push", body)          # the script pushes the proposal's branch, and nothing pushes to main
        steps = [step for step in body.split("\n      - name: ")[1:]]
        names = [step.splitlines()[0] for step in steps]
        self.assertEqual(names, ["Get the code", "Get the watch's record", "See whether a month is due", "Install Jinja2", "Run the tests",
                                 "Fetch the typefaces", "Ask where each project serves its previews",
                                 "Get the day's pull and see whether it holds a new month", "Upload the proposal's two previews",
                                 "Open the pull request", "Tell the owner the month's edition is failing"])
        self.assertIn("run: scripts/is_a_month_due.sh record/checks.csv", steps[2])
        for step in steps[3:8]:         # nothing is installed, tested or asked of the city or the host unless a month is due
            self.assertIn("if: ${{ steps.due.outputs.due == 'true' }}", step, step.splitlines()[0])
        for step in steps[8:10]:        # and nothing is uploaded or opened unless the pull is proposed
            self.assertIn("if: ${{ steps.month.outputs.propose == 'True' }}", step, step.splitlines()[0])
        # The pull request is given each site's preview addresses, from the file the upload of each project leaves.
        self.assertIn('ADDRESSES="$RUNNER_TEMP/addresses-sazips.txt" SPANISH_ADDRESSES="$RUNNER_TEMP/addresses-$SPANISH_PROJECT.txt" \\\n'
                      '            scripts/open_proposal.sh "$RUNNER_TEMP/notes"', steps[9])
        self.assertLess(names.index("Run the tests"), names.index("Get the day's pull and see whether it holds a new month"))
        self.assertIn("if: ${{ failure() && github.event_name == 'schedule' }}", steps[10])

    def test_the_rebuild_runs_when_the_record_changes_on_main_and_may_write_nothing(self):
        body = text("publish.yml")
        # It runs when the record changes on main, and when an entry of the corrections log written by hand is merged:
        # a correction is on the site only once the site is built again. Since December 9, 2026 it runs too when a
        # merge changes what the site is built from. Nothing else starts it but the owner, by hand.
        self.assertIn('  push:\n    branches: [main]\n    paths:\n      - "published/site.toml"\n      - "published/entries/**"\n'
                      '      - "sazips/**"\n      - "design/logo/**"\n      - "requirements-site.txt"\n      - ".github/workflows/publish.yml"\n'
                      '  workflow_dispatch:\n', body)
        self.assertNotIn(": write", body)
        self.assertIn('day="$(python3 -m sazips.published snapshot)"', body)
        self.assertIn('--bucket "$BUCKET" --day "$day" --all', body)

    def test_the_rebuild_publishes_from_main_and_stops_at_once_anywhere_else(self):
        """Since launch. Started by hand on another branch it would build for half an hour and then be refused the upload, so
        its first step refuses it. The upload script refuses it too: this step only saves the half hour."""
        steps = text("publish.yml").split("\n      - name: ")[1:]
        self.assertTrue(steps[0].startswith("Publish from main only\n        if: ${{ github.ref != 'refs/heads/main' }}\n"), steps[0][:120])
        self.assertIn("exit 1", steps[0])
        self.assertEqual([step.splitlines()[0] for step in steps][-1], "Publish the two sites")

    def test_a_merge_that_changes_what_the_site_is_built_from_rebuilds_it(self):
        """The owner's choice of December 9, 2026. Until then a fix to a page reached the site only with the next month."""
        body = text("publish.yml")
        on = body.split("\non:\n")[1].split("\npermissions:")[0]
        self.assertEqual(re.findall(r"(?m)^  (\w+):", on), ["push", "workflow_dispatch"])        # a merge or the owner, and never a pull request
        self.assertIn("    branches: [main]\n", on)
        paths = re.findall(r'(?m)^      - "([^"]+)"$', on)
        covered = lambda path: any(path == each or (each.endswith("/**") and str(path).startswith(each[:-2])) for each in paths)
        # Everything in the repository that a build reads: the builder's own folder, with the strings and the maps,
        # the marks, the published record with its notes' entries, and what is installed to build with.
        package = Path(site.__file__).parent.parent
        for read in (package / "sentences.py", package / "strings" / "en.toml", package / "strings" / "es.toml", Path(site.__file__),
                     package / "site" / "static" / "site.css", package / "site" / "data" / "zip_shapes.json", site.LOGO / "share.png",
                     site.ENTRIES / "2026-12-09-a-few-words.toml", REPO / "published" / "site.toml", REPO / "requirements-site.txt"):
            with self.subTest(read=read):
                self.assertTrue(covered(read.relative_to(REPO).as_posix()), read)
        # The typefaces are named in the job itself, so a change to it rebuilds too.
        self.assertIn("FONTS: >-\n", body)
        self.assertTrue(covered(".github/workflows/publish.yml"))
        # What changes no page starts nothing: the spec, the tests, the mockups, the watch, the other jobs.
        for unread in ("docs/spec.md", "README.md", "CLAUDE.md", "tests/test_site.py", "design/mockups/AlmanacFront.dc.html", "design/screens/front.png",
                       "watch/watch.py", "scripts/upload_site.sh", ".github/workflows/tests.yml"):
            with self.subTest(unread=unread):
                self.assertFalse(covered(unread), unread)

    def test_rebuilds_do_not_pile_up_and_none_is_cut_short(self):
        """Merges close together: the run under way finishes, and of those that wait GitHub keeps the newest. A run cut
        short between its two uploads would leave one site new and the other old."""
        self.assertIn("\nconcurrency:\n  group: publish\n  cancel-in-progress: false\n", text("publish.yml"))


# The account's projects are kept in a file, as Cloudflare's tool lists them: making one shows in the next list.
NPX = r'''#!/bin/bash
echo "npx $*" >> "$LOG"
if [ -n "$FAKE_TOKEN_REFUSED" ]; then echo "Authentication error [code: 10000]" >&2; exit 1; fi
case "$*" in
  *"pages project list --json"*) cat "$FAKE_PROJECTS" ;;
  *"pages project create"*)
    if [ -n "$FAKE_CREATE_FAILS" ]; then echo "Authentication error [code: 10000]" >&2; exit 1; fi
    project="$(sed -E 's/.*pages project create ([a-z0-9-]+) .*/\1/' <<<"$*")"
    python3 -c 'import json, sys; path, name, host = sys.argv[1:]; projects = json.load(open(path)); projects.append({"Project Name": name, "Project Domains": host, "Git Provider": "No", "Last Modified": "now"}); json.dump(projects, open(path, "w"))' "$FAKE_PROJECTS" "$project" "${FAKE_NEW_HOST-$project.pages.dev}"
    echo "Successfully created the '$project' project. It will be available at https://$project.pages.dev/ once you create your first deployment." ;;
  *"pages deploy"*)
    if [ -n "$FAKE_DEPLOY_FAILS" ]; then echo "Authentication error" >&2; exit 1; fi
    project="$(sed -E 's/.*--project-name ([a-z0-9-]+) .*/\1/' <<<"$*")"
    host="$(python3 -c 'import json, sys; print(next(d.strip() for p in json.load(open(sys.argv[1])) if p["Project Name"] == sys.argv[2] for d in p["Project Domains"].split(",") if d.strip().endswith(".pages.dev")))' "$FAKE_PROJECTS" "$project")"
    echo "Uploading... (4247/4247)"
    echo "Deployment complete! Take a peek over at https://abc123.$host"
    if [ -z "$FAKE_NO_ALIAS" ]; then echo "Deployment alias URL: https://$FAKE_ALIAS.$host"; fi ;;
esac
'''
ENGLISH_PROJECT = {"Project Name": "sazips", "Project Domains": "sazips.pages.dev, sazips.com", "Git Provider": "No", "Last Modified": "2 days ago"}


class TheReadBack(unittest.TestCase):
    """The job that asks Google to read the Spanish back. It holds the one key that is not Cloudflare's."""

    def test_it_runs_for_a_pull_request_that_touches_the_spanish_or_by_hand_and_never_for_a_fork(self):
        body = text("read-back.yml")
        self.assertEqual(re.findall(r"(?m)^  (\w+):", body.split("\npermissions:")[0].split("\non:\n")[1]), ["workflow_dispatch", "pull_request"])
        paths = re.findall(r'(?m)^      - "([^"]+)"$', body)
        self.assertEqual(sorted(paths), sorted([str(glossary.GLOSSARY.relative_to(REPO)), str(glossary.READINGS.relative_to(REPO)),
                                                str(names.SPANISH.relative_to(REPO)), "sazips/glossary.py", "sazips/names.py",
                                                "sazips/readback.py", ".github/workflows/read-back.yml",
                                                # A sentence is read back filled by the site's own code from the pinned counts,
                                                # so a change to any of these can change what is read.
                                                "sazips/spanish.py", "sazips/sentences.py", "sazips/catalogue.py", "sazips/strings/en.toml",
                                                "tests/fixtures/**"]))
        for path in paths:
            self.assertTrue((REPO / path.removesuffix("/**")).exists(), path)
        self.assertIn("if: ${{ github.event_name != 'pull_request' || github.event.pull_request.head.repo.full_name == github.repository }}", body)

    def test_the_key_reaches_one_step_and_no_other_job(self):
        body = text("read-back.yml")
        step = body.split("      - name: Ask Google")[1].split("      - name:")[0]
        self.assertIn(f"{readback.ENVIRONMENT}: ${{{{ secrets.{readback.ENVIRONMENT} }}}}", step)
        self.assertEqual(body.count("secrets."), 1)
        self.assertIn(f"run: python3 -m sazips.readback --glossary {glossary.GLOSSARY.relative_to(REPO)} --names {names.SPANISH.relative_to(REPO)} "
                      f"--sentences {names.SPANISH.relative_to(REPO)} --record record --held {glossary.READINGS.relative_to(REPO)}\n", step)
        for path in WORKFLOWS.glob("*.yml"):
            if path.name != "read-back.yml":
                self.assertNotIn(readback.ENVIRONMENT, path.read_text(), path.name)

    def test_it_may_write_one_branch_and_nothing_else(self):
        body = text("read-back.yml")
        self.assertIn("\npermissions:\n  contents: read\n", body)
        self.assertEqual(re.findall(r"(?m)^      (\w[\w-]*): write", body), ["contents"])
        self.assertEqual(re.findall(r"git push (.+)", body), ["origin HEAD:read-back"])
        self.assertIn("        with:\n          ref: read-back\n          path: record\n", body)
        self.assertNotIn("gh ", re.sub(r"(?m)^\s*#.*$", "", body))           # it opens no issue and no pull request
        # The record is saved when the asking failed too, so that its status says why.
        self.assertIn("if: ${{ !cancelled() && steps.ask.conclusion != 'skipped' }}", body)


class TheUploadScript(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.root = Path(self.work.name)
        for folder in ("bin", "site", "notes"):
            (self.root / folder).mkdir()
        (self.root / "site" / "index.html").write_text("<html></html>")
        (self.root / "site" / "404.html").write_text("<html></html>")
        (self.root / "site" / "2026-10").mkdir()
        (self.root / "site" / "2026-10" / "index.html").write_text("<html></html>")
        (self.root / "bin" / "npx").write_text(NPX)
        (self.root / "bin" / "npx").chmod(0o755)

    def run_it(self, *arguments, projects=(ENGLISH_PROJECT,), **environment):
        """Run the script against an account that has `projects`. Returns how it ended and what it asked Cloudflare's tool."""
        (self.root / "projects.json").write_text(json.dumps(list(projects)))
        if (self.root / "log").exists():
            (self.root / "log").unlink()
        env = {"PATH": f"{self.root / 'bin'}:/usr/bin:/bin", "LOG": str(self.root / "log"), "RUNNER_TEMP": str(self.root / "notes"),
               "GITHUB_STEP_SUMMARY": str(self.root / "summary"), "FAKE_PROJECTS": str(self.root / "projects.json"), "FAKE_ALIAS": "preview", **environment}
        done = subprocess.run(["bash", str(UPLOAD), *arguments], env=env, capture_output=True, text=True)
        log = (self.root / "log").read_text().splitlines() if (self.root / "log").exists() else []
        return done, log

    def asked(self, log):
        """What Cloudflare's tool was asked, without the tool's own name and version."""
        return [line.split(" ", 3)[3] for line in log]

    def test_a_site_is_uploaded_under_the_name_given_with_a_header_that_keeps_search_engines_off(self):
        done, log = self.run_it(str(self.root / "site"), "edition-2026-11", FAKE_ALIAS="edition-2026-11")
        self.assertEqual(done.returncode, 0, done.stderr)
        version = re.search(r"wrangler@\d+\.\d+\.\d+", UPLOAD.read_text())[0]
        self.assertEqual(log, [f"npx --yes {version} pages project list --json",
                               f"npx --yes {version} pages deploy {self.root / 'site'} --project-name sazips --branch edition-2026-11"])
        self.assertEqual((self.root / "site" / "_headers").read_text(), "/*\n  X-Robots-Tag: noindex\n")
        self.assertEqual((self.root / "notes" / "addresses-sazips.txt").read_text().split(),
                         ["https://abc123.sazips.pages.dev", "https://edition-2026-11.sazips.pages.dev"])
        summary = (self.root / "summary").read_text()
        self.assertIn("- 4 files in the site. Cloudflare's free plan allows 20,000.", summary)
        self.assertIn("The preview, under the name `edition-2026-11` in the project `sazips`. Anyone with the address can open it:", summary)
        self.assertIn("- https://edition-2026-11.sazips.pages.dev", summary)
        self.assertIn('Uploaded to the project "sazips": https://edition-2026-11.sazips.pages.dev', done.stderr)

    def test_the_spanish_site_goes_to_a_project_of_its_own_and_leaves_its_own_addresses(self):
        spanish = {"Project Name": "sazips-es", "Project Domains": "sazips-es.pages.dev"}
        done, log = self.run_it(str(self.root / "site"), "preview", projects=(ENGLISH_PROJECT, spanish), PROJECT="sazips-es")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.asked(log), ["pages project list --json", f"pages deploy {self.root / 'site'} --project-name sazips-es --branch preview"])
        self.assertEqual((self.root / "notes" / "addresses-sazips-es.txt").read_text().split(),
                         ["https://abc123.sazips-es.pages.dev", "https://preview.sazips-es.pages.dev"])
        self.assertFalse((self.root / "notes" / "addresses-sazips.txt").exists())          # the English site's upload leaves its own
        self.assertIn("in the project `sazips-es`", (self.root / "summary").read_text())
        # A project whose own address is not its name: the preview is checked at the address Cloudflare lists, never at one made from the name.
        other = {"Project Name": "sazips-es", "Project Domains": "es.sazips.com, sazips-es-7k2.pages.dev"}
        done, _ = self.run_it(str(self.root / "site"), "preview", projects=(ENGLISH_PROJECT, other), PROJECT="sazips-es")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('Uploaded to the project "sazips-es": https://preview.sazips-es-7k2.pages.dev', done.stderr)

    def test_an_upload_that_is_not_where_the_other_sites_pages_were_told_fails(self):
        """A preview's address is its name and its project's own address: the other site's pages were built with it. If Cloudflare
        puts the upload anywhere else, their link opens nothing, and the run must be looked at."""
        done, _ = self.run_it(str(self.root / "site"), "edition-2026-11", FAKE_ALIAS="edition-2026-1")       # another name
        self.assertEqual(done.returncode, 1)
        self.assertIn('The upload to the project "sazips" is at https://edition-2026-1.sazips.pages.dev, not at https://edition-2026-11.sazips.pages.dev, '
                      "where the other site's pages were told it would be.", done.stderr)
        self.assertIn("- https://edition-2026-1.sazips.pages.dev", (self.root / "summary").read_text())      # the summary still says where it went

    def test_when_cloudflares_tool_does_not_say_where_the_upload_is_the_run_is_warned_and_goes_on(self):
        """The tool names the preview's address only once Cloudflare confirms the upload, and stops asking after half a minute. An
        upload it could not confirm is most often fine, so the run goes on, with the address to open."""
        done, _ = self.run_it(str(self.root / "site"), "preview", FAKE_NO_ALIAS="1")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('Cloudflare\'s tool did not say where it put the upload named "preview" in the project "sazips". '
                      "It should be at https://preview.sazips.pages.dev: open it to see.", done.stderr)
        self.assertNotIn("Uploaded to the project", done.stderr)
        self.assertEqual((self.root / "notes" / "addresses-sazips.txt").read_text().split(), ["https://abc123.sazips.pages.dev"])

    def test_asked_for_its_host_it_says_where_the_projects_previews_are_served_and_nothing_else(self):
        done, log = self.run_it("--host")
        self.assertEqual((done.returncode, done.stdout), (0, "sazips.pages.dev\n"))            # the project's own address, never a domain pointed at it
        self.assertEqual(self.asked(log), ["pages project list --json"])
        self.assertIn('Previews of the project "sazips" are served under sazips.pages.dev.', done.stderr)
        self.assertFalse((self.root / "site" / "_headers").exists())
        # A project whose own address is not its name: Cloudflare gives a taken name a suffix. And a domain pointed at the
        # project may be listed before it.
        for domains in ("sazips-es-7k2.pages.dev, es.sazips.com", "es.sazips.com, sazips-es-7k2.pages.dev"):
            other = {"Project Name": "sazips-es", "Project Domains": domains}
            done, _ = self.run_it("--host", projects=(ENGLISH_PROJECT, other), PROJECT="sazips-es")
            self.assertEqual(done.stdout, "sazips-es-7k2.pages.dev\n", domains)

    def test_asked_for_its_host_it_makes_the_project_when_the_account_has_none(self):
        done, log = self.run_it("--host", PROJECT="sazips-es")
        self.assertEqual((done.returncode, done.stdout), (0, "sazips-es.pages.dev\n"))         # what the tool says as it makes one is kept off the answer
        self.assertEqual(self.asked(log), ["pages project list --json", "pages project create sazips-es --production-branch main", "pages project list --json"])
        self.assertEqual([project["Project Name"] for project in json.loads((self.root / "projects.json").read_text())], ["sazips", "sazips-es"])
        # Cloudflare gave it another address than its name: the answer is the address, read back from the list.
        done, _ = self.run_it("--host", PROJECT="sazips-es", FAKE_NEW_HOST="sazips-es-7k2.pages.dev")
        self.assertEqual(done.stdout, "sazips-es-7k2.pages.dev\n")

    def test_a_project_that_cannot_be_made_or_has_no_address_of_its_own_stops_it_and_answers_nothing(self):
        for told in ({"FAKE_CREATE_FAILS": "1"}, {"FAKE_NEW_HOST": ""}, {"FAKE_NEW_HOST": "es.sazips.com"}, {"FAKE_TOKEN_REFUSED": "1"}):
            with self.subTest(told=told):
                done, _ = self.run_it("--host", PROJECT="sazips-es", **told)
                self.assertNotEqual(done.returncode, 0)
                self.assertEqual(done.stdout, "")                                               # a step that reads the answer reads none
        done, _ = self.run_it("--host", PROJECT="sazips-es", FAKE_NEW_HOST="es.sazips.com")
        self.assertIn('refused: Cloudflare lists no address ending in .pages.dev for the project "sazips-es"', done.stderr)
        # A token Cloudflare refuses stops it at the first question: it does not go on to try to make a project.
        done, log = self.run_it("--host", PROJECT="sazips-es", FAKE_TOKEN_REFUSED="1")
        self.assertEqual(self.asked(log), ["pages project list --json"])
        done, log = self.run_it(str(self.root / "site"), "preview", FAKE_TOKEN_REFUSED="1")
        self.assertEqual((done.returncode != 0, self.asked(log)), (True, ["pages project list --json"]))
        # An upload stops there too, before anything is sent.
        done, log = self.run_it(str(self.root / "site"), "preview", projects=({"Project Name": "sazips", "Project Domains": "sazips.com"},))
        self.assertEqual(done.returncode, 1)
        self.assertNotIn("deploy", " ".join(log))

    def test_run_by_github_what_it_says_is_a_note_on_the_run(self):
        done, _ = self.run_it("--host", GITHUB_ACTIONS="true")
        self.assertEqual(done.stdout, "sazips.pages.dev\n")                                    # the note is not in the answer
        self.assertIn('::notice::Previews of the project "sazips" are served under sazips.pages.dev.', done.stderr)
        done, _ = self.run_it("--check", GITHUB_ACTIONS="true")
        self.assertEqual(done.stdout, '::notice::Cloudflare accepted the token. Previews of the project "sazips" are served under sazips.pages.dev.\n')
        done, _ = self.run_it(str(self.root / "site"), "preview", GITHUB_ACTIONS="true")
        self.assertIn('\n::notice::Uploaded to the project "sazips": https://preview.sazips.pages.dev\n', done.stdout)
        done, _ = self.run_it(str(self.root / "site"), "preview", FAKE_NO_ALIAS="1", GITHUB_ACTIONS="true")
        self.assertIn("\n::warning::Cloudflare's tool did not say where it put the upload named", done.stdout)
        done, _ = self.run_it(str(self.root / "site"), "preview", FAKE_ALIAS="other", GITHUB_ACTIONS="true")
        self.assertIn('\n::error::The upload to the project "sazips" is at https://other.sazips.pages.dev, not at https://preview.sazips.pages.dev', done.stdout)
        for arguments in (("--host",), ("--check",), (str(self.root / "site"), "preview")):   # and away from GitHub there is no note at all
            done, _ = self.run_it(*arguments)
            self.assertNotIn("::", done.stdout + done.stderr)

    def test_a_preview_cannot_take_the_name_of_the_branch_the_sites_own_address_serves(self):
        for environment in ({}, self.ON_MAIN):         # not even from the run that may publish: publishing is a step of its own
            done, log = self.run_it(str(self.root / "site"), "main", **environment)
            self.assertEqual((done.returncode, log), (2, []))
            self.assertIn('refused: "main" is the branch the site\'s own address serves. A preview cannot take its name: publishing is --publish.', done.stderr)
            self.assertFalse((self.root / "site" / "_headers").exists())

    # ---- publishing, since launch: the rebuild that follows a merge, and no other job

    ON_MAIN = {"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/heads/main", "FAKE_NO_ALIAS": "1"}    # Cloudflare's tool names no alias for that branch

    def test_published_a_site_goes_to_the_branch_the_projects_own_address_serves(self):
        done, log = self.run_it("--publish", str(self.root / "site"), **self.ON_MAIN)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.asked(log), ["pages project list --json", f"pages deploy {self.root / 'site'} --project-name sazips --branch main"])
        summary = (self.root / "summary").read_text()
        self.assertIn("Published to the project `sazips`. It is served at https://sazips.pages.dev and at the domain that points to the project. This upload's own address:", summary)
        self.assertIn("- https://abc123.sazips.pages.dev", summary)
        self.assertNotIn("preview", summary)
        said = 'Published the project "sazips": it is served at https://sazips.pages.dev and at the domain that points to the project.'
        self.assertIn(said, done.stderr)
        self.assertIn(f"::notice::{said}", done.stdout)
        self.assertNotIn("warning", done.stdout + done.stderr)              # that the tool names no alias is as it should be

    def test_a_published_site_may_be_listed_by_search_engines_at_its_own_domain_and_nowhere_else(self):
        self.run_it("--publish", str(self.root / "site"), **self.ON_MAIN)
        headers = (self.root / "site" / "_headers").read_text()
        # The project's own address at the host, and each upload's own, serve the same pages: those are kept out.
        self.assertEqual(headers, "https://:project.pages.dev/*\n  X-Robots-Tag: noindex\n\nhttps://:version.:project.pages.dev/*\n  X-Robots-Tag: noindex\n")
        self.assertNotIn("\n/*", "\n" + headers)                             # no rule for every address, which a preview has

    def test_the_spanish_site_is_published_to_its_own_project(self):
        spanish = {"Project Name": "sazips-es", "Project Domains": "sazips-es.pages.dev"}
        done, log = self.run_it("--publish", str(self.root / "site"), projects=(ENGLISH_PROJECT, spanish), PROJECT="sazips-es", **self.ON_MAIN)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("--project-name sazips-es --branch main", log[-1])
        self.assertIn('Published the project "sazips-es": it is served at https://sazips-es.pages.dev', done.stderr)

    def test_only_githubs_run_on_main_publishes(self):
        """Nothing reaches the site that the owner has not merged. A run started by hand on another branch, a run for a
        pull request, and a person at a keyboard are each refused before Cloudflare is asked anything."""
        for environment in ({}, {"GITHUB_ACTIONS": "true"}, {"GITHUB_REF": "refs/heads/main"}, {"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/heads/launch"},
                            {"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/pull/100/merge"}, {"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/heads/main2"},
                            {"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/tags/main"}):
            with self.subTest(environment=environment):
                done, log = self.run_it("--publish", str(self.root / "site"), **environment)
                self.assertEqual((done.returncode, log), (2, []))
                self.assertIn('refused: a site is published only by GitHub\'s run on "main", so that nothing is published that is not merged.', done.stderr)
                self.assertFalse((self.root / "site" / "_headers").exists())

    def test_published_a_site_takes_no_name(self):
        done, log = self.run_it("--publish", str(self.root / "site"), "staging", **self.ON_MAIN)
        self.assertEqual((done.returncode, log), (2, []))
        self.assertIn("refused: --publish takes the built site and nothing else.", done.stderr)

    def test_what_is_published_must_be_a_built_site_with_its_not_found_page(self):
        done, log = self.run_it("--publish", str(self.root / "notes"), **self.ON_MAIN)
        self.assertEqual((done.returncode, log), (2, []))
        (self.root / "site" / "404.html").unlink()
        done, log = self.run_it("--publish", str(self.root / "site"), **self.ON_MAIN)
        self.assertEqual((done.returncode, log), (2, []))
        self.assertIn("holds no 404.html", done.stderr)

    def test_a_publish_that_fails_fails_the_script(self):
        done, _ = self.run_it("--publish", str(self.root / "site"), FAKE_DEPLOY_FAILS="1", **self.ON_MAIN)
        self.assertNotEqual(done.returncode, 0)
        self.assertNotIn("Published", done.stdout + done.stderr)

    def test_a_preview_is_what_it_was(self):
        """The step that publishes changes nothing for a preview: its name, its header and where it is looked for."""
        done, log = self.run_it(str(self.root / "site"), "staging", FAKE_ALIAS="staging", **{**self.ON_MAIN, "FAKE_NO_ALIAS": ""})
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("--project-name sazips --branch staging", log[-1])
        self.assertEqual((self.root / "site" / "_headers").read_text(), "/*\n  X-Robots-Tag: noindex\n")
        self.assertIn('Uploaded to the project "sazips": https://staging.sazips.pages.dev', done.stderr)

    def test_a_name_that_cannot_name_a_preview_is_refused(self):
        for name in ("Main", "MAIN", "a_b", "-x", "x-", "a b", "edition/2026-11", "x" * 29, "main "):
            with self.subTest(name=name):
                done, log = self.run_it(str(self.root / "site"), name)
                self.assertEqual((done.returncode, log), (2, []))

    def test_a_folder_that_is_not_a_built_site_is_refused(self):
        done, log = self.run_it(str(self.root / "notes"), "preview")
        self.assertEqual((done.returncode, log), (2, []))
        self.assertIn("holds no index.html", done.stderr)

    def test_a_site_with_no_not_found_page_is_refused(self):
        # Cloudflare answers every wrong address of such a site with its first page, as if the address were right.
        (self.root / "site" / "404.html").unlink()
        done, log = self.run_it(str(self.root / "site"), "preview")
        self.assertEqual((done.returncode, log), (2, []))
        self.assertIn("holds no 404.html", done.stderr)
        self.assertFalse((self.root / "site" / "_headers").exists())

    def test_the_project_is_made_only_when_it_is_missing(self):
        done, log = self.run_it(str(self.root / "site"), "preview", projects=())
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual([line.split("pages ")[1].split(" ")[0:2] for line in log],
                         [["project", "list"], ["project", "create"], ["project", "list"], ["deploy", str(self.root / "site")]])
        self.assertIn("pages project create sazips --production-branch main", log[1])
        _, log = self.run_it(str(self.root / "site"), "preview", projects=({"Project Name": "sazips-old", "Project Domains": "sazips-old.pages.dev"},
                                                                          {"Project Name": "old", "Project Domains": "sazips.pages.dev"}))
        self.assertIn("project create", log[1])       # another project whose name, or whose address, only holds this one's name is not this one

    def test_an_upload_that_fails_fails_the_script(self):
        done, _ = self.run_it(str(self.root / "site"), "preview", FAKE_DEPLOY_FAILS="1")
        self.assertNotEqual(done.returncode, 0)

    def test_the_check_only_asks_whether_the_token_is_accepted_and_makes_nothing(self):
        done, log = self.run_it("--check")
        self.assertEqual(done.returncode, 0)
        self.assertEqual(self.asked(log), ["pages project list --json"])
        self.assertIn('Cloudflare accepted the token. Previews of the project "sazips" are served under sazips.pages.dev.', done.stderr)
        # A project the account does not have is said to be missing, and is not made: the check changes nothing.
        done, log = self.run_it("--check", PROJECT="sazips-es")
        self.assertEqual(done.returncode, 0)
        self.assertEqual(self.asked(log), ["pages project list --json"])
        self.assertIn('The account has no project named "sazips-es" yet: the first run that uploads makes it.', done.stderr)
        self.assertEqual([project["Project Name"] for project in json.loads((self.root / "projects.json").read_text())], ["sazips"])
        done, _ = self.run_it("--check", FAKE_TOKEN_REFUSED="1")
        self.assertNotEqual(done.returncode, 0)
        self.assertNotIn("accepted", done.stderr)


GH = r'''#!/bin/bash
echo "gh $*" >> "$LOG"
case "$1 $2" in
  "pr list") echo "$FAKE_OPEN_NUMBER" ;;
  "pr create")
    while [ $# -gt 0 ]; do if [ "$1" = "--body-file" ]; then cp "$2" "$LOG.body"; fi; shift; done
    echo "https://github.com/MrZoller/sa-zips/pull/41" ;;
  "pr edit")
    while [ $# -gt 0 ]; do if [ "$1" = "--body-file" ]; then cp "$2" "$LOG.body"; fi; shift; done ;;
  "pr view") echo "https://github.com/MrZoller/sa-zips/pull/$3" ;;
esac
'''


DUE_GH = r'''#!/bin/bash
echo "gh $*" >> "$LOG"
filter=""
previous=""
for word in "$@"; do if [ "$previous" = "--jq" ]; then filter="$word"; fi; previous="$word"; done
case "$1 $2" in
  "issue list") echo "$FAKE_ISSUES" | jq -r "$filter" ;;
  "pr list") echo "$FAKE_PRS" | jq -r "$filter" ;;
esac
'''


class TheEveningsQuestion(unittest.TestCase):
    '''scripts/is_a_month_due.sh, with the real question (sazips/published.py) and a stand-in for GitHub.'''

    HEADER = "checked_at,file,result,rows,first_record,last_record,months,cells,cells_changed,cells_new,cells_gone,months_new,city_last_modified,stamp_in_file,note"

    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.root = Path(self.work.name)
        (self.root / "bin").mkdir()
        (self.root / "bin" / "gh").write_text(DUE_GH)
        (self.root / "bin" / "gh").chmod(0o755)
        (self.root / "site.toml").write_text(monthly.Published("2026-11-30", "2026-10").text())
        self.watch_read("2026-11-30")

    def watch_read(self, last):
        lines = [f"2026-12-04T23:20:04Z,{name},ok,1,2023-01-01,{last},46,2880,0,0,0,,,," for name in ("offenses", "calls")]
        (self.root / "checks.csv").write_text("\n".join([self.HEADER, *lines]) + "\n")

    def ask(self, **environment):
        env = {"PATH": f"{self.root / 'bin'}:{os.environ['PATH']}", "LOG": str(self.root / "log"), "GH_TOKEN": "a-token", "GITHUB_REPOSITORY": "MrZoller/sa-zips",
               "FAILING": "The month's edition is failing", "RECORD": str(self.root / "site.toml"), "GITHUB_OUTPUT": str(self.root / "output"),
               "GITHUB_STEP_SUMMARY": str(self.root / "summary"), "FAKE_ISSUES": "[]", "FAKE_PRS": "[]", **environment}
        done = subprocess.run(["bash", str(REPO / "scripts" / "is_a_month_due.sh"), str(self.root / "checks.csv")], cwd=REPO, env=env, capture_output=True, text=True)
        log = (self.root / "log").read_text().splitlines() if (self.root / "log").exists() else []
        output = (self.root / "output").read_text().split() if (self.root / "output").exists() else []
        for name in ("log", "output"):
            (self.root / name).unlink(missing_ok=True)
        return done, output, log

    def test_a_month_that_is_due_with_nothing_in_its_way_goes_on(self):
        done, output, log = self.ask()
        self.assertEqual((done.returncode, output), (0, ["due=true"]), done.stderr)
        self.assertIn("2026-11 is due: the offenses file runs to 2026-11-30 and the calls file to 2026-11-30", done.stdout)
        self.assertEqual([line.split()[1:3] for line in log], [["issue", "list"], ["pr", "list"]])
        self.assertIn("### The month's edition\n\n2026-11 is due:", (self.root / "summary").read_text())

    def test_when_no_month_is_due_it_stops_and_asks_github_nothing(self):
        self.watch_read("2026-10-31")
        done, output, log = self.ask()
        self.assertEqual((done.returncode, output, log), (0, ["due=false"], []))
        self.assertIn("No month is due:", done.stdout)

    def test_an_open_issue_from_a_failed_run_holds_it_back(self):
        done, output, log = self.ask(FAKE_ISSUES='[{"number": 52}]')
        self.assertEqual((done.returncode, output), (0, ["due=false"]))
        self.assertIn("Issue #52 says an earlier run failed. Nothing is done until that issue is closed.", done.stdout)
        self.assertIn("in:title \"The month's edition is failing\"", log[0])
        self.assertEqual(len(log), 1)

    def test_an_open_pull_request_for_the_month_holds_it_back_and_one_for_another_month_does_not(self):
        done, output, _ = self.ask(FAKE_PRS='[{"number": 40, "headRefName": "a-fix"}, {"number": 41, "headRefName": "edition/2026-11/2026-12-04"}]')
        self.assertEqual((done.returncode, output), (0, ["due=false"]))
        self.assertIn("Pull request #41 already proposes 2026-11. Nothing more is done until it is merged or closed.", done.stdout)
        done, output, _ = self.ask(FAKE_PRS='[{"number": 39, "headRefName": "edition/2026-10/2026-11-30"}, {"number": 40, "headRefName": "a-fix"}]')
        self.assertEqual((done.returncode, output), (0, ["due=true"]))

    def test_started_by_hand_it_goes_on_without_asking_anything(self):
        self.watch_read("2026-10-31")
        done, output, log = self.ask(BY_HAND="true", FAKE_ISSUES='[{"number": 52}]')
        self.assertEqual((done.returncode, output, log), (0, ["due=true"], []))
        self.assertIn("Started by hand.", done.stdout)

    def test_a_record_it_cannot_read_fails_the_step(self):
        (self.root / "checks.csv").unlink()
        done, output, log = self.ask()
        self.assertEqual((done.returncode, output, log), (1, [], []))
        self.assertIn("cannot be read as the watch's record", done.stderr)


def git(*arguments, cwd):
    done = subprocess.run(["git", "-c", "user.name=A test", "-c", "user.email=test@example.invalid", "-c", "init.defaultBranch=main", *arguments],
                          cwd=cwd, capture_output=True, text=True)
    if done.returncode:
        raise AssertionError(done.stderr)
    return done.stdout.strip()


class TheScriptThatOpensThePullRequest(unittest.TestCase):
    """A repository on this machine stands in for GitHub's. The monthly job has changed published/ in the working tree."""

    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.root = Path(self.work.name)
        self.origin, self.tree, self.notes = self.root / "origin.git", self.root / "tree", self.root / "notes"
        for folder in (self.root / "bin", self.notes, self.tree / "published"):
            folder.mkdir(parents=True)
        (self.root / "bin" / "gh").write_text(GH)
        (self.root / "bin" / "gh").chmod(0o755)
        git("init", "--bare", "--quiet", str(self.origin), cwd=self.root)
        git("init", "--quiet", cwd=self.tree)
        (self.tree / monthly.RECORD).write_text(monthly.Published("2026-11-30", "2026-10").text())
        (self.tree / "README.md").write_text("the code\n")
        git("add", "-A", cwd=self.tree)
        git("commit", "--quiet", "-m", "main as it stands", cwd=self.tree)
        git("remote", "add", "origin", str(self.origin), cwd=self.tree)
        git("push", "--quiet", "origin", "main", cwd=self.tree)
        self.main = git("rev-parse", "main", cwd=self.tree)
        self.proposed()

    def proposed(self, propose=True, snapshot="2026-12-03"):
        """What `python -m sazips.monthly` leaves: three files changed under published/, and the notes."""
        if propose:
            (self.tree / monthly.RECORD).write_text(monthly.Published(snapshot, "2026-11").text())
            (self.tree / monthly.REVISIONS).mkdir(exist_ok=True)
            (self.tree / monthly.REVISIONS / f"{snapshot}.json").write_text('{"new_months": ["2026-11"]}\n')
            (self.tree / monthly.REVISIONS / f"{snapshot}.csv").write_text("table,month,row,before,after\n")
        (self.tree / "scratch.txt").write_text("left by the build, and not part of the proposal\n")
        (self.notes / "proposal.json").write_text(json.dumps({"propose": propose, "branch": f"edition/2026-11/{snapshot}", "title": "The November 2026 edition"}))
        (self.notes / "body.md").write_text(f"Records through November 30.\n\n{monthly.PREVIEW_MARK}\n\n## November 2026 on the front page\n")
        (self.notes / "commit.txt").write_text("The November 2026 edition\n\nBuild the site from the pull of 2026-12-03.\n")
        (self.notes / "addresses.txt").write_text("https://abc123.sazips.pages.dev\nhttps://edition-2026-11.sazips.pages.dev\n")
        (self.notes / "spanish.txt").write_text("https://def456.sazips-es.pages.dev\nhttps://edition-2026-11.sazips-es.pages.dev\n")

    def run_it(self, **environment):
        env = {"PATH": f"{self.root / 'bin'}:/usr/bin:/bin", "LOG": str(self.root / "log"), "HOME": str(self.root), "GH_TOKEN": "a-token",
               "GITHUB_REPOSITORY": "MrZoller/sa-zips", "OWNER": "MrZoller", "ADDRESSES": str(self.notes / "addresses.txt"),
               "GITHUB_STEP_SUMMARY": str(self.root / "summary"), "FAKE_OPEN_NUMBER": "", **environment}
        done = subprocess.run(["bash", str(OPEN), str(self.notes)], cwd=self.tree, env=env, capture_output=True, text=True)
        log = (self.root / "log").read_text().splitlines() if (self.root / "log").exists() else []
        return done, log

    def on_github(self, *arguments):
        return git(*arguments, cwd=self.origin)

    def test_the_proposal_is_committed_on_its_own_branch_and_a_pull_request_is_opened(self):
        done, log = self.run_it()
        self.assertEqual(done.returncode, 0, done.stderr)
        branch = "edition/2026-11/2026-12-03"
        self.assertEqual(self.on_github("rev-parse", "main"), self.main)                     # main is as it was
        self.assertEqual(self.on_github("rev-parse", f"{branch}~1"), self.main)              # one commit, on top of main
        self.assertEqual(sorted(self.on_github("diff", "--name-only", "main", branch).splitlines()),
                         ["published/revisions/2026-12-03.csv", "published/revisions/2026-12-03.json", "published/site.toml"])   # and nothing the build left lying about
        self.assertEqual(self.on_github("log", "-1", "--format=%an <%ae>|%s", branch),
                         "github-actions[bot] <41898282+github-actions[bot]@users.noreply.github.com>|The November 2026 edition")
        self.assertEqual(log[0], f"gh pr list --repo MrZoller/sa-zips --head {branch} --state open --json number --jq .[0].number // empty")
        self.assertTrue(log[1].startswith(f"gh pr create --repo MrZoller/sa-zips --base main --head {branch} --title The November 2026 edition --body-file "))
        self.assertIn("--assignee MrZoller", log[1])
        self.assertEqual(len(log), 2)
        body = (self.root / "log.body").read_text()
        self.assertNotIn(monthly.PREVIEW_MARK, body)
        self.assertIn("Anyone with the address can open it:\n\n- https://abc123.sazips.pages.dev\n- https://edition-2026-11.sazips.pages.dev\n", body)
        self.assertNotIn("Spanish", body)               # no Spanish preview was named
        self.assertIn("The pull request: https://github.com/MrZoller/sa-zips/pull/41", (self.root / "summary").read_text())

    def test_the_pull_request_gives_the_spanish_previews_addresses_under_the_english_ones(self):
        done, _ = self.run_it(SPANISH_ADDRESSES=str(self.notes / "spanish.txt"))
        self.assertEqual(done.returncode, 0, done.stderr)
        body = (self.root / "log.body").read_text()
        self.assertIn("The preview of the whole site as it would be rebuilt. Anyone with the address can open it:\n\n"
                      "- https://abc123.sazips.pages.dev\n- https://edition-2026-11.sazips.pages.dev\n\n"
                      "The same in Spanish:\n\n- https://def456.sazips-es.pages.dev\n- https://edition-2026-11.sazips-es.pages.dev\n", body)
        # With no address recorded for the English preview, the body says so and names no Spanish one alone.
        self.setUp()
        done, _ = self.run_it(ADDRESSES=str(self.notes / "none.txt"), SPANISH_ADDRESSES=str(self.notes / "spanish.txt"))
        body = (self.root / "log.body").read_text()
        self.assertIn("No preview address was recorded for this run.", body)
        self.assertNotIn("Spanish", body)

    def test_run_again_for_the_same_pull_it_brings_the_open_pull_request_up_to_date(self):
        self.run_it()
        (self.root / "log").unlink()
        first = self.on_github("rev-parse", "edition/2026-11/2026-12-03")
        git("switch", "--quiet", "--detach", "main", cwd=self.tree)        # a fresh run starts from main again
        git("branch", "--quiet", "-D", "edition/2026-11/2026-12-03", cwd=self.tree)
        self.proposed()
        done, log = self.run_it(FAKE_OPEN_NUMBER="41")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.on_github("rev-parse", "edition/2026-11/2026-12-03"), first)      # the branch on GitHub is not rewritten
        self.assertEqual([line.split()[1:3] for line in log], [["pr", "list"], ["pr", "edit"], ["pr", "view"]])
        self.assertIn("Brought pull request #41 up to date", done.stdout)

    def test_a_branch_already_on_github_that_proposes_something_else_is_left_alone(self):
        self.run_it()
        (self.root / "log").unlink()
        git("switch", "--quiet", "--detach", "main", cwd=self.tree)
        git("branch", "--quiet", "-D", "edition/2026-11/2026-12-03", cwd=self.tree)
        self.proposed()
        (self.tree / monthly.REVISIONS / "2026-12-03.json").write_text('{"new_months": ["2026-11"], "something": "else"}\n')
        first = self.on_github("rev-parse", "edition/2026-11/2026-12-03")
        done, log = self.run_it(FAKE_OPEN_NUMBER="41")
        self.assertEqual((done.returncode, log), (1, []))
        self.assertIn("is already on GitHub and proposes something else", done.stderr)
        self.assertEqual(self.on_github("rev-parse", "edition/2026-11/2026-12-03"), first)

    def test_with_nothing_proposed_nothing_is_committed_pushed_or_opened(self):
        git("checkout", "--quiet", "--", "published", cwd=self.tree)
        self.proposed(propose=False)
        done, log = self.run_it()
        self.assertEqual((done.returncode, log), (0, []))
        self.assertEqual(self.on_github("for-each-ref", "--format=%(refname)"), "refs/heads/main")

    def test_a_proposal_that_changes_nothing_under_published_is_refused(self):
        git("checkout", "--quiet", "--", "published", cwd=self.tree)
        for name in ("2026-12-03.json", "2026-12-03.csv"):
            (self.tree / monthly.REVISIONS / name).unlink()
        done, log = self.run_it()
        self.assertEqual((done.returncode, log), (1, []))
        self.assertEqual(self.on_github("for-each-ref", "--format=%(refname)"), "refs/heads/main")

    def test_when_the_owner_cannot_be_assigned_the_pull_request_is_opened_all_the_same(self):
        (self.root / "bin" / "gh").write_text(GH.replace('  "pr create")\n', '  "pr create")\n    case "$*" in *--assignee*) echo "could not assign" >&2; exit 1 ;; esac\n'))
        done, log = self.run_it()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual([("--assignee" in line) for line in log if " pr create " in line], [True, False])
        self.assertIn("Opened the pull request: https://github.com/MrZoller/sa-zips/pull/41", done.stdout)


if __name__ == "__main__":
    unittest.main()
