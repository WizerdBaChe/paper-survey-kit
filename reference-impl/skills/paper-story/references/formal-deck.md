---
what: paper-story class B — the formal talk deck built on a template-free blank base (the public kit's replacement for the origin's lab-template reference); story.json → slide mapping, the hand-tuning rules R6/R7, procedure, the lab_deck.py gates
tags: [skill-reference, paper-story, formal-deck, pptx, product-classes]
date: 2026-11-03
status: live
---

# The formal deck — what class B is made from

This file replaces the origin environment's lab-template reference in the public kit. The origin builds its
formal deck from a copy of a research group's own PPTX template; that template, the decks it was derived from
and the people who made them are not part of this kit. What is kept is everything that is NOT the template:
the two product classes, the mapping from `story.json`, the hand-tuning rules the deck owner ruled on
(R6, R7), the procedure and the gates. Section numbers follow the origin file so every `§` reference in
`SKILL.md`, `presentation-formats.md`, `talk-conventions.md` and `lab_deck.py` still resolves.

Two product classes, never converted into each other (owner ruling 2026-09-03):

| class | files | consumer | language | made by |
|---|---|---|---|---|
| A practice / review | `paper-explainer.html`, `narrative-record.md` | the presenter | the presenter's language + inline English | `render_story.py` (always) |
| B formal talk | `lab-deck.pptx` (single-paper talk), `lab-onepage.pptx` (ten-papers format) | the audience | slide text ENGLISH; speaker notes in the presenter's notes voice | `lab_deck.py`, only on explicit request |

The HTML layout is readable but not for display; the deck is never made by converting it. `--pptx-from-story`
(class A layout as pptx) exists only for an explicit request and its gate file says `P0 INFO`.

## 1. The base

**Default in this kit: `--base blank`.** `lab_deck.py` creates the base itself with python-pptx's default master:
slide size 10 × 7.5 in (4:3), layouts `Title Slide` / `Title and Content` / `Blank`, and ONE title slide holding
the three boxes the fill code looks for — the title placeholder, a `Presenter:` subtitle and a venue text box
(shape name `文字方塊 1`, kept for code compatibility). No master artwork, logo or footer band.

**Your own template (`--base template`).** Put two title-slide-only decks in `<PAPER_HOME>/_templates/`:
`base_single-paper.pptx` and `base_ten-papers.pptx`. Make each ONCE from a deck of your own by deleting every
slide but the title (`strip_to_title`) and scrubbing it (title-slide text → placeholders, notes emptied,
`docProps/app.xml` slide-title list and comment authors removed). `open_base()` stops loudly when a base is
missing or has more than one slide. The title slide must keep a text box that starts with `Presenter` and,
if you want the venue printed, a box named `文字方塊 1`. The cover's `Advisor:` line comes from `--advisor`
(empty by default in this kit: the line is dropped).

Facts the generator assumes either way: body font Times New Roman, slide text English on every slide (gate L2),
speaker notes in the presenter's spoken language, a `Thanks for listening.` slide re-created last on a blank
layout (keeping a template's own Thanks slide made python-pptx's new slide parts collide and PowerPoint refused
the file, 2026-09-04).

## 2. Mapping story.json → slides

| slide | source in `story.json` | English text rule |
|---|---|---|
| title | `source.title`, presenter, date, `en.venue`, `en.authors_line` | verbatim title |
| Key points (@5) | `en.why_read`, `en.problem`, `en.table` (five fields), `en.keypoint` | "Why this paper:" · "Problem it solves:" · the five-field table (no header row) · "Key point:" line |
| Outline | `talk.outline` part names | the paper's section names |
| section pages | `deck.pages[]` in order: `title`, `figure`, `highlights` (≤ 3) | one English bullet ≤ 12 words each; numbers verbatim from the paper |
| Results pages | one `figure` + its ONE number | picture in the figure box |
| Storyline (@5) | `en.storyline` (spine, steps[move, why]) | "In one sentence:" spine (And–But–Therefore) + numbered moves |
| Conclusion | `deck.pages[section=Conclusion]` | `cause → effect` style |
| speaker notes | `deck.pages[].notes`, `talk.if_asked` in brackets | the presenter's notes voice (`talk-conventions.md` §8) |
| Thanks | — | re-created |

