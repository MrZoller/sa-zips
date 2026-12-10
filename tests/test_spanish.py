"""The site's sentences in Spanish: the file that holds them a part at a time, how each is filled to be read back, the
page that lists them, and the rules the sentences themselves hold to."""

import contextlib
import copy
import io
import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from sazips import glossary, months, names, readback, rules, sentences, spanish, waits

REPO = Path(__file__).parent.parent

ENGLISH = """
[numbers]
words = ["zero", "one", "two"]

[front.headline]
all = "All {judged} zip codes had a normal {month}."
one = "One didn't."

[ui.site]
name = "SA Zips"

[brief.crime]
inside = "Reported crime was normal."

[names.offenses]
"Robbery" = { label = "Robbery", said = "robbery" }
"""
SPANISH = """
approved = true
approved_on = "2026-12-05"

[[part]]
name = "The front page"
holds = ["numbers.", "front.", "ui.site."]
open = true

[brief.kinds.counted]
one = "{count} llamada sobre {name}"
many = "{count} llamadas sobre {name}"

[readback]
change = "Hubo {count}, {change}{city}."
fraction = "{Fraction} terminaron."
usual = "Hubo {count}, {usual}."
area = "Está en la {area}."
beside = "Hurto: 82, {change}."

[numbers]
words = ["cero", "uno", "dos"]

[front.headline]
all = "Todos los {judged} códigos postales tuvieron un {month} normal."
one = "Uno no."

[ui.site]
name = "SA Zips"

[names.offenses]
"Robbery" = { label = "Robo con violencia" }
"""
FOUND = None        # the real file's sentences, as the site last said them: worked out once, because it takes seconds


def setUpModule():
    global FOUND
    FOUND = spanish.examples(spanish.load(), spanish.toml(spanish.ENGLISH))


def load(test, spanish_text=SPANISH, english_text=ENGLISH):
    folder = tempfile.TemporaryDirectory()
    test.addCleanup(folder.cleanup)
    ours, theirs = Path(folder.name) / "es.toml", Path(folder.name) / "en.toml"
    ours.write_text(spanish_text, encoding="utf-8")
    theirs.write_text(english_text, encoding="utf-8")
    return spanish.load(ours, theirs)


def real():
    return spanish.load(), spanish.toml(spanish.ENGLISH)


def every():
    return spanish.texts(*real(), FOUND)


def of(key, texts=None):
    return [text for text in (texts or every()) if text.key == key]


class AFileThatIsNotTheSentences(unittest.TestCase):
    def test_a_part_holds_every_string_of_its_tables_and_no_other(self):
        self.assertEqual(spanish.held(load(self)), ("numbers.", "front.", "ui.site."))
        for wrong in (SPANISH.replace('one = "Uno no."\n', ""),                                              # a string is missing
                      SPANISH.replace('one = "Uno no."', 'one = "Uno no."\nmore = "Dos no."'),               # one the English file lacks
                      SPANISH + '\n[brief.crime]\ninside = "Los delitos reportados fueron normales."\n',     # one no part holds
                      SPANISH.replace('[ui.site]\nname = "SA Zips"\n', "")):                                 # a whole table is missing
            with self.assertRaises(ValueError, msg=wrong[-120:]):
                load(self, wrong)

    def test_a_string_has_the_english_strings_fields_and_its_shape(self):
        for wrong in (SPANISH.replace("un {month} normal", "un mes normal"),                                 # a field is dropped
                      SPANISH.replace("un {month} normal", "un {month} normal de {year}"),                   # one is added
                      SPANISH.replace('["cero", "uno", "dos"]', '["cero", "uno"]'),                          # a list is shorter
                      SPANISH.replace('["cero", "uno", "dos"]', '"cero, uno, dos"'),                         # a list is one string
                      SPANISH.replace('one = "Uno no."', 'one = ["Uno no."]'),                               # a string is a list
                      SPANISH.replace('one = "Uno no."', 'one = " "')):                                      # a string is blank
            with self.assertRaises(ValueError, msg=wrong[-120:]):
                load(self, wrong)

    def test_a_part_names_itself_and_its_tables(self):
        for wrong in (SPANISH.replace('name = "The front page"\n', ""),
                      SPANISH.replace('holds = ["numbers.", "front.", "ui.site."]\n', ""),
                      SPANISH.replace('"front."', '"front"'),                                                 # a table is named to its dot
                      SPANISH.replace('"front."', '"front.", "front.headline."'),                            # a table held twice
                      SPANISH.replace('"ui.site."', '"ui.site.", "nothing."'),                               # the English file has nothing there
                      SPANISH.replace('[[part]]\nname = "The front page"\nholds = ["numbers.", "front.", "ui.site."]\nopen = true\n', 'part = "the front page"\n'),
                      SPANISH.replace('[[part]]\nname = "The front page"\nholds = ["numbers.", "front.", "ui.site."]\nopen = true\n', 'part = ["the front page"]\n')):
            with self.assertRaises(ValueError, msg=wrong[:200]):
                load(self, wrong)

    def test_the_names_are_no_parts(self):
        """They are read, held and approved another way (sazips.names), so a part that named them would hold them twice."""
        for apart in ("names.", "names.offenses.", "readback.", "brief.kinds.counted."):
            with self.assertRaisesRegex(ValueError, "a part needs a name and the tables it holds"):
                load(self, SPANISH.replace('"ui.site."', f'"ui.site.", "{apart}"'))

    def test_a_part_is_open_or_gives_the_day_it_was_approved(self):
        self.assertEqual(spanish.still_open(load(self)), ["The front page"])
        approved = load(self, SPANISH.replace("open = true", 'approved_on = "2026-12-06"'))
        self.assertEqual(spanish.still_open(approved), [])
        for wrong in (SPANISH.replace("open = true\n", ""),                                                  # neither
                      SPANISH.replace("open = true", 'open = true\napproved_on = "2026-12-06"'),             # both
                      SPANISH.replace("open = true", "open = false"),
                      SPANISH.replace("open = true", 'approved_on = "December 6"')):
            with self.assertRaises(ValueError, msg=wrong[:200]):
                load(self, wrong)

    def test_the_sentences_a_part_is_read_back_in_are_there(self):
        for wrong in (SPANISH.replace('usual = "Hubo {count}, {usual}."\n', ""),
                      SPANISH.replace("Hubo {count}, {change}{city}.", "Hubo {count}, {change}."),
                      SPANISH.replace('area = "Está en la {area}."', 'area = "Está en la zona."'),
                      SPANISH.replace('beside = "Hurto: 82, {change}."\n', ""),
                      SPANISH.replace("Hurto: 82, {change}.", "Hurto: 82, {percent}% menos.")):
            with self.assertRaises(ValueError, msg=wrong[:200]):
                load(self, wrong)

    def test_what_was_tried_is_spanish_texts_under_a_string_some_part_holds(self):
        tried = load(self, SPANISH + '\n[tried]\n"front.headline.one" = ["Uno no lo tuvo."]\n"numbers.words[1]" = ["un"]\n')
        self.assertEqual(spanish.tried(tried), [("front.headline.one", "Uno no lo tuvo."), ("numbers.words[1]", "un")])
        for wrong in ('"front.headline.one" = "Uno no lo tuvo."', '"front.headline.one" = []', '"front.headline.one" = [""]', '"brief.crime.inside" = ["x"]'):
            with self.assertRaises(ValueError, msg=wrong):
                load(self, SPANISH + f"\n[tried]\n{wrong}\n")
        with self.assertRaises(ValueError):
            load(self, SPANISH.replace("[[part]]", 'tried = "Uno no lo tuvo."\n\n[[part]]'))            # not a table at all

    def test_a_file_with_no_part_holds_only_the_names(self):
        names_only = SPANISH.split("[[part]]")[0] + "[brief.kinds.counted]" + SPANISH.split("[brief.kinds.counted]")[1].split("[readback]")[0] \
            + "[names.offenses]" + SPANISH.split("[names.offenses]")[1]
        self.assertEqual(spanish.held(load(self, names_only)), ())
        with self.assertRaises(ValueError):
            load(self, names_only + '\n[front.headline]\none = "Uno no."\n')


