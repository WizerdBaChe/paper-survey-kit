/* step-player-model.js - the pure half of <step-walkthrough>: walkthrough/2 validation
   (CONTRACT.md WT-1..WT-8), normalisation, the flow-graph state machine with history,
   the autoplay clock and the remembered interval. No DOM.
   Works as a browser global (StepPlayerModel) and as a CommonJS module (node tests). */
(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.StepPlayerModel = api;
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  var SUPPORTED_FORMATS = ['walkthrough/1', 'walkthrough/2'];
  var FIGURE_STATES = ['on', 'off', 'active', 'blocked', 'warn'];
  var VERDICT_STATUSES = ['ok', 'warn', 'fail'];
  var EVIDENCE = ['checked', 'inferred', 'measured'];
  var MOTIONS = ['static', 'transition'];
  var CORE_CHANNELS = ['state', 'visible', 'text', 'at', 'level'];
  /* What the built-in stepper provides (WT-6). `requires` may name only these or a
     registered plug-in; data may use a non-state channel or feature only if it names it. */
  var CAPABILITIES = ['visible', 'text', 'at', 'level', 'scene', 'choice', 'next'];
  var DEFAULT_INTERVALS = [800, 1500, 2500];
  var DEFAULT_INTERVAL = 1500;

  function isObj(v) { return v !== null && typeof v === 'object' && !Array.isArray(v); }
  function nonEmptyStr(v) { return typeof v === 'string' && v.trim() !== ''; }
  function isNum(v) { return typeof v === 'number' && isFinite(v); }

  /* A figure value is a state string (shorthand) or an object of channels. */
  function figureOps(v) { return typeof v === 'string' ? { state: v } : v; }

  function checkVerdict(v, at, errs) {
    if (!isObj(v) || VERDICT_STATUSES.indexOf(v.status) < 0) {
      errs.push(at + '.status must be one of ' + VERDICT_STATUSES.join('|')); return;
    }
    if (!nonEmptyStr(v.text)) errs.push(at + '.text missing');
    if (v.evidence !== undefined && EVIDENCE.indexOf(v.evidence) < 0) errs.push(at + '.evidence must be one of ' + EVIDENCE.join('|'));
  }

  function checkCoreChannel(name, val, at, ids, errs) {
    if (name === 'state') {
      if (FIGURE_STATES.indexOf(val) < 0) errs.push(at + ' state must be one of ' + FIGURE_STATES.join('|'));
    } else if (name === 'visible') {
      if (typeof val !== 'boolean') errs.push(at + '.visible must be true or false');
    } else if (name === 'text') {
      if (typeof val !== 'string') errs.push(at + '.text must be a string');
    } else if (name === 'level') {
      if (!isNum(val) || val < 0 || val > 1) errs.push(at + '.level must be a number 0..1');
    } else if (name === 'at') {
      if (!isObj(val)) { errs.push(at + '.at must be {x,y}, {path,f} or {anchor}'); return; }
      if (val.path !== undefined) {
        if (!nonEmptyStr(val.path)) errs.push(at + '.at.path must be an id');
        else if (ids && !ids.has(val.path)) errs.push(at + '.at.path ' + val.path + ' is not an id in the figure');
        if (!isNum(val.f) || val.f < 0 || val.f > 1) errs.push(at + '.at.f must be a number 0..1');
        if (val.orient !== undefined && typeof val.orient !== 'boolean') errs.push(at + '.at.orient must be true or false');
      } else if (val.anchor !== undefined) {
        if (!nonEmptyStr(val.anchor)) errs.push(at + '.at.anchor must be an id');
        else if (ids && !ids.has(val.anchor)) errs.push(at + '.at.anchor ' + val.anchor + ' is not an id in the figure');
      } else if (!isNum(val.x) || !isNum(val.y)) {
        errs.push(at + '.at must be {x,y}, {path,f} or {anchor}');
      }
    }
  }

  /* validate(data, figureIds, ext) -> error strings ([] = renderable).
     figureIds: ids present in the host figure (null skips id checks).
     ext: { channels: {name: validate(value) -> string[]}, views: [names] } of registered plug-ins. */
  function validate(data, figureIds, ext) {
    ext = ext || {};
    var extChannels = ext.channels || {};
    var extViews = ext.views || [];
    var errs = [];
    if (!isObj(data)) return ['data is not an object'];
    if (SUPPORTED_FORMATS.indexOf(data.format) < 0) {
      return ['unsupported format: ' + JSON.stringify(data.format) +
        ' (this player reads ' + SUPPORTED_FORMATS.join(', ') + ')'];
    }
    var v1 = data.format === 'walkthrough/1';
    var requires = data.requires === undefined ? [] : data.requires;
    if (!Array.isArray(requires) || requires.some(function (r) { return !nonEmptyStr(r); })) {
      return ['requires must be an array of names'];
    }
    var provided = CAPABILITIES.concat(Object.keys(extChannels), extViews);
    requires.forEach(function (r) {
      if (provided.indexOf(r) < 0) errs.push('requires ' + JSON.stringify(r) + ', which this player does not provide');
    });
    if (!Array.isArray(data.scenarios) || data.scenarios.length === 0) {
      errs.push('scenarios must be a non-empty array'); return errs;
    }
    var used = new Set();
    var ids = figureIds ? new Set(figureIds) : null;
    if (data.views !== undefined) {
      if (!Array.isArray(data.views)) errs.push('views must be an array of names');
      else data.views.forEach(function (vn) { used.add(vn); if (extViews.indexOf(vn) < 0) errs.push('view ' + JSON.stringify(vn) + ' is not registered'); });
    }
    var scIds = new Set();
    data.scenarios.forEach(function (sc, i) {
      var at = 'scenarios[' + i + ']';
      if (!isObj(sc)) { errs.push(at + ' is not an object'); return; }
      if (!nonEmptyStr(sc.id)) errs.push(at + '.id missing');
      else if (scIds.has(sc.id)) errs.push(at + '.id duplicate: ' + sc.id);
      else scIds.add(sc.id);
      if (!nonEmptyStr(sc.label)) errs.push(at + '.label missing');
      if (sc.verdict !== undefined) checkVerdict(sc.verdict, at + '.verdict', errs);
      if (!Array.isArray(sc.steps) || sc.steps.length === 0) { errs.push(at + '.steps must be a non-empty array'); return; }
      var stepIds = new Map();
      sc.steps.forEach(function (st, j) {
        if (isObj(st) && st.id !== undefined) {
          if (!nonEmptyStr(st.id)) errs.push(at + '.steps[' + j + '].id must be a non-empty string');
          else if (stepIds.has(st.id)) errs.push(at + '.steps[' + j + '].id duplicate: ' + st.id);
          else stepIds.set(st.id, j);
        }
      });
      sc.steps.forEach(function (st, j) {
        var sat = at + '.steps[' + j + ']';
        if (!isObj(st)) { errs.push(sat + ' is not an object'); return; }
        if (!nonEmptyStr(st.text)) errs.push(sat + '.text missing');
        if (st.evidence !== undefined && EVIDENCE.indexOf(st.evidence) < 0) errs.push(sat + '.evidence must be one of ' + EVIDENCE.join('|'));
        if (st.t !== undefined && (!isNum(st.t) || st.t < 0)) errs.push(sat + '.t must be a number >= 0');
        if (st.scene !== undefined) { used.add('scene'); if (!nonEmptyStr(st.scene)) errs.push(sat + '.scene must be a word'); }
        if (st.verdict !== undefined) checkVerdict(st.verdict, sat + '.verdict', errs);
        if (st.end !== undefined && typeof st.end !== 'boolean') errs.push(sat + '.end must be true or false');
        if (st.next !== undefined) {
          used.add('next');
          if (!stepIds.has(st.next)) errs.push(sat + '.next ' + JSON.stringify(st.next) + ' is not a step id in this scenario');
        }
        if (st.choices !== undefined) {
          used.add('choice');
          if (!Array.isArray(st.choices) || st.choices.length < 2) errs.push(sat + '.choices must list at least two options');
          else st.choices.forEach(function (c, k) {
            if (!isObj(c) || !nonEmptyStr(c.label)) errs.push(sat + '.choices[' + k + '].label missing');
            if (!isObj(c) || !stepIds.has(c.to)) errs.push(sat + '.choices[' + k + '].to is not a step id in this scenario');
          });
        }
        if (st.figure === undefined) return;
        if (!isObj(st.figure)) { errs.push(sat + '.figure must be an object'); return; }
        Object.keys(st.figure).forEach(function (id) {
          var fat = sat + '.figure.' + id;
          if (ids && !ids.has(id)) errs.push(fat + ' is not an id in the figure');
          var ops = figureOps(st.figure[id]);
          if (!isObj(ops)) { errs.push(fat + ' must be a state word or an object of channels'); return; }
          Object.keys(ops).forEach(function (ch) {
            if (CORE_CHANNELS.indexOf(ch) >= 0) {
              if (ch !== 'state') used.add(ch);
              checkCoreChannel(ch, ops[ch], fat, ids, errs);
            } else if (extChannels[ch]) {
              used.add(ch);
              (extChannels[ch](ops[ch]) || []).forEach(function (m) { errs.push(fat + '.' + ch + ': ' + m); });
            } else {
              errs.push(fat + ' uses unknown channel ' + JSON.stringify(ch));
            }
          });
        });
      });
      checkCycles(sc, stepIds, at, errs);
    });
    used.forEach(function (u) {
      if (v1) errs.push('walkthrough/1 allows only the state channel and linear steps; ' + u + ' needs walkthrough/2');
      else if (requires.indexOf(u) < 0) errs.push('uses ' + JSON.stringify(u) + ' but does not declare it in requires');
    });
    return errs;
  }

  /* WT-5: a cycle reachable without a choice would make autoplay run forever. */
  function checkCycles(sc, stepIds, at, errs) {
    var n = sc.steps.length;
    for (var start = 0; start < n; start++) {
      var seen = new Set(), i = start;
      while (i !== null && i !== undefined) {
        if (seen.has(i)) { errs.push(at + ' has a loop without a choice through step ' + i); return; }
        seen.add(i);
        var st = sc.steps[i];
        if (!isObj(st) || st.choices || st.end) break;
        i = st.next !== undefined ? stepIds.get(st.next) : (i + 1 < n ? i + 1 : null);
      }
    }
  }

  /* normalize(data): resolve the graph once. Each step gets ops (channel objects),
     next (index or null) and choices [{label, to: index}]. Call only on valid data. */
  function normalize(data) {
    return {
      scenarios: data.scenarios.map(function (sc) {
        var idx = new Map();
        sc.steps.forEach(function (st, j) { if (st.id) idx.set(st.id, j); });
        var n = sc.steps.length;
        var linear = sc.steps.every(function (st) { return !st.choices && st.next === undefined && !st.end; });
        return {
          id: sc.id, label: sc.label, verdict: sc.verdict || null, linear: linear,
          steps: sc.steps.map(function (st, j) {
            var ops = {};
            Object.keys(st.figure || {}).forEach(function (id) { ops[id] = figureOps(st.figure[id]); });
            var choices = st.choices ? st.choices.map(function (c) { return { label: c.label, to: idx.get(c.to) }; }) : null;
            var next = choices || st.end ? null : (st.next !== undefined ? idx.get(st.next) : (j + 1 < n ? j + 1 : null));
            return { id: st.id || null, text: st.text, evidence: st.evidence || null, t: isNum(st.t) ? st.t : null,
                     scene: st.scene || null, verdict: st.verdict || null, ops: ops, next: next, choices: choices };
          })
        };
      })
    };
  }

  function effectiveMotion(requested, prefersReducedMotion) {
    if (prefersReducedMotion) return 'static';
    return MOTIONS.indexOf(requested) >= 0 ? requested : 'static';
  }

  function verdictMark(status) {
    return status === 'ok' ? '✅' : status === 'warn' ? '⚠️' : status === 'fail' ? '❌' : '';
  }

  function readInterval(storage, key, allowed, fallback) {
    if (!storage || !key) return fallback;
    try {
      var v = parseInt(storage.getItem(key), 10);
      return allowed.indexOf(v) >= 0 ? v : fallback;
    } catch (e) { return fallback; }
  }
  function writeInterval(storage, key, value) {
    if (!storage || !key) return false;
    try { storage.setItem(key, String(value)); return true; } catch (e) { return false; }
  }

  /* createPlayer(data, opts) -> state machine over the flow graph. The caller owns the
     timer: it calls tick() once per `interval` ms while playing. onChange(state) fires
     after every change. `data` must be valid (validate() == []). */
  function createPlayer(data, opts) {
    opts = opts || {};
    var g = normalize(data);
    var intervals = (opts.intervals && opts.intervals.length) ? opts.intervals.slice() : DEFAULT_INTERVALS.slice();
    var fallback = intervals.indexOf(opts.interval) >= 0 ? opts.interval :
      (intervals.indexOf(DEFAULT_INTERVAL) >= 0 ? DEFAULT_INTERVAL : intervals[0]);
    var s = { scenario: 0, step: 0, history: [], playing: false,
              interval: readInterval(opts.storage, opts.storageKey, intervals, fallback) };
    var onChange = typeof opts.onChange === 'function' ? opts.onChange : function () {};

    function sc() { return g.scenarios[s.scenario]; }
    function cur() { return sc().steps[s.step]; }
    function isEnd(st) { return st.next === null && !st.choices; }
    function snapshot() {
      var scen = sc(), st = cur(), end = isEnd(st);
      return {
        scenario: s.scenario, scenarioId: scen.id, step: s.step, stepId: st.id,
        depth: s.history.length + 1, stepCount: scen.steps.length, linear: scen.linear,
        playing: s.playing, interval: s.interval, current: st,
        choices: st.choices, atEnd: end, canPrev: s.history.length > 0, canNext: st.next !== null,
        verdict: end ? (st.verdict || scen.verdict) : null
      };
    }
    function emit() { onChange(snapshot()); }
    function moveTo(j) { s.history.push(s.step); s.step = j; }
    function restart() { s.step = 0; s.history = []; }

    var api = {
      intervals: intervals,
      graph: g,
      state: snapshot,
      selectScenario: function (i) {
        if (i < 0 || i >= g.scenarios.length) return false;
        s.scenario = i; restart(); s.playing = false; emit(); return true;
      },
      next: function () {
        var st = cur();
        if (st.next === null) return false;
        moveTo(st.next); emit(); return true;
      },
      choose: function (k) {
        var st = cur();
        if (!st.choices || k < 0 || k >= st.choices.length) return false;
        moveTo(st.choices[k].to); emit(); return true;
      },
      prev: function () {
        if (!s.history.length) return false;
        s.step = s.history.pop(); emit(); return true;
      },
      play: function () {
        if (isEnd(cur())) restart();
        s.playing = true; emit(); return true;
      },
      pause: function () { s.playing = false; emit(); return true; },
      toggle: function () { return s.playing ? api.pause() : api.play(); },
      /* One autoplay beat: follow the default edge; stop at an end and at a choice. */
      tick: function () {
        if (!s.playing) return false;
        var st = cur();
        if (st.next !== null) { moveTo(st.next); st = cur(); }
        if (st.next === null) s.playing = false;
        emit(); return true;
      },
      setInterval: function (ms) {
        if (intervals.indexOf(ms) < 0) return false;
        s.interval = ms;
        writeInterval(opts.storage, opts.storageKey, ms);
        emit(); return true;
      }
    };
    return api;
  }

  return {
    SUPPORTED_FORMATS: SUPPORTED_FORMATS,
    FIGURE_STATES: FIGURE_STATES,
    EVIDENCE: EVIDENCE,
    CORE_CHANNELS: CORE_CHANNELS,
    CAPABILITIES: CAPABILITIES,
    DEFAULT_INTERVALS: DEFAULT_INTERVALS,
    DEFAULT_INTERVAL: DEFAULT_INTERVAL,
    validate: validate,
    normalize: normalize,
    figureOps: figureOps,
    effectiveMotion: effectiveMotion,
    verdictMark: verdictMark,
    createPlayer: createPlayer
  };
});