### 2a. Round 5 order (2026-09-14)

Structure reference: a single-paper talk skeleton Title → Outlines → Key points → Introduction → Fabrication →
Results → Conclusion → Future work; every other page is an addition. `lab_deck.py` dispatches on
`en.pages[n].layout` (else the section): `cover` (Outlines) · `source` (About this paper: first-page image,
submission timeline, journal facts with year and route) · `keypoint` (the five fields on ONE slide when they fit)
· `keylogic` (slogan clauses over "In this paper" boxes) · `methods` · `verdict` (goal → judged by → result →
coloured status) · `timeline` · `process` (vertical step list beside the cross-section) · `storyline` (AND / BUT
/ THEREFORE + numbered moves) · `conclusion` · `futurework` · `search` (vocabulary ledger → query → backward /
forward chasing → stop) · `references`. Every diagram is native editable shapes (the presenter hand-tunes the
deck). Journal metrics carry their year AND their route; a publisher page read through web search is not JCR or
Scopus, so the delivery tells the presenter to verify them at their own library. **Round 7 (§2c) supersedes this
order for the formal deck of a review.**

### 2b. Round 6 rules — the owner's hand-tuned deck (2026-09-15; supersede §2a and §4 where they conflict)

Type and spacing
- **R6-1 One size per level, never per string length.** Title 32 on one line (shorten it; PowerPoint's own layout
  decides whether it fits). Subheading, box header, table header and row labels 20 bold. Body, bullets, table cells,
  box text 18. Diagram node text 16. Annotation or legend 14. References 12.
- **R6-2 Line spacing 1.5** in the bullet box when the page has room; single when it does not.

Figure pages
- **R6-3 Three statements per figure page, in this order:** the principle or formula → what the figure shows → the
  conclusion it supports. No "Fig. x:" prefix, no leading "→" marker, no separate takeaway line. Read without the
  speaker, the slide carries about 70 % of the point.
- **R6-4 Sub-items stay inside their statement:** (a) / (b) panels and parallel data groups go on soft line breaks
  (Shift+Enter, `<a:br/>`) in the same bullet.
- **R6-5 A semicolon may end a line;** break after it with a soft break.
- **R6-6 One structure family per page, each with its own paper figure.**
- **R6-7 Crops include the paper's label** (the "Figure x." caption line; `crop.py --caption "Figure n" --above … --below …`).
- **R6-8 Legibility beats the frame:** a figure may be enlarged over the frame so its text is readable; text boxes
  stay inside. A picture in the footer band is INFO, never a defect. Applies to the ten-papers page too (§6 side
  column).

Text versus visuals
- **R6-9 Parallel items become a native table.**
- **R6-10 Visual guidance replaces text** wherever a shape, position or table already says it.
- **R6-11 No reference numbers in slide body text;** References are APA 7 from Crossref metadata, alphabetical, each
  tagged `[Ref. n]` with its number in the paper, 12 pt, over as many slides as needed.
- **R6-12 No Source strips.**

Review papers
- **R6-13 Key points of a review:** Structure = the platform and the structures derived from it; Features = the
  paper's sorting axis; Method = the per-family description template plus the shared ruler; Result = the
  comparison table's value ranges, not the flagship alone.

Revision workflow
- **R6-14 A hand-tuned deck is a baseline:** build a revision under a new name, never overwrite the presenter's deck
  (the generator stamps `core_properties.last_modified_by` and refuses an output someone else saved, unless
  `--overwrite`).

Generator status: `lab_deck.py` implements R6-1, R6-2, R6-3, R6-4/R6-5, R6-8, R6-11, R6-12 and R6-14; R6-6,
R6-7, R6-9, R6-10 and R6-13 stay authoring rules (the generator cannot see what a crop contains).

### 2c. Round 7 rules — the owner's final single-survey deck (2026-09-21; supersede §2a, §2b, §4 where they conflict)

