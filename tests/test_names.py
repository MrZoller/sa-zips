"""The plain names in Spanish: the file that holds them, what is read back for each, and the page that lists them."""

import contextlib
import io
import json
import os
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

from sazips import glossary, names, readback

REPO = Path(__file__).parent.parent

ENGLISH = """
[names.offenses]
"Larceny/Theft Offenses" = { label = "Theft", said = "theft" }
"Drug/Narcotics Offenses" = { label = "Drugs", said = "drug offenses", plural = true }

[names.calls]
"Fight" = { label = "Fight" }
"Rape" = { label = "Rape", counted = { one = "{count} call reporting a rape", many = "{count} calls reporting a rape" } }
"DWI" = { label = "DWI", said = "DWI" }
"""
SPANISH = """
approved = false

[brief.kinds.counted]
one = "{count} llamada sobre {name}"
many = "{count} llamadas sobre {name}"

[readback]
offense = { one = "{The} {said} subió.", other = "{The} {said} subieron." }
call = "El 78216 tuvo {counted} en octubre."

[names.offenses]
"Larceny/Theft Offenses" = { label = "Hurto" }
"Drug/Narcotics Offenses" = { label = "Drogas", said = "delitos de drogas", plural = true }

[names.calls]
"Fight" = { label = "Pelea" }
"Rape" = { label = "Violación", counted = { one = "{count} llamada que reporta una violación", many = "{count} llamadas que reportan una violación" } }
"DWI" = { label = "DWI", said = "DWI" }
"""
TEXTS = ["Hurto", "El hurto subió.", "Drogas", "Los delitos de drogas subieron.",
         "Pelea", "1 llamada sobre pelea", "El 78216 tuvo 11 llamadas sobre pelea en octubre.",
         "Violación", "1 llamada que reporta una violación", "El 78216 tuvo 11 llamadas que reportan una violación en octubre.",
         "DWI", "1 llamada sobre DWI", "El 78216 tuvo 11 llamadas sobre DWI en octubre."]


class Files:
    """A Spanish file and an English one in a folder of their own."""

    def __init__(self, test, spanish=SPANISH, english=ENGLISH):
        folder = tempfile.TemporaryDirectory()
        test.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.spanish, self.english = self.root / "es.toml", self.root / "en.toml"
        self.spanish.write_text(spanish, encoding="utf-8")
        self.english.write_text(english, encoding="utf-8")

    def load(self):
        return names.load(self.spanish, self.english)


class WhatIsReadBack(unittest.TestCase):
    def test_a_name_is_read_back_alone_as_a_count_of_one_and_in_a_sentence(self):
        spanish = Files(self).load()
        self.assertEqual(names.spanish_texts(spanish), TEXTS)
        fight, rape, dwi = (spanish["names"]["calls"][city] for city in ("Fight", "Rape", "DWI"))
        self.assertEqual(names.said(fight), "pelea")                     # its label, with a small first letter
        self.assertEqual(names.said(dwi), "DWI")                         # or its own form
        self.assertEqual((names.counted(spanish, fight, 1), names.counted(spanish, fight, 2)), ("1 llamada sobre pelea", "2 llamadas sobre pelea"))
        self.assertEqual(names.counted(spanish, rape, 11), "11 llamadas que reportan una violación")       # a name's own forms come first
        self.assertEqual((names.ONE, names.MANY), (1, 11))

    def test_an_offense_takes_its_article_in_a_sentence(self):
        cases = {"": "El hurto subió.", ", feminine = true": "La hurto subió.", ", plural = true": "Los hurto subieron.",
                 ", feminine = true, plural = true": "Las hurto subieron."}
        for flags, sentence in cases.items():
            spanish = Files(self, SPANISH.replace('{ label = "Hurto" }', '{ label = "Hurto"' + flags + ' }')).load()
            self.assertEqual(names.readings_of(spanish, "offenses", spanish["names"]["offenses"]["Larceny/Theft Offenses"]), ["Hurto", sentence])

    def test_what_was_tried_for_a_name_is_still_read_back(self):
        spanish = Files(self, SPANISH.replace('{ label = "Pelea" }', '{ label = "Pelea", tried = ["Riña", "1 llamada por pelea"] }')).load()
        texts = names.spanish_texts(spanish)
        self.assertEqual(texts[4:9], ["Pelea", "1 llamada sobre pelea", "El 78216 tuvo 11 llamadas sobre pelea en octubre.", "Riña", "1 llamada por pelea"])
        page = names.page(spanish, tomllib.loads(ENGLISH)["names"], {"Riña": {"en": "Brawl", "read": "2026-12-05"}})
        self.assertIn("## Reworked after reading back", page)
        self.assertIn('| Fight | Riña | "Brawl" | Pelea |', page)
        self.assertIn("| Fight | 1 llamada por pelea | not read yet | Pelea |", page)
        self.assertNotIn("Reworked", names.page(Files(self).load(), tomllib.loads(ENGLISH)["names"], {}))

    def test_a_text_two_names_share_is_read_once(self):
        files = Files(self, SPANISH.replace('"Fight" = { label = "Pelea" }', '"Fight" = { label = "Hurto" }'))
        texts = names.spanish_texts(files.load())
        self.assertEqual(texts.count("Hurto"), 1)
        self.assertEqual(len(texts), len(set(texts)))

    def test_the_read_back_takes_the_names_file(self):
        files = Files(self)
        record, held = files.root / "record", files.root / "readback.json"
        record.mkdir()
        sent = []

        def google(request, timeout=None):
            asked = json.loads(request.data.decode("utf-8"))["q"]
            sent.extend(asked)
            return contextlib.closing(io.BytesIO(json.dumps({"data": {"translations": [{"translatedText": f"en:{text}"} for text in asked]}}).encode("utf-8")))

        with mock.patch.dict(os.environ, {readback.ENVIRONMENT: "k"}, clear=True), mock.patch.object(names, "ENGLISH", files.english), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = readback.main(["--names", str(files.spanish), "--record", str(record), "--held", str(held)], opener=google, today="2026-12-05")
            self.assertEqual((code, sent), (1, TEXTS))                  # read, and the copy is still empty
            self.assertEqual(readback.main(["--names", str(files.spanish), "--record", str(record), "--held", str(held), "--take"]), 0)
            self.assertEqual(readback.main(["--names", str(files.spanish), "--record", str(record), "--held", str(held)], opener=google), 0)
        self.assertEqual(sorted(json.loads(held.read_text(encoding="utf-8"))), sorted(TEXTS))


