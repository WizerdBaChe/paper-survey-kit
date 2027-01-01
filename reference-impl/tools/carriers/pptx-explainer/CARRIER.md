# pptx-explainer — explainer/1 and explainer/2 -> read-through PPTX deck

Version **9** (registry row `pptx-explainer`, `tools/carriers/registry.json`). Consumes `explainer/1` to `explainer/5`
(`tools/carriers/schema/explainer-<n>.schema.json`; v2 = v1 + the `code` block, v3 = v2 + `walkthrough`, v4 = v3 + glossary `ref`, v5 = v4 + the inline key phrase `[[m:words]]`). Output suffix `.pptx`. Reading mode: read-through
(from the first slide to the last, or presented). Dispatcher: `python -X utf8 tools/carriers/build.py build --carrier pptx-explainer --content <c.json> --out <f.pptx>`.

Consumer of this file: builders and maintainers. Slide text is Traditional Chinese (the content's language);
everything in this folder is English.

## Purpose

Turn one `explainer/1` content file into a 16:9 deck, mechanically and deterministically: same content ->
same slide count and texts. The deck is a REBUILT artifact, never hand-edited (edit the content, rebuild).
The carrier decides layout only; what the deck says lives in the content file.

## Declared deck class and density

- Class: **presentation** (the stricter reading in `rules/office-deck-deliverables.md`; a deck with no declared
  class is treated as presentation).
- Density (P2): **繁複** — the text on the slide is enough to be read through; the speaker's extra material goes
  to the notes. Declared on the cover slide's notes (in Chinese, presenter-facing).

## Slide plan

| # | slide | built from | title / description |
|---|---|---|---|
| 1 | cover | `meta.title`, `subtitle`, `purpose`, `date`, `author` | title 38 pt, subtitle 20 pt, purpose 16 pt (own object), date + author 13 pt |
| 2 | start guide 「這份簡報的路線」 (2+ sections) | `sections[].heading`, `summary` | kicker `導覽`; table 節 / 這節在回答; no takeaways (goal: choose where to look) |
| 3.. | per section, one or more slides | `sections[i]` | kicker `第 i 節`; title = heading; description = `summary` (own object, first slide only); blocks top to bottom |
| .. | section continuation | the blocks that did not fit | title `<heading>（續）`, no description |
| .. | section closing box | `takeaways` | box 「本節重點」 on the section's LAST slide (own slide `（續）` when it does not fit) |
| n-3 | end overview 「全貌：帶回去用」 (2+ sections) | `meta.purpose`, `sections[].heading`, `takeaways` (`summary` when none) | kicker `全貌`; description = 讀完能做到 + purpose; numbered steps map, one item per section (goal: take back to work) |
| n-2 | 詞彙 (1+ slides) | `glossary` | table: 詞彙 / English (only when any entry has `en`) / 說明; skipped when no glossary |
| n-1 | 出處 (1+ slides) | `refs` | table: 出處 / 說明 / 連結 (only when any ref has `href`; plain text, no hyperlink); skipped when no refs |
| n | colophon 「版本與來源」 | `meta.source_note`, `date`, `author` | three labelled lines |

Appendix slides carry the kicker `附錄`. Page numbers (`k / N`, slide 2 on) are stamped by a post-pass from slide order.
Core properties: `title`, `author`, `language`, and `keywords = "sections=<n>"` (independent section count the
structure gate checks the slide count against; the stamp step later fills `content_status` / `comments`).

## Block -> shape mapping

Shape names are the content key: `<section id>.<block index, 1-based>.<type>` (+ `-bg` for decoration, `.step<k>`,
`.metric<k>`, `.figcard<k>`, `.takeaways<k>`); appendix tables are `glossary.table` / `refs.table`.
Exact names `kicker`, `title`, `description`, `caption`, `page-number`, `cover-title|sub|purpose|meta` are the
vendored type audit's floor keys and must not be renamed.

| block | shape(s) | tier (pt) |
|---|---|---|
| para | one text object, body, 1.5 line spacing | body 15.5 |
| bullets | one text object, real bullet characters (`a:buChar`) with a 0.32 in hanging indent | body 15.5 |
| steps | 2-4 short steps: numbered flow boxes with arrows (flat connectors); otherwise a vertical numbered list (round badge + title + text) | box title 18 / text 15; list title 18 / text 15.5 |
| table | native pptx table (`L.table`): header row, zebra, first column bold; optional 12 pt caption above; columns weighted by natural text width | 13-15 (searched inside the tier) |
| figure | picture (aspect MEASURED with PIL), 12 pt caption under it, figure card to its right: 「圖中呈現」 `shows`, 「未畫出」 `not_drawn` | card 15, caption 12 |
| callout | filled box with a colour bar and a 19 pt bold title (default 重點 / 備註 / 注意 when `title` is absent); key = blue tint, note = grey, warn = orange tint | title 19 / body 15.5 |
| metrics | number cards, up to 4 per row: value 32 pt + unit 18 pt, label 15.5 bold, note 14 | 32 / 18 / 15.5 / 14 |
| quote | grey box with an accent bar, text, `—— source` line | 15.5 / 14 |
| takeaways | white box with an accent rule, heading 「本節重點」, bullets in up to 3 columns | 19 / 15.5 |
| code (explainer/2) | light-fill rectangle (`F1F3F5`, thin line) `<id>.<n>.code-bg` + one Consolas text box `<id>.<n>.code`, one paragraph per source line, 1.15 line spacing; optional 12 pt caption above the box. Own text box, NOT `L.block`: `block()` may insert soft breaks after clause marks, so code text is emitted character for character (tabs, leading spaces, blank lines kept; only a trailing newline is dropped). `lang` is not drawn | 14 (fixed) |

**Code block fit rule (decision, stated):** the size is FIXED at 14 pt, the body floor, never searched or shrunk; a line longer than the box (about 105 Consolas characters) WRAPS visibly inside it. A block taller than the room left moves whole to a continuation slide, and one taller than a slide is split BY SOURCE LINE (no line is cut; a very long wrapped line stays whole). The estimator is the vendored width model (`_est_w_in`, Latin 0.55 em = Consolas) with the 1.04 safety factor and the vendored 1.3 x line-spacing pitch. The structure gate skips the `[[g:`-marker scan on shapes named `*.code` (a literal marker-like string in code is the author's text).

Inline markup is rendered from `common/inline.py` tokens only: `**bold**` -> bold run; `[[m:words]]` -> bold run (a deck has no highlighter); `[[g:id]]` -> the glossary
TERM in bold; `[[r:id]]` -> `〔label〕`; `[[s:id]]` -> the target section's heading. Table cells and titles reach the
vendored helpers as `**bold**` strings produced FROM tokens (never from the raw text).

Speaker notes, every slide (P1): `圖種：<kinds>` / `這頁回答：<question>` (+ the glossary terms and refs the slide
uses). Text-only slides say why (「文字（概念說明，沒有可比較的數值或結構）」). The question is the section `summary`
(or `<heading>是什麼`).

## Overflow rule

Blocks are measured with the vendored estimators (`est_h`, `_row_h`) and stacked with a 0.22 in gap down to y = 7.0 in
(the page-number band starts there).

1. A block that does not fit the remaining height, but would fit a fresh slide, moves WHOLE to a new slide
   `<heading>（續）`.
2. A block bigger than a whole slide is split: paragraph by sentence (`。！？`), bullets / steps / metrics by item,
   table by row (header repeated; at least 2 rows per fragment). A split steps list continues numbering, vertical form.
3. A figure is elastic: it shrinks (not below 1.8 in tall) to the room left, else moves to a new slide.
4. An unsplittable block bigger than a slide (a callout of 40 lines) is placed anyway and recorded in
   `render.FINDINGS_LAST` as `overflow`; the geometry gate then fails the build — loudly, never silently.
5. Font search steps INSIDE a tier and never below its floor (body 14, table 13); a page that only fits below the
   floor is split, never shrunk (P5).

`render.FINDINGS_LAST` (also printed to stderr as `pptx-explainer WARN {...}`) holds `orphan` (estimated last line
<= 8 chars), `fit`, `title-wrap`, `overflow` findings of the last render. They are WARN output, not gates: where a line
breaks is known only to PowerPoint.

## Provenance

Upstream asset: `<projects>/AssetVault/assets/pattern-template/python/pptx-deck-builder/` (README pitfall table 1-17 +
layout layer P1-P5). `vendor/` holds BYTE-IDENTICAL copies, never edited here (`deck_layout` imports `deck_builder`
by module name; `render.py` puts `vendor/` on `sys.path` and refuses to run if either module loads from elsewhere).
Pulled 2026-10-09, `deck_builder.py` again 2026-12-22; the test `test_vendored_files_match_recorded_sha_and_asset` compares these shas with the files
and with the asset.

Shas are of the LF-normalised bytes (`~/.claude` pins `*.py` to LF and eol-sync rewrites working-tree endings
after a commit, which is not an edit). The CRLF copies as pulled hashed 93f812ab… / a7c97690….

| file | sha256 (LF-normalised) |
|---|---|
| vendor/deck_builder.py | c748b5b70d44cf88ab17b5476b3e4647da68ffa9d6b8e8b266467db6a51f8ce0 |
| vendor/deck_layout.py | 63b63311cbfa6b0ea02684f00b3e1d67d8182444932c844f873d7179037d9bba |

A vendored copy is refreshed by copying the asset again, re-recording both shas here, and bumping the version.
Rulings that gain a GENERIC form in this carrier flow back to the asset (office-deck-deliverables "Shared layout code").

## Rules of `rules/office-deck-deliverables.md`

Implemented:

- Class and density declared (above). Per-slide P1 declaration in the notes, notes walked by the text gate.
- P3 flat: rectangles get an explicit fill and `shadow.inherit = False`; connectors get an empty `a:effectLst`.
- P5 tiers as the vendored constants; title and description are separate objects; body floor 14 (table 13, caption 11,
  kicker / page number 11.5) read back from the emitted file by `type_audit`.
- Body line spacing 1.5 and 6 pt between paragraphs (vendored `block`); height estimators multiply the pitch by it.
- CJK typeface (`a:ea` / `a:cs`) and `lang` on every run (vendored `_set_font`); text box side insets zeroed.
- Orphan-wrap handling as far as an estimator can: clause-break soft breaks, box narrowing, then a WARN finding.
- Picture aspect measured, never guessed. Shape names carry the content key (review loop, `pptx-review`).
- Page numbers from a post-pass. Speaker notes are part of the gated text.

NOT implemented (by design or deferred):

- **Visual acceptance** (COM render read page by page) and **line-start check**: manual,
  `python -X utf8 ~/.claude/tools/pptx-line-start/line_start.py <deck>` and a PowerPoint COM PNG export.
  No gate here needs PowerPoint.
- **P3 colour count** (`tools/pptx-presentation-gate/presentation_gate.py`) is not run by the build; a slide with a
  warn and a key callout can carry blue and orange tints together.
- **P4 sample page first**: a process step for the author, not something a carrier can do.
- **pptx-edit-headroom**: the deck is a rebuilt artifact, not an editable one (hand edits are caught by the stamp).
- **Bottom References strip, file:// link gate, per-family term/value gates**: no literature strip (refs are inline
  `〔label〕` + the 出處 slide), no hyperlinks are emitted, no canonical-term set exists for explainer content.
- **Table cell line spacing is 1.25** (vendored `L.table`), below the 1.5 body ruling; callout / quote / card sub-lines
  use 1.15-1.25. Inherited from the asset, not re-ruled here.
- **Producer-side unread-key check**: every schema field is rendered except `meta.audience` (an author-side
  declaration; NO mechanism checks that audience-class text is free of paths / ids / gate counts — that stays a
  reader check), `refs[].href` (shown as plain text) and `code.lang` (a label for the HTML carrier; not drawn here). A new schema field is NOT rendered until this
  file's mapping and `render.py` are extended.
- `lang` is the vendored fixed `zh-TW` (+ `altLang en-US`) whatever `meta.lang` says; harmless for Latin text, wrong
  kinsoku for a non-CJK deck. `meta.lang` only reaches the core properties.

## Gates (`gates.py`, run by `build.py` after the render, before the stamp)

| gate | rules on | fails when |
|---|---|---|
| `type_audit` | vendored `deck_layout.type_audit` on the emitted file, plus an instrument check | any run below its tier floor; a text run with no explicit size; zero runs read (instrument blind) |
| `structure` | slide count against `keywords = sections=<n>`, text, notes | slides < 1 + sections; `[[` in any text frame, table cell or notes; a slide without a notes declaration (`這頁回答`); distinct `第 n 節` kickers != sections; marker missing |
| `geometry` | stored shape geometry | a shape outside the slide or in the page-number band; two content shapes (text / picture / table) overlapping. Stored boxes only: a table that auto-grows in PowerPoint is not seen |

A gate never raises: an exception becomes `(name, False, reason)`. Controls (positive = known violation must fire,
negative = clean golden sample must pass) live in `tests/test_pptx_explainer.py`: 9 pt run, leftover marker (text, table
cell, notes), missing declaration, dropped slides, overlap, off-slide, garbage file; plus a 13-slide long-content deck
that must split, repeat table headers, lose nothing, and still pass every gate.

Run: `python -X utf8 -m unittest discover -s ~/.claude/tools/carriers/pptx-explainer/tests -v`

## Known blockers and limits

- **Stamp (resolved 2026-10-09, before v1 shipped)**: python-pptx caps each core property at 255 characters, and the
  first stamp (one JSON in `comments`, 273 chars) raised `ValueError: exceeded 255 char limit`. `common/stamp.py` now
  splits the stamp: `identifier` = content_sha256, `category` = body_sha256, `comments` = the other fields — full-length
  hashes, no truncation. `test_end_to_end_build_and_stamp` runs (no skip) and `build.py selftest` passes the pptx
  hand-edit and stale controls. The body hash is stable across the core-properties save (checked inside `apply`).
- Estimated heights are deliberately tall (a calibrated bias); PowerPoint may draw a block shorter, never meant to draw it taller.
- Table row heights are stored at ~1.01 of the estimate; a boundary cell that wraps grows into reserved space.
- The vendored estimators know nothing about a hanging indent; the figure card therefore uses a label column and a text
  column instead of a hanging paragraph.

## Version and change log

<!-- doc-contract: changelog per=change -->

Version: **9**

Change log
- v1 2026-10-09 — first build: cover, section slides with overflow continuation, takeaways box, glossary / refs /
  colophon slides, all eight block types, speaker-notes declarations, gates `type_audit` / `structure` / `geometry`,
  vendored pptx-deck-builder (shas above).
- v2 2026-11-04 — consumes `explainer/2`; new block `code` (Consolas 14 pt, light fill, wraps visibly, splits by source
  line, literal text, see "Code block fit rule"); `structure` gate skips the marker scan inside `*.code` shapes; slide
  notes label such a slide 「指令（原文照錄）」. Tests: literal exact in the deck plus a mutant that tokenises inline markup
  (must fail the same check), long-line wrap, 60-line split, explainer/1 fixture still passes every gate.
- v3 2026-11-16 — two menus from existing fields, no schema change (user ruling D4, R24 cross-domain borrow): a
  start guide slide after the cover (route table, no answers) and an end overview slide before the glossary
  (purpose in the description, every section's takeaways as a numbered map), both only for 2+ sections. Golden
  sample 9 -> 11 slides. Tests: guide carries no takeaway, overview carries every takeaway, one-section content
  builds neither (sample (1,1) vs (0,0)).
- v4 2026-12-02 — consumes `explainer/3`; block `walkthrough` becomes one slide per step of every scenario, in
  reading order (kicker 「第 n 節　逐步看」, title 「<scenario>：第 n 步」). The picture is the step as the AssetVault
  step-player draws it (`common/walkthrough.snapshots`, PNG, `descr` = `alt`); a choice reads 「label → 第 n 步」, an
  end carries its verdict, the evidence word sits under the text; notes carry `alt` and the caption. Layout: the one
  of side by side (figure 60 % width) and stacked (figure over full-width text) that shows the figure wider. Flow
  blocks before and after the walkthrough paginate as usual (the later group titled 「（續）」). Golden sample
  11 -> 20 slides (section `walk`: 1 + 8 step slides). Tests: one picture per step, slide count.
- v5 2026-12-19 — consumes `explainer/4` (a glossary row may carry `ref`, a term-store CiteKey). `build.py` resolves
  it through `common/termref.py` before render, so this carrier reads a `gloss` that holds the store's definition; no
  render code changed. Test `html-explainer/tests/test_termref.py::test_pptx_shows_the_store_definition`.
- v6 2026-12-19 — `common/termref.py` review fixes (see html-explainer v23): a store definition holding TeX is not
  copied, the row's own `gloss` is kept; derived stores come from the registry's L3 layer. No render code changed.
- v7 2026-12-22 — `common/termref.py`: a missing term-store reader no longer fails a deck whose glossary has no
  `ref` (see html-explainer v25). No render code changed.
- v8 2026-12-22 — consumes `explainer/5`: the key phrase `[[m:words]]` is a bold run in text, table cells and
  callouts. Measured before: v7 printed the raw marker, and with only the shared parser taught it failed with a
  KeyError, so the bold is this carrier's own rule, not a fallback that came for free. Test `tests/test_mark_deck.py`.
  A walkthrough's `caption` now reaches the slide notes through the same parser (8320ef2; it was copied raw, and a
  marker in it failed the structure gate).
- v9 2026-12-22 — vendored `deck_builder.py` refreshed: only the PowerPoint sample in its head comment changed (a bare
  `Quit()` closed every deck the user had open; AssetVault v4.4.28). No code changed, the output is the same.
- 2026-10-09 fix(carriers): close the review findings on stamp, validation and build（改到的段落：Rules of `rules/office-deck-deliverables.md`） — 機械補記（fallback-record 2026-12-20；commit 77fe6f7；來源：該 commit 的訊息與差異）
- 2026-10-09 fix(carriers): compare vendored copies line-ending-normalised（改到的段落：Provenance） — 機械補記（fallback-record 2026-12-20；commit d5c4c28；來源：該 commit 的訊息與差異）

## Maintenance

Any edit to this folder: bump the registry row `version`, add a change-log line here, and
`python -X utf8 ~/.claude/tools/carriers/build.py selftest` must pass. Also re-run the unit tests above.
review-when: `rules/office-deck-deliverables.md` changes a P-rule or a type tier, or the AssetVault `pptx-deck-builder`
asset gains a measured pitfall fix (the registry row carries the same trigger).