Scope: the notes voice (`talk-conventions.md` §8), the figure–text rules R7-5, R7-6, R7-7, R7-9, R7-10, R7-11,
the title slide R7-12 and R7-2 bind every deck (class A and B, every paper type). R7-1, R7-3, R7-4 and R7-8 are
the review profile; a device / design paper keeps the §2a skeleton until its own final deck is ruled.

Page order
- **R7-1 Front block = Title → Outlines → Key points, nothing else.** The four opening questions (why read, every
  method, did it work, judged how) are answered inside the Key points rows and the notes. Then Background → How
  this review is organized → one page per family in the paper's axis order (an explainer page right after a family
  whose mechanism needs one) → the paper's comparison tables → Conclusion → Logic chain and story line → Future
  work → References → Thanks. Set `skip: true` on class-A-only pages.
- **R7-2 The logic chain closes the talk:** one page "Conclusion: Logic chain and story line" — SITUATION (green,
  numbered facts) · BUT (orange) · THEREFORE · Step 1…4 boxes in a 2 × 2 snake, 16 pt. The slogan is paraphrased as
  the steps. `render_story.py` S20 / `verify_story.py` V23 check it is spoken at the close.
- **R7-3 Conclusion = the author's own ending, then my reading:** an "Author:" line, a green "Safe to takeaway" box
  and an orange "Watch out" box.
- **R7-4 Future work = one box of extension topics** (≤ 5 bullets; the why of each in the notes).

Figure pages
- **R7-5 Titles are short nouns** ("Horizontal n: Family", "Comparison: …"), never a claim sentence.
- **R7-6 Two to four statements; the figure-reading statement is optional** (amends R6-3). Mandatory: the principle
  and the data line. A statement that only names what a panel shows moves to the notes.
- **R7-7 Native pointer shapes over a figure are welcome.**
- **R7-8 Key points of a review, Result row = the review's headline comparison:** both sides with ranges and each
  side's price. The Key points slide is dense by design: L7 exempts it.
- **R7-9 Every data line pairs the number with its price** (a number alone is half a statement).
- **R7-10 Background states the counter-case too:** why the obvious fix fails sits beside the mismatch itself.

Text
- **R7-11 An inline "→" is a causal arrow and stays;** only a LEADING "→" is the retired role marker (L11).
- **R7-12 Title slide:** publisher and journal logos when the presenter supplies them (publisher hosts are not
  agent-fetched), the venue line top right, the APA author-year line under the title.

Not generated natively yet: the R7-2 snake layout, the R7-3 boxes and R7-12 logos — hand-build them on the
generated deck until a run needs them generated.

## 3. Procedure (explicit request only — 「做正式簡報」「英文版」)

1. `python scripts/lab_deck.py --run <run_dir> --format deck` (blank base by default; `--base template` for your
   own). Never start from the HTML.
2. English slide text comes from the run's `en` block, authored by the model at N4 — never machine-translated on
   the fly. Figures from `figures/` (crop with `paper-distill/scripts/crop.py`).
3. Speaker notes: the page's spoken sentence; the `if_asked` items in brackets at the end.
4. Acceptance (a human looks at slides — no "looks fine" claim without it): `--render` exports every slide to PNG
   through PowerPoint COM (Windows + PowerPoint) and adds the L10 layout gate; without PowerPoint, open the deck by
   eye. The deck is saved BEFORE the gates run.
5. Deliver with the manual checklist; say which class was produced.

## 4. `scripts/lab_deck.py` gates