class TheSpanishWordsOverTheEnglish(unittest.TestCase):
    def test_a_string_the_file_holds_is_spanish_and_one_it_does_not_is_marked(self):
        es, en = real()
        w = spanish.words(es, en)
        self.assertEqual(w.raw("front.headline.one"), es["front"]["headline"]["one"])
        self.assertEqual(w.raw("brief.crime.inside"), es["brief"]["crime"]["inside"])
        self.assertEqual(w.raw("receipt.count.other"), es["receipt"]["count"]["other"])
        self.assertEqual(w.raw("methods.counted.zip"), es["methods"]["counted"]["zip"])
        fewer = copy.deepcopy(es)                               # every table is written now: take one away to see it borrowed
        del fewer["methods"], fewer["ui"]["methods"]
        w = spanish.words(fewer, en)
        borrowed = w.raw("methods.counted.zip")
        self.assertEqual(borrowed, spanish.OPEN + en["methods"]["counted"]["zip"] + spanish.CLOSE)
        self.assertFalse(spanish.whole(borrowed))
        self.assertTrue(spanish.whole(w.raw("front.headline.one")))
        self.assertEqual(w.raw("brief.kinds.counted.many"), es["brief"]["kinds"]["counted"]["many"])
        self.assertEqual(w.raw("ui.methods.title"), spanish.OPEN + en["ui"]["methods"]["title"] + spanish.CLOSE)

    def test_every_string_of_a_borrowed_table_or_list_is_marked(self):
        mark = lambda text: spanish.OPEN + text + spanish.CLOSE
        self.assertEqual(spanish.borrowed({"a": "one", "b": ["two", "three"], "c": {"d": "four", "plural": True}}),
                         {"a": mark("one"), "b": [mark("two"), mark("three")], "c": {"d": mark("four"), "plural": True}})
        self.assertEqual(spanish.over({"a": "uno", "c": {"d": "cuatro"}, "solo": "aquí"}, {"a": "one", "b": ["two"], "c": {"d": "four", "e": "five"}}),
                         {"a": "uno", "b": [mark("two")], "c": {"d": "cuatro", "e": mark("five")}, "solo": "aquí"})

    def test_the_names_are_the_spanish_files_own_and_never_half_of_each(self):
        es, en = real()
        w = spanish.words(es, en)
        self.assertEqual(w.raw("names.offenses"), es["names"]["offenses"])
        self.assertEqual(w.raw("names.calls"), es["names"]["calls"])
        self.assertEqual(w.raw("readback"), es["readback"])

    def test_a_text_that_leans_on_a_string_the_file_lacks_is_refused(self):
        es, en = real()
        without = copy.deepcopy(es)
        del without["change"]
        without["part"][0]["holds"] = [prefix for prefix in without["part"][0]["holds"] if prefix != "change."]
        with self.assertRaises(ValueError) as refused:          # a made-up sentence that needs the change: the one a city's change is read back in
            spanish.texts(without, en, FOUND)
        self.assertIn("city_change.same leans on a string the Spanish file does not hold yet", str(refused.exception))
        del without["city_change"]
        without["part"][0]["holds"].remove("city_change.")
        w = spanish.words(without, en)
        half = sentences.Line("front.city.inside", w.raw("front.city.inside").format(count="10,593", change=w.raw("change.down").format(percent=9, month="octubre")))
        self.assertIn(spanish.OPEN, half.text)
        with self.assertRaises(ValueError) as refused:          # and a real one, as the site would say it with the change still in English
            spanish.texts(without, en, ({**FOUND[0], "front.city.inside": ("October 2026", half.text)}, FOUND[1]))
        self.assertIn("front.city.inside leans on", str(refused.exception))


