"""A brief's map, and where the zip's figures stop.

scripts/make_locator.py draws each zip's picture, places the names on it and measures how much of the zip lies
inside San Antonio. It needs the city's boundary files, the Census Bureau's shapes and shapely, so it does not run
here. These tests check what it wrote: closely for the two zips with a mocked-up brief, and for every zip that
whatever is written holds together. They also check everything the sentences and the page make of it.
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
ZIPS = ("78213", "78239")                                            # the two with a mocked-up brief
JUDGED = sorted(maps.load_shapes()["frame"])                         # the 51 zips the front page's map is framed by
LOCATORS = {zip_code: maps.load_locator(zip_code) for zip_code in MEASURED}


def covered(inside, cities=(), outside=0.0, zip_code="78200"):
    return coverage.Coverage(zip_code, inside, tuple(cities), outside, "2026-11-24")


def room(locator, name) -> tuple:
    """The room a name takes on the picture, in the picture's own units: left, top, right, bottom."""
    x, y = name.x * locator.width / 100, name.y * locator.height / 100
    wide, tall = name.w * locator.width / 100, name.h * locator.height / 100
    return (x - wide / 2, y - tall / 2, x + wide / 2, y + tall / 2)


def overlap(a, b, by=1e-6) -> bool:
    """Whether two boxes share any ground, by more than a float's worth."""
    return min(a[2], b[2]) - max(a[0], b[0]) > by and min(a[3], b[3]) - max(a[1], b[1]) > by


def tap_area(locator, name, reach, wide) -> tuple:
    """A link's tap area on a picture `wide` px across, in px: as the stylesheet sizes it from what the builder gives."""
    px = wide / 100     # one percent of the picture's width
    left, top, right, bottom = (side * wide / locator.width for side in room(locator, name))
    across = max(right - left, min(maps.TAP, reach[0] * px if reach[0] is not None else maps.TAP))
    down = max(bottom - top, min(maps.TAP, reach[1] * px if reach[1] is not None else maps.TAP))
    x, y = (left + right) / 2, (top + bottom) / 2
    return (x - across / 2, y - down / 2, x + across / 2, y + down / 2)


