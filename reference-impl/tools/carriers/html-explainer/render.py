"""html-explainer carrier: explainer/1 to explainer/5 content -> ONE self-contained .html file.

render(content, content_dir, out_path, look="plain", ground=None) -> None   (the build.py contract)
resolve_look(look, ground, previous) -> (look, ground, why)                 (build.py calls it before render)

Look (user ruling R-look 2026-12-12): `plain` is the reading shell as it was; `article` adds the shell's article
look (SH-22) with the vendored AssetVault article-look theme.css, a ground (SH-26: xuan, grid or none), the reading
tools (SH-24) and, where it cannot hide the carrier's own rail entries, the lean rail (SH-25). The default is
look.json; a build's options win; an output rebuilt in place keeps the look its stamp records.

The page is the accepted reading shell (AssetVault asset research-site-shell, vendored byte-identical
under vendor/) filled according to its DOM contract: #side nav, main > section.ch > h2, #rail[data-rail]
(本節速查), #gloss overlay, #refcard hover card, #pins, #backpill, script#previews, window.SITE_REFS /
SITE_SYMS. Vendored CSS and JS are inlined, figures are embedded as data URIs: nothing loads from outside.

Determinism: no clock, no random, no dict-order dependence; the same content (and the same figure bytes)
gives a byte-identical file. Line endings of the vendored files are normalised to LF before inlining so a
CRLF/LF checkout of the tools repo does not change the output.

Inline markup is parsed ONLY by common/inline.py; this module renders its tokens.
"""
import base64
import html
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))
from common import inline, walkthrough  # noqa: E402

VENDOR = HERE / "vendor"
PAGE_CLASS = "document-long"

# ---- looks (user ruling R-look 2026-12-12; ~/.claude/outputs/hmi-standing-light-20261210/
# 提案單_說明頁外觀殼選用_20261212.md). Values only: theme.css picks xuan; the other grounds override the ground
# tokens, as theme.css's own closing comment says (grid) or by switching the layer off (none, which also gives the
# nav and rail back their opaque ground, the shell default --chrome-bg). `initial` un-sets the token, so the shell's
# read site falls back to var(--paper) where --paper resolves; restating var(--paper) here would pin the :root value
# again, the early binding research-site-shell@3543ae2 removed (AssetVault review 2026-12-13, item 4).
LOOK_FILE = HERE / "look.json"
LOOKS = ("plain", "article")
GROUNDS = ("xuan", "grid", "none")
GROUND_CSS = {"xuan": "",
              "grid": ":root{--ground-image:var(--ground-grid);--ground-size:24px 24px;--ground-opacity:.55;}\n",
              "none": ":root{--ground-display:none;--chrome-bg:initial;}\n"}
# The article look gives the measure to header.pagehead children, section.ch, .xlinks, the pager and the footer;
# the carrier also puts the 閱讀目的 box and the 先看路線 guide straight into main, so they take the same measure.
ARTICLE_CSS = """\
/* html-explainer article look (carrier layer): blocks the carrier puts straight into main share the measure */
[data-look="article"] main > .box,[data-look="article"] main > .guide{max-width:var(--measure);margin-left:auto;margin-right:auto;}
"""
READING_TOOLS = ('<div class="sidetools"><div class="progress" data-progress hidden><span class="bar">'
                 '<span data-progress-fill></span></span><span data-progress-text>已讀 0%</span></div>{gloss}</div>')
GLOSS_BUTTON = '<button class="glossbtn" type="button" data-gloss>詞彙表 G</button>'


def look_default():
    """-> (look, ground) from look.json; a malformed file is an error, never a silent plain page."""
    try:
        d = json.loads(LOOK_FILE.read_text(encoding="utf-8"))
        look, ground = d["look"], d["ground"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise ValueError(f"{LOOK_FILE.name} unreadable: {e}") from e
    if look not in LOOKS or ground not in GROUNDS:
        raise ValueError(f"{LOOK_FILE.name}: look must be one of {LOOKS} and ground one of {GROUNDS}, "
                         f"not {look!r} / {ground!r}")
    return look, ground


def look_label(look, ground):
    """The stamp value: 'plain' or 'article/<ground>'."""
    return look if look == "plain" else f"{look}/{ground}"


def resolve_look(look=None, ground=None, previous=None):
    """-> (look, ground, why). Precedence: this build's options; else `previous`, the stamp label of the output
    being rebuilt in place ('plain' for an output stamped before looks existed); else look.json. A ground needs
    the article look, so a ground alone implies it and a ground with plain is refused (ValueError)."""
    if look is not None and look not in LOOKS:
        raise ValueError(f"look must be one of {LOOKS}, not {look!r}")
    if ground is not None and ground not in GROUNDS:
        raise ValueError(f"ground must be one of {GROUNDS}, not {ground!r}")
    if look == "plain" and ground is not None:
        raise ValueError(f"--ground {ground} needs the article look; plain has no ground")
    if look == "plain" or (look == "article" and ground) or (look is None and ground):
        return ("plain", None, "options") if look == "plain" else ("article", ground, "options")
    # look.json is read only when the options and the stamp leave something open (a malformed file never blocks a
    # build that names its look; review 2026-12-12)
    base_look, base_ground, base_why = None, None, None
    if isinstance(previous, str):
        p_look, _, p_ground = previous.partition("/")
        if p_look == "plain" and not p_ground or p_look == "article" and p_ground in GROUNDS:
            base_look, base_ground = p_look, p_ground or None
            base_why = f"the look the output being rebuilt carries ({previous})"
    if base_look is None:
        d_look, d_ground = look_default()
        base_look, base_ground = d_look, (d_ground if d_look == "article" else None)
        base_why = "look.json" if previous is None else f"look.json (stamp look {previous!r} not known)"
    if (look or base_look) == "plain":
        return "plain", None, base_why
    if base_look == "article":
        return "article", base_ground, (f"--look article, ground from {base_why}" if look else base_why)
    return "article", look_default()[1], "--look article, ground from look.json"

# Section ids of content are [a-z0-9-]; generated ids use '_' so they can never collide with them.
GLOSSARY_SID = "x_glossary"
REFS_SID = "x_refs"
OVERVIEW_SID = "x_overview"
# The two overview menus (design-axes part-principles §2, user ruling 2026-11-16 D4) appear only when there are
# at least this many sections: a one-section page has nothing to choose between and nothing to gather.
MENU_MIN_SECTIONS = 2

IMAGE_MIME = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif",
              ".webp": "image/webp", ".svg": "image/svg+xml"}
