"""Primitives for hand-built SVG diagrams: architecture tiles, flowchart cards, gates and
exit pills, lists and code panels, square edges with round corners (single, fanned out
or wrapped to the next row), and dashed or solid boundaries.

A diagram script defines draw(t) -> str, where t is one of THEMES, and is rendered with
render.py (checks, then SVG and PNG). Every primitive records its geometry in SHAPES,
which check.py checks.

Themes carry colours, fonts and text sizes, so one draw function serves a README (dark
and light, system fonts) and a slide (the `slide` theme: Inter, larger type).
"""

import os
from html import escape
from itertools import pairwise

SYSTEM_SANS = "ui-sans-serif, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
SYSTEM_MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

# Text sizes in px at the diagram's own scale. The slide theme is larger because a slide
# diagram is drawn at half the size of its box on the slide and shown at 2x (see SKILL.md).
README_SIZES = dict(title=21, subtitle=13, name=12.5, sub=10.5, card=13, edge=10.5, chip=11, pill=11, footer=11.5, lane=12)
SLIDE_SIZES = dict(title=24, subtitle=14, name=13, sub=12, card=14, edge=12, chip=12, pill=12, footer=12, lane=13)

THEMES = {
    "dark": dict(
        bg="#0b0e18", panel="#121827", lane="#10162a", border="#2c3550",
        text="#e6ecf6", muted="#93a0b8", dim="#66728a", arrow="#6b7894",
        acct="#f5b544", region="#3b82f6",
        good="#60a5fa", good_wash="#13213d", bad="#ff6b72", bad_wash="#2a1418",
        focus="#f5b544", focus_wash="#2a2110", code="#060912", code_text="#d5deee", code_dim="#7f8ba3",
        sans=SYSTEM_SANS, mono=SYSTEM_MONO, sizes=README_SIZES,
    ),
    "light": dict(
        bg="#f7f8fb", panel="#ffffff", lane="#eef1f7", border="#d6dbe6",
        text="#111524", muted="#4f5a70", dim="#7a8499", arrow="#8a94a8",
        acct="#b7791f", region="#2563eb",
        good="#2563eb", good_wash="#eff6ff", bad="#dc2626", bad_wash="#fff1f2",
        focus="#b7791f", focus_wash="#fffbeb", code="#0f172a", code_text="#e2e8f0", code_dim="#94a3b8",
        sans=SYSTEM_SANS, mono=SYSTEM_MONO, sizes=README_SIZES,
    ),
    # House deck look: white surface, Tailwind grays, Molten Coral for problems, blue for fixes.
    "slide": dict(
        bg="#ffffff", panel="#f3f4f6", lane="#f9fafb", border="#d1d5db",
        text="#111827", muted="#4b5563", dim="#6b7280", arrow="#9ca3af",
        acct="#b45309", region="#2563eb",
        good="#2563eb", good_wash="#eff6ff", bad="#e11d48", bad_wash="#fff1f2",
        focus="#b45309", focus_wash="#fffbeb", code="#111827", code_text="#f3f4f6", code_dim="#9ca3af",
        sans="Inter, Arial, sans-serif", mono="'DejaVu Sans Mono', ui-monospace, monospace",
        sizes=SLIDE_SIZES,
    ),
    "slide-dark": dict(
        bg="#030712", panel="#111827", lane="#0b1220", border="#374151",
        text="#f9fafb", muted="#d1d5db", dim="#9ca3af", arrow="#6b7280",
        acct="#f5b544", region="#60a5fa",
        good="#60a5fa", good_wash="#0f1d38", bad="#ff4d55", bad_wash="#2a0f14",
        focus="#f5b544", focus_wash="#261c08", code="#000000", code_text="#f3f4f6", code_dim="#9ca3af",
        sans="Inter, Arial, sans-serif", mono="'DejaVu Sans Mono', ui-monospace, monospace",
        sizes=SLIDE_SIZES,
    ),
}
README_THEMES = ("dark", "light")

# Fixed category colors for architecture tiles, AWS-icon style.
CAT = dict(
    compute="#ED7100",
    integration="#E7157B",
    database="#C925D1",
    ml="#01A88D",
    security="#DD344C",
    saas="#632CA6",
    ext="#57606a",
    client="#2563eb",
)
MONO = "mono"  # pass as family= to set text in the theme's monospace face
S = 52  # tile size
BELOW = 44  # a tile's bottom anchor sits this far below its square, clear of its labels

