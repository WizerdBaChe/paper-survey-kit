"""Glossary rows that cite a term store (explainer/4 `ref`), resolved at build time.

The content keeps only the CiteKey; the words come from the store, read through the protocol reader
tools/lexical-authorities/lexq.py (Term View protocol, AssetVault term-view-protocol). resolve() returns a
COPY of the content for the carriers to render, plus errors (the build fails) and notes (WARN / INFO lines the
build prints and does not fail on):

  * a row with `ref`: the key's Term View is looked up. Its `definition` becomes the row's `gloss` (the glossary
    row, T2) and its `short` the hover text (`_short`, T1); its `detail` and first source become the shell's
    tier fields (`_x`, `_r`, research-site-shell SH-27). A row whose own `gloss` matches neither the definition
    nor the short gets a WARN (same term, different wording; the store's words are shown). A key no registered
    store holds, an unregistered scheme, a key of a derived (L3) store such as `explainer:` (a derived row is not a
    source: protocol P3 links point to a lower layer) or an unreadable store is an error. A view without a
    definition keeps the row's own gloss; with none, that is an error too. These carriers render plain text, so a
    definition holding TeX (`$...$`, as the course-notes store keeps it) is not copied either: the row's own gloss is kept
    (none is an error), and a detail line holding TeX is left out of `_x`, each with an INFO line.
  * a row without `ref`: its `term` and `en` are looked up in the L1/L2 stores. An entry with a definition that
    differs from the row's gloss gets a WARN naming its key (report only, protocol P4); an unreadable store is
    an INFO line, never a failure, since nothing is copied from it.
  * no reader on this machine (lexq.py absent, as in a shared copy of the carriers): the same split, an error
    when a row has `ref`, one INFO line otherwise.

Not covered: the stamp's content digest covers the content file, not the store; a store edited after a build
does not make the page `stale`. Rebuild to pick up a changed definition.
"""
import copy
import importlib.util
import os
import re
from pathlib import Path

LEXQ_DIR = Path(__file__).resolve().parents[2] / "lexical-authorities"
DERIVED_LAYER = "L3"
CHECK_LAYERS = ("L1", "L2")
_MARKUP = re.compile(r"\[\[[grsm]:")
_TEX = re.compile(r"\$[^$]+\$")  # the course-notes store's own formula span (lexicon.py strip_tex), newlines included
_KEYLIKE = re.compile(r"^[a-z][a-z0-9-]*:\S")