CALLOUT = {"key": ("def", "重點"), "note": ("src", "備註"), "warn": ("warn", "注意")}

# Carrier layer: only the elements the shell has no vocabulary for (steps, metrics, quote, glossary list,
# colophon labels). It adds no type tier (sizes come from the prose layer's four tiers) and no max-width.
CARRIER_CSS = """\
/* html-explainer carrier layer (not vendored) */
.pagehead{margin-bottom:8px;}
.pagehead .lead{margin:0 0 14px;color:var(--muted);}
table caption{caption-side:top;text-align:left;font-family:var(--sans);font-size:var(--pdl-meta,14px);color:var(--muted);padding:8px 10px 4px;}
/* CJK text may break after every character, so a long column squeezes a short one to one character per line; the first
   body row carries the floor its column needs (_col_floors). On a phone the floor stops at 3em, so four columns still
   fit; print drops it, because a sheet cannot scroll. */
.twrap td.cw2{min-width:calc(2em + 22px);} .twrap td.cw3{min-width:calc(3em + 22px);}
.twrap td.cw4{min-width:calc(4em + 22px);} .twrap td.cw5{min-width:calc(5em + 22px);}
@media (max-width:600px){.twrap td.cw4,.twrap td.cw5{min-width:calc(3em + 22px);}}
@media print{.twrap td[class]{min-width:0;}}
ol.steps{list-style:none;counter-reset:st;padding:0;margin:14px 0;}
ol.steps > li{counter-increment:st;display:grid;grid-template-columns:2.2em 1fr;gap:0 10px;padding:10px 0;margin:0;border-bottom:1px solid var(--line);}
ol.steps > li:last-child{border-bottom:none;}
ol.steps > li::before{content:counter(st);grid-row:1 / span 2;font-family:var(--sans);font-weight:700;color:var(--glass);}
ol.steps .st-t{font-weight:700;}
ol.steps .st-d{grid-column:2;}
.metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,200px),1fr));gap:14px;margin:16px 0;}
.metric{background:var(--plate);border:1px solid var(--line);padding:10px 14px;min-width:0;}
.metric .mv{font-size:var(--pdl-h3,20px);line-height:1.3;}
.metric .mu{font-family:var(--sans);font-size:var(--pdl-meta,14px);color:var(--muted);margin-left:4px;}
.metric .ml{font-family:var(--sans);font-weight:700;font-size:var(--pdl-meta,14px);}
.metric .mn{font-family:var(--sans);font-size:var(--pdl-meta,14px);color:var(--muted);}
blockquote.quote{margin:16px 0;padding:2px 0 2px 16px;border-left:2px solid var(--line);}
blockquote.quote p{margin:0 0 6px;}
blockquote.quote footer{font-family:var(--sans);font-size:var(--pdl-meta,14px);color:var(--muted);}
figure.tb figcaption{font-weight:700;color:var(--ink);}
figure.tb .fnotes{font-family:var(--sans);font-size:var(--pdl-meta,14px);color:var(--muted);padding:2px 0 4px;}
figure.tb .fnotes span{display:block;}
dl.gl{margin:12px 0;}
dl.gl dt{font-family:var(--sans);font-weight:700;margin-top:12px;scroll-margin-top:16px;}
dl.gl dt .en{font-weight:400;color:var(--muted);}
dl.gl dd{margin:2px 0 0;}
ol.refs{padding-left:1.6em;margin:12px 0;}
ol.refs li{scroll-margin-top:16px;}
ol.refs .rl{font-weight:700;}
ol.refs a{overflow-wrap:anywhere;}
.guide{margin:14px 0 22px;padding:10px 14px 12px;border:1px solid var(--line);}
.guide .gtag{font-family:var(--sans);font-weight:700;font-size:var(--pdl-meta,14px);color:var(--muted);margin-bottom:4px;}
.guide ol{margin:0;padding-left:1.6em;}
.guide li{margin:4px 0;}
.guide li a{font-weight:700;}
.guide li .gq{display:block;font-family:var(--sans);font-size:var(--pdl-meta,14px);color:var(--muted);}
.ovgoal{margin:6px 0 14px;}
.ovmap{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:14px;margin:12px 0 16px;}
.ovcard{background:var(--plate);border:1px solid var(--line);border-top:3px solid var(--glass);padding:10px 14px;min-width:0;}
.ovcard .ovh{display:block;font-family:var(--sans);font-weight:700;margin-bottom:4px;}
.ovcard ul{margin:4px 0 0;padding-left:18px;}
.ovcard li{margin:3px 0;}
.ovcard .ovq{font-family:var(--sans);font-size:var(--pdl-meta,14px);color:var(--muted);margin:0;}
#rail .rx .rsum{color:var(--muted);margin:0 0 6px;}
#rail .rx ul{margin:4px 0 8px;padding-left:18px;}
#rail .rx li{margin:2px 0;}
"""