class TheShares(unittest.TestCase):
    """How much of each zip is inside San Antonio, by area, as measured on November 26, 2026."""

    def test_every_zip_on_the_front_page_is_measured_and_so_are_ten_too_small_to_judge(self):
        # 78239, and since November 29, 2026 the nine other zips with offenses on file that the Census draws a shape for.
        # Six more zips have offenses on file and no shape, so no map can be drawn: 78206, 78241, 78246, 78279, 78284 and 78288.
        added = ["78234", "78236", "78243", "78255", "78260", "78261", "78263", "78264", "78266"]
        self.assertEqual(sorted(MEASURED), sorted(JUDGED + ["78239"] + added))
        self.assertEqual(len(MEASURED), 61)
        self.assertEqual({c.measured for c in MEASURED.values()}, {"2026-11-26"})

    def test_78213_is_seven_tenths_inside_and_the_rest_is_two_cities(self):
        c = MEASURED["78213"]
        self.assertEqual((c.inside, c.cities, c.outside), (70.2, (("Castle Hills", 28.41), ("Balcones Heights", 1.38)), 0.0))
        self.assertEqual(c.names, ("Castle Hills", "Balcones Heights"))
        self.assertFalse(c.whole)

    def test_78239_is_under_a_fifth_inside_and_most_of_it_is_outside_any_city(self):
        c = MEASURED["78239"]
        self.assertEqual((c.inside, c.cities, c.outside), (18.6, (("Windcrest", 27.44),), 53.88))

    def test_a_share_is_kept_to_two_places_so_a_page_rounds_it_once(self):
        # 78245 is 16.46% inside. Kept as 16.5 it would be said as "about 17%"; the spec's table had two rows a point off that way.
        self.assertEqual(MEASURED["78245"].inside, 16.46)
        self.assertEqual(sentences.whole_percent(MEASURED["78245"].inside), 16)
        self.assertEqual([sentences.whole_percent(MEASURED[zip_code].inside) for zip_code in ("78231", "78226")], [41, 81])

    def test_the_parts_add_up_to_the_zip(self):
        for zip_code, c in MEASURED.items():
            self.assertAlmostEqual(c.inside + sum(share for _, share in c.cities) + c.outside, 100, delta=2 * coverage.LEAST, msg=zip_code)     # short only by the slivers left out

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
        for zip_code, locator in LOCATORS.items():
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
        for zip_code, locator in LOCATORS.items():
            for name in locator.names:
                self.assertTrue(0 < name.x < 100 and 0 < name.y < 100, (zip_code, name))
                self.assertIn(name.kind, build.MAP_LOOK)
            self.assertEqual([name.text for name in locator.named("focus")], [zip_code])
            texts = [name.text for name in locator.names]
            self.assertEqual(len(texts), len(set(texts)), zip_code)                      # nothing is named twice

    def test_every_name_has_its_room_on_the_picture_and_shares_it_with_no_other(self):
        # The generator measures each name from the faces the site serves and writes down the room it takes. Reckoned
        # by the number of letters, "Alamo Heights" came out 11px short, and 78243 and 78226 touched on 78242's map.
        for zip_code, locator in LOCATORS.items():
            rooms = [(name.text, room(locator, name)) for name in locator.names]
            for i, (a, (left, top, right, bottom)) in enumerate(rooms):
                self.assertTrue(0 <= left < right <= locator.width and 0 <= top < bottom <= locator.height, (zip_code, a))
                for b, other in rooms[i + 1:]:
                    self.assertFalse(overlap((left, top, right, bottom), other), (zip_code, a, b))

    def test_a_name_is_as_wide_as_its_letters_make_it(self):
        names = {name.text: name for name in maps.load_locator("78209").names}
        # Thirteen letters each, and a ninth of the picture apart in width.
        self.assertGreater(names["Alamo Heights"].w - names["Terrell Hills"].w, 4)
        widths = {name.w for locator in LOCATORS.values() for name in locator.named("zip") if not name.chip}
        self.assertGreater(max(widths) - min(widths), 1)        # five digits are not one width: a 1 is narrow

    def test_a_zip_named_as_a_neighbor_names_that_zip_as_its_neighbor(self):
        # Bordering runs both ways. Each map is drawn on its own, so this catches a neighbor one of them dropped.
        beside = {zip_code: {name.text for name in locator.named("zip")} for zip_code, locator in LOCATORS.items()}
        for zip_code, neighbors in beside.items():
            self.assertTrue(neighbors, zip_code)
            for neighbor in neighbors & set(beside):
                self.assertIn(zip_code, beside[neighbor], f"{zip_code}'s map names {neighbor}, and {neighbor}'s does not name {zip_code}")

    def test_every_city_a_fifth_of_a_percent_short_of_nothing_is_in_the_words_whether_or_not_it_is_on_the_picture(self):
        for zip_code, c in MEASURED.items():
            caption = sentences.locator_caption(WORDS, zip_code, c).text
            for name, share in c.cities:
                self.assertIn(name, caption, zip_code)
            on_the_picture = {name.text for name in LOCATORS[zip_code].named("city")}
            self.assertLessEqual(on_the_picture, set(c.names), zip_code)
            self.assertLessEqual({name for name, share in c.cities if share > 20}, on_the_picture, zip_code)

    def test_only_the_eight_highways_carry_a_name(self):
        named = {name.text for locator in LOCATORS.values() for name in locator.named("road")}
        self.assertLessEqual(named, {"I-10", "I-35", "I-37", "Loop 410", "Loop 1604", "US 90", "US 281", "Highway 151"})
        # Every map names at least one, but 78261's: no primary road crosses its picture, and framed wide enough to take
        # one in, the rule set "US 281" where it read as the name of Loop 1604.
        self.assertEqual([zip_code for zip_code, locator in LOCATORS.items() if not locator.named("road")], ["78261"])

    def test_the_record_and_the_sentences_read_the_same_shares(self):
        for zip_code in MEASURED:
            record = json.loads((coverage.MEASURED / f"{zip_code}.json").read_text())
            self.assertEqual(coverage.read(record), MEASURED[zip_code])
            self.assertEqual(record["zip"], zip_code)

    def test_a_name_placed_by_hand_is_where_the_file_of_hand_placements_puts_it(self):
        by_hand = tomllib.loads((REPOSITORY / "scripts" / "locators.toml").read_text())
        moved = {zip_code: entry["move"] for zip_code, entry in by_hand.items() if "move" in entry}
        self.assertEqual(sorted(moved), ["78239", "78256", "78257"])          # four names in all; the rule places the other 500
        self.assertEqual(sum(len(names) for names in moved.values()), 4)
        for zip_code, names in moved.items():
            placed = {name.text: (name.x, name.y) for name in LOCATORS[zip_code].names}
            for text, spot in names.items():
                self.assertEqual(placed[text], tuple(spot), (zip_code, text))
        self.assertEqual(sorted(zip_code for zip_code, entry in by_hand.items() if "frame" in entry), ["78201", "78243", "78258"])

    def test_the_mockups_show_the_same_pictures(self):
        for zip_code in ZIPS:
            self.assertEqual((REPOSITORY / "design" / "mockups" / "assets" / f"locator-{zip_code}.svg").read_bytes(),
                             (coverage.MEASURED / f"{zip_code}.svg").read_bytes(), zip_code)


