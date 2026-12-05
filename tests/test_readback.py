"""Reading the Spanish back with Google's Cloud Translation, and the glossary's page.

Nothing here reaches a network: Google is a stand-in that records what it was sent.
"""

import contextlib
import io
import json
import os
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

from sazips import glossary, readback

REPO = Path(__file__).parent.parent
KEY = "a-key-that-must-never-be-seen"


class Google:
    """Stands in for Google: answers each Spanish text with "en:" and the text, and keeps every request."""

    def __init__(self, refuse=None, answer=None):
        self.requests, self.refuse, self.answer = [], refuse, answer

    def __call__(self, request, timeout=None):
        self.requests.append(request)
        if self.refuse:
            raise self.refuse
        sent = json.loads(request.data.decode("utf-8"))["q"]
        body = self.answer if self.answer is not None else {"data": {"translations": [{"translatedText": f"en:{text}"} for text in sent]}}
        return contextlib.closing(io.BytesIO(json.dumps(body).encode("utf-8")))

    @property
    def sent(self):
        return [text for request in self.requests for text in json.loads(request.data.decode("utf-8"))["q"]]


def refusal(code=403, body=None):
    body = body if body is not None else {"error": {"code": code, "message": f"The key {KEY} was sent from somewhere odd.", "status": "PERMISSION_DENIED",
                                                    "details": [{"@type": "x", "reason": "SERVICE_DISABLED"}, {"@type": "y"}]}}
    return urllib.error.HTTPError(readback.ENDPOINT, code, "refused", {}, io.BytesIO(json.dumps(body).encode("utf-8")))


GLOSSARY = """
[page]
picked = ["one"]
follows = "follows"
carry = ["two"]
later = ["three"]

[[choice]]
en = "receipt"
term = "receipt"
es = "comprobante"
use = "Ver el comprobante completo"
differs = "They differ."
[[choice.other]]
es = "recibo"
use = "Ver el recibo completo"

[[group]]
name = "Words"
note = "A note."
[[group.term]]
en = "receipt"
es = "comprobante"
gloss = "proof"
[[group.term]]
en = "usual range"
es = "rango habitual"
gloss = "habitual range"
use = "Rango habitual de 310 a 398."
"""
TEXTS = ["comprobante", "Ver el comprobante completo", "recibo", "Ver el recibo completo", "rango habitual", "Rango habitual de 310 a 398."]


class Run:
    """One run of the command in a folder of its own, with a stand-in for Google and what it printed."""

    def __init__(self, test, glossary_text=GLOSSARY):
        folder = tempfile.TemporaryDirectory()
        test.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.glossary, self.record, self.held = self.root / "glossary.toml", self.root / "record", self.root / "readback.json"
        self.glossary.write_text(glossary_text, encoding="utf-8")
        self.record.mkdir()

    def __call__(self, *more, google=None, key=KEY, today="2026-12-05"):
        self.google = google or Google()
        out, err = io.StringIO(), io.StringIO()
        environment = {readback.ENVIRONMENT: key} if key is not None else {}
        with mock.patch.dict(os.environ, environment, clear=True), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = readback.main(["--glossary", str(self.glossary), "--record", str(self.record), "--held", str(self.held), *more],
                                 opener=self.google, today=today)
        self.printed = out.getvalue() + err.getvalue()
        return code

    def status(self):
        return json.loads((self.record / readback.STATUS).read_text())

    def recorded(self):
        return json.loads((self.record / readback.RECORD).read_text(encoding="utf-8"))

    def everything_written(self):
        return self.printed + "".join(path.read_text(encoding="utf-8") for path in self.root.rglob("*") if path.is_file())