# What the current render drew: canvas, nodes, texts, edges and boundaries with geometry.
SHAPES: list[dict] = []


def record(kind, **geometry):
    """Append one drawn element to SHAPES; its index is the owner id of its texts."""
    SHAPES.append(dict(kind=kind, **geometry))
    return len(SHAPES) - 1


def fs(t, role):
    return t["sizes"][role]


def text_box(x, y, s, px, mono, anchor):
    """A slightly generous box around one line of text: width from the character count."""
    w = len(s) * px * (0.62 if mono else 0.6)
    left = {"start": x, "middle": x - w / 2, "end": x - w}[anchor]
    return (left, y - px * 0.8, left + w, y + px * 0.25)


def text(x, y, s, t, size=13, fill="text", weight=400, family=None, anchor="middle", owner=None):
    """One line of text. family=None is the theme's sans face, MONO its monospace face."""
    mono = family == MONO
    face = t["mono"] if mono else (family or t["sans"])
    record("text", s=s, size=size, box=text_box(x, y, s, size, mono, anchor), owner=owner)
    color = t.get(fill, fill)
    return (
        f'<text x="{x}" y="{y}" font-family="{escape(face)}" font-size="{size}" font-weight="{weight}" '
        f'fill="{color}" text-anchor="{anchor}" xml:space="preserve">{escape(s)}</text>'
    )


def glyph(kind, cx, cy):
    w = 'stroke="#fff" stroke-width="2.2" fill="none" stroke-linecap="round" stroke-linejoin="round"'
    if kind == "lambda":
        return f'<path d="M{cx - 9},{cy + 12} L{cx - 1},{cy - 2} M{cx - 8},{cy - 13} L{cx - 3},{cy - 13} L{cx + 7},{cy + 12} L{cx + 11},{cy + 12}" {w}/>'
    if kind == "sqs":
        return "".join(
            f'<rect x="{cx - 13}" y="{cy - 11 + i * 8}" width="26" height="5" rx="2" fill="#fff" opacity="{1 - i * 0.25}"/>'
            for i in range(3)
        )
    if kind == "eventbridge":
        pts = [(cx - 12, cy - 10), (cx + 12, cy - 10), (cx - 12, cy + 10), (cx + 12, cy + 10)]
        return (
            "".join(
                f'<path d="M{cx},{cy} L{x},{y}" {w}/><circle cx="{x}" cy="{y}" r="3.2" fill="#fff"/>'
                for x, y in pts
            )
            + f'<circle cx="{cx}" cy="{cy}" r="5" fill="#fff"/>'
        )
    if kind == "cloudwatch":
        return f'<circle cx="{cx}" cy="{cy}" r="13" {w}/><path d="M{cx - 9},{cy + 1} L{cx - 4},{cy + 1} L{cx - 1},{cy - 6} L{cx + 3},{cy + 6} L{cx + 5},{cy + 1} L{cx + 9},{cy + 1}" {w}/>'
    if kind in ("dynamodb", "database"):
        return (
            f'<ellipse cx="{cx}" cy="{cy - 9}" rx="12" ry="4.5" {w}/><path d="M{cx - 12},{cy - 9} L{cx - 12},{cy + 9} '
            f'A12,4.5 0 0 0 {cx + 12},{cy + 9} L{cx + 12},{cy - 9} M{cx - 12},{cy} A12,4.5 0 0 0 {cx + 12},{cy}" {w}/>'
        )
    if kind == "bedrock":
        hexp = " ".join(
            f"{cx + 13 * c},{cy + 13 * s}"
            for c, s in [(0, -1), (0.87, -0.5), (0.87, 0.5), (0, 1), (-0.87, 0.5), (-0.87, -0.5)]
        )
        return f'<polygon points="{hexp}" {w}/><circle cx="{cx}" cy="{cy}" r="4" fill="#fff"/>'
    if kind == "iam":
        return f'<path d="M{cx},{cy - 13} L{cx + 11},{cy - 8} L{cx + 11},{cy + 1} C{cx + 11},{cy + 8} {cx + 5},{cy + 12} {cx},{cy + 14} C{cx - 5},{cy + 12} {cx - 11},{cy + 8} {cx - 11},{cy + 1} L{cx - 11},{cy - 8} Z" {w}/><path d="M{cx - 4},{cy} L{cx - 1},{cy + 4} L{cx + 5},{cy - 4}" {w}/>'
    if kind == "saas":
        return f'<path d="M{cx - 10},{cy + 8} C{cx - 17},{cy + 8} {cx - 17},{cy - 2} {cx - 10},{cy - 2} C{cx - 9},{cy - 10} {cx + 3},{cy - 12} {cx + 6},{cy - 4} C{cx + 15},{cy - 5} {cx + 16},{cy + 8} {cx + 9},{cy + 8} Z" {w}/>'
    if kind == "code":
        return f'<path d="M{cx - 6},{cy - 9} L{cx - 14},{cy} L{cx - 6},{cy + 9} M{cx + 6},{cy - 9} L{cx + 14},{cy} L{cx + 6},{cy + 9} M{cx + 3},{cy - 12} L{cx - 3},{cy + 12}" {w}/>'
    if kind == "api":
        return "".join(
            f'<rect x="{cx - 13}" y="{cy - 11 + i * 12}" width="26" height="9" rx="2" {w}/><circle cx="{cx - 7}" cy="{cy - 6.5 + i * 12}" r="1.6" fill="#fff"/>'
            for i in range(2)
        )
    if kind == "browser":
        return f'<rect x="{cx - 14}" y="{cy - 11}" width="28" height="22" rx="3" {w}/><path d="M{cx - 14},{cy - 4} L{cx + 14},{cy - 4}" {w}/>'
    if kind == "user":
        return f'<circle cx="{cx}" cy="{cy - 6}" r="6" {w}/><path d="M{cx - 12},{cy + 13} C{cx - 12},{cy + 3} {cx + 12},{cy + 3} {cx + 12},{cy + 13}" {w}/>'
    if kind == "grid":
        return "".join(
            f'<rect x="{cx - 12 + dx}" y="{cy - 12 + dy}" width="10" height="10" rx="2" fill="#fff" opacity="{o}"/>'
            for dx, dy, o in [(0, 0, 1), (14, 0, 0.7), (0, 14, 0.7), (14, 14, 1)]
        )
    if kind == "bucket":
        return f'<path d="M{cx - 12},{cy - 8} L{cx - 9},{cy + 12} L{cx + 9},{cy + 12} L{cx + 12},{cy - 8}" {w}/><ellipse cx="{cx}" cy="{cy - 8}" rx="12" ry="4" {w}/>'
    if kind == "doc":
        return f'<path d="M{cx - 9},{cy - 13} L{cx + 4},{cy - 13} L{cx + 10},{cy - 7} L{cx + 10},{cy + 13} L{cx - 9},{cy + 13} Z M{cx - 4},{cy - 2} L{cx + 5},{cy - 2} M{cx - 4},{cy + 5} L{cx + 5},{cy + 5}" {w}/>'
    return ""