class AFileThatIsNotTheNames(unittest.TestCase):
    def test_it_must_name_what_the_english_file_names_in_its_order(self):
        for broken, said in ((SPANISH.replace('"Fight" = { label = "Pelea" }\n', ""), "Fight"),
                             (SPANISH.replace('"DWI" = {', '"DWI" = { label = "DWI" }\n"Riot" = {'), "Riot"),
                             (SPANISH.replace('"Fight" = { label = "Pelea" }\n', "").replace('"DWI" = { label = "DWI", said = "DWI" }\n', '"DWI" = { label = "DWI", said = "DWI" }\n"Fight" = { label = "Pelea" }\n'), "order"),
                             (SPANISH.replace('"Larceny/Theft Offenses" = { label = "Hurto" }\n', ""), "Larceny")):
            with self.assertRaisesRegex(ValueError, said):
                Files(self, broken).load()

    def test_a_name_needs_its_label_and_a_count_needs_both_its_forms(self):
        for broken in (SPANISH.replace('{ label = "Pelea" }', '{ said = "pelea" }'), SPANISH.replace('{ label = "Pelea" }', '{ label = " " }'),
                       SPANISH.replace('{ label = "Pelea" }', '{ label = "Pelea", said = "" }'),
                       SPANISH.replace('many = "{count} llamadas que reportan una violación"', 'many = "llamadas que reportan una violación"'),
                       SPANISH.replace(', many = "{count} llamadas que reportan una violación"', ""),
                       SPANISH.replace('one = "{count} llamada sobre {name}"', 'one = "{count} llamada"'),
                       SPANISH.replace('many = "{count} llamadas sobre {name}"\n', ""),
                       SPANISH.replace('one = "{The} {said} subió."', 'one = "{said} subió."'), SPANISH.replace('other = "{The} {said} subieron."', 'other = "{The} subieron."'),
                       SPANISH.replace(', other = "{The} {said} subieron."', ""), SPANISH.replace('call = "El 78216 tuvo {counted} en octubre."\n', ""),
                       SPANISH.replace('{ label = "Pelea" }', '{ label = "Pelea", tried = "Riña" }'),
                       SPANISH.replace('{ label = "Pelea" }', '{ label = "Pelea", tried = ["Pelea"] }'),
                       SPANISH.replace('{ label = "Pelea" }', '{ label = "Pelea", tried = [""] }'),
                       SPANISH.replace("approved = false", "approved = true"),
                       SPANISH.replace("approved = false", 'approved = true\napproved_on = "December 5"')):
            self.assertNotEqual(broken, SPANISH)
            with self.assertRaises(ValueError):
                Files(self, broken).load()


class ThePage(unittest.TestCase):
    def test_it_is_in_step_with_the_two_files_and_the_readings(self):
        self.assertEqual((REPO / "docs" / "names-es.md").read_text(encoding="utf-8"),
                         names.page(names.load(), names.toml(names.ENGLISH)["names"], names.readings()), "run: python -m sazips.names > docs/names-es.md")

    def test_it_sets_each_name_beside_its_english_and_what_came_back(self):
        files = Files(self)
        spanish, english = files.load(), tomllib.loads(ENGLISH)["names"]
        read = {"Pelea": {"en": "Fight", "read": "2026-12-05"}, "1 llamada sobre pelea": {"en": "1 call | for a fight", "read": "2026-12-05"}}
        page = names.page(spanish, english, read)
        self.assertIn('| Fight | Pelea | "Fight" | 1 llamada sobre pelea | "1 call \\| for a fight" | El 78216 tuvo 11 llamadas sobre pelea en octubre. | not read yet |', page)
        self.assertIn("| Drugs | Drogas | not read yet | Los delitos de drogas subieron. | not read yet |", page)
        self.assertIn("2 types of offense and 3 kinds of call.", page)
        self.assertIn("2 of the 13 Spanish texts here have been read back.", page)
        self.assertIn("**A draft, not approved.**", page)
        self.assertIn("**Not read back yet:** none of the 13 Spanish texts", names.page(spanish, english, {}))
        signed = names.page({**spanish, "approved": True, "approved_on": "2026-12-05"}, english, read)
        self.assertIn("**Approved by the owner, 2026-12-05.**", signed)
        self.assertNotIn("draft", signed)


