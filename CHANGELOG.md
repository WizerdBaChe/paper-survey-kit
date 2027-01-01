# Changelog

All notable changes to this repository. Versions follow semantic versioning: minor = new capability,
patch = fix.

## [1.4.0] - 2027-01-01

New capability: a written self-consistency read. A reader who did not write the document checks whether its numbers,
figures and citations agree with each other and with their sources, across seven kinds of question; no tool enforces it.
The shipped files move to origin commit `290d591b4` (35 files of `reference-impl/` changed against v1.3.0, 14 added).

### Added

- `references/writing-norms/self-consistency.md` (the read) and `claim-reach.md` (what a claim asserts, limitation vs
  defect), which it points to. `paper-distill` asks kinds 1, 2 and 4 at `full` depth, and at any depth when a number from
  the paper will be used; `paper-story` calls for one read of the finished talk against the paper.
- `paper-distill`: 14 figure types in the figure-reading table (semiconductor and optics plots).
- Carriers: `explainer/5`, `[[m:words]]` marks a key phrase (a highlighter stroke on a page, bold in a deck).
- `hooks/_lib/page_browser.py`: page checks and screenshots open the installed Google Chrome, and fall back to
  Playwright's bundled browser with one line on stderr.
- `tools/pptx-render/pptx_render.py`: how `lab_deck.py` ends PowerPoint.

### Fixed

- Page-fill gate at phone width: content-visibility chapters are laid out and folded `<details>` opened before the width
  is read; squeezed text is measured there too; a page whose stylesheet was lost reports no width instead of a wrong one.
- `lab_deck.py` quits PowerPoint only when it is hidden and holds no presentation.
- Carriers: a stamp that is not an object reads as a broken stamp instead of crashing; a walkthrough's `alt` is a plain
  field.
- Carriers (`html-explainer` v29): a link inside the page jumps without the scroll animation, which stopped short on long
  pages; Backspace returns to the chapter and offset it left.

### Changed

- The example run, the survey demo pages and the README pictures are those of v1.3.0, not rebuilt (their pages carry
  the stamp of `html-explainer` v26).
- One shipped test is edited: the key-phrase stroke test reads the stroke after scrolling back to it, because installed
  Chrome 159 holds the transition of an off-screen chapter and the test reported a failure there (E19).
- Declared edits: E18 to E25 and R14 are new (`docs/BUILD-SPEC.md` §9).

## [1.3.0] - 2026-12-22

New capability: page looks, slide-only papers in a survey, a deck reader and a side column. The shipped files move to origin
commit `5b116df2b` (25 files of `reference-impl/` changed against v1.2.0, the last published version, and 10 added).

### Added

- Carriers: two page looks for `html-explainer`. `article` (new default, on a rice-paper ground) and `plain` (the look of
  v1.2.x); `build.py build --look plain|article [--ground xuan|grid|none]`, default in `look.json`. A page rebuilt in place
  keeps the look its stamp records.
- Carriers: `explainer/4`, a glossary row may carry `ref`, the id of an entry in an outside term store. The store reader is not
  shipped: `common/termref.py` builds ordinary rows and refuses a `ref` row with an error that names the missing reader.
- Carriers: a metric value written in plain digits rolls in when it is scrolled into view; the page text never changes.
- `paper-story`: `survey@2` adds `slide_sources`, papers known only from someone's slides. The survey page marks them `*` and
  says they were not deep-read; `lab_deck.py` refuses a survey that has them; `story_explainer.py --survey` WARNs on a
  comparison number that no source holds (INV-S3).
- `paper-story`: `scripts/deck_extract.py` reads someone else's deck into per-slide JSON, tables inside
  `mc:AlternateContent` and Office Math text included.
- `paper-story`: with more than three tiles a ten-papers page stacks the rest in a right column beside a 6.5 in table
  (`references/formal-deck.md` §6); three tiles or fewer keep the layout of v1.2.x.
- Page-fill gate: WARN `defect_squeezed_text_block`, text that a long neighbour squeezes to a few characters per line, with a
  known-bad and a known-good fixture.
- `examples/survey-demo/`: a fictional three-paper comparison (one deep-read run, two slide-only papers).
- README pictures of the survey page and the walkthrough block.
- `verify/run_controls.py`: K5c (`survey.py`), K5d (`deck_extract.py`) and K9 (the survey demo, two-sided). The self-tests of
  K1–K5 run side by side.

### Fixed