# ---------------------------------------------------------------- architecture tiles

def tile_foot(cy, size=S):
    """Where an edge meets a tile from below: under its name and sub-label."""
    return cy + size / 2 + BELOW


def tile(cx, cy, kind, cat, name, sub, t, size=S):
    x, y = cx - size / 2, cy - size / 2
    n = record(
        "node", type="tile", name=name, cx=cx, cy=cy,
        box=(x, y, x + size, y + size), foot=tile_foot(cy, size),
    )
    out = [
        f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="10" fill="{CAT[cat]}"/>',
        glyph(kind, cx, cy),
        text(cx, cy + size / 2 + 19, name, t, size=fs(t, "name"), weight=650, owner=n),
    ]
    if sub:
        out.append(text(cx, cy + size / 2 + 35, sub, t, size=fs(t, "sub"), fill="dim", family=MONO, owner=n))
    return "".join(out)


# ---------------------------------------------------------------- edges

CORNER = 10  # corner radius where an edge turns


def rounded_path(pts, r=CORNER):
    """SVG path data for square segments joined by round corners.

    Each bend becomes a quadratic curve whose control point is the corner, cut back by up
    to r on both sides (less on a short segment), so a turn reads as one smooth stroke.
    """

    def n(v):
        return f"{round(v, 2):g}"

    d = [f"M{n(pts[0][0])},{n(pts[0][1])}"]
    for (x0, y0), (x1, y1), (x2, y2) in zip(pts, pts[1:], pts[2:], strict=False):
        a = min(r, (abs(x1 - x0) + abs(y1 - y0)) / 2, (abs(x2 - x1) + abs(y2 - y1)) / 2)
        ux, uy = (x1 > x0) - (x1 < x0), (y1 > y0) - (y1 < y0)
        vx, vy = (x2 > x1) - (x2 < x1), (y2 > y1) - (y2 < y1)
        d.append(f"L{n(x1 - ux * a)},{n(y1 - uy * a)}")
        d.append(f"Q{n(x1)},{n(y1)} {n(x1 + vx * a)},{n(y1 + vy * a)}")
    d.append(f"L{n(pts[-1][0])},{n(pts[-1][1])}")
    return " ".join(d)


