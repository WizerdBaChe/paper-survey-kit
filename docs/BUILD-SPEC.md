# BUILD SPEC — paper-survey-kit: audit a paper's evidence, rebuild its story, present it

Audience: an agent (or a builder) who will install, adapt or rebuild these two capabilities. English.
The normative sources are the two skills under `reference-impl/skills/`; this spec is their contract
summary plus everything that is about the PACK (layout, environment, acceptance, declared edits).
Where this file and a `SKILL.md` disagree, the `SKILL.md` wins and this file has a defect.

## 0. What it is, in one paragraph

Two Claude Code skills that read one research paper in two different ways and share one run folder.
`paper-distill` judges the paper's EVIDENCE: IMRaD skeleton, a claim audit whose verdict words are
calibrated (provisional / leaning / hypothetical / withhold), figure cards that read the plot before the
prose, a writing-craft card, written as `cards.json` + a learning record. `paper-story` rebuilds the
paper's CONSTRUCTION: the axis (entry point, central claim, method choice, evaluation plan, presentation)
with a why on every item, the storyline as the authors told it, a drift table of where the telling
outruns the evidence (ten tell kinds, each row with a verbatim quote), and the key point as reusable
logic (a slogan plus bindings and warrants), written as `story.json`, then rendered to a practice
explainer page and, on request, a formal English deck on a template-free blank base. Every gate is a
script; nothing is judged by taste where a determinable check exists.

## 1. Components and who calls whom

| component | path | role |
|---|---|---|
| paper-distill | `reference-impl/skills/paper-distill/` | ingest (PDF / text / JATS → `source/`), probe (structure + anomalies), glossary, crop, units, verify_run, library |
| paper-story | `reference-impl/skills/paper-story/` | render_story (gates S1–S23 + explainer), story_explainer (story.json + cards.json → `explainer/1` content; `--survey` → a survey explainer), survey (reader of `assets/survey.schema.json`, shared by the explainer and the deck), deck_extract (someone else's PPTX → `deck-extract@1` JSON; `papers.json` is written from it by hand), verify_story (V1–V26, run by another session), lab_deck (formal PPTX, gates L1–L16, `--venue default|lab-meeting`, `--survey`), relations (`rg.py` reader for the people / group / paper relation layer; `unavailable` when `rg.py` is absent, which is the kit's normal state), lab_base (cover-picture helper) |
| carriers | `reference-impl/tools/carriers/` | `build.py`: content file `*.explainer.json` → stamped HTML (`html-explainer`) or PPTX (`pptx-explainer`); `check` says ok / unstamped / edited / stale; `explainer/3` adds a `walkthrough` block (one SVG, one step list; `common/walkthrough.py` + `common/vendor/step-player/`); `explainer/4` adds a glossary `ref` into an outside term store (`common/termref.py`; the store reader is not shipped, so a `ref` row is an error here and ordinary rows build); two looks, `article` (default) and `plain`, chosen by `--look` or `html-explainer/look.json`; `HOSTS.md` is the host-embed contract (HE-1..HE-10) for putting a component into an existing site |
| page-fill gate | `reference-impl/tools/page-fill-gate/` | measures how much of the viewport a built page fills (class `deck` / `document-long` / `article-column` / `canvas`), and at phone width whether the page overflows (folded `<details>` and skipped sections included) or squeezes text; two-sided fixtures |
| page browser | `reference-impl/hooks/_lib/page_browser.py` | the installed Google Chrome, headless, else Playwright's bundled browser; used by the renderer, `shot.py`, both carriers' checks and the fill gate |
| PowerPoint end | `reference-impl/tools/pptx-render/pptx_render.py` | `lab_deck.py` quits PowerPoint through `end()`, only when it is hidden and holds no presentation |
| writing norms | `reference-impl/references/writing-norms/` | `self-consistency.md` (a reader who did not write a document checks that its numbers, figures and citations agree with each other and with their sources; seven kinds; asked by `claim-audit.md` and `talk-conventions.md`) and `claim-reach.md` (what a claim asserts, limitation vs defect); written procedures, no script |
| machine roots | `reference-impl/hooks/_lib/roots.py` (+ `tree.py`, `hosts.py`) | reads `adapt/host.toml` or `HK_HOST_TOML`; every optional root may be `none` |

