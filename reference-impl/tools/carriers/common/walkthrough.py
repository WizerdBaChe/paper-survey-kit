"""Walkthrough blocks (explainer/3): validation and per-step snapshots, shared by every carrier.

The AssetVault step-player (vendor/step-player, taken by consumers.py in sync mode, see common/asset-choices.json)
is the ONLY implementation of what a step does to the figure. Nothing here re-implements a channel:
  * validate() runs the player model's validate() and normalize() in node (walkthrough_model.js);
  * snapshots() drives the real <step-walkthrough> element in headless Chromium, walks every step of every
    scenario in reading order, and bakes each step's computed look into a standalone SVG (ids prefixed, host
    <style> dropped), optionally with a PNG of the live figure.
Carriers turn those snapshots into their own form: the HTML static fallback, one PPTX slide per step, and
later the host-embed fragment (HOSTS.md HE-8).

Reading order: breadth-first from the first step, following the default edge and then each choice in order.
A step that cannot be reached from the first step is an error, because no carrier could show it.
Carriers register no plug-ins: data whose `requires` names a plug-in is refused here, at build time.
"""
import json
import shutil
import subprocess
import sys
from collections import deque
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[3] / "hooks" / "_lib"))
import page_browser  # noqa: E402

HERE = Path(__file__).resolve().parent
VENDOR = HERE / "vendor" / "step-player"
PLAYER_FILES = ("step-player-model.js", "step-player.js", "step-player.css")
BRIDGE = HERE / "walkthrough_model.js"

# Player labels for Chinese pages. The evidence words and the interval choices are provisional
# (decidedBy user in the AssetVault item); data.labels given by the author always win.
ZH_LABELS = {
    "tablist": "情況", "prev": "上一步", "next": "下一步", "play": "播放", "pause": "暫停", "speed": "每步間隔",
    "stepOf": "第 {n} 步 / 共 {total} 步", "stepN": "第 {n} 步", "choose": "請選擇：", "verdict": "結果：",
    "evidence": {"checked": "查證", "inferred": "推演", "measured": "實測"},
    "error": "這段逐步說明無法顯示：",
}
EN_LABELS = {
    "stepN": "Step {n}", "choose": "Choose:", "verdict": "Result:",
    "evidence": {"checked": "Checked", "inferred": "Inferred", "measured": "Measured"},
}
# Carrier-side words (static fallback and slides), not player labels.
ZH_WORDS = {"goto": "→ 第 {n} 步", "end": "（到此結束）", "fallback": "逐步說明（每一步的定格）"}
EN_WORDS = {"goto": "→ step {n}", "end": "(end)", "fallback": "Walkthrough (every step as a still)"}


def is_zh(lang):
    return str(lang or "").lower().startswith("zh")


def labels(lang, data):
    """Effective labels: the player's language defaults for the page, overridden by data.labels."""
    base = dict(ZH_LABELS if is_zh(lang) else EN_LABELS)
    own = data.get("labels") or {}
    for k, v in own.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            base[k] = {**base[k], **v}
        else:
            base[k] = v
    return base


def words(lang):
    return ZH_WORDS if is_zh(lang) else EN_WORDS


def player_data(block, lang):
    """The data island a carrier embeds: the author's data with page-language labels filled in."""
    d = json.loads(json.dumps(block["data"]))
    if is_zh(lang):
        d["labels"] = labels(lang, block["data"])
    return d


def figure_path(block, base_dir):
    return Path(base_dir) / block["figure"]


def read_figure(block, base_dir):
    return figure_path(block, base_dir).read_text(encoding="utf-8-sig")


def figure_ids(svg_text):
    import re
    return sorted(set(re.findall(r'\sid\s*=\s*["\']([^"\']+)["\']', svg_text)))


def _node():
    return shutil.which("node")


def model_check(data, ids):
    """(errors, graph) from the vendored model. graph = model.normalize(data) when errors is empty."""
    node = _node()
    if not node:
        return ["walkthrough: node is needed to check walkthrough data (the player model runs in node); install Node.js"], None
    r = subprocess.run([node, str(BRIDGE)], input=json.dumps({"data": data, "figureIds": ids}).encode("utf-8"),
                       capture_output=True, timeout=60)
    if r.returncode != 0:
        return [f"walkthrough: model bridge failed: {r.stderr.decode('utf-8', 'replace')[:300]}"], None
    out = json.loads(r.stdout.decode("utf-8"))
    return out["errors"], out["graph"]


