"""paper-story survey record (survey.json, schema paper-story/survey@1) — one reader shared by lab_deck.py and story_explainer.py.

Round 10 (user ruling 2026-12-07, design 設計_呈現形式軸與survey層頁面_20261207.md §3.3): a survey carries its selection
criteria + grouping (page #5) and a comparison table with an optional our_row (page #4). This module only reads and shapes;
where the pages go is the venue's business (lab_deck.py, gate L15).

  INV-S1  our_row is printed only with a source that exists (a path; text after '#' or ' §' is a section pointer). No
          source → not printed, never estimated.
  INV-S2  a cell whose quantity differs from its column's quantity prints 「不同量：<q>」 / "different quantity: <q>".
  INV-S3  every number a comparison cell prints occurs in its paper's story.json (gate L16, WARN; unbacked_numbers()).
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render_story as RS  # noqa: E402  (profile registry, one home)
import relations as REL  # noqa: E402  (byline: one definition of a paper's author label)

SCHEMA = Path(__file__).resolve().parent.parent / "assets" / "survey.schema.json"
DIFF_Q = {"zh": "不同量", "en": "different quantity"}
SOURCE_COL = {"key": "source", "label": {"en": "Paper", "zh": "論文"}}   # prepended when comparison.columns names no 'source'


def tx(v, lang="en"):
    """A survey text: a plain string, or {en, zh} (fallback: the other language)."""
    if isinstance(v, dict):
        if "text" in v and not ({"en", "zh"} & set(v)):
            return tx(v["text"], lang)
        return v.get(lang) or v.get("zh" if lang == "en" else "en") or ""
    return "" if v is None else str(v)


def validate(sv):
    """Schema errors as strings ([] = valid; jsonschema missing → a minimal check)."""
    try:
        import jsonschema
        errs = jsonschema.Draft7Validator(json.loads(SCHEMA.read_text(encoding="utf-8"))).iter_errors(sv)
        return [f"{'/'.join(str(p) for p in e.path) or '<root>'}: {e.message[:100]}" for e in errs]
    except ImportError:
        return [k for k in ("schema", "title", "runs", "selection", "comparison") if k not in sv]


def load(path: Path):
    """(survey dict, ordered run paths, errors). Runs are ordered by selection.grouping (both venues order by group); a run in
    no group, a group naming an unknown run, or a run in two groups is an error."""
    path = Path(path)
    sv = json.loads(path.read_text(encoding="utf-8"))
    errs = validate(sv)
    runs = [(Path(r) if Path(r).is_absolute() else (path.parent / r)).resolve() for r in sv.get("runs", [])]
    by_name = {r.name: r for r in runs}
    order, seen = [], set()
    for g in sv.get("selection", {}).get("grouping", {}).get("groups", []):
        for n in g.get("runs", []):
            if n not in by_name:
                errs.append(f"group {tx(g.get('name'))!r} names run {n!r}, which is not in runs[]")
            elif n in seen:
                errs.append(f"run {n!r} is in two groups")
            else:
                seen.add(n); order.append(by_name[n])
    errs += [f"run {r.name!r} is in no group" for r in runs if r.name not in seen]
    errs += [f"run folder has no story.json: {r}" for r in runs if not (r / "story.json").is_file()]
    return sv, order, errs


def group_of(sv, run_name):
    for g in sv.get("selection", {}).get("grouping", {}).get("groups", []):
        if run_name in g.get("runs", []):
            return g
    return None


def default_columns(stories):
    """Intersection of the papers' profile comparison_columns, in the first paper's order (design §3.3)."""
    P = RS.load_profiles()
    sets = [(P.get(RS.profile_of(s)[0] or "generic") or P["generic"])["comparison_columns"] for s in stories]
    if not sets:
        return []
    keys = set.intersection(*[{c["key"] for c in cs} for cs in sets])
    return [c for c in sets[0] if c["key"] in keys]


def short_label(story):
    """'Lin 2025' — the one paper label of the lab deck (Relations nodes) and the survey table."""
    by = REL.byline(story).replace(" et al.", "")
    return f"{by} {story['source'].get('year', '')}".strip() or story["source"]["title"][:20]


def our_source_ok(src, base: Path):
    """INV-S1: the source names a file that exists (a '#…' or ' §…' tail is a section pointer)."""
    if not src or not str(src).strip():
        return False, "no source"
    p = re.split(r"#| §", str(src), 1)[0].strip()
    pp = Path(p) if Path(p).is_absolute() else base / p
    return (pp.exists(), "source exists" if pp.exists() else f"source not found: {p}")


def cell_text(cell, col, lang):
    """INV-S2: a cell measuring another quantity than its column prints 「不同量」 instead of its number."""
    q = cell.get("quantity") if isinstance(cell, dict) and "text" in cell else None
    if q and col.get("quantity") and q != col["quantity"]:
        return f"{DIFF_Q[lang]}: {q}" if lang == "en" else f"{DIFF_Q[lang]}：{q}"
    return tx(cell.get("text") if isinstance(cell, dict) and "text" in cell else cell, lang)


CELL_NUM_RE = re.compile(r"(?<![A-Za-z\d.])\d+(?:\.\d+)?")   # a number not glued to a letter (SiO2, Bi2Se3 are not numbers)


def _strings(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for v in o.values():
            yield from _strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from _strings(v)


def unbacked_numbers(sv, stories_by_run):
    """INV-S3 (round 10 follow-up, 2026-12-07): a comparison cell's facts live in the paper's run (rules/shared-collection-first.md),
    so every number a cell prints (en and zh) must occur somewhere in that run's story.json. Returns [(run, column, number)] for
    the ones that do not — a cell copied from another file (the witness's Sorger row came from an older analysis) shows up here.
    Word-level facts (a layer ORDER, a structure name) are beyond this check: they stay a reader pass."""
    out = []
    for r in sv.get("comparison", {}).get("rows", []):
        st = stories_by_run.get(r.get("run"))
        if st is None:
            continue
        have = {float(n) for s in _strings(st) for n in CELL_NUM_RE.findall(s)}
        for key, cell in (r.get("values") or {}).items():
            text = " ".join(_strings(cell.get("text") if isinstance(cell, dict) and "text" in cell else cell))
            for n in dict.fromkeys(CELL_NUM_RE.findall(text)):
                if float(n) not in have:
                    out.append((r["run"], key, n))
    return out


def table(sv, stories_by_run, base: Path, lang="en"):
    """(header, rows, our_note). rows = one per run in grouping order (+ our_row last when INV-S1 holds); our_note says why
    our_row was left out ('' when printed or absent)."""
    comp = sv.get("comparison", {})
    cols = comp.get("columns") or default_columns(list(stories_by_run.values()))
    if not any(c["key"] == "source" for c in cols):   # a row the reader cannot name is unreadable: the paper label always leads
        cols = [SOURCE_COL] + list(cols)
    header = [tx(c["label"], lang) for c in cols]
    vals = {r["run"]: r.get("values", {}) for r in comp.get("rows", [])}
    rows = []
    for name, st in stories_by_run.items():
        v = vals.get(name, {})
        rows.append([cell_text(v[c["key"]], c, lang) if c["key"] in v else (short_label(st) if c["key"] == "source" else "—") for c in cols])
    our, note = comp.get("our_row"), ""
    if our:
        ok, why = our_source_ok(our.get("source"), base)
        if ok:
            v = our.get("values", {})
            rows.append([cell_text(v[c["key"]], c, lang) if c["key"] in v else (tx(our["label"], lang) if c["key"] == "source" else "—") for c in cols])
        else:
            note = f"our_row not printed (INV-S1): {why}"
    return header, rows, note
