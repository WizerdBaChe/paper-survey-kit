"""Regenerate every README image from shipped pages (no hand-made picture).

Usage (from the repo root):  python -X utf8 docs/assets/build_assets.py

Inputs (all shipped): docs/assets/src/pipeline.html, docs/assets/src/hero.html, docs/assets/src/social.html,
examples/library/<run>/paper-explainer.html, examples/library/<run>/source/pages/p001.png,
examples/survey-demo/survey-explainer.html, and the carriers' sample content file (built here with build.py for the
walkthrough picture, so that shot always shows what this tree builds).
Outputs: docs/assets/pipeline.zh-TW.png, hero.png, explainer-*.png, survey-comparison.png, walkthrough.png,
social-card.png.
Needs playwright + chromium, and Node.js (the walkthrough data check of build.py). The shots use the fonts installed on
the machine, so a run elsewhere may differ in type.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

REPO = Path(__file__).resolve().parents[2]
ASSETS = REPO / "docs" / "assets"
SRC = ASSETS / "src"
RUN = REPO / "examples" / "library" / "Placeholder2026_wax-delay-bridges"
EXPLAINER = RUN / "paper-explainer.html"
SURVEY = REPO / "examples" / "survey-demo" / "survey-explainer.html"
CARRIERS = REPO / "reference-impl" / "tools" / "carriers"
SAMPLE = CARRIERS / "samples" / "sample.explainer.json"

# The width the carriers' own fill gate measures first: both rails are open and the reading measure is at its full 680 px.
VIEW_W, VIEW_H = 1707, 1067

# (output name, how to find the place: None = first screen, "#id" = a section, "text:..." = the block whose
# caption starts with that text, e.g. the drift table inside the audit section)
EXPLAINER_SHOTS = [
    ("explainer-top.png", None),
    ("explainer-drift.png", "text:敘事偏離"),
    ("explainer-logic.png", "#logic"),
]
FIND_BLOCK = """t => { const els = [...document.querySelectorAll('caption, figcaption, .cap, div, p')]
  .filter(e => e.children.length === 0 && e.textContent.trim().startsWith(t));
  if (!els.length) return false; const box = els[0].closest('table, figure, section, div') || els[0];
  window.scrollTo({top: box.getBoundingClientRect().top + window.scrollY - 24, behavior: 'instant'}); return true; }"""


def edge_check(page, src: Path) -> None:
    """The pipeline diagram measures its own edges (window.__edgeCheck). Two-sided: the known-bad load
    (#control-short, one endpoint 4 px short of its border) must report a problem, the real load none."""
    page.goto(src.as_uri() + "#control-short")
    bad = page.evaluate("window.__edgeCheck")
    page.goto(src.as_uri())
    good = page.evaluate("window.__edgeCheck")
    print(f"edge check: known-bad {len(bad['problems'])} problem(s) {bad['problems'][:1]} vs real {len(good['problems'])} "
          f"over {good['edges']} edges")
    if not bad["problems"]:
        sys.exit("edge check control did not fire: the check cannot be trusted")
    if good["problems"]:
        sys.exit("edge check failed: " + "; ".join(good["problems"]))


def shot_page(page, src: Path, out: Path, w: int, h: int) -> None:
    page.set_viewport_size({"width": w, "height": h})
    page.goto(src.as_uri())
    page.wait_for_load_state("networkidle")
    page.screenshot(path=str(out), clip={"x": 0, "y": 0, "width": w, "height": h})
    print(f"wrote {out.relative_to(REPO).as_posix()} ({w}x{h})")


def dismiss_hint(page) -> None:
    """Close the operating-hint toast the way a reader would; a look that shows none has a hidden button."""
    close = page.locator("#hint button, #hint [aria-label], #hint .x").first
    if close.count() and close.is_visible():
        close.click()


def settle(page) -> None:
    """Walk to the bottom and back: sections and players take their height when they first come on screen, so a
    jump made before that lands on the wrong section. Every jump is instant: the shell scrolls smoothly, and a shot
    taken on the way shows a page that no reader sees."""
    page.evaluate("""async () => { for (let y = 0; y < document.body.scrollHeight; y += 600) {
      window.scrollTo({top: y, behavior: 'instant'}); await new Promise(r => setTimeout(r, 60)); }
      window.scrollTo({top: 0, behavior: 'instant'}); }""")
    page.wait_for_timeout(400)


def build_sample(out: Path) -> None:
    """Build the carriers' sample page (it holds the walkthrough block) from the shipped content file."""
    env = dict(os.environ, HK_HOST_TOML=str(REPO / "verify" / "host.toml"))
    r = subprocess.run([sys.executable, "-X", "utf8", str(CARRIERS / "build.py"), "build", "--carrier", "html-explainer",
                        "--content", str(SAMPLE), "--out", str(out)], env=env, capture_output=True, text=True, encoding="utf-8")
    if r.returncode or not out.exists():
        sys.exit("the carriers' sample page did not build:\n" + r.stdout[-1500:] + r.stderr[-1500:])


def shot_section(page, src: Path, section: str, name: str) -> None:
    """One shot of a page scrolled to one section."""
    page.set_viewport_size({"width": VIEW_W, "height": VIEW_H})
    page.goto(src.as_uri())
    page.wait_for_load_state("networkidle")
    dismiss_hint(page)
    ids = section_ids(page)
    if section not in ids:
        sys.exit(f"no section #{section} in {src.name}; ids: {ids}")
    settle(page)
    page.evaluate("id => document.getElementById(id).scrollIntoView({block: 'start', behavior: 'instant'})", section)
    page.wait_for_timeout(900)
    page.screenshot(path=str(ASSETS / name))
    print(f"wrote docs/assets/{name} ({VIEW_W}x{VIEW_H}, {src.name} #{section})")


def section_ids(page) -> list[str]:
    return page.eval_on_selector_all("section[id], [data-section][id]", "els => els.map(e => e.id)")


def main() -> int:
    for need in (EXPLAINER, SURVEY):
        if not need.exists():
            sys.exit(f"missing {need.relative_to(REPO)}: build the example run and the survey demo first")
    work = SRC / "_shots"
    work.mkdir(exist_ok=True)
    shutil.copyfile(RUN / "source" / "pages" / "p001.png", work / "paper-p001.png")
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(device_scale_factor=1)
        edge_check(page, SRC / "pipeline.html")
        shot_page(page, SRC / "pipeline.html", ASSETS / "pipeline.zh-TW.png", 1600, 840)

        page.set_viewport_size({"width": VIEW_W, "height": VIEW_H})
        page.goto(EXPLAINER.as_uri())
        page.wait_for_load_state("networkidle")
        dismiss_hint(page)
        ids = section_ids(page)
        for name, where in EXPLAINER_SHOTS:
            if where is None:
                page.evaluate("window.scrollTo({top: 0, behavior: 'instant'})")
            elif where.startswith("#"):
                if where[1:] not in ids:
                    sys.exit(f"no section {where} in the explainer; ids: {ids}")
                page.evaluate("id => document.getElementById(id).scrollIntoView({block: 'start', behavior: 'instant'})", where[1:])
            else:
                settle(page)
                if not page.evaluate(FIND_BLOCK, where[5:]):
                    sys.exit(f"no block starting with '{where[5:]}' in the explainer")
            page.wait_for_timeout(600)
            page.screenshot(path=str(ASSETS / name))
            print(f"wrote docs/assets/{name} ({VIEW_W}x{VIEW_H}, {where or 'first screen'})")
        shot_section(page, SURVEY, "comparison", "survey-comparison.png")
        build_sample(work / "sample.html")
        shot_section(page, work / "sample.html", "walk", "walkthrough.png")
        for name in ("explainer-top.png", "explainer-drift.png"):
            shutil.copyfile(ASSETS / name, work / name)

        shot_page(page, SRC / "hero.html", ASSETS / "hero.png", 1600, 800)
        shot_page(page, SRC / "social.html", ASSETS / "social-card.png", 1280, 640)
        browser.close()
    shutil.rmtree(work)
    return 0


if __name__ == "__main__":
    sys.exit(main())