# Only emitted (with the copy-button asset below) when the content has a `code` block, so explainer/1 content
# builds the same page as before the code block existed.
CODE_CSS = """\
/* html-explainer code block (carrier layer; the copy button's own CSS is the vendored asset) */
.codeblock{margin:16px 0;border:1px solid var(--line);background:var(--plate);min-width:0;}
.codeblock .codecap{font-family:var(--sans);font-weight:700;font-size:var(--pdl-meta,14px);padding:8px 12px 0;}
.codeblock .codebar{display:flex;justify-content:space-between;align-items:center;gap:10px;padding:6px 12px;font-family:var(--sans);font-size:var(--pdl-meta,14px);color:var(--muted);}
.codeblock .codebar .codelang{min-height:1em;}
.codeblock .copy-feedback-button{padding:4px 14px;border-radius:4px;font-family:var(--sans);font-size:var(--pdl-meta,14px);}
.codeblock pre{margin:0;padding:10px 12px 12px;overflow-x:auto;max-width:100%;white-space:pre;tab-size:4;border-top:1px solid var(--line);}
.codeblock code{font-family:ui-monospace,"Cascadia Mono",Consolas,Menlo,monospace;font-size:var(--pdl-meta,14px);line-height:1.5;}
"""

# Walkthrough blocks (carrier layer; the player's own CSS is the vendored asset in common/vendor/step-player).
# The fallback (every step as a still) shows without scripts, when the player refuses the data, and in print.
WALK_CSS = """\
/* html-explainer walkthrough block (carrier layer) */
figure.wt{margin:18px 0;}
figure.wt step-walkthrough{--sp-figure-min-width:520px;}
step-walkthrough:not(:defined) > [data-sp-figure]{display:none;}
step-walkthrough:defined:not([data-sp-error]) .wt-fallback{display:none;}
.wt-ftag{font-size:var(--pdl-meta,14px);color:var(--muted);margin:4px 0 8px;}
.wt-sclabel{font-weight:600;margin:10px 0 4px;}
.wt-steps{padding-left:1.4em;}
.wt-steps li{margin:0 0 14px;}
.wt-fig svg{width:100%;max-width:640px;height:auto;display:block;}
.wt-text,.wt-choices,.wt-verdict{margin:4px 0;}
.wt-choices a{margin-right:12px;}
.wt-verdict{font-weight:600;}
@media print{
  figure.wt step-walkthrough > :not(.wt-fallback){display:none !important;}
  figure.wt .wt-fallback{display:block !important;}
}
"""

# Copy buttons of `code` blocks: the AssetVault asset copy-feedback-button (vendored, inlined verbatim as a
# module script, so its `export`s are legal) mounted on every .codeblock. The button ships `hidden` and is
# revealed only by this script, so a page whose JS is dead shows a readable, selectable <pre> and no dead button.
CODE_MOUNT_JS = """\

(function(){
  var boxes = document.querySelectorAll('.codeblock');
  for (var i = 0; i < boxes.length; i++){
    (function(box){
      var btn = box.querySelector('button.copy-feedback-button'), code = box.querySelector('pre code');
      if (!btn || !code) return;
      btn.hidden = false;
      mountCopyFeedbackButton(btn, {idleLabel: '複製', successLabel: '已複製', failureLabel: '複製失敗，請手動選取', getText: function(){ return code.textContent; }});
    })(boxes[i]);
  }
})();
"""

# Carrier-owned rail extension: the shell's rail lists the tokens and figures of the section in view; the
# card also wants that section's summary and takeaways there. This script adds them on top of whatever the
# shell built, from script#rail-data (textContent only). Without it the shell's rail still works.
RAIL_JS = """\
(function(){
  'use strict';
  function fail(where, e){ try { console.error(JSON.stringify({site:'html-explainer', where:where, error:String(e && e.message || e)})); } catch(_){} }
  var D = {}, body = document.getElementById('railbody');
  try { D = JSON.parse(document.getElementById('rail-data').textContent) || {}; } catch (e) { fail('rail-data', e); }
  if (!body) return;
  function current(){
    var secs = document.querySelectorAll('main section.ch'), y = window.scrollY + 120, best = null;
    for (var i = 0; i < secs.length; i++){ if (secs[i].getBoundingClientRect().top + window.scrollY <= y) best = secs[i]; }
    return best || secs[0] || null;
  }
  function ensure(){
    try {
      var sec = current(); if (!sec) return;
      var have = body.querySelector('.rx');
      if (have && have.getAttribute('data-sec') === sec.id) return;
      if (have) body.removeChild(have);
      var d = D[sec.id]; if (!d || (!d.s && !(d.t && d.t.length))) return;
      var box = document.createElement('div'); box.className = 'rx'; box.setAttribute('data-sec', sec.id);
      if (d.s){ var s = document.createElement('div'); s.className = 'rsum'; s.textContent = d.s; box.appendChild(s); }
      if (d.t && d.t.length){
        var h = document.createElement('h3'); h.textContent = '本節重點'; box.appendChild(h);
        var ul = document.createElement('ul');
        d.t.forEach(function(t){ var li = document.createElement('li'); li.textContent = t; ul.appendChild(li); });
        box.appendChild(ul);
      }
      body.insertBefore(box, body.firstChild);
    } catch (e) { fail('rail-extra', e); }
  }
  try { new MutationObserver(ensure).observe(body, {childList: true}); } catch (e) { fail('rail-observe', e); }
  ensure();
})();
"""


