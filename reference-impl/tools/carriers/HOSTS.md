---
layer: rule-tier
audience: agent
what: Host-embed contract — how an existing site (host) takes a component built by this pipeline (first kind: walkthrough), what state the host hands the component, and how the host declares and proves its install state. 網站端接口與通用狀態規範。
---

# Host-embed contract (HE-1..HE-10)

A **host** is a site whose pages are built from its own sources (PersonalSite, a course-notes site, any future site).
A **component** is a carrier output meant to sit inside a host page (first and only kind so far: `walkthrough`,
played by the AssetVault asset `ui-component/vanilla-js/step-player`, data format `walkthrough/2`, its CONTRACT.md WT-1..WT-8).
Origin: user rulings 2026-12-02: carriers swap fast and parts are related by detectable links,
not coupling; a host that cannot take the component is rebuilt and the mechanism is generic for future hosts;
existing hosts get a defined interface and a generic state.

Status column: `defined` = this text only; `implemented` names where. Nothing below is installed in a host yet.

| ID | Clause | Status |
|---|---|---|
| HE-1 | Marker | defined |
| HE-2 | Build-time resolution | defined (needs the embed fragment carrier, step 4) |
| HE-3 | Runtime files | defined |
| HE-4 | Host state → component | defined (player side lands with step 4) |
| HE-5 | Component → host events | partly: `sp-change` implemented in step-player |
| HE-6 | Install-state declaration | defined |
| HE-7 | Detection | defined (`build.py hosts`, step 4) |
| HE-8 | No-script fallback | defined (static carrier, step 3) |
| HE-9 | Joining / rebuilding a host | defined |
| HE-10 | Locales | defined |

## HE-1 Marker (source side)

An author places a component with ONE fenced block, the same in every Markdown host:

````text
```embed
kind: walkthrough
src: ./parking.explainer.json
block: gate-flow
```
````

- `kind` names the component; `src` is a path relative to the source file, inside the host's source tree; `block` is the
  id of the walkthrough block inside that content file.
- The author never pastes player markup, figure SVG or step text into a host page: those live once, in the content file.
- Why a fenced block: it survives every Markdown engine unchanged (Astro remark, pandoc), and translation tools that mask
  code fences byte-exact leave it intact.

## HE-2 Build-time resolution

- The host build replaces each marker with the **fragment** the carrier pipeline builds from `src`+`block`
  (`<step-walkthrough>` + data island + figure + no-script fallback, carrying a generator stamp).
- The host may wrap the fragment (frame, caption, spacing) but never edits inside it. A changed content file makes the
  fragment `stale` and the host build fails until it is rebuilt.
- An unresolvable marker (missing file, unknown block, unknown kind) fails the host build. It never renders as a code block.

## HE-3 Runtime files

- Player JS and CSS enter the host only through the host's `asset-choices.json` (mode `sync`). AssetVault
  `consumers.py check` then reports the host as behind when the vault asset moves.
- They load only on pages that contain at least one component, and only once per page; other pages pay nothing.
- Order: model script, then element script, then any plug-in registrations (WT-7 needs registration before DOMContentLoaded).

## HE-4 Host state → component (generic state, host side)

The host hands its page-wide state to every component through attributes on `<html>`. No component reads a
host-specific class or event.

| Attribute | Values | Meaning for a walkthrough |
|---|---|---|
| `data-host-motion` | `full` · `reduce` · absent | `reduce` = static tier and autoplay stopped, same as OS prefers-reduced-motion; absent = follow the OS only. Either source asking for less motion wins. Changes apply live. |
| `lang` | BCP 47 | picks the content language (HE-10) |
| `data-host-theme` | reserved | no host has a dark theme today; colours come through the `--sp-*` → `--av-*` token chain, which the host maps in its own stylesheet |

A host with its own motion switch mirrors it onto `data-host-motion` (PersonalSite: the footer switch that sets
`body.paused` also sets the attribute). A host without one leaves the attribute absent.

## HE-5 Component → host events