Call graph: `ingest.py` → run folder → (`probe`, `glossary`, `crop`/`crop_all`, `units`) → model authors
`cards.json` → `verify_run.py` → model authors `story.json` → `render_story.py` (gates, then
`story_explainer.py` → `tools/carriers/build.py build --carrier html-explainer`) → `verify_story.py` →
optional `lab_deck.py`. The two skills share `ingest.py`, `crop.py`, `library.py`.

## 2. Reading contract (normative; source: paper-distill SKILL.md, references/*.md)

- Read backwards: conclusion → abstract → figures → introduction → methods → body.
- Origin tag on every sentence: `[author]` (locator), `[verified]` (figure or table checked),
  `[inferred]`, `[assumed]`; numbers carry paper-measured / paper-simulated / re-derived / unverified.
- What a figure SHOWS comes from the rendered image (a crop or a page image), never from its caption alone.
- A locator or 「無法定位」 on every load-bearing statement; quotes verbatim.
- Verdict words are calibrated (`references/claim-audit.md`); `paper-story` quotes them, never invents its own.
- Self-built baselines are `self-eval`; positive-only experiments are `one-sided` and cap a mechanism claim at hypothetical.
- Premises are listed (`core.assumptions[]`), not absorbed.

## 3. Story contract (normative; source: paper-story SKILL.md, references/*.md)

- A why on every step: `axis.*.why`, `storyline[].why`, `logic.chain[].warrant` non-empty (S2 FAIL);
  a why that restates the what is empty.
- The key point is abstracted logic, not a summary: a slogan (`logic.keypoint`, no material names, no
  numbers) + a narrative reading (`keypoint_description`) + `bindings[]` mapping each role to this paper (S15).
- Every drift row carries the paper's own words in `quote`; S10 finds each quote verbatim in `source/paper.txt`.
- Coverage: every section, figure and table of `source/structure.json` is cited or named in `coverage.skipped[]` with a why (S11); every probe anomaly is classified (S12); the ten-kind drift checklist is declared found / none (S13).
- Presentation profile (schema `story@7`, `references/presentation-profiles.md`): each paper declares one profile (`device`, `review`, `generic`, plus the drafts `empirical-data` and `ml-pipeline`; undeclared @7 = `generic`, @6 = `device`) that sets the tile order, table labels, the conditions a Result number must carry and the allowed evidence tags; a slot the paper lacks is declared in `presentation.slots_missing[]` with a why, never filled by another figure (S21–S23).
- A multi-paper survey (`assets/survey.schema.json`) adds a selection page and a comparison page to the default deck venue and puts both in the notes of the minimal venue (L15); a comparison number must occur in its paper's `story.json` (L16). Under `survey@2` a paper known only from someone's slides is listed in `slide_sources`: the survey page marks it `*` and says it was not deep-read, and `lab_deck.py` refuses the survey.
- Two product classes, never converted into each other: class A `paper-explainer.html` (practice,
  readable, not presentable), class B `lab-deck.pptx` / `lab-onepage.pptx` (formal, English slides,
  explicit request only; `references/formal-deck.md`).

## 4. Run folder contract

`<PAPER_DISTILL_HOME>/<FirstAuthor><Year>_<slug>/`: `source/` (paper.txt with page markers, pages/pNNN.png,
images/, figures.json, structure.json, glossary-candidates.json, crops.json, units.json), `figures/`,
`cards.json` (schema `assets/cards.schema.json` in paper-distill), `reading-record.md`, `story.json`
(schema `assets/story.schema.json` in paper-story), `narrative-record.md`, `paper-explainer.explainer.json`
→ `paper-explainer.html`, `story-gates.txt`, optional `lab-deck.pptx`. The worked example is
`examples/library/Placeholder2026_wax-delay-bridges/`.

## 5. Gate design (applies to every gate here)