L1 slide size 10 × 7.5 · L2 no CJK on any slide · L3 Key points slide in the front block (≤ slide 4) · L4 Thanks
last · L5 (with `--render`) PowerPoint COM export · L6 storyline slide and conclusion statements · L7 WARN body run
< 14 pt, a run off the six size levels, or a slide over 650 characters (Key points and References exempt) · L8 FAIL
no References slide, WARN a leftover Source strip · L9 WARN skeleton order by fixed titles · L10 (with `--render`)
PowerPoint's own text layout: FAIL text taller than a bordered shape or a shape below the slide edge · L11 WARN
`[n]` tags, a "Fig. x:" prefix or a leading "→" · L12 (onepage) WARN a cell with more than one number · L13 nothing of the base deck's own cover may survive
(FAIL on its picture or placeholder lines; WARN on a single-paper cover with no source logo; SKIP with `--base blank`) · L14 WARN venue
profile violations (§7) · L15 WARN survey-page violations per venue (§7) · L16 WARN a comparison-cell number not found
in its paper's run (§7).
`--selftest` builds a clean deck plus injected defects and asserts the slide or shape each defect changes; the
PowerPoint-only cases are skipped, and said so, without PowerPoint. The density ruler (650) and the glyph-width
constant `K_TIMES = 0.46` were measured on the origin's decks (2026-09-14).

## 5. Review-when

Re-read §2b / §2c when the presenter hand-tunes the next formal deck (each hand edit is a candidate rule); write
the device / design profile when the first device or design paper's final deck is ruled; re-measure L7's ruler
when your own talks get markedly denser than 650 characters per slide.

## 6. Ten-papers page (`lab-onepage.pptx`, owner ruling 2026-11-03, schema `story@6`)

Page title = `source.title (year)`; the venue is a small badge top-left (`source.venue`); pictures = the
`onepage.figures[]` tiles (3–4 main tiles, one per argument step, plus at most one `side-evidence` tile; deep mode
and schema ≤ @5 keep 3–6 figures); table = `onepage.table` in English with `onepage.fields` rows (`five` default,
`four` drops Features); Conclusion cell = `Authors: … | Verdict: …`; the Keypoint line (`logic.keypoint`,
English) under the title. Density step: every cell is cut to its numbers and first clause; the dropped clauses
and the verdict move to the speaker notes, which hold the page script (`onepage.script`) followed by each tile's
`notes`. Gate L12 WARNs when a cell is still over the limit; 120 characters per cell is the outer bound.