class TheTaps(unittest.TestCase):
    """A bordering zip's name is a link, tapped across 44px where it has the room and never where a tap belongs to the name next to it."""

    def linked(self, locator) -> set:
        return {name.text for name in locator.named("zip") if name.text in MEASURED}      # as when every zip has its brief

    def test_no_tap_lands_on_a_name_it_was_not_aimed_at_on_any_phone(self):
        # With a tap area 44px square around every link, a tap on 78231 opened 78248's brief on 78216's map, and
        # the same on five more maps. From a phone 320 wide to the widest page, no tap area now reaches another's,
        # or lies over any other name.
        for wide in (maps.NARROWEST, 320, maps.PHONE, 440):
            for zip_code, locator in LOCATORS.items():
                linked = self.linked(locator)
                reach = locator.taps(linked)
                areas = {name.text: tap_area(locator, name, reach[name.text], wide) for name in locator.names if name.text in linked}
                rooms = {name.text: tuple(side * wide / locator.width for side in room(locator, name)) for name in locator.names}
                for a, area in areas.items():
                    for b in rooms:
                        if b != a:
                            self.assertFalse(overlap(area, areas.get(b, rooms[b])), (zip_code, wide, a, b))

    def test_a_link_keeps_its_own_name_whatever_is_near(self):
        for zip_code, locator in LOCATORS.items():
            reach = locator.taps(self.linked(locator))
            for name in locator.names:
                if name.text in reach:
                    across, down = reach[name.text]
                    self.assertTrue(across is None or across >= name.w - 0.011, (zip_code, name))
                    self.assertTrue(down is None or down >= name.h * locator.height / locator.width - 0.011, (zip_code, name))

    def test_a_link_with_room_around_it_is_tapped_across_44_px(self):
        locator = maps.load_locator("78213")
        reach = locator.taps(self.linked(locator))
        self.assertEqual(reach["78216"], (None, None))      # nothing within reach of it: 44px each way, on any phone
        self.assertEqual(sorted(reach), ["78201", "78212", "78216", "78229", "78230", "78231"])     # links only
        counted = [reach for locator in LOCATORS.values() for reach in locator.taps(self.linked(locator)).values()]
        full = [reach for reach in counted if all(side is None or side * maps.PHONE / 100 >= maps.TAP for side in reach)]
        self.assertGreater(len(full) / len(counted), 0.6)    # on a phone 390 wide, three links in five have the full 44px

    def test_two_links_closer_than_that_split_the_gap_between_them(self):
        # On 78219's map 78220 sits over 78222, 20px apart on a phone. Each is tapped down to halfway between them.
        locator = maps.load_locator("78219")
        names = {name.text: name for name in locator.names}
        reach = locator.taps(self.linked(locator))
        apart = (names["78222"].y - names["78220"].y) * locator.height / locator.width      # in percent of the width
        self.assertAlmostEqual(reach["78220"][1] / 2 + reach["78222"][1] / 2, apart, delta=0.02)
        self.assertEqual(reach["78220"][1], reach["78222"][1])      # two names the same height: half the gap each
        self.assertLess(reach["78220"][1] * maps.PHONE / 100, 20.1)

    def test_a_plain_name_is_not_tapped_and_keeps_taps_off_itself(self):
        # 78109 has no map, so on 78239's it is plain text and takes no tap.
        locator = maps.load_locator("78239")
        self.assertNotIn("78109", MEASURED)
        self.assertIn("78109", [name.text for name in locator.names])
        self.assertNotIn("78109", locator.taps(self.linked(locator)))
        # A highway's name is plain too. On 78231's map 78216 sits beside "US 281": it is tapped up to that name's edge and no further.
        locator = maps.load_locator("78231")
        reach = locator.taps(self.linked(locator))
        names = {name.text: name for name in locator.names}
        gap = abs(names["78216"].x - names["US 281"].x) - (names["78216"].w + names["US 281"].w) / 2
        self.assertAlmostEqual(reach["78216"][0], names["78216"].w + 2 * gap, delta=0.011)
        self.assertEqual(locator.taps(set()), {})


