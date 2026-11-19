"""Who does what, in swimlanes: the order ~/.bashrc loads things in a new terminal, and
why ble.sh is loaded first but attached last (flowchart kit with band, elbow, step
badges, a stacked card and tone="focus").

    python3 ~/.claude/skills/diagram/render.py lanes.py --out . --png

Copy this when a flow passes between owners (services, teams, tools) and the point is
who acts when. One band per owner, one column per step, in time order left to right.
"""

from diagram import WIDE, band, card, elbow, footer, head, place

GAP = 44
BAND_H, BAND_PITCH = 104, 112
LANES = ["BLE.SH", "BASH", "TOOL HOOKS", "PROMPT"]

# (lane, title, sub, extras) in the order bashrc runs them
STEPS = [
    ("BLE.SH", "Load ble.sh", "--attach=none, for now", {}),
    ("BASH", "Options and PATH", "history, brew shellenv", {}),
    ("BASH", "Completions", "aws kubectl helm uv sdm", {}),
    ("TOOL HOOKS", "Key bindings, hooks", "fzf atuin zoxide direnv", dict(stacked=True)),
    ("PROMPT", "Starship", "starship init bash", {}),
    ("BLE.SH", "Attach ble.sh", "last: sees every hook", dict(tone="focus")),
]


def draw(t):
    xs = place(["wide"] * len(STEPS), gap=GAP)
    top = 104
    width, height = xs[-1] + WIDE / 2 + 44, top + len(LANES) * BAND_PITCH + 44
    p = head(
        width,
        height,
        t,
        "dotfiles  ·  bashrc",
        "What a new terminal loads, in order. ble.sh comes first but only takes over the command line at the end.",
        alt=(
            "bashrc loads ble.sh detached, sets options and PATH, loads completions, installs the fzf, atuin, "
            "zoxide and direnv hooks, starts Starship, then attaches ble.sh last."
        ),
    )
    lane_y = {name: top + i * BAND_PITCH for i, name in enumerate(LANES)}
    p.extend(band(22, y, width - 44, BAND_H, name, t) for name, y in lane_y.items())

    ys = [lane_y[lane] + 62 for lane, *_ in STEPS]
    for i, ((_, title, sub, extras), x, y) in enumerate(zip(STEPS, xs, ys, strict=True)):
        p.append(card(x, y, title, sub, t, w=WIDE, step=i + 1, **extras))
    for i in range(len(STEPS) - 1):
        last = i == len(STEPS) - 2
        p.append(elbow((xs[i] + WIDE / 2, ys[i]), (xs[i + 1] - WIDE / 2, ys[i + 1]), t, tone="focus" if last else None))

    p.append(footer(height, "Attached any earlier, ble.sh would miss the key bindings and prompt set up after it.", t))
    p.append("</svg>")
    return "".join(p)
