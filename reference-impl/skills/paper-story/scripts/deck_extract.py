"""deck_extract.py — read SOMEONE ELSE'S slide deck (a multi-paper review, a
ten-paper one-page talk) into per-slide JSON: title, label->text field rows, other tables,
free text, speaker notes, picture count. The slides' own words only; nothing is inferred.

Why this exists (2026-12-19): every earlier
case hand-rolled its own reader, and python-pptx's shape API is blind to two
things real decks contain:
  1. a table whose cells hold Office Math is wrapped by PowerPoint in mc:AlternateContent;
     python-pptx does not list it as a shape at all (7 of 30 slides in that case);
  2. Office Math runs are m:t, not a:t, so even a visible table loses lambda, h_SiO2 ...
This reader takes tables from the slide XML (mc:Fallback copies skipped), keeps m:t runs in
document order, and descends into group shapes.

  python deck_extract.py <deck.pptx> [<deck.pptx> ...] --out <file.json> [--fields Structure,Features,...]
  python deck_extract.py --selftest      two-sided: the wrapped-table fixture is read by this
                                          reader and MISSED by the plain python-pptx walk

Known loss: superscript/subscript formatting is flattened (10^8 reads "108"); read the
rendered slide before quoting a number with an exponent.
"""
import argparse
import copy
import hashlib
import json
import sys
import tempfile
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.util import Inches

NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "mc": "http://schemas.openxmlformats.org/markup-compatibility/2006",
    "m": "http://schemas.openxmlformats.org/officeDocument/2006/math",
    "a14": "http://schemas.microsoft.com/office/drawing/2010/main",
}
DEFAULT_FIELDS = ("Structure", "Features", "Method", "Result", "Conclusion", "Keypoint", "Key point")
_TABLES = etree.XPath(".//a:tbl[not(ancestor::mc:Fallback)]", namespaces=NS)


_FALLBACK = "{%s}Fallback" % NS["mc"]


def _in_fallback(n, stop):
    while n is not None and n is not stop:
        if n.tag == _FALLBACK:
            return True
        n = n.getparent()
    return False


def para_text(p):
    """Text of one a:p with Office Math runs (m:t) kept in document order; a soft break (a:br)
    is a newline; text inside an mc:Fallback copy (an inline equation's plain rendering) is skipped."""
    out = []
    for n in p.iter():
        if not isinstance(n.tag, str):
            continue
        ln = etree.QName(n).localname
        if ln in ("t", "br") and not _in_fallback(n, p):
            out.append("\n" if ln == "br" else (n.text or ""))
    return "".join(out).strip()


def cell_text(tc):
    return "\n".join(t for t in (para_text(p) for p in tc.iter("{%s}p" % NS["a"])) if t)


def slide_tables(slide_el):
    for tbl in _TABLES(slide_el):
        yield [[cell_text(tc) for tc in tr.findall("a:tc", NS)] for tr in tbl.findall("a:tr", NS)]


def walk(shapes):
    for sh in shapes:
        if sh.shape_type == 6:  # group
            yield from walk(sh.shapes)
        else:
            yield sh


def field_of(label, fields):
    key = "".join(label.split()).lower()
    for f in fields:
        if key == "".join(f.split()).lower():
            return f
    return None


def read_slide(slide, idx, fields):
    field_rows, other_tables, texts, pics = {}, [], [], 0
    for tbl in slide_tables(slide._element):
        loose = []
        for cells in tbl:
            f = field_of(cells[0], fields) if len(cells) >= 2 else None
            if f:
                field_rows[f] = cells[1]
            elif any(cells):
                loose.append(cells)
        if loose:
            other_tables.append(loose)
    title = ""
    for sh in walk(slide.shapes):
        if sh.shape_type == 13:
            pics += 1
        if getattr(sh, "has_table", False) and sh.has_table:
            continue  # tables are read from the XML above
        if sh.has_text_frame:
            t = "\n".join(para_text(p._p) for p in sh.text_frame.paragraphs).strip()
            if not t:
                continue
            if sh.is_placeholder and sh.placeholder_format.type in (1, 3):  # TITLE, CENTER_TITLE
                title = title or t
            else:
                texts.append(t)
    if not title and texts:
        title = max(texts, key=len)
        texts.remove(title)
    notes = ""
    if slide.has_notes_slide and slide.notes_slide.notes_text_frame is not None:
        notes = slide.notes_slide.notes_text_frame.text.strip()
    return {"slide": idx, "title": " ".join(title.split()), "fields": field_rows,
            "other_tables": other_tables, "text": texts, "notes": notes, "pictures": pics}


def read_deck(path, fields=DEFAULT_FIELDS):
    path = Path(path)
    prs = Presentation(str(path))
    return {"file": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "slides": [read_slide(s, i, fields) for i, s in enumerate(prs.slides, 1)]}


