/* step-player.js - <step-walkthrough>: plays walkthrough/1 and walkthrough/2 data
   (CONTRACT.md) over a host SVG figure. Needs step-player-model.js loaded first.

   Markup contract (the host writes this; a carrier generates it):
     <step-walkthrough motion="static|transition" storage-key="..." interval="1500">
       <script type="application/json">{ "format": "walkthrough/2", ... }</script>
       <svg data-sp-figure> ... elements with id="..." ... </svg>
     </step-walkthrough>
   Plug-ins (CONTRACT.md WT-6): StepPlayer.registerChannel / registerView, called from a
   script that runs before DOMContentLoaded (elements already in the page build then), or
   before an element is created later. Data that fails validation is not drawn: the
   element shows a notice and logs a console error instead. */
(function () {
  'use strict';
  var M = window.StepPlayerModel;
  if (!M) { console.error('step-player: load step-player-model.js first'); return; }

  var registry = { channels: {}, views: {} };
  window.StepPlayer = {
    registerChannel: function (name, impl) {
      if (M.CORE_CHANNELS.indexOf(name) >= 0 || M.CAPABILITIES.indexOf(name) >= 0) throw new Error('step-player: ' + name + ' is a core name');
      if (!impl || typeof impl.apply !== 'function' || typeof impl.reset !== 'function') throw new Error('step-player: a channel needs apply() and reset()');
      registry.channels[name] = impl;
    },
    registerView: function (name, impl) {
      if (!impl || typeof impl.mount !== 'function' || typeof impl.update !== 'function') throw new Error('step-player: a view needs mount() and update()');
      registry.views[name] = impl;
    },
    capabilities: function () { return M.CAPABILITIES.concat(Object.keys(registry.channels), Object.keys(registry.views)); }
  };

  var DEFAULT_LABELS = {
    tablist: 'Scenarios', prev: 'Previous step', next: 'Next step',
    play: 'Play', pause: 'Pause', speed: 'Step interval',
    stepOf: 'Step {n} / {total}', stepN: 'Step {n}', choose: 'Choose:',
    verdict: 'Result:', evidence: { checked: 'Checked', inferred: 'Inferred', measured: 'Measured' },
    error: 'This walkthrough cannot be shown:'
  };

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }
  function merge(base, over) {
    var out = {};
    Object.keys(base).forEach(function (k) { out[k] = base[k]; });
    if (over && typeof over === 'object') Object.keys(over).forEach(function (k) {
      out[k] = (base[k] && typeof base[k] === 'object' && typeof over[k] === 'object') ? merge(base[k], over[k]) : over[k];
    });
    return out;
  }
  function safeStorage() { try { return window.localStorage; } catch (e) { return null; } }
  function centre(node) { var b = node.getBBox(); return { x: b.x + b.width / 2, y: b.y + b.height / 2 }; }

  class StepWalkthrough extends HTMLElement {
    connectedCallback() {
      if (this._built) return;
      this._built = true;
      var self = this;
      if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', function () { self._init(); }, { once: true });
      } else {
        this._init();
      }
    }

    disconnectedCallback() {
      clearTimeout(this._timer);
      if (this._mq && this._mqFn) this._mq.removeEventListener('change', this._mqFn);
      (this._views || []).forEach(function (v) { if (v.impl.destroy) v.impl.destroy(); });
    }

    _init() {
      var island = this.querySelector('script[type="application/json"]');
      var figure = this.querySelector('[data-sp-figure]');
      var data, errs;
      try { data = JSON.parse(island ? island.textContent : ''); }
      catch (e) { errs = ['data island missing or not JSON']; }
      this.labels = merge(DEFAULT_LABELS, data && data.labels);
      if (!errs) {
        var ids = figure ? Array.prototype.map.call(figure.querySelectorAll('[id]'), function (n) { return n.id; }) : [];
        var extCh = {};
        Object.keys(registry.channels).forEach(function (k) {
          var v = registry.channels[k].validate;
          extCh[k] = typeof v === 'function' ? v : function () { return []; };
        });
        errs = M.validate(data, figure ? ids : null, { channels: extCh, views: Object.keys(registry.views) });
        if (!figure && !errs.length) errs = ['no [data-sp-figure] element inside'];
      }
      if (errs.length) return this._fail(errs);
      this._data = data;
      this._figure = figure;
      this._build();
    }

    _fail(errs) {
      this.setAttribute('data-sp-error', '');
      var box = el('div', 'sp-error');
      box.setAttribute('role', 'alert');
      box.appendChild(el('strong', null, this.labels.error));
      var ul = el('ul');
      errs.forEach(function (m) { ul.appendChild(el('li', null, m)); });
      box.appendChild(ul);
      this.appendChild(box);
      console.error('step-player:', errs.join('; '));
    }

    /* Every id any step names, with the base look captured once (WT-2: an unnamed id
       returns to this). Layout is read here only, never per step. */
    _captureBase(graph) {
      var fig = this._figure, base = new Map();
      graph.scenarios.forEach(function (sc) {
        sc.steps.forEach(function (st) {
          Object.keys(st.ops).forEach(function (id) {
            if (base.has(id)) return;
            var n = fig.querySelector('#' + CSS.escape(id));
            base.set(id, { node: n, text: n.textContent, hidden: n.hasAttribute('data-sp-hidden'), centre: null, used: new Set() });
          });
          Object.keys(st.ops).forEach(function (id) {
            Object.keys(st.ops[id]).forEach(function (ch) { base.get(id).used.add(ch); });
            var at = st.ops[id].at;
            if (at && at.anchor && !base.has('@' + at.anchor)) base.set('@' + at.anchor, { anchor: true });
          });
        });
      });
      base.forEach(function (b, id) {
        if (b.anchor) { b.centre = centre(fig.querySelector('#' + CSS.escape(id.slice(1)))); return; }
        if (b.used.has('at')) b.centre = centre(b.node);
      });
      this._base = base;
      this._paths = {};
    }

    _point(at) {
      if (at.path) {
        var p = this._paths[at.path];
        if (!p) {
          var node = this._figure.querySelector('#' + CSS.escape(at.path));
          p = this._paths[at.path] = { node: node, len: node.getTotalLength() };
        }
        var d = p.len * at.f, q = p.node.getPointAtLength(d), angle = 0;
        if (at.orient) {
          var e = Math.min(1, p.len / 1000);
          var a = p.node.getPointAtLength(Math.max(0, d - e)), b = p.node.getPointAtLength(Math.min(p.len, d + e));
          angle = Math.atan2(b.y - a.y, b.x - a.x) * 180 / Math.PI;
        }
        return { x: q.x, y: q.y, angle: angle };
      }
      if (at.anchor) return this._base.get('@' + at.anchor).centre;
      return { x: at.x, y: at.y };
    }

    _build() {
      var self = this, L = this.labels, data = this._data;
      this._mq = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
      this._applyMotion();
      if (this._mq) {
        this._mqFn = function () { self._applyMotion(); };
        this._mq.addEventListener('change', this._mqFn);
      }

      var tabs = el('div', 'sp-tabs');
      tabs.setAttribute('role', 'tablist');
      tabs.setAttribute('aria-label', L.tablist);
      this._tabs = data.scenarios.map(function (sc, i) {
        var b = el('button', 'sp-tab');
        b.type = 'button';
        b.setAttribute('role', 'tab');
        var mark = sc.verdict ? M.verdictMark(sc.verdict.status) : '';
        b.textContent = sc.label + (mark ? ' ' + mark : '');
        if (sc.verdict) b.setAttribute('data-sp-verdict', sc.verdict.status);
        b.addEventListener('click', function () { self.player.selectScenario(i); });
        tabs.appendChild(b);
        return b;
      });

      var stage = el('div', 'sp-stage');
      stage.appendChild(this._figure);

      this._viewBox = el('div', 'sp-views');
      var caption = el('div', 'sp-caption');
      caption.setAttribute('aria-live', 'polite');
      this._count = el('div', 'sp-count');
      this._text = el('p', 'sp-text');
      this._ev = el('span', 'sp-evidence');
      this._choices = el('div', 'sp-choices');
      this._verdict = el('p', 'sp-verdict');
      caption.appendChild(this._count);
      caption.appendChild(this._text);
      caption.appendChild(this._choices);
      caption.appendChild(this._verdict);

      var ctl = el('div', 'sp-controls');
      this._prev = this._btn('sp-prev', '‹', L.prev, function () { self._stop(); self.player.prev(); });
      this._play = this._btn('sp-play', '▶', L.play, function () { self.player.toggle(); });
      this._next = this._btn('sp-next', '›', L.next, function () { self._stop(); self.player.next(); });
      this._speed = el('select', 'sp-speed');
      this._speed.setAttribute('aria-label', L.speed);
      ctl.appendChild(this._prev); ctl.appendChild(this._play); ctl.appendChild(this._next); ctl.appendChild(this._speed);

      this.appendChild(tabs);
      this.appendChild(stage);
      this.appendChild(this._viewBox);
      this.appendChild(caption);
      this.appendChild(ctl);

      var attrInterval = parseInt(this.getAttribute('interval'), 10);
      this.player = M.createPlayer(data, {
        interval: isNaN(attrInterval) ? undefined : attrInterval,
        storage: this.hasAttribute('storage-key') ? safeStorage() : null,
        storageKey: this.getAttribute('storage-key'),
        onChange: function (st) { self._render(st); }
      });
      this._captureBase(this.player.graph);
      this._touched = {};
      this.player.intervals.forEach(function (ms) {
        var o = el('option', null, (ms / 1000) + ' s');
        o.value = String(ms);
        self._speed.appendChild(o);
      });
      this._speed.addEventListener('change', function () { self.player.setInterval(parseInt(self._speed.value, 10)); });

      this._views = (data.views || []).map(function (name) {
        var impl = registry.views[name], host = el('div', 'sp-view');
        host.setAttribute('data-sp-view', name);
        self._viewBox.appendChild(host);
        impl.mount(host, data, { figure: self._figure });
        return { name: name, impl: impl };
      });

      if (this.tabIndex < 0) this.tabIndex = 0;
      this.addEventListener('keydown', function (e) {
        if (e.target && /^(SELECT|INPUT|TEXTAREA)$/.test(e.target.tagName)) return;
        var st = self.player.state();
        if (e.key === 'ArrowRight') { self._stop(); self.player.next(); e.preventDefault(); }
        else if (e.key === 'ArrowLeft') { self._stop(); self.player.prev(); e.preventDefault(); }
        else if (e.key === ' ' && e.target === self) { self.player.toggle(); e.preventDefault(); }
        else if (st.choices && /^[1-9]$/.test(e.key) && +e.key <= st.choices.length) { self.player.choose(+e.key - 1); e.preventDefault(); }
      });
      this._render(this.player.state());
    }

    _btn(cls, glyph, label, fn) {
      var b = el('button', 'sp-btn ' + cls, glyph);
      b.type = 'button';
      b.setAttribute('aria-label', label);
      b.addEventListener('click', fn);
      return b;
    }

    _applyMotion() {
      var reduce = !!(this._mq && this._mq.matches);
      this.setAttribute('data-sp-motion', M.effectiveMotion(this.getAttribute('motion'), reduce));
    }

    _stop() { if (this.player && this.player.state().playing) this.player.pause(); }

    _schedule(st) {
      var self = this;
      clearTimeout(this._timer);
      this._timer = null;
      if (st.playing) this._timer = setTimeout(function () { self.player.tick(); }, st.interval);
    }

    /* WT-2/WT-3: apply the current step's channels; every other captured id goes back to base. */
    _applyFigure(step) {
      var self = this, ops = step.ops, ctx = { figure: this._figure, motion: this.getAttribute('data-sp-motion') };
      this._base.forEach(function (b, id) {
        if (b.anchor) return;
        var o = ops[id] || {}, n = b.node;
        if (o.state) n.setAttribute('data-sp-state', o.state); else n.removeAttribute('data-sp-state');
        var hidden = o.visible === undefined ? b.hidden : !o.visible;
        if (hidden) n.setAttribute('data-sp-hidden', ''); else n.removeAttribute('data-sp-hidden');
        if (b.used.has('text')) n.textContent = o.text !== undefined ? o.text : b.text;
        if (b.used.has('at')) {
          if (o.at) {
            var p = self._point(o.at);
            n.style.transformOrigin = b.centre.x + 'px ' + b.centre.y + 'px';
            n.style.transform = 'translate(' + (p.x - b.centre.x) + 'px,' + (p.y - b.centre.y) + 'px)' +
              (p.angle ? ' rotate(' + p.angle + 'deg)' : '');
          } else {
            n.style.transform = '';
          }
        }
        if (b.used.has('level')) {
          if (o.level !== undefined) { n.style.setProperty('--sp-level', String(o.level)); n.setAttribute('data-sp-level', String(o.level)); }
          else { n.style.removeProperty('--sp-level'); n.removeAttribute('data-sp-level'); }
        }
        Object.keys(registry.channels).forEach(function (ch) {
          var key = ch + '\u0000' + id;
          if (o[ch] !== undefined) { registry.channels[ch].apply(n, o[ch], ctx); self._touched[key] = true; }
          else if (self._touched[key]) { registry.channels[ch].reset(n, ctx); delete self._touched[key]; }
        });
      });
      if (step.scene) this._figure.setAttribute('data-sp-scene', step.scene);
      else this._figure.removeAttribute('data-sp-scene');
    }

    _render(st) {
      var self = this, L = this.labels, sc = this._data.scenarios[st.scenario];
      this._tabs.forEach(function (b, i) {
        b.setAttribute('aria-selected', i === st.scenario ? 'true' : 'false');
        b.tabIndex = i === st.scenario ? 0 : -1;
      });
      this._applyFigure(st.current);
      this._count.textContent = st.linear
        ? L.stepOf.replace('{n}', st.step + 1).replace('{total}', st.stepCount)
        : L.stepN.replace('{n}', st.depth);
      this._text.textContent = st.current.text;
      if (st.current.evidence) {
        this._ev.textContent = L.evidence[st.current.evidence] || st.current.evidence;
        this._ev.setAttribute('data-sp-evidence', st.current.evidence);
        this._text.appendChild(document.createTextNode(' '));
        this._text.appendChild(this._ev);
      }
      this._choices.textContent = '';
      this._choices.hidden = !st.choices;
      if (st.choices) {
        this._choices.appendChild(el('span', 'sp-choose', L.choose));
        st.choices.forEach(function (c, k) {
          var b = el('button', 'sp-btn sp-choice', c.label);
          b.type = 'button';
          b.setAttribute('data-sp-choice', String(k));
          b.addEventListener('click', function () { self.player.choose(k); });
          self._choices.appendChild(b);
        });
      }
      if (st.verdict) {
        this._verdict.hidden = false;
        this._verdict.setAttribute('data-sp-verdict', st.verdict.status);
        this._verdict.textContent = M.verdictMark(st.verdict.status) + ' ' + L.verdict +
          (/[：。，]$/.test(L.verdict) ? '' : ' ') + st.verdict.text;
        if (st.verdict.evidence) {
          var ev = el('span', 'sp-evidence', L.evidence[st.verdict.evidence] || st.verdict.evidence);
          ev.setAttribute('data-sp-evidence', st.verdict.evidence);
          this._verdict.appendChild(document.createTextNode(' '));
          this._verdict.appendChild(ev);
        }
      } else {
        this._verdict.hidden = true;
      }
      this._prev.disabled = !st.canPrev;
      this._next.disabled = !st.canNext;
      this._play.textContent = st.playing ? '❚❚' : '▶';
      this._play.setAttribute('aria-label', st.playing ? L.pause : L.play);
      this._play.setAttribute('aria-pressed', st.playing ? 'true' : 'false');
      this._speed.value = String(st.interval);
      this.setAttribute('data-sp-scenario', sc.id);
      this.setAttribute('data-sp-step', String(st.step));
      var vstate = { scenario: sc.id, stepId: st.stepId, stepIndex: st.step, playing: st.playing, t: st.current.t };
      (this._views || []).forEach(function (v) { v.impl.update(vstate, { figure: self._figure }); });
      this._schedule(st);
      this.dispatchEvent(new CustomEvent('sp-change', { detail: vstate }));
    }
  }

  if (!customElements.get('step-walkthrough')) customElements.define('step-walkthrough', StepWalkthrough);
})();