def trimmed(pts, by=8):
    """The same route pulled in by `by` at both ends, for the halo: it gaps crossings
    without nicking the tiles and labels an edge starts and ends at."""

    def step(a, b, n):
        (x0, y0), (x1, y1) = a, b
        length = abs(x1 - x0) + abs(y1 - y0)
        n = min(n, length / 2)
        return (x0 + (x1 > x0) * n - (x1 < x0) * n, y0 + (y1 > y0) * n - (y1 < y0) * n)

    return [step(pts[0], pts[1], by), *pts[1:-1], step(pts[-1], pts[-2], by)]


def edge(pts, t, label=None, lx=None, ly=None, dashed=False, anchor="middle", tone=None):
    """A square-cornered arrow through pts. tone="good"|"bad" colours it (head included)."""
    for (x1, y1), (x2, y2) in pairwise(pts):
        assert x1 == x2 or y1 == y2, (
            f"edge segment {(x1, y1)} to {(x2, y2)} is not horizontal or vertical"
        )
    n = record("edge", pts=list(pts))
    out = halo(pts, t) + stroke(pts, t, tone, dashed)
    if label:
        out += text(lx, ly, label, t, size=fs(t, "edge"), fill="muted", family=MONO, anchor=anchor, owner=n)
    return out


def halo(pts, t):
    """A background-coloured band under an edge: where a later edge crosses an earlier
    one it leaves a small gap, so crossings read as "passes over", never as a join."""
    return f'<path d="{rounded_path(trimmed(pts))}" stroke="{t["bg"]}" stroke-width="6" fill="none"/>'


def stroke(pts, t, tone=None, dashed=False):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    color = t[tone] if tone else t["arrow"]
    marker = f"ah-{tone}" if tone else "ah"
    return (
        f'<path d="{rounded_path(pts)}" stroke="{color}" stroke-width="1.6" fill="none" '
        f'stroke-linejoin="round" marker-end="url(#{marker})"{dash}/>'
    )


def elbow(start, end, t, tone=None, dashed=False, label=None):
    """From the right side of one node to the left side of another on a different row
    (or band): out, up or down halfway between them, and in. Straight if level."""
    (x0, y0), (x1, y1) = start, end
    mid = (x0 + x1) / 2
    pts = [start, end] if y0 == y1 else [start, (mid, y0), (mid, y1), end]
    return edge(pts, t, tone=tone, dashed=dashed, label=label, lx=mid + 6, ly=(y0 + y1) / 2 + 4, anchor="start")


def fan(start, ends, trunk, t, tone=None, dashed=False):
    """Arrows from one anchor to several, sharing a trunk: down from start to y=trunk,
    along it, then down to each end (an end straight below start goes straight). Use
    this, not several edge() calls: all halos are laid first, so the branches join the
    trunk cleanly where separate edges would leave a gap at every junction."""
    sx, sy = start
    routes = [[start, (ex, ey)] if ex == sx else [start, (sx, trunk), (ex, trunk), (ex, ey)] for ex, ey in ends]
    return bundle(routes, t, tone, dashed)


def bundle(routes, t, tone=None, dashed=False):
    """Several edges that share part of their way, drawn as one: every halo first, then
    every stroke, so the shared line is unbroken."""
    for pts in routes:
        for (x1, y1), (x2, y2) in pairwise(pts):
            assert x1 == x2 or y1 == y2, f"edge segment {(x1, y1)} to {(x2, y2)} is not horizontal or vertical"
        record("edge", pts=list(pts))
    return "".join(halo(pts, t) for pts in routes) + "".join(stroke(pts, t, tone, dashed) for pts in routes)


