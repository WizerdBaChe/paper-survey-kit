"""hooks/_lib/page_browser.py: the browser a page check or a page shot opens through Python Playwright.

`launch(pw)` starts the installed Google Chrome, headless. Two reasons (2026-12-27): it is the browser the user reads
the pages in, and Playwright's default for headless, the bundled chrome-headless-shell, woke this laptop's sleeping
discrete GPU on every launch tried, which spins its fan (outputs/gpu-fan-wake-20261227/README.md, not shipped). Where Chrome cannot
start, the bundled browser is used and one line on stderr says so, since measured sizes can differ between the two.

Shipped with the paper-survey kit, whose readers may have no Chrome: keep the fallback.
Not for renders that pin a browser build or need its GPU flags (film and motion work): those call Playwright directly.
Tests: hooks/tests/test_page_browser.py (not shipped).
"""
import sys

_told = False


def launch(pw, **kw):
    """A headless browser from an entered `sync_playwright()` object. Raises what the bundled browser raises when
    neither can start, so a caller's own "instrument unavailable" branch still fires."""
    global _told
    try:
        return pw.chromium.launch(channel="chrome", **kw)
    except Exception as e:  # noqa: BLE001  not installed, blocked by policy, or it failed to start
        browser = pw.chromium.launch(**kw)
        if not _told:
            _told = True
            why = (str(e).strip().splitlines() or [type(e).__name__])[0][:160]
            print(f"page_browser: installed Chrome did not start ({why}); using Playwright's bundled browser",
                  file=sys.stderr)
        return browser
