"""A brief's map, and where the zip's figures stop.

scripts/make_locator.py draws each zip's picture, places the names on it and measures how much of the zip lies
inside San Antonio. It needs the city's boundary files, the Census Bureau's shapes and shapely, so it does not run
here. These tests check what it wrote for the two zips with a mocked-up brief, and everything the sentences and the
page make of it.
"""

import dataclasses
import json
import re
import tempfile
import tomllib
import unittest
from pathlib import Path

from sazips import brief, coverage, sentences
from sazips.site import build, maps

from .test_brief import AREAS, AREAS_PATH, BRIEFS, MONTH, PAGES, PULLED, TABLES, WORDS

REPOSITORY = Path(__file__).parent.parent
MEASURED = coverage.load()
ZIPS = ("78213", "78239")


def covered(inside, cities=(), outside=0.0, zip_code="78200"):
    return coverage.Coverage(zip_code, inside, tuple(cities), outside, "2026-11-24")


class TheShares(unittest.TestCase):
    """How much of each zip is inside San Antonio, by area, as measured on November 24, 2026."""

    def test_78213_is_seven_tenths_inside_and_the_rest_is_two_cities(self):
        c = MEASURED["78213"]
        self.assertEqual((c.inside, c.cities, c.outside), (70.2, (("Castle Hills", 28.4), ("Balcones Heights", 1.4)), 0.0))
        self.assertEqual(c.names, ("Castle Hills", "Balcones Heights"))
        self.assertFalse(c.whole)

    def test_78239_is_under_a_fifth_inside_and_most_of_it_is_outside_any_city(self):
        c = MEASURED["78239"]
        self.assertEqual((c.inside, c.cities, c.outside), (18.6, (("Windcrest", 27.4),), 54.0))

    def test_the_parts_add_up_to_the_zip(self):
        for zip_code, c in MEASURED.items():
            self.assertAlmostEqual(c.inside + sum(share for _, share in c.cities) + c.outside, 100, delta=coverage.LEAST, msg=zip_code)

    def test_no_part_listed_is_a_sliver(self):
        # Under half a percent, a part is as likely a difference between two drawings as land, and is not listed.
        for zip_code, c in MEASURED.items():
            for share in [share for _, share in c.cities] + ([c.outside] if c.outside else []):
                self.assertGreaterEqual(share, coverage.LEAST, zip_code)

    def test_a_zip_with_no_other_part_is_whole(self):
        self.assertTrue(covered(99.8).whole)
        self.assertFalse(covered(99.4, [("Castle Hills", 0.6)]).whole)
        self.assertFalse(covered(97.0, outside=3.0).whole)

    def test_a_zip_that_has_not_been_measured_gets_no_brief(self):
        unmeasured = dataclasses.replace(TABLES, coverage={"78239": MEASURED["78239"]})
        with self.assertRaisesRegex(brief.NoBrief, "nothing says how much of 78213 lies inside San Antonio"):
            brief.build(unmeasured, "78213", MONTH)
        with self.assertRaises(brief.NoBrief):
            brief.build(dataclasses.replace(TABLES, coverage=None), "78213", MONTH)


