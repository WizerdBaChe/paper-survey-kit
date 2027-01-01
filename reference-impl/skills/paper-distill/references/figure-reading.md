---
xi: 1
what: paper-distill Stage 4 圖表判讀——先讀圖再讀敘述、每種圖表要看的三件事（元件/光子/材料領域）、圖卡格式與取圖工具 (figure reading cards and per-chart checklists)
tags: [skill-reference, paper-distill, figure-reading, charts]
aliases: [圖表判讀, 這張圖怎麼看, figure card, chart checklist, I-V curve, spectrum, benchmark plot]
date: 2026-09-02
status: live
---

# Figure reading — the figure is the emitted artifact

Stage 4 of `paper-distill`. The narrative describes what the authors want
the figure to show; the figure shows what happened. Read the figure FIRST,
write what you see, then read the sentence that cites it and record any
gap. This is the user's gate rule (the checker reads the emitted artifact,
never the producer's own description) applied to a paper.

## How to get at the figures

- `Read` the PDF with `pages:` to SEE a page (the Read tool renders PDF
  pages; ≤ 20 pages per call; required for PDFs over 10 pages). The Read
  tool refuses some publisher PDFs as "password-protected" even though
  nothing asks for a password (both real papers on 2026-09-02; re-saving
  without encryption did NOT help — cause unknown). The reliable path is the
  rendered pages: `Read` `source/pages/pNNN.png` one by one (same pages,
  110 dpi) and take verbatim text + locators from `source/paper.txt`;
  embedded rasters (SEM images etc.) are in `source/images/`.
- `source/figures.json` (from `ingest.py`) lists caption anchors ("Fig. N",
  "Table N") with page, bbox and `caption` — the whole PDF text block,
  whitespace-normalised. Quote it as the caption only when `caption_ok` is
  `true` (found verbatim in `paper.txt`, ending a line there); runs ingested
  before 2026-09-26 cut every caption at 160 chars and have no `caption_ok`,
  so take their captions from `paper.txt`. Also embedded raster images extracted to
  `source/images/`. Use `crop.py` to cut the load-bearing figure for the
  one-pager: `--caption "Fig. 3"` renders the band between the nearest
  body text above the caption (paragraph, heading, running header, another
  caption) and the caption, across the full page width (the caption's
  column on a two-column page), and crops what is painted there — the
  caption itself is left out; a table is taken from whichever side of its
  caption it sits on. The JSON names the block that set the top
  (`band.top_set_by`) and carries a border-ink gate: exit 3 / `FAIL` means
  ink on the crop edge, i.e. the cut went through content. The gate cannot
  see a top chosen too low (a white gap inside the figure) or a stray line
  of text kept above it, so view the crop either way. `--above N` /
  `--below N` / `--full-width` switch to the old fixed rectangle (the
  caption's column, N pt above it, caption included) — until 2026-09-26
  that was the default, and it cut 7 of Tran 2018's 11 figures at an edge.
  `--bbox` crops an exact rectangle in PDF points; `--image` picks an
  extracted raster.
- Vector figures are not in `images/`; crop them from the rendered page.

## The figure card

One card per figure examined; `full` depth: every figure the audit cites;
`standard`: the ONE load-bearing figure plus any figure that contradicts
the narrative.

| Field | Fill rule |
|---|---|
| `id` / `locator` | F1…; `p.N Fig.M` (panel letter if relevant) |
| `question` | which ONE question this figure answers (one question, one view — a figure asked to answer two questions answers neither) |
| `look_for[]` | the three things to look at for this chart type (below) |
| `shows` | what it actually shows, in numbers where possible, `[verified]` |
| `supports` | which claim row (C1…) it backs, or `none` / `contradicts Cn` |
| `caveat` | axis scale, error bars, n, normalisation, missing baseline, cherry-picked device, simulation-vs-measurement mixing, resolution too low to read |
| `blind_spot` | what this view cannot show (a spectrum cannot show yield; a single I-V cannot show variation) |

## Three things to look at, by chart type

Built for the user's fields (GaN power devices, waveguides / photonic
packaging, materials); the generic and clinical sets follow.