**Side column (owner ruling 2026-12-15).** With more than three tiles, the first three main tiles keep the top strip and
the rest (side-evidence tiles last) stack in a right column (`SIDE_X` = 6.9 in to the right margin) beside a table
narrowed to 6.5 in. The column runs from the table top down to the slide edge and may cover the footer band (R6-8
extended to this page: the outer frame is the slide edge, so L10's FAIL past the slide edge is the limit); captions sit
above each side picture, so no text enters the band. Three tiles or fewer keep the full-width layout. Selftest:
`side-column-off`, `side-column-on`.

## 7. Venue profiles and the relation layer (owner ruling 2026-11-18)

The owner ruled that one meeting (the presenter's own lab meeting) is a special case and gets the minimal carrier; the
explainer keeps everything and gains people / group / paper relations; every other audience gets the full carrier,
never thinned by one venue's preference. This supersedes §6's Keypoint-line paragraph for `--venue lab-meeting` only.
A reader adopting the kit decides which of their own venues, if any, is the minimal one; the flag name is generic.

| | `--venue default` (the default) | `--venue lab-meeting` |
|---|---|---|
| who | any audience outside the minimal venue: shared decks, other talks | the minimal-page venue (the one-page ten-paper shape) |
| header row | venue badge + `First et al. · Group: <group> (inferred)` | same |
| Keypoint line | printed under the title (§6) | not printed; the slogan goes to the notes 「Keypoint（lab meeting 版不上投影片，被問到再講）」 |
| logic chain | unchanged (class A pages; deck Storyline per §2c) | its step names go to the notes as 「邏輯鏈的轉折（口述用）」 |
| review verdict | notes (both venues) | notes |
| Relations | ten-paper: a closing slide drawing how the papers relate; single-paper deck: a page right after Key points | none |
| survey selection (with `--survey`) | a "Paper selection" page after the cover: criteria + grouping table, each group with its shared limit | no page; criteria and grouping in the cover's speaker notes |
| survey comparison (with `--survey`) | a "Comparison" page after the last paper, before Relations; our row last only with a source (INV-S1); a cell of another quantity prints "different quantity" (INV-S2) | no page; the table in the last paper page's notes, for when it is asked |

Survey pages (owner ruling 2026-12-07, schema `assets/survey.schema.json`, read by `scripts/survey.py`): with
`--survey <survey.json>` papers are ordered by the survey's grouping in both venues. Gate L15 (WARN, selftest
`survey-gate-two-sided`) flags a default deck missing either page, or a minimal-venue deck showing either. Gate L16
(WARN, INV-S3, selftest `survey-numbers-two-sided`) flags a comparison-cell number that does not occur in its paper's
`story.json`: file the fact in the run first, then cite it in the cell. Authoring consequence of the density step: write
each cell's identifying fact as its first clause, since that clause alone may be what stays on the slide.

- **Group line source order:** the presenter's `en.group` / `source.group` (stated) → the corresponding author's group
  from the research graph (`rg.py paper`, always labelled inferred) → none (never invented). The explainer subtitle
  carries the same line.
- **The relation layer is on the default path:** `scripts/relations.py` reads a research graph through
  `rg.py --json paper|relate`. The graph tool (`tools/research-graph/`) is **not shipped in this kit**: without it
  `relations.py` returns status `unavailable` and the Relations slide / the explainer's 人物與關聯 section still print,
  with 「庫內無資料」 / "No data in the research graph" and the reason. Supplying your own `rg.py` that answers the
  same two JSON queries turns the layer on; nothing else changes.
- **Gate L14** (WARN): lab-meeting pages printing a slogan or verdict, or carrying a Relations slide; a default deck
  without its Relations slide. Selftest: `venue-gate-two-sided` and the B / A / C checks in `lab_deck.py --selftest`.
- **Not ruled:** a minimal shape for the single-paper deck at the minimal venue — `--venue lab-meeting` there only
  drops the Relations page.

## 8. Class B deliverable — the full statement (owner ruling 2026-12-09, moved out of the skill's «Deliverables» list)

`lab-deck.pptx` (single-paper talk) or `lab-onepage.pptx` (ten-papers format): the base deck edited — English slide text
from `deck.pages` / `onepage`, figures from `figures/`, speaker notes (Chinese) from `deck.pages[].notes` (the same text
as the explainer's spoken-script section). The skeleton (Outlines → Key points → Introduction → Method → Results →
Conclusion → Future work) carries additions — source page, key-point logic, methods, verdict, storyline, keyword search,
References — as native editable diagrams, body at least 14 pt. The hand-tuning rules R6-1…R6-14 (§2b) govern the
finished deck: one font size per level; three-statement figure pages with no "Fig. x:" or arrow markers; soft line
breaks for sub-items; labelled crops; figures may cross the frame for legibility; tables and visuals over text; APA
references; no Source strips. `lab_deck.py` implements the determinable ones (size levels, figure-page statements with
soft breaks, no strips, 12 pt References, an overwrite guard for hand-tuned decks); gates L1–L16 (`--selftest`
calibrates L3, L7–L16 and the guard; L10 = PowerPoint's own text layout; L13 = nothing of a base deck's own cover
survives).

**Venue (§7):** `--venue default` (every audience outside the minimal venue: full carrier plus a Relations slide/page) or
`--venue lab-meeting` (the minimal-page venue: no Key point strip, slogan and logic-chain turns in the notes, no
Relations). Ask which venue only when the request does not say; a deck for anyone else is `default`. Both carry the
author / group line. **Survey pages:** with `--survey` the `default` venue adds a selection page after the cover and a
comparison page before Relations; `lab-meeting` carries both in the speaker notes.

Before building the formal deck, crop THIS paper's journal masthead from its first page (`crop.py --page N --bbox …` →
`figures/deck/LOGO_cover.png`) and set `en.cover_logo`; the base deck's own logo never stays (R7-12; L13 WARNs an empty
corner). The baseline is the presenter's own final single-survey deck: English slides, Chinese notes in the presenter's
voice (`talk-conventions.md` §8), page order and figure-page rules R7-1…R7-12 (§2c). Never produced by converting
Class A.