class TheKey(unittest.TestCase):
    def test_it_goes_to_google_in_a_header_and_nowhere_else(self):
        run = Run(self)
        run()
        self.assertTrue(run.google.requests)
        for request in run.google.requests:
            self.assertEqual(request.get_header("X-goog-api-key"), KEY)
            self.assertEqual(request.full_url, readback.ENDPOINT)                 # never in the address
            self.assertNotIn(KEY, request.data.decode("utf-8"))
            self.assertEqual(request.get_method(), "POST")

    def test_it_is_never_printed_or_written_even_when_google_says_it_back(self):
        for google in (Google(), Google(refuse=refusal()), Google(refuse=refusal(400, {"error": KEY})), Google(answer={"oops": KEY})):
            run = Run(self)
            run(google=google)
            self.assertNotIn(KEY, run.everything_written())

    def test_with_no_key_nothing_is_sent_and_the_status_says_why(self):
        for key in (None, "", "   "):
            run = Run(self)
            self.assertEqual(run(key=key), 1)
            self.assertEqual(run.google.requests, [])
            self.assertEqual(run.status()["ok"], False)
            self.assertIn(f"no secret named {readback.ENVIRONMENT}", run.status()["why"])
            self.assertEqual(run.recorded(), {})

    def test_the_secrets_name_is_the_one_the_job_hands_over(self):
        job = (REPO / ".github" / "workflows" / "read-back.yml").read_text()
        self.assertEqual(job.count(f"{readback.ENVIRONMENT}: ${{{{ secrets.{readback.ENVIRONMENT} }}}}"), 1)


class WhatIsAsked(unittest.TestCase):
    def test_every_spanish_text_of_the_glossary_is_sent_once_from_spanish_to_english_as_plain_text(self):
        run = Run(self)
        run()
        self.assertEqual(run.google.sent, TEXTS)
        body = json.loads(run.google.requests[0].data.decode("utf-8"))
        self.assertEqual({key: body[key] for key in ("source", "target", "format")}, {"source": "es", "target": "en", "format": "text"})
        self.assertEqual(run.recorded()["recibo"], {"en": "en:recibo", "read": "2026-12-05"})
        self.assertEqual(list(run.recorded()), sorted(TEXTS))
        self.assertEqual((run.status()["asked"], run.status()["characters"], run.status()["texts"]), (6, sum(map(len, TEXTS)), 6))

    def test_a_text_the_record_holds_is_not_sent_again_and_keeps_its_day(self):
        run = Run(self)
        run(today="2026-12-05")
        run.glossary.write_text(GLOSSARY + '[[group.term]]\nen = "brief"\nes = "resumen"\ngloss = "summary"\n', encoding="utf-8")
        run(today="2026-12-09")
        self.assertEqual(run.google.sent, ["resumen"])
        self.assertEqual(run.recorded()["recibo"]["read"], "2026-12-05")
        self.assertEqual(run.recorded()["resumen"], {"en": "en:resumen", "read": "2026-12-09"})
        run(today="2026-12-10")
        self.assertEqual(run.google.requests, [])                    # nothing new: Google is not asked at all, key or no key
        self.assertEqual(run(key=None), 1)                           # the copy is still behind, which is its own failure
        self.assertNotIn("no secret", run.status()["why"])

    def test_requests_stay_under_what_google_takes(self):
        self.assertLess(readback.SEGMENTS, 128)
        self.assertLess(readback.CHARACTERS, 5000)
        many = [f"texto {n}" for n in range(250)]
        cut = readback.batches(many)
        self.assertEqual([text for batch in cut for text in batch], many)
        self.assertEqual([len(batch) for batch in cut], [100, 100, 50])
        long = ["a" * 2000, "b" * 2000, "c" * 2000, "d" * 6000, "e"]
        self.assertEqual([[text[0] for text in batch] for batch in readback.batches(long)], [["a", "b"], ["c"], ["d"], ["e"]])
        for batch in readback.batches(long):
            self.assertTrue(len(batch) == 1 or sum(map(len, batch)) <= readback.CHARACTERS)
        self.assertEqual(readback.batches([]), [])

    def test_a_run_over_the_budget_sends_nothing(self):
        record, google = {}, Google()
        with self.assertRaisesRegex(readback.Refused, "over the budget: 120 characters to send, and one run may send 100"):
            readback.read(["a" * 60, "b" * 60], record, KEY, "2026-12-05", google, budget=100)
        self.assertEqual((record, google.requests), ({}, []))
        self.assertEqual(readback.read(["a" * 60, "b" * 40], record, KEY, "2026-12-05", google, budget=100), (2, 100))
        record, google = {}, Google()                                # a text given twice is sent, and counted, once
        self.assertEqual(readback.read(["uno", "uno", "dos"], record, KEY, "2026-12-05", google), (2, 6))
        self.assertEqual(google.sent, ["uno", "dos"])
        self.assertGreaterEqual(readback.BUDGET, 80_000)             # room for the whole Spanish site once
        self.assertLessEqual(readback.BUDGET, 500_000)               # and never more than Google's free month