def esc(s):
    return html.escape(s, quote=True)


def _vendor(name):
    text = (VENDOR / name).read_bytes().decode("utf-8").replace("\r\n", "\n")
    return text if text.endswith("\n") else text + "\n"


def _json_for_script(obj):
    """JSON that is safe inside <script>: '<' and the JS line separators never appear raw."""
    s = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return s.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


class _Ctx:
    """Id -> display maps used by the inline renderer."""

    def __init__(self, content):
        self.glossary = {g["id"]: g for g in content.get("glossary", [])}
        self.refs = {r["id"]: r for r in content.get("refs", [])}
        self.sections = {s["id"]: s for s in content["sections"]}
        used = set()
        self.gkey, self.rkey = {}, {}
        for g in content.get("glossary", []):
            self.gkey[g["id"]] = self._unique(g["term"], g["id"], used)
        for r in content.get("refs", []):
            self.rkey[r["id"]] = self._unique(r["label"], r["id"], used)
        # plain forms for places that cannot carry markup (nav, rail, <title>, SITE_* entries)
        self.p_gloss = {i: g["term"] for i, g in self.glossary.items()}
        self.p_refs = {i: r["label"] for i, r in self.refs.items()}
        self.p_secs = {i: inline.plain(s["heading"], self.p_gloss, self.p_refs) for i, s in self.sections.items()}
        # what the page really emits inside <main> (every inl() call lands there; nav, rail and cards use plain()):
        # the lean-rail decision counts these, never text that merely spells `data-key=` (review 2026-12-12)
        self.n_keys = 0
        self.n_figs = 0
        self.n_odometers = 0
        self.n_marks = 0

    @staticmethod
    def _unique(key, ident, used):
        k = key if key not in used else f"{key}（{ident}）"
        used.add(k)
        return k

    def plain(self, text):
        return inline.plain(text, self.p_gloss, self.p_refs, self.p_secs)

    def inl(self, text):
        out = []
        for kind, val in inline.tokens(text):
            if kind == "text":
                out.append(esc(val))
            elif kind == "bold":
                out.append(f"<b>{esc(val)}</b>")
            elif kind == "mark":
                self.n_marks += 1
                out.append(f'<mark class="hl-stroke">{esc(val)}</mark>')
            elif kind == "gloss":
                self.n_keys += 1
                out.append(f'<span class="sym" tabindex="0" data-key="{esc(self.gkey[val])}">{esc(self.glossary[val]["term"])}</span>')
            elif kind == "ref":
                self.n_keys += 1
                out.append(f'<span class="ref" tabindex="0" data-key="{esc(self.rkey[val])}">{esc(self.refs[val]["label"])}</span>')
            else:  # sec
                out.append(f'<a href="#{esc(val)}">{esc(self.p_secs[val])}</a>')
        return "".join(out)


# A metrics value rolls in (AssetVault odometer-counter, vendored, data-intro="view") only when it is a plain
# number whose en-US rendering is byte-identical to what the author wrote: "1,200", "38.5", "-3", "640".
# Anything else ("1200" would gain a comma, "~3", "85%", "2.1×") stays static text, so the roll never
# changes what the page says. The element keeps the written value as its text until it scrolls into view,
# which is what print, no-JS and reduced motion show.
_NUMBER = re.compile(r"-?\d+(?:,\d{3})*(?:\.\d+)?")


def _odometer_attrs(value):
    if not isinstance(value, str) or not _NUMBER.fullmatch(value):
        return ""
    dec = len(value.split(".")[1]) if "." in value else 0
    n = float(value.replace(",", ""))
    if f"{n:,.{dec}f}" != value:
        return ""
    return f' data-value="{value.replace(",", "")}" data-decimals="{dec}" data-locale="en-US" data-intro="view"'


def _figure(block, content_dir, sid, n, ctx):
    path = Path(content_dir) / block["src"]
    mime = IMAGE_MIME.get(path.suffix.lower())
    if mime is None:
        raise ValueError(f"figure {block['src']}: unsupported image type {path.suffix!r}; known {sorted(IMAGE_MIME)}")
    uri = f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")
    ctx.n_figs += 1
    # The caption stays alone in <figcaption>: the shell's rail lists figures by that element's text.
    notes = [f'<span class="fshow">圖中呈現：{ctx.inl(block["shows"])}</span>']
    if block.get("not_drawn"):
        notes.append(f'<span class="fnot">未畫出：{ctx.inl(block["not_drawn"])}</span>')
    return (f'<figure class="tb" id="{sid}-fig{n}"><img src="{uri}" alt="{esc(ctx.plain(block["caption"]))}">'
            f'<figcaption>{ctx.inl(block["caption"])}</figcaption>'
            f'<div class="fnotes">{"".join(notes)}</div></figure>')