def _lexq():
    spec = importlib.util.spec_from_file_location("lexq", LEXQ_DIR / "lexq.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _norm(s):
    return re.sub(r"[\s。．.、,，;；:：「」『』\"'（）()]+", "", s or "").lower()


def source_label(s):
    """Reader label of a store source: `seed:<page>` -> <page>; a bare key (lexicon:..., naer:...) -> None."""
    s = (s or "").strip()
    if s.startswith("seed:"):
        s = s[len("seed:"):]
    return None if not s or _KEYLIKE.match(s) else s


def _tiers(view):
    x = []
    for d in view.get("detail") or []:
        if d.get("text") and not _TEX.search(d["text"]):
            lab = source_label(d.get("src"))
            x.append({"text": d["text"], "src": lab} if lab else {"text": d["text"]})
    r = next((lab for lab in map(source_label, view.get("sources") or []) if lab), None)
    return x, r


def resolve(content, registry=None):
    """-> (content copy, errors, notes). Content without glossary rows is returned unchanged with no lookup."""
    rows = content.get("glossary") or []
    if not rows:
        return content, [], []
    if not (LEXQ_DIR / "lexq.py").is_file():
        why = "term-store reader tools/lexical-authorities/lexq.py is not installed"
        if any(g.get("ref") for g in rows):
            return content, [f"termref: {why}; a `ref` row cannot be resolved"], []
        return content, [], [f"INFO termref: {why}; divergence check not run"]
    lexq = _lexq()
    errors, notes = [], []
    try:
        reg = lexq.load_registry(registry or os.environ.get("LEXQ_REGISTRY") or None)
    except lexq.StoreError as e:
        if any(g.get("ref") for g in rows):
            return content, [f"termref: registry unreadable ({e}); a `ref` row cannot be resolved"], []
        return content, [], [f"INFO termref: registry unreadable ({e}); divergence check not run"]
    out = copy.deepcopy(content)
    derived = {s.get("scheme") for s in reg["stores"] if s.get("layer") == DERIVED_LAYER}
    index = None
    for g in out["glossary"]:
        where = f"glossary[{g['id']}]"
        key = g.get("ref")
        if key:
            scheme = key.split(":", 1)[0]
            if scheme in derived:
                errors.append(f"termref: {where}: ref {key} is a derived glossary row, not a source; cite the entry it took its words from")
                continue
            try:
                v = lexq.view(reg, key)
            except ValueError as e:
                errors.append(f"termref: {where}: {e}")
                continue
            except lexq.StoreError as e:
                errors.append(f"termref: {where}: store unreadable ({e})")
                continue
            if v is None:
                errors.append(f"termref: {where}: no registered store holds {key}")
                continue
            definition, short = v.get("definition"), v.get("short")
            if not definition:
                if not g.get("gloss"):
                    errors.append(f"termref: {where}: {key} has no definition to copy; write gloss")
                else:
                    notes.append(f"INFO termref: {where}: {key} has no definition; the row's own gloss is kept")
                continue
            if _MARKUP.search(definition):
                errors.append(f"termref: {where}: {key} definition carries carrier markup ([[g:/r:/s:/m:); fix the store entry")
                continue
            own = g.get("gloss")
            dropped = sum(1 for d in v.get("detail") or [] if d.get("text") and _TEX.search(d["text"]))
            if dropped:
                notes.append(f"INFO termref: {where}: {dropped} detail line(s) of {key} hold TeX; left out of the full list")
            if _TEX.search(definition) or _TEX.search(short or ""):
                if not own:
                    errors.append(f"termref: {where}: {key} definition holds TeX ($...$), which this carrier shows raw; "
                                  f"write gloss in plain text")
                    continue
                notes.append(f"INFO termref: {where}: {key} definition holds TeX; the row's own gloss is kept")
                g["_x"], g["_r"] = _tiers(v)
                continue
            if own and _norm(own) not in (_norm(definition), _norm(short)):
                notes.append(f"WARN termref: {where}: gloss differs from {key}; the store's definition is shown "
                             f"(row: {own[:40]!r}, store: {definition[:40]!r})")
            g["gloss"] = definition
            g["_short"] = short or definition
            g["_x"], g["_r"] = _tiers(v)
            continue
        if index is None:
            index, unread = _label_index(lexq, reg)
            notes += [f"INFO termref: store {n} unreadable ({why}); divergence check skipped there" for n, why in unread]
        seen = set()
        for lab in (g.get("term"), g.get("en")):
            for v in index.get(_norm(lab), []):
                if v["key"] in seen or not v.get("definition"):
                    continue
                seen.add(v["key"])
                if _norm(v["definition"]) != _norm(g.get("gloss")) and _norm(v.get("short")) != _norm(g.get("gloss")):
                    notes.append(f"WARN termref: {where}: {v['key']} defines {lab!r} differently; "
                                 f"add ref to copy it, or keep this wording on purpose")
    return out, errors, notes


def _label_index(lexq, reg):
    index, unread = {}, []
    for s in reg["stores"]:
        if s["layer"] not in CHECK_LAYERS:
            continue
        try:
            views = lexq.store_views(s)
        except lexq.StoreError as e:
            unread.append((s["name"], e))
            continue
        for v in views:
            for lab in (v["pref"].get("zh"), v["pref"].get("en")):
                if lab:
                    index.setdefault(_norm(lab), []).append(v)
    return index, unread
