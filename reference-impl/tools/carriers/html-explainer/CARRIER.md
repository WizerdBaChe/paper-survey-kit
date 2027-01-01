# html-explainer — carrier card

Version: **29** (registry row `html-explainer` in `tools/carriers/registry.json`; the two must agree)
Consumes: `explainer/1` to `explainer/5` (`tools/carriers/schema/explainer-<n>.schema.json`; v2 = v1 + the `code` block, v3 = v2 + `walkthrough`, v4 = v3 + glossary `ref`, v5 = v4 + the inline key phrase `[[m:words]]`). Produces: one self-contained `.html` file.
Page class: `document-long` (declared on `<html data-page-class>`), reading mode `look-up`.

## What it is for

The look-up / skim form of an explanatory deliverable: a long page with a left section nav, a right
"本節速查" rail, hover cards for glossary terms and references, and a glossary and a references section at
the end. It is the web twin of `pptx-explainer`; both read the same `explainer/1` content file. The output
is a generated artifact: never hand-edit it, change the content file and rebuild (the generator stamp
catches a hand edit).

Not for: node views (dashboards, launchers), figure-led showcase pages, or decks (those are other page
classes with other carriers).

## Block / field -> element mapping

| content (explainer/1) | element in the page |
|---|---|
| `meta.title` / `subtitle` | `<title>`, `#side h1` + `.sub`, `h1.title` + `p.lead` |
| `meta.date` | `.eyebrow` and the colophon |
| `meta.purpose` | `.box.def` with tag 閱讀目的 under the title block |
| `meta.author`, `meta.source_note` | colophon `footer.buildinfo` (日期 / 作者 / source note) |
| `meta.lang`, `meta.audience` | `<html lang>`, `<html data-audience>` |
| section | `main > section.ch#<id>[data-kind=content]` with `h2`; one `#side a.l1[data-sec]` link |
| section `summary` | `.chsub` under the h2 and the first line of that section's rail entry |
| section `takeaways` | rail entry list 本節重點 (added by the carrier script, see below) |
| start guide (2+ sections) | `div.guide[role=navigation]` after the 閱讀目的 box: tag 先看路線, an `ol` of section links + each `summary`; no takeaways (goal: choose where to read) |
| end overview (2+ sections) | `section.ch#x_overview[data-kind=overview]` 「全貌：帶回去用」 after the last content section, before the glossary: `meta.purpose` as 讀完能做到, one card per section with its `takeaways` (its `summary` when it has none); one `#side` link (goal: take back to work) |
| `para` | `<p>` |
| `bullets` | `<ul><li>` |
| `steps` | `<ol class="steps">`, one `li` per step: `span.st-t` title + `span.st-d` text, counter-numbered |
| `table` | `div.twrap > table` with `<caption>`, `<th scope=col>`, rows |
| `figure` | `figure.tb#<sid>-figN` with `<img>` (base64 data URI), `<figcaption>` = caption, then `div.fnotes` with 「圖中呈現：{shows}」 and (if present) 「未畫出：{not_drawn}」 |
| `callout` key / note / warn | `div.box.def` / `.src` / `.warn` with `data-kind`; tag = `title` or 重點 / 備註 / 注意 |
| `metrics` | `div.metrics > div.metric` (value in `.val`, `.mu` unit, `.ml` label, `.mn` note) |
| `quote` | `blockquote.quote > p` + `footer` (source) |
| `code` (explainer/2) | `div.codeblock` > optional `div.codecap` (caption, inline markup allowed) + `div.codebar` (`span.codelang` = `lang`, `button.copy-feedback-button[hidden]`) + `pre[tabindex=0] > code[.language-<lang>]`. The code text is LITERAL: HTML-escaped only (`[` written as `&#91;` so a literal `[[g:x]]` is not read as a leftover marker), never passed through `common/inline.py`. `pre` is `overflow-x:auto; max-width:100%`, so a long line scrolls inside its own box and never widens the page (checked at 375 px). Monospace at the existing 14 px meta tier (literal code is the prose rule's monospace exception). The copy asset (CSS + module script) is inlined only when the content has a `code` block |
| `walkthrough` (explainer/3) | `figure.wt#wt-<id>` > `step-walkthrough[data-wt][motion=transition][storage-key]` holding the data island (`player_data`: page-language labels filled in), the live SVG (`data-sp-figure`, `role=img`, `aria-label` = `alt`; its own `<style>` rules prefixed with `step-walkthrough[data-wt=<id>]`) and `div.wt-fallback` (every step of every scenario as a baked still in reading order, `ol.wt-steps > li#wt-<id>-<s>-<n>`, a choice as links 「label → 第 n 步」, the verdict line); then `<figcaption>` = caption. The player (AssetVault step-player, vendored once in `common/vendor/step-player`) is inlined once per page. Without scripts, when the player refuses the data, and in print, the fallback shows; with the player built it is hidden (`:defined`). A figure id equal to a page id (`SHELL_IDS`, section ids) is refused at render |
| `**bold**` | `<b>` |
| `[[m:words]]` (explainer/5) | `mark.hl-stroke`: a highlighter stroke, drawn when the phrase scrolls into view; simply there in print, with reduced motion and without script. AssetVault `highlighter-stroke`, inlined only on a page that has one. The nav, the rail and the hover cards show the words plain |
| `[[g:id]]` | `span.sym[tabindex=0][data-key]` showing the term; card from `SITE_SYMS` |
| `[[r:id]]` | `span.ref[tabindex=0][data-key]` showing the label; card from `SITE_REFS` |
| `[[s:id]]` | `<a href="#id">` with the section heading as text |
| `glossary` | `SITE_SYMS` (key = term, `n:true` so only explicit markers decorate, `s` = `#g_<id>`) + section `x_glossary` (h2 詞彙, `dl.gl`, `dt#g_<id>`) |
| `glossary[].ref` (explainer/4) | resolved by `common/termref.py` before render: the store's `short` is the card's `d`, its `definition` the `dd`, its `detail` the card's `x` and its first source that is not a key the card's `r` (SH-27) |
| `refs` | `SITE_REFS` (key = label, `n:true`, `s` = `#r_<id>`) + section `x_refs` (h2 出處, `ol.refs`, `li#r_<id>`, `href` as a plain link) |

Generated ids use `_` (`x_glossary`, `g_*`, `r_*`) which a content id (`[a-z0-9-]`) can never contain.
Two glossary terms or labels that are equal get `（<id>）` appended to the later key so registry keys stay unique.
All text goes through `html.escape`; JSON inside `<script>` additionally escapes `<`.

## Rules it implements

- **Reading shell**: the accepted `research-site-shell` DOM contract, unmodified vendored CSS/JS (below).
  Behaviours inherited: drag-resizable and collapsible `#side` / `#rail` (widths in localStorage), hover cards
  (350 ms), click-to-jump + Backspace return, G glossary overlay, pinnable cards, a hint bar whose × collapses it to a restore tab, JS-dead
  degradation to a plain scrollable document. The rail exists from 1500 px up (shell media query).
- **deliverable-doc-refs.md**: define-before-use (every coded term is a `[[g:]]` marker with a card and a
  glossary row), no left-anchored cap (fluid main, no max-width), `prose-doc-layer.css` loaded LAST,
  `data-page-class` declared, no new type tier (carrier CSS reuses the layer's four tiers).
- **Single file / offline**: CSS, JS and figures inlined; the shell's Google Fonts `<link>` is NOT carried
  over (it is an external load). Font stacks fall back to local CJK faces (Noto Sans/Serif TC if installed,
  else Microsoft JhengHei / PingFang TC).
- **Deterministic**: no clock, no randomness; vendored text is read with CRLF normalised to LF; output is
  written LF-only. Same content + same figure bytes -> byte-identical file.
- **Rail extension** (carrier-owned script at the end of the page, `RAIL_JS` in `render.py`): the shell's
  rail lists tokens and figures only; this script puts the section's summary and takeaways (from
  `script#rail-data`, textContent only) above them and re-applies after every rail rebuild. If it fails it
  logs a structured console error and the shell's rail still works.

## Looks (v17, user ruling R-look 2026-12-12)

A page is built in one of two looks; the content file never says which (layout is the carrier's).

| build option | look | stamp `look` |
|---|---|---|
| `--look plain` | the reading shell as before v17 (its render matched v16 byte for byte when v17 was built; see the change log) | `plain` |
| `--look article` | `<html data-look="article">` (SH-22) + vendored `vendor/theme.css` (AssetVault `article-look`, values only) + its ground + reading tools (SH-24: progress bar in the nav, glossary button in nav and rail when the content has a glossary) + the lean rail (SH-25) where it is safe | `article/<ground>` |
| `--ground xuan` / `grid` / `none` | the article look's ground (SH-26): 宣紙 three-tile SVG noise (theme default), 稿紙 24 px grid, or none (nav and rail opaque again); a ground alone implies `--look article`; `--look plain --ground …` is refused | |

- **Which look a build takes:** the build's options; else, when `--out` already exists stamped by this carrier, the look its stamp records (a page stamped before v17 has no `look` and was plain); else `look.json` (`look`, and `ground` for the article look). So changing `look.json` changes the look of NEW pages only; a page rebuilt in place keeps its look unless the build names one. A stamp that cannot be read, or one written by another carrier, is not followed (look.json decides and the report line says why); a stamp `look` this carrier does not know falls back the same way. `look.json` is read only when the options and the stamp leave the look open, so a broken file stops only a build that needs it. `build` prints the look and where it came from.
- **Stylesheet order:** `site.css` → `theme.css` (+ the ground override for grid / none) → the carrier layer → `prose-doc-layer.css` LAST.
- **Carrier layer for the look (`ARTICLE_CSS`):** the 閱讀目的 box and the 先看路線 guide sit straight in `main`, outside the blocks the shell measures, so they take `--measure` too (without it they start 150 px left of the sections at 1707 px).
- **Lean rail only where it cannot hide this carrier's rail:** SH-25 closes the rail of a page with no decorated token and no figure, but this carrier writes each section's summary and takeaways into the rail (`RAIL_JS`), which the shell does not count; such a page keeps the full rail (`data-rail="lean"` is not emitted).
- **Fonts:** the theme names Noto Sans TC first; the page loads no font from outside (the `structure` gate forbids it), so a machine without it shows Microsoft JhengHei / PingFang TC.
- **Cost (measured 2026-12-12 on the golden sample):** +2.4 KB per page (built and stamped, 248,256 → 250,685 B for xuan: theme.css 1.8 KB + markup; the ground images are CSS already in `site.css`). Reproduce: build the sample once per look into its own folder as `<dir>/sample.html` (`build.py build ... --out <plain>/sample.html --look plain`, `--ground xuan|grid|none` for the others), then `python -X utf8 ~/.claude/tools/page-perf/perf_ab.py sample.html <plain> <xuan> <grid> <none> <plain>` (headless Chromium 1707×830, 4× CPU throttle, 2 runs each, plain first and last). Reading: the article look loads faster and costs a little more main-thread work while scrolling and dragging a column, about 1.7 ms per wheel step and 3.6 ms per drag move at 4× throttle, inside a 16.7 ms frame. Numbers: load 1151-1211 ms plain vs 940-989 ms article (the measure lays out less, layout at load ≈780 vs ≈580 ms); main-thread work over 30 wheel steps 244-274 ms plain, 296-308 ms xuan/grid, 227-240 ms none; over 40 column-drag moves 396-411 ms plain, 552-555 ms xuan, 446-479 ms grid, 347-349 ms none. Headless renders in software; a real GPU was not measured.

## Gates (`gates.py`)

| gate | what it rules on | notes |
|---|---|---|
| `fill_gate` | `tools/page-fill-gate/fill_gate.py --json` on the built file, 3 desktop viewports + the phone width (375x812, touch) | no target row may FAIL and the class must be declared; FAIL, no JSON or exit 2 (instrument absent) -> False (UNDET is never a pass); a width WARN still blocks, and so does content that runs past the phone screen (v27; no phone row -> False); a consistency-only WARN passes with its reasons carried into the detail (v9, user ruling 2026-11-02). The tool runs its own known-bad / known-good controls on every call |
| `main_fill` | `<main>` itself, at the registry's reference viewports (read from `page_classes.json`) | main width >= 85 % (the `document-long` `min_fill`) of the width left beside the fixed nav and rail; no Playwright / Chromium -> False (UNDET). Carrier-owned addition: `fill_gate`'s reach counts the rail (from 1500 px) and the hint bar's text span (below that) as content, both at the right edge, so a capped `<main>` still reads reach ~100 % (measured 2026-10-09, `max-width:640px` on main: fill_gate PASS, main_fill 57 % / 49 % / 66 %). `fill_gate` still catches painted blocks capped inside the column (a width WARN -> False here) |
| `structure` | the file against itself | `data-page-class` + `lang`; exactly one `<main>`; content sections == `<main data-sections>` list, each with h2 text; at most one glossary and one refs section; no `[[` anywhere; no resource loading from outside (`src`/`srcset`/`data`/`poster` not `data:`, `<link href>`, CSS `@import` / `url()` not `data:`); unique ids; every `#anchor` link resolves; shell contract ids present; every hover token has a registry entry and every entry's `s` target exists |

`structure` limit: `build.py` gives gates only the output path, so it cannot compare the page with the
content file; it proves internal consistency (the section list travels inside the file), not fidelity to the
content. External `<a href>` links (refs with `href`) are navigation, not loads, and are allowed.

Build-wide checks (content validation, generator stamp) belong to `build.py`, not to this folder.

## Upstream provenance

Reading shell: AssetVault asset `research-site-shell` (`assets/pattern-template/html-css/research-site-shell`,
promoted 2026-10-18 under D-40 from the candidate of class `reading-shell:document-long`, accepted by the user
2026-10-04; behaviour contract `CONTRACT.md` SH-1..SH-13), origin: an earlier share pack (its folder moved 2026-10-21).
Prose layer: AssetVault asset `prose-doc-layer`.

Copy button: AssetVault asset `copy-feedback-button` (`assets/ui-component/vanilla-js/copy-feedback-button`, vendored v11 via `consumers.py take ... --dir vendor --mode sync`). Its JS is an ES module, so it is inlined VERBATIM as `<script type="module">` followed by the carrier's mount snippet (`CODE_MOUNT_JS`), which un-hides each `.codeblock` button and mounts it with `getText` = the `<code>` textContent (the copied text is the displayed text, no second copy in an attribute). Labels 複製 / 已複製 / 複製失敗，請手動選取. JS dead: the button stays `hidden` and the `<pre>` is plain selectable text. Module scripts run deferred, which is harmless here (nothing else reads the button).

Article look values: AssetVault asset `article-look` (`assets/style/html-css/article-look`, `theme.css` only, vendored v17 via `consumers.py take article-look ... --dir vendor --mode sync --only theme.css`).

`vendor/` holds byte-identical copies of the upstream files (never edit them). They are DECLARED in
`asset-choices.json` (mode sync) and kept by AssetVault `tools/consumers.py`: `consumers.py check <this folder>`
says whether they match the asset, `consumers.py sync <this folder> --pull` re-vendors. No hash is copied
here: `tests/test_html_explainer.py` compares each vendor file (LF-normalised) with the asset file at the
`base` commit that `consumers.py` recorded in `asset-choices.json`, so a re-vendor needs no hand edit.

Shell storage keys `research-site-layout-v1` / `research-site-hint-v1` are shared by every `file://` page
built on this shell: a width chosen on one such page applies to the others.

## Tests

`python -X utf8 -m unittest discover -s ~/.claude/tools/carriers/html-explainer/tests -v`
(golden sample: determinism, every block type in the DOM, section / nav / rail / glossary / refs counts,
vendor integrity, escaping; negative controls: page class removed, leftover `[[g:x]]`, external image,
deleted section -> `structure` False; left-anchored 560 px painted blocks -> `fill_gate` False; 640 px
capped `<main>` -> `main_fill` False; a reference URL that cannot wrap -> `fill_gate` False at phone width). The width tests drive headless Chromium and take about 50 s.
`LookTest` (v17): plain carries no look markup; the article look's attribute, stylesheet order, ground overrides and
glossary buttons; `resolve_look` precedence and `look.json` as the default; in a browser, the purpose box, guide and
sections share one left edge (control: without `ARTICLE_CSS` they differ, printed) and a summaries-only page keeps its
rail open (control: forcing `data-rail="lean"` closes it, printed). `build.py selftest` adds the stamp side: the
default build stamps the `look.json` look, `--ground grid` stamps `article/grid`, a rebuild in place keeps it, and
`--look plain --ground grid` is refused with the output untouched. After the full review (v17): `test_lean_rail_branches`
(five pages: summaries only, a figure, nothing for the rail, a code block spelling `data-key=`, a glossary token),
the computed `body::before` ground per look in a browser with an override-before-theme control (the image falls back
to xuan), `test_style_guard_covers_the_look_css` (ARTICLE_CSS and a ground override), more `resolve_look` inputs, and
selftest stamp variants (pre-look, another carrier's, non-object, malformed `look.json`) with `look.json` pointed at
article/grid so that `plain` can only come from the stamp.

Page self-read screenshots: a plain full-page shot shows blank chapters, because the shell renders off-screen
chapters lazily (`content-visibility:auto`). Use `node ~/.claude/tools/ui-shot/scripts/carrier_fullpage.cjs
<file-url> <out.png> <width> <height>`: it forces the chapters visible, shoots, and prints section heights, phone
overflow (`scrollWidth`) and console errors. The Browser pane and the playwright-headless MCP refuse `file://`.

## Change log

<!-- doc-contract: changelog per=change -->

- v1 (2026-10-09): first build — shell vendored from research-site-shell@810a93e, explainer/1 mapping, rail summary/takeaways extension, gates `fill_gate` + `main_fill` + `structure`, tests with negative controls.
- v2 (2026-10-14): re-vendored `site.css` / `site.js` from the candidate after the hint-bar revision (user ruling 2026-10-14): × collapses the bar to a `#hint .hr` restore tab instead of hiding it for good; the × label reads 收合這條提示 (`render.py`). The vendor files on disk are now LF, so both hash columns agree.
- v3 (2026-10-14): re-vendored `site.css` after the candidate was re-shelved from origin `69c7995` (adds the origin's unused-here `.edition-banner` rule); no change to any explainer page's look.
- v4 (2026-10-18): vendor taken from the promoted AssetVault asset `research-site-shell` (D-40) and declared in `asset-choices.json`; `site.js` +97/−5 (collapsible nav groups, hint bar, layout memory as in the SHARE origin), `site.css` +30; the stale CRLF hash of `prose-doc-layer.css` replaced by the bytes on disk; the vendor test compares with the asset instead of the shelf candidate.
- v5 (2026-10-18): re-vendored `site.css` / `site.js` from `research-site-shell` 394ce4b (SH-12 per-frame input work and `content-visibility:auto` on chapters, SH-13 no filter autofocus on a pointer drawer open); the card header version, stale at 1, now follows the registry.
- v6 (2026-10-26): re-vendored `site.css` / `site.js` from `research-site-shell` 63078f7 (SH-14 synonym keys folded under their standard entry, long glossary keys wrap in their column, SH-15 no decoration inside `<math>`, SH-16 content-date stamp badge). The copy had stood vault-ahead since 2026-10-20 and the vendor test was failing on it; found through the system-hmi `assetvault.template-consumers` alarm (alarm-visibility round, ruling Q3).
- v7 (2026-10-26): re-vendored `site.js` from `research-site-shell` 13cd418 (SH-18: token matching specified once and exposed as `window.SiteShell.matchText` / `decorateIn`; block keys `b` match but show no card; no change for this carrier's `n:true` registries). The asset's Python twin `shell_match.py` is not vendored: this carrier decorates explicit markers only.
- v8 (2026-10-31): re-vendored `site.css` from `research-site-shell` ee7e506 (SH-19 card pager, SH-20 chapter-link block styles). An explainer page is one page with no pager or chapter links, so no output changes its look; `site_links.py` is not vendored for the same reason.
- v9 (2026-11-02): `fill_gate` blocks on a FAIL row or a width WARN (left-anchored blocks, control e unchanged); a consistency-only WARN goes into the gate detail (user ruling, decision sheet feedback-review B2). Since 2026-10-31 the fill gate's same-class / duplicate-rule checks emitted WARNs on the vendored `site.css`, and this carrier treated every WARN as a failure, so no explainer page could be stamped. The CSS duplicates are fixed upstream in `research-site-shell`, not in this vendor copy.
- v10 (2026-11-02): re-vendored `site.css` from `research-site-shell` c4d2efa (the card, list-link and hint-button looks each declared once; every computed style on the asset demos unchanged). The `span.val` line-height WARN was a fill-gate false positive (each span inherits its parent's unitless line-height, 1.3 in a metric, 1.8 in the meta line), fixed in `page-fill-gate` 68ca7f14/28ef0de7, not here. The vendor test now compares each file with the asset at the `base` that `consumers.py` records in `asset-choices.json`; the hand-copied sha256 table is gone (fb:38c88250).

- v11 (2026-11-04): consumes `explainer/2`; new block `code` (literal monospace `pre > code` in a bordered, horizontally scrolling box, optional caption and `lang` label) with a copy button taken from the AssetVault asset `copy-feedback-button` (vendored, declared in `asset-choices.json`, inlined verbatim as a module script). Copy CSS/JS and the code-block CSS are emitted only when the content has a `code` block, so explainer/1 content builds the page it built at v10 (the stamp's version number aside). Tests: literal byte-exact after HTML-unescape plus a mutant renderer that applies inline markup (must fail the same assertion), v1 fixture still builds, v1 content carrying a code block is refused. Card header corrected (it still said 9 while the registry said 10).

- v12 (2026-11-16): two menus from fields the content already has, no schema change (user ruling D4, R24 cross-domain borrow): a START guide (route: headings + summaries, links, no answers) under the title block and an END overview section 「全貌：帶回去用」 (purpose + every section's takeaways as cards) before the glossary, both only when the content has 2+ sections. `structure` gate admits at most one `overview` section. Tests: guide carries no takeaway, overview carries every takeaway, one-section content builds neither (sample (1,1) vs (0,0)), a second overview section fails `structure`.

- v13 (2026-12-02): consumes `explainer/3`; new block `walkthrough` (mapping row above), user rulings of that round (carriers swap fast; flows are graphs, not only linear). Steps are drawn by the vault player itself (`common/walkthrough.snapshots`), so the fallback, the deck and the live page cannot disagree on what a step shows. New gate `walkthrough`: with scripts the player builds, one tab per scenario, fallback hidden; without scripts the fallback shows one item per step. Tests `tests/test_walkthrough_gate.py`: good file passes; an unknown format (player refuses), a removed fallback step (7 vs 8) and a removed hide rule each fail with a changed detail; a figure id clashing with the shell is refused; figure CSS is scoped and an @-rule refused.
- v14 (2026-12-02): fix found by looking at the v13 page: the figure-CSS scope added specificity, so the figure's own `.box{fill}` beat the player's state colours on the live page only (stills were right). The scope is now `:where(step-walkthrough[data-wt="<id>"])` (zero specificity) and the stills are taken from the same scoped figure. `walkthrough` gate adds a parity check: for the first step of each scenario, live computed fill/stroke/visibility/opacity must equal its still's twin element. Control d in `tests/test_walkthrough_gate.py` (scope without `:where`) fails with "live differs from still".
- v15 (2026-12-08): fix found by a page self-read at 375 px (a teaching page): a bare reference URL in `ol.refs` did not wrap and pushed the document 68 px wider than the phone viewport. `ol.refs a{overflow-wrap:anywhere;}`. No gate measures document overflow at the phone viewport yet; that is a `fill_gate` candidate, not built here. (Corrected in v27: the phone check existed since 2026-11-15 and could not see this page.)
- v16 (2026-12-12, recorded after the fact: merge 2462444c5 landed without its bump, and this card's header had read 12 since v12): re-vendored `site.css` / `site.js` from `research-site-shell` 9f074b42b7 (SH-22 article look, SH-23 merged chapter links, SH-24 reading tools, SH-25 lean rail, SH-26 ground layer; all opt-in, so no explainer page changed its look: the sample at 1440 and 390 px, 0 pixels different). The `structure` gate's CSS load scan is a CSS tokenizer instead of a regex whose quotes were optional (every quoted `url("data:...")` had read as an external load); escaped `)`, form feed and CRLF handled; a raw-text element left open fails the page; the unquoted url token is matched in bounded memory (1 MB token: 2.1 MB peak against 153.0 MB before). Review record: `~/.claude/outputs/hmi-standing-light-20261210/審查紀錄_說明頁素材同步_20261212.md`.
- v17 (2026-12-12): looks, user ruling R-look (A: chosen per build, default unchanged; `~/.claude/outputs/hmi-standing-light-20261210/提案單_說明頁外觀殼選用_20261212.md`): `--look plain|article`, `--ground xuan|grid|none`, `look.json` default, the look in the stamp and kept on a rebuild in place (section "Looks"). AssetVault `article-look` `theme.css` vendored; the 2026-12-02 deferral (「筆記再說」) removed from `asset-choices.json` by `consumers.py defer --undo`, since this ruling replaces it. A default build's render is byte-identical to v16's (checked once at review against v16's `render.py`: sha256 57f0b7d4662f53c5…, 247,796 B; not pinned by a test, since later plain changes are ordinary carrier changes); the stamp gains a `look` field. Review fixes (full review 2026-12-12): the lean-rail decision counts the tokens and figures the renderer emits instead of searching the page text; a stamp that is not an object no longer crashes a rebuild; `look.json` is read only when the options and the stamp leave the look open.
- v18 (2026-12-12): `look.json` default `plain` → `article` (ground `xuan` unchanged), user ruling the same evening (「然後現在切，並改宣紙預設」). No carrier code change: a NEW page built without options is now the article look on 宣紙. A page rebuilt in place whose stamp this carrier wrote and can read keeps the look it records (every page stamped before v17 reads as plain); an existing `--out` whose stamp is missing, unreadable, another carrier's or names an unknown look takes `look.json` like a new page, now article/xuan (the `look` report line says why, except for a stamp `"look": null`, which reads as no earlier look and gets no note; full and delta review of this change, the null case kept with the stamp-read proposal). `build.py selftest` ALL PASS with the new default (html-explainer unit tests 52, pptx-explainer 34). `build.py selftest` also carries the open stamp-read defect as a probe (`_carried_probes`, its own minimal page; a `CARRIED` line until it is fixed, a FAIL if a fix makes `check` read a broken stamp as anything but `edited`).
- v19 (2026-12-18): re-vendored `site.css` from `research-site-shell` 0abf1a9: the rail glossary row is `fit-content(50%) 1fr` instead of `auto 1fr`, so a long term can no longer squeeze its definition to about 38 px. Found by the page-fill-gate squeezed-text WARN (b75bc1c, 2026-12-16), which failed this carrier's own sample at 1280x610 from that day on; short terms keep their width (measured term/definition px: 42/129, 28/143), the long one is 92/80.
- v20 (2026-12-18): metrics values roll in when scrolled into view (AssetVault `odometer-counter` cc89ddc, vendored, `data-intro="view"`; proposal `<projects>/AssetVault/docs/motion-assets-wiring-20261218/`). Only a value whose en-US rendering is byte-identical to the written text rolls (`_odometer_attrs`: `1,284`, `38.5`, `-3`); `1200` (would gain a comma), `85%`, `~3`, `2.1×` stay static, so the roll never changes what the page says. The span keeps the written value as its text until it is in view: print, no-JS and reduced motion show it unchanged. The odometer CSS/JS is inlined only on a page with a rolling value. Measured on a test page (1707x830): 4 rolling cells reach 1.2 / 1,284 / 96.5 / -3, 4 static cells untouched, cell height 97 px before and after, reduced motion and print 0 columns built, 375 px no overflow. Test `test_metric_values_roll_only_when_the_text_is_unchanged` (rung 0, both verdicts; mutant without the text-equality check rolls `1200` and fails it).
- v21 (2026-12-19): re-vendored `site.css` / `site.js` from `research-site-shell` 955a70b (SH-27 term tiers: optional `SITE_SYMS` fields `x` (full-tier list) and `r` (source label); a card with `x` gets the button line 「P 釘選看完整」 and pins as title, definition, 又作, 出處, the list and ×; a G row shows 出處 and, with `x`, expands in place). No page this carrier writes carries `x` or `r` yet, so every page builds as at v20: `build.py selftest` ALL PASS (html-explainer unit tests 53, pptx-explainer 34).
- v22 (2026-12-19): consumes `explainer/4` (user ruling U4, term-store amendment `~/.claude/outputs/term-store-sharing-20261217/修正案_詞庫統合協議與應用層_20261218.md` §12): a glossary row may carry `ref`, a CiteKey of an entry in a store registered in `tools/lexical-authorities/stores.json`, and may then omit `gloss`. `build.py` resolves it through `common/termref.py` (lexq `view`): hover `d` = the entry's `short`, glossary row = its `definition`, card `x`/`r` = its `detail` and first source label (SH-27). Same term, different wording is a WARN line, never a failure: a `ref` row whose own `gloss` disagrees (the store's words are shown), and a row without `ref` whose term an L1/L2 store defines differently. An absent key, an unregistered scheme, an `explainer:` key (a derived row is not a source) or an unreadable store fails the build. Old content files are not backfilled. Known limit: the stamp's digest covers the content file, not the store, so a store edit does not make a page `stale`; rebuild to pick it up. Tests `tests/test_termref.py` (rung 0 with controls; fixture registry, never the live stores).
- v23 (2026-12-19): review fixes in `common/termref.py`. A `ref` whose definition holds TeX (`$...$`; the course-notes store keeps 249 of 699 that way) is no longer copied raw into this plain-text carrier: the row's own `gloss` is kept (none fails the build) and its detail lines holding TeX are left out of `x`, each with an INFO line. A derived store is now read from the registry (`layer: L3`), not a hard-coded `explainer` scheme. Tests: 8 in `tests/test_termref.py` (TeX and registry-derived cases added, each with its other side recorded).
- v24 (2026-12-19): re-vendored `site.js` from `research-site-shell` d368a5f (ece2931: `hasFull` accepts only a list `x`, so a malformed `x` shows no pin hint instead of throwing on pin). `site.css` unchanged.
- v25 (2026-12-22): `common/termref.py` no longer needs the term-store reader to build a page: with `tools/lexical-authorities/lexq.py` absent (a shared copy of the carriers) a plain glossary builds with one INFO line and a `ref` row is an error naming the missing reader. Before, every page with a glossary failed there. Found while preparing paper-survey-kit v1.3.0. Pages built on this machine are unchanged.
- v26 (2026-12-22): a short table column keeps a floor. CJK text may break after every character, so a long column squeezed a short one to one character per line at every width: on the paper-survey-kit demo page 「摘要與內文不符」 took 7 lines and 「主張 1」 3 lines at 1707, 1280 and 375 px. `_col_floors` gives the first body row's cell a class `cw2`..`cw5` (the em the column's longest CJK cell needs, capped at 5, at 4 with six columns, 3 with seven or eight, 2 beyond; no CJK, no class) and `CARRIER_CSS` turns it into a `min-width`; at 600 px and below the floor stops at 3em, print drops it, and a table that still does not fit scrolls inside its `.twrap` as before. Applies to every look. Test: `TableColumnFloorTest` (class logic two-sided; rendered lines of every floor in both looks, with and without the rule; at 1707 px a seven-column table does not scroll; print has no floor).
- v27 (2026-12-22): a page that runs past a phone screen is no longer stamped (backlog item B5, user yes 2026-12-22). `fill_gate` has measured the phone width since 2026-11-15 and this carrier has always blocked on it, but the shell's chapters are `content-visibility:auto`, which clips what sticks out of them: the document width read 375 px while a reference URL was cut off, on screen or not. The instrument now lays those sections out before it reads the width (`page-fill-gate` `REVEAL_JS`, with its own bad / good fixture pair). Here: the gate line prints the phone overflow instead of `reach=0%`, a result without a phone row is UNDET, and control g builds the 2026-12-08 page (wrapped URL 0 px passes, unwrapped fails). Of 25 local pages built on this shell or using the same CSS, 6 are cut off on a phone (16 to 249 px); all six were built before v15 and are repaired by a rebuild. No change to any built page.
- v28 (2026-12-22): consumes `explainer/5`: the inline key phrase `[[m:words]]` is a highlighter stroke (AssetVault `highlighter-stroke`, vendored; proposal P2 in `<projects>/AssetVault/docs/motion-assets-wiring-20261218/`). For the one phrase of a section the reader should leave with; bold stays for ordinary stress. `common/content.py` refuses it in a file that declares an older schema, empty, unclosed, broken over two lines, inside bold, with markup or half a bracket pair inside; a walkthrough's `alt` is now a plain field (it reaches `aria-label` and the deck's notes raw, so any marker or bold in it failed later or was printed); a term-store definition that holds one is refused like the other markers. A page without a mark gains no byte from it (18 content files built with v27 and v28 were identical but for the stamp, before the counter refresh named at the end of this line). A mark in the takeaways of a one-section page is not seen: they are only in the rail there, as plain words. The asset was fixed first: a phrase on the last line of a page, wider or taller than its scroll box (or reached slowly) or taller than the screen was never drawn, and print left out what nobody had scrolled to. `odometer-counter` re-vendored at bf56e2c (its wheels now take exactly the room of the text, which mattered at deck sizes); on this carrier's pages nothing moves or looks different (four real pages, metrics block pixel-identical at 1440 px, same boxes at 390 px). Tests: `tests/test_mark.py`.
- v29 (2026-12-23): re-vendored `site.css` / `site.js` from `research-site-shell` a63eba2 (SH-28, user ruling 2026-12-23 「拿掉動畫並發布」): a click on an in-page link goes straight to its section, without the scroll animation, which fixed its end point from estimated chapter heights and stopped short on a long page; Backspace returns to the chapter and offset it left, not to a scroll position. The rest of the `site.css` difference is comments. Pages already built keep the old shell until they are rebuilt.
- 2026-12-23, no new version (no page builds differently): the stamp-read defect of v18 is fixed in `common/stamp.py`; a stamp that is valid JSON but not an object reads `edited` instead of crashing `check`, in both carriers. The probe and its `CARRIED` line are gone; the cases are tamper controls of `build.py selftest`.
- 2026-10-21 chore(registry): follow the evolution study into <share>/_packs [branch-ok]（改到的段落：Upstream provenance） — 機械補記（fallback-record 2026-12-20；commit 67454c0；來源：該 commit 的訊息與差異）
- 2026-11-02 fix(carriers): block advisory-downgraded and uncomputed consistency rows; apply final review（改到的段落：html-explainer — carrier card） — 機械補記（fallback-record 2026-12-20；commit 645d615；來源：該 commit 的訊息與差異）
- 2026-12-09 docs(digest): close out a session and promote the carrier full-page shot script（改到的段落：Tests） — 機械補記（fallback-record 2026-12-20；commit 6ea3d14；來源：該 commit 的訊息與差異）
- 2026-12-12 test(carriers): cover resolve_look edge inputs and keep selftest independent of the default look（改到的段落：Looks (v17, user ruling R-look 2026-12-12)、Tests） — 機械補記（fallback-record 2026-12-20；commit 340c458；來源：該 commit 的訊息與差異）

## Maintenance

Any edit to this folder (render, gates, vendor, this card) bumps `version` in `tools/carriers/registry.json`,
adds a Change log line above, and must end with `python -X utf8 ~/.claude/tools/carriers/build.py selftest`
passing (it rebuilds the golden sample through this carrier and runs the hand-edit and stale-content controls).
Re-vendoring: `python -X utf8 <projects>/AssetVault/tools/consumers.py sync <this folder> --pull`, update the
hash table, rerun the tests.
Review when: `consumers.py check` reports this folder vault-ahead (a newer `research-site-shell` or
`prose-doc-layer`), or the `document-long` row of
`tools/page-fill-gate/page_classes.json` changes (same trigger as the registry row's `review_when`).