_CJK = re.compile(r"[\u2e80-\u9fff\uf900-\ufaff\uff00-\uffef]")
COL_FLOOR_MAX = 5     # em, in a table of up to five columns; a longer cell may wrap
COL_FLOOR_SUM = 36    # em the floors of one table may take together, cell padding (1.3em) included: the article look's
                      # full reading measure is 680 px = 40em, so up to twelve columns fit there on their floors alone


def _col_floors(rows):
    """{column index: ' class="cwN"'}: the width in em the longest cell with CJK text needs to stay on one line, capped at
    COL_FLOOR_MAX, and lower in a table of six columns or more (COL_FLOOR_SUM). A column with no CJK text gets none: a
    Latin word already sets its own minimum width."""
    cap = max(2, min(COL_FLOOR_MAX, int(COL_FLOOR_SUM / max(1, len(rows[0])) - 1.3)))
    need = {}
    for row in rows:
        for i, text in enumerate(row):
            cjk = len(_CJK.findall(text))
            if cjk:
                need[i] = max(need.get(i, 0), math.ceil(cjk + 0.6 * (len(text) - cjk)))
    return {i: f' class="cw{min(n, cap)}"' for i, n in need.items() if n >= 2}


def _block(block, content_dir, sid, state, ctx):
    t = block["type"]
    if t == "para":
        return f"<p>{ctx.inl(block['text'])}</p>"
    if t == "bullets":
        return "<ul>" + "".join(f"<li>{ctx.inl(i)}</li>" for i in block["items"]) + "</ul>"
    if t == "steps":
        lis = []
        for it in block["items"]:
            d = f'<span class="st-d">{ctx.inl(it["text"])}</span>' if it.get("text") else ""
            lis.append(f'<li><span class="st-t">{ctx.inl(it["title"])}</span>{d}</li>')
        return '<ol class="steps" role="list">' + "".join(lis) + "</ol>"
    if t == "table":
        cap = f"<caption>{ctx.inl(block['caption'])}</caption>" if block.get("caption") else ""
        head = "<tr>" + "".join(f'<th scope="col">{ctx.inl(c)}</th>' for c in block["columns"]) + "</tr>"
        floors = _col_floors([[ctx.plain(c) for c in row] for row in [block["columns"], *block["rows"]]])
        rows = "".join("<tr>" + "".join(f"<td{floors.get(i, '') if r == 0 else ''}>{ctx.inl(c)}</td>" for i, c in enumerate(row)) + "</tr>"
                       for r, row in enumerate(block["rows"]))
        return f'<div class="twrap"><table>{cap}<thead>{head}</thead><tbody>{rows}</tbody></table></div>'
    if t == "figure":
        state["fig"] += 1
        return _figure(block, content_dir, sid, state["fig"], ctx)
    if t == "callout":
        cls, default = CALLOUT[block["kind"]]
        tag = ctx.inl(block["title"]) if block.get("title") else default
        return f'<div class="box {cls}" data-kind="{block["kind"]}"><span class="tag">{tag}</span>{ctx.inl(block["text"])}</div>'
    if t == "metrics":
        cells = []
        for it in block["items"]:
            unit = f'<span class="mu">{esc(it["unit"])}</span>' if it.get("unit") else ""
            note = f'<div class="mn">{ctx.inl(it["note"])}</div>' if it.get("note") else ""
            roll = _odometer_attrs(it["value"])
            if roll:
                ctx.n_odometers += 1
            cells.append(f'<div class="metric"><div class="mv"><span class="val{" odometer" if roll else ""}"{roll}>'
                         f'{esc(it["value"])}</span>{unit}</div>'
                         f'<div class="ml">{ctx.inl(it["label"])}</div>{note}</div>')
        return '<div class="metrics">' + "".join(cells) + "</div>"
    if t == "quote":
        src = f"<footer>{ctx.inl(block['source'])}</footer>" if block.get("source") else ""
        return f'<blockquote class="quote"><p>{ctx.inl(block["text"])}</p>{src}</blockquote>'
    if t == "code":
        return _code(block, ctx)
    if t == "walkthrough":
        return _walkthrough(block, content_dir, state, ctx)
    raise ValueError(f"unknown block type {t!r}")


# ids the page itself uses; a walkthrough figure id equal to one would break the shell or the player
SHELL_IDS = {"side", "rail", "railhead", "railbody", "hint", "gloss", "glosslist", "refcard", "pins", "backpill",
             "previews", "rail-data", OVERVIEW_SID, GLOSSARY_SID, REFS_SID}


