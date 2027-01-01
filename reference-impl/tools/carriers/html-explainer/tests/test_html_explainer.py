"""Tests of the html-explainer carrier against the golden sample.

  python -X utf8 -m unittest discover -s ~/.claude/tools/carriers/html-explainer/tests -v

Positive side: the golden sample renders, deterministically, with every block type in the DOM, and both
gates pass. Negative side (each control must make a gate FAIL, and the test records the detail the gate
printed for the good file and for the broken one, so the asserted value is seen to differ):
  a. data-page-class removed       -> structure False
  b. leftover "[[g:x]]" text        -> structure False
  c. an external <img src=http...>  -> structure False
  d. a content section deleted      -> structure False
  e. left-anchored painted blocks   -> fill_gate False
  f. a capped <main> column         -> main_fill False (fill_gate is blind to it on this shell; printed, not asserted)
  g. a reference URL that cannot wrap -> fill_gate False at the phone width (the same page with the carrier's rule passes)

explainer/2 `code` block (v11): CodeBlockLiteralTest (positive: the awkward literal survives byte for byte after
HTML-unescape; negative control: the same assertion fails on a mutant renderer that applies inline markup, and
the two extracted values are printed), CodeBlockPageTest (no-JS readability, copy button wiring), and
V1BackwardCompatTest (an explainer/1 fixture still validates, renders and passes `structure`; explainer/1 content
carrying a code block is refused).
"""
import hashlib
import subprocess
import importlib.util
import json
import re
import shutil
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from typing import cast
from unittest import mock

HERE = Path(__file__).resolve().parent
CARRIER = HERE.parent
ROOT = CARRIER.parent
SAMPLE = ROOT / "samples" / "sample.explainer.json"
SCHEMA = ROOT / "schema" / "explainer-5.schema.json"      # the golden sample is explainer/5 (exercises `code`, `walkthrough`, a key phrase)
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "hooks" / "_lib"))
import roots as hkroots  # noqa: E402
import page_browser  # noqa: E402