def reading_order(scenario):
    """[(step_index, path)] breadth-first from step 0; path = actions from the scenario start
    (-1 = next, k >= 0 = choose k). Unreachable steps are left out (validate() reports them)."""
    steps = scenario["steps"]
    seen, order, q = {0}, [], deque([(0, [])])
    while q:
        j, path = q.popleft()
        order.append((j, path))
        st = steps[j]
        edges = []
        if st.get("next") is not None:
            edges.append((st["next"], -1))
        for k, c in enumerate(st.get("choices") or []):
            edges.append((c["to"], k))
        for to, act in edges:
            if to not in seen:
                seen.add(to)
                q.append((to, path + [act]))
    return order


def validate(block, base_dir, where):
    """Errors for one walkthrough block ([] = every carrier can render it)."""
    errs = []
    if base_dir is None:
        return errs
    p = figure_path(block, base_dir)
    if not p.is_file():
        return [f"walkthrough: {where}: figure {block['figure']} not found"]
    model_errs, graph = model_check(block["data"], figure_ids(read_figure(block, base_dir)))
    errs += [f"walkthrough: {where}: {e}" for e in model_errs]
    if graph:
        for sc in graph["scenarios"]:
            reached = {j for j, _ in reading_order(sc)}
            lost = [sc["steps"][j].get("id") or f"#{j + 1}" for j in range(len(sc["steps"])) if j not in reached]
            if lost:
                errs.append(f"walkthrough: {where}: scenario {sc['id']}: steps {lost} cannot be reached from the first step")
    return errs


# Bakes the live figure into a standalone SVG: every element's computed look becomes an inline style,
# ids get a prefix (and url(#..)/href="#.." follow), <style> and data-sp-* go away.
_BAKE_JS = r"""
([prefix]) => {
  const fig = document.querySelector('step-walkthrough [data-sp-figure]');
  const props = ['fill','fill-opacity','stroke','stroke-width','stroke-dasharray','stroke-opacity','stroke-linecap',
    'stroke-linejoin','opacity','visibility','display','transform','transform-origin','transform-box',
    'font-family','font-size','font-weight','text-anchor','dominant-baseline'];
  const clone = fig.cloneNode(true);
  const src = [fig, ...fig.querySelectorAll('*')];
  const dst = [clone, ...clone.querySelectorAll('*')];
  src.forEach((n, i) => {
    const tag = n.tagName.toLowerCase();
    if (tag === 'style' || tag === 'title' || tag === 'desc') return;
    const cs = getComputedStyle(n);
    dst[i].setAttribute('style', props.map(p => p + ':' + cs.getPropertyValue(p)).join(';'));
  });
  clone.querySelectorAll('style').forEach(s => s.remove());
  const fix = v => v.split('url(#').join('url(#' + prefix).split('url("#').join('url("#' + prefix);
  [clone, ...clone.querySelectorAll('*')].forEach(n => {
    [...n.attributes].forEach(a => {
      if (a.name.startsWith('data-sp')) { n.removeAttribute(a.name); return; }
      if (a.name === 'id') { n.setAttribute('id', prefix + a.value); return; }
      if ((a.name === 'href' || a.name === 'xlink:href') && a.value.startsWith('#')) {
        n.setAttribute(a.name, '#' + prefix + a.value.slice(1)); return;
      }
      if (a.value.indexOf('url(') >= 0) n.setAttribute(a.name, fix(a.value));
    });
  });
  clone.setAttribute('aria-hidden', 'true');
  clone.removeAttribute('width'); clone.removeAttribute('height');
  return clone.outerHTML;
}
"""


def scope_selector(wid):
    """The element a block's figure CSS is scoped to, in every carrier and in the snapshot page."""
    return f'step-walkthrough[data-wt="{wid}"]'


def scoped_figure(svg_text, scope):
    """The figure as a page embeds it: data-sp-figure added, and every rule of its own <style> prefixed with
    `scope` so the figure's CSS cannot restyle the host page (a figure rule `.box{}` would otherwise reach a
    page element of that class). Only plain rules are allowed in a figure's <style>; an @-rule is refused."""
    import re

    def scope_css(css):
        if "@" in css:
            raise ValueError("walkthrough figure <style>: @-rules are not supported (only plain rules can be scoped)")
        out = []
        # :where() adds no specificity: the scoped rule keeps the weight the author gave it, so the player's
        # state rules (step-walkthrough [data-sp-state=..]) still win over a figure rule like `.box {fill:..}`
        for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
            sels = ", ".join(f":where({scope}) {s.strip()}" for s in sel.split(",") if s.strip())
            out.append(f"{sels} {{{body}}}")
        return "\n".join(out)

    svg = re.sub(r"(<style[^>]*>)(.*?)(</style>)", lambda m: m.group(1) + scope_css(m.group(2)) + m.group(3),
                 svg_text, flags=re.S)
    svg = re.sub(r"^\s*<\?xml[^>]*\?>\s*", "", svg)
    return svg.replace("<svg", "<svg data-sp-figure", 1)