class ThePictures(unittest.TestCase):
    """The two files the generator writes for a zip: a picture, and the names set over it."""

    def test_each_is_a_plain_picture_with_no_words_in_it(self):
        for zip_code in ZIPS:
            locator = maps.load_locator(zip_code)
            picture = locator.picture.read_text()
            self.assertTrue(picture.startswith('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 700 400" width="700" height="400">'), zip_code)
            self.assertEqual((locator.width, locator.height), (700, 400))
            # Every name is text on the page, where it can be read aloud, translated and tapped. The picture loads nothing.
            for tag in ("<text", "<image", "<script", "href", "url("):
                self.assertNotIn(tag, picture, zip_code)

    def test_the_names_on_78213(self):
        locator = maps.load_locator("78213")
        self.assertEqual([name.text for name in locator.named("focus")], ["78213"])
        self.assertFalse(locator.named("focus")[0].chip)                      # it fits on the black part, in paper
        self.assertEqual([name.text for name in locator.named("city")], ["Castle Hills"])
        self.assertEqual(sorted(name.text for name in locator.named("road")), ["I-10", "Loop 410", "US 281"])
        # Every zip that borders it. The mockup had left off 78201 and 78231.
        self.assertEqual(sorted(name.text for name in locator.named("zip")), ["78201", "78212", "78216", "78229", "78230", "78231"])

    def test_the_names_on_78239(self):
        locator = maps.load_locator("78239")
        self.assertTrue(locator.named("focus")[0].chip)                       # no black part is large enough to hold the name
        self.assertEqual([name.text for name in locator.named("city")], ["Windcrest"])
        self.assertEqual(sorted(name.text for name in locator.named("road")), ["I-35", "Loop 410"])
        chips = {name.text: name.chip for name in locator.named("zip")}
        self.assertEqual(chips, {"78109": True, "78218": False, "78233": True, "78244": True})   # a chip where the name sits across hatching

    def test_a_city_too_small_to_name_on_the_picture_is_still_named_in_words(self):
        # Balcones Heights is 1.4% of 78213: hatched on the picture, with no room for its name.
        self.assertNotIn("Balcones Heights", [name.text for name in maps.load_locator("78213").names])
        self.assertIn("Balcones Heights", PAGES["78213"]["map"]["caption"])
        self.assertIn("Balcones Heights", PAGES["78213"]["map"]["alt"])
        self.assertIn("Balcones Heights", PAGES["78213"]["read"][-1])

    def test_every_name_sits_inside_the_picture(self):
        for zip_code in ZIPS:
            for name in maps.load_locator(zip_code).names:
                self.assertTrue(0 < name.x < 100 and 0 < name.y < 100, (zip_code, name))
                self.assertIn(name.kind, build.MAP_LOOK)

    def test_the_record_and_the_sentences_read_the_same_shares(self):
        for zip_code in ZIPS:
            record = json.loads((coverage.MEASURED / f"{zip_code}.json").read_text())
            self.assertEqual(coverage.read(record), MEASURED[zip_code])
            self.assertEqual(record["zip"], zip_code)

    def test_a_name_placed_by_hand_is_where_the_file_of_hand_placements_puts_it(self):
        by_hand = tomllib.loads((REPOSITORY / "scripts" / "locators.toml").read_text())
        self.assertEqual(sorted(by_hand), ["78213", "78239"])
        for zip_code, entry in by_hand.items():
            placed = {name.text: (name.x, name.y) for name in maps.load_locator(zip_code).names}
            for text, spot in entry["move"].items():
                self.assertEqual(placed[text], tuple(spot), (zip_code, text))

    def test_the_mockups_show_the_same_pictures(self):
        for zip_code in ZIPS:
            self.assertEqual((REPOSITORY / "design" / "mockups" / "assets" / f"locator-{zip_code}.svg").read_bytes(),
                             (coverage.MEASURED / f"{zip_code}.svg").read_bytes(), zip_code)


