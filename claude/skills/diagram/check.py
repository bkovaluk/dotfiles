"""Layout checks for diagrams drawn with diagram.py. Stdlib only.

    python3 check.py script.py[:func] [more ...] [--themes a,b] [--slide [WxH]]

func defaults to draw. Renders each draw function in each theme and prints every rule it
breaks, naming the element and its coordinates. Exit 1 on any failure. Fix the layout,
never the rule.

Themes default to dark,light (the README pair). --slide checks for a deck instead: themes
default to slide, and the diagram is fitted (object-fit: contain) into a WxH box on the
1920x1080 slide (default 1664x640, the standard full-width box), where every text must
come out at MIN_SLIDE_TEXT px or larger.

Grown from a repo's own diagram tests (tests/test_diagrams.py), plus the clear-spacing, on-canvas
and slide text-size checks.
"""

import argparse
import importlib.util
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import diagram  # noqa: E402

OFFSETS = (0, -10, 10)  # where a vertical end may sit off a node's centre x
ROW = 40  # nodes whose centre y differ by less than this share a row
COLUMN = 20  # nodes whose centre x differ by less than this share a column
STROKE = 0.8  # half an edge's stroke width
LABEL_REACH = 14  # how far an edge label may sit from its own line
BORDER_CLEAR = 6  # how close an edge may run alongside a boundary border
MIN_GAP = 20  # least space between neighbouring footprints in a row
MIN_SLIDE_TEXT = 24  # least text size on a slide, in slide px
SLIDE_BOX = (1664, 640)  # the standard full-width diagram box on a slide


def same(a, b):
    return math.isclose(a, b, abs_tol=1e-6)


def overlap(a, b):
    """Whether two boxes share interior area; touching edges do not count."""
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def segment_box(p, q, pad):
    (x0, y0), (x1, y1) = p, q
    return (min(x0, x1) - pad, min(y0, y1) - pad, max(x0, x1) + pad, max(y0, y1) + pad)


def gap(a, b):
    return math.hypot(max(0, a[0] - b[2], b[0] - a[2]), max(0, a[1] - b[3], b[1] - a[3]))


def union(boxes):
    return tuple(f(b[k] for b in boxes) for k, f in enumerate((min, min, max, max)))


def inside(a, b):
    return b[0] < a[0] and a[2] < b[2] and b[1] < a[1] and a[3] < b[3]


def segments(e):
    return list(zip(e["pts"], e["pts"][1:]))


def show(s):
    box = lambda b: "(" + ", ".join(f"{v:g}" for v in b) + ")"  # noqa: E731
    if s["kind"] == "node":
        return f"{s['type']} {s['name']!r} at ({s['cx']:g}, {s['cy']:g})"
    if s["kind"] == "text":
        return f"text {s['s']!r} box {box(s['box'])}"
    if s["kind"] == "edge":
        return "edge " + " ".join(f"({x:g}, {y:g})" for x, y in s["pts"])
    return f"boundary {s['label']!r} box {box(s['box'])}"


def anchored(end, toward, node):
    """Whether an edge end sits on one of node's anchors, leaving it outward."""
    (x, y), (tx, ty) = end, toward
    x0, y0, x1, _ = node["box"]
    if same(ty, y):
        if not same(y, node["cy"]):
            return False
        return (same(x, x0) and tx < x) or (same(x, x1) and tx > x)
    offsets = (0,) if node["type"] == "gate" else OFFSETS
    if not any(same(x - node["cx"], d) for d in offsets):
        return False
    return (same(y, y0) and ty < y) or (same(y, node["foot"]) and ty > y)


def end_nodes(e, nodes):
    pts = e["pts"]
    ends = ((pts[0], pts[1]), (pts[-1], pts[-2]))
    return [next((n for n in nodes if anchored(end, toward, n)), None) for end, toward in ends]


def alongside(p, q, b):
    (x0, y0), (x1, y1) = p, q
    if y0 == y1:
        span, at, lo, hi, lines = (min(x0, x1), max(x0, x1)), y0, b[0], b[2], (b[1], b[3])
    else:
        span, at, lo, hi, lines = (min(y0, y1), max(y0, y1)), x0, b[1], b[3], (b[0], b[2])
    return span[0] < hi and lo < span[1] and any(abs(at - line) < BORDER_CLEAR for line in lines)