class TheNamesThemselves(unittest.TestCase):
    """What the repository's own Spanish names must hold to, each a choice recorded in the spec."""

    @classmethod
    def setUpClass(cls):
        cls.spanish = names.load()
        cls.english = names.toml(names.ENGLISH)["names"]
        cls.pairs = [(group, city, cls.english[group][city]["label"], name) for group in ("offenses", "calls") for city, name in cls.spanish["names"][group].items()]

    def every_text(self, group, name):
        return " ".join(names.readings_of(self.spanish, group, name)).casefold()

    def test_violacion_is_rape_and_nothing_else(self):
        for group, city, english, name in self.pairs:
            text = self.every_text(group, name)
            self.assertEqual("violaci" in text, "rape" in english.casefold(), english)        # never a law or an order that is broken
            if "rape" in english.casefold():                                                  # and a count says whose: "una violación" read back as "a violation"
                self.assertIn("la violación de una persona", names.counted(self.spanish, name, 11), english)
                self.assertNotIn("violación sexual", text, english)                           # which read back as "sexual assault"
            if "violation" in english.casefold():
                self.assertTrue("infracci" in text or "incumplimiento" in text, english)

    def test_no_name_says_asalto(self):
        for group, city, english, name in self.pairs:
            self.assertNotIn("asalt", self.every_text(group, name), english)                   # it is read two ways: an assault, and a holdup

    def test_a_word_the_glossary_settles_is_the_glossarys_word(self):
        words = glossary.terms(glossary.load())
        said = {"assault": words["assault"], "robbery": words["robbery"], "burglary": words["burglary"], "disturbance": words["disturbance"],
                "family violence": words["family violence"], "in progress": words["in progress"], "with a gun": "con " + words["gun"],
                "with a knife": "con " + words["knife"], "welfare check": words["welfare check"], "crash": words["crash"]}
        found = dict.fromkeys(said, 0)
        for group, city, english, name in self.pairs:
            for term, word in said.items():
                if term in english.casefold():
                    found[term] += 1
                    self.assertIn(word, name["label"].casefold(), english)
        for term, count in found.items():
            self.assertGreater(count, 0, term)
        self.assertEqual(self.spanish["names"]["offenses"]["Larceny/Theft Offenses"]["label"].casefold(), words["theft"])
        self.assertEqual(self.spanish["names"]["offenses"]["Motor Vehicle Theft"]["label"].casefold(), words["vehicle theft"])

    def test_in_progress_is_said_one_way_and_only_where_the_english_says_it(self):
        for group, city, english, name in self.pairs:
            self.assertEqual(name["label"].casefold().endswith("en curso"), english.casefold().endswith("in progress"), english)

    def test_a_sensitive_word_is_not_softened(self):
        calls = self.spanish["names"]["calls"]
        self.assertEqual(calls["Rape"]["label"], "Violación")
        self.assertEqual(calls["Suicide"]["label"], "Suicidio")
        self.assertEqual(calls["DOA"]["label"], "Muerte")
        self.assertEqual(names.counted(self.spanish, calls["Rape"], 11), "11 llamadas que reportan la violación de una persona")
        self.assertEqual(names.counted(self.spanish, calls["Rape In Progress"], 1), "1 llamada que reporta la violación de una persona en curso")
        self.assertEqual(names.counted(self.spanish, calls["Sexual Offense-Child"], 1), "1 llamada que reporta un delito sexual contra un menor")

    def test_a_count_says_llamada_for_one_and_llamadas_for_more(self):
        for city, name in self.spanish["names"]["calls"].items():
            self.assertTrue(names.counted(self.spanish, name, 1).startswith("1 llamada "), city)
            self.assertTrue(names.counted(self.spanish, name, 11).startswith("11 llamadas "), city)

    def test_an_offense_says_how_a_word_beside_it_must_agree(self):
        # Spanish number and gender are the Spanish name's own: "Juegos de azar" is plural where "Gambling" is not.
        for city, name in self.spanish["names"]["offenses"].items():
            first = names.said(name).split()[0]
            self.assertEqual(bool(name.get("plural")), first.endswith("s"), city)
            self.assertEqual(bool(name.get("feminine")), first.endswith(("ión", "iones", "a", "dad")), city)
            self.assertLessEqual(set(name), {"label", "said", "plural", "feminine", "tried"}, city)



if __name__ == "__main__":
    unittest.main()
