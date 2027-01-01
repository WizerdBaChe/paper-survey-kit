"""Key phrases ([[m:words]], explainer/5): the rules of the content file, and the page's highlighter strokes.

  python -X utf8 -m unittest discover -s ~/.claude/tools/carriers/html-explainer/tests -p test_mark.py -v

The deck's side (bold) is pptx-explainer/tests/test_mark_deck.py.
"""
import copy
import importlib.util
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

CARRIER = Path(__file__).resolve().parents[1]
ROOT = CARRIER.parent
SAMPLE = ROOT / "samples" / "sample.explainer.json"
sys.path.insert(0, str(ROOT))
from common import content as content_mod  # noqa: E402
from common import inline  # noqa: E402
from common import termref as termref_mod  # noqa: E402
sys.path.append(str(Path(__file__).resolve().parents[4] / "hooks" / "_lib"))
import page_browser  # noqa: E402


def _load(name):
    spec = importlib.util.spec_from_file_location(f"test_mark_{name}", CARRIER / f"{name}.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


render_mod, gates_mod = _load("render"), _load("gates")
META = {"title": "標題", "date": "2026-12-22", "lang": "zh-TW", "audience": "audience"}


def page(*texts, schema="explainer/5", heading="第一節"):
    return {"schema": schema, "meta": dict(META),
            "sections": [{"id": f"s{i}", "heading": heading if i == 1 else f"第 {i} 節", "blocks": [{"type": "para", "text": t}]}
                         for i, t in enumerate(texts, 1)]}


def errors(text, schema="explainer/5"):
    return content_mod.validate(page(text, schema=schema))


class MarkRulesTest(unittest.TestCase):
    def test_tokens(self):
        self.assertEqual(inline.tokens("前 [[m:重點 a=b]] 後 **粗**"),
                         [("text", "前 "), ("mark", "重點 a=b"), ("text", " 後 "), ("bold", "粗")])
        self.assertEqual(inline.plain("前 [[m:重點]] 後"), "前 重點 後")
        self.assertEqual(inline.markers("[[m:重點]]"), [])          # words, not an id to look up
        self.assertEqual(inline.marks("[[m:甲]] [[m:乙]]"), ["甲", "乙"])

    def test_the_validator_takes_a_mark_only_where_every_carrier_can_show_it(self):
        self.assertEqual(errors("前 [[m:重點]] 後，[[m:另一個]]。"), [])
        for text, why in (("[[m:]]", "empty"), ("[[m: ]]", "plain words"), ("[[m:沒關", "never closed"), ("[[m:甲\n乙]]", "two lines"),
                          ("[[m:有 **粗** 字]]", "plain words"), ("[[m:見 [[s:s1]] 節]]", "plain words"),
                          ("[[m:外 [[m:內]] 外]]", "nested"), ("[[m:arr[0]]]", "bracket pair"), ("**粗 [[m:重點]] 體**", "inside **bold**")):
            got = errors(text)
            self.assertTrue(got and any(why in e for e in got), f"{text}: {got}")
        plain = page("x")
        plain["glossary"] = [{"id": "t", "term": "[[m:詞]]", "gloss": "說明"}]
        self.assertTrue(any(e.startswith("plain:") for e in content_mod.validate(plain)))
        walk = json.loads(SAMPLE.read_text(encoding="utf-8"))
        block = next(b for s in walk["sections"] for b in s["blocks"] if b["type"] == "walkthrough")
        block["alt"] = "圖 [[m:重點]]"
        self.assertTrue(any(e.startswith("plain:") and ".alt" in e for e in content_mod.validate(walk, SAMPLE.parent)))
        self.assertTrue(termref_mod._MARKUP.search("定義 [[m:重點]]"), "a store definition is copied in after validate()")

    def test_an_older_file_must_say_it_uses_the_new_format(self):
        for schema in ("explainer/1", "explainer/2", "explainer/3", "explainer/4"):
            got = errors("[[m:重點]]", schema)
            self.assertTrue(any("explainer/5" in e for e in got), got)
            self.assertEqual(errors("**重點**", schema), [])

    def test_code_keeps_the_characters(self):
        c = page("x")
        c["sections"][0]["blocks"].append({"type": "code", "text": "echo [[m:x]]"})
        self.assertEqual(content_mod.validate(c), [])

    def test_explainer_5_is_explainer_4_plus_the_mark(self):
        a, b = (json.loads(content_mod.SCHEMAS[f"explainer/{n}"].read_text(encoding="utf-8")) for n in (4, 5))
        for s, n in ((a, 4), (b, 5)):
            self.assertEqual(s["properties"]["schema"].pop("const"), f"explainer/{n}")
            for k in ("$id", "title", "description"):
                s.pop(k)
        self.assertEqual(a, b)


class MarkPageTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.tmp = Path(self.dir.name)

    def build(self, content, name="p.html", look="plain", ground=None):
        out = self.tmp / name
        render_mod.render(content, SAMPLE.parent, out, look=look, ground=ground)
        return out, out.read_text(encoding="utf-8")

    def test_the_phrase_is_a_mark_and_the_code_comes_only_with_it(self):
        _, t = self.build(page("前 [[m:重點 <b>&]] 後", heading="標題裡的 [[m:重點]]"))
        self.assertIn('<p>前 <mark class="hl-stroke">重點 &lt;b&gt;&amp;</mark> 後</p>', t)
        self.assertIn("window.HighlighterStroke", t)
        self.assertRegex(t, r'<a class="l1" href="#s1" data-sec>標題裡的 重點</a>')     # the side list stays plain
        self.assertNotIn("[[m:", t)
        _, old = self.build(page("前 **重點** 後"), "old.html")
        self.assertNotIn("hl-stroke", old)

    def test_a_marker_left_in_the_page_fails_the_structure_gate(self):
        out, t = self.build(page("前 [[m:重點]] 後", "第二節"))
        self.assertTrue(gates_mod._structure(out)[0], gates_mod._structure(out)[1])
        out.write_text(t.replace('<mark class="hl-stroke">重點</mark>', "[[m:重點]]"), encoding="utf-8")
        ok, detail = gates_mod._structure(out)
        self.assertFalse(ok)
        self.assertIn("unresolved", detail)

    def test_the_stroke_is_drawn_on_arrival_and_never_missing(self):
        """The shell skips far chapters (content-visibility), so the script must still see a phrase arrive."""
        from playwright.sync_api import sync_playwright
        filler = "一段用來把頁面拉長的文字。" * 60
        out, t = self.build(page("[[m:第一節的重點]]。" + filler, filler, filler, filler, filler + "[[m:最後一節的重點]]"),
                            look="article", ground="xuan")
        size = "i => getComputedStyle(document.querySelectorAll('.hl-stroke')[i]).backgroundSize.split(' ')[0]"
        still = out.with_name("still.html")
        still.write_text(t.replace("io.observe(el);", "").replace("edge.observe(el);", ""), encoding="utf-8")
        bare = out.with_name("bare.html")                # control: the stylesheet without its print rules
        bare.write_text(re.sub(r"@media print", "@media not all", t), encoding="utf-8")
        got = {}
        with sync_playwright() as pw:
            b = page_browser.launch(pw)
            for name, path, kw in (("page", out, {}), ("control", still, {}), ("reduced", out, {"reduced_motion": "reduce"})):
                pg = b.new_context(viewport={"width": 390, "height": 800}, **kw).new_page()
                pg.goto(path.as_uri())
                pg.wait_for_timeout(250)
                before = pg.evaluate(size, 1)
                if name == "page":
                    # waits for the mark (a busy machine takes longer than 250 ms); raises when it never comes
                    pg.wait_for_function("document.querySelector('.hl-stroke').classList.contains('is-drawn')", timeout=10000)
                pg.evaluate("document.querySelectorAll('.hl-stroke')[1].scrollIntoView({block: 'center'})")
                pg.wait_for_timeout(2200)
                far = pg.evaluate(size, 1)
                # Chrome 159 holds the transition of a skipped chapter until it is on screen again: go back to read it
                pg.evaluate("document.querySelector('.hl-stroke').scrollIntoView({block: 'center'})")
                pg.wait_for_timeout(1500)
                got[name] = (before, pg.evaluate(size, 0), far)
                if name == "page":
                    wide = pg.evaluate("document.documentElement.scrollWidth")
            for name, path in (("print", out), ("print-control", bare)):       # a new page: nobody has scrolled to the phrase
                pg = b.new_context(viewport={"width": 390, "height": 800}).new_page()
                pg.goto(path.as_uri())
                pg.wait_for_timeout(250)
                before = pg.evaluate(size, 1)
                pg.emulate_media(media="print")
                pg.wait_for_timeout(200)
                got[name] = (before, pg.evaluate(size, 1))
            b.close()
        print(f"\n  [mark] stroke width (far before, near, far after): {got}")
        self.assertEqual(got["page"], ("0%", "100%", "100%"))
        self.assertEqual(got["control"][2], "0%", "control: with nothing watching, the stroke never comes")
        self.assertEqual(got["reduced"], ("100%", "100%", "100%"))
        self.assertEqual(got["print"], ("0%", "100%"))
        self.assertEqual(got["print-control"], ("0%", "0%"), "control: without the print rule the phrase stays bare on paper")
        self.assertLessEqual(wide, 390)


class SampleTest(unittest.TestCase):
    def test_the_golden_sample_carries_a_mark(self):
        c = json.loads(SAMPLE.read_text(encoding="utf-8"))
        self.assertEqual(c["schema"], "explainer/5")
        self.assertTrue(re.search(r"\[\[m:.+?\]\]", json.dumps(c, ensure_ascii=False)))
        older = copy.deepcopy(c)
        older["schema"] = "explainer/4"
        self.assertTrue(content_mod.validate(older, SAMPLE.parent))


if __name__ == "__main__":
    unittest.main()