class TheWords(unittest.TestCase):
    """Three sentences are filled from the shares: under the map, in place of the map, and at the foot of the page."""

    def test_under_the_map(self):
        self.assertEqual(sentences.locator_caption(WORDS, "78213", MEASURED["78213"]).text,
                         "Zip 78213 is black where it is inside San Antonio, about 70% of its area. The hatched part is Castle Hills and "
                         "Balcones Heights, which have their own police. What happens there is not counted here. The inset shows the whole city.")
        self.assertEqual(sentences.locator_caption(WORDS, "78239", MEASURED["78239"]).text,
                         "Zip 78239 is black where it is inside San Antonio, about 19% of its area. The hatched part is Windcrest, which has "
                         "its own police, and land outside any city. What happens there is not counted here. The inset shows the whole city.")
        said = lambda c: sentences.locator_caption(WORDS, "78200", c).text
        self.assertEqual(said(covered(100.0)), "Zip 78200 is shown in black, and all of it is inside San Antonio. The inset shows the whole city.")
        self.assertIn("The hatched part is Olmos Park, which has its own police. What happens there", said(covered(91.0, [("Olmos Park", 9.0)])))
        self.assertIn("The hatched part is land outside any city. What happens there", said(covered(16.5, outside=83.5)))
        self.assertIn("The hatched part is Hill Country Village and Hollywood Park, which have their own police, and land outside any city.",
                      said(covered(69.0, [("Hill Country Village", 18.0), ("Hollywood Park", 12.0)], 1.0)))

    def test_in_place_of_the_map(self):
        alt = lambda zip_code, roads: " ".join(line.text for line in sentences.locator_alt(WORDS, zip_code, MEASURED[zip_code], roads))
        self.assertEqual(alt("78213", ["I-10", "Loop 410", "US 281"]),
                         "Map of zip 78213 and the zips around it, with I-10, Loop 410 and US 281 marked. "
                         "About 70% of the zip's area is inside San Antonio. The rest is Castle Hills and Balcones Heights.")
        self.assertEqual(alt("78239", []), "Map of zip 78239 and the zips around it. "
                                           "About 19% of the zip's area is inside San Antonio. The rest is Windcrest and land outside any city.")
        self.assertEqual(sentences.inside(WORDS, covered(100.0)).text, "All of the zip is inside San Antonio.")
        self.assertEqual(PAGES["78213"]["map"]["alt"], alt("78213", ["I-10", "Loop 410", "US 281"]))

    def test_at_the_foot_of_the_page(self):
        said = lambda c: sentences.covers(WORDS, c.zip_code, c).text
        only = "These are San Antonio Police figures only."
        self.assertEqual(said(covered(100.0)), only)
        self.assertEqual(said(covered(91.0, [("Olmos Park", 9.0)])),
                         only + " Part of 78200 is Olmos Park, which has its own police department, so nothing there is counted.")
        self.assertEqual(said(MEASURED["78213"]),
                         only + " Part of 78213 is Castle Hills and Balcones Heights, which have their own police departments, so nothing there is counted.")
        self.assertEqual(said(covered(16.5, outside=83.5)),
                         only + " Part of 78200 is land outside any city, which San Antonio police do not cover, so nothing there is counted.")
        self.assertEqual(said(MEASURED["78239"]),
                         only + " Windcrest has its own police department, and San Antonio police do not cover land outside the city, so neither is counted.")
        self.assertEqual(said(covered(69.0, [("Hill Country Village", 18.0), ("Hollywood Park", 12.0)], 1.0)),
                         only + " Hill Country Village and Hollywood Park have their own police departments, and San Antonio police do not cover "
                                "land outside the city, so none of it is counted.")
        for zip_code in ZIPS:     # it is the last thing "How to read this" says, on the page and in its copy as text
            self.assertEqual(PAGES[zip_code]["read"][-1], said(MEASURED[zip_code]))
            self.assertIn(said(MEASURED[zip_code]), PAGES[zip_code]["text"])

    def test_a_part_of_a_zip_is_never_said_as_none_or_all_of_it(self):
        self.assertEqual([sentences.whole_percent(share) for share in (0.2, 3.3, 18.6, 70.2, 99.5, 99.9)], [1, 3, 19, 70, 99, 99])

    def test_the_copy_as_text_says_where_the_figures_stop(self):
        self.assertIn("\nWhere the figures stop: About 70% of the zip's area is inside San Antonio. The rest is Castle Hills and Balcones Heights.\n",
                      PAGES["78213"]["text"])
        self.assertIn("\nWhere the figures stop: About 19% of the zip's area is inside San Antonio. The rest is Windcrest and land outside any city.\n",
                      PAGES["78239"]["text"])


