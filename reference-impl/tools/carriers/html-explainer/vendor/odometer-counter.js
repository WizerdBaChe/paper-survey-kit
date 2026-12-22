/* odometer-counter.js: builds and updates .odometer elements.
   Markup: <span class="odometer" data-value="2890" data-prefix="¥" data-decimals="0"
                 data-locale="zh-TW" data-intro></span>
   data-intro rolls in from zero on load; data-intro="view" waits until the element is in view
   and keeps the element's own text until then (write the formatted number inside it).
   API: Odometer.set(el, number) rolls to a new value; Odometer.scan(root) binds new elements.
   Screen readers get the formatted value from a visually hidden copy; the columns are hidden. */
(() => {
  const formats = new Map();
  const isDigit = (c) => c >= '0' && c <= '9';

  function format(el, value) {
    const locale = el.dataset.locale || undefined;
    const dec = Number(el.dataset.decimals || 0);
    const key = (locale || '') + '|' + dec;
    let f = formats.get(key);
    if (!f) {
      f = new Intl.NumberFormat(locale, { minimumFractionDigits: dec, maximumFractionDigits: dec });
      formats.set(key, f);
    }
    return (el.dataset.prefix || '') + f.format(value) + (el.dataset.suffix || '');
  }

  function build(el, text) {
    el.textContent = '';
    const sr = document.createElement('span');
    sr.className = 'odometer__sr';
    const vis = document.createElement('span');
    vis.setAttribute('aria-hidden', 'true');
    vis.style.display = 'contents';
    let left = [...text].filter(isDigit).length;
    for (const ch of text) {
      if (isDigit(ch)) {
        left -= 1;
        const col = document.createElement('span');
        col.className = 'odometer__col';
        const strip = document.createElement('span');
        strip.className = 'odometer__strip';
        strip.style.setProperty('--odo-i', String(left));
        for (let n = 0; n < 10; n++) {
          const d = document.createElement('span');
          d.textContent = String(n);
          strip.append(d);
        }
        col.append(strip);
        vis.append(col);
      } else {
        const s = document.createElement('span');
        s.className = 'odometer__sym';
        s.textContent = ch;
        vis.append(s);
      }
    }
    el.append(sr, vis);
  }

  function apply(el, text) {
    const digits = [...text].filter(isDigit);
    el.querySelectorAll('.odometer__strip').forEach((s, i) => s.style.setProperty('--odo-d', digits[i]));
    el.querySelector('.odometer__sr').textContent = text;
  }

  function set(el, value) {
    const n = Number(value);
    if (!Number.isFinite(n)) {
      console.error('[odometer-counter] not a number:', value, el);
      return;
    }
    const text = format(el, n);
    const shape = text.replace(/[0-9]/g, '0');
    el.dataset.value = String(n);
    if (el.dataset.odoShape !== shape) {
      // A new digit layout: build at zero, then roll to the value on the next frame.
      build(el, text);
      el.dataset.odoShape = shape;
      requestAnimationFrame(() => requestAnimationFrame(() => apply(el, text)));
      return;
    }
    apply(el, text);
  }

  // data-intro="view": roll in from zero when the element is first well inside the viewport.
  // Until then the element keeps its own text, so a page printed or read before scrolling
  // (or without IntersectionObserver, or with reduced motion) shows the plain number.
  const still = matchMedia('(prefers-reduced-motion: reduce)');
  const io = 'IntersectionObserver' in window ? new IntersectionObserver((entries) => {
    entries.forEach((e) => {
      if (!e.isIntersecting) return;
      io.unobserve(e.target);
      set(e.target, e.target.dataset.value);
    });
  }, { threshold: 0.6 }) : null;

  function scan(root = document) {
    root.querySelectorAll('.odometer[data-value]').forEach((el) => {
      if (el.dataset.odoShape || el.dataset.odoWait) return;
      if (el.dataset.intro === 'view') {
        if (io && !still.matches) { el.dataset.odoWait = '1'; io.observe(el); }
        return;
      }
      if ('intro' in el.dataset) set(el, el.dataset.value);
      else {
        const text = format(el, Number(el.dataset.value));
        build(el, text);
        el.dataset.odoShape = text.replace(/[0-9]/g, '0');
        el.querySelectorAll('.odometer__strip').forEach((s) => { s.style.transition = 'none'; });
        apply(el, text);
        requestAnimationFrame(() => el.querySelectorAll('.odometer__strip').forEach((s) => { s.style.transition = ''; }));
      }
    });
  }

  window.Odometer = { set, scan };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', () => scan());
  else scan();
})();