class WhenGoogleRefuses(unittest.TestCase):
    def test_the_refusal_is_its_number_and_googles_codes_never_googles_sentence(self):
        run = Run(self)
        self.assertEqual(run(google=Google(refuse=refusal())), 1)
        self.assertEqual(run.status()["why"], "Google refused: 403 PERMISSION_DENIED SERVICE_DISABLED")
        self.assertNotIn("somewhere odd", run.everything_written())
        self.assertEqual(run.recorded(), {})

    def test_a_refusal_that_is_not_what_google_sends_is_still_only_a_number(self):
        for body in ({"error": "text"}, {"error": {"status": 7, "details": "x"}}, [], "not json at all"):
            error = urllib.error.HTTPError(readback.ENDPOINT, 500, "x", {}, io.BytesIO(body.encode() if isinstance(body, str) and body.startswith("not") else json.dumps(body).encode()))
            self.assertEqual(readback.why(error), "500")

    def test_a_network_that_is_down_and_an_answer_that_cannot_be_read_are_refusals(self):
        for google, said in ((Google(refuse=urllib.error.URLError("down")), "could not be reached"), (Google(refuse=TimeoutError()), "could not be reached"),
                             (Google(answer={"data": {}}), "could not be read"), (Google(answer={"data": {"translations": [{"translatedText": "one"}]}}), "one reading for each text"),
                             (Google(answer={"data": {"translations": [{"translatedText": " "}] * 6}}), "one reading for each text")):
            run = Run(self)
            self.assertEqual(run(google=google), 1)
            self.assertIn(said, run.status()["why"])
            self.assertEqual(run.recorded(), {})

    def test_what_was_read_before_a_refusal_is_kept(self):
        class Once(Google):
            def __call__(self, request, timeout=None):
                if self.requests:
                    raise refusal(429, {"error": {"status": "RESOURCE_EXHAUSTED"}})
                return super().__call__(request, timeout)
        record, sent = {}, {}
        with mock.patch.object(readback, "SEGMENTS", 2), self.assertRaisesRegex(readback.Refused, "429 RESOURCE_EXHAUSTED"):
            readback.read(["uno", "dos", "tres"], record, KEY, "2026-12-05", Once(), sent=sent)
        self.assertEqual(sorted(record), ["dos", "uno"])
        self.assertEqual(sent, {"asked": 2, "characters": 6})        # and the run still says what it used
        # The status of such a run counts what Google read before it refused, so the record of use is not short.
        run = Run(self)
        with mock.patch.object(readback, "SEGMENTS", 4):
            self.assertEqual(run(google=Once()), 1)
        self.assertEqual(sorted(run.recorded()), sorted(TEXTS[:4]))
        self.assertEqual((run.status()["ok"], run.status()["asked"], run.status()["characters"]), (False, 4, sum(map(len, TEXTS[:4]))))
        self.assertEqual(run.status()["why"], "Google refused: 429 RESOURCE_EXHAUSTED")


