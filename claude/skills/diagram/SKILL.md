---
name: diagram
description: Draw architecture, infrastructure, flow, pipeline or before/after diagrams as hand-built SVG (README dark/light pair, or a slide-ready PNG), with a layout checker that catches unanchored arrows, overlaps, misaligned rows and text too small for a slide. Use when asked for any diagram of how a system, repo, request or process works, to compare a before and after, to put a diagram in a deck, or to check or fix an existing diagram made with this skill.
---

# Diagram

A diagram is a small Python script: `from diagram import ...`, a `draw(t)` function that
returns SVG text for theme `t`, drawn with the primitives in `diagram.py` (this
directory). `render.py` checks the layout and writes the files. Mermaid looked worse;
do not default to it.

Skill directory: `~/.claude/skills/diagram` (below: `$D`).

## Pick a kit

| Kit | Shapes | Use for | Example |
| --- | --- | --- | --- |
| Architecture | `tile` (AWS-category colour, glyph, name, mono sub label), `boundary` | Services, queues, tables, accounts, who calls what | `examples/architecture.py` |
| Flowchart | `card`, `gate` (a question), `exit_pill` (where a branch leaves), `boundary` | What the code does, step by step, with branches | `examples/flows.py` |
| Before / after | `lane_label`, `card(..., tone="bad"\|"good")`, `chain`, `exit_pill` | A change: the same pipeline today and after the fix | `examples/compare.py` |
| Swimlanes | `band`, `card`, `elbow` | Who does what: a flow that passes between services, teams or tools, one band per owner | `examples/lanes.py` |
| Long steps | `card(..., notes=[...])`, `wrap`, `fan`, `listing`, `snippet` | A script or runbook: many steps over several rows, and what they leave behind | `examples/steps.py` |

Kits mix freely: a flowchart can call a tile, an architecture can hold a gate.

## Show the real thing

A diagram that only names boxes teaches little. Where it helps the reader, put the
evidence in the picture, copied from the source, never invented:

- **`card(..., notes=[...])`**: up to three short lines under a step saying what it
  installs, writes or checks (`systemd=true`, `docker-ce from apt repo`).
- **`listing(x, y, rows, t, heading=, col=)`**: the files, links or settings a step
  leaves behind, inside a `boundary()` with an `exit_pill` as its heading and arrow
  target. `rows` are strings or `(item, note)` pairs; `col=` puts notes in a second
  column.
- **`snippet(cx, cy, lines, t, label=)`**: a dark panel with the actual call, payload
  or log line, four lines or fewer, set as written. `snippet_size()` gives its width
  and height for placing it.

One or two of these per diagram, on the steps a newcomer would ask about; a slide
diagram rarely has room for any.

## Say more with a card

Options on `card()`, all in the same look, for when plain boxes undersell the point:

- **`step=3`**: a numbered badge on the corner. Use it when the text around the diagram
  (README prose, speaker notes, a listing) refers to steps by number, and number every
  card in the flow or none.
- **`stacked=True`**: two more sheets behind the card, for several of the same thing
  (workers, pods, shards, a set of tools). Say how many in the sub label if it matters.
- **`tone="focus"`**: amber, for the one step the picture is about. One per diagram;
  across a run of slides, move it from card to card to walk an audience through the
  same picture. `edge(..., tone="focus")` colours the arrow into it.
- **`elbow(start, end, t)`**: the arrow between two cards on different rows or bands.

## Process

1. **Verify every node before drawing it.** Read the deploy config (a serverless
   manifest = Lambda; Dockerfile + ECS/Helm = container), the Terraform, and the
   code's clients (env vars like `*_TABLE`, `*_QUEUE_URL`). Never guess a runtime: the
   first diagram made this way called an API "ECS" when it was a Lambda behind API Gateway.
   For a flow or before/after, every step names real code or a real observation (a log
   line, a test), never a guess.
2. **List nodes and edges first**: each node = name, kind, one-line sub label; each
   edge = from, to, optional one- or two-word label.
