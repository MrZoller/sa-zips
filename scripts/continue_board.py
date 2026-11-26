"""Cut a mockup into two boards, for one taller than the design canvas can show.

    python scripts/continue_board.py AlmanacBrief "Police calls"

The canvas shows at most 8,000 px of a board. The mockup stays whole in design/mockups/<Board>.dc.html: that file
is the one to edit, and the one a built page is compared with. This writes two boards from it for the canvas:
<Board>Top.dc.html, from the top to the section with the given heading, and <Board>Rest.dc.html, from that section
to the foot. Run it again whenever the mockup changes. A test checks that the two boards are the mockup, cut there.
"""
import re
import sys
from pathlib import Path

MOCKS = Path("design/mockups")


def halves(text: str, heading: str) -> tuple:
    """The mockup as two pages: up to the section headed `heading`, and from it on. Each keeps the page's head and wrappers."""
    found = re.search(r"<h2[^>]*>" + re.escape(heading) + r"</h2>", text)
    if not found:
        raise ValueError(f"no section is headed {heading!r}")
    cut = text.rindex("<section", 0, found.start())
    head = text[:text.index("<header")]                        # the page's two wrappers open just before its header
    foot = text[text.index("</footer>") + len("</footer>"):]   # and close just after its footer
    top = text[:cut].rstrip("\n") + foot
    rest = head + text[cut:]
    rest = re.sub(r"<title>(.*?)</title>", lambda title: f"<title>{title.group(1)}, continued</title>", rest, count=1)
    return top, rest


def main(board, heading):
    top, rest = halves((MOCKS / f"{board}.dc.html").read_text(), heading)
    (MOCKS / f"{board}Top.dc.html").write_text(top)
    (MOCKS / f"{board}Rest.dc.html").write_text(rest)
    print(f"{board}Top.dc.html and {board}Rest.dc.html written, cut at \"{heading}\". Render both and set their heights in canvas.json.")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