def player_css():
    return (VENDOR / "step-player.css").read_text(encoding="utf-8")


def player_js():
    """Model + element, safe to inline in one <script>: a '</' inside the source (a comment quotes
    '</script>') would otherwise close the script element early."""
    js = "\n".join((VENDOR / f).read_text(encoding="utf-8") for f in PLAYER_FILES[:2])
    return js.replace("</", "<\\/")


def _page_html(block, base_dir, lang):
    css, js = player_css(), player_js()
    wid = block["id"]
    # the same scoped figure the carriers embed, so a still and the live page share one cascade
    svg = scoped_figure(read_figure(block, base_dir), scope_selector(wid))
    island = json.dumps(player_data(block, lang), ensure_ascii=False).replace("</", "<\\/")
    return (f"<!doctype html><html lang='{lang}'><head><meta charset='utf-8'><style>{css}"
            "body{margin:0;font-family:'Noto Sans TC','Microsoft JhengHei',sans-serif}"
            "step-walkthrough{display:block;width:960px}</style></head><body>"
            f"<step-walkthrough data-wt='{wid}' motion='static'><script type='application/json'>{island}</script>{svg}</step-walkthrough>"
            f"<script>{js}</script></body></html>")


def snapshots(items, lang, png=False):
    """items: [(key, block, base_dir)] of VALID blocks. Returns {key: [scenario]} where a scenario is
    {id, label, verdict, steps: [{n, index, id, text, evidence, verdict, choices: [{label, n}], next_n, svg, png}]}.
    n is the 1-based reading-order number inside the scenario."""
    from playwright.sync_api import sync_playwright
    out = {}
    with sync_playwright() as pw:
        browser = page_browser.launch(pw)
        page = browser.new_page(viewport={"width": 1000, "height": 800}, device_scale_factor=2)
        try:
            for key, block, base_dir in items:
                errs, graph = model_check(block["data"], figure_ids(read_figure(block, base_dir)))
                if graph is None:
                    raise RuntimeError(f"walkthrough {key}: invalid data, validate first: {errs[:3]}")
                page.set_content(_page_html(block, base_dir, lang))
                page.wait_for_function("() => { const e = document.querySelector('step-walkthrough');"
                                       " return e && (e.player || e.hasAttribute('data-sp-error')); }")
                if page.evaluate("() => document.querySelector('step-walkthrough').hasAttribute('data-sp-error')"):
                    msg = page.evaluate("() => document.querySelector('step-walkthrough .sp-error').textContent")
                    raise RuntimeError(f"walkthrough {key}: the player refused the data: {msg}")
                scen_out = []
                for si, sc in enumerate(graph["scenarios"]):
                    order = reading_order(sc)
                    num = {j: n + 1 for n, (j, _) in enumerate(order)}
                    steps = []
                    for n, (j, path) in enumerate(order, start=1):
                        page.evaluate("([si, path]) => { const p = document.querySelector('step-walkthrough').player;"
                                      " p.selectScenario(si); for (const a of path) { if (a < 0) p.next(); else p.choose(a); } }",
                                      [si, path])
                        svg = page.evaluate(_BAKE_JS, [f"{key}-{si + 1}-{n}-"])
                        st = sc["steps"][j]
                        is_end = st.get("next") is None and not st.get("choices")
                        steps.append({
                            "n": n, "index": j, "id": st.get("id"), "text": st["text"],
                            "evidence": st.get("evidence"),
                            "verdict": (st.get("verdict") or sc.get("verdict")) if is_end else None,
                            "choices": [{"label": c["label"], "n": num[c["to"]]} for c in (st.get("choices") or [])],
                            "next_n": num.get(st["next"]) if st.get("next") is not None else None,
                            "svg": svg,
                            "png": page.locator("step-walkthrough [data-sp-figure]").screenshot() if png else None,
                        })
                    scen_out.append({"id": sc["id"], "label": sc["label"], "verdict": sc.get("verdict"), "steps": steps})
                out[key] = scen_out
        finally:
            browser.close()
    return out
