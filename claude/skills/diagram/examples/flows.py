"""Flowchart example (ops-agent): cards, gates with exit pills, a dashed group
box, a loop back. Two README diagrams in one file, rendered by function name.

High level on purpose: no batch sizes, budgets or limits, so the picture stays true when
those settings change. Nodes are laid out left to right with one gap, so every arrow
between neighbours has the same length.

    python3 render.py examples/flows.py:triage --out DIR --png
    python3 render.py examples/flows.py:investigator --out DIR --png
"""

from diagram import (
    CARD_W,
    boundary,
    card,
    chain,
    edge,
    exit_pill,
    footprint,
    gate,
    head,
    place,
    span,
    text,
    tile,
    tile_foot,
)
from diagram import footer as footer_line

R = 27  # gate half-width
C = CARD_W / 2


def footer(p: list[str], height: int, lines: str, t: dict[str, str]) -> None:
    p.append(footer_line(height, lines, t))


def triage(t: dict[str, str]) -> str:
    lane = 210
    gates = [
        ("Opted out?", "skipped"),
        ("Open or cooling?", "repeat"),
        ("Shares a key?", "linked"),
        ("In a storm?", "grouped"),
        ("Over budget?", "deferred or skipped"),
    ]
    kinds = ["tile", "card", "card", *["gate"] * len(gates), "card", "tile"]
    labels = [
        ("Alarms queue",),
        (),
        ("dropped", "unverified or out of episode"),
        *gates,
        (),
        ("Work queue",),
    ]
    xs = place(kinds, labels)
    width, height = int(xs[-1] + footprint("tile", labels[-1]) + 44), 500
    p = head(
        width,
        height,
        t,
        "Triage  ·  ops-agent-triage-{env}",
        "Decides, without a model, which signals earn an investigation. Every decision is a metric.",
    )
    queue, parse, settle, *gx, emit, work = xs
    p.append(tile(queue, lane, "sqs", "integration", "Alarms queue", "", t))
    p.append(card(parse, lane, "Parse", "signals, deduped", t))
    p.append(card(settle, lane, "Settle", "keys and severity", t))
    p.append(edge([(settle, lane + 29), (settle, 327)], t))
    p.append(exit_pill(settle, 340, "dropped", t))
    p.append(text(settle, 368, "unverified or out of episode", t, size=10.5, fill="dim"))

    left, right = span(xs, kinds, labels, 3, 2 + len(gates))
    p.append(boundary(left, 120, right - left, 290, "GATES  ·  no model", "region", t, dashed=True))
    for x, (question, leaves) in zip(gx, gates, strict=True):
        p.append(gate(x, lane, question, t, r=R))
        p.append(edge([(x, lane + R), (x, 327)], t))
        p.append(exit_pill(x, 340, leaves, t))
    p.append(
        text((left + right) / 2, 390, "each exit is recorded on a finding", t, size=11, fill="dim")
    )

    p.append(card(emit, lane, "Emit", "claim keys, send", t))
    p.append(tile(work, lane, "sqs", "integration", "Work queue", "", t))
    p.append(chain(xs, kinds, lane, t))
    footer(
        p,
        height,
        "Right: the signal moves on. Down: it leaves there. A storm's head and P1/P2 signals go on; "
        "the rest are grouped. Deferred P1/P2 signals return to the alarms queue while they still stand.",
        t,
    )
    p.append("</svg>")
    return "".join(p)


def investigator(t: dict[str, str]) -> str:
    lane = 220
    kinds = ["tile", "card", "card", "tile", "tile", "gate", "card", "tile", "card", "card", "card"]
    labels = [
        ("Work queue",),
        (),
        (),
        ("hypotheses first",),
        ("read-only tools",),
        ("Reported?",),
        (),
        ("findings table",),
        (),
        (),
        (),
    ]
    xs = place(kinds, labels)
    width, height = int(xs[-1] + C + 44), 430
    p = head(
        width,
        height,
        t,
        "Investigator  ·  ops-agent-{env}",
        "Runs one investigation: read-only checks until the model reports, then a redacted, stored finding.",
    )
    queue, recall, precheck, reason, read, done, redact, store, remember, snapshot, notify = xs
    p.append(tile(queue, lane, "sqs", "integration", "Work queue", "", t))
    p.append(card(recall, lane, "Recall", "past reviewed findings", t))
    p.append(card(precheck, lane, "Precheck", "context, no model", t))

    left, right = span(xs, kinds, labels, 3, 5)
    p.append(boundary(left, 120, right - left, 230, "MODEL LOOP", "region", t, dashed=True))
    p.append(tile(reason, lane, "bedrock", "ml", "Reason", "hypotheses first", t))
    p.append(tile(read, lane, "iam", "security", "Read", "read-only tools", t))
    p.append(gate(done, lane, "Reported?", t, r=R))
    p.append(
        edge(
            [(done, lane + R), (done, 318), (reason, 318), (reason, tile_foot(lane))],
            t,
            "not yet",
            (reason + done) / 2,
            311,
        )
    )

    p.append(card(redact, lane, "Redact", "credentials removed", t))
    p.append(tile(store, lane, "dynamodb", "database", "Store", "findings table", t))
    p.append(card(remember, lane, "Remember", "when reported", t))
    p.append(card(snapshot, lane, "Snapshot", "snap#, for evals", t))
    p.append(card(notify, lane, "Notify", "SLACK_ENABLED", t, dashed=True))
    p.append(chain(xs, kinds, lane, t))
    p.append(text((done + R + right) / 2, lane - 8, "done", t, size=10.5, fill="muted"))
    footer(
        p,
        height,
        "The loop runs until the model reports or a limit forces the last step; a run without a report "
        "is still stored, as incomplete. Notify publishes critical and high findings to alerts-{env}, "
        "off by default.",
        t,
    )
    p.append("</svg>")
    return "".join(p)