def _walkthrough(block, content_dir, state, ctx):
    """A `walkthrough` block: the AssetVault step-player element (vendored in common/, inlined once per page)
    over the block's SVG figure, with a static fallback of every step (baked by common/walkthrough.snapshots,
    i.e. by the player itself). Without scripts, or when the player refuses the data, the fallback shows."""
    wid, lang = block["id"], state["lang"]
    svg_text = walkthrough.read_figure(block, content_dir)
    clash = sorted(set(walkthrough.figure_ids(svg_text)) & (SHELL_IDS | state["section_ids"]))
    if clash:
        raise ValueError(f"walkthrough {wid}: figure ids {clash} are also page ids; rename them in the figure")
    live = walkthrough.scoped_figure(svg_text, walkthrough.scope_selector(wid)).replace(
        "<svg data-sp-figure", f'<svg data-sp-figure role="img" aria-label="{esc(block["alt"])}"', 1)
    island = _json_for_script(walkthrough.player_data(block, lang))
    L, W = walkthrough.labels(lang, block["data"]), walkthrough.words(lang)
    scen_html = []
    for si, sc in enumerate(state["snaps"][wid], 1):
        anchor = lambda n: f"wt-{wid}-{si}-{n}"
        mark = {"ok": "✅", "warn": "⚠️", "fail": "❌"}.get(str((sc.get("verdict") or {}).get("status", "")), "")
        items = []
        for st in sc["steps"]:
            bits = [f'<div class="wt-fig">{st["svg"]}</div>', f'<p class="wt-text">{esc(st["text"])}</p>']
            if st["choices"]:
                links = "".join(f'<a href="#{anchor(c["n"])}">{esc(c["label"])} {esc(W["goto"].format(n=c["n"]))}</a>'
                                for c in st["choices"])
                bits.append(f'<p class="wt-choices">{esc(L["choose"])} {links}</p>')
            elif st["next_n"] is not None and st["next_n"] != st["n"] + 1:
                bits.append(f'<p class="wt-choices"><a href="#{anchor(st["next_n"])}">{esc(W["goto"].format(n=st["next_n"]))}</a></p>')
            if st["verdict"]:
                bits.append(f'<p class="wt-verdict">{esc(L["verdict"])}{esc(st["verdict"]["text"])}</p>')
            elif st["next_n"] is None and not st["choices"]:
                bits.append(f'<p class="wt-verdict">{esc(W["end"])}</p>')
            items.append(f'<li id="{anchor(st["n"])}" value="{st["n"]}">{"".join(bits)}</li>')
        scen_html.append(f'<div class="wt-sc"><div class="wt-sclabel">{mark} {esc(sc["label"])}</div>'
                         f'<ol class="wt-steps">{"".join(items)}</ol></div>')
    fallback = (f'<div class="wt-fallback"><div class="wt-ftag">{esc(W["fallback"])}</div>{"".join(scen_html)}</div>')
    cap = f'<figcaption>{ctx.inl(block["caption"])}</figcaption>' if block.get("caption") else ""
    return (f'<figure class="wt" id="wt-{esc(wid)}"><step-walkthrough data-wt="{esc(wid)}" motion="transition" '
            f'storage-key="explainer.walkthrough.interval"><script type="application/json">{island}</script>'
            f'{live}{fallback}</step-walkthrough>{cap}</figure>')


def _code(block, ctx):
    """A `code` block: literal text, NEVER passed through ctx.inl (no inline markup applies). '[' is written as
    &#91; so a literal '[[g:..]]' in a command cannot look like an unresolved marker to the structure gate; the
    browser still reads it back as '[' (textContent, selection, copy)."""
    text = esc(block["text"]).replace("[", "&#91;")
    lang = block.get("lang")
    cap = f'<div class="codecap">{ctx.inl(block["caption"])}</div>' if block.get("caption") else ""
    cls = f' class="language-{esc(lang)}"' if lang else ""
    label = f'<span class="codelang">{esc(lang)}</span>' if lang else '<span class="codelang"></span>'
    btn = '<button type="button" class="copy-feedback-button" hidden>複製</button>'
    return (f'<div class="codeblock">{cap}<div class="codebar">{label}{btn}</div>'
            f'<pre tabindex="0"><code{cls}>{text}</code></pre></div>')


def _section(sec, content_dir, ctx, page):
    state = {"fig": 0, **page}
    parts = [f'<section class="ch" id="{esc(sec["id"])}" data-kind="content">', f"<h2>{ctx.inl(sec['heading'])}</h2>"]
    if sec.get("summary"):
        parts.append(f'<div class="chsub">{ctx.inl(sec["summary"])}</div>')
    parts += [_block(b, content_dir, sec["id"], state, ctx) for b in sec["blocks"]]
    parts.append("</section>")
    return "\n".join(parts)


def _guide(secs, ctx):
    """Opening menu. Goal: choose where to read. Form: a numbered route of links, each with the question that
    section answers (its summary). No takeaways here, so the page does not hand over its answers before reading."""
    lis = []
    for s in secs:
        q = f'<span class="gq">{ctx.inl(s["summary"])}</span>' if s.get("summary") else ""
        lis.append(f'<li><a href="#{esc(s["id"])}">{esc(ctx.p_secs[s["id"]])}</a>{q}</li>')
    return ('<div class="guide" role="navigation" aria-label="本頁導覽">'
            '<div class="gtag">先看路線：這份分成幾段、每段在回答什麼</div>'
            f'<ol>{"".join(lis)}</ol></div>')