class WhatIsReadBack(unittest.TestCase):
    def test_every_string_a_part_holds_is_read_back(self):
        es, en = real()
        texts = every()
        read = {text.key for text in texts}
        for key, value in spanish.strings(es):
            if key.startswith(spanish.held(es)) and not key.startswith(spanish.APART):
                for name in ([f"{key}[{index}]" for index in range(len(value))] if isinstance(value, list) else [key]):
                    self.assertIn(name, read)
        self.assertTrue(all(spanish.whole(text.spanish) and text.spanish.strip() for text in texts))
        self.assertGreater(len(texts), 300)

    def test_only_what_a_part_holds_is_read_back(self):
        es, en = real()
        fewer = copy.deepcopy(es)
        fewer["part"][0]["holds"].remove("ui.notfound.")          # its strings are still in the file, and no part answers for them
        keys = {text.key for text in spanish.texts(fewer, en, FOUND)}
        self.assertFalse([key for key in keys if key.startswith("ui.notfound.")])
        self.assertIn("ui.notfound.headline", {text.key for text in every()})
        self.assertFalse([text.key for text in every() if text.key.startswith(spanish.APART)])

    def test_a_sentence_is_read_as_the_site_last_said_it(self):
        (text,) = of("front.headline.some")
        english = FOUND[1]["front.headline.some"]
        self.assertEqual((text.how, text.where, text.english), (spanish.EXAMPLE, *english))
        self.assertEqual(text.spanish, "48 de 51 códigos postales tuvieron un octubre normal. Tres no.")
        self.assertEqual(text.english, "48 of 51 zip codes had a normal October. Three didn't.")
        # The English beside it is the same use of the sentence, or nothing: never another month's.
        elsewhere = spanish.texts(*real(), (FOUND[0], {**FOUND[1], "front.headline.some": ("June 2026", "50 of 51 zip codes had a normal June. Three didn't.")}))
        self.assertIsNone(of("front.headline.some", elsewhere)[0].english)
        self.assertIsNone(of("front.headline.some", spanish.texts(*real(), (FOUND[0], {})))[0].english)

    def test_a_sentence_not_needed_yet_is_filled_with_made_up_figures_that_add_up(self):
        (text,) = of("front.city.above")
        self.assertEqual((text.how, text.where), (spanish.MADE_UP, ""))
        self.assertEqual(text.spanish, "En toda la ciudad hubo 12,410 delitos reportados, por encima del rango habitual de 11,022 a 12,093 y un 9% más que en "
                                       "octubre del año pasado.")
        self.assertEqual(text.english, "Citywide there were 12,410 offenses reported, above the usual range of 11,022 to 12,093 and up 9% from last October.")
        for key in ("front.city.high", "card.reading.above", "card.reading.flat.high", "usual.range", "front.row.outside.above"):
            made = spanish.numbers(key)
            self.assertGreater(made["count"], made["high"], key)
        for key in ("front.city.low", "card.reading.below", "card.reading.flat.low", "front.row.flagged.low"):
            made = spanish.numbers(key)
            self.assertLess(made["count"], made["low"], key)
        for key in ("front.city.inside", "card.reading.inside"):
            made = spanish.numbers(key)
            self.assertTrue(made["low"] <= made["count"] <= made["high"], key)
        self.assertEqual({spanish.numbers(key)["high"] for key in ("card.reading.none.above", "usual.none")}, {0})
        self.assertEqual({(made["low"], made["high"]) for made in map(spanish.numbers, ("card.reading.flat.above", "usual.flat"))}, {(4, 4)})
        (one,) = of("front.map.alt_quiet_one")
        self.assertTrue(one.spanish.endswith("Uno estuvo fuera de su rango habitual en octubre: 78209."))

    def test_one_of_several_flagged_zips_has_a_form_of_its_own(self):
        """ "Uno de los tres ... estuvo", where two of the three "estuvieron". No month on record has needed it."""
        for side, word in (("low", "bajo"), ("high", "alto")):
            (one,), (some,) = of(f"front.with_city.{side}.one_of"), of(f"front.with_city.{side}.some")
            self.assertEqual((one.how, one.spanish), (spanish.MADE_UP, f"Uno de los tres códigos postales marcados estuvo {word}, junto con la ciudad."))
            self.assertEqual(one.english, f"One of the three flagged zips was {side} along with the city.")
            self.assertEqual(some.spanish, f"Dos de los tres códigos postales marcados estuvieron {word}s junto con la ciudad.")
        w = spanish.words(*real())
        ed = lambda flagged, moved: SimpleNamespace(city_outside=True, flagged=["78201"] * flagged, flagged_with_city=["78201"] * moved,
                                                    city=SimpleNamespace(this=SimpleNamespace(side=rules.BELOW)))
        self.assertEqual(sentences.with_city(w, ed(3, 1)).text, "Uno de los tres códigos postales marcados estuvo bajo, junto con la ciudad.")
        self.assertEqual(sentences.with_city(w, ed(3, 2)).text, "Dos de los tres códigos postales marcados estuvieron bajos junto con la ciudad.")

    def test_a_part_of_a_sentence_is_read_alone_and_in_its_place(self):
        alone, inside = of("change.down")
        self.assertEqual((alone.how, alone.spanish, alone.english), (spanish.MADE_UP, "un 9% menos que en octubre del año pasado", "down 9% from last October"))
        self.assertEqual((inside.how, inside.spanish, inside.english),
                         (spanish.FRAMED, "El código postal 78216 tuvo 228 delitos reportados, un 9% menos que en octubre del año pasado.", None))
        alone, inside = of("city_change.up")
        self.assertEqual(inside.spanish, "El código postal 78216 tuvo 228 delitos reportados, un 9% menos que en octubre del año pasado, mientras que la "
                                         "ciudad subió un 5%.")
        self.assertEqual([text.spanish for text in of("change.from.up")],
                         ["más que en octubre del año pasado, cuando hubo 25", "El código postal 78216 tuvo 28 delitos reportados, más que en octubre del año "
                                                                               "pasado, cuando hubo 25."])
        self.assertEqual([text.spanish for text in of("fractions.1/2")], ["la mitad de las llamadas", "La mitad de las llamadas terminaron sin un reporte escrito."])
        self.assertEqual([text.spanish for text in of("fractions.about")], ["alrededor de dos de cada tres llamadas",
                                                                            "Alrededor de dos de cada tres llamadas terminaron sin un reporte escrito."])
        self.assertEqual([text.spanish for text in of("usual.none")], ["habitualmente cero", "Este mes hubo 2, habitualmente cero."])
        self.assertEqual([text.spanish for text in of("areas.two")],
                         ["zonas de patrullaje Noroeste y Norte", "Dónde está el código postal 78216: zonas de patrullaje Noroeste y Norte."])
        self.assertEqual([text.spanish for text in of("areas.names.SOUTH")], ["zona de patrullaje Sur", "Dónde está el código postal 78216: zona de patrullaje Sur."])

    def test_a_cards_count_and_reading_are_read_inside_a_title_that_has_its_english(self):
        alone, inside = of("card.reading.low")
        self.assertEqual(inside.spanish, "78216 en octubre de 2026: 289 delitos reportados, por debajo de su rango habitual de 310 a 398 por segundo mes seguido")
        self.assertEqual(inside.english, "78216 in October 2026: 289 offenses reported, below its usual 310 to 398 for a second month")
        self.assertEqual(of("card.counted.call")[1].spanish, "78216 en octubre de 2026: 1 llamada policial, donde habitualmente no hay")
        self.assertEqual(of("card.counted.none")[1].spanish, "78216 en octubre de 2026: ningún delito reportado, dentro de su rango habitual de 0 a 3")
        self.assertEqual(of("card.reading.few")[1].spanish, "78216 en octubre de 2026: 3 delitos reportados, demasiado pocos para evaluar")
        alone, inside = of("card.title.city")                   # alone, "San Antonio" came back as "Saint Anthony"
        self.assertEqual((alone.spanish, inside.how), ("San Antonio", spanish.FRAMED))
        self.assertEqual(inside.spanish, "San Antonio: 10,409 delitos reportados en octubre de 2026, por debajo de su rango habitual de 11,022 a 12,093 por "
                                         "segundo mes seguido")
        self.assertEqual(inside.english, "San Antonio: 10,409 offenses reported in October 2026, below its usual 11,022 to 12,093 for a second month")

    def test_a_made_up_count_is_on_the_side_its_string_names(self):
        """A sentence filled with made-up figures must still add up: "below" with a count under its range, and so on."""
        es, en = real()
        sided = {"below": 0, "above": 0, "inside": 0}
        for key, text in spanish.strings(es):
            if not key.startswith(spanish.held(es)) or "none" in key.split(".")[:-1]:       # a usual range of none: any count is above it
                continue
            if isinstance(text, list) or not {"low", "high", "usual"} & set(spanish.fields(text)):      # it states no range to be on a side of
                continue
            named, made = key.rpartition(".")[2].split("_"), spanish.numbers(key)
            if "below" in named or "low" in named:
                self.assertLess(made["count"], made["low"], key)
                sided["below"] += 1
            elif "above" in named or "high" in named:
                self.assertGreater(made["count"], made["high"], key)
                sided["above"] += 1
            elif "inside" in named:
                self.assertTrue(made["low"] <= made["count"] <= made["high"], key)
                sided["inside"] += 1
        self.assertTrue(all(count >= 10 for count in sided.values()), sided)
        for key in ("brief.reported.offenses.other", "brief.chart.calls.other", "brief.hours.all"):     # a count beside a range it is said to be inside
            made = spanish.numbers(key)
            self.assertTrue(made["low"] <= made["count"] <= made["high"], key)

    def test_a_briefs_sentence_not_needed_yet_is_filled_as_a_brief_fills_it(self):
        (two,) = of("brief.hours.two")
        self.assertEqual((two.how, two.spanish), (spanish.MADE_UP, "Dos horas del día tienen suficientes llamadas para evaluar. Las llamadas hechas alrededor de la 1 "
                                                                   "p.m. tuvieron una espera típica de 55 minutos, y las hechas alrededor de las 4 p.m., de 11."))
        self.assertEqual(two.english, "Two hours have enough calls to judge. Calls placed around 1 pm waited a typical 55 minutes, and around 4 pm 11.")
        (few,) = of("brief.hours.few.one")
        self.assertEqual(few.spanish, "La otra hora tiene menos de 50 llamadas con una espera registrada, demasiado pocas para dar una espera típica.")
        (line,) = of("brief.text.type")                         # a line of the copy as text, which is fields and marks
        self.assertEqual((line.spanish, line.english), ("Hurto 82 (75)", "Theft 82 (75)"))
        (saffe,) = of("look.who.saffe")
        self.assertEqual((saffe.spanish, saffe.english), ("Oficiales SAFFE, subestación Norte", "SAFFE officers, North substation"))

    def test_a_part_of_a_briefs_sentence_is_read_in_the_sentence_it_stands_in(self):
        inside = lambda key: [(text.how, text.spanish) for text in of(key)]
        self.assertEqual(inside("brief.types.down"), [(spanish.MADE_UP, "9% menos"), (spanish.FRAMED, "Hurto: 82 en los últimos 12 meses, 9% menos.")])
        self.assertEqual(inside("brief.types.none_before"), [(spanish.ALONE, "ninguno el año anterior"),
                                                             (spanish.FRAMED, "Hurto: 82 en los últimos 12 meses, ninguno el año anterior.")])
        self.assertEqual(inside("brief.types.before")[1][1], "Hurto: 82 en los últimos 12 meses, 25 el año anterior.")
        self.assertEqual(inside("brief.kinds.item.high")[1][1], "Un tipo de llamada estuvo fuera de su rango habitual: 12 llamadas sobre pelea, un número inusualmente "
                                                                "alto, por segundo mes seguido por encima del rango habitual de 3 a 9.")
        self.assertEqual(of("brief.kinds.item.high")[1].english, "One kind of call was outside its usual range: 12 fight calls, unusually high, a second month above "
                                                                 "the usual 3 to 9.")
        self.assertEqual(inside("brief.reported.offenses.one"),
                         [(spanish.ALONE, "1 delito"), (spanish.FRAMED, "Delitos reportados por día, mes a mes, de octubre de 2024 a octubre de 2026. En octubre de 2026 "
                                                                        "hubo 1 delito, dentro del rango habitual de 0 a 19.")])
        self.assertEqual(inside("brief.chart.calls.other")[1][1], "Llamadas policiales por día, mes a mes, de octubre de 2024 a octubre de 2026. En octubre de 2026 hubo "
                                                                  "12 llamadas, dentro del rango habitual de 0 a 19.")
        self.assertEqual(inside("brief.city.minutes.one"), [(spanish.ALONE, "un minuto"), (spanish.FRAMED, "La espera típica aquí para llamadas que no son de emergencia "
                                                                                                            "es alrededor de un minuto más larga que la de la ciudad.")])
        self.assertEqual(inside("brief.city.seconds.other")[1][1], "La espera típica aquí para llamadas que no son de emergencia es casi igual a la de la ciudad, 12 "
                                                                   "segundos más corta.")

    def test_a_receipts_made_up_figures_are_a_flags(self):
        for key in ("receipt.last.low", "receipt.kind.last.low.flat", "receipt.types.outside.low.one", "receipt.city.why.lowest", "receipt.kind.headline.flat"):
            made = spanish.numbers(key)
            self.assertLess(made["count"], made["low"], key)
        for key in ("receipt.last.high", "receipt.kind.last.high.flat", "receipt.kind.last.high.none", "receipt.city.why.highest"):
            made = spanish.numbers(key)
            self.assertGreater(made["count"], made["high"], key)
        self.assertEqual({(made["low"], made["high"]) for made in map(spanish.numbers, ("receipt.kind.headline.none", "receipt.kind.last.high.none"))}, {(0, 0)})
        self.assertEqual({(made["low"], made["high"]) for made in map(spanish.numbers, ("receipt.kind.headline.flat", "receipt.kind.last.low.flat"))}, {(4, 4)})
        (flat,) = of("receipt.kind.last.low.flat")
        self.assertEqual((flat.spanish, flat.english), ("En septiembre también estuvo por debajo del número habitual, con 2 frente a 4.",
                                                        "September was below it too, with 2 against a usual 4."))
        (officers,) = of("receipt.calls.text.officers")         # kinds police start, in the list of them
        self.assertEqual(officers.spanish, "Iniciadas por oficiales: Detención de tránsito 96 (habitual de 110 a 187); Ronda de patrulla 31 (habitual de 36 a 64).")
        (none,) = of("receipt.kind.chart.alt_none")             # a kind the zip had none of is not eight a day
        self.assertTrue(none.spanish.endswith("En los primeros doce meses no hubo ninguna. En septiembre hubo 0.1 por día y en octubre, 0.2."))

    def test_a_type_is_read_with_its_article_alone_and_as_a_sentences_subject(self):
        ways = lambda key: [(text.how, text.spanish, text.english) for text in of(key)]
        self.assertEqual(ways("receipt.types.named.plural"), [(spanish.MADE_UP, "los hurtos", "theft"),
                                                              (spanish.FRAMED, "Los hurtos estuvieron por debajo de su rango habitual en octubre.",
                                                               "Theft was below its usual range in October.")])
        self.assertEqual(ways("receipt.types.named.feminine")[1][1], "La falsificación estuvo por debajo de su rango habitual en octubre.")
        self.assertEqual(ways("receipt.types.named.one")[1][1], "El vandalismo estuvo por debajo de su rango habitual en octubre.")
        self.assertEqual(ways("receipt.types.named.feminine_plural")[1][1:], ("Las infracciones de armas estuvieron por debajo de su rango habitual en octubre.",
                                                                              "Weapons violations were below their usual range in October."))

    def test_a_line_of_the_corrections_log_is_said_of_the_pinned_pull_or_of_a_made_up_one(self):
        """The first real pull is pinned: December 7, 2026. The six lines the log says of it are read back as it says them, with its
        figures. Every other line is said of a made-up pull, and the made-up pull must be one the log says that line of."""
        english = sentences.Words.load("en")
        lines = [key for key, _ in spanish.strings(real()[1]) if key.startswith("corrections.city.") and key != "corrections.city.verdict"]
        self.assertEqual(len(lines), 12)
        for key in lines:
            said = sentences.correction(english, spanish.a_pull(key))
            self.assertEqual(said[key.rpartition(".")[2].partition("_")[0]].key, key)
        ways = lambda key: [(text.how, text.spanish, text.english) for text in of(key)]
        pinned = {"corrections.city.headline": ("82 cifras publicadas cambiaron", "82 published figures changed"),
                  "corrections.city.text_span": ("La descarga de diciembre difiere de 82 cifras publicadas aquí, en 24 meses de abril de 2023 a octubre de 2026.",
                                                 "The December pull differs from 82 figures published here, in 24 months from April 2023 to October 2026."),
                  "corrections.city.others": ("Tipos de delito, reportes policiales y zonas de patrullaje.", "Types of offense, police reports and patrol areas."),
                  "corrections.city.verdicts": ("Dos lecturas cambiaron", "Two readings changed"),      # the count opens the line: the code gives it a capital
                  "corrections.city.verdict": ("Delitos reportados, enero de 2026", "Reported crime, January 2026"),
                  "corrections.city.data": ("Los 436 cambios, como archivo de datos", "All 436 changes, as a data file")}
        for key, (ours, theirs) in pinned.items():
            self.assertEqual(ways(key), [(spanish.EXAMPLE, ours, theirs)], key)
            self.assertEqual([text.where for text in of(key)], ["the pull of December 7, 2026"], key)     # said the same way in both languages
        made_up = [key for key in lines if key not in pinned]
        self.assertEqual(len(made_up), 7)
        for key in made_up:
            self.assertNotIn(spanish.EXAMPLE, [text.how for text in of(key)], key)
        self.assertEqual(ways("corrections.city.text"), [(spanish.MADE_UP, "La descarga de diciembre difiere de 12 cifras publicadas aquí, de septiembre y octubre.",
                                                         "The December pull differs from 12 figures published here, for September and October.")])
        self.assertEqual(ways("corrections.city.headline_none"), [(spanish.ALONE, "Ninguna cifra publicada cambió", "No published figure changed")])
        self.assertEqual(ways("corrections.city.data_one")[0][1:], ("El único cambio, como archivo de datos", "The 1 change, as a data file"))
        with mock.patch.object(spanish, "a_pull", return_value=spanish.a_pull("corrections.city.text_none")), self.assertRaisesRegex(ValueError, "is said as"):
            spanish.of_the_log(english, "corrections.city.text")       # a made-up pull the log says another line of is refused

    def test_how_to_cite_a_page_is_said_by_the_sites_own_code(self):
        english = real()[1]
        self.assertEqual(sorted(spanish.CITED), sorted(key.removeprefix("data.cite.") for key, _ in spanish.strings(english) if key.startswith("data.cite.")))
        (kind,) = of("data.cite.receipt.kind")
        self.assertEqual(kind.spanish, "SA Zips, código postal 78216, llamadas policiales, Pelea, octubre de 2026, https://sazips.com/78216/2026-10/calls/fight. "
                                       "Datos: SAPD Calls for Service, Open Data SA, Ciudad de San Antonio, CC BY.")
        self.assertEqual(kind.english, "SA Zips, zip 78216, police calls, Fight, October 2026, https://sazips.com/78216/2026-10/calls/fight. Data: SAPD Calls for "
                                       "Service, Open Data SA, City of San Antonio, CC BY.")
        (about,) = of("data.cite.about")
        self.assertEqual(about.spanish, "SA Zips, Acerca de, octubre de 2026, https://sazips.com/about.")
        (cite,) = of("ui.copy.cite")                            # and under its label, as a copy as text carries it
        self.assertTrue(cite.spanish.startswith("Cómo citar: SA Zips, métodos, octubre de 2026, https://sazips.com/methods. Datos: "))

    def test_a_copys_marks_are_read_with_a_pages_own_lines_between_them(self):
        only = lambda key: of(key)[0].spanish
        self.assertEqual(only("ui.copy.verdict"), "78201: Delitos reportados, agosto de 2026. Publicado 336, Dentro de su rango habitual, habitual de 290 a 360. "
                                                  "Ahora 286, Por debajo de su rango habitual, habitual de 290 a 360.")
        self.assertEqual(only("ui.copy.side"), "Publicado 336, Dentro de su rango habitual, habitual de 290 a 360")    # one side alone: what was published
        self.assertEqual(only("ui.copy.counted"), "82 delitos. Rango habitual de 22 a 62.")
        self.assertEqual(only("ui.copy.counted_few"), "3 delitos (habitual de 1 a 9).")
        self.assertEqual(only("ui.copy.where"), "78235, zona de patrullaje Sur")
        self.assertEqual(only("ui.copy.question"), "1. ¿Es este un sitio oficial de la ciudad o de la policía?")
        self.assertEqual(only("ui.index.pattern"), "- `{month}/zips`: La lista de todos los códigos postales de un mes")
        self.assertTrue(only("ui.index.parts").startswith("En una dirección, {month} es un año y un mes, como 2026-10 para octubre de 2026. {zip} son"))
        self.assertEqual(only("ui.about.touch.write"), "Escriba a contact@sazips.com.")

    def test_a_translated_pages_letter_names_the_page_at_the_translated_site(self):
        """ "Report a problem with the translation" starts a letter that gives the page a reader is on, which is the Spanish site's. Its last two
        lines are a receipt's letter's own, in both languages."""
        (page,) = of("ui.translation.mail.page")
        self.assertEqual((page.how, page.spanish, page.english),
                         (spanish.MADE_UP, "Página: https://es.sazips.com/78216/2026-10", "Page: https://es.sazips.com/78216/2026-10"))
        for words in real():
            letter, receipts = words["ui"]["translation"]["mail"], words["receipt"]["report_mail"]
            self.assertEqual([letter[line] for line in ("page", "ask")], [receipts[line] for line in ("page", "ask")])

    def test_an_hour_is_read_as_an_axis_writes_it_and_as_a_sentence_says_it(self):
        self.assertEqual([(text.spanish, text.english) for text in of("hours.names[13]")], [("1 p.m.", "1 pm")])
        alone, inside = of("brief.hours.said[13]")
        self.assertEqual((alone.how, alone.spanish, alone.english), (spanish.ALONE, "la 1 p.m.", "1 pm"))
        self.assertEqual((inside.how, inside.spanish), (spanish.FRAMED, "Solo las llamadas hechas alrededor de la 1 p.m. tienen suficientes llamadas con una espera "
                                                                        "registrada para evaluar. Tuvieron una espera típica de 55 minutos."))
        self.assertEqual(inside.english, "Only calls placed around 1 pm have enough timed calls to judge. They waited a typical 55 minutes.")
        self.assertEqual(of("brief.hours.said[14]")[0].spanish, "las 2 p.m.")

    def test_a_number_a_month_and_an_hour(self):
        self.assertEqual([(text.how, text.spanish) for text in of("numbers.words[1]")], [(spanish.ALONE, "uno")])
        self.assertEqual([(text.how, text.spanish) for text in of("numbers.words[2]")],
                         [(spanish.ALONE, "dos"), (spanish.FRAMED, "Los otros dos códigos postales estuvieron dentro de su rango habitual.")])
        self.assertEqual([(text.spanish, text.english) for text in of("months.names[0]")], [("enero", "January"), ("5 de enero de 2026", "January 5, 2026")])
        self.assertEqual([(text.spanish, text.english) for text in of("months.short.names[2]")], [("mar 2026", "Mar 2026")])      # never "mar" alone
        self.assertEqual([(text.how, text.spanish) for text in of("ui.front.go")], [(spanish.ALONE, "Ir")])
        self.assertEqual([text.spanish for text in of("dates.span_year")], ["del 1 de septiembre al 31 de octubre de 2026"])
        self.assertEqual([text.spanish for text in of("dates.span")], ["del 1 de diciembre de 2025 al 31 de enero de 2026"])
        self.assertEqual([text.spanish for text in of("lists.last")], ["78216 y 78240"])

    def test_what_was_tried_is_still_read_back_and_a_text_is_read_once(self):
        es, en = real()
        texts = spanish.spanish_texts(es, en, FOUND)
        self.assertEqual(len(texts), len(set(texts)))
        self.assertEqual(texts[:len(texts) - len(spanish.tried(es))], list(dict.fromkeys(text.spanish for text in every())))
        again = copy.deepcopy(es)
        again.setdefault("tried", {}).setdefault("front.headline.one", []).extend(["Uno no lo tuvo.", "uno"])
        more = spanish.spanish_texts(again, en, FOUND)
        self.assertEqual(more[-1], "Uno no lo tuvo.")           # "uno" is a word already read, and is not sent twice
        self.assertEqual(len(more), len(texts) + 1)

    def test_the_read_back_takes_the_sentences_file(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        record, held = Path(folder.name) / "record", Path(folder.name) / "readback.json"
        record.mkdir()
        sent = []

        def google(request, timeout=None):
            asked = json.loads(request.data.decode("utf-8"))["q"]
            sent.extend(asked)
            return contextlib.closing(io.BytesIO(json.dumps({"data": {"translations": [{"translatedText": f"en:{text}"} for text in asked]}}).encode("utf-8")))

        arguments = ["--sentences", str(spanish.SPANISH), "--record", str(record), "--held", str(held)]
        every_text = spanish.spanish_texts(*real(), FOUND)
        self.assertGreater(sum(map(len, every_text)), readback.BUDGET)       # more than one run may send: the record is what makes a run small
        already = every_text[:len(every_text) * 3 // 4]
        with mock.patch.dict(os.environ, {readback.ENVIRONMENT: "k"}, clear=True), mock.patch.object(spanish, "examples", return_value=FOUND), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertNotEqual(readback.main(arguments, opener=google, today="2026-12-05"), 0)     # from nothing, the run is refused whole
            self.assertEqual(sent, [])
            readback.save(record / readback.RECORD, {text: {"en": f"en:{text}", "read": "2026-12-04"} for text in already})
            self.assertEqual(readback.main(arguments, opener=google, today="2026-12-05"), 1)        # read, and the copy is still empty
            self.assertEqual(sent, every_text[len(already):])
            self.assertEqual(readback.main([*arguments, "--take"]), 0)
            self.assertEqual(readback.main(arguments, opener=google), 0)
        self.assertEqual(len(every_text), len(json.loads(held.read_text(encoding="utf-8"))))
        self.assertEqual(len(sent), len(every_text) - len(already))                                 # nothing was sent a second time


class ThePage(unittest.TestCase):
    def test_it_is_in_step_with_the_two_files_and_the_readings(self):
        self.assertEqual((REPO / "docs" / "sentences-es.md").read_text(encoding="utf-8"), spanish.page(*real(), spanish.readings(), FOUND),
                         "run: python -m sazips.spanish > docs/sentences-es.md")

    def test_it_sets_each_sentence_beside_its_english_and_what_came_back(self):
        es, en = real()
        read = {"48 de 51 códigos postales tuvieron un octubre normal. Tres no.": {"en": "48 of 51 zip codes had a normal October. Three didn’t.", "read": "2026-12-05"},
                "un 9% menos que en octubre del año pasado": {"en": "9% less than in October of last year", "read": "2026-12-05"},
                "El código postal 78216 tuvo 228 delitos reportados, un 9% menos que en octubre del año pasado.":
                    {"en": "Zip code 78216 had 228 reported crimes | 9% less", "read": "2026-12-05"}}
        page = spanish.page(es, en, read, FOUND)
        self.assertIn("| `some`, example: October 2026 | 48 of 51 zip codes had a normal October. Three didn't. | 48 de 51 códigos postales tuvieron un octubre "
                      "normal. Tres no. | \"48 of 51 zip codes had a normal October. Three didn’t.\" |", page)
        self.assertIn("| `down`, made up | down 9% from last October | un 9% menos que en octubre del año pasado | \"9% less than in October of last year\" |", page)
        self.assertIn("| `down`, in its place | - | El código postal 78216 tuvo 228 delitos reportados, un 9% menos que en octubre del año pasado. | "
                      "\"Zip code 78216 had 228 reported crimes \\| 9% less\" |", page)
        self.assertIn("| `one`, example: June 2026 | 50 of 51 zip codes had a normal June. One didn't. | 50 de 51 códigos postales tuvieron un junio normal. Uno no. "
                      f"| {spanish.UNREAD} |", page)
        self.assertIn(f"**Read back.** 3 of the {len(every())} Spanish texts here have been read back into English by Google's Cloud Translation. 1 came back as "
                      "the site's own English, word for word.", page)
        self.assertIn("### `front.headline`\n\n| String | English | Spanish | Read back |\n| --- | --- | --- | --- |\n| `all`, example:", page)
        self.assertIn("### `numbers.words`", page)
        self.assertIn("| `[2]`, in its place | The other two zip codes were inside their usual range. |", page)
        unread = spanish.page(es, en, {}, FOUND)
        self.assertIn(f"**Not read back yet:** none of the {len(every())} Spanish texts here has been read back into English.", unread)

    def test_it_says_whether_each_part_is_approved(self):
        es, en = real()
        proposed, approved = copy.deepcopy(es), copy.deepcopy(es)
        for part in proposed["part"]:
            part.pop("approved_on", None)
            part["open"] = True
        for part in approved["part"]:
            part.pop("open", None)
            part["approved_on"] = "2026-12-06"
        name, brief = es["part"][0]["name"], es["part"][1]["name"]
        page = spanish.page(proposed, en, {}, FOUND)
        self.assertIn(f"- **{name}:** proposed, not approved. 248 strings.", page)          # a list's words are counted one by one
        self.assertIn(f"- **{brief}:** proposed, not approved. 351 strings.", page)         # 350 until the lifeline's line, December 8, 2026
        self.assertIn(f"## {name} (proposed)\n", page)
        page = spanish.page(approved, en, {}, FOUND)
        self.assertIn(f"- **{name}:** approved by the owner, 2026-12-06. ", page)
        self.assertIn(f"## {name}\n", page)
        self.assertNotIn("proposed", page)
        one_open = copy.deepcopy(approved)                      # each part says its own
        one_open["part"][1] = {**proposed["part"][1]}
        page = spanish.page(one_open, en, {}, FOUND)
        self.assertIn(f"- **{name}:** approved by the owner, 2026-12-06. 248 strings.\n- **{brief}:** proposed, not approved. 351 strings.\n", page)
        self.assertIn(f"## {name}\n", page)
        self.assertIn(f"## {brief} (proposed)\n", page)
        self.assertEqual(spanish.page({key: value for key, value in es.items() if key != "part" and key in spanish.WHOLE + ("brief", "approved")}, en, {}, ({}, {})),
                         "# The site's sentences in Spanish\n\nNone is written yet.\n")

    def test_it_lists_what_was_tried_with_what_it_read_back_as(self):
        es, en = real()
        again = copy.deepcopy(es)
        again["tried"] = {"front.headline.one": ["Uno no lo tuvo."]}
        page = spanish.page(again, en, {"Uno no lo tuvo.": {"en": "One did not have it.", "read": "2026-12-05"}}, FOUND)
        self.assertIn("## Reworked after reading back\n", page)
        self.assertIn("| `front.headline.one` | Uno no lo tuvo. | \"One did not have it.\" | 50 de 51 códigos postales tuvieron un junio normal. Uno no. |", page)
        # "Now" is the string's text nearest what was tried: a part of a sentence in its place, where that is what was tried.
        again["tried"] = {"fractions.about": ["Cerca de dos de cada tres llamadas terminaron sin un reporte escrito."], "usual.none": ["habitualmente ninguno"]}
        page = spanish.page(again, en, {}, FOUND)
        self.assertIn(f"| `fractions.about` | Cerca de dos de cada tres llamadas terminaron sin un reporte escrito. | {spanish.UNREAD} | "
                      "Alrededor de dos de cada tres llamadas terminaron sin un reporte escrito. |", page)
        self.assertIn(f"| `usual.none` | habitualmente ninguno | {spanish.UNREAD} | habitualmente cero |", page)
        without = copy.deepcopy(es)
        without.pop("tried", None)
        self.assertNotIn("Reworked after reading back", spanish.page(without, en, {}, FOUND))

    def test_same_words_are_the_same_whatever_their_capitals_and_marks(self):
        text = spanish.Text("k", spanish.ALONE, "", "Tres no.", "Three didn't.")
        self.assertTrue(spanish.same(text, {"Tres no.": {"en": "three didn’t"}}))
        self.assertFalse(spanish.same(text, {"Tres no.": {"en": "Three no."}}))
        self.assertFalse(spanish.same(text, {}))
        self.assertFalse(spanish.same(spanish.Text("k", spanish.FRAMED, "", "Tres no.", None), {"Tres no.": {"en": "Three didn't."}}))


class TheSitesOwnCode(unittest.TestCase):
    """What the code that fills a sentence does for a language that is not English, and still does for English."""

    def test_a_short_month_and_its_year_have_a_form_of_their_own(self):
        w = spanish.words(*real())
        self.assertEqual((w.month_year("2026-10"), w.month_year("2026-10", short=True)), ("octubre de 2026", "oct 2026"))
        english = sentences.Words.load("en")
        self.assertEqual((english.month_year("2026-10"), english.month_year("2026-10", short=True)), ("October 2026", "Oct 2026"))

    def test_a_month_that_opens_a_cards_title_takes_a_capital(self):
        w = spanish.words(*real())
        self.assertEqual(sentences.card_front(w, "2026-10", "Uno no.").text, "Octubre de 2026: Uno no.")
        self.assertEqual(sentences.card_front(sentences.Words.load("en"), "2026-10", "One didn't.").text, "October 2026: One didn't.")

    def test_an_hour_inside_a_sentence_has_a_form_of_its_own(self):
        """Spanish gives an hour its article in a sentence, "alrededor de la 1 p.m.", and none on a chart's axis. English says both alike."""
        w = spanish.words(*real())
        self.assertEqual((w.hour(13), w.hour(13, said=True), w.hour(14, said=True), w.hour(0, said=True)), ("1 p.m.", "la 1 p.m.", "las 2 p.m.", "las 12 a.m."))
        english = sentences.Words.load("en")
        self.assertEqual(english.raw("brief.hours.said"), english.raw("hours.names"))
        self.assertEqual((english.hour(13), english.hour(13, said=True)), ("1 pm", "1 pm"))
        reading = lambda minutes: waits.Reading(calls=200, timed=150, by_officer=0, no_arrival=50, median=minutes * 60, needed=50)
        by_hour = {hour: reading(55 if hour == 13 else 11 if hour == 16 else 20) for hour in range(24)}
        self.assertEqual(sentences.hours(w, by_hour)[0].text, "Las llamadas hechas alrededor de la 1 p.m. esperaron más que las demás: una espera típica de 55 minutos. "
                                                              "En las otras horas fue de 11 a 20.")
        two = {hour: by_hour[hour] if hour in (13, 16) else waits.Reading(calls=40, timed=30, by_officer=0, no_arrival=10, needed=50) for hour in range(24)}
        self.assertEqual(sentences.hours(w, two)[0].text, "Dos horas del día tienen suficientes llamadas para evaluar. Las llamadas hechas alrededor de la 1 p.m. "
                                                          "tuvieron una espera típica de 55 minutos, y las hechas alrededor de las 4 p.m., de 11.")
        self.assertEqual(sentences.hours(english, two)[0].text, "Two hours have enough calls to judge. Calls placed around 1 pm waited a typical 55 minutes, and around 4 pm 11.")

    def test_a_type_of_offense_takes_its_article_when_a_sentence_names_it(self):
        """ "Los hurtos estuvieron por debajo de su rango habitual": the article goes by the name's gender and number. English names a type bare."""
        w, english = spanish.words(*real()), sentences.Words.load("en")
        vandalism, theft, forgery, weapons = "Destruction/Damage/Vandalism of Property", "Larceny/Theft Offenses", "Counterfeiting/Forgery", "Weapon Law Violations"
        self.assertEqual([w.named(name) for name in (vandalism, theft, forgery, weapons)], ["el vandalismo", "los hurtos", "la falsificación", "las infracciones de armas"])
        self.assertEqual(set(english.raw("receipt.types.named").values()), {"{said}"})
        self.assertEqual([english.named(name) for name in (vandalism, theft, weapons)], ["vandalism", "theft", "weapons violations"])
        whole, small, big = [200 + 10 * n for n in range(12)], [40 + 2 * n for n in range(12)], [120 + 6 * n for n in range(12)]
        made = lambda before, last, this: rules.judge({**dict(zip(months.span("2025-09", "2026-08"), before)), "2026-09": last, "2026-10": this}, "2026-10", "2023-01")
        say = lambda words, counts, *types: " ".join(line.text for line in sentences.drove(words, made(whole, *counts), [(name, made(*rest)) for name, *rest in types]))
        self.assertEqual(say(w, (150, 140), (theft, small, 20, 18), (forgery, small, 20, 18)),
                         "Ningún tipo representa por sí solo la mayor parte de la baja. La falsificación y los hurtos estuvieron por debajo de su rango habitual en "
                         "octubre. Los dos tipos también estuvieron por debajo de su rango habitual en septiembre.")
        self.assertEqual(say(w, (150, 140), (theft, big, 60, 50), (vandalism, small, 70, 75)),
                         "La mayor parte de la baja está en los hurtos. Los hurtos estuvieron por debajo de su rango habitual en octubre. También estuvieron por debajo "
                         "de su rango habitual en septiembre. El vandalismo fue en sentido contrario en octubre, por encima de su rango habitual.")
        self.assertEqual(say(english, (150, 140), (theft, big, 60, 50), (vandalism, small, 70, 75)),
                         "Most of the drop is theft. Theft was below its usual range in October. It was below its usual range in September as well. Vandalism went the "
                         "other way in October, above its usual range.")

    def test_the_methods_page_quotes_a_briefs_own_count_of_a_call_named_for_a_crime(self):
        """The English entry is held to a brief's own count, "calls reporting a rape" (tests/test_methods.py). The Spanish entry quotes the Spanish count."""
        w = spanish.words(*real())
        counted = sentences.counted(w, "Rape", 11)
        self.assertEqual(counted, "11 llamadas que reportan la violación de una persona")
        self.assertIn('"' + counted.removeprefix("11 ") + '"', w.raw("ui.methods.counted.reporting.text"))

    def test_a_methods_example_says_which_side_of_the_limit_a_month_is_on(self):
        """English says "past the flag line" on either side. "Más allá de la línea" came back as "above" in the example of a month below, and
        "pasan el límite" as "exceed" of two months below it, so the Spanish names the side each time."""
        w = spanish.words(*real())
        for keys, side, other in ((("below", "low"), "por debajo de", "por encima"), (("above", "high"), "por encima de", "por debajo")):
            for key in keys:
                said = w.raw(f"methods.example.{key}")
                self.assertEqual((key, said.count(side), other in said), (key, 2, False))

    def test_a_receipts_copy_says_its_reading_in_the_receipts_own_words(self):
        """The copy as text had taken the reading's words from the rule, which has them in English only."""
        english, w = sentences.Words.load("en"), spanish.words(*real())
        for status in (rules.LOW, rules.HIGH):
            self.assertEqual(english.raw("ui.receipt")[status], sentences.capital(rules.WORDS[status]))
        self.assertEqual((w.raw("ui.receipt")[rules.LOW], w.raw("ui.receipt")[rules.HIGH]), ("Inusualmente bajo", "Inusualmente alto"))
        self.assertEqual([text.spanish for text in of("receipt.text.status")], ["Lectura: Inusualmente bajo."])
        whole, big = [200 + 10 * n for n in range(12)], [120 + 6 * n for n in range(12)]
        series = {**dict(zip(months.span("2025-09", "2026-08"), whole)), "2026-09": 150, "2026-10": 140}
        v = rules.judge(series, "2026-10", "2023-01")
        theft = rules.judge({**dict(zip(months.span("2025-09", "2026-08"), big)), "2026-09": 60, "2026-10": 50}, "2026-10", "2023-01")
        copy_of = lambda words: sentences.receipt_text(words, "78216", v, sentences.receipt(words, "78216", v, series, "2023-01", [("Larceny/Theft Offenses", theft)],
                                                                                           130, "2026-11-29"), "https://sazips.com/78216/2026-10/offenses").splitlines()
        self.assertEqual(copy_of(w)[:3], ["SA Zips · comprobante · código postal 78216 · octubre de 2026", "",
                                          "Lectura: Inusualmente bajo. El código postal 78216 tuvo 140 delitos reportados en octubre. Su rango habitual es de 207 a 310. "
                                          "En septiembre también estuvo por debajo de su rango, con 150 frente a un rango habitual de 200 a 300."])
        self.assertEqual(copy_of(english)[2], "Finding: Unusually low. 78216 had 140 offenses reported in October. Its usual range is 207 to 310. September was below "
                                              "its range too, with 150 against a usual 200 to 300.")

    def test_an_offense_with_no_form_for_a_sentence_is_said_as_its_label(self):
        w = spanish.words(*real())
        self.assertEqual(w.offense("Weapon Law Violations")["said"], "infracciones de armas")
        self.assertEqual(w.offense("Larceny/Theft Offenses")["said"], "hurtos")
        self.assertEqual(w.offense("Not a group the city has"), {"label": "Not a group the city has", "said": "Not a group the city has"})
        english = sentences.Words.load("en")
        self.assertEqual(english.offense("Larceny/Theft Offenses"), english.raw("names.offenses")["Larceny/Theft Offenses"])


FIXED = [   # where the English says this, the Spanish says that: the glossary's word, one way everywhere
    (r"\busual range\b", r"rango habitual"), (r"\bunusually high\b", r"inusualmente alt"), (r"\bunusually low\b", r"inusualmente baj"),
    (r"\btoo few to judge\b", r"demasiado poc[oa]s para evaluar"), (r"\boffenses? reported\b", r"delitos? reportados?"), (r"\bflagged\b", r"marc"),
    (r"\bzips?\b", r"códigos? postal(es)?"), (r"\bbrief\b", r"resumen"), (r"\breceipt\b", r"comprobante"), (r"\bby chance\b", r"azar"),
    (r"\btwo months running\b", r"dos meses seguidos"), (r"\bsecond month\b", r"segundo mes seguido"), (r"\bcitywide\b", r"en toda la ciudad"),
    (r"\bcorrections log\b", r"historial de correcciones"), (r"\branking\b", r"ranking"), (r"\bpolice calls?\b", r"llamadas? policial(es)?"),
    (r"\bsan antonio police\b(?! data| calls)", r"policía de san antonio"), (r"\bnormal\b", r"normal"), (r"\bthe city's files\b", r"archivos de datos de la ciudad"),
    (r"\bpatrol areas?\b", r"zonas? de patrullaje"), (r"\brecords\b", r"registr(os|a)\b"), (r"\baverage\b", r"promedi(o|an?)\b"), (r"\bmap\b", r"mapa"),
    (r"\bflag line\b", r"límite para quedar marcado"), (r"(?<!cloud )\btranslation\b", r"traducción"),
]
SAME = {"lists.comma", "card.picture", "card.title.city", "card.title.front", "areas.names.CENTRAL", "areas.names.DOWNTOWN", "ui.site.name", "ui.site.maker",
        "ui.front.find_example", "ui.front.legend_normal", "dates.month_short",      # a name, a code, or a form both languages write alike
        "brief.text.type", "brief.text.type_alone", "brief.text.year", "brief.text.part", "brief.text.kind", "brief.text.kind_out", "brief.text.ended_item",
        "ui.brief.waits.minutes",                                                    # a line of the copy as text that is fields and marks, and "min"
        "receipt.text.month", "receipt.text.type",
        "ui.methods.outcomes.city.report", "ui.methods.outcomes.city.none", "ui.methods.outcomes.city.cancelled",       # the city's own labels
        "ui.questions.source.link", "ui.questions.more.link",                                                            # and its own names for things
        "ui.index.item", "ui.index.pattern", "ui.index.link", "ui.copy.link", "ui.copy.entry", "ui.copy.where", "ui.copy.counted", "ui.copy.counted_few",
        "ui.copy.pair", "ui.copy.example", "ui.copy.question", "ui.copy.verdict", "ui.copy.side",                        # the marks that set a copy's parts apart
        "methods.example.both", "methods.example.one", "methods.notcovered.names", "corrections.city.others", "corrections.city.verdict"}
# A string that opens with a small letter where the English opens with a capital. A month and a patrol area are
# written small in Spanish, and each of these stands inside a line, after other words. `ui.site.edition` does not:
# it is a label that opens with a month, and the builder gives it its capital when the Spanish site is built.
# An hour inside a sentence opens with its article, "la 1 p.m.", where the English opens with its digit.
# A month in the copy's list of twelve stands after other words, as a chart's axis writes it: "sep 2025 9.4".
# So does a month on a bar of the methods page's example: "sep 7.5, oct 8.0".
SMALL = ("months.", "dates.month", "dates.span", "areas.", "ui.site.edition", "brief.hours.said", "receipt.text.month", "methods.example.both",
         "methods.example.one")


class TheSentencesThemselves(unittest.TestCase):
    def pairs(self):
        es, en = real()
        theirs = dict(spanish.strings(en))
        for key, value in spanish.strings(es):
            if key.startswith(spanish.held(es)) and not key.startswith(spanish.APART):
                for index, (ours, english) in enumerate(zip(value, theirs[key]) if isinstance(value, list) else [(value, theirs[key])]):
                    yield (f"{key}[{index}]" if isinstance(value, list) else key), ours, english

    def test_each_is_held_to_what_google_read_it_back_as(self):
        read = spanish.readings()
        unread = [text for text in spanish.spanish_texts(*real(), FOUND) if text not in read]
        self.assertEqual(unread, [], "these have no reading in sazips/strings/readback.json: the job reads them, and --take copies the readings")

    def test_the_repositorys_own_copy_holds_nothing_the_spanish_does_not_say(self):
        held = readback.load(spanish.READINGS)
        texts = set(glossary.spanish(glossary.load())) | set(names.spanish_texts(names.load())) | set(spanish.spanish_texts(*real(), FOUND))
        self.assertEqual(sorted(set(held) - texts)[:5], [])
        self.assertGreater(len(held), 900)

    def test_a_fixed_term_is_said_the_glossarys_way(self):
        for key, ours, english in self.pairs():
            said = re.sub(r"\{\w+\}", " ", english.replace("SA Zips", " ")).lower()
            for there, here in FIXED:
                if re.search(there, said):
                    self.assertRegex(ours.lower(), here, f"{key}: {english!r} is said as {ours!r}")

    def test_none_is_left_in_english(self):
        self.assertEqual({key for key, ours, english in self.pairs() if ours == english}, SAME)

    def test_none_opens_with_a_small_letter_where_the_english_opens_with_a_capital(self):
        opens = lambda text: text.lstrip("¿¡")[:1].isupper() or text[:1].isdigit()
        for text in every():
            if text.english is not None and opens(text.english) and not text.key.startswith(SMALL):
                self.assertTrue(opens(text.spanish), f"{text.key}: {text.spanish!r}")

    def test_what_a_translated_page_says_of_itself_promises_no_review(self):
        """The owner's words of December 5, 2026: no fluent reader is being sought, so the line and the About page's entry say what is so and
        never "yet", in either language."""
        es, en = real()
        said = lambda words: [value for key, value in spanish.strings(words) if key.startswith("ui.translation.")]
        self.assertEqual(len(said(es)), 7)
        for ours, english in zip(said(es), said(en)):
            self.assertNotRegex(ours.lower(), r"\b(todavía|aún|pronto|por ahora|hasta que)\b")
            self.assertNotRegex(english.lower(), r"\b(yet|soon|for now|until)\b")

    def test_the_reader_is_never_addressed_as_tu(self):
        for key, ours, _ in self.pairs():
            self.assertNotRegex(ours.lower(), r"\b(tú|tu|tus|ti|te|contigo)\b", key)

    def test_a_count_never_reads_as_a_day_of_the_month(self):
        """ "Los 25 de octubre" is October 25. A number stands before "de" and a month only where it is a date, after "el", "al" or "del"."""
        months = "|".join(real()[0]["months"]["names"])
        dated = 0
        for text in every():
            for found in re.finditer(rf"(\S+) \d+ de ({months})\b", text.spanish):
                dated += 1
                self.assertIn(found[1].lower(), ("el", "al", "del"), f"{text.key}: {text.spanish!r}")
        self.assertGreater(dated, 3)

    def test_a_string_fills_with_the_fields_the_code_gives_it(self):
        """Every Spanish string takes the same fields as its English, so the code that fills one fills the other."""
        for key, ours, english in self.pairs():
            self.assertEqual(spanish.fields(ours), spanish.fields(english), key)


if __name__ == "__main__":
    unittest.main()
