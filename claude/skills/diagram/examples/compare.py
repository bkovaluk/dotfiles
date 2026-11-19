"""Before and after: the same pipeline in two lanes, drawn for a slide.

The canvas is half the size of the diagram's box on the slide (832 x 320 for the
standard 1664 x 640 box), so the slide theme's 12 to 14 px text lands at 24 to 28 px.
Cards carry their verdict in words as well as colour.

    python3 render.py examples/compare.py --slide --out /tmp/compare
"""

from diagram import WIDE, card, chain, edge, exit_pill, head, lane_label, place

W, H = 832, 320
KINDS = ["wide"] * 4
XS = place(KINDS, left=26, gap=60)
BEFORE_Y, AFTER_Y = 88, 214  # lane centre lines
HALF_H = 29  # half a card's height

BEFORE = [
    ("Find the PDF", "V2 content_filing", None),
    ("Chunk the PDF", "NameError, every PDF", "bad"),
    ("Text fallback", "PDF URL dropped", "bad"),
    ("Chunk record", "no URL, no pages", "bad"),
]
AFTER = [
    ("Find the PDF", "V2 content_filing", None),
    ("Chunk the PDF", "pages and fields", "good"),
    ("Add the source", "PDF URL, names", "good"),
    ("Chunk record", "URL, pages, fields", "good"),
]


def draw(t):
    p = head(
        W, H, t,
        alt="Before: find the PDF, chunking crashes, text fallback drops the PDF URL, the chunk has "
        "no URL or pages. After: find the PDF, chunk it page by page, add the PDF URL and names, "
        "the chunk has URL, pages and fields; an empty result falls back to the filing text.",
    )
    p.append(lane_label(26, 36, "BEFORE  ·  DEV V96", t, tone="bad"))
    p.append(lane_label(26, 162, "AFTER  ·  PR #78", t, tone="good"))
    for y, steps in ((BEFORE_Y, BEFORE), (AFTER_Y, AFTER)):
        for x, (title, sub, tone) in zip(XS, steps, strict=True):
            p.append(card(x, y, title, sub, t, w=WIDE, tone=tone))
        p.append(chain(XS, KINDS, y, t))
    # The branch Tracy asked for: no chunks from the PDF goes to the text fallback.
    pill_y = 290
    p.append(edge([(XS[1], AFTER_Y + HALF_H), (XS[1], pill_y - 13)], t))
    p.append(exit_pill(XS[1], pill_y, "no chunks: use text", t, color="good"))
    p.append("</svg>")
    return "".join(p)