def _overview_section(meta, secs, ctx):
    """Closing menu. Goal: take the whole thing back to work. Form: the end state restated, then one card per
    section holding what to take away (its takeaways; a section without any shows its question instead)."""
    cards = []
    for i, s in enumerate(secs, 1):
        head = f'<a class="ovh" href="#{esc(s["id"])}">{i}. {esc(ctx.p_secs[s["id"]])}</a>'
        if s.get("takeaways"):
            body = "<ul>" + "".join(f"<li>{ctx.inl(t)}</li>" for t in s["takeaways"]) + "</ul>"
        elif s.get("summary"):
            body = f'<p class="ovq">{ctx.inl(s["summary"])}</p>'
        else:
            body = ""
        cards.append(f'<div class="ovcard">{head}{body}</div>')
    goal = f'<p class="ovgoal"><b>讀完能做到：</b>{ctx.inl(meta["purpose"])}</p>' if meta.get("purpose") else ""
    return (f'<section class="ch" id="{OVERVIEW_SID}" data-kind="overview">\n<h2>全貌：帶回去用</h2>\n'
            f'{goal}<div class="ovmap">{"".join(cards)}</div>\n</section>')


def _glossary_section(content, ctx):
    rows = []
    for g in content["glossary"]:
        en = f' <span class="en">({esc(g["en"])})</span>' if g.get("en") else ""
        rows.append(f'<dt id="g_{esc(g["id"])}">{esc(g["term"])}{en}</dt><dd>{ctx.inl(g["gloss"])}</dd>')
    return (f'<section class="ch" id="{GLOSSARY_SID}" data-kind="glossary">\n<h2>詞彙</h2>\n'
            f'<dl class="gl">{"".join(rows)}</dl>\n</section>')


def _refs_section(content, ctx):
    lis = []
    for r in content["refs"]:
        detail = f" — {ctx.inl(r['detail'])}" if r.get("detail") else ""
        link = f' <a href="{esc(r["href"])}" rel="noopener">{esc(r["href"])}</a>' if r.get("href") else ""
        lis.append(f'<li id="r_{esc(r["id"])}"><span class="rl">{esc(r["label"])}</span>{detail}{link}</li>')
    return (f'<section class="ch" id="{REFS_SID}" data-kind="refs">\n<h2>出處</h2>\n'
            f'<ol class="refs">{"".join(lis)}</ol>\n</section>')