# ---------------------------------------------------------------- selftest
def _fixture(path):
    """One slide: a title, a 2-column field table wrapped in mc:AlternateContent whose Result
    cell carries an Office Math run, inside nothing else; plus a grouped text box."""
    prs = Presentation()
    s = prs.slides.add_slide(prs.slide_layouts[5])
    s.shapes.title.text = "Fixture paper title"
    gf = s.shapes.add_table(2, 2, Inches(0.5), Inches(2), Inches(8), Inches(1))
    t = gf.table
    t.cell(0, 0).text, t.cell(0, 1).text = "Structure", "Metal grating on Si"
    t.cell(1, 0).text, t.cell(1, 1).text = "Res ult", "ER at "
    # an Office Math run inside the Result cell: a14:m > m:oMathPara > m:oMath > m:r > m:t
    p = t.cell(1, 1).text_frame.paragraphs[0]._p
    a14m = etree.SubElement(p, "{%s}m" % NS["a14"])
    omp = etree.SubElement(a14m, "{%s}oMathPara" % NS["m"])
    om = etree.SubElement(omp, "{%s}oMath" % NS["m"])
    mr = etree.SubElement(om, "{%s}r" % NS["m"])
    etree.SubElement(mr, "{%s}t" % NS["m"]).text = "λ=1550nm"
    # wrap the graphicFrame the way PowerPoint does
    el = gf._element
    parent = el.getparent()
    alt = etree.Element("{%s}AlternateContent" % NS["mc"], nsmap={"mc": NS["mc"]})
    ch = etree.SubElement(alt, "{%s}Choice" % NS["mc"], Requires="a14")
    fb = etree.SubElement(alt, "{%s}Fallback" % NS["mc"])
    parent.replace(el, alt)
    ch.append(el)
    fb_el = copy.deepcopy(el)  # a Fallback copy must not be read twice: it carries a row only it has
    fb_tbl = fb_el.find(".//{%s}tbl" % NS["a"])
    fb_tr = copy.deepcopy(fb_tbl.findall("{%s}tr" % NS["a"])[0])
    for i, tnode in enumerate(n for n in fb_tr.iter("{%s}t" % NS["a"])):
        tnode.text = "Method" if i == 0 else "FALLBACK-ONLY"
    fb_tbl.append(fb_tr)
    fb.append(fb_el)
    # an inline equation wrapped the PowerPoint way inside a text paragraph: Choice m:t, Fallback a:t
    tb = s.shapes.add_textbox(Inches(0.5), Inches(4), Inches(4), Inches(0.5)).text_frame.paragraphs[0]._p
    ialt = etree.SubElement(tb, "{%s}AlternateContent" % NS["mc"], nsmap={"mc": NS["mc"]})
    ich = etree.SubElement(etree.SubElement(ialt, "{%s}Choice" % NS["mc"], Requires="a14"), "{%s}m" % NS["a14"])
    etree.SubElement(etree.SubElement(etree.SubElement(ich, "{%s}oMath" % NS["m"]), "{%s}r" % NS["m"]), "{%s}t" % NS["m"]).text = "Q=42"
    ifb = etree.SubElement(etree.SubElement(ialt, "{%s}Fallback" % NS["mc"]), "{%s}r" % NS["a"])
    etree.SubElement(ifb, "{%s}t" % NS["a"]).text = "Q=42"
    grp = s.shapes.add_group_shape()
    grp.shapes.add_textbox(Inches(0.5), Inches(5), Inches(3), Inches(0.5)).text_frame.text = "grouped label"
    prs.save(str(path))


def _plain_walk(path):
    """The naive reader every earlier case started from: python-pptx shapes, has_table, a:t only."""
    found = {}
    for s in Presentation(str(path)).slides:
        for sh in s.shapes:
            if getattr(sh, "has_table", False) and sh.has_table:
                for r in sh.table.rows:
                    found[r.cells[0].text] = r.cells[1].text
    return found


def selftest():
    td = Path(tempfile.mkdtemp(prefix="deck-extract-selftest-"))
    fx = td / "fixture.pptx"
    _fixture(fx)
    ok = True
    got = read_deck(fx)["slides"][0]
    checks = [
        ("title read from the title placeholder", got["title"] == "Fixture paper title"),
        ("wrapped table read: Structure", got["fields"].get("Structure") == "Metal grating on Si"),
        ("label normalised ('Res ult' -> Result)", "Result" in got["fields"]),
        ("Office Math run kept in the cell", "λ=1550nm" in got["fields"].get("Result", "")),
        ("Fallback table copy not read (its extra row stays out)",
         "Method" not in got["fields"] and "FALLBACK-ONLY" not in json.dumps(got, ensure_ascii=False)),
        ("inline equation read once (Choice m:t), not again from its Fallback",
         sum(t.count("Q=42") for t in got["text"]) == 1),
        ("group shape text reached", "grouped label" in got["text"]),
    ]
    naive = _plain_walk(fx)
    checks.append(("negative control: plain python-pptx walk misses the wrapped table", naive == {}))
    print("deck_extract selftest — two-sided")
    for name, passed in checks:
        ok &= passed
        print(f"  {'PASS' if passed else 'FAIL'}  {name}")
    print("OK" if ok else "FAILED")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("decks", nargs="*")
    ap.add_argument("--out")
    ap.add_argument("--fields", help="comma-separated row labels to read as fields (default: %s)" % ",".join(DEFAULT_FIELDS))
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.decks:
        ap.error("give at least one .pptx (or --selftest)")
    fields = tuple(f.strip() for f in a.fields.split(",")) if a.fields else DEFAULT_FIELDS
    data = {"schema": "paper-story/deck-extract@1", "decks": [read_deck(d, fields) for d in a.decks]}
    text = json.dumps(data, ensure_ascii=False, indent=1) + "\n"
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8", newline="\n")
        n = sum(len(d["slides"]) for d in data["decks"])
        print(f"wrote {a.out}: {len(data['decks'])} deck(s), {n} slides")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