class OnThePage(unittest.TestCase):
    def test_the_map_sits_under_the_masthead(self):
        for zip_code in ZIPS:
            page = build.render_brief(PAGES[zip_code])
            self.assertEqual(page.count('<figure class="locator">'), 1)
            self.assertLess(page.index("</header>"), page.index('<figure class="locator">'))
            self.assertLess(page.index("</figure>"), page.index("<section"))
            self.assertIn(f'<img src="../../{zip_code}/map.svg" width="700" height="400" alt="Map of zip {zip_code} and the zips around it', page)
            self.assertIn(f'<figcaption class="caption">Zip {zip_code} is black where it is inside San Antonio', page)

    def test_the_names_are_said_in_order_the_zip_first_and_its_neighbors_last(self):
        self.assertEqual([name["text"] for name in PAGES["78213"]["map"]["names"]],
                         ["78213", "Castle Hills", "I-10", "Loop 410", "US 281", "78201", "78212", "78216", "78229", "78230", "78231"])
        self.assertEqual([name["look"] for name in PAGES["78239"]["map"]["names"]],
                         ["here", "town", "highway", "highway", "neighbor", "neighbor", "neighbor", "neighbor"])

    def test_a_bordering_zip_is_a_link_only_when_the_site_has_its_brief(self):
        # The pinned tables hold two zips, and neither borders the other: with nothing more said, no neighbor is a link.
        page = build.render_brief(PAGES["78213"])
        self.assertEqual(page.count('<a class="on neighbor'), 0)
        self.assertEqual(page.count('<span class="on neighbor'), 6)
        context = build.brief_context(BRIEFS["78213"], TABLES, AREAS, PULLED, WORDS, briefed=["78201", "78216", "78230"])
        page = build.render_brief(context)
        self.assertEqual(re.findall(r'<a class="on neighbor[^"]*" href="([^"]+)" aria-label="([^"]+)"', page),
                         [("../../78201/2026-10", "The brief for zip 78201"), ("../../78216/2026-10", "The brief for zip 78216"),
                          ("../../78230/2026-10", "The brief for zip 78230")])
        self.assertEqual(page.count('<span class="on neighbor'), 3)

    def test_a_name_on_a_chip_says_so_to_the_stylesheet(self):
        page = build.render_brief(PAGES["78239"])
        self.assertIn('<span class="on here chip" style="left: 58.5%; top: 57.5%">78239</span>', page)
        self.assertIn('<span class="on neighbor chip" style="left: 83.2%; top: 52.1%"><span>78109</span></span>', page)
        self.assertIn('<span class="on neighbor" style="left: 38.8%; top: 77.8%">78218</span>', page)
        self.assertIn('<span class="on here" style="left: 50.5%; top: 71.8%">78213</span>', build.render_brief(PAGES["78213"]))

    def test_the_picture_is_written_once_for_the_zip_and_every_month_points_at_it(self):
        with tempfile.TemporaryDirectory() as folder:
            build.build_briefs(TABLES, AREAS_PATH, MONTH, PULLED, folder, briefed=["78213", "78239", "78233"])
            for zip_code in ZIPS:
                self.assertEqual((Path(folder) / zip_code / "map.svg").read_bytes(), (coverage.MEASURED / f"{zip_code}.svg").read_bytes())
            page = (Path(folder) / "78239" / MONTH / "index.html").read_text()
            self.assertIn('href="../../78233/2026-10"', page)
            self.assertNotIn('href="../../78109/2026-10"', page)    # whether 78109 gets a brief is an open question: no brief, no link

    def test_a_zip_with_no_picture_is_not_built(self):
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as empty:
            with self.assertRaises(FileNotFoundError):
                build.build_briefs(TABLES, AREAS_PATH, MONTH, PULLED, folder, locators=empty)


if __name__ == "__main__":
    unittest.main()