Events bubble from the component element, so a host may observe without knowing the component's internals:
- `sp-change` {scenario, stepId, stepIndex, playing, t}: implemented.
- `embed-ready` {kind, format} once the component has built; `embed-refused` {kind, reason} when it shows a refusal
  notice (unknown format, figure id, requirement). Host smoke tests listen for these instead of reading the DOM.

## HE-6 Install-state declaration (generic state, detectable)

Every host keeps `embed-host.json` at its root:

```json
{
  "schema": "embed-host/1",
  "host": "PersonalSite",
  "marker": "embed/1",
  "components": {
    "walkthrough": {
      "status": "none",
      "formats": ["walkthrough/2"],
      "plugins": [],
      "fallback": "static",
      "locales": { "zh-Hant": "source", "en": "absent" },
      "verified": null
    }
  },
  "hostState": { "motion": "data-host-motion", "theme": "tokens" }
}
```

`status` is a ladder, each rung implying the ones below:
- `none`: no handling; a marker in the sources is an error.
- `declared`: intended; markers are reported but the build does not fail on them yet.
- `installed`: the marker handler and the runtime files are present.
- `verified`: the host's own test built a page holding a sample component and saw `embed-ready`; `verified` records
  {date, command}.

`plugins` lists the plug-in channels and views the host registers. A content file whose `requires` names a plug-in
missing here is refused at host build time, before any reader sees a refusal notice.

## HE-7 Detection

`build.py hosts <host root>` (step 4) reads the declaration and the host sources and reports:
- a marker in a host whose status is below `installed`;
- a fragment that is stale against its content file, or edited (the stamp);
- a content format the host does not list;
- a content requirement the host does not register;
- runtime files behind the vault (it delegates this to `consumers.py check`);
- a `verified` record older than the installed player.

It rules only on what it can determine. How the result looks to a reader stays with a person.

## HE-8 No-script fallback

The fragment's light DOM holds the static carrier output (every step as a still figure plus text; a choice shown as
"→ step x"). Without scripts the reader still gets the whole walkthrough. With scripts, the element replaces the
fallback.

## HE-9 Joining or rebuilding a host

A new host joins by adding `embed-host.json`, a marker handler (HE-1/HE-2), the runtime rows (HE-3) and the state
mirror (HE-4), then passing HE-7. A host that cannot meet a clause is changed until it can (user ruling 2026-12-02).
It never gets a bypass: no hand-pasted player markup, no copied figure, no second copy of the step text.

## HE-10 Locales

Component text lives in the content file, so a host's page-translation pipeline does not reach it (fences are masked).
The content file carries per-locale text, or the host declares the locale `source` (shows the source language) or
`absent` (the component shows a one-line notice in the page language and the source text). A host's script-conversion
mirror (e.g. Traditional → Simplified) must either convert the data island or be declared `source`. That is checked
at install.

## Hosts known today (checked 2026-12-02 by reading their sources; nothing installed)

| Host | Marker handler fits at | Runtime rows | Host state today | Gaps to settle at install |
|---|---|---|---|---|
| PersonalSite (`<projects>/PersonalSite`, Astro 7.3.8) | a remark plugin in `site/astro.config.mjs` (`markdown.remarkPlugins`); `ProseBody.astro` already maps content markers to presentation | `asset-choices.json` exists (drop-wheel precedent under `site/src/vendor/`) | footer motion switch (`body.paused` + `motionchange`): mirror to `data-host-motion`; no dark theme; no CSP header (`site/public/_headers`) | en edition via `translate.py` (fences masked) and zh-Hans mirror (OpenCC): HE-10 coverage per locale |
| Course-notes site (`<course-notes>`, pandoc + `_site/build_notes.py`) | pandoc emits the fence as `<pre class="embed">`; `build_notes.py` already post-processes body HTML (`formula_blocks.deriv_rows`) | `asset-choices.json` exists (research-site-shell) | OS reduced motion only, no switch: attribute absent; no theme; password-gated Worker, no CSP found | `build_notes.py` is also imported by the obsidian area build (`build_area.py`): a change is checked against both |

Both hosts can take the component without a rebuild. This was judged from structure and is proved only at install
(step 4: status `verified`).
