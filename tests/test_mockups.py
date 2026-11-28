"""The mockups as the design canvas shows them.

The canvas shows at most 8,000 px of a board, and the 78213 brief is taller. Its mockup stays whole in
design/mockups/AlmanacBrief.dc.html, and the canvas shows it as two boards cut from that file by
scripts/continue_board.py. These tests fail when the mockup is edited and the two boards are not cut again.
"""

import importlib.util
import json
import unittest
from pathlib import Path

REPOSITORY = Path(__file__).parent.parent
MOCKS = REPOSITORY / "design" / "mockups"
SPEC = importlib.util.spec_from_file_location("continue_board", REPOSITORY / "scripts" / "continue_board.py")
continue_board = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(continue_board)


class TheBriefInTwoBoards(unittest.TestCase):
    def test_the_two_boards_are_the_mockup_cut_at_police_calls(self):
        top, rest = continue_board.halves((MOCKS / "AlmanacBrief.dc.html").read_text(), "Police calls")
        self.assertEqual((MOCKS / "AlmanacBriefTop.dc.html").read_text(), top, "run: python scripts/continue_board.py AlmanacBrief \"Police calls\"")
        self.assertEqual((MOCKS / "AlmanacBriefRest.dc.html").read_text(), rest)

    def test_nothing_is_lost_or_doubled_by_the_cut(self):
        whole = (MOCKS / "AlmanacBrief.dc.html").read_text()
        top, rest = continue_board.halves(whole, "Police calls")
        for heading in ("Reported crime", "Police calls", "How long is the wait?", "Compared with the city", "Look further"):
            self.assertEqual((top + rest).count(f">{heading}</h2>"), 1, heading)
        self.assertIn(">Reported crime</h2>", top)
        self.assertIn(">Police calls</h2>", rest)
        self.assertEqual((top.count("<footer"), rest.count("<footer"), top.count("<header"), rest.count("<header")), (0, 1, 1, 0))
        self.assertEqual(top.count("<section") + rest.count("<section"), whole.count("<section"))

    def test_the_canvas_shows_the_two_boards_and_not_the_whole(self):
        boards = json.loads((MOCKS / "canvas.json").read_text())["boards"]
        self.assertNotIn("AlmanacBrief.dc.html", boards)
        top, rest = boards["AlmanacBriefTop.dc.html"], boards["AlmanacBriefRest.dc.html"]
        self.assertEqual((top["title"], rest["title"]), ("Brief for 78213", "Brief for 78213, continued"))
        self.assertEqual((rest["x"], rest["y"] > top["y"] + top["h"]), (top["x"], True))       # the second sits under the first
        self.assertTrue(all(board["h"] <= 8000 for board in boards.values()))                   # the most the canvas shows

    def test_links_between_mockups_lead_to_a_board(self):
        # On the canvas a link opens another board. One to the whole brief would lead nowhere, since the canvas shows its two halves.
        import re
        boards = json.loads((MOCKS / "canvas.json").read_text())["boards"]
        for name in boards:
            for target in re.findall(r'href="([A-Za-z]+\.dc\.html)"', (MOCKS / name).read_text()):
                self.assertIn(target, boards, f"{name} links to {target}")


class TheMethodsPageInTwoBoards(unittest.TestCase):
    """The methods mockup lists eight names of each kind since November 28, 2026, and is taller than the canvas shows."""

    def test_the_two_boards_are_the_mockup_cut_at_wait_times(self):
        top, rest = continue_board.halves((MOCKS / "AlmanacMethods.dc.html").read_text(), "Wait times")
        self.assertEqual((MOCKS / "AlmanacMethodsTop.dc.html").read_text(), top, "run: python scripts/continue_board.py AlmanacMethods \"Wait times\"")
        self.assertEqual((MOCKS / "AlmanacMethodsRest.dc.html").read_text(), rest)
        self.assertIn(">How a month is judged</h2>", top)
        self.assertIn(">Plain names</h2>", rest)

    def test_the_canvas_shows_the_two_boards_and_not_the_whole(self):
        boards = json.loads((MOCKS / "canvas.json").read_text())["boards"]
        self.assertNotIn("AlmanacMethods.dc.html", boards)
        top, rest = boards["AlmanacMethodsTop.dc.html"], boards["AlmanacMethodsRest.dc.html"]
        self.assertEqual((top["title"], rest["title"]), ("Methods", "Methods, continued"))
        self.assertEqual((rest["x"], rest["y"] > top["y"] + top["h"]), (top["x"], True))


if __name__ == "__main__":
    unittest.main()