3. **Write the script** in the scratchpad: copy the closest example and edit it; do not
   restyle. Lay out rows with `place()` (equal gaps), group boxes with `span()`, link a
   row with `chain()`. More steps than one row holds: one `place()` for the widest row,
   reuse its x's for each row, and join rows with `wrap()`. One step feeding several
   things: `fan()`, never several `edge()` calls from the same point (their halos cut
   gaps into the shared line).
4. **Render, which checks first** (`<stem>` is the script name, plus `_func` if given;
   render.py prints every file it writes, so use the names it prints):
   - README: `python3 $D/render.py script.py[:func] --out DIR --png` →
     `<stem>-dark.svg`, `<stem>-light.svg`, and a 2x PNG of each to look at
   - Slide: `python3 $D/render.py script.py[:func] --slide --out DIR` →
     `<stem>-slide.svg` and `<stem>-slide.png`, the PNG at the slide box's own pixel size
     (1664 x 640 by default; `--slide 800x640` for a half-width box; add
     `--themes slide-dark` for a dark deck, giving `<stem>-slide-dark.png`)
   It refuses to write while any check fails. Fix every finding in the layout; never
   loosen a rule or nudge an edge by hand. (`--force` writes anyway, to look at a
   broken draft.) `python3 $D/check.py script.py[:func] [--slide]` runs the checks
   alone.
5. **Look at it**: Read the PNG. The checker estimates text width from character
   count, so the eye has the last word.
6. **Unsure which style the owner wants?** Draw 2 to 4 variants and publish one
   comparison page (Artifact), each in every theme you will ship; let the owner pick.
7. **Ship** to where it lives (below).

## Where it lives

**README.** `docs/<name>-dark.svg` and `docs/<name>-light.svg`, then at the top of the
README's architecture or flow section (keep any ASCII flow below it as the detail):

```html
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/architecture-dark.svg">
  <img alt="<one sentence naming every hop in order>" src="docs/architecture-light.svg">
</picture>
```

`git add` the two SVGs by path. Do not commit the generator unless asked. If the repo
keeps its generators (for example under `docs/diagram/`), it also keeps
`tests/test_diagrams.py`: add the draw function to its `DIAGRAMS` and run
`uv run pytest tests/test_diagrams.py --no-cov` (it also fails on stale SVGs).

**Slide.** A slide diagram is its **own draw function**, smaller than the README one,
not a re-render of it: README diagrams use smaller text and wider canvases, and fail
the slide checks. Rules:

- **Canvas = exactly half its box on the slide.** The standard box (full width, under
  an eyebrow and heading, footer band below) is 1664 x 640, so draw on 832 x 320. A
  half-width box beside text is 800 x 640, so 400 x 320 (`--slide 800x640`). The
  `slide` theme's 12 to 14 px text then lands at 24 to 28 px.
- **Capacity of 832 x 320:** two rows. Per row, 4 cards (`WIDE` or standard) at
  `GAP` 60, or about 6 tiles with short names. More than that: split the row into two
  rows, or the story across two slides. Never shrink the gap or the text.
- `--slide` checks that nothing runs off the canvas and that every text comes out at
  24 px or more in the box (fitted with `object-fit: contain`, as the slide shows it).
- No title or footer in the drawing (the slide has its own heading and footer); give
  `head(..., alt=...)` one sentence naming every step in order.
- Then hand `<stem>-slide.png` to the `slides` skill, which places it.

## Standards (owner-approved 2026-10-14)

- **Lines are horizontal or vertical only.** `edge()` asserts this. Route with elbows;
  prefer the fewest bends ("down then left").
- **Lines never cross labels.** Tiles are 52 px; the name sits at `cy+45`, the sub label
  at `cy+61`. A vertical edge leaving a tile downward starts at `tile_foot(cy)`
  (`cy+70`), not the tile edge. Arrows into a tile from above stop on its top edge.
