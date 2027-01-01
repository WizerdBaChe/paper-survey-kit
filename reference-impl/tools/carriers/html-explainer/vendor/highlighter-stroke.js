/* highlighter-stroke.js: draws .hl-stroke highlights when they scroll into view.
   Arms the page (html.hl-armed hides the strokes), then marks each .hl-stroke .is-drawn on entry.
   Highlights inside one block are drawn one after another (--hl-delay steps by 0.35 s).
   In view = nearly the whole phrase, or a stretch of it half as large as its scroll box or the screen. One
   that only reaches the bottom tenth of the screen (the last line of a page) is drawn after 0.7 s there.
   No IntersectionObserver or reduced motion: everything is drawn at once. */
(() => {
  const still = matchMedia('(prefers-reduced-motion: reduce)');
  const root = document.documentElement;

  function drawAll(scope = document) {
    scope.querySelectorAll('.hl-stroke').forEach((el) => el.classList.add('is-drawn'));
  }

  function scan(scope = document) {
    const marks = [...scope.querySelectorAll('.hl-stroke:not([data-hl-bound])')];
    if (!marks.length) return;
    if (still.matches || !('IntersectionObserver' in window)) { drawAll(scope); return; }
    root.classList.add('hl-armed');
    const order = new Map();
    for (const el of marks) {
      el.dataset.hlBound = '';
      const block = el.closest('p, li, h1, h2, h3, h4, blockquote, figcaption, td') || el.parentElement;
      const n = order.get(block) || 0;
      order.set(block, n + 1);
      if (!el.style.getPropertyValue('--hl-delay')) el.style.setProperty('--hl-delay', (n * 0.35) + 's');
      io.observe(el);
      edge.observe(el);
    }
  }

  const REST = 700;                       // ms a phrase waits in the bottom tenth before it is drawn there
  const waiting = new Map();
  const steps = Array.from({ length: 201 }, (_, i) => i / 200);   // fine, or a long clipped phrase gets no last callback

  function room(el) {                     // the most of it the screen and every box that clips it can show at once
    let w = innerWidth, h = innerHeight;
    for (let p = el.parentElement; p; p = p.parentElement) {
      const s = getComputedStyle(p);
      if (s.overflowX !== 'visible' && p.clientWidth) w = Math.min(w, p.clientWidth);
      if (s.overflowY !== 'visible' && p.clientHeight) h = Math.min(h, p.clientHeight);
    }
    return { w, h };
  }

  function shown(e) {
    if (!e.isIntersecting) return false;
    const box = e.boundingClientRect, seen = e.intersectionRect, most = room(e.target);
    return seen.height >= Math.min(box.height * .9, most.h * .5) && seen.width >= Math.min(box.width * .9, most.w * .5);
  }

  function draw(el) {
    clearTimeout(waiting.get(el));
    waiting.delete(el);
    io.unobserve(el);
    edge.unobserve(el);
    el.classList.add('is-drawn');
  }

  const observer = (margin, onChange) => 'IntersectionObserver' in window
    ? new IntersectionObserver((entries) => entries.forEach((e) => onChange(e.target, shown(e))), { threshold: steps, rootMargin: margin })
    : null;
  const io = observer('0px 0px -10% 0px', (el, seen) => { if (seen) draw(el); });
  const edge = observer('0px', (el, seen) => {
    if (seen && !waiting.has(el)) waiting.set(el, setTimeout(draw, REST, el));
    if (!seen) { clearTimeout(waiting.get(el)); waiting.delete(el); }
  });

  window.HighlighterStroke = { scan, drawAll };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', () => scan());
  else scan();
})();