def wrap(x, y, to_x, to_y, t, out=30, under=None, tone=None):
    """Carry a flow from the end of one row to the start of the next: from the right side
    of the row's last node (x, y), out, down to y=under, back, and down onto the top of
    the next row's first node (to_x, to_y). under defaults to 50 px above to_y; lower the
    next row (not `under`) until it clears the notes of the row above."""
    under = to_y - 50 if under is None else under
    return edge([(x, y), (x + out, y), (x + out, under), (to_x, under), (to_x, to_y)], t, tone=tone)


# ---------------------------------------------------------------- canvas and boundaries

def head(W, H, t, title=None, subtitle=None, alt=None):
    """Open the SVG. Slide diagrams usually leave out the title: the slide has its heading.
    alt is the accessible description; it defaults to the title."""
    record("canvas", w=W, h=H)
    heads = "".join(
        f'<marker id="{mid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M0,0 L10,5 L0,10 z" fill="{t[key]}"/></marker>'
        for mid, key in (("ah", "arrow"), ("ah-good", "good"), ("ah-bad", "bad"), ("ah-focus", "focus"))
    )
    label = alt or title or "diagram"
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{escape(label)}">',
        f"<defs>{heads}</defs>",
        f'<rect width="{W}" height="{H}" rx="18" fill="{t["bg"]}"/>',
    ]
    if title:
        out.append(text(32, 46, title, t, size=fs(t, "title"), weight=700, anchor="start"))
    if subtitle:
        out.append(text(32, 70, subtitle, t, size=fs(t, "subtitle"), fill="muted", anchor="start"))
    return out


def footer(H, line, t, x=32):
    """One line of fine print along the bottom: the trust boundary or key invariant."""
    return text(x, H - 18, line, t, size=fs(t, "footer"), fill="dim", anchor="start")


def boundary(x, y, w, h, label, color, t, dashed=False):
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    px = fs(t, "chip")
    cw = len(label) * px * 0.62 + 16
    chip = (x + 16, y - 9, x + 16 + cw, y + 9)
    n = record("boundary", label=label, box=(x, y, x + w, y + h), chip=chip)
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="none" stroke="{t[color]}" stroke-width="1.4"{dash}/>'
        f'<rect x="{x + 16}" y="{y - 9}" width="{cw}" height="18" rx="4" fill="{t["bg"]}"/>'
        + text(x + 24, y + 4, label, t, size=px, fill=color, weight=600, family=MONO, anchor="start", owner=n)
    )


def band(x, y, w, h, label, t):
    """A swimlane: a tinted band with its owner's name top left, for a flow that passes
    between people, services or tools. Stack bands, one per owner; each step's card
    goes in its owner's band, centred 62 px below the band's top so it clears the
    name; elbow() carries the flow from band to band."""
    n = record("label", label=label)
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{t["lane"]}"/>' + text(
        x + 16, y + 21, label, t, size=fs(t, "lane"), fill="muted", weight=700, family=MONO, anchor="start", owner=n
    )


def lane_label(x, y, label, t, tone=None):
    """A row heading, e.g. BEFORE or AFTER, set above a lane of nodes."""
    n = record("label", label=label)
    return text(x, y, label, t, size=fs(t, "lane"), fill=tone or "muted", weight=700, family=MONO, anchor="start", owner=n)


# ---------------------------------------------------------------- flowchart shapes
# A card is a step the code takes, a gate a question the flow branches on, an exit pill
# where a branch leaves. tone="good"|"bad" marks a card for before/after diagrams, and
# tone="focus" (amber) the one step the picture is about; tone changes colour only, so
# say it in the card's words as well.

CARD_W, CARD_H = 124, 58
NOTE_TOP, NOTE_PITCH = 18, 15  # first note baseline below a card, then line to line


STACK = 5  # how far each sheet of a stacked card shows above the one in front


