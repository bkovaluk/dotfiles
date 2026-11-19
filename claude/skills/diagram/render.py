"""Check a diagram script, then write its files. Stdlib plus rsvg-convert (librsvg2-bin).

    python3 render.py script.py[:func] --out DIR [--png] [--slide [WxH]] [--themes a,b]

README (default): <stem>-dark.svg and <stem>-light.svg; --png adds a 2x PNG of each, to
look at. Slide (--slide): the `slide` theme, checked as fitted into a WxH box on the slide
(default 1664x640), written as <stem>-slide.svg and <stem>-slide.png at the box's own
pixel size. Prints every file it writes. Exit 1, writing nothing, if a check fails.
"""

import argparse
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check  # noqa: E402
import diagram  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description="Check a diagram.py drawing, then write SVG and PNG.")
    ap.add_argument("spec", metavar="script.py[:func]")
    ap.add_argument("--out", required=True, help="directory to write into")
    ap.add_argument("--stem", help="file name stem (default: the script name, plus _func if given)")
    ap.add_argument("--png", action="store_true", help="also write a PNG of each theme")
    ap.add_argument("--scale", type=float, default=2.0, help="PNG scale without --slide (default 2)")
    ap.add_argument("--force", action="store_true", help="write even if the checks fail, to look at a draft")
    check.add_shared_args(ap)
    args = ap.parse_args()

    path, _, func = args.spec.partition(":")
    stem = args.stem or os.path.splitext(os.path.basename(path))[0] + (f"_{func}" if func else "")
    themes = check.resolve_themes(args)
    draw = check.load(args.spec)

    failed, scales = 0, {}
    for theme in themes:
        diagram.render(draw, diagram.THEMES[theme])
        canvas = next((s for s in diagram.SHAPES if s["kind"] == "canvas"), None)
        if canvas is None:
            sys.exit("the drawing never called head(): no canvas size to check against")
        if args.slide:
            scales[theme] = min(args.slide[0] / canvas["w"], args.slide[1] / canvas["h"])
        problems = check.check(list(diagram.SHAPES), args.slide)
        failed += len(problems)
        print(f"check {args.spec} ({theme}): {'ok' if not problems else f'{len(problems)} problems'}")
        for rule, msg in problems:
            print(f"  [{rule}] {msg}")
    if failed and not args.force:
        print("nothing written: fix the layout (or pass --force to look at a draft)")
        return 1

    for theme, svg in zip(themes, diagram.write(draw, args.out, stem, themes), strict=True):
        print(svg)
        if args.png or args.slide:
            png = svg[: -len(".svg")] + ".png"
            scale = scales.get(theme, args.scale)
            subprocess.run(["rsvg-convert", "-z", f"{scale:g}", svg, "-o", png], check=True)
            print(png)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