def check(shapes, slide_box=None):
    """Every rule broken by one rendered diagram, as (rule, message) pairs."""
    idx = {k: [i for i, s in enumerate(shapes) if s["kind"] == k] for k in ("node", "text", "edge", "boundary")}
    nodes = [shapes[i] for i in idx["node"]]
    out = []

    for i in idx["edge"]:
        pts = shapes[i]["pts"]
        for name, end, toward in (("start", pts[0], pts[1]), ("end", pts[-1], pts[-2])):
            if not any(anchored(end, toward, n) for n in nodes):
                out.append(("anchored edges", f"{show(shapes[i])}: its {name} is not on a node anchor"))

    for i in idx["text"]:
        e = shapes[i]["owner"]
        if e is None or shapes[e]["kind"] != "edge":
            continue
        d = min(gap(shapes[i]["box"], segment_box(p, q, 0)) for p, q in segments(shapes[e]))
        if d > LABEL_REACH:
            out.append(("labels by their line", f"{show(shapes[i])} sits {d:g} px from {show(shapes[e])}"))

    for e in idx["edge"]:
        ends = end_nodes(shapes[e], nodes)
        for b in idx["boundary"]:
            area = shapes[b]["box"]
            if all(n and inside(n["box"], area) for n in ends):
                if any(not inside((*pt, *pt), area) for pt in shapes[e]["pts"]):
                    out.append(("edges keep to boundaries", f"{show(shapes[e])} leaves {show(shapes[b])}"))
            if any(alongside(p, q, area) for p, q in segments(shapes[e])):
                out.append(("edges keep to boundaries", f"{show(shapes[e])} runs along the border of {show(shapes[b])}"))

    for a in idx["node"]:
        for b in idx["node"]:
            if a < b:
                for axis, near in (("cy", ROW), ("cx", COLUMN)):
                    d = abs(shapes[a][axis] - shapes[b][axis])
                    if d < near and not same(d, 0):
                        out.append(("rows and columns", f"{show(shapes[a])} and {show(shapes[b])}: {axis} differs by {d:g}"))

    for a in idx["text"]:
        for b in idx["text"]:
            if a < b and overlap(shapes[a]["box"], shapes[b]["box"]):
                out.append(("no overlaps", f"{show(shapes[a])} overlaps {show(shapes[b])}"))
        for n in idx["node"]:
            if shapes[a]["owner"] != n and overlap(shapes[a]["box"], shapes[n]["box"]):
                out.append(("no overlaps", f"{show(shapes[a])} overlaps {show(shapes[n])}"))

    for e in idx["edge"]:
        for p, q in segments(shapes[e]):
            for i in idx["text"]:
                if shapes[i]["owner"] != e and overlap(segment_box(p, q, STROKE), shapes[i]["box"]):
                    out.append(("no overlaps", f"{show(shapes[e])} crosses {show(shapes[i])}"))
            for n in idx["node"]:
                if overlap(segment_box(p, q, 0), shapes[n]["box"]):
                    out.append(("no overlaps", f"{show(shapes[e])} crosses {show(shapes[n])}"))

    for b in idx["boundary"]:
        chip = shapes[b]["chip"]
        for e in idx["edge"]:
            if any(overlap(segment_box(p, q, STROKE), chip) for p, q in segments(shapes[e])):
                out.append(("clear chips", f"chip of {show(shapes[b])} crosses {show(shapes[e])}"))
        for i in idx["text"] + idx["node"]:
            if shapes[i].get("owner") != b and overlap(shapes[i]["box"], chip):
                out.append(("clear chips", f"chip of {show(shapes[b])} overlaps {show(shapes[i])}"))

    for a in idx["node"]:
        na = shapes[a]["box"]
        for b in idx["node"]:
            if a < b and overlap(na, shapes[b]["box"]):
                out.append(("nodes stand apart", f"{show(shapes[a])} overlaps {show(shapes[b])}"))
        for b in idx["boundary"]:
            if overlap(na, shapes[b]["box"]) and not inside(na, shapes[b]["box"]):
                out.append(("nodes stand apart", f"{show(shapes[a])} straddles the border of {show(shapes[b])}"))

    # Clear spacing: in one row, a node's footprint (its shape plus its own labels) keeps
    # MIN_GAP from its neighbour's. Even gaps come from diagram.place(), not from here.
    feet = {n: union([shapes[n]["box"], *(shapes[i]["box"] for i in idx["text"] if shapes[i]["owner"] == n)]) for n in idx["node"]}
    for a in idx["node"]:
        for b in idx["node"]:
            if a < b and same(shapes[a]["cy"], shapes[b]["cy"]):
                fa, fb = feet[a], feet[b]
                d = max(fb[0] - fa[2], fa[0] - fb[2])
                if d < MIN_GAP:
                    out.append(("clear spacing", f"{show(shapes[a])} and {show(shapes[b])}: footprints {d:g} px apart"))
    canvas = next((s for s in shapes if s["kind"] == "canvas"), None)
    if canvas:
        # On the canvas: nothing is drawn past its edges, where it would be cut off.
        area = (0, 0, canvas["w"], canvas["h"])
        for i, s in enumerate(shapes):
            boxes = [s["box"]] if "box" in s else []
            boxes += [(x, y, x, y) for x, y in s.get("pts", [])]
            boxes += [s["chip"]] if "chip" in s else []
            if any(b[0] < area[0] or b[1] < area[1] or b[2] > area[2] or b[3] > area[3] for b in boxes):
                out.append(("on the canvas", f"{show(s)} runs past the {canvas['w']:g} x {canvas['h']:g} canvas"))

    if slide_box and canvas:
        # Slide text size: the diagram is fitted into the box, keeping its shape.
        bw, bh = slide_box
        scale = min(bw / canvas["w"], bh / canvas["h"])
        for i in idx["text"]:
            px = shapes[i]["size"] * scale
            if px < MIN_SLIDE_TEXT - 1e-6:
                out.append(("slide text size", f"{show(shapes[i])} shows at {px:.1f} px (floor {MIN_SLIDE_TEXT}): a {canvas['w']:g} x {canvas['h']:g} canvas in a {bw:g} x {bh:g} box is scaled {scale:.2f}x; draw on {bw / 2:g} x {bh / 2:g}"))
    return sorted(set(out))


