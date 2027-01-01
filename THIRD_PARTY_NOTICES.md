# Third-party notices

Checked on 2026-12-22 (v1.3.0: the ten new files of `reference-impl/` were checked and none is third-party; the
control-fixture and runtime-dependency rows were first checked 2026-11-03, the Node.js row 2026-12-10, and no dependency was
added since). v1.4.0 (2027-01-01) adds fourteen files to `reference-impl/`; none is third-party material (the two
notes under "Ideas taken from other projects" credit ideas, not text). Everything else in this repository is the author's own work (see `LICENSE`,
`LICENSE-DOCS`); the demo paper in `examples/fictional-paper/` is fictional and written for this kit.

## Control fixtures cut from an open-access paper (CC BY 4.0)

Three acceptance controls the code reads at run time are excerpts of one open-access paper:

- `reference-impl/skills/paper-distill/evals/fixtures/caption-check_tran2018-F4.json` — the Figure 4
  caption and the surrounding text-layer lines (ingest's caption-completeness control);
- `reference-impl/skills/paper-distill/evals/fixtures/crop-gate-bad_tran2018-F6.png` — a deliberately
  bad crop of Figure 6 (crop.py's known-bad border-ink control);
- `reference-impl/skills/paper-distill/evals/units-allow.json` — two allow-list entries that name short
  journal-citation strings (such as 'Appl. Sci. 2017, 7, 732') from the reference lists of this paper and
  of a second review in the same journal (run id `Mu2020_edge-couplers-si-pic-review`). A bibliographic
  citation is a fact, not the papers' expression; no licence is claimed for these strings.

Source: Minh A. Tran, Duanni Huang, Tin Komljenovic, Jonathan Peters, Aditya Malik, John E. Bowers,
"Ultra-Low-Loss Silicon Waveguides for Heterogeneously Integrated Silicon/III-V Photonics",
*Applied Sciences* 8 (2018) 1139, doi:10.3390/app8071139. Licence: Creative Commons Attribution 4.0
International, https://creativecommons.org/licenses/by/4.0/ (the licence line printed in the paper;
recorded inside the fixture's `source.licence`).
Changes: cut to the lines and the region each control needs; the crop was deliberately cut badly.
These files are not covered by this repository's CC BY licence grant to the extent they are the
paper authors' material; they stay under the paper's own CC BY 4.0 with the credit above.

`reference-impl/skills/paper-story/evals/fixtures/sample-story.json` is a synthetic story written by
the author (presenter 「示範」, an invented GaN paper title) and is the author's own work.

## Runtime dependencies (installed by you, not shipped)

| package | used by | licence (from its installed metadata, 2026-11-03) |
|---|---|---|
| PyMuPDF 1.26 | ingest, probe, crop, units (PDF text and page images) | **GNU AGPL-3.0 or Artifex commercial licence** — read it before you distribute anything built on it |
| python-pptx 1.0 | formal deck, pptx carrier | MIT |
| Pillow 12 | crops, figure sizes | MIT-CMU |
| lxml 6 | formal deck XML | BSD-3-Clause |
| jsonschema 4 | carriers content validation | MIT |
| playwright 1.62 | page-fill gate, screenshots | Apache-2.0 |
| Chromium (downloaded by `python -m playwright install chromium`) | headless page measurement | the Chromium project's licences (mainly BSD-3-Clause; full list at `chrome://credits` in that browser) |
| matplotlib 3 | the demo paper's figures (`make_paper.py`) | matplotlib licence (PSF-based) |
| pytest 9 | paper-distill unit tests (K5b) | MIT |
| Node.js 24 (a runtime, v24.22.1 on the maintainer's machine, 2026-12-10) | the walkthrough data check of `build.py selftest` (K3): `common/walkthrough.py` runs the player model in `node` | MIT (Node.js's own licence; its bundled components carry their own, listed in the Node.js distribution's LICENSE file, not re-read here) |

The step-player files under `reference-impl/tools/carriers/common/vendor/step-player/` (`step-player.js`,
`step-player-model.js`, `step-player.css`) are the author's own asset (an AssetVault component, copied in as the
carrier's vendor files), not third-party code; they are covered by this repository's MIT licence (`LICENSE`).

The files under `reference-impl/tools/carriers/html-explainer/vendor/` (`site.css`, `site.js`, `theme.css`,
`odometer-counter.css`, `odometer-counter.js`, `copy-feedback-button.css`, `copy-feedback-button.js`,
`prose-doc-layer.css`, `highlighter-stroke.css`, `highlighter-stroke.js`) are the author's own assets as well, under the same licence. The rice-paper
ground is SVG noise written in `site.css`; no picture file is involved. The rolling number and the highlighter stroke were
written from scratch after watching public demos of the effects (screenbench.dev, "Odometer Counter" and "Highlighter
Stroke"); no code, markup or values were copied.

Page checks open the Google Chrome already installed on your machine when there is one (Google's own terms); it is
not downloaded or shipped by this repository.

This repository's MIT code imports PyMuPDF; it does not include or modify it.

## Ideas taken from other projects (no text or code copied)

- `reference-impl/references/writing-norms/claim-reach.md` restates, in the author's own words and with the
  author's additions, concepts read in [WenyuChiou/academic-writing-skills](https://github.com/WenyuChiou/academic-writing-skills)
  at `404eb2aacbd8` (MIT, Copyright (c) 2026 Wenyu Chiou).
- The seven kinds of question in `reference-impl/references/writing-norms/self-consistency.md` were worked out by
  turning around the checklist of [jingshouyan/academic-integrity-geng](https://github.com/jingshouyan/academic-integrity-geng)
  at `b586c323` (Apache-2.0). This repository's read asks whether a document agrees with itself and its sources; it
  is not for judging people.

## Web fonts loaded by generated pages

`reference-impl/skills/paper-story/assets/deck-shell.html` and the pages built from it link Google Fonts
(IBM Plex Mono, Noto Sans TC; SIL Open Font License 1.1). Opening such a page online requests the fonts
from fonts.googleapis.com; offline it falls back to local fonts.