def card(cx, cy, title, sub, t, dashed=False, w=CARD_W, tone=None, notes=(), step=None, stacked=False):
    """notes: up to three short detail lines under the card (what the step installs,
    the flag it checks). They belong to the card: spacing counts them, and an edge
    leaving the card downward starts at card_foot(cy, len(notes)), below them.
    step: a number in a badge on the top left corner, so prose, speaker notes or a
    listing can say "step 3". stacked: two more sheets show behind the card, for
    several of the same thing (workers, pods, shards, a set of tools); an edge into its
    top lands on the back sheet, 2 * STACK above the card."""
    x, y = cx - w / 2, cy - CARD_H / 2
    top = y - 2 * STACK if stacked else y
    n = record(
        "node", type="card", name=title, cx=cx, cy=cy,
        box=(x, top, x + w, y + CARD_H), foot=card_foot(cy, len(notes)),
    )
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    fill = t[f"{tone}_wash"] if tone else t["panel"]
    stroke = t[tone] if tone else t["border"]
    weight = 1.8 if tone else 1.3
    sheets = "".join(
        f'<rect x="{x + 4 * k}" y="{y - STACK * k}" width="{w - 8 * k}" height="{CARD_H}" rx="12" fill="{fill}" '
        f'stroke="{stroke}" stroke-width="{weight}"{dash}/>'
        for k in ((2, 1) if stacked else ())
    )
    badge = ""
    if step is not None:
        badge = f'<circle cx="{x + 4}" cy="{y + 4}" r="11" fill="{t[tone] if tone else t["muted"]}" stroke="{t["bg"]}" stroke-width="2"/>' + text(
            x + 4, y + 8, str(step), t, size=fs(t, "chip"), fill="bg", weight=700, owner=n
        )
    return (
        sheets
        + f'<rect x="{x}" y="{y}" width="{w}" height="{CARD_H}" rx="12" fill="{fill}" '
        f'stroke="{stroke}" stroke-width="{weight}"{dash}/>'
        + badge
        + text(cx, cy - 3, title, t, size=fs(t, "card"), weight=650, owner=n)
        + text(cx, cy + 15, sub, t, size=fs(t, "sub"), fill="muted", owner=n)
        + "".join(
            text(cx, y + CARD_H + NOTE_TOP + k * NOTE_PITCH, line, t, size=fs(t, "sub"), fill="dim", owner=n)
            for k, line in enumerate(notes)
        )
    )


def card_foot(cy, notes=0):
    """Where an edge leaves a card downward: its bottom edge, or under its notes."""
    bottom = cy + CARD_H / 2
    return bottom + (NOTE_TOP + (notes - 1) * NOTE_PITCH + 8 if notes else 0)


def gate(cx, cy, question, t, r=27):
    n = record(
        "node", type="gate", name=question, cx=cx, cy=cy,
        box=(cx - r, cy - r, cx + r, cy + r), foot=cy + r,
    )
    pts = f"{cx},{cy - r} {cx + r},{cy} {cx},{cy + r} {cx - r},{cy}"
    return (
        f'<polygon points="{pts}" fill="{t["lane"]}" stroke="{t["region"]}" stroke-width="1.5" stroke-linejoin="round"/>'
        + text(cx, cy + 5, "?", t, size=16, fill="region", weight=700, owner=n)
        + text(cx, cy - r - 12, question, t, size=fs(t, "name"), weight=650, owner=n)
    )


def exit_pill(cx, cy, label, t, color=None):
    """A rounded label where a branch leaves. color: a theme key or hex (default purple)."""
    px = fs(t, "pill")
    w = len(label) * px * 0.6 + 24
    n = record(
        "node", type="pill", name=label, cx=cx, cy=cy,
        box=(cx - w / 2, cy - 13, cx + w / 2, cy + 13), foot=cy + 13,
    )
    fill = t.get(color, color) if color else CAT["database"]
    return (
        f'<rect x="{cx - w / 2}" y="{cy - 13}" width="{w}" height="26" rx="13" fill="{fill}" opacity="0.92"/>'
        + text(cx, cy + 4, label, t, size=px, fill="#ffffff", weight=600, family=MONO, owner=n)
    )


# ---------------------------------------------------------------- lists and evidence
# What a step leaves behind (files, links, settings) and what the code or data really
# looks like. A listing is plain text inside a boundary; a snippet is a node.

LIST_PITCH = 17  # line to line in a listing; an item with a note under it takes 31
SNIPPET_PITCH = 16