def render(content, content_dir, out_path, look="plain", ground=None):
    if look not in LOOKS or (look == "article") != (ground in GROUNDS):
        raise ValueError(f"render: look {look!r} with ground {ground!r} (resolve_look gives the pair)")
    ctx = _Ctx(content)
    meta = content["meta"]
    secs = content["sections"]

    # registries for the shell's hover cards: n=true -> only explicit markers get a card (no text scanning)
    syms = {}
    for g in content.get("glossary", []):
        t = f'{g["term"]} — {g["en"]}' if g.get("en") else g["term"]
        e = {"t": t, "d": ctx.plain(g.get("_short") or g["gloss"]), "s": f"#g_{g['id']}", "n": True}
        if g.get("_r"):    # explainer/4 ref: store tier fields (research-site-shell SH-27), set by common/termref.py
            e["r"] = g["_r"]
        if g.get("_x"):
            e["x"] = g["_x"]
        syms[ctx.gkey[g["id"]]] = e
    refs = {}
    for r in content.get("refs", []):
        refs[ctx.rkey[r["id"]]] = {"t": r["label"], "d": ctx.plain(r.get("detail") or r.get("href") or r["label"]),
                                   "s": f"#r_{r['id']}", "n": True}

    menus = len(secs) >= MENU_MIN_SECTIONS
    nav = [f'<a class="l1" href="#{esc(s["id"])}" data-sec>{esc(ctx.p_secs[s["id"]])}</a>' for s in secs]
    if menus:
        nav.append(f'<a class="l1" href="#{OVERVIEW_SID}" data-sec>全貌：帶回去用</a>')
    extra = []
    if content.get("glossary"):
        extra.append(f'<a class="l1" href="#{GLOSSARY_SID}" data-sec>詞彙</a>')
    if content.get("refs"):
        extra.append(f'<a class="l1" href="#{REFS_SID}" data-sec>出處</a>')
    if extra:
        nav.append('<div class="grp">附錄</div>')
        nav += extra

    rail = {}
    for s in secs:
        d = {}
        if s.get("summary"):
            d["s"] = ctx.plain(s["summary"])
        if s.get("takeaways"):
            d["t"] = [ctx.plain(t) for t in s["takeaways"]]
        if d:
            rail[s["id"]] = d

    head_block = ['<header class="pagehead">', f'<div class="eyebrow">{esc(meta["date"])}</div>',
                  f'<h1 class="title">{ctx.inl(meta["title"])}</h1>']
    if meta.get("subtitle"):
        head_block.append(f'<p class="lead">{ctx.inl(meta["subtitle"])}</p>')
    head_block.append("</header>")
    if meta.get("purpose"):
        head_block.append(f'<div class="box def"><span class="tag">閱讀目的</span>{ctx.inl(meta["purpose"])}</div>')
    if menus:
        head_block.append(_guide(secs, ctx))

    wblocks = [(b["id"], b, content_dir) for s in secs for b in s["blocks"] if b["type"] == "walkthrough"]
    page = {"lang": meta["lang"], "section_ids": {s["id"] for s in secs},
            "snaps": walkthrough.snapshots(wblocks, meta["lang"]) if wblocks else {}}
    body_secs = [_section(s, content_dir, ctx, page) for s in secs]
    if menus:
        body_secs.append(_overview_section(meta, secs, ctx))
    if content.get("glossary"):
        body_secs.append(_glossary_section(content, ctx))
    if content.get("refs"):
        body_secs.append(_refs_section(content, ctx))

    colo = [f'<p>日期 <span class="val">{esc(meta["date"])}</span>']
    if meta.get("author"):
        colo[0] += f'　｜　作者 {esc(meta["author"])}'
    colo[0] += "</p>"
    if meta.get("source_note"):
        colo.append(f'<p>{ctx.inl(meta["source_note"])}</p>')

    css_site, css_prose, js_site = _vendor("site.css"), _vendor("prose-doc-layer.css"), _vendor("site.js")
    has_code = any(b["type"] == "code" for s in secs for b in s["blocks"])
    css_copy = _vendor("copy-feedback-button.css") + "\n" + CODE_CSS if has_code else ""
    js_copy = _vendor("copy-feedback-button.js") + CODE_MOUNT_JS if has_code else ""
    has_odo = ctx.n_odometers > 0
    css_copy += (_vendor("odometer-counter.css") + "\n") if has_odo else ""
    js_odo = _vendor("odometer-counter.js") if has_odo else ""
    # key phrases ([[m:words]], explainer/5): AssetVault highlighter-stroke, only on a page that has one
    has_mark = ctx.n_marks > 0
    css_copy += (_vendor("highlighter-stroke.css") + "\n") if has_mark else ""
    js_mark = _vendor("highlighter-stroke.js") if has_mark else ""
    css_wt = walkthrough.player_css() + "\n" + WALK_CSS if wblocks else ""
    js_wt = walkthrough.player_js() if wblocks else ""
    article = look == "article"
    css_look = (_vendor("theme.css") + GROUND_CSS[ground]) if article else ""
    css_carrier = CARRIER_CSS + (ARTICLE_CSS if article else "")
    body_html = "\n".join(body_secs)
    # SH-25 closes the rail of a page with no decorated token and no figure; this carrier also writes each
    # section's summary and takeaways into the rail (RAIL_JS), which the shell does not count, so the lean rail is
    # only switched on where it cannot hide them: leanRail() keeps the rail when main has a span[data-key] (every
    # one is written by ctx.inl, counted in n_keys) or a figure.tb (written by _figure, counted in n_figs).
    lean = article and bool(ctx.n_keys or ctx.n_figs or not rail)
    root_attrs = (' data-look="article"' + (' data-rail="lean"' if lean else "")) if article else ""
    gloss_btn = GLOSS_BUTTON if content.get("glossary") else ""
    side_tools = ("\n" + READING_TOOLS.format(gloss=gloss_btn)) if article else ""
    rail_tools = gloss_btn if article else ""
    look_style = f"<style>\n{css_look}</style>\n" if article else ""
    if ("</style" in (css_site + css_look + css_prose + css_carrier + css_copy + css_wt).lower()
            or "</script" in (js_site + RAIL_JS + js_copy + js_wt + js_odo + js_mark).lower()):
        raise ValueError("inlined asset contains a closing style/script tag; refusing to build a broken page")
    copy_style = f"<style>\n{css_copy}</style>\n" if css_copy else ""
    copy_script = f'<script type="module">\n{js_copy}</script>\n' if has_code else ""
    copy_style += f"<style>\n{css_wt}</style>\n" if wblocks else ""
    copy_script += f"<script>\n{js_wt}</script>\n" if wblocks else ""
    copy_script += f"<script>\n{js_odo}</script>\n" if has_odo else ""
    copy_script += f"<script>\n{js_mark}</script>\n" if has_mark else ""

    doc = f"""<!doctype html>
<html lang="{esc(meta['lang'])}" data-page-class="{PAGE_CLASS}" data-audience="{esc(meta['audience'])}"{root_attrs}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(ctx.plain(meta['title']))}</title>
<style>
{css_site}</style>
{look_style}<style>
{css_carrier}</style>
{copy_style}<style>
{css_prose}</style>
</head>
<body>
<nav id="side" aria-label="章節導覽"><h1>{esc(ctx.plain(meta['title']))}</h1><div class="sub">{esc(ctx.plain(meta.get('subtitle', '')))}</div>{side_tools}
{chr(10).join(nav)}
</nav>
<main data-sections="{esc(','.join(s['id'] for s in secs))}">
{chr(10).join(head_block)}
{body_html}
<footer class="buildinfo">{''.join(colo)}</footer>
</main>
<aside id="rail" data-rail aria-label="本節速查">{rail_tools}<div id="railhead"></div><div id="railbody"></div></aside>
<div id="hint"><span>虛線詞彙與出處：滑過看說明 · 點擊跳到定義處 · ⌫ 返回 · G 詞彙表</span><button class="hx" type="button" aria-label="收合這條提示">×</button></div>
<div id="gloss" role="dialog" aria-label="詞彙表"><div class="panel"><div id="glosslist"></div></div></div>
<div id="refcard" role="tooltip"></div>
<div id="pins" aria-label="釘選的預覽卡片"></div>
<button id="backpill" type="button">↩ 返回（Backspace）</button>
<script type="application/json" id="previews">{{}}</script>
<script type="application/json" id="rail-data">{_json_for_script(rail)}</script>
<script>window.SITE_REFS = {_json_for_script(refs)};
window.SITE_SYMS = {_json_for_script(syms)};</script>
<script>
{js_site}</script>
<script>
{RAIL_JS}</script>
{copy_script}</body>
</html>
"""
    Path(out_path).write_text(doc, encoding="utf-8", newline="\n")