| Chart | Look at 1 | Look at 2 | Look at 3 |
|---|---|---|---|
| Transfer / output I-V (FET, diode) | threshold or turn-on: definition used (current criterion?) and sweep direction (hysteresis) | on/off ratio and the leakage floor — is the floor the instrument's? | conditions: DC vs pulsed, temperature, gate/drain stress before this sweep |
| Breakdown (BV) curve | BV criterion (1 µA? 1 mA/mm? destructive?) | leakage before breakdown — soft or hard | how many devices; is the shown one the best |
| Ron,sp vs BV benchmark plot | which theoretical limit line, and whose formula | where THIS point sits and how Ron,sp was normalised (active area? pitch?) | are the comparison points the same voltage class and measurement method |
| Dynamic Ron / stress-recovery | stress condition (voltage, time, temperature) | time axis (log?) and where "recovery" is declared | baseline: fresh device or previously stressed |
| C-V / extraction plots | frequency and signal amplitude | depletion assumptions behind the extraction | fit range — where the line was drawn |
| TEM / SEM / cross-section | scale bar and what feature is claimed | is it the SAME device that was measured, or a witness sample | artefacts: FIB damage, contrast tricks, cropped edges |
| Transmission / reflection spectrum | resonance position and linewidth (Q) | normalisation reference (through-port? bare fibre? simulated?) | wavelength range shown vs the band the application needs |
| Mode profile / field map | what is plotted (|E|, |E|², power) and colour scale (log?) | boundaries and the domain size — is the mode confined or the box | simulated or measured; polarization |
| Coupling efficiency vs offset / wavelength | 1 dB / 3 dB tolerance window | peak value AND whether it includes propagation/facet loss | sim vs measurement — which is which, and which was fitted |
| Loss vs length (cut-back) | number of lengths and spread | intercept (coupling) vs slope (propagation) | was the fit forced through a point |
| Eye diagram / BER | data rate, PRBS length, extinction ratio | receiver / equalisation used | one channel or the worst channel |
| Box plot / wafer statistics | n and where it came from (devices, wafers, lots) | outliers removed? by what rule | median vs "best" quoted in text |
| Arrhenius / Weibull / lifetime | acceleration model and activation energy source | sample size and censoring | extrapolation distance to the claimed lifetime |
| EL spectrum (LED, two structures overlaid) | arbitrary units: same drive current and collection geometry, or not comparable in height | equally spaced side peaks = thin-film Fabry-Perot interference (spacing ~ λ²/2nL), not extra emitters | drive current and DC vs pulsed (heating shifts the peak) |
| Peak wavelength vs drive current (LED) | DC or pulsed: DC mixes junction heating into the shift | current or current density on the x-axis (chip sizes differ) | direction: blue shift = carrier screening of the QCSE field, red shift = heating; which one wins can flip at high current |
| 3D radiation pattern / far-field | bare chip or packaged | colour/radius = linear or normalised intensity (cross-plot heights not comparable) | which chip face points up in the plot |
| Energy-band diagram | drawn to scale or schematic (most are schematic) | which bias / equilibrium state it shows, and whether E_F is drawn flat where no current flows | what it claims from the picture alone (barrier, band bending) vs what has a number behind it |
| Conduction-mechanism plot (log J vs 1000/T, or vs field) | the field / bias at which each curve was taken | temperature range: wide enough to tell a thermally activated slope from a flat tunnelling floor | which segment the activation energy was fitted on |
| Interface-trap extraction (high-low C-V, G_p/ω vs ω, D_it vs E) | method and frequency range | leakage level (conductance method fails with leaky dielectrics) | how bias was mapped to trap energy (surface-potential conversion) |
| TLM (R_total vs channel length) | number of lengths and whether points sit on the line | intercept = 2R_c: extrapolation distance to L = 0 | carrier density / gate bias at which it was taken (R_c depends on it) |
| Simulation vs measurement overlay | which one has free parameters and how many | agreement range vs the range where they diverge | was the simulation calibrated on this same data |
| Injected-carrier profile across a device (concentration vs position, several geometries) | which cut line, bias and device; the value is read where the optical mode sits, not at the contact | how much the curve changes across the parameter swept (a 2 % change is not a design lever) | simulated or measured; what is not drawn (optical absorption of the heavily doped region) |
| Square-drive transient response (phase or output vs time, rise/fall) | drive step (levels, duration) and whether the plateau is reached | 10-90 % definition and which edge (rise or fall) is slower | simulation vs measurement; a time response is not a small-signal bandwidth |
| Interferometer transfer function (output vs phase, voltage or wavelength) | distance between maxima (= 2π of phase) | depth of the minimum (extinction ratio): equal arms or not | what the x-axis really is (ideal phase vs drive voltage, usually nonlinear) |
| Bend loss vs radius (log loss vs bend radius) | loss target (dB/cm or dB per 90°) and the radius where the curve crosses it | polarisation, etch depth and index assumed | whether sidewall scattering is included |
| Coupler power exchange vs length (two guides) | length of full transfer and of the 50/50 point | whether the curve reaches 100 % (phase match) | which of length, gap or wavelength is on the x-axis |
| Process flow / schematic | which step is the claimed novelty | what is NOT drawn (buffer, passivation, contacts) | scale honesty (schematic proportions can mislead) |
| Delay / power vs one geometry parameter (trade-off curve, e.g. fin height) | which quantity is normalised (per layout width, per fin, per cycle) and to which reference | the knee: where the gain flattens while the cost keeps rising, and who named the optimum (curve bend vs the author's claim) | what is held fixed (V_dd, off-current, gate length) and whether it is the same for every point |
| Mobility vs thickness / orientation | thickness or width on the x-axis, and the carrier density at which mobility was read | crystal plane and current direction ((100) vs (110); electrons and holes prefer different planes) | which scattering is blamed (quantum confinement, surface roughness) and whether the figure separates them or only states one |
| TEM evolution panel (several nodes or generations side by side) | scale bar per panel: equal magnification or not | which feature changes between panels (profile, pitch, height) and which stays | same company and process family, or panels pooled from different papers |
| Implant depth profile (concentration vs depth, log y) | ion, energy and dose behind each curve | whether Rp and ΔRp are marked, and where the y-axis starts (a raised floor cuts off the tail) | simulated (SRIM / Gaussian) or measured (SIMS); channelling tail shown or not |
| Oxide thickness vs time (thermal oxidation, Deal–Grove) | dry or wet, temperature, and whose A, B, τ constants | linear vs parabolic regime: where t+τ passes A²/4B | thickness at t = 0 (τ offset) and whether it matches the stated starting oxide |
| Required thickness vs a design parameter (design curve, e.g. BOX or cladding) | the loss or leakage criterion the curve is drawn for (dB/cm) | which polarisation / mode each curve is (TE or TM usually sets the limit) | axis scale and spacing at the reading point (read-off precision) |
| Time-resolved decay (PL or EL transient, log intensity vs time) | log or linear y, and whether each curve is normalised to t = 0 (then only shapes compare, not heights) | single exponential (straight on log y) or not: only a single exponential gives one lifetime or a bandwidth | excitation level (low vs high injection changes the shape) |
| Carrier lifetime vs doping (log-log, theory line plus data) | which line is drawn (radiative 1/BN or another limit) and whose B | how far the data sit from the line, by what factor, not just "near" | sample quality and method of each data set (best samples vs typical) |
| Energy vs wave vector (E–k dispersion) | direct or indirect gap: are the band extrema at the same k | units and origin of k (zone centre, zone edge) | effective mass from curvature: computed or only drawn |
| Light output vs current (L–I, optical power or efficiency vs drive) | DC or pulsed (DC adds junction heating) | where the curve bends or drops and at what current density | the cause of a drop is not in the curve itself: check for a pulsed or temperature-controlled comparison |
| Ray geometry / escape cone (light paths at interfaces) | refractive indices used and the critical angle that follows | angles measured from the normal or from the surface | parallel smooth faces trap rays at fixed angle; roughened or slanted faces are what let them out |
| Current density vs distance (current crowding / spreading) | x origin (contact edge or chip centre) and length scale | y normalised to J at the edge or absolute | where the curve falls to 1/e and whether that matches the stated spreading length |
| Performance vs year (efficacy, density or cost history) | log or linear y | stated trend line vs the slope of the plotted points (check the decades it spans) | which technologies are mixed on one curve, and lab record vs product |
| Density of states × occupation (g(E), f(E) and their product) | which axis is energy (often vertical, to sit beside a band diagram) | dimension: square root (3D), steps (2D), spikes (1D), lines (0D) | the concentration is the AREA under the product, not the height of any curve |
| Carrier concentration vs temperature | x-axis: T or 1000/T | where freeze-out, extrinsic and intrinsic regions meet | intrinsic slope is E_g/2k, not E_g/k |
| Mobility vs temperature or doping | drift or Hall mobility; majority or minority carriers | which segment is lattice scattering and which is impurity scattering | total impurity count (N_A + N_D) or net doping on the x-axis |
| Drift velocity vs electric field | both axes usually log: only the low-field straight part gives the mobility | saturation level and the field where it starts | a peak (intervalley transfer) or a monotonic rise |
| Resistivity vs doping | n-type and p-type are two lines: which one is read | bends at high doping (mobility falls), so no single power law | units (Ω·cm) and temperature |
| Charge, field and potential profiles (stacked) | the panels share one x-axis; which edges line up | sign convention of the field | which two charge areas are equal, and that the area under the field is the potential drop |
| Snapshot profiles (one distribution at several times) | the time of each curve | area shrinking = recombination; area constant = transport only | peak shift = drift, broadening = diffusion |
| Quantum-well levels and wavefunctions | wavefunction amplitude is drawn on the energy axis but has no energy unit | infinite or finite barrier (tails outside the well) | number of nodes gives the level index |
| Unit cell, Miller plane, Brillouin zone | conventional or primitive cell | axis directions and origin; intercepts are inverted to get indices | real space or k space (the Brillouin zone is in k space) |
| Small-signal equivalent circuit | the bias point it is linearised at | which elements change with bias | frequency range in which it holds |
| Chromaticity diagram | 1931 (x, y) or 1976 (u′, v′) | white point and which gamut or locus is drawn | distance on the plot is not perceived colour difference (worst in 1931) |
| Sensitivity and colour-matching curves (V(λ), cone response, x̄ȳz̄) | each curve normalised on its own or on a common scale | photopic or scotopic; observer (2° or 10°) | log or linear y |
| Normalised dispersion (b–V diagram) | how V is defined (full or half thickness: a factor of two) | TE or TM, and which asymmetry parameter a each curve has | cut-off is where the curve meets b = 0 |
| Measurement geometry sketch (Hall bar, integrating sphere) | directions of current, field and sensing contacts | which contact is the positive side of the measured voltage | which length or area enters the formula |
| Bar chart (any) | baseline present? fair? | error bars: SD, SE, min-max, or none | y-axis origin (truncated?) |
| Line chart (any) | log or linear; log-log hides a lot | extrapolated region drawn as if measured | markers = data, lines = fit or guide-to-eye? |
| Table | units and normalisation | missing cells (why?) | bold = best? by whose criterion |

Clinical charts (B-6, kept so the source stays honoured): scatter — slope
sign / significance / outliers; KM plot — arm outcome / significance /
median survival; ROC — hugs the diagonal? / toward upper-left? / AUC > 0.8;
forest — crosses the line? / significance / heterogeneity > 50 %.

Chart not listed: write your own three, and add the row here in the same
session (the table is meant to grow from real runs).

## Deck rule inherited from B-6

A talk needs ≥ 4 figures; when the paper has fewer usable ones, borrow
from cited references and label them `[borrowed: ref N]` — never present
a borrowed figure as the paper's.

## The reverse question (Stage 5 hands off here)

Once a figure card says what the figure shows, `writing-craft.md` asks the
reverse: what was it DESIGNED to prove, why this chart type, how are the
panels arranged, what is labelled and what is deliberately absent. Fill
`craft.figure_design[]` for the load-bearing figures right after their cards —
the craft of a figure is only visible once you know what it had to prove.

## Figure for the one-pager

Pick the ONE figure the key point rests on — the EVIDENCE figure (C1's SEM,
plot or table), not the process schematic that explains it (2026-09-03: a
run chose the Fig. 1 process cartoon for a fabrication paper; the SEM
cross-section that shows the mechanism happening is what the key point
rests on — the schematic belongs on the talk's Methods page). Crop tightly,
keep the panel labels, keep or re-type the axis labels legibly, and check
the crop's top edge for stray text from the paragraph above (the default
crop stops at the block named in `band.top_set_by`).
The one-pager's "這張圖怎麼看" block is exactly this card's `look_for` and
`shows` — write them so a listener with 15 seconds sees what you saw.