class TheWords(unittest.TestCase):
    """Three sentences are filled from the shares: under the map, in place of the map, and at the foot of the page."""

    def test_under_the_map(self):
        self.assertEqual(sentences.locator_caption(WORDS, "78213", MEASURED["78213"]).text,
                         "Zip 78213 is black where it is inside San Antonio, about 70% of its area. The hatched part is Castle Hills and "
                         "Balcones Heights, which have their own police. What happens there is not counted here. The inset shows the whole city.")
        self.assertEqual(sentences.locator_caption(WORDS, "78245", MEASURED["78245"]).text[:77],
                         "Zip 78245 is black where it is inside San Antonio, about 16% of its area. The")
        self.assertEqual(sentences.locator_caption(WORDS, "78239", MEASURED["78239"]).text,
                         "Zip 78239 is black where it is inside San Antonio, about 19% of its area. The hatched part is Windcrest, which has "
                         "its own police, and land outside any city. What happens there is not counted here. The inset shows the whole city.")
        said = lambda c: sentences.locator_caption(WORDS, "78200", c).text
        self.assertEqual(said(covered(100.0)), "Zip 78200 is shown in black, and all of it is inside San Antonio. The inset shows the whole city.")
        self.assertIn("The hatched part is Olmos Park, which has its own police. What happens there", said(covered(91.0, [("Olmos Park", 9.0)])))
        self.assertIn("The hatched part is land outside any city. What happens there", said(covered(16.5, outside=83.5)))
        self.assertIn("The hatched part is Hill Country Village and Hollywood Park, which have their own police, and land outside any city.",
                      said(covered(69.0, [("Hill Country Village", 18.0), ("Hollywood Park", 12.0)], 1.0)))

    def test_under_half_a_percent_inside_is_less_than_one_percent(self):
        # 78261 and 78263 are 0.44% and 0.15% inside San Antonio. "About 1%" was the least the sentence gave, and overstated both.
        self.assertEqual((MEASURED["78261"].inside, MEASURED["78263"].inside), (0.44, 0.15))
        self.assertEqual(sentences.inside(WORDS, MEASURED["78263"]).text,
                         "Less than 1% of the zip's area is inside San Antonio. The rest is China Grove and land outside any city.")
        self.assertEqual(sentences.locator_caption(WORDS, "78261", MEASURED["78261"]).text,
                         "Zip 78261 is black where it is inside San Antonio, less than 1% of its area. The hatched part is land outside any city. "
                         "What happens there is not counted here. The inset shows the whole city.")
        # From half a percent it rounds to 1, and is said as before. No other zip with a map is under it.
        self.assertTrue(sentences.inside(WORDS, covered(0.5, outside=99.5)).text.startswith("About 1% of the zip's area"))
        self.assertTrue(sentences.inside(WORDS, MEASURED["78236"]).text.startswith("About 2% of the zip's area"))
        self.assertEqual(sorted(zip_code for zip_code, c in MEASURED.items() if sentences.least(c.inside)), ["78261", "78263"])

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

    def test_a_link_says_how_far_a_tap_on_it_reaches_where_44_px_would_not_fit(self):
        context = build.brief_context(BRIEFS["78213"], TABLES, AREAS, PULLED, WORDS, briefed=["78201", "78212", "78216", "78229", "78230", "78231"])
        page = build.render_brief(context)
        self.assertIn('<a class="on neighbor" href="../../78216/2026-10" aria-label="The brief for zip 78216" style="left: 78%; top: 38%">78216</a>', page)
        self.assertIn('style="left: 34.7%; top: 19.9%; --tap-down: 6.68cqw">78230</a>', page)
        self.assertNotIn("--tap", build.render_brief(PAGES["78213"]))        # no links, no tap areas
        style = (REPOSITORY / "sazips" / "site" / "static" / "site.css").read_text()
        self.assertIn(".locator a.neighbor { min-width: min(44px, var(--tap-across, 44px)); min-height: min(44px, var(--tap-down, 44px)); }", style)

    def test_every_size_on_the_picture_is_a_share_of_its_width(self):
        # A name's place is a percent of the picture. Its size was px, so on a phone narrower than 390 the names
        # crowded and "Highway 151" ran off the edge. Now the picture is one picture at any width.
        style = (REPOSITORY / "sazips" / "site" / "static" / "site.css").read_text()
        rules = [line for line in style.splitlines() if line.startswith(".locator ")]
        self.assertIn("@supports (width: 1cqw) { .locator .picture { container-type: inline-size; --u: calc(100cqw / 350); } }", style)
        for line in rules:
            for size in re.findall(r"(?:font-size|padding): ([^;]+);", line):
                self.assertNotRegex(size.replace("var(--u)", ""), r"\dpx", line)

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