def _load(name):
    spec = importlib.util.spec_from_file_location(f"test_html_explainer_{name}", CARRIER / f"{name}.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


render_mod, gates_mod = _load("render"), _load("gates")


class _Dom(HTMLParser):
    """Collects (tag, attrs, text-inside) for the elements the assertions look at."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.els, self._stack = [], []

    def handle_starttag(self, tag, attrs):
        el = {"tag": tag, "a": dict(attrs), "text": ""}
        self.els.append(el)
        self._stack.append(el)

    def handle_endtag(self, tag):
        for i in range(len(self._stack) - 1, -1, -1):
            if self._stack[i]["tag"] == tag:
                del self._stack[i:]
                break

    def handle_data(self, data):
        for el in self._stack:
            el["text"] += data

    def find(self, tag, cls=None, **attrs):
        out = []
        for e in self.els:
            if e["tag"] != tag:
                continue
            if cls is not None and cls not in (e["a"].get("class") or "").split():
                continue
            if any(e["a"].get(k.replace("_", "-")) != v for k, v in attrs.items()):
                continue
            out.append(e)
        return out


def _dom(text):
    d = _Dom()
    d.feed(text)
    d.close()
    return d


def _blocks(content):
    return [(s["id"], b) for s in content["sections"] for b in s["blocks"]]


class FillGateRowSeverityTest(unittest.TestCase):
    """v9 (sheet B2): which fill_gate rows block. Stubbed rows, no browser."""

    def row(self, status="PASS", width="PASS", cons=()):
        return {"status": status, "width_status": width, "consistency_reasons": list(cons)}

    def test_consistency_only_warn_passes(self):
        self.assertFalse(gates_mod._blocks(self.row("WARN", cons=["duplicate rules: a and b"])))

    def test_real_failures_block(self):
        cases = {"fail row": self.row("FAIL", "FAIL"),
                 "width warn (control e class)": self.row("WARN", "WARN"),
                 "advisory-downgraded consistency FAIL": self.row("WARN", cons=["advisory viewport — FAIL downgraded"]),
                 "consistency stage crashed": self.row("WARN", cons=["consistency not computed: boom"]),
                 "phone row: content past a 375 px screen": {**self.row("WARN", "WARN"), "kind": "phone", "overflow_px": 68},
                 "row without width_status, WARN": {"status": "WARN"}}
        for name, r in cases.items():
            with self.subTest(name):
                self.assertTrue(gates_mod._blocks(r), name)

    def test_missing_phone_row_fails(self):
        """A fill_gate that measured no phone width proves nothing about it: the build fails and says so."""
        desk = {**self.row(), "control": None, "viewport": "1920x1080", "reach": 0.9, "class": "prose"}
        phone = {**self.row(), "control": None, "viewport": "375x812", "kind": "phone", "overflow_px": 0, "class": "prose"}

        def verdict(rows):
            done = mock.Mock(returncode=0, stdout=json.dumps(rows), stderr="")
            with mock.patch.object(gates_mod.subprocess, "run", return_value=done):
                return gates_mod._fill_gate(Path("page.html"))
        self.assertTrue(verdict([desk, phone])[0], "known good: the same rows with a phone row pass")
        ok, why = verdict([desk])[:2]
        self.assertFalse(ok)
        self.assertIn("no phone-width row", why)

    def test_row_without_width_status_pass(self):
        self.assertFalse(gates_mod._blocks({"status": "PASS"}))


class HtmlExplainerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="html-explainer-test-"))
        cls.content = json.loads(SAMPLE.read_text(encoding="utf-8"))
        cls.a, cls.b = cls.tmp / "a" / "sample.html", cls.tmp / "b" / "sample.html"
        for p in (cls.a, cls.b):
            p.parent.mkdir()
            render_mod.render(cls.content, SAMPLE.parent, p)
        cls.text = cls.a.read_text(encoding="utf-8")
        cls.dom = _dom(cls.text)
        cls.good_gates = gates_mod.gates(cls.a)
        cls.good_structure = dict((n, (ok, d)) for n, ok, d in cls.good_gates)["structure"]

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def _broken(self, name, edit):
        """Write a copy of the good page with `edit(text)` applied; assert the edit actually changed it."""
        new = edit(self.text)
        self.assertNotEqual(new, self.text, f"control {name}: the edit did not change the page (a no-op control proves nothing)")
        p = self.tmp / name / "sample.html"
        p.parent.mkdir(exist_ok=True)
        p.write_text(new, encoding="utf-8", newline="\n")
        return p

    # ---- positive side -------------------------------------------------------------------------------

    def test_determinism(self):
        self.assertEqual(self.a.read_bytes(), self.b.read_bytes(), "two renders of the same content differ")
        self.assertNotIn(b"\r", self.a.read_bytes(), "output must be LF-only")

    def test_root_element_and_skeleton(self):
        self.assertTrue(self.text.startswith(
            '<!doctype html>\n<html lang="zh-TW" data-page-class="document-long" data-audience="audience">\n<head>'))
        self.assertIn("</head>", self.text)
        self.assertIn("</main>", self.text)
        self.assertEqual(self.text.count("</head>"), 1)

    def test_every_schema_block_type_is_in_the_sample_and_in_the_dom(self):
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        schema_types = {b["properties"]["type"]["const"] for b in schema["$defs"]["block"]["oneOf"]}
        used = {b["type"] for _, b in _blocks(self.content)}
        self.assertEqual(schema_types, used, "the golden sample must exercise every block type of explainer/1")
        d = self.dom
        blocks = [b for _, b in _blocks(self.content)]
        by = lambda t: [b for b in blocks if b["type"] == t]
        main_p = [e for e in d.find("p") if not e["a"]]  # paragraphs of blocks carry no attributes
        self.assertGreaterEqual(len(main_p), len(by("para")))
        overview_lists = sum(1 for s in self.content["sections"] if s.get("takeaways"))   # v12 overview cards
        self.assertEqual(len(d.find("ul")), len(by("bullets")) + overview_lists)
        self.assertEqual(len(d.find("ol", "steps")), len(by("steps")))
        self.assertEqual(len(d.find("span", "st-t")), sum(len(b["items"]) for b in by("steps")))
        self.assertEqual(len(d.find("span", "st-d")), sum(1 for b in by("steps") for i in b["items"] if i.get("text")))
        self.assertEqual(len(d.find("table")), len(by("table")))
        tbl = by("table")[0]
        self.assertEqual(len(d.find("th")), len(tbl["columns"]))
        self.assertEqual(len(d.find("caption")), 1)
        self.assertEqual(len(d.find("figure", "tb")), len(by("figure")))
        self.assertEqual(len(d.find("figure", "wt")), len(by("walkthrough")))
        self.assertTrue(d.find("img")[0]["a"]["src"].startswith("data:image/png;base64,"))
        self.assertEqual(len(d.find("span", "fshow")), len(by("figure")))
        self.assertEqual(len(d.find("span", "fnot")), len([b for b in by("figure") if b.get("not_drawn")]))
        self.assertIn("圖中呈現：", d.find("span", "fshow")[0]["text"])
        self.assertIn("未畫出：", d.find("span", "fnot")[0]["text"])
        kinds = sorted(e["a"]["data-kind"] for e in d.find("div", "box") if "data-kind" in e["a"])
        self.assertEqual(kinds, sorted(b["kind"] for b in by("callout")))
        self.assertEqual(len(d.find("div", "metric")), sum(len(b["items"]) for b in by("metrics")))
        self.assertEqual(len(d.find("blockquote", "quote")), len(by("quote")))
        self.assertIn(by("quote")[0]["source"], d.find("footer")[0]["text"])
        code = by("code")
        self.assertEqual(len(d.find("div", "codeblock")), len(code))
        self.assertEqual(len(d.find("code", "language-powershell")), len(code))
        self.assertEqual(d.find("code", "language-powershell")[0]["text"], code[0]["text"])
        self.assertEqual(len(d.find("div", "codecap")), len([b for b in code if b.get("caption")]))

    def test_sections_nav_rail_glossary_refs(self):
        c, d = self.content, self.dom
        sections = d.find("section", "ch")
        self.assertEqual(len(sections), len(c["sections"]) + 3)  # + 全貌 + 詞彙 + 出處
        self.assertEqual([s["a"]["id"] for s in sections][:len(c["sections"])], [s["id"] for s in c["sections"]])
        self.assertTrue(all(s["a"]["id"] for s in sections))
        self.assertEqual(len(d.find("h2")), len(sections))
        nav = [e for e in d.find("a") if "data-sec" in e["a"]]
        self.assertEqual(len(nav), len(sections))
        self.assertEqual(len(d.find("dt")), len(c["glossary"]))
        self.assertEqual(len(d.find("ol", "refs")[0:1]), 1)
        self.assertEqual(len([e for e in d.find("li") if str(e["a"].get("id", "")).startswith("r_")]), len(c["refs"]))
        # rail: one entry per section that has a summary or takeaways, carrying exactly the content's words
        rail = json.loads(cast(re.Match[str], re.search(r'<script type="application/json" id="rail-data">(.*?)</script>', self.text, re.S)).group(1))
        want = {s["id"]: s for s in c["sections"] if s.get("summary") or s.get("takeaways")}
        self.assertEqual(sorted(rail), sorted(want))
        for sid, s in want.items():
            self.assertEqual(rail[sid].get("s"), s.get("summary"))
            self.assertEqual(rail[sid].get("t"), s.get("takeaways"))
        # shell registry: every glossary term / ref label is a key, every hover token resolves
        m = cast(re.Match[str], re.search(r"window\.SITE_REFS = (\{.*?\});\nwindow\.SITE_SYMS = (\{.*?\});</script>", self.text, re.S))
        refs, syms = json.loads(m.group(1)), json.loads(m.group(2))
        self.assertEqual(sorted(syms), sorted(g["term"] for g in c["glossary"]))
        self.assertEqual(sorted(refs), sorted(r["label"] for r in c["refs"]))
        self.assertEqual(len(d.find("script", id="previews")), 1)
        for e in d.find("span", "sym"):
            self.assertIn(e["a"]["data-key"], syms)
        for e in d.find("span", "ref"):
            self.assertIn(e["a"]["data-key"], refs)

    def test_meta_and_colophon(self):
        m = self.content["meta"]
        visible = re.sub(r"<[^>]+>", "", self.text)
        for k in ("title", "subtitle", "date", "author", "purpose", "source_note"):
            self.assertIn(m[k], visible, k)
        self.assertEqual(self.dom.find("title")[0]["text"], m["title"])
        self.assertEqual(self.dom.find("h1", "title")[0]["text"], m["title"])
        self.assertIn(m["author"], self.dom.find("footer", "buildinfo")[0]["text"])

    def test_gates_all_pass(self):
        names = [n for n, _, _ in self.good_gates]
        self.assertEqual(names, ["fill_gate", "main_fill", "structure", "walkthrough"])
        for name, ok, detail in self.good_gates:
            self.assertTrue(ok, f"{name}: {detail}")

    def test_vendored_files_unedited(self):
        # One source for "unedited": the asset file at the `base` commit consumers.py recorded in
        # asset-choices.json when it vendored the file (derived; no hand-copied hash to update, fb:38c88250).
        # A newer asset (vault-ahead) is reported by `consumers.py check` and the HMI point, not here.
        # Compared line-ending-normalised: ~/.claude's eol-sync rewrites working-tree endings after a commit.
        choices = json.loads((CARRIER / "asset-choices.json").read_text(encoding="utf-8"))["assets"]
        homes = {"research-site-shell": ("pattern-template", "html-css", "research-site-shell"),
                 "prose-doc-layer": ("style", "html-css", "prose-doc-layer"),
                 "copy-feedback-button": ("ui-component", "vanilla-js", "copy-feedback-button"),
                 "article-look": ("style", "html-css", "article-look"),
                 "odometer-counter": ("ui-component", "vanilla-js", "odometer-counter"),
                 "highlighter-stroke": ("ui-appearance", "html-css", "highlighter-stroke")}
        article = self.tmp / "article-vendor.html"
        render_mod.render(self.content, SAMPLE.parent, article, look="article", ground="xuan")
        article_text = article.read_text(encoding="utf-8")
        vault = hkroots.path("WORK_ROOT", "AssetVault")
        seen = []
        for asset, decl in choices.items():
            for name, f in decl["files"].items():
                seen.append(name)
                raw = (CARRIER / f["to"]).read_bytes()
                lf = raw.replace(b"\r\n", b"\n")
                if vault and (Path(vault) / ".git").exists():
                    rel = "/".join(("assets",) + homes[asset] + (name,))
                    r = subprocess.run(["git", "-C", str(vault), "show", f"{f['base']}:{rel}"], capture_output=True)
                    self.assertEqual(r.returncode, 0, f"{name}: base {f['base']} not readable in AssetVault")
                    self.assertEqual(lf, r.stdout.replace(b"\r\n", b"\n"),
                                     f"{name}: differs from the asset at its recorded base {f['base']} (edited?)")
                page = article_text if asset == "article-look" else self.text
                self.assertIn(raw.decode("utf-8").replace("\r\n", "\n"), page, f"{name}: not inlined verbatim")
        self.assertEqual(sorted(seen), ["copy-feedback-button.css", "copy-feedback-button.js",
                                        "highlighter-stroke.css", "highlighter-stroke.js",
                                        "odometer-counter.css", "odometer-counter.js",
                                        "prose-doc-layer.css", "site.css", "site.js", "theme.css"])

    def test_metric_values_roll_only_when_the_text_is_unchanged(self):
        # Rung 0 (example table) with both verdicts: a value rolls in only when its en-US rendering equals the
        # written text, so the roll can never change what the page says; everything else stays static text.
        rolls = ["0", "2", "38.5", "1,284", "-3", "12,345.67"]
        stays = ["1200", "85%", "~3", "2.1×", "1,23", "3.", ".5", "1e3", "01", "", "N/A"]
        for v in rolls:
            a = render_mod._odometer_attrs(v)
            self.assertIn('data-intro="view"', a, v)
            self.assertIn(f'data-value="{v.replace(",", "")}"', a, v)
        for v in stays:
            self.assertEqual(render_mod._odometer_attrs(v), "", v)
        # The written value stays as the element's text (what print, no-JS and reduced motion show), and a page
        # with no rolling value inlines no odometer code.
        c = json.loads(json.dumps(self.content))
        blk = {"type": "metrics", "items": [{"label": "n", "value": "1,284"}, {"label": "p", "value": "85%"}]}
        c["sections"][0]["blocks"].append(blk)
        p = self.tmp / "odo" / "o.html"
        p.parent.mkdir(exist_ok=True)
        render_mod.render(c, SAMPLE.parent, p)
        t = p.read_text(encoding="utf-8")
        self.assertIn('data-intro="view">1,284</span>', t)
        self.assertIn('<span class="val">85%</span>', t)
        for it in (i for s in c["sections"] for b in s["blocks"] if b["type"] == "metrics" for i in b["items"]):
            it["value"] = "~" + it["value"]
        q = self.tmp / "odo" / "none.html"
        render_mod.render(c, SAMPLE.parent, q)
        self.assertNotIn("window.Odometer", q.read_text(encoding="utf-8"))
        self.assertIn("window.Odometer", t)

    def test_text_is_escaped(self):
        c = json.loads(json.dumps(self.content))
        c["sections"][0]["blocks"][0]["text"] = 'x </script><img src=x onerror=alert(1)> & "q" **b</b>**'
        c["glossary"][0]["gloss"] = "gloss </script><b>"
        p = self.tmp / "esc" / "e.html"
        p.parent.mkdir(exist_ok=True)
        render_mod.render(c, SAMPLE.parent, p)
        t = p.read_text(encoding="utf-8")
        self.assertNotIn("<img src=x", t)
        self.assertIn("&lt;img src=x onerror=alert(1)&gt;", t)
        self.assertEqual(t.count("</script>"), self.text.count("</script>"))
        self.assertTrue(gates_mod._structure(p)[0], gates_mod._structure(p)[1])

    # ---- negative controls ----------------------------------------------------------------------------

    def _structure_fails(self, name, edit, expect):
        bad = self._broken(name, edit)
        ok, detail = gates_mod._structure(bad)
        print(f"\n  [control {name}] good structure={self.good_structure[0]} ({self.good_structure[1][:60]}...)"
              f"\n  [control {name}] broken structure={ok} ({detail[:160]})")
        self.assertTrue(self.good_structure[0])
        self.assertFalse(ok, f"control {name}: the structure gate accepted a broken page")
        self.assertIn(expect, detail)
        # and through the public entry point, by name
        self.assertFalse(dict((n, o) for n, o, _ in gates_mod.gates(bad))["structure"])

    def test_control_a_missing_page_class(self):
        self._structure_fails("a-no-page-class", lambda t: t.replace(' data-page-class="document-long"', "", 1),
                              "no data-page-class")

    def test_control_b_leftover_marker(self):
        self._structure_fails("b-marker", lambda t: t.replace("<p>以前一份說明", "<p>[[g:x]] 以前一份說明", 1),
                              "unresolved '[['")

    def test_control_c_external_load(self):
        self._structure_fails("c-external", lambda t: t.replace("</main>", '<img src="https://example.com/x.png"></main>', 1),
                              "load from outside")

    def test_css_load_scan_page_with_nested_ref(self):
        """The whole page with research-site-shell's ground-texture shape (a quoted SVG data: URI holding url(%23f))
        passes `structure`; the pre-2026-12-12 regex scan refused it (for the quote, not the nested ref)."""
        page = self._broken("c-data-uri-ok", lambda t: t.replace("</style>", f"main{{background-image:{_SVG_URL}}}</style>", 1))
        ok, detail = gates_mod._structure(page)
        print(f"\n  [css-scan] page with a nested-ref data: URI: structure={ok} ({detail[:80]})")
        self.assertTrue(ok, detail)
        self.assertTrue(_OLD_CSS_LOAD.search(_SVG_URL), "the fixture must fail the old scan (positive control)")

    def test_control_c2_unclosed_style(self):
        # html.parser never hands an unclosed <style> body to handle_data, so its @import went unseen
        self._structure_fails("c2-unclosed-style",
                              lambda t: t.replace("</body>", '<style>@import "https://example.com/x.css";</body>', 1)
                              .replace("</body>", "", 1).replace("</html>", "", 1),
                              "a <style> element is never closed")
        # the finding was the unseen @import, so the load itself is asserted too
        ok, detail = gates_mod._structure(self._broken("c2-unclosed-style-load",
                                          lambda t: t.replace("</body>", '<style>@import "https://example.com/x.css";'
                                                              "</body>", 1).replace("</body>", "", 1)
                                          .replace("</html>", "", 1)))
        print(f"\n  [control c2-load] structure={ok} ({detail[:160]})")
        self.assertIn("load from outside", detail)

    def test_control_c3_script_closed_only_by_a_browser(self):
        # `</script/>` closes the script in a browser but not in html.parser, which then never sees the <img> after it
        self._structure_fails("c3-script-slash-close",
                              lambda t: t.replace("</body>", '<script>var a=1;</script/><img src="https://example.com/a.png">'
                                                  "</body>", 1),
                              "a <script> element is never closed")

    def test_control_d_section_deleted(self):
        def drop(t):
            i = t.index('<section class="ch" id="rules"')
            j = t.index("</section>", i) + len("</section>")
            return t[:i] + t[j:]
        self._structure_fails("d-section-missing", drop, "data-sections")

    def _gate_pair(self, name, css):
        bad = self._broken(name, lambda t: t.replace("</head>", f"<style>{css}</style>\n</head>", 1))
        res = dict((n, (o, d)) for n, o, d in gates_mod.gates(bad))
        good = dict((n, (o, d)) for n, o, d in self.good_gates)
        return good, res

    def test_control_e_left_anchored_blocks_fail_fill_gate(self):
        good, res = self._gate_pair("e-blocks", ".box,.twrap{max-width:560px}")
        print(f"\n  [control e] good fill_gate={good['fill_gate'][0]} ({good['fill_gate'][1]})"
              f"\n  [control e] capped fill_gate={res['fill_gate'][0]} ({res['fill_gate'][1][:200]})")
        self.assertTrue(good["fill_gate"][0])
        self.assertFalse(res["fill_gate"][0], "the fill gate accepted left-anchored 560px painted blocks")

    def test_control_g_unwrapped_url_fails_at_phone_width(self):
        """The 2026-12-08 page: a bare reference URL ran past a 375 px screen and only a person saw it. The refs section is
        content-visibility:auto, which clips the overflow, so the document's own width reads 375 either way."""
        rule = "ol.refs a{overflow-wrap:anywhere;}"
        self.assertEqual(self.text.count(rule), 1)
        url = "https://example.org/" + "e3b0c44298fc1c149afbf4c8996fb924" * 2
        with_url = re.compile(r'(<ol class="refs"[^>]*>)')

        def add(t):
            return with_url.sub(lambda m: m.group(1) + f'<li><a href="{url}">{url}</a></li>', t, count=1)
        pages = [self._broken("g-wrapped", add), self._broken("g-unwrapped", lambda t: add(t).replace(rule, ""))]
        with ThreadPoolExecutor(2) as ex:
            good, bad = ex.map(gates_mod._fill_gate, pages)
        print(f"\n  [control g] wrapped fill_gate={good[0]} ({good[1]})\n  [control g] unwrapped fill_gate={bad[0]} ({bad[1][:260]})")
        self.assertTrue(good[0], good[1])
        self.assertIn("overflow=0px", good[1])
        self.assertFalse(bad[0], "the gate accepted a page whose reference URL is cut off on a phone")
        self.assertIn("375x812m", bad[1])

    def test_control_f_capped_main_fails_main_fill(self):
        good, res = self._gate_pair("f-main", "main{max-width:640px;margin-right:auto}")
        print(f"\n  [control f] good main_fill={good['main_fill'][0]} ({good['main_fill'][1]})"
              f"\n  [control f] capped main_fill={res['main_fill'][0]} ({res['main_fill'][1][:220]})"
              f"\n  [control f] (informational) capped fill_gate={res['fill_gate'][0]}: its reach is carried by the rail / hint bar")
        self.assertTrue(good["main_fill"][0])
        self.assertFalse(res["main_fill"][0], "main_fill accepted a main column capped at 640px")


class OverviewMenusTest(unittest.TestCase):
    """v12 (design-axes §2, user ruling 2026-11-16 D4): an opening guide and a closing overview with different goals.
    Guide = route (every section in order with its question, NO takeaway text); overview = take-home (purpose
    restated, one card per section in order carrying exactly its takeaways). Negative control: a one-section
    content gets neither, so the asserted counts differ (sample 1/1 vs one-section 0/0)."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="html-explainer-menus-"))
        cls.content = json.loads(SAMPLE.read_text(encoding="utf-8"))
        p = cls.tmp / "s.html"
        render_mod.render(cls.content, SAMPLE.parent, p)
        cls.page = p.read_text(encoding="utf-8")
        cls.dom = _dom(cls.page)
        one = json.loads(json.dumps(cls.content))
        one["sections"] = one["sections"][:1]
        q = cls.tmp / "one.html"
        render_mod.render(one, SAMPLE.parent, q)
        cls.one_page = q.read_text(encoding="utf-8")
        cls.one_dom = _dom(cls.one_page)
        cls.one_structure = dict((n, (ok, d)) for n, ok, d in gates_mod.gates(q) if n == "structure")["structure"]

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def _plain(self, s):
        return render_mod._Ctx(self.content).plain(s)

    def test_guide_is_a_route_without_answers(self):
        g = self.dom.find("div", "guide")
        self.assertEqual(len(g), 1)
        block = re.search(r'<div class="guide".*?</ol></div>', self.page, re.S)
        assert block is not None, "guide block missing"
        links = re.findall(r'<a href="#([^"]+)">', block.group(0))
        self.assertEqual(links, [s["id"] for s in self.content["sections"]])
        gtext = g[0]["text"]
        for s in self.content["sections"]:
            if s.get("summary"):
                self.assertIn(self._plain(s["summary"]), gtext)
            for t in s.get("takeaways", []):
                self.assertNotIn(self._plain(t), gtext, "the guide must not hand over a takeaway")
        self.assertLess(self.page.index('class="guide"'), self.page.index(f'id="{self.content["sections"][0]["id"]}"'))

    def test_overview_is_a_take_home_map(self):
        sec = self.dom.find("section", "ch", id="x_overview")
        self.assertEqual(len(sec), 1)
        self.assertEqual(sec[0]["a"].get("data-kind"), "overview")
        cards = self.dom.find("div", "ovcard")
        self.assertEqual(len(cards), len(self.content["sections"]))
        for card, s in zip(cards, self.content["sections"]):
            self.assertIn(self._plain(s["heading"]), card["text"])
            for t in s.get("takeaways", []):
                self.assertIn(self._plain(t), card["text"])
        self.assertIn(self._plain(self.content["meta"]["purpose"]), sec[0]["text"])
        last_content = self.page.index(f'id="{self.content["sections"][-1]["id"]}"')
        self.assertLess(last_content, self.page.index('id="x_overview"'))
        self.assertLess(self.page.index('id="x_overview"'), self.page.index('id="x_glossary"'))

    def test_negative_one_section_has_no_menus(self):
        counts = (len(self.dom.find("div", "guide")), len(self.dom.find("section", "ch", id="x_overview")))
        one = (len(self.one_dom.find("div", "guide")), len(self.one_dom.find("section", "ch", id="x_overview")))
        print(f"\n  [menus] sample guide/overview={counts}  one-section={one}")
        self.assertEqual(counts, (1, 1))
        self.assertEqual(one, (0, 0))
        self.assertTrue(self.one_structure[0], self.one_structure[1])

    def test_negative_two_overview_sections_fail_structure(self):
        dup = self.page.replace('<section class="ch" id="x_overview"', '<section class="ch" id="x_overview2" data-kind="overview"><h2>重複</h2></section>\n<section class="ch" id="x_overview"', 1)
        self.assertNotEqual(dup, self.page)
        p = self.tmp / "dup.html"
        p.write_text(dup, encoding="utf-8", newline="\n")
        ok, detail = dict((n, (o, d)) for n, o, d in gates_mod.gates(p) if n == "structure")["structure"]
        print(f"\n  [menus] duplicated overview -> structure ok={ok}: {detail[:120]}")
        self.assertFalse(ok)
        self.assertIn("more than one overview section", detail)


# Awkward literal for the `code` block: backslashes, $HOME, quotes, -ExecutionPolicy Bypass, **not bold**, markup-like
# brackets, HTML-special characters, a tab and a blank line. None of it may change on the way into the page.
CODE_LITERAL = ('powershell -ExecutionPolicy Bypass -File "$HOME\\Downloads\\x"\n'
                "Write-Host '**not bold**' & <b>tag</b> \"q\"\n"
                "\n"
                "\t$a = @{ k = 'v' }[0]  # [x] [[g:nope]] [[r:nope]]")
CODE_LITERAL_NO_BRACKET_MARKERS = CODE_LITERAL.replace("[[g:nope]] [[r:nope]]", "")


def _code_content(text, schema="explainer/2", extra=None):
    blocks = [{"type": "code", "text": text, "lang": "powershell", "caption": "指令範例"}]
    if extra:
        blocks += extra
    return {"schema": schema,
            "meta": {"title": "程式碼測試", "date": "2026-11-04", "audience": "audience", "lang": "zh-TW"},
            "sections": [{"id": "c1", "heading": "指令", "blocks": blocks}]}


def _code_text_of(page_html):
    """The text a reader gets from the first <pre><code>: parsed by the browser-grade HTML parser (entities undone)."""
    d = _dom(page_html)
    hits = d.find("code")
    return hits[0]["text"] if hits else None


class CodeBlockLiteralTest(unittest.TestCase):
    """explainer/2 `code`: the text reaches the page byte for byte; a renderer that applies inline markup is caught."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="html-explainer-code-"))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def _render(self, name, content):
        p = self.tmp / name / "c.html"
        p.parent.mkdir(exist_ok=True)
        render_mod.render(content, self.tmp, p)
        return p, p.read_text(encoding="utf-8")

    def test_content_validates_with_literal_markup_like_text(self):
        from common import content as cm
        self.assertEqual(cm.validate(_code_content(CODE_LITERAL), self.tmp), [])

    def test_literal_survives_byte_for_byte(self):
        p, page = self._render("good", _code_content(CODE_LITERAL))
        got = _code_text_of(page)
        print(f"\n  [literal] expected={CODE_LITERAL!r}\n  [literal] page     ={got!r}")
        self.assertEqual(got, CODE_LITERAL)
        self.assertIn("**not bold**", cast(str, got))
        self.assertNotIn("<b>not bold</b>", page)          # no inline bold was produced from the literal
        ok, detail = gates_mod._structure(p)
        self.assertTrue(ok, detail)                         # a literal [[g:..]] in code is not an unresolved marker

    def test_negative_control_inline_markup_mutant_is_caught(self):
        """Positive control = the real renderer passes the literal check; negative = a renderer whose code path runs
        inline markup (ctx.inl) must FAIL the very same check. The asserted value is the extracted code text."""
        real_p, real_page = self._render("real", _code_content(CODE_LITERAL_NO_BRACKET_MARKERS))
        real = _code_text_of(real_page)
        original = render_mod._code
        try:
            setattr(render_mod, "_code", lambda block, ctx: f'<div class="codeblock"><pre><code>{ctx.inl(block["text"])}</code></pre></div>')
            _, mut_page = self._render("mutant", _code_content(CODE_LITERAL_NO_BRACKET_MARKERS))
        finally:
            setattr(render_mod, "_code", original)
        mutant = _code_text_of(mut_page)
        print(f"\n  [mutant] real  ={real!r}\n  [mutant] mutant={mutant!r}")
        self.assertEqual(real, CODE_LITERAL_NO_BRACKET_MARKERS)
        self.assertNotEqual(mutant, CODE_LITERAL_NO_BRACKET_MARKERS, "the literal check did not notice inline markup being applied")
        self.assertNotIn("**not bold**", cast(str, mutant))
        self.assertIn("<b>not bold</b>", mut_page)

    def test_code_is_not_inline_parsed_even_for_markers(self):
        # a [[g:..]] with no glossary entry would crash an inline-parsing renderer; the literal path never looks at it
        p, page = self._render("marker", _code_content("echo [[g:nope]] **x**"))
        self.assertEqual(_code_text_of(page), "echo [[g:nope]] **x**")


class CodeBlockPageTest(unittest.TestCase):
    """The page around a code block: readable without JS, the copy asset wired, nothing loaded from outside."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="html-explainer-codepage-"))
        cls.p = cls.tmp / "c.html"
        render_mod.render(_code_content("Get-Date"), cls.tmp, cls.p)
        cls.text = cls.p.read_text(encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_button_ships_hidden_and_pre_is_selectable_text(self):
        d = _dom(self.text)
        btn = d.find("button", "copy-feedback-button")
        self.assertEqual(len(btn), 1)
        self.assertIn("hidden", btn[0]["a"], "the copy button must ship hidden: a dead-JS page must not show a dead button")
        pre = d.find("pre")
        self.assertEqual(len(pre), 1)
        self.assertEqual(pre[0]["text"], "Get-Date")
        self.assertIn("overflow-x:auto", self.text)          # scrolls inside its own box

    def test_asset_inlined_verbatim_as_module_and_mounted(self):
        vend = CARRIER / "vendor"
        js = (vend / "copy-feedback-button.js").read_bytes().decode("utf-8").replace("\r\n", "\n")
        css = (vend / "copy-feedback-button.css").read_bytes().decode("utf-8").replace("\r\n", "\n")
        self.assertIn(js, self.text)
        self.assertIn(css, self.text)
        self.assertIn('<script type="module">', self.text)
        self.assertIn("mountCopyFeedbackButton(btn", self.text)

    def test_structure_gate_passes(self):
        ok, detail = gates_mod._structure(self.p)
        self.assertTrue(ok, detail)


V1_FIXTURE = {"schema": "explainer/1",
              "meta": {"title": "舊格式", "date": "2026-10-09", "audience": "audience", "lang": "zh-TW"},
              "sections": [{"id": "old", "heading": "第一版內容", "summary": "只用第一版的區塊。",
                            "blocks": [{"type": "para", "text": "這份內容宣告 explainer/1，**照舊**可以建。"},
                                       {"type": "bullets", "items": ["不含 code 區塊"]}]}]}


class V1BackwardCompatTest(unittest.TestCase):
    """Backward-compat control: explainer/1 content validates, renders and passes `structure` as before v11."""

    def test_v1_validates_renders_and_passes_structure(self):
        from common import content as cm
        tmp = Path(tempfile.mkdtemp(prefix="html-explainer-v1-"))
        try:
            self.assertEqual(cm.validate(V1_FIXTURE, tmp), [])
            p = tmp / "v1.html"
            render_mod.render(V1_FIXTURE, tmp, p)
            text = p.read_text(encoding="utf-8")
            ok, detail = gates_mod._structure(p)
            self.assertTrue(ok, detail)
            self.assertIn("<b>照舊</b>", text)
            self.assertNotIn("copy-feedback-button", text, "v1 content (no code block) must not carry the copy asset")
            self.assertNotIn('type="module"', text)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_v1_content_with_a_code_block_is_refused(self):
        from common import content as cm
        errs = cm.validate(_code_content("Get-Date", schema="explainer/1"), Path(tempfile.gettempdir()))
        print(f"\n  [v1+code] errors={errs[:1]}")
        self.assertTrue(errs, "explainer/1 has no code block; content that uses one must be refused")
        self.assertEqual(cm.validate(_code_content("Get-Date"), Path(tempfile.gettempdir())), [])


# The scan before 2026-12-12 (gates.py `_CSS_LOAD`), kept here only to print the old value beside the new one.
_OLD_CSS_LOAD = re.compile(r"@import|url\(\s*['\"]?(?!data:|#)", re.I)
_SVG_URL = ("url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='f'/%3E"
            "%3Crect filter='url(%23f)'/%3E%3C/svg%3E\")")
_NEON = "https://example.com/"   # every 'load' fixture points here; nothing is fetched


class CssLoadScanTest(unittest.TestCase):
    """gates._css_loads: does CSS text load anything from outside the file. Rung 0 (the fixtures below, N1-N11 from a
    Gemini 4 Neon counterexample search on 2026-12-12, each re-run here) and rung 2 (the property test)."""

    CASES = [  # (id, css, loads)
        ("svg-ref", f"body{{background-image:{_SVG_URL}}}", False),
        ("svg-ref-x2", f"body{{background-image:{_SVG_URL},\n {_SVG_URL}}}", False),
        ("data-unquoted", "a{background:url(data:image/png;base64,AAAA)}", False),
        ("data-spaced", "a{background:url( 'data:image/png;base64,AAAA' )}", False),
        ("frag", "a{mask:url(#m)}", False),
        ("svg-then-load", f"body{{background-image:{_SVG_URL}, url(\"{_NEON}x.png\")}}", True),
        ("pct23", "a{background:url(%23x)}", True),          # outside a string it is a relative URL: a load
        ("relative", "a{background:url(img/x.png)}", True),
        ("import", '@import "x.css";', True),
        ("swallow-1", f'a{{background:url("data:x"/**/)}} b{{background:url("{_NEON}a.png")}}', True),
        ("swallow-2", f"a{{background:url('data:x' 1)}} b{{background:url('{_NEON}a.png')}}", True),
        ("content-string", 'a::after{content:"url(http://x/y.png)"}', False),   # a string outside url() loads nothing
        ("font-face", f"@font-face{{font-family:x;src:url({_NEON}f.woff2) format('woff2')}}", True),
        ("N1", f'body{{background-image:image-set("{_NEON}bg.png" 1x,"{_NEON}bg-2x.png" 2x)}}', True),
        ("N2", f'body{{background-image:\\75 rl("{_NEON}bg.png")}}', True),
        ("N3", f'@\\69 mport "{_NEON}theme.css";', True),
        ("N4", f"/* url('data: */\nbody{{background-image:url(\"{_NEON}bg.png\")}}\n/* ') */", True),
        ("N5", '.b{filter:url("#blur")}', False),
        ("N6", ".c{clip-path:url( #clip )}", False),
        ("N7", '.i{background-image:url("data:image/svg+xml,<svg xmlns=\\"http://www.w3.org/2000/svg\\"/>")}', False),
        ("N8", ".i{background-image:url(\"data:image/svg+xml,%3Csvg/%3E\" /* inline icon */)}", False),
        ("N9", ".i{background-image:image-set(\"data:image/svg+xml,%3Crect filter='url(%23f)'/%3E\" 1x)}", False),
        ("N10", '@import url("data:text/css,body{color:black}");', False),
        ("N11", '/* @import "fonts.css"; */\nbody{color:#222}', False),
        # review 2026-12-12: the quoted data: URI with nothing nested is the shape the old regex really failed on
        ("quoted-data-plain", 'a{background:url("data:image/png;base64,AAAA")}', False),
        # review 2026-12-12: one case per branch the scan depends on, so removing the branch turns a case red
        ("upper-url", f"a{{background:URL({_NEON}x.png)}}", True),
        ("upper-import", f'@IMPORT "{_NEON}x.css";', True),
        ("src-string", f'@font-face{{font-family:x;src:src("{_NEON}f.woff2")}}', True),
        ("webkit-set", f'a{{background:-webkit-image-set("{_NEON}a.png" 1x)}}', True),
        ("escaped-paren", f'a{{background:image-set(url(data:image/svg+xml,%3Csvg\\)x) 1x, "{_NEON}x.png" 2x)}}', True),
        ("escaped-paren-comment", f"a{{background:url(data:x\\)/*y)}} b{{background:url({_NEON}x.png)}} /* c */", True),
        ("string-newline-ends", f'a{{content:"x\n}} b{{background:url({_NEON}x.png)}}', True),
        ("string-formfeed-ends", f'a{{content:"x\fb}} b{{background:url({_NEON}x.png)}}', True),
        ("string-cr-ends", f'a{{content:"x\rb}} b{{background:url({_NEON}x.png)}}', True),
        ("escaped-crlf-continues", f'a{{content:"x\\\r\nb"}} b{{background:url({_NEON}x.png)}}', True),
        ("unterminated-string", 'a{content:"abc', False),
        ("unterminated-comment", f"a{{color:red}} /* b{{background:url({_NEON}x.png)}}", False),
        ("trailing-backslash", "a{content:'x\\", False),
        ("import-reset-semicolon", '@import url("data:text/css,a"); a::after{content:"x.css"}', False),
        ("import-reset-brace", '@import url(data:,a) {} a::after{content:"x.css"}', False),
        ("import-then-load", f'@import url("data:text/css,a"); b{{background:url({_NEON}x.png)}}', True),
        ("namespace-url", "@namespace svg url(http://www.w3.org/2000/svg); a{color:red}", False),
        ("namespace-string", '@namespace "http://www.w3.org/1999/xhtml";', False),
        ("namespace-quoted-url", '@namespace svg url("http://www.w3.org/2000/svg");', False),
        ("namespace-then-load", f"@namespace url(http://www.w3.org/2000/svg); a{{background:url({_NEON}x.png)}}", True),
        ("empty-url", 'a{background:url()} b{background:url("")}', False),
    ]

    def test_fixtures(self):
        changed = 0
        for cid, css, want in self.CASES:
            old, new = bool(_OLD_CSS_LOAD.search(css)), gates_mod._css_loads(css)
            changed += old != new
            print(f"\n  [css-scan] {cid:15s} old={old!s:5s} new={new!s:5s} want={want}")
            self.assertEqual(new, want, f"{cid}: {css!r}")
        self.assertGreaterEqual(changed, 10, "the fixtures must separate the old scan from the new one")

    def test_property_data_payload_never_loads_and_a_later_url_always_does(self):
        """Rung 2. For any payload text, `url("data:<payload>")` with the payload's quotes and backslashes escaped
        is no load, and the same text followed by one url() to an outside file is a load. Known-true positive: the
        pre-tokenizer regex url\\(\\s*['"]?(?!data:|#) fails the first half on `url("data:ab")`, because its optional
        quote matched empty (asserted below); it guards against a return to that regex, not against the d07fd8ccb
        tokenizer."""
        from hypothesis import given, settings, strategies as st

        alphabet = st.sampled_from(list("ab:/%#()'\"\\ ;{}*,=<>\n") + ["url(", "%23", "/*", "*/", "@import "])
        payload = st.lists(alphabet, max_size=40).map("".join)

        def quoted(p):
            return '"data:' + p.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\a ") + '"'

        @settings(max_examples=400, deadline=None)
        @given(payload)
        def prop(p):
            css = f"a{{background-image:url({quoted(p)})}}"
            self.assertFalse(gates_mod._css_loads(css), css)
            self.assertTrue(gates_mod._css_loads(css + f' b{{background:url("{_NEON}z.png")}}'), css)

        prop()
        # Known-true positive: the historic bug. The old regex reads a quoted data: URI as a load even when nothing
        # is nested in it (its optional quote matches empty and the lookahead runs at the quote); review 2026-12-12.
        known = f"a{{background-image:url({quoted('ab')})}}"
        old_on_known, new_on_known = bool(_OLD_CSS_LOAD.search(known)), gates_mod._css_loads(known)
        print(f"\n  [css-scan] property known-true positive {known!r}: old load={old_on_known} new load={new_on_known}")
        self.assertTrue(old_on_known)
        self.assertFalse(new_on_known)

    def test_long_unquoted_token_scans_in_bounded_memory(self):
        """Rung 0. A 1 MB unquoted inline data URI (an embedded font or picture) is scanned with a peak far below the
        token's own size times a constant. Known-true positive in the same run: the alternation form
        (?:[^)\\\\]|\\\\[\\s\\S])* that the unrolled pattern replaced keeps per-character state and peaks above the bound."""
        import tracemalloc
        css = "a{background:url(data:font/woff2;base64," + "A" * (1 << 20) + ")} b{background:url(https://example.com/x.png)}"

        def peak():
            tracemalloc.start()
            try:
                found = gates_mod._css_loads(css)
                return found, tracemalloc.get_traced_memory()[1]
            finally:
                tracemalloc.stop()

        new_found, new_peak = peak()
        saved = gates_mod._URL_TOKEN
        try:
            gates_mod._URL_TOKEN = re.compile(r"(?:[^)\\]|\\[\s\S])*")
            old_found, old_peak = peak()
        finally:
            gates_mod._URL_TOKEN = saved
        print(f"\n  [css-scan memory] 1 MB token: unrolled peak={new_peak / 1e6:.1f} MB found={new_found}; "
              f"alternation peak={old_peak / 1e6:.1f} MB found={old_found}")
        bound = 16 * 1000 * 1000
        self.assertTrue(new_found and old_found, "the url after the long token is a load either way")
        self.assertLess(new_peak, bound)
        self.assertGreater(old_peak, bound, "the control must exceed the bound, or the bound proves nothing")

    def test_property_unquoted_data_payload_never_loads_and_a_later_url_always_does(self):
        """Rung 2, unquoted form: `url(data:<payload>)` with every character a url token cannot hold escaped is no
        load, and one later url() to an outside file is a load. Known-true positive: the previous scan cut an
        unquoted url at the first ')', escaped or not (commit d07fd8ccb); that rule, patched in, fails the property
        on the payload `a)b/*` (asserted below)."""
        from hypothesis import given, settings, strategies as st

        alphabet = st.sampled_from(list("ab:/%#()'\"\\ \t;{}*,=<>\n\f") + ["url(", "/*", "*/", "@import "])
        payload = st.lists(alphabet, max_size=40).map("".join)

        def unquoted(p):
            out = []
            for ch in p:
                if ch in "\n\r\f":
                    out.append(f"\\{ord(ch):x} ")
                elif ch in "()'\"\\ \t":
                    out.append("\\" + ch)
                else:
                    out.append(ch)
            return "data:" + "".join(out)

        def check(p):
            css = f"a{{background-image:url({unquoted(p)})}}"
            return (gates_mod._css_loads(css),
                    gates_mod._css_loads(css + f" b{{background:url({_NEON}z.png)}}"))

        @settings(max_examples=400, deadline=None)
        @given(payload)
        def prop(p):
            self.assertEqual(check(p), (False, True), unquoted(p))

        prop()
        saved = gates_mod._URL_TOKEN
        try:
            gates_mod._URL_TOKEN = re.compile(r"[^)]*")
            mutant = check("a)b/*")
        finally:
            gates_mod._URL_TOKEN = saved
        fixed = check("a)b/*")
        print(f"\n  [css-scan] unquoted known-true positive a)b/*: first-')' rule -> {mutant}, current -> {fixed}")
        self.assertNotEqual(mutant, (False, True))
        self.assertEqual(fixed, (False, True))


class NoTermStoreReaderTest(unittest.TestCase):
    """A shared copy of the carriers has no tools/lexical-authorities/lexq.py: a plain glossary still builds,
    a row with `ref` is refused. Before 2026-12-22 every page with a glossary failed there (FileNotFoundError)."""

    ROWS = [{"id": "ot", "term": "其他詞", "gloss": "一般說明"}]

    def _resolve(self, rows):
        from common import termref
        with tempfile.TemporaryDirectory() as d:
            old, termref.LEXQ_DIR = termref.LEXQ_DIR, Path(d)
            try:
                return termref.resolve({"schema": "explainer/4", "glossary": rows})
            finally:
                termref.LEXQ_DIR = old

    def test_plain_rows_build_with_one_info_line(self):
        out, errors, notes = self._resolve(self.ROWS)
        self.assertEqual(errors, [])
        self.assertEqual(out["glossary"], self.ROWS)
        self.assertEqual(len(notes), 1)
        self.assertIn("lexq.py is not installed", notes[0])

    def test_control_ref_row_is_an_error(self):
        _, errors, notes = self._resolve(self.ROWS + [{"id": "cb", "term": "碼簿", "ref": "site:course#codebook"}])
        self.assertEqual(len(errors), 1)
        self.assertIn("a `ref` row cannot be resolved", errors[0])
        self.assertEqual(notes, [])


class TableColumnFloorTest(unittest.TestCase):
    """v26: CJK text may break after every character, so a long column squeezed a short one to one character per line.
    The floor is measured on the rendered page, with the rule and with the rule removed."""

    LONG = "這一欄很長，" * 24
    #           short cell        lines at 1707 px, at 375 px (with the floor)
    CASES = [("主張", 1, 1), ("說過頭", 1, 1), ("主張 1", 1, 1), ("摘要與內文不符", 2, 3)]   # cw2, cw3, cw4, cw5
    LINES = """() => [...document.querySelectorAll('.twrap')].map(w => { const g = document.createRange();
      g.selectNodeContents(w.querySelector('tbody td:nth-child(2)'));
      return [new Set([...g.getClientRects()].map(q => Math.round(q.top / 6))).size, w.scrollWidth - w.clientWidth]; })"""
    STRIP = "() => document.querySelectorAll('.twrap td[class]').forEach(c => c.removeAttribute('class'))"

    def test_class_logic(self):
        floors = render_mod._col_floors([["No", "主張", "Latin only", "很長的一段中文內容", "是"],
                                         ["1", "主張 1", "words wrap at spaces", "短", "否"]])
        self.assertEqual(floors, {1: ' class="cw4"', 3: ' class="cw5"'},
                         "CJK columns get their longest cell, capped at 5; Latin and one-character columns get none")

    def test_many_columns_lower_the_cap(self):
        cap = lambda n: render_mod._col_floors([["很長的一段中文內容"] * n])[0]
        self.assertEqual([cap(n)[-2] for n in (1, 5, 6, 7, 8, 9, 14)], ["5", "5", "4", "3", "3", "2", "2"])

    def test_rendered_lines(self):
        from playwright.sync_api import sync_playwright
        tables = [{"type": "table", "columns": ["位置", "類", "偏離了什麼", "為什麼要緊"],
                   "rows": [["§4", short, self.LONG, self.LONG]]} for short, _, _ in self.CASES]
        tables.append({"type": "table", "columns": ["很長的欄位名稱"] * 7, "rows": [[self.LONG[:30]] * 7]})
        content = {"schema": "explainer/1",
                   "meta": {"title": "t", "date": "2026-12-22", "audience": "audience", "lang": "zh-TW", "purpose": "p"},
                   "glossary": [], "refs": [], "sections": [{"id": "s", "heading": "h", "summary": "s", "blocks": tables}]}
        with tempfile.TemporaryDirectory() as d, sync_playwright() as pw:
            browser = page_browser.launch(pw)
            try:
                for look, ground in (("plain", None), ("article", "xuan")):
                    out = Path(d) / f"{look}.html"
                    render_mod.render(content, Path(d), out, look=look, ground=ground)
                    for width, col in ((1707, 1), (375, 2)):
                        page = browser.new_page(viewport={"width": width, "height": 900})
                        page.goto(out.as_uri())
                        where = f"{look}, {width} px"
                        good = page.evaluate(self.LINES)
                        floor = "() => getComputedStyle(document.querySelector('.twrap td.cw5')).minWidth"
                        self.assertNotIn(page.evaluate(floor), ("0px", "auto"), f"{where}: no floor on screen")
                        page.emulate_media(media="print")
                        self.assertEqual(page.evaluate(floor), "0px", f"{where}: a printed sheet cannot scroll")
                        page.emulate_media(media="screen")
                        page.evaluate(self.STRIP)
                        bad = page.evaluate(self.LINES)
                        self.assertEqual([n for n, _ in good[:4]], [c[col] for c in self.CASES], where)
                        self.assertEqual([over for _, over in good[:4]], [0] * 4, f"{where}: a four-column table scrolls")
                        self.assertTrue(all(b[0] > g[0] for b, g in zip(bad[:4], good[:4])),
                                        f"{where} control: removing the floor changed nothing for one of {self.CASES}: {bad}")
                        if width == 1707:
                            self.assertEqual(good[4][1], 0, f"{where}: a seven-column table scrolls")
                        page.close()
            finally:
                browser.close()


class LookTest(unittest.TestCase):
    """v17 looks (user ruling R-look 2026-12-12). Positive: the article look carries the shell attribute, the vendored
    theme.css between site.css and the carrier layer, the reading tools, and the ground override of the chosen ground;
    resolve_look follows options > the rebuilt output's stamp > look.json. Negative controls, each with the value
    printed for both builds: plain carries none of it (byte-identical to the pre-look renderer is checked against
    main's render.py at review time, and here by the absence of every look marker); the lean rail on a page whose
    rail holds only the carrier's summaries is switched off, and forcing it back closes that rail in a browser."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="html-explainer-look-"))
        cls.content = json.loads(SAMPLE.read_text(encoding="utf-8"))
        cls.pages = {}
        for name, kw in (("plain", {}), ("xuan", {"look": "article", "ground": "xuan"}),
                         ("grid", {"look": "article", "ground": "grid"}), ("none", {"look": "article", "ground": "none"})):
            p = cls.tmp / f"{name}.html"
            render_mod.render(cls.content, SAMPLE.parent, p, **kw)
            cls.pages[name] = p.read_text(encoding="utf-8")
        meta = dict(cls.content["meta"], purpose="讀完知道甲與乙。")
        meta.pop("source_note", None)
        cls.summaries_only = {"schema": cls.content["schema"], "meta": meta, "sections": [
            {"id": f"s{i}", "heading": f"第 {i} 節", "summary": f"第 {i} 節的摘要", "takeaways": [f"第 {i} 節的重點"],
             "blocks": [{"type": "para", "text": "純文字段落。" * 40}]} for i in (1, 2)]}
        cls.so = cls.tmp / "summaries-only.html"
        render_mod.render(cls.summaries_only, SAMPLE.parent, cls.so, look="article", ground="xuan")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    # Markup markers only: the vendored site.css / site.js name data-look, data-gloss and the ground tokens in comments
    # and selectors, so a bare attribute name is in every page.
    THEME_LINE = "--ground-display:block; --ground-image:var(--ground-xuan)"

    def test_plain_carries_no_look(self):
        root = lambda page: re.search(r"<html [^>]*>", page).group(0)
        self.assertNotIn("data-look", root(self.pages["plain"]))
        self.assertIn('data-look="article"', root(self.pages["xuan"]))
        for marker in ('<div class="sidetools">', 'type="button" data-gloss>', self.THEME_LINE, "carrier layer): blocks"):
            self.assertNotIn(marker, self.pages["plain"], marker)
            self.assertIn(marker, self.pages["xuan"], marker)

    def test_article_order_and_grounds(self):
        page = self.pages["xuan"]
        self.assertTrue(re.search(r'<html [^>]*data-look="article" data-rail="lean">', page))
        theme = render_mod._vendor("theme.css")
        prose = render_mod._vendor("prose-doc-layer.css")
        i_site, i_theme = page.index("SH-26 ground layer"), page.index(theme)
        i_carrier, i_prose = page.index("html-explainer carrier layer"), page.index(prose)
        self.assertLess(i_site, i_theme)
        self.assertLess(i_theme, i_carrier)
        self.assertLess(i_carrier, i_prose, "prose-doc-layer.css is loaded last")
        for g in ("grid", "none"):
            self.assertLess(self.pages[g].index(theme), self.pages[g].index(render_mod.GROUND_CSS[g]),
                            f"the {g} override follows theme.css, so it wins")
        self.assertNotIn(render_mod.GROUND_CSS["grid"], self.pages["xuan"])
        self.assertEqual(self.pages["xuan"].count('type="button" data-gloss>'), 2, "glossary button in nav tools and rail")
        so = self.so.read_text(encoding="utf-8")
        self.assertEqual(so.count('type="button" data-gloss>'), 0, "no glossary, no glossary button")
        self.assertIn('<div class="sidetools">', so)

    def test_resolve_look_precedence(self):
        r = render_mod.resolve_look
        d_look, d_ground = render_mod.look_default()
        self.assertEqual(r()[:2], (d_look, d_ground if d_look == "article" else None))
        self.assertEqual(r("article")[:2], ("article", d_ground))
        self.assertEqual(r(None, "grid")[:2], ("article", "grid"))
        self.assertEqual(r(None, None, "article/grid")[:2], ("article", "grid"))
        self.assertEqual(r("article", None, "article/grid")[:2], ("article", "grid"))
        self.assertEqual(r(None, "none", "plain")[:2], ("article", "none"))
        self.assertEqual(r(None, None, "plain")[:2], ("plain", None))
        self.assertEqual(r(None, None, "fancy/x")[:2], r()[:2])
        self.assertEqual(r("article", None, "plain")[:2], ("article", d_ground), "plain page asked for article")
        self.assertEqual(r(None, None, "plain/")[:2], ("plain", None))
        for odd in ("", "article", "article/", "plain/x", 5, ["a"]):
            self.assertEqual(r(None, None, odd)[:2], r()[:2], f"stamp look {odd!r} falls back to look.json")
            self.assertIn("not known", r(None, None, odd)[2])
        with self.assertRaises(ValueError):
            r("plain", "grid")
        with self.assertRaises(ValueError):
            render_mod.render(self.content, SAMPLE.parent, self.tmp / "bad.html", look="article")

    def test_look_json_is_the_default(self):
        saved = render_mod.LOOK_FILE
        alt = self.tmp / "look.json"
        try:
            alt.write_text(json.dumps({"look": "article", "ground": "grid"}), encoding="utf-8")
            render_mod.LOOK_FILE = alt
            self.assertEqual(render_mod.resolve_look()[:2], ("article", "grid"))
            self.assertEqual(render_mod.resolve_look(None, None, "plain")[:2], ("plain", None),
                             "an output rebuilt in place keeps its look over the default")
            alt.write_text(json.dumps({"look": "article", "ground": "paper"}), encoding="utf-8")
            with self.assertRaises(ValueError):
                render_mod.resolve_look()
        finally:
            render_mod.LOOK_FILE = saved

    def _lean(self, content):
        p = self.tmp / "lean-probe.html"
        render_mod.render(content, SAMPLE.parent, p, look="article", ground="xuan")
        return 'data-rail="lean"' in re.search(r"<html [^>]*>", p.read_text(encoding="utf-8")).group(0)

    def test_lean_rail_branches(self):
        """Each branch of the lean decision, from what the page really emits (review 2026-12-12: a code block that
        spells data-key= used to switch lean on, and leanRail() then closed the summaries rail)."""
        base = json.loads(json.dumps(self.summaries_only))
        fig = json.loads(json.dumps(base))
        fig["sections"][0]["blocks"].append({"type": "figure", "src": "sample-figure.png", "caption": "圖",
                                             "shows": "示意"})
        bare = json.loads(json.dumps(base))
        for s in bare["sections"]:
            s.pop("summary"), s.pop("takeaways")
        spelled = json.loads(json.dumps(base))
        spelled["sections"][0]["blocks"].append({"type": "code", "lang": "html", "text": '<span data-key="x" class="tb">'})
        got = {"summaries only": self._lean(base), "a figure": self._lean(fig), "nothing for the rail": self._lean(bare),
               "a code block spelling data-key=": self._lean(spelled), "a glossary token (sample)": self._lean(self.content)}
        print(f"\n  [look] lean rail emitted: {got}")
        self.assertEqual(got, {"summaries only": False, "a figure": True, "nothing for the rail": True,
                               "a code block spelling data-key=": False, "a glossary token (sample)": True})

    def test_style_guard_covers_the_look_css(self):
        saved_a, saved_g = render_mod.ARTICLE_CSS, dict(render_mod.GROUND_CSS)
        try:
            render_mod.ARTICLE_CSS = saved_a + "/* </style> */\n"
            with self.assertRaises(ValueError):
                render_mod.render(self.content, SAMPLE.parent, self.tmp / "guard.html", look="article", ground="xuan")
            render_mod.ARTICLE_CSS = saved_a
            render_mod.GROUND_CSS["grid"] = saved_g["grid"] + "/* </style> */\n"
            with self.assertRaises(ValueError):
                render_mod.render(self.content, SAMPLE.parent, self.tmp / "guard.html", look="article", ground="grid")
        finally:
            render_mod.ARTICLE_CSS = saved_a
            render_mod.GROUND_CSS.clear()
            render_mod.GROUND_CSS.update(saved_g)

    def test_browser_alignment_and_lean_rail(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest("playwright absent")
        forced = self.tmp / "summaries-forced-lean.html"
        forced.write_text(self.so.read_text(encoding="utf-8").replace('data-look="article">',
                                                                        'data-look="article" data-rail="lean">', 1),
                          encoding="utf-8", newline="\n")
        no_center = self.tmp / "xuan-no-carrier-measure.html"
        no_center.write_text(self.pages["xuan"].replace(render_mod.ARTICLE_CSS, ""), encoding="utf-8", newline="\n")
        for g in ("xuan", "grid", "none"):
            (self.tmp / f"{g}.html").write_text(self.pages[g], encoding="utf-8", newline="\n")
        theme = render_mod._vendor("theme.css")
        swapped = self.tmp / "grid-override-before-theme.html"     # mutant: the override placed before theme.css
        swapped.write_text(self.pages["grid"].replace(theme + render_mod.GROUND_CSS["grid"],
                                                      render_mod.GROUND_CSS["grid"] + theme, 1),
                           encoding="utf-8", newline="\n")
        self.assertNotEqual(swapped.read_text(encoding="utf-8"), self.pages["grid"], "the mutant must differ")
        ground = """() => { const s = getComputedStyle(document.body, '::before');
                     return s.display + ' | ' + s.backgroundSize + ' | ' + s.backgroundImage.slice(0, 22); }"""
        lefts = """() => ['.box.def', '.guide', 'section.ch'].map(s => Math.round(document.querySelector('main > ' + s).getBoundingClientRect().left))"""
        rail = """() => getComputedStyle(document.getElementById('rail')).display + ' ' +
                   (document.querySelector('#railbody .rx') ? 'takeaways' : 'empty')"""
        with sync_playwright() as pw:
            br = page_browser.launch(pw)
            pg = br.new_page(viewport={"width": 1707, "height": 830})
            got = {}
            for name, path, js in (("xuan", self.tmp / "xuan.html", lefts), ("no-measure", no_center, lefts),
                                   ("summaries", self.so, rail), ("forced-lean", forced, rail),
                                   ("g-xuan", self.tmp / "xuan.html", ground), ("g-grid", self.tmp / "grid.html", ground),
                                   ("g-none", self.tmp / "none.html", ground), ("g-swapped", swapped, ground),
                                   ("g-plain", self.tmp / "plain.html", ground)):
                if name == "g-plain":
                    path.write_text(self.pages["plain"], encoding="utf-8", newline="\n")
                pg.goto(path.as_uri())
                pg.wait_for_timeout(250)
                got[name] = pg.evaluate(js)
            br.close()
        print(f"\n  [look] left edges purpose/guide/section: with carrier measure {got['xuan']}, without {got['no-measure']}"
              f"\n  [look] summaries-only rail: as built {got['summaries']!r}, lean forced {got['forced-lean']!r}")
        self.assertEqual(len(set(got["xuan"])), 1, "purpose box, guide and sections share one left edge")
        self.assertGreater(len(set(got["no-measure"])), 1, "control: without the carrier rule the edges differ")
        self.assertEqual(got["summaries"], "block takeaways")
        self.assertTrue(got["forced-lean"].startswith("none"), "control: the lean rail closes a summaries-only rail")
        print("  [look] body::before display | size | image: " + "; ".join(f"{k[2:]} {got[k]}" for k in got if k[:2] == "g-"))
        self.assertTrue(got["g-xuan"].startswith("block") and "svg" in got["g-xuan"], got["g-xuan"])
        self.assertTrue(got["g-grid"].startswith("block | 24px 24px") and "linear-gradient" in got["g-grid"], got["g-grid"])
        self.assertTrue(got["g-none"].startswith("none"), got["g-none"])
        self.assertTrue(got["g-plain"].startswith("none"), got["g-plain"])
        # control: theme.css sets the image after an override placed before it, so the image falls back to xuan's svg
        self.assertNotIn("linear-gradient", got["g-swapped"], "control: an override before theme.css loses the image")
        self.assertIn("svg", got["g-swapped"])


if __name__ == "__main__":
    unittest.main()