- A gate rules only on what it can determine; anything else is a WARN with its reason, never a veto.
- Two-sided calibration: each gate family has a selftest with a known-good input that must pass and a
  known-bad input that must fail (`render_story.py --selftest`, `lab_deck.py --selftest`,
  `build.py selftest`, `test_fill_gate.py`, `glossary.py --selftest`, crop.py's known-bad crop, ingest's
  caption control).
- The renderer persists the deck / page BEFORE its gates run; gates read the emitted file.
- `verify_story.py` and `verify_run.py` are run by a different session than the author.

## 6. Build order that worked

ingest → probe → glossary → crop_all → units → cards.json → verify_run → story.json → render_story →
verify_story → (lab_deck). N3 (logic extraction) only after the axis exists: extraction before the axis
produced summaries twice in the origin's calibration.

## 7. Acceptance (`verify/run_controls.py`; every line prints both asserted values)

| id | what | must pass | must fail |
|---|---|---|---|
| K1 | paper-story renderer selftest | `render_story.py --selftest` → SELFTEST PASS | (its own injected defects inside) |
| K2 | formal deck selftest on the blank base | `lab_deck.py --selftest` → SELFTEST PASS | (injected layout defects inside; the five L13 template-cover controls print SKIP on the blank base; the venue, byline and Relations controls run with no research graph) |
| K3 | carriers selftest | `build.py selftest` → ALL PASS (asset comparison UNDETERMINED without the upstream asset) | hand-edit / stale controls inside |
| K4 | page-fill gate | `test_fill_gate.py` → PASS | known-bad fixtures inside |
| K5 | glossary, survey, deck reader and paper-distill unit tests | `glossary.py --selftest`, `survey.py --selftest`, `deck_extract.py --selftest`, `pytest test_*.py` | (negative cases inside) |
| K6 | example run: evidence audit | `verify_run.py` on the shipped run, 0 FAIL, V2 PASS | the same run with one quote altered → V2 WARN "not found verbatim" (WARN by design: a PDF text layer can be incomplete) |
| K7 | example run: story gates | `verify_story.py` on the shipped run, 0 FAIL | one `why` emptied → FAIL; one drift quote altered → FAIL |
| K8 | fictional paper is reproducible | `make_paper.py` twice → same text layer sha256 | — |
| K9 | survey demo | `story_explainer.py --survey --no-build` on `examples/survey-demo/` → the shipped content file, no WARN | one comparison number altered → WARN INV-S3 naming it |

Visual acceptance (the explainer page and the deck as a person sees them) is a human check: see
`docs/DEVELOPER.md` 人工驗收.

## 8. Adapt to your environment (re-check before trusting)

- **Roots:** `hooks/_lib/roots.py` raises when no host file exists. Either copy `verify/host.toml` to
  `<config home>/adapt/host.toml` or set `HK_HOST_TOML`. Set `PAPER_DISTILL_HOME` to your paper library.
  The origin keeps its library inside a notes vault (`<NOTES_VAULT>/literature/PaperSurvey`) with a vault
  lint (`kv-lint.py`, not shipped); paths written `<PAPER_HOME>`, `<NOTES_VAULT>`, `<projects>`, `<share>`,
  `<work>`, `<media>` in the docs are the origin's folders.
- **Vault contract:** the skills ask that every `.md` in a run carries the origin vault's card frontmatter
  and passes its lint. Without a vault, keep the frontmatter or drop the rule; nothing in the scripts needs it.
- **Formal deck:** `lab_deck.py` defaults to `--base blank` here. With your own template, put two
  title-only decks in `<PAPER_HOME>/_templates/` and pass `--base template` (`references/formal-deck.md` §1).
  `--render` needs Windows + PowerPoint (COM).
- **Relation layer:** `scripts/relations.py` finds `tools/research-graph/rg.py` three folders above its own
  (`<config home>/tools/research-graph/rg.py`) and calls `rg.py --json paper|relate`; `PAPER_STORY_RG=off`
  disables it. The graph tool is not shipped; absent, the status is `unavailable` and the views print
  "No data in the research graph" with the reason. Supply your own `rg.py` answering both queries to enable it.