- **Arrows follow the request**, not the data: Users, UI, API, table.
- **Boundaries** (architecture): one solid amber `AWS ACCOUNT · region` box. Outside it,
  dashed boxes: `SAAS` (inbound third parties) left, `PEOPLE` bottom left,
  `OUTBOUND, READ ONLY` (or `OUTBOUND`) right, for external APIs.
- **Tiles use AWS category colours** (`CAT`): compute orange (Lambda, ECS), integration
  pink (SQS, SNS, EventBridge, CloudWatch), database purple (DynamoDB, RDS), ml teal
  (Bedrock, SageMaker), security red (IAM), saas purple-blue, ext gray (GitHub, AWS APIs,
  users), client blue (our own UI). Glyphs are simple drawings, not official icons.
- **Labels:** name = what people call it (`Triage`, `Work queue`); sub = one fact
  (`DLQ · backlog alarm`, `Lambda · API Gateway`). Edge labels are one or two words.
- **Colour never says it alone.** A `tone="bad"` card says what went wrong in its words
  (`NameError, every PDF`); a lane label says BEFORE or AFTER.
- **Title** (README only) = repo name; subtitle = one sentence on scope. Footer = one
  sentence on the trust boundary or key invariant (`footer()`).
- **Every theme you ship** has the same layout; only `THEMES` changes colours, fonts and
  text sizes.
- Prose in labels and alt text: no arrows or em dashes.
- **Steps are cards in rows, never a vertical spine.** A timeline kit (dots down a
  line, detail beside each) was built and rejected by the owner on 2026-11-18 as worse
  looking than wrapped rows of cards. For a long sequence use the Long steps kit.

## Layout checks (check.py, owner-approved 2026-10-26)

Every primitive records its geometry in `diagram.SHAPES`; the checker reports, with
coordinates:

- **Anchored edges.** Each end sits on a node: horizontal ends on a side at centre y;
  vertical ends on the top edge or bottom anchor (tile foot, or card/gate/pill edge), at
  centre x or 10 px either side so two arrows can run side by side (gates: tip only).
- **Rows and columns.** Nodes less than 40 px apart in y share one y; less than 20 px
  apart in x, one x.
- **No overlaps.** Text overlaps no other text or node; edges cross no node and no text
  but their own label; boundary label chips touch nothing.
- **Labels by their line.** An edge label sits within 14 px of its own edge.
- **Edges keep to boundaries.** An edge between two nodes in one box stays inside it; no
  edge runs within 6 px alongside a border.
- **Nodes stand apart.** Nodes never overlap or straddle a box border (exit pills
  included).
- **Clear spacing.** In one row, footprints (shape plus own labels) stay 20 px apart.
- **On the canvas.** No node, text, edge or chip runs past the canvas, where it would
  be cut off.
- **Slide text size** (with `--slide [WxH]`). Fitted into the box, every text shows at
  24 px or more.

A card's notes belong to the card: clear spacing counts them, and an edge leaving the
card downward starts at `card_foot(cy, len(notes))`, under the last note. A snippet is
a node like any other. `listing()` text is checked for overlaps but is not an edge
target.

Beyond the minimum, `place()` and `span()` give the spacing the owner wants: each node
takes the width of its widest label or pill, gaps are equal (`GAP` 60), and group boxes
sit halfway into the gaps. `place()` lays out one row: when a row outgrows the canvas
(the on-canvas check says so), split it into two `place()` rows rather than squeezing
the gap.

## Extending

- **A glyph:** a branch in `glyph()` drawing white strokes inside a 52 px tile centred
  on `(cx, cy)`, about 28 px across; one or two shapes.
- **A theme:** an entry in `THEMES` with every key the others have (colours, `sans`,
  `mono`, `sizes`). Slide themes use `SLIDE_SIZES`.
- **A shape:** draw it, `record("node", type=..., name=..., cx=..., cy=..., box=...,
  foot=...)` so the checker sees it, and own its texts (`owner=n`).

Needs `rsvg-convert` (librsvg2-bin) for PNG, and the `fonts-inter` package so slide
renders use Inter.