class ThePullRequestsCopy(unittest.TestCase):
    def test_a_run_fails_until_the_copy_holds_every_reading_the_record_has(self):
        run = Run(self)
        self.assertEqual(run(), 1)                                   # read, and the copy has none of it yet
        self.assertEqual((run.status()["ok"], run.status()["missing"], run.status()["differ"]), (False, 6, 0))
        self.assertIn("no reading in the pull request's copy: recibo", run.printed)
        self.assertEqual(run("--take", key=None), 0)                 # taking needs no key
        self.assertEqual(run.google.requests, [])                    # and asks Google nothing
        self.assertEqual(json.loads(run.held.read_text(encoding="utf-8")), run.recorded())
        self.assertEqual(run(), 0)
        self.assertEqual((run.status()["ok"], run.status()["missing"], run.status()["differ"], run.status()["why"]), (True, 0, 0, None))

    def test_a_reading_that_is_not_googles_fails_the_run(self):
        run = Run(self)
        run()
        run("--take")
        copy = json.loads(run.held.read_text(encoding="utf-8"))
        copy["recibo"]["en"] = "receipt, I am sure"
        run.held.write_text(json.dumps(copy), encoding="utf-8")
        self.assertEqual(run(), 1)
        self.assertEqual((run.status()["missing"], run.status()["differ"]), (0, 1))
        self.assertIn("another reading in the pull request's copy: recibo", run.printed)
        copy["recibo"] = {"en": "en:recibo", "read": "2026-01-01"}   # nor may its day be another
        run.held.write_text(json.dumps(copy), encoding="utf-8")
        self.assertEqual(run(), 1)

    def test_taking_keeps_only_todays_texts_and_says_which_are_not_read(self):
        run = Run(self)
        run()
        run.glossary.write_text(GLOSSARY.replace('es = "recibo"', 'es = "boleta"'), encoding="utf-8")
        self.assertEqual(run("--take"), 1)
        self.assertIn("5 of 6 texts have a reading in the record.", run.printed)
        self.assertIn("not read yet: boleta", run.printed)
        self.assertNotIn("recibo", json.loads(run.held.read_text(encoding="utf-8")))     # no longer in the glossary
        self.assertIn("recibo", run.recorded())                                           # the record keeps it

    def test_a_copy_that_is_not_readings_is_refused(self):
        run = Run(self)
        for bad in ({"recibo": "receipt"}, {"recibo": {"en": "receipt"}}, {"recibo": {"en": "", "read": "2026-12-05"}}, {"recibo": {"en": "x", "read": "y", "by": "me"}}):
            run.held.write_text(json.dumps(bad), encoding="utf-8")
            with self.assertRaises(ValueError):
                run()

    def test_the_repositorys_own_copy_holds_nothing_the_glossary_and_the_names_do_not_say(self):
        from sazips import names
        held = readback.load(glossary.READINGS)
        texts = set(glossary.spanish(glossary.load())) | set(names.spanish_texts(names.load()))
        self.assertEqual(sorted(set(held) - texts)[:5], [])


class TheCheck(unittest.TestCase):
    def run_check(self, google, key=KEY):
        out = io.StringIO()
        with mock.patch.dict(os.environ, {readback.ENVIRONMENT: key} if key else {}, clear=True), contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            return readback.main(["--check"], opener=google), out.getvalue()

    def test_it_asks_for_one_word_and_keeps_nothing(self):
        google = Google()
        self.assertEqual(self.run_check(google), (0, "Google accepts the key.\n"))
        self.assertEqual(google.sent, ["hola"])
        google = Google(refuse=refusal(400, {"error": {"status": "INVALID_ARGUMENT", "details": [{"reason": "API_KEY_INVALID"}]}}))
        self.assertEqual(self.run_check(google), (1, "Google refused: 400 INVALID_ARGUMENT API_KEY_INVALID\n"))
        self.assertEqual(self.run_check(Google(), key=None)[0], 1)


