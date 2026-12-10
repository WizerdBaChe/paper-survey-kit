"""html-explainer `walkthrough` block (v13) and its gate, against the golden sample.

  python -X utf8 -m unittest discover -s ~/.claude/tools/carriers/html-explainer/tests -p "test_walkthrough*" -v

Positive: the golden sample's walkthrough renders; the gate passes (player builds with scripts; every step is a
still without). Negative controls, each printed with the gate detail for the good and the broken file:
  a. the data island declares an unknown format (the player refuses)  -> walkthrough False
  b. one fallback step removed (a no-script reader loses a step)       -> walkthrough False
  c. the fallback-hiding rule removed (fallback shows under the player) -> walkthrough False
  d. figure scope without :where (figure CSS outweighs state colours)  -> walkthrough False (live differs from still)
Plus: a figure whose ids clash with the page shell is refused at render; a figure <style> rule is scoped so it
cannot restyle the page (the sample's `.box` rule would otherwise hit the shell's callout boxes).
Rung 0 (example checks); each control asserts on the detail text the defect changes.
"""
import importlib.util
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
CARRIER = HERE.parent
ROOT = CARRIER.parent
SAMPLE = ROOT / "samples" / "sample.explainer.json"
sys.path.insert(0, str(ROOT))
from common import content, walkthrough  # noqa: E402


def _load(name):
    spec = importlib.util.spec_from_file_location(f"test_wt_{name}", CARRIER / f"{name}.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


render, gates = _load("render"), _load("gates")


class WalkthroughGateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="wt-gate-"))
        cls.data, _ = content.load(SAMPLE)
        cls.good = cls.tmp / "good.html"
        render.render(cls.data, SAMPLE.parent, cls.good)
        cls.text = cls.good.read_text(encoding="utf-8")
        cls.ok, cls.detail = gates._walkthrough(cls.good)
        print(f"\n  good file: ok={cls.ok} detail={cls.detail}")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def _variant(self, name, new_text):
        self.assertNotEqual(new_text, self.text, f"control {name} did not change the file")
        p = self.tmp / f"{name}.html"
        p.write_text(new_text, encoding="utf-8")
        ok, detail = gates._walkthrough(p)
        print(f"  control {name}: ok={ok} detail={detail}")
        return ok, detail

    def test_good_passes(self):
        self.assertTrue(self.ok, self.detail)
        self.assertIn("1 walkthrough", self.detail)

    def test_a_unknown_format_refused(self):
        ok, detail = self._variant("a-format", self.text.replace('"format":"walkthrough/2"', '"format":"walkthrough/9"', 1))
        self.assertFalse(ok)
        self.assertIn("refused", detail)

    def test_b_fallback_step_removed(self):
        new = re.sub(r'<li id="wt-build-flow-1-5"[^>]*>.*?</li>', "", self.text, count=1, flags=re.S)
        ok, detail = self._variant("b-step", new)
        self.assertFalse(ok)
        self.assertIn("fallback has 7 steps, data has 8", detail)

    def test_d_scope_outweighs_states(self):
        """The defect found by looking at the first build (2026-12-02): a scope selector that adds specificity
        lets the figure's own `.box{fill}` beat the player's state colours on the live page only."""
        old = ':where(step-walkthrough[data-wt="build-flow"]) .box'
        self.assertIn(old, self.text)
        ok, detail = self._variant("d-scope", self.text.replace(old, 'step-walkthrough[data-wt="build-flow"] .box'))
        self.assertFalse(ok)
        self.assertIn("live differs from still", detail)

    def test_c_fallback_not_hidden(self):
        new = self.text.replace("step-walkthrough:defined:not([data-sp-error]) .wt-fallback{display:none;}", "", 1)
        ok, detail = self._variant("c-hide", new)
        self.assertFalse(ok)
        self.assertIn("fallback shown=True", detail)


class WalkthroughRenderTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="wt-render-"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_figure_id_clash_refused(self):
        d = self.tmp / "c"
        shutil.copytree(SAMPLE.parent, d, ignore=shutil.ignore_patterns("built"))
        svg = d / "sample-walkthrough.svg"
        svg.write_text(svg.read_text(encoding="utf-8").replace('id="note"', 'id="rail"'), encoding="utf-8")
        data = json.loads((d / SAMPLE.name).read_text(encoding="utf-8"))
        wt = data["sections"][-1]["blocks"][1]
        for sc in wt["data"]["scenarios"]:
            for st in sc["steps"]:
                if "note" in st["figure"]:
                    st["figure"]["rail"] = st["figure"].pop("note")
        self.assertEqual(content.validate(data, d), [])
        with self.assertRaisesRegex(ValueError, r"figure ids \['rail'\] are also page ids"):
            render.render(data, d, self.tmp / "x.html")

    def test_figure_style_scoped(self):
        svg = walkthrough.scoped_figure((SAMPLE.parent / "sample-walkthrough.svg").read_text(encoding="utf-8"), "S")
        m = re.search(r"<style>(.*?)</style>", svg, re.S)
        assert m is not None
        rules = m.group(1)
        unscoped = [ln for ln in rules.splitlines() if ln.strip() and not ln.strip().startswith(":where(S) ")]
        print(f"\n  scoped rules: {len(rules.splitlines())}, unscoped: {unscoped}")
        self.assertEqual(unscoped, [])
        self.assertIn(":where(S) .box", rules)     # zero-specificity scope (control d is the defect it prevents)

    def test_figure_style_at_rule_refused(self):
        with self.assertRaisesRegex(ValueError, "@-rules"):
            walkthrough.scoped_figure("<svg><style>@media print{.a{fill:red}}</style></svg>", "S")


if __name__ == "__main__":
    unittest.main()