- **Not shipped, referenced by the docs:** the origin's AssetVault (upstream of the carriers' vendor files
  and of the deck shell; `render_story.py --check-shell` compares against it), Retort & Rove (a reader of
  `units.json`), the origin's `rules/*.md` and `ops/` files cited in provenance lines.
- **Language:** class-A output is Traditional Chinese with English terms inline; slide text is English.
  Change the language in the content you author; the gates measure CJK-equivalent lengths.

## 9. Declared edits relative to the origin (everything else is byte-identical)

Origin = the author's `~/.claude` at the release date. `reference-impl/` keeps the origin's layout.
Not shipped: `paper-distill/evals/*` and `paper-story/evals/*` except the four control fixtures the code
reads, `paper-distill/archive/`, `carriers/samples/built/`, `__pycache__`, `paper-story/references/field-test-history.md`,
the origin's template reference of `paper-story/references/` (replaced by the overlay), `page-fill-gate/class_census.py`, the research-graph tool the relation layer reads (`tools/research-graph/`), and the term-store reader of `explainer/4` with its stores and its test (`tools/lexical-authorities/`, `tests/test_termref.py`), the notes and tests beside the PowerPoint helper (`tools/pptx-render/README.md`, `test_render.py`), and the other writing-norm files of the origin (`paragraph-plan.md`, the clean-room record).
From `tools/blank-space-gauge/` only `layouts.json` ships (the fill gate's canvas class reads it). The list of unshipped origin
paths is `verify/unshipped_paths.txt`.

| id | where | what changed |
|---|---|---|
| E1 | `skills/paper-story/scripts/lab_deck.py` | the cover's advisor default is empty; `--base` defaults to `blank`; the comment naming the decks the origin's blank bases were derived from, and their folder, is replaced by a neutral line; a template logo's name is generalised; the default presenter name is `Presenter` |
| E2 | `skills/paper-story/SKILL.md`, `skills/paper-distill/references/design-rationale.md`, `skills/paper-story/references/talk-conventions.md`, `skills/paper-story/references/logic-extraction.md`, `tools/page-fill-gate/README.md`, `skills/paper-story/scripts/pptx_helpers.py`, `tools/carriers/pptx-explainer/vendor/deck_builder.py` | the name of the origin's research group and its project is replaced by "the presenter's own project" / "研究專案" / "an earlier research project" (dates kept) |
| E3 | `hooks/_lib/roots.py` | an example folder in a docstring generalised |
| E4 | `tools/carriers/pptx-explainer/CARRIER.md` | the recorded sha256 of `tools/carriers/pptx-explainer/vendor/deck_builder.py` recomputed after E2 |
| E5 | `skills/paper-story/references/logic-extraction.md`, `skills/paper-distill/references/design-rationale.md` | two portability examples no longer name the origin research project's subject or its evaluation criteria ("another substrate's micro-mirror process", "your own project's choice"); the user's field is stated generically |
| E6 | `skills/paper-story/references/talk-conventions.md`, `skills/paper-story/references/presentation-formats.md`, `skills/paper-story/assets/story.schema.json` | every example sentence quoted from a labmate's talk notes is replaced by an invented sentence in the same register (the fictional paper's domain); the patterns, counter-examples and rules are unchanged and the file says so; a reference-deck folder name, a private analysis note's path and file name, and an opaque criterion id are removed |
| E7 | `skills/paper-distill/references/reading-method.md` | two provenance rows keep their sources (a public resource site, a public post) but drop the private file paths |
| E8 | (dropped at v1.1.0) | the anchor it edited no longer exists in the origin's SKILL.md (the field-test history moved to an unshipped reference); the slimmed SKILL.md was re-screened instead |
| E9 | `skills/paper-story/scripts/lab_deck.py`, `skills/paper-story/scripts/relations.py` | a template journal logo's name is generalised; the nickname of the origin's base decks becomes "lab base deck"; a session id inside a ruling's provenance is removed (dates kept). The third occurrence, in `skills/paper-story/SKILL.md`, left the origin by v1.2.0 and its edit was dropped |
| E10 | (dropped at v1.2.0) | the origin's `page_classes.json` census root list now holds environment tokens instead of the owner's work folders, so the kit copy needs no edit |
| E11 | `skills/paper-story/scripts/lab_base.py` | the base-deck nickname and a template logo's name in its docstring and one function docstring are generalised; the user-ruling quote becomes a neutral sentence |
| E12 | — | dropped before the v1.1.0 tag: the `cover_gate` `TypeError` with no template folder is fixed at the origin, so the kit copy needs no edit |
| E13 | `skills/paper-story/scripts/lab_deck.py` | the five L13 selftest controls print SKIP, not BAD, when the gate has no template cover to compare against (`--base blank`) |
| E14 | `skills/paper-story/SKILL.md`, `tools/carriers/HOSTS.md` | v1.2.0 (before R10 rewrote the host table): the origin research group's name where a venue sentence breaks across a line is dropped from the sentence; the school's name and its notes site's folder in the host list become "a course-notes site" / `<course-notes>`. The third file, `asset-choices.json`, left the edit at v1.3.0: the origin removed that ruling note |
| E15 | `skills/paper-story/SKILL.md`, `skills/paper-story/assets/survey.schema.json`, `skills/paper-story/scripts/lab_deck.py`, `skills/paper-story/scripts/survey.py`, `skills/paper-story/scripts/deck_extract.py` | v1.3.0: comments, docstrings and one test string that named whose slides or decks prompted a feature now say what they are ("someone else's deck", "two reference ten-paper decks"); behaviour and dates unchanged |
| E16 | `tools/carriers/html-explainer/look.json`, `tools/carriers/html-explainer/CARRIER.md` | v1.3.0: the session ids in the default-look ruling and in one back-filled history line are removed, dates and ruling kept |
| E17 | `skills/paper-story/scripts/relations.py`, `skills/paper-story/scripts/lab_deck.py` | v1.3.0 review: a published author's name used as the example of a two-word surname becomes an invented one, in the comments and in the self-test |
| E18 | `references/writing-norms/self-consistency.md`, `references/writing-norms/claim-reach.md` | v1.4.0: the pointer to the origin's design and trial records becomes "not shipped"; a sentence about one deck trial keeps its counts and drops what the trial was on; the clean-room record is named as not shipped; three consumer rows that point into the origin author's course site and notes vault are removed |
| E19 | `tools/carriers/html-explainer/tests/test_mark.py` | v1.4.0: the key-phrase stroke test reads the first stroke after scrolling back to it, and asserts at load that it was marked drawn: installed Google Chrome 159 holds the transition of a chapter scrolled off screen (11.6% until it is on screen again), Playwright's bundled Chromium 151 does not. The test's controls are unchanged; the origin still has the old read |
| E20 | `tools/carriers/README.md`, `tools/carriers/html-explainer/tests/test_html_explainer.py` | v1.4.0 review: the site prefix of an example term key, which was the school's short name, becomes `course`; the screen also matches the short name in lower case |
| E21 | `tools/page-fill-gate/README.md`, `tools/page-fill-gate/page_classes.json` | v1.4.0 review: a folder of the author's website is dropped from the census skip list and from its explanation |
| E22 | `skills/paper-distill/references/writing-craft.md` | v1.4.0 review: a pointer into an unshipped reference is removed; the step says what to answer on its own |
| E23 | `references/writing-norms/claim-reach.md`, `references/writing-norms/self-consistency.md` | v1.4.0 review: each says that a named path not in the kit is the origin's own and not shipped; the audience-fit record shape is marked so; an anecdote in one bullet that cannot be followed from outside is dropped |
| E24 | `hooks/_lib/page_browser.py`, `tools/pptx-render/pptx_render.py`, `tools/carriers/schema/explainer-1..5.schema.json` | v1.4.0 review: unshipped paths marked "not shipped"; the sentence about PowerShell scripts is reworded to agree with the sample in `pptx_helpers.py`, which calls `Quit()` only on a hidden, empty PowerPoint |
| E25 | two fixtures of `tools/page-fill-gate/fixtures/` | v1.4.0 review: a lab-room placeholder that named an institute becomes a neutral one of the same length; both fixtures keep their verdicts |
| R14 | `tools/page-fill-gate/**` | v1.4.0: a proposal file's name with the school's course site, and the name of that notes site in two places, become "a site proposal" and "一個課程筆記站" |
| R13 | `tools/page-fill-gate/**` | v1.3.0 review: page routes, a sub-site label and a proposal path of the author's website in the new notes become "a list page", "a site's home page", "a site proposal" |
| R12 | `tools/carriers/**` | v1.3.0: the name of the school whose course notes keep one of the origin's term stores becomes "the course-notes store" |
| R10 | `tools/carriers/HOSTS.md` | v1.2.0 review: the "Hosts known today" table described the origin author's own sites (framework version, config paths, response-header and access-control posture, build scripts); its two rows become generic ("a static-site host", "a gated notes site") with no such detail; the screen gains a `host-internals` pattern so a return of those phrases fires |
| R11 | all text files | v1.2.0 review: a private deck file name in a talk-conventions provenance line → "deck"; a private share-pack folder in the html-explainer notes and the carrier registry → "an earlier share pack"; a teaching-page label and a social-post shortcode become neutral ("a teaching page", a `DemoPost0001` token); the origin journal's logo abbreviation in three `lab_deck.py` comments and a docstring is dropped (as E9 did elsewhere), and a docstring phrase naming the origin lab's export becomes "a shared export"; the screen gains a `private-name` pattern |
| R8 | all text files | v1.2.0: the lower-case spelling of the origin's lab-meeting venue in the survey-notes function name, five selftest names and two selftest messages becomes `lab` / `lab-meeting` (so the shipped selftests still pass) |
| R9 | all text files | v1.2.0: session ids in three provenance lines (a presentation-profile reference, the host-embed contract and one carrier note) are removed, dates and rulings kept; the screen gains a `session-id` pattern |
| R6 | all text files | the venue id and the names of the origin's own lab meeting in prose, test names and CLI help become the neutral `lab-meeting` / "lab meeting" (code, `--venue` choices, selftests and docs together, so the shipped selftests pass) |
| R7 | all text files | the date and recording timestamp of the origin's lab meeting in venue prose become what the page is ("minimal lab-meeting page", "the advisor's remark at a lab meeting"); the screen gains a `meeting-date` pattern |
| R5 | `tools/page-fill-gate/README.md` | the origin research project's internal folder and file names (its deck build gate, its dossier and discussion-pack tests, a scratch script) → what they are, marked not shipped |
| R1 | all text files | private machine folders → `<PAPER_HOME>`, `<NOTES_VAULT>`, `~/.claude`, `<projects>/`, `<share>/`, `<work>`, `<media>/` |
| R2 | all text files | the origin's lab-template reference is not shipped; every pointer to it now names `references/formal-deck.md` |
| R3 | all text files | labmates' and a conference speaker's deck names (used as style precedents) → "labmate deck A–E" / "deck F" (the two "course notes" token rules of v1.0.x were dropped at v1.1.0: the strings left the origin) |
| X1 | `examples/library/index.json`, `examples/library/Placeholder2026_wax-delay-bridges/_meta.json` | the example run's absolute library folder (written by `ingest.py` / `library.py`) → `<PAPER_DISTILL_HOME>`; `library.py` resolves entries by that path, so on your machine re-register the run (`library.py register`) before using library commands on it. The run's captions were re-checked and its figures re-cropped once the control fixtures were in place (`source/figures.json` `caption_check.controls = ok`; the re-cut crops are byte-identical) |
| O1 | `skills/paper-story/references/formal-deck.md` | NEW, written for this pack: the template-free replacement of the origin's lab-template reference (same section numbers; no template facts, people or paths); v1.2.0 adds §8 (the class-B deliverable statement), the survey rows of §7 and gates L15 / L16; v1.3.0 adds the side column of §6 |

The edits are applied by the maintainer's refresh script, which also screens every shipped text file
against a private names list with planted positives; that script and the list are not shipped.