- Carriers: a short table column holding Chinese text no longer breaks after every character beside a long column.
- Carriers: long links in the references wrap, and a long term no longer squeezes its definition in the quick-reference rail.
- `paper-story`: the density step no longer ends a clause after `Fig.` or `ca.`, or inside brackets; surnames keep their
  particles (`van der Waals`).
- Page-fill gate: a row of mixed font sizes is no longer read as a second line.
- Example deck, slide 6: one goal text ran 0.1 in over its box in PowerPoint (gate L10, run on the example for the first time).

### Changed

- The example run (`paper-explainer.*`, `story-gates.txt`, `lab-deck.pptx`) and every README picture are rebuilt with this
  version. The deck now has 18 slides (a Relations slide that says there is no data).
- Declared edits: E14 shrank, E15, E16, E17, R12 and R13 are new (`docs/BUILD-SPEC.md` §9).

## [1.2.1] - 2026-12-11

Cut but never published; its fixes reach readers with v1.3.0.

Fixes only, so a patch. The shipped files move to origin commit `5803604` (three files of `reference-impl/`
changed against v1.2.0, none added).

### Fixed

- `paper-distill`: `scripts/test_library_naming.py` skips its junction fixture where `cmd` does not exist; on
  Linux it raised `FileNotFoundError` before its own return-code check, so K5b reported an error instead of a
  skip (outside cold run on Ubuntu 24.04, 2026-12-11).
- `paper-story`: S11 (coverage) no longer stops on a text-route unit (`"page": null`, a `line`); such a unit is
  covered only by its section number or heading, never by a stamped page 1 (which let any p.1 locator cover
  every section). Section and figure ranges (`§16–§22`, `§3.1–§3.4`, `Figs. 2–4`) now expand like page ranges
  already did; `sections` (plural) is read like `sec.`. The selftest adds nine two-sided S11 cases. `SKILL.md`
  states the range rule.
- `paper-story`: a range tail is credited only when it is a range. An em dash, a reversed or mismatched-depth
  tail (`§4.2-1`), a tail past the cap (`Fig. 2-100`), a decimal (`Fig. 12-13.5 mm`) or a reversed number
  (`Table 2-1`), an upper-case letter (`14A`), a word (`14th`) or a dashed word (`14-fold`) now credits only the
  first number instead of a span; a lone lower-case panel letter may still end a range (`Figs. 12–14a`). Fifteen
  more two-sided selftest cases (found by three pre-release review rounds), including genuine ranges the tail
  rule must keep (`Figs. 12–14 and`, `Figs. 12-14a-c`, `§3.1–§3.4.`). `SKILL.md` states the tail rule.
- `verify/run_controls.py`: a K3/K4 failure caused by a missing chromium or Node.js prints
  `MISSING DEPENDENCY: <which>` instead of a bare `MISMATCH`; it still counts as not passed.
- `docs/EVIDENCE.md`: six `render_story.py` line references re-pointed (relines from v1.2.0: 6 moved, 0 lost;
  again after each of the two range-tail fixes: 6 moved, 0 lost).

## [1.2.0] - 2026-12-10

New capability: presentation profiles, survey pages and a walkthrough block; the shipped files move to the
origin's state of 2026-12-10 (origin commit `4e46f0a`: 32 files of `reference-impl/` changed against v1.1.0 and 15 added).

- `paper-story`: a presentation-profile registry (`references/presentation-profiles.md`, schema `story@7`,
  `presentation.profile`): `device`, `review`, `generic` live, `empirical-data` and `ml-pipeline` drafts. A slot the
  paper lacks is declared in `presentation.slots_missing[]` with a why, never filled by another figure. New gates
  S21 (Result numbers with the profile's conditions and evidence tags), S22 (an author adjective in the Conclusion
  cell needs a number or an author-claim marker) and S23 (every profile slot has a tile or a declared absence);
  `verify_story.py` reports them as V24–V26.
- Survey layer: `assets/survey.schema.json` and `scripts/survey.py`; `lab_deck.py --survey` adds a selection page and
  a comparison page to the `default` venue and puts both in the notes of `lab-meeting` (gate L15); gate L16 WARNs on
  a comparison number that does not occur in its paper's `story.json`; `story_explainer.py --survey` builds a survey
  explainer. `references/formal-deck.md` gains the survey rows of §7 and a new §8 (the class-B deliverable statement).
- Carriers: `explainer/3` adds a `walkthrough` block (one SVG and a step list; `common/walkthrough.py`,
  `common/walkthrough_model.js`, `common/vendor/step-player/`, a gate test and a sample figure), `common/asset-choices.json`
  and `tools/carriers/HOSTS.md` (host-embed contract HE-1..HE-10). The walkthrough data check runs in Node.js, so
  `node` is now needed by `build.py selftest` (see the dependency note in `docs/DEVELOPER.md`).