def listing(x, y, rows, t, heading=None, col=None):
    """A left-aligned list; the first line's baseline is y. rows are strings or
    (item, note) pairs: items in mono, notes muted. With col (px right of x) each note
    sits beside its item in a second column; without it, under its item. heading is one
    dim line above (two headings for two columns: pass a pair). Put the list inside a
    boundary() and point an exit_pill at it; the text itself is not an edge target."""
    size = fs(t, "sub")
    out = []
    if heading:
        heads = (heading,) if isinstance(heading, str) else heading
        for hx, line in zip((x, x + (col or 0)), heads, strict=False):
            out.append(text(hx, y, line, t, size=size, fill="dim", anchor="start"))
        y += 20
    for row in rows:
        item, note = (row, None) if isinstance(row, str) else row
        out.append(text(x, y, item, t, size=size, family=MONO, anchor="start"))
        if note and col:
            out.append(text(x + col, y, note, t, size=size, fill="muted", family=MONO, anchor="start"))
        elif note:
            out.append(text(x, y + 14, note, t, size=size, fill="muted", anchor="start"))
        y += LIST_PITCH if col or not note else 31
    return "".join(out)


def snippet_size(lines, t, label=None):
    """Width and height of snippet(): for placing it before drawing it."""
    px = fs(t, "sub")
    chars = max(len(s) for s in [*lines, label or ""])
    return chars * px * 0.62 + 28, len(lines) * SNIPPET_PITCH + 18 + (20 if label else 0)


def snippet(cx, cy, lines, t, label=None):
    """A dark panel of code or data, centred on (cx, cy), lines set as written in mono:
    the real call, payload or log line a step is about, copied from the source, five
    lines or fewer. label is one dim line above them naming where it is from. It is a
    node: an edge may end on it, and the layout checks see it."""
    w, h = snippet_size(lines, t, label)
    x, y = cx - w / 2, cy - h / 2
    n = record(
        "node", type="snippet", name=label or lines[0], cx=cx, cy=cy,
        box=(x, y, x + w, y + h), foot=y + h,
    )
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{t["code"]}"/>']
    ty = y + 20
    if label:
        out.append(text(x + 14, ty, label, t, size=fs(t, "sub"), fill="code_dim", anchor="start", owner=n))
        ty += 20
    for k, line in enumerate(lines):
        out.append(text(x + 14, ty + k * SNIPPET_PITCH, line, t, size=fs(t, "sub"), fill="code_text", family=MONO, anchor="start", owner=n))
    return "".join(out)


# ---------------------------------------------------------------- layout helpers
# Universal spacing for a left-to-right row: every node takes the width of its widest
# label or exit pill, and the gap between footprints is the same everywhere.

GAP = 60  # arrow length between neighbouring nodes
WIDE = 150  # width of a card whose title outgrows CARD_W
HALF = {"tile": S / 2, "card": CARD_W / 2, "wide": WIDE / 2, "gate": 27}


def footprint(kind, labels=()):
    """Half-width a node takes up: its shape, or its widest label or exit pill."""
    return max([HALF[kind], *((len(label) * 7 + 24) / 2 for label in labels)])


def place(kinds, labels=None, left=44, gap=GAP):
    """Centres for nodes of these kinds, left to right, gap apart footprint to footprint.
    One row only: if the last centre plus its footprint passes the canvas, split the row
    in two (a second place() call on a lower y) rather than squeezing the gap."""
    labels = labels or [()] * len(kinds)
    xs, edge_x = [], left
    for kind, own in zip(kinds, labels, strict=True):
        half = footprint(kind, own)
        xs.append(edge_x + half)
        edge_x += 2 * half + gap
    return xs


def span(xs, kinds, labels, first, last, gap=GAP):
    """Left and right of a group box around nodes first..last, halfway into the gaps."""
    return (
        xs[first] - footprint(kinds[first], labels[first]) - gap / 2,
        xs[last] + footprint(kinds[last], labels[last]) + gap / 2,
    )


def chain(xs, kinds, y, t, tone=None):
    """One arrow from each node in a row to the next, side to side at the row's y."""
    return "".join(
        edge([(xs[i] + HALF[kinds[i]], y), (xs[i + 1] - HALF[kinds[i + 1]], y)], t, tone=tone)
        for i in range(len(xs) - 1)
    )


# ---------------------------------------------------------------- output

def render(draw, t):
    """The SVG file text of draw(t), with SHAPES holding what it drew."""
    SHAPES.clear()
    return draw(t) + "\n"


def write(draw, outdir, stem, themes=README_THEMES):
    """Write <stem>-<theme>.svg for each theme into outdir; return the paths."""
    os.makedirs(outdir, exist_ok=True)
    paths = []
    for name in themes:
        path = os.path.join(outdir, f"{stem}-{name}.svg")
        with open(path, "w") as f:
            f.write(render(draw, THEMES[name]))
        paths.append(path)
    return paths