def load(spec):
    path, _, func = spec.partition(":")
    if not os.path.isfile(path):
        sys.exit(f"no such script: {path}")
    mod_spec = importlib.util.spec_from_file_location(os.path.splitext(os.path.basename(path))[0], path)
    mod = importlib.util.module_from_spec(mod_spec)
    sys.path.insert(0, os.path.dirname(os.path.abspath(path)))
    mod_spec.loader.exec_module(mod)
    draw = getattr(mod, func or "draw", None)
    if not callable(draw):
        sys.exit(f"no function {func or 'draw'!r} in {path}")
    return draw


def box(value):
    """Parse WxH, e.g. 1664x640."""
    try:
        w, h = (float(v) for v in value.lower().split("x"))
    except ValueError:
        raise argparse.ArgumentTypeError(f"{value!r} is not WxH, e.g. 1664x640") from None
    return (w, h)


def themes_arg(value):
    names = tuple(v for v in value.split(",") if v)
    unknown = [t for t in names if t not in diagram.THEMES]
    if unknown or not names:
        raise argparse.ArgumentTypeError(f"unknown theme(s) {unknown}; have {list(diagram.THEMES)}")
    return names


def add_shared_args(ap):
    ap.add_argument("--themes", type=themes_arg, help="comma-separated themes (default: dark,light; with --slide: slide)")
    ap.add_argument("--slide", nargs="?", const=SLIDE_BOX, type=box, metavar="WxH",
                    help="check for a deck: fitted into a WxH box on the slide (default 1664x640)")


def resolve_themes(args):
    return args.themes or (("slide",) if args.slide else diagram.README_THEMES)


def main(specs, themes=diagram.README_THEMES, slide_box=None):
    failed = 0
    for spec in specs:
        draw = load(spec)
        for theme in themes:
            diagram.render(draw, diagram.THEMES[theme])
            problems = check(list(diagram.SHAPES), slide_box)
            failed += len(problems)
            print(f"{spec} ({theme}): {'ok' if not problems else f'{len(problems)} problems'}")
            for rule, msg in problems:
                print(f"  [{rule}] {msg}")
    return 1 if failed else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Layout checks for diagram.py drawings.")
    ap.add_argument("specs", nargs="+", metavar="script.py[:func]")
    add_shared_args(ap)
    args = ap.parse_args()
    sys.exit(main(args.specs, resolve_themes(args), args.slide))