- Page-fill gate: an `article-column` class (one fixed-measure reading column) with a known-good and a known-bad
  fixture; `paper-distill/references/figure-reading.md` gains device-measurement rows.
- Declared edits: E9's `SKILL.md` anchor and E10 dropped (the origin no longer carries those strings); E14, R8 and R9
  added (`docs/BUILD-SPEC.md` §9); rule counts R1, R2 and R6 follow the larger origin; the screen gains a `session-id`
  pattern; the overlay `formal-deck.md` adds §8 and the survey rows.
- Not changed: the example run is still the v1.0.1 build, so it shows no survey pages, relations or walkthrough.

## [1.1.0] - 2026-11-18

New capability: venue profiles, an author / group line and a relation layer in `paper-story`; the shared
tools move to the origin's state of 2026-11-18.

- `lab_deck.py --venue default|lab-meeting`: `default` is the full carrier (Key point strip, a Relations
  slide for the ten-paper page or a Relations page after Key points for a single paper); `lab-meeting` is the
  minimal one-page shape (no Key point strip, slogan and logic-chain turns in the speaker notes, no Relations
  slide). New gate L14 (WARN) checks both profiles; `formal-deck.md` §7 records the rules.
- Both venues print an author / inferred-group line beside the venue badge (source order: stated group, then
  the research graph labelled inferred, then nothing; never invented).
- New `scripts/relations.py` reads people / group / paper relations through `rg.py --json paper|relate`;
  `story_explainer.py` gains a 人物與關聯 section. The graph tool is **not shipped**: without it every relation
  view prints 「庫內無資料」 / "No data in the research graph" with the reason (status `unavailable`).
- `lab_deck.py`: the cover keeps nothing of a base deck's own cover (new gate L13, built on the new
  `scripts/lab_base.py`); blank-base decks have no template cover, so the five L13 selftest controls print
  SKIP there (declared edit E13) and a missing template folder no longer crashes the gate (fixed at the
  origin). The PowerPoint selftest cases print SKIP on any COM fault, not only when pywin32 is missing.
- `relations.py` reads the reparse-point flag with `getattr`, so the sibling-library walk no longer returns
  nothing on Linux or macOS (untested there).
- Shared tools: `explainer/2` schema (literal code block), copy-feedback button and a start guide / end
  overview in both carriers, page-fill-gate phone-width check, canvas class and the layout vocabulary file
  it reads (`tools/blank-space-gauge/layouts.json`), paper-distill text/JATS runs.
- Declared edits: E8 dropped (its anchor left the origin's SKILL.md; the slimmed file was re-screened); E12
  dropped (fixed at the origin); E9–E11, E13, E14 and token rules R6–R7 added (`docs/BUILD-SPEC.md` §9); the two "course notes" token rules dropped (strings gone).
- Not shipped on purpose: `references/field-test-history.md` and the machine-wide `class_census.py`
  (listed in `verify/unshipped_paths.txt`). The example run is the v1.0.1 build and is not regenerated, so it
  shows no Relations slide.

## [1.0.1] - 2026-11-03

- README image source pages declare a registered page class (`diagram` for the pipeline, `showcase` for
  hero and social card) instead of the unregistered `figure`.
- Social card: the licence line has its own style class instead of reusing the pill class at another size.
- `docs/DEVELOPER.md` explains why the page-fill gate does not apply to the fixed-size image canvases.
- No change to the skills, the demo run or any README picture (all PNGs regenerate byte-identical).

## [1.0.0] - 2026-11-03

First public release.

- `reference-impl/skills/paper-distill/` and `reference-impl/skills/paper-story/`: the two skills with
  their scripts, schemas and method references, de-identified (declared edits E1–E4, R1–R3 in
  `docs/BUILD-SPEC.md` §9).
- `reference-impl/skills/paper-story/references/formal-deck.md`: new template-free formal deck
  reference (O1); `lab_deck.py` defaults to a generated blank 4:3 base.
- `reference-impl/tools/carriers/` (html-explainer, pptx-explainer) and `reference-impl/tools/page-fill-gate/`.
- `examples/fictional-paper/`: a generated fictional paper with deliberate evidence gaps;
  `examples/library/Placeholder2026_wax-delay-bridges/`: a full worked run on it.
- `verify/run_controls.py`: acceptance controls K1–K8, each two-sided with both asserted values printed.
- README images regenerated by `docs/assets/build_assets.py`.
