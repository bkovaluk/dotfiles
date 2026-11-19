---
name: slides
description: Build or revise a slide deck (presentation, readout, walkthrough, before/after explainer) as a claude.ai Slides artifact in the house look, with diagrams from the diagram skill placed as pictures. Use when asked for a deck, slides, a slide, or a presentation, or to add a diagram to one.
---

# Slides

Decks are claude.ai Artifacts made from the **Slides** type: one HTML `<section>` per
slide on a 1920 x 1080 canvas, shared CSS, speaker notes, export to PPTX and PDF. The
type ships its own instructions and reference pages; this skill adds the house look, the
deck structure that works for engineering readouts, and how diagrams get in.

Templates: `~/.claude/skills/slides/templates/` (below: `$T`): `deck.css` (the shared
stylesheet) and `slides.html` (cover, native flow, comparison table, full-width
diagram, diagram beside text, section divider, statement, stats, phases, code).

## Start

1. `Artifact` action `quickstart`, intent `slides`. It names the Slides type and the
   org's default design system; use that without asking.
2. Create the deck from the type (`type_url`, `title`, `auto_open: "after_first_write"`)
   and follow the instructions its reply carries for the file layout and publish calls.
   Work in one scratchpad folder, `<root>`, holding `project/`.
3. Read the design system's README (the quickstart attaches it) and try its
   `project/api/tokens.md` and `project/tokens.json`. **Known gap (Nov 2026):** those two
   are not served, so the system can't be installed (no `designSystems` record). Then
   use `$T/deck.css`, which follows the README: light surface, Inter, Molten Coral
   `#FF4D55` accent, Tailwind grays. Tell the user in one line. If the tokens are served
   later, install the system as the type's instructions say and map `deck.css`'s
   variables onto its tokens.

## Structure

An engineering readout usually runs:

1. **Cover**: eyebrow (ticket or repo), title (what changed), one-paragraph lede (the
   problem and the fix), meta line (PR, date).
2. **How it works**: the path or system, ideally before and after, as a diagram.
3. **What changes**: a comparison table, shaded rows for what differs.
4. **Evidence and next steps**: tests, measurements, what is still unverified, asks.

Beyond those four, reach for a pattern when the content is that shape, not to add
variety:

| Pattern | Use it when | Limit |
| --- | --- | --- |
| Statement | The deck has one conclusion worth a slide to itself | Once or twice per deck, 20 words |
| Stats | The evidence is two or three measured numbers | Three numbers; each says how it was measured |
| Phases | There is a rollout or plan with states | Four columns; tags say Done, Now, Next, Later |
| Code | The change is a few lines and the audience reads code | 12 lines of 60 characters; removed and added marked |
| Section divider | The deck runs ten slides or more | One per part |

To walk an audience through one picture over several slides, render the same slide
diagram once per slide with `tone="focus"` moved to the card being discussed (the
diagram skill's "Say more with a card").

One idea per slide. The detail goes in speaker notes (`<aside>`, plain text, last child;
anyone who opens the deck can read them, so no secrets). Never invent a number or
quote: missing figures are `[placeholders]` the reply lists. Label every "after" with
how it was verified (local run, dev, prod).

## House rules

- Use `$T/deck.css` and the patterns in `$T/slides.html`; trim what the deck doesn't use.
- Type scale 96 / 64 / 36 / 30 / 28 / 24; nothing under 24 px, footers and table
  cells included.
- Coral marks problems and "before"; blue marks fixes and "after". Colour never carries
  meaning alone: every red or blue box says it in words (Crashes, Works, Fallback).
- Footer band: one pinned 24 px line at `bottom:64px` (source, how verified).
- No emoji. No hype verbs. Sentence case in slides, Title Case for the deck title.
- No entrance animations on content (the design system's rule); a `fade` transition
  between slides is fine.
- `$T/deck.css` is light. A dark deck swaps its variables (the values are in its header
  comment) and draws diagrams with `slide-dark`.
- The deck is private until the user shares it from the page's Share menu: say so when
  it is for someone else.

## Diagrams

**Native (in the slide)** when it is one chain of up to 5 short steps, or two lanes
(before / after) of up to 4: the `.lanes / .row / .step / .arrow` pattern in
`$T/slides.html`. Text stays editable in the deck.

**The diagram skill** for anything else: branches, boundaries, architecture, a loop
back. Then:

1. Load the `diagram` skill. Write a **slide draw function**, its own and smaller than
   any README version of the same picture (those fail the slide checks): `slide` theme,
   canvas exactly half its box.
   - Full width under an eyebrow and heading (`.diagram`, 1664 x 640): **832 x 320**,
     two rows, at most 4 cards or about 6 short-named tiles per row. More: split the
     story across two slides.
   - Half width beside text (`.split` pattern, 800 x 640): **400 x 320**, at most 2
     cards per row.
   - `head(..., alt=...)` gets one sentence naming every step in order; no title or
     footer in the drawing.
2. Render: `python3 ~/.claude/skills/diagram/render.py script.py --slide --out <dir>`
   (half width: `--slide 800x640`; dark deck: add `--themes slide-dark`). It checks the
   layout, that nothing runs off the canvas and that no text lands under 24 px, then
   writes `<stem>-slide.png` at the box's pixel size and prints its path. Read the PNG.
3. Place it, keeping the file name render.py printed (`<file>.png` below):
   - **Deck file** (the way in Claude Code, whose Artifact tool has no image upload):
     copy it to `<root>/project/ds/diagrams/assets/<file>.png` and send it in the same
     publish as the slide, as a `files` entry
     `"project/ds/diagrams/assets/<file>.png": {"from": "project/ds/diagrams/assets/<file>.png", "contentType": "image/png"}`.
     `src="project/ds/diagrams/assets/<file>.png"` (no leading `/`).
   - **Upload**, only where the Artifact tool offers `asset:true` or `upload_asset`
     (claude.ai chat): `src` is the `/_blob/<id>` it returns.
   - Neither works: a sized `<img alt="…">` with no `src`, and tell the user.
4. `<img class="diagram" src="…" alt="<the same sentence>">` (`object-fit:contain` is in
   the class). Speaker notes walk the diagram left to right.
5. Keep the script: copy it to `<root>/diagrams/<stem>.py` (never published) and give
   the user the path, so a change is an edit and a re-render to the same file name,
   republished with the same `files` entry.

## Revising

Read the slide files you will change (`read_file`), edit only those, publish only
those. The index (`project/deck.json`) goes in a call only when the order, title,
sections or fonts change, re-read right before. A person may be editing live: if a
publish is refused, re-read what it names and redo the change on that.

## Done means

- Every slide renders with nothing under 24 px and nothing past the footer band.
- Every diagram passed `render.py` and you looked at its PNG.
- The reply gives the link, one line per slide (`<url>#slide-N`), what is unverified or
  a placeholder, and whether it needs sharing.
