"""Key phrases ([[m:words]], explainer/5) in a deck: bold wherever a text can stand, never the raw marker.

  python -X utf8 -m unittest discover -s ~/.claude/tools/carriers/pptx-explainer/tests -p test_mark_deck.py -v
"""
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

CARRIERS = Path(__file__).resolve().parents[2]
PE = CARRIERS / "pptx-explainer"
SAMPLE = CARRIERS / "samples" / "sample.explainer.json"
sys.path.insert(0, str(CARRIERS))
from pptx import Presentation  # noqa: E402


def _load(name):
    spec = importlib.util.spec_from_file_location(f"pe_mark_{name}", PE / f"{name}.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


render, gates = _load("render"), _load("gates")


def runs(path):
    for slide in Presentation(str(path)).slides:
        for sh in slide.shapes:
            frames = [sh.text_frame] if sh.has_text_frame else []
            if getattr(sh, "has_table", False) and sh.has_table:
                frames += [c.text_frame for r in sh.table.rows for c in r.cells]
            for tf in frames:
                for p in tf.paragraphs:
                    yield from p.runs


class MarkDeck(unittest.TestCase):
    def test_a_key_phrase_is_bold_in_text_table_and_callout(self):
        c = json.loads(SAMPLE.read_text(encoding="utf-8"))
        c["sections"] = [s for s in c["sections"] if s["id"] != "walk"]      # its slides need a browser, not this test
        by = {b["type"]: b for s in c["sections"] for b in s["blocks"]}
        by["para"]["text"] = "前面 [[m:段落重點]] 後面"
        by["table"]["rows"][0][1] = "格子 [[m:表格重點]]"
        by["callout"]["text"] = "提醒 [[m:提示重點]] 後面"
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "m.pptx"
            render.render(c, SAMPLE.parent, out)
            got = {r.text: r.font.bold for r in runs(out)}
            ok = {n: (o, det) for n, o, det in gates.gates(out)}
        for words in ("段落重點", "表格重點", "提示重點"):
            self.assertIs(got.get(words), True, f"{words}: {[t for t in got if words[:2] in t]}")
        self.assertIsNot(got.get("前面 "), True, "control: the words around it are not bold")
        self.assertFalse([t for t in got if "[[m" in t])
        self.assertTrue(all(o for o, _ in ok.values()), ok)

    def test_a_walkthrough_caption_reaches_the_notes_as_plain_words(self):
        c = json.loads(SAMPLE.read_text(encoding="utf-8"))
        c["sections"] = [s for s in c["sections"] if s["id"] == "walk"]
        block = next(b for b in c["sections"][0]["blocks"] if b["type"] == "walkthrough")
        block["caption"] = "圖說 [[m:重點]] 與 **粗體**"
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "w.pptx"
            render.render(c, SAMPLE.parent, out)
            notes = [s.notes_slide.notes_text_frame.text for s in Presentation(str(out)).slides if s.has_notes_slide]
            ok = {n: (o, det) for n, o, det in gates.gates(out)}
        self.assertEqual(sum("說明：圖說 重點 與 粗體" in t for t in notes), 1, notes)
        self.assertTrue(all(o for o, _ in ok.values()), ok)


if __name__ == "__main__":
    unittest.main()