class TheGlossary(unittest.TestCase):
    def test_its_page_is_in_step_with_its_words_and_its_readings(self):
        self.assertEqual((REPO / "docs" / "glossary-es.md").read_text(encoding="utf-8"), glossary.page(glossary.load(), glossary.readings()),
                         "run: python -m sazips.glossary > docs/glossary-es.md")

    def test_every_fixed_term_the_site_holds_to_has_one_spanish_form(self):
        words = glossary.load()
        fixed = {term["en"]: term["es"] for term in words["group"][0]["term"]}
        self.assertEqual(words["group"][0]["name"], "The fixed terms")
        for term in ("usual range", "unusually high", "unusually low", "above its usual range", "below its usual range", "too few to judge", "offenses reported"):
            self.assertIn(term, fixed)                               # the fixed terms the working notes name
        spanish = list(glossary.terms(words).values())
        for one in ("rango habitual", "inusualmente alto", "inusualmente bajo"):
            self.assertEqual(spanish.count(one), 1)
        self.assertEqual(fixed["above its usual range"].replace("encima", "debajo"), fixed["below its usual range"])
        for term in ("above", "below", "inside", "outside"):
            self.assertTrue(fixed[f"{term} its usual range"].endswith("su " + fixed["usual range"]), term)

    def test_a_choices_proposal_is_the_word_the_glossary_uses(self):
        words = glossary.load()
        terms = glossary.terms(words)
        linked = [choice for choice in words["choice"] if "term" in choice]
        self.assertEqual(len(linked), len(words["choice"]) - 1)      # all but how the reader is addressed
        for choice in linked:
            self.assertEqual(choice["es"].casefold(), terms[choice["term"]].casefold(), choice["en"])
            for other in choice["other"]:
                self.assertNotIn(other["es"].casefold(), [word.casefold() for word in terms.values()], other["es"])

    def test_no_proposed_word_judges_a_place_or_alarms(self):
        words = glossary.load()
        proposed = [way[key] for choice in words["choice"] for way in [choice] for key in ("es", "use")]
        proposed += [term[key] for group in words["group"] for term in group["term"] for key in ("es", "use") if key in term]
        for text in proposed:
            for word in ("peligro", "segur", "alerta", "destacad", "sobresal"):
                self.assertNotIn(word, text.casefold(), text)

    def test_what_is_read_back_is_every_spanish_text_once(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "glossary.toml"
            path.write_text(GLOSSARY, encoding="utf-8")
            words = glossary.load(path)
            self.assertEqual(glossary.spanish(words), TEXTS)
            read = {"recibo": {"en": "receipt | bill", "read": "2026-12-05"}, "rango habitual": {"en": "usual range", "read": "2026-12-06"}}
            page = glossary.page(words, read)
            self.assertIn('| Other | recibo | "receipt \\| bill" | Ver el recibo completo | not read yet |', page)
            self.assertIn('| usual range | rango habitual | habitual range | "usual range" | Rango habitual de 310 a 398. | not read yet |', page)
            self.assertIn("| receipt | comprobante | proof | not read yet |  |  |", page)
            self.assertIn("**Read back.** 2 of the 6 Spanish texts here were read back into English by Google's Cloud Translation (2026-12-05 to 2026-12-06).", page)
            self.assertIn("**A draft, not approved.**", page)
            self.assertIn("**Not read back yet.** None of the 6 Spanish texts", glossary.page(words, {}))
            self.assertNotIn("Reworked", page)
            # A form that was tried and dropped is still read back, and the page says what it read as.
            path.write_text(GLOSSARY + 'tried = ["rango usual", "rango normal"]\n', encoding="utf-8")
            words = glossary.load(path)
            self.assertEqual(glossary.spanish(words), TEXTS + ["rango usual", "rango normal"])
            page = glossary.page(words, {**read, "rango usual": {"en": "usual rank", "read": "2026-12-06"}})
            self.assertIn("## Reworked after reading back", page)
            self.assertIn('| usual range | rango usual | "usual rank" | rango habitual | "usual range" |', page)
            self.assertIn('| usual range | rango normal | not read yet | rango habitual | "usual range" |', page)
            self.assertIn("## Choices that are the owner's", page)
            self.assertIn("| Proposed | comprobante |", page)
            signed = glossary.page({**words, "approved": True, "approved_on": "2026-12-04"}, read)
            self.assertIn("**Approved by the owner, 2026-12-04.**", signed)
            self.assertIn("## The owner's choices", signed)
            self.assertIn("| Chosen | comprobante |", signed)
            self.assertIn("| Not chosen | recibo |", signed)
            for word in ("draft", "Proposed", "| Other |", "Choices that are"):
                self.assertNotIn(word, signed)
            self.assertNotIn("proposed", signed)
            self.assertEqual(glossary.still_open(words), [])
            # What is added after the owner approved is marked until he approves it too.
            later = GLOSSARY.replace('[[choice]]\nen = "receipt"', '[[choice]]\nopen = true\nen = "receipt"').replace('name = "Words"', 'name = "Words"\nopen = true')
            path.write_text('approved = true\napproved_on = "2026-12-04"\n' + later, encoding="utf-8")
            added = glossary.load(path)
            self.assertEqual(glossary.still_open(added), ["receipt", "Words"])
            marked = glossary.page(added, read)
            self.assertIn("**Approved by the owner, 2026-12-04.**", marked)
            self.assertIn('**Added since, and not approved:** 2 marked "proposed" below.', marked)
            self.assertIn("### 1. receipt (proposed)", marked)
            self.assertIn("| Proposed | comprobante |", marked)
            self.assertIn("| Other | recibo |", marked)
            self.assertIn("## Words (proposed)", marked)
            self.assertNotIn("(proposed)", glossary.page({**added, "approved": False}, read))      # a draft marks nothing: all of it is proposed
            # Once he has approved what was added, it gives the day in place of the mark.
            path.write_text('approved = true\napproved_on = "2026-12-04"\n' + later.replace("open = true", 'approved_on = "2026-12-05"'), encoding="utf-8")
            chosen = glossary.load(path)
            self.assertEqual(glossary.still_open(chosen), [])
            dated = glossary.page(chosen, read)
            self.assertIn("**Added since, and approved by him:** each choice and each group below that gives a day of its own (2026-12-05).", dated)
            self.assertIn("### 1. receipt (chosen 2026-12-05)", dated)
            self.assertIn("| Chosen | comprobante |", dated)
            self.assertIn("| Not chosen | recibo |", dated)
            self.assertIn("## Words (approved 2026-12-05)", dated)
            self.assertNotIn("proposed", dated)
            for wrong in (later.replace("open = true", 'open = true\napproved_on = "2026-12-05"'), later.replace("open = true", 'approved_on = "soon"')):
                path.write_text('approved = true\napproved_on = "2026-12-04"\n' + wrong, encoding="utf-8")
                with self.assertRaises(ValueError):
                    glossary.load(path)
            path.write_text(later.replace("open = true", 'approved_on = "2026-12-05"'), encoding="utf-8")     # a draft approves nothing
            with self.assertRaises(ValueError):
                glossary.load(path)

    def test_an_entry_missing_a_part_or_listed_twice_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "glossary.toml"
            for broken in (GLOSSARY.replace('gloss = "proof"\n', ""), GLOSSARY.replace('use = "Ver el recibo completo"\n', ""),
                           GLOSSARY.replace('differs = "They differ."\n', ""), GLOSSARY.replace('en = "usual range"', 'en = "receipt"'),
                           GLOSSARY.replace('term = "receipt"', 'term = "a term not listed"'),
                           GLOSSARY.replace('[[choice.other]]\nes = "recibo"\nuse = "Ver el recibo completo"\n', ""),
                           GLOSSARY.replace('es = "rango habitual"', 'es = "  "'), GLOSSARY + 'tried = "rango usual"\n', GLOSSARY + 'tried = "habitual"\n',
                           GLOSSARY + 'tried = ["rango usual", ""]\n', GLOSSARY + 'tried = ["rango habitual"]\n',
                           "approved = true\n" + GLOSSARY, 'approved = true\napproved_on = "December 4"\n' + GLOSSARY,
                           'approved = true\napproved_on = "2026-02-31"\n' + GLOSSARY):
                self.assertNotEqual(broken, GLOSSARY)
                path.write_text(broken, encoding="utf-8")
                with self.assertRaises(ValueError):
                    glossary.load(path)


if __name__ == "__main__":
    unittest.main()
