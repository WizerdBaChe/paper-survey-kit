"""Open a deck through PowerPoint, export its slides to PNG, and leave the user's own PowerPoint alone.

The one home of "how a script uses PowerPoint" on this machine. Reference it, never copy it:

    sys.path.insert(0, str(Path.home() / ".claude" / "tools" / "pptx-render"))
    import pptx_render
    pptx_render.render(deck, out_dir, width=1600, name="slide_{n:02d}.png")   # every slide to PNG
    with pptx_render.deck(path) as pres: ...                                  # any other work on the deck

A script that needs it a little different passes arguments, or wraps the call in a function of its own.
A PowerShell script needs none of this: it closes its deck, and PowerPoint then ends by itself (README.md, not
shipped). One that does call Quit() calls it only when PowerPoint is hidden and holds no presentation.

usage: python -X utf8 pptx_render.py <deck.pptx> <out_dir> [--width 1600] [--height N] [--name "slide_{n:02d}.png"]
Test: tools/pptx-edit-headroom/open_deck_test.py (not shipped; real PowerPoint, the user's decks open beside it).
"""
from __future__ import annotations

import argparse
import re
import sys
from contextlib import contextmanager
from pathlib import Path


def end(app) -> None:
    """End PowerPoint only when nobody sees it: hidden and without a deck, judged now.

    PowerPoint is one instance: Dispatch attaches to the one the user has open, and Quit closes every deck in it,
    unsaved edits included. One that only programs use is hidden. A flag taken at the start is not enough: the user
    may have opened a deck meanwhile."""
    if not app.Visible and app.Presentations.Count == 0:
        app.Quit()


@contextmanager
def deck(path: Path | str):
    """The presentation, read-only and without a window; closed on the way out, whatever happened."""
    import win32com.client
    app = win32com.client.Dispatch("PowerPoint.Application")
    pres = None
    try:
        pres = app.Presentations.Open(str(Path(path).resolve()), ReadOnly=True, Untitled=False, WithWindow=False)
        yield pres
    finally:
        try:
            if pres is not None:
                pres.Close()
        finally:
            end(app)


def render(path: Path | str, out_dir: Path | str, width: int = 1600, height: int | None = None,
           name: str = "slide_{n:02d}.png", clear: str | None = None) -> list[Path]:
    """Every slide to out_dir/<name>, n from 1; height follows the slide's own ratio unless given.

    Pictures of an earlier run go first, so a failed run leaves none that looks current: only files `name` itself
    produces, a number where {n} stands. A folder that holds nothing but renders may pass a wider glob as `clear`."""
    if name.format(n=1) == name.format(n=2):
        raise ValueError(f"name {name!r} has no {{n}}: every slide would overwrite the one before")
    out = Path(out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    own = re.compile(r"\d+".join(re.escape(part) for part in re.split(r"\{n[^}]*\}", name)), re.IGNORECASE)
    for old in list(out.glob(clear or "*")):
        if clear or own.fullmatch(old.name):
            old.unlink()
    made = []
    with deck(path) as pres:
        size = pres.PageSetup
        high = height or round(width * size.SlideHeight / size.SlideWidth)
        for n in range(1, pres.Slides.Count + 1):
            made.append(out / name.format(n=n))
            pres.Slides(n).Export(str(made[-1]), "PNG", width, high)
    return made


def main() -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    ap.add_argument("deck", type=Path)
    ap.add_argument("out_dir", type=Path)
    ap.add_argument("--width", type=int, default=1600)
    ap.add_argument("--height", type=int)
    ap.add_argument("--name", default="slide_{n:02d}.png")
    a = ap.parse_args()
    for p in render(a.deck, a.out_dir, a.width, a.height, a.name):
        print(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
