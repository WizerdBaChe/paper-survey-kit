"""paper-story survey record (survey.json, schema paper-story/survey@1) — one reader shared by lab_deck.py and story_explainer.py.

Round 10 (user ruling 2026-12-07, design 設計_呈現形式軸與survey層頁面_20261207.md §3.3): a survey carries its selection
criteria + grouping (page #5) and a comparison table with an optional our_row (page #4). This module only reads and shapes;
where the pages go is the venue's business (lab_deck.py, gate L15).

  INV-S1  our_row is printed only with a source that exists (a path; text after '#' or ' §' is a section pointer). No
          source → not printed, never estimated.
  INV-S2  a cell whose quantity differs from its column's quantity prints 「不同量：<q>」 / "different quantity: <q>".
  INV-S3  every number a comparison cell prints occurs in its paper's story.json (gate L16, WARN; unbacked_numbers()).
  INV-S4  (survey@2, 2026-12-19) a paper known only from someone's slides (slide_sources) is labelled with SLIDE_MARK on
          every page that shows it, and the page says it was not deep-read; lab_deck (one-page paper slides) refuses a
          survey that has slide sources rather than skipping them silently.

  python survey.py --selftest    two-sided checks of the survey@2 slide-source path (no PowerPoint needed)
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


SLIDE_MARK = "*"   # a slide-sourced paper's label carries it; the page says what it means (never deep-read)


def slide_members(sv, base: Path):
    """survey@2 (2026-12-19): papers known only from someone's slides.
    Each slide_sources entry names a JSON file holding {"papers": [{pid, title, slide_fields, ...}]} (the
    papers.json shape) and optionally which pids to take. Returns ({pid: stub story}, errors). A stub carries source
    {title, year, venue, authors} and the slide fields verbatim, plus deep_read False — every consumer must show it as
    slide-only; INV-S3 checks its numbers against those slide fields."""
    out, errs = {}, []
    for ent in sv.get("slide_sources", []) or []:
        if not isinstance(ent, dict) or not ent.get("file"):
            errs.append(f"slide_sources entry is not {{file: ...}}: {ent!r}")
            continue
        f = Path(ent["file"])
        f = f if f.is_absolute() else (base / f)
        if not f.is_file():
            errs.append(f"slide source not found: {ent['file']}")
            continue
        try:
            raw = json.loads(f.read_text(encoding="utf-8"))
            plist = raw.get("papers") if isinstance(raw, dict) else None
            if not isinstance(plist, list) or not all(isinstance(p, dict) for p in plist):
                raise ValueError("no 'papers' list of objects")
        except ValueError as e:   # json.JSONDecodeError is a ValueError
            errs.append(f"slide source {f.name} unreadable: {e}")
            continue
        papers = {}
        for p in plist:
            if p.get("pid") in papers:
                errs.append(f"slide source {f.name} lists paper {p.get('pid')!r} twice")
            papers[p.get("pid")] = p
        want = ent["papers"] if "papers" in ent else list(papers)   # [] means none, not all
        for pid in want:
            p = papers.get(pid)
            if p is None:
                errs.append(f"slide source {f.name} has no paper {pid!r}")
                continue
            if pid in out:
                errs.append(f"slide paper {pid!r} comes from two slide sources")
                continue
            miss = [k for k in ("title", "slide_fields") if not p.get(k)]
            if miss:
                errs.append(f"slide paper {pid!r} lacks {miss}")
                continue
            authors = p.get("authors_first3") or ([p["first_author"]] if p.get("first_author") else [])
            year = p.get("year") or p.get("year_crossref") or ""
            # no slide ids/paths/DOI in the stub: INV-S3 must not find a cell's number in a file name
            out[pid] = {"source": {"title": p["title"], "year": year, "venue": p.get("venue", ""), "authors": authors},
                        "slide_fields": p["slide_fields"], "deep_read": False}
    return out, errs


def is_slide(story):
    return isinstance(story, dict) and story.get("deep_read") is False


def load_members(path: Path):
    """(survey dict, [(name, story)] in grouping order, errors): runs AND slide-sourced papers (survey@2). For consumers that
    can show a slide-only paper (the survey explainer page); lab_deck builds one-page paper slides and takes runs only (load)."""
    path = Path(path)
    sv, order, errs = load(path)
    stubs, serr = slide_members(sv, path.parent)
    run_names = {r.name for r in order} | {Path(r).name for r in sv.get("runs", [])}
    clash = sorted(set(stubs) & run_names)
    errs = [e for e in errs if not any(f"names run {n!r}" in e for n in stubs if n not in run_names)] + serr
    errs += [f"slide paper {n!r} has the name of a run: a paper is deep-read or slide-only, never both" for n in clash]
    stories = {r.name: json.loads((r / "story.json").read_text(encoding="utf-8")) for r in order if (r / "story.json").is_file()}
    for n, st in stubs.items():
        stories.setdefault(n, st)   # on a clash the deep-read story stays; the error above stops the build
    members, seen = [], set()
    for g in sv.get("selection", {}).get("grouping", {}).get("groups", []):
        for n in g.get("runs", []):
            if n in stubs and n in seen:
                errs.append(f"slide paper {n!r} is in two groups")
            if n in stories and n not in seen:
                seen.add(n); members.append((n, stories[n]))
    errs += [f"slide paper {n!r} is in no group" for n in stubs if n not in seen]
    return sv, members, errs


def load(path: Path):
    """(survey dict, ordered run paths, errors). Runs are ordered by selection.grouping (both venues order by group); a run in
    no group, a group naming an unknown run, or a run in two groups is an error. Slide-sourced papers (survey@2) are not runs:
    a group naming one is an error here and accepted by load_members."""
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
    stories = [s for s in stories if not is_slide(s)]   # a slide-only paper has no profile; it takes the deep-read papers' columns
    sets = [(P.get(RS.profile_of(s)[0] or "generic") or P["generic"])["comparison_columns"] for s in stories]
    if not sets:
        return []
    keys = set.intersection(*[{c["key"] for c in cs} for cs in sets])
    return [c for c in sets[0] if c["key"] in keys]


def short_label(story):
    """'Lin 2025' — the one paper label of the lab deck (Relations nodes) and the survey table."""
    by = REL.byline(story).replace(" et al.", "")
    label = f"{by} {story['source'].get('year', '')}".strip() or story["source"]["title"][:20]
    return label + SLIDE_MARK if is_slide(story) else label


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
        backing = st["slide_fields"] if is_slide(st) else st   # a slide-only paper is backed by its slide's words only
        have = {float(n) for s in _strings(backing) for n in CELL_NUM_RE.findall(s)}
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


def selftest():
    """survey@2 slide-source path, two-sided. Uses a slide-only survey (no runs), so no story.json, profile or PowerPoint."""
    import tempfile
    td = Path(tempfile.mkdtemp(prefix="survey-selftest-"))
    papers = {"papers": [
        {"pid": "Ada2020_x", "title": "Paper X", "first_author": "Ada", "authors_first3": ["A. Ada", "B. Bee"], "year_crossref": 2020,
         "venue": "Opt. Express", "slide_fields": {"Result": "ER=22dB at 1552nm"},
         "slides": [{"id": "D1-S6", "png": "slides/20250106meeting/slide-06.png"}], "doi": "10.1364/OE.77"},
        {"pid": "Bee2021_y", "title": "Paper Y", "first_author": "Bee", "year_crossref": 2021, "venue": "JLT",
         "slide_fields": {"Result": "ER=10.28dB"}}]}
    (td / "papers.json").write_text(json.dumps(papers), encoding="utf-8")
    base = {"schema": "paper-story/survey@2", "title": "slide survey", "runs": [],
            "slide_sources": [{"file": "papers.json"}],
            "selection": {"criteria": ["from someone's review"],
                          "grouping": {"axis": "material", "groups": [{"name": "ITO", "runs": ["Bee2021_y", "Ada2020_x"]}]}},
            "comparison": {"columns": [{"key": "source", "label": "Paper"}, {"key": "er", "label": "ER (dB)"}],
                           "rows": [{"run": "Ada2020_x", "values": {"er": "22"}}, {"run": "Bee2021_y", "values": {"er": "99"}}]}}
    checks = []

    def case(name, sv):
        p = td / f"{name}.json"
        p.write_text(json.dumps(sv), encoding="utf-8")
        return p

    sv, members, errs = load_members(case("ok", base))
    checks.append(("@2 slide-only survey loads, grouping order kept", not errs and [n for n, _ in members] == ["Bee2021_y", "Ada2020_x"]))
    labels = [short_label(s) for _, s in members]
    checks.append(("slide-only label carries the mark (INV-S4)", labels == ["Bee 2021" + SLIDE_MARK, "Ada 2020" + SLIDE_MARK]))
    _, rows, _ = table(sv, dict(members), td, "en")
    checks.append(("comparison rows built for slide papers", [r[1] for r in rows] == ["99", "22"]))
    unb = unbacked_numbers(sv, dict(members))
    checks.append(("INV-S3 reads slide fields: 99 unbacked, 22 backed", unb == [("Bee2021_y", "er", "99")]))
    nogroup = json.loads(json.dumps(base)); nogroup["selection"]["grouping"]["groups"][0]["runs"] = ["Ada2020_x"]
    checks.append(("negative: slide paper in no group is an error", any("in no group" in e for e in load_members(case("nogroup", nogroup))[2])))
    v1 = json.loads(json.dumps(base)); v1["schema"] = "paper-story/survey@1"
    e1 = load_members(case("v1", v1))[2]
    checks.append(("negative: @1 refuses slide_sources / empty runs", bool(e1)))
    missing = json.loads(json.dumps(base)); missing["slide_sources"] = [{"file": "nope.json"}]
    checks.append(("negative: a missing slide source file is an error", any("not found" in e for e in load_members(case("missing", missing))[2])))
    checks.append(("lab_deck path (load) still rejects a group naming a slide paper", any("names run" in e for e in load(case("ok2", base))[2])))
    meta = json.loads(json.dumps(base)); meta["comparison"]["rows"][0]["values"]["er"] = "6 (77)"
    sv_m, mem_m, _ = load_members(case("meta", meta))
    checks.append(("INV-S3: a number found only in slide ids/paths/DOI is NOT backed (6, 77 flagged)",
                   sorted(n for r, k, n in unbacked_numbers(sv_m, dict(mem_m)) if r == "Ada2020_x") == ["6", "77"]))
    twog = json.loads(json.dumps(base))
    twog["selection"]["grouping"]["groups"].append({"name": "again", "runs": ["Ada2020_x"]})
    checks.append(("negative: slide paper in two groups is an error", any("two groups" in e for e in load_members(case("twog", twog))[2])))
    rd = td / "Ada2020_x"; rd.mkdir(exist_ok=True); (rd / "story.json").write_text('{"source": {"title": "deep"}}', encoding="utf-8")
    clash = json.loads(json.dumps(base)); clash["runs"] = [str(rd)]
    sv_c, mem_c, e_c = load_members(case("clash", clash))
    checks.append(("negative: a slide pid equal to a run name is an error, and the deep-read story is kept",
                   any("name of a run" in e for e in e_c) and dict(mem_c)["Ada2020_x"]["source"]["title"] == "deep"))
    none_ = json.loads(json.dumps(base)); none_["slide_sources"] = [{"file": "papers.json", "papers": []}]
    checks.append(("'papers': [] takes none (both group members then unknown)",
                   sum("no group" in e or "names run" in e for e in load_members(case("none", none_))[2]) >= 1
                   and not slide_members(none_, td)[0]))
    (td / "bad.json").write_text("[1, 2]", encoding="utf-8")
    badf = json.loads(json.dumps(base)); badf["slide_sources"] = [{"file": "bad.json"}, "not-an-object"]
    e_b = load_members(case("badf", badf))[2]
    checks.append(("negative: malformed slide source is reported, not raised", any("unreadable" in e for e in e_b)
                   and any("not {file" in e for e in e_b)))
    print("survey selftest — two-sided (survey@2 slide sources)")
    ok = True
    for name, passed in checks:
        ok &= bool(passed)
        print(f"  {'PASS' if passed else 'FAIL'}  {name}")
    print("OK" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    print(__doc__)
