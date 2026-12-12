/* Executive Motor Carz — motion.
   One idea: the showroom by appointment. Nothing performs and nothing is staged; the room is already set when you
   walk in, and motion only shows you how it is arranged. A headline is set line by line, photos come up out of the
   floor line of their card once they have actually loaded, and when you ask for SUVs the floor is re-parked for you:
   the cars you didn't ask for leave first, the rest drive up into the front bays.

   Bound to roles, not to sections:
     [data-rise]    a display headline whose lines rise out of their own masks on arrival (the opening only)
     [data-rise-follow]  the subline that rises after it, as its next line
     [data-pull]    a group of actions that pull in after the headline (desktop only)
     [data-seam]    a photo that opens upward from its floor line once decoded and on screen
     [data-settle]  a full-bleed band whose photo settles 1.06 → 1 across its crossing (scroll-driven CSS; JS fallback)
   EMCMotion.layout() re-parks any list of items after a filter, sort or view change.

   Master switch: the <html class="m-on"> set inline in <head> (motion allowed, not ?still / #still, APIs present).
   Without it every function here is a no-op and the page is the designed still. Prices, names and the form never
   move. Durations and the one curve are read from the CSS tokens. */
(() => {
  const root = document.documentElement;
  const on = root.classList.contains('m-on');
  const tok = (n) => {
    const v = getComputedStyle(root).getPropertyValue(n).trim();
    return v.endsWith('ms') ? parseFloat(v) : parseFloat(v) * (v.endsWith('s') ? 1000 : 1);
  };
  const ease = () => getComputedStyle(root).getPropertyValue('--ease').trim();
  const easeExit = () => getComputedStyle(root).getPropertyValue('--ease-exit').trim();
  const sleep = (t) => new Promise((r) => setTimeout(r, t));
  const CLOSED = 'inset(100% 0% 0% 0%)', OPEN = 'inset(0% 0% 0% 0%)';
  const target = (el) => el.querySelector('[data-seam-target]') || el.querySelector('img');
  /* resolves once the photo is loaded and decoded (or failed, or 1.6s passed): the seam never opens on an empty bay */
  const ready = (t) => {
    const img = t && (t.tagName === 'IMG' ? t : t.querySelector('img'));
    if (!img) return Promise.resolve();
    if (img.loading === 'lazy' && !img.complete) img.loading = 'eager';   // it is on its way on screen: fetch it now
    const loaded = img.complete && img.naturalWidth ? Promise.resolve()
      : new Promise((r) => { img.addEventListener('load', r, { once: true }); img.addEventListener('error', r, { once: true }); });
    return Promise.race([loaded.then(() => img.decode && img.decode()).catch(() => {}), sleep(1600)]);
  };

  /* a photo opens upward from its floor line; the card's grey bay is the designed frame until then */
  const seam = (el, delay, dur) => {
    const t = target(el);
    el.classList.remove('m-wait');
    if (!t) return null;
    return t.animate([{ clipPath: CLOSED }, { clipPath: OPEN }], { duration: dur, delay, easing: ease(), fill: 'backwards' });
  };

  /* ---------- re-parking: one pass, about 0.6s. The cars you didn't ask for fade where they stood (as ghosts, so the
     new arrangement is already in place underneath), the rest drive along their row to their new bays, and arrivals
     come up in their bays once the ghosts are gone, so two cars never share a bay (motion I6). ---------- */
  let gen = 0;
  const running = new Set();
  const ghosts = new Set();
  const keep = (a) => { if (a) { running.add(a); a.finished.then(() => running.delete(a), () => running.delete(a)); } return a; };
  const stopAll = () => { running.forEach((a) => a.cancel()); running.clear(); ghosts.forEach((g) => g.remove()); ghosts.clear(); };
  const box = (el, b) => { const r = el.getBoundingClientRect(); return { x: r.left - b.left, y: r.top - b.top, w: r.width, h: r.height }; };
  const onScreen = (r) => r.bottom > 0 && r.top < innerHeight;

  // a still copy of an outgoing card, laid over the page where it stood; it carries the old view so it keeps its shape
  const ghost = (el, r, view) => {
    const g = document.createElement('div');
    g.className = 'm-ghost'; g.setAttribute('aria-hidden', 'true'); g.inert = true;
    if (view) g.dataset.view = view;
    g.style.cssText = `left:${r.left + scrollX}px;top:${r.top + scrollY}px;width:${r.width}px;height:${r.height}px`;
    const c = el.cloneNode(true);
    c.hidden = false; c.style.height = '100%';
    g.appendChild(c);
    document.body.appendChild(g);
    const t0 = el.querySelector('[data-seam-target]'), t1 = c.querySelector('[data-seam-target]');
    if (t0 && t1) t1.scrollLeft = t0.scrollLeft;
    ghosts.add(g);
    const a = keep(g.animate([{ opacity: 1 }, { opacity: 0 }], { duration: tok('--t-exit'), easing: easeExit(), fill: 'forwards' }));
    a.finished.then(() => { g.remove(); ghosts.delete(g); }, () => {});
  };

  /* mutate(announce) applies the new state once. whole: every item changes shape (grid ↔ list), so all of them leave
     and come back rather than travel. A car travels only along a straight line: its own row in a grid, or up the
     column in a one-column list (order is kept, so nothing overtakes); anything else would cross another car. */
  const layout = (list, items, mutate, whole = false) => {
    if (!on) { mutate(true); return; }
    const g = ++gen;
    stopAll();
    items = items.filter(Boolean);
    const view = list.dataset.view;
    const b0 = list.getBoundingClientRect();
    const before = new Map();
    items.forEach((el) => { if (!el.hidden) before.set(el, { ...box(el, b0), r: el.getBoundingClientRect() }); });

    mutate(true);

    const b1 = list.getBoundingClientRect();
    const after = new Map();
    items.forEach((el) => { if (!el.hidden) after.set(el, box(el, b1)); });
    const far = innerHeight * 0.9;
    const column = [...after.values()].every((a) => Math.abs(a.x) < 1);
    const leave = [], moves = [], enters = [];
    items.forEach((el) => {
      const b = before.get(el), a = after.get(el);
      if (!a) { if (b) leave.push(el); return; }
      if (!b) { enters.push(el); return; }
      const dx = b.x - a.x, dy = b.y - a.y;
      const straight = !whole && (column ? Math.abs(dx) < 1 && Math.abs(dy) <= far : Math.abs(dy) < 1)
        && Math.abs(a.w - b.w) < 1 && Math.abs(a.h - b.h) < 1;
      if (!straight) { leave.push(el); enters.push(el); }
      else if (Math.abs(dx) > 0.5 || Math.abs(dy) > 0.5) moves.push([el, dx, dy]);
    });

    let gone = false;
    leave.forEach((el) => { const b = before.get(el); if (onScreen(b.r)) { ghost(el, b.r, view); gone = true; } });
    const tm = tok('--t-move'), ta = tok('--t-arrive'), st = tok('--stagger-tight');
    // a car driving to its bay rides above the fading ghosts, so its text never double-exposes with theirs
    moves.forEach(([el, dx, dy]) => {
      el.classList.add('m-moving');
      const a = keep(el.animate([{ transform: `translate(${dx}px, ${dy}px)` }, { transform: 'none' }], { duration: tm, easing: ease() }));
      const done = () => el.classList.remove('m-moving');
      a.finished.then(done, done);
    });
    const lead = gone ? tok('--t-exit') : 0;
    const t0 = performance.now();
    let k = 0;
    enters.forEach((el) => {
      const r = el.getBoundingClientRect();
      const d = lead + (onScreen(r) ? Math.min(k++, 3) * st : 0);
      keep(el.animate([{ opacity: 0 }, { opacity: 1 }], { duration: ta, delay: d, easing: ease(), fill: 'backwards' }));
      if (!el.hasAttribute('data-seam')) return;
      // a car parked far down the list may never have loaded its photo: hold the bay until it has, never open on nothing
      el.classList.add('m-wait');
      ready(target(el)).then(() => { if (g === gen || el.classList.contains('m-wait')) keep(seam(el, Math.max(0, t0 + d - performance.now()), ta)); });
    });
  };

  /* ---------- photos: up out of the floor line, once decoded and on screen ---------- */
  const photos = () => {
    if (!on) return;
    const vh = innerHeight;
    const waiting = [...document.querySelectorAll('[data-seam]')].filter((el) => !el.hidden && el.getBoundingClientRect().top > vh);
    if (!waiting.length) return;
    waiting.forEach((el) => el.classList.add('m-wait'));
    const io = new IntersectionObserver((entries) => {
      const batch = entries.filter((e) => e.isIntersecting).map((e) => e.target)
        .sort((a, b) => { const ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect(); return (ra.top - rb.top) || (ra.left - rb.left); });
      const t0 = performance.now();
      batch.forEach((el, k) => {
        io.unobserve(el);
        if (!el.classList.contains('m-wait')) return;       // already brought in by a re-park
        const at = t0 + Math.min(k, 3) * tok('--stagger');   // capped: the last card in view is never kept waiting
        ready(target(el)).then(() => seam(el, Math.max(0, at - performance.now()), tok('--t-reveal')));
      });
    }, { rootMargin: '0px 0px -40px 0px', threshold: 0 });
    waiting.forEach((el) => io.observe(el));
    addEventListener('beforeprint', () => document.querySelectorAll('.m-wait').forEach((el) => el.classList.remove('m-wait')));
  };

  /* ---------- the opening: the headline is set line by line, then the two actions pull in ---------- */
  const opening = async () => {
    const h = document.querySelector('[data-rise]');
    if (!on || !h) { root.classList.add('m-hero'); return; }
    await Promise.race([document.fonts ? document.fonts.ready : null, sleep(200)]);   // a cold font load is not worth a later headline
    // Play only with the real face in (lines measured in a fallback face would reflow when restored) and only while the
    // CSS failsafe has not yet shown the headline; otherwise it simply stands, at once and still.
    const fontsIn = !document.fonts || document.fonts.status === 'loaded';
    if (!fontsIn || getComputedStyle(h).opacity === '1') { root.classList.add('m-hero'); return; }
    const html = h.innerHTML;
    // measure the lines as the browser actually set them, then give each line its own mask
    h.innerHTML = html.split(' ').map((w) => `<span class="m-w">${w}</span>`).join(' ');
    const lines = [];
    let top = null;
    h.querySelectorAll('.m-w').forEach((w) => {
      if (top === null || Math.abs(w.offsetTop - top) > 4) { lines.push([]); top = w.offsetTop; }
      lines[lines.length - 1].push(w.innerHTML);
    });
    h.innerHTML = lines.map((l) => `<span class="m-ln"><span>${l.join(' ')}</span></span>`).join('');
    const dur = tok('--t-enter'), step = tok('--stagger-line');
    // each line starts well below its mask (140%), so no glyph top shows through before it moves
    const rise = [...h.querySelectorAll('.m-ln > span')].map((s, i) =>
      s.animate([{ transform: 'translateY(140%)' }, { transform: 'none' }], { duration: dur, delay: i * step, easing: ease(), fill: 'backwards' }));
    // the subline follows as the next line, so it never stands alone under an empty headline
    const follow = [...document.querySelectorAll('[data-rise-follow]')].map((el, j) => {
      const keepHtml = el.innerHTML;
      el.innerHTML = `<span class="m-blk"><span>${keepHtml}</span></span>`;
      const a = el.querySelector('.m-blk > span').animate([{ transform: 'translateY(115%)' }, { transform: 'none' }],
        { duration: tok('--t-slow'), delay: (lines.length + j) * step, easing: ease(), fill: 'backwards' });
      a.finished.then(() => { el.innerHTML = keepHtml; }, () => { el.innerHTML = keepHtml; });
      return a;
    });
    const pull = document.querySelector('[data-pull]');
    if (pull && matchMedia('(min-width: 761px)').matches) {
      const d = tok('--pull');
      [...pull.children].forEach((b, j) => b.animate(
        [{ opacity: 0, transform: `translateX(${-d}px)` }, { opacity: 1, transform: 'none' }],
        { duration: tok('--t-slow'), delay: (lines.length + follow.length) * step + j * tok('--stagger'), easing: ease(), fill: 'backwards' }));
    }
    root.classList.add('m-hero');   // releases the CSS failsafe; the animations above now own the hidden state
    Promise.all(rise.map((a) => a.finished)).then(() => { h.innerHTML = html; }, () => { h.innerHTML = html; });
  };

  /* ---------- the settle, where scroll-driven CSS is missing ---------- */
  const settle = () => {
    if (!on || (window.CSS && CSS.supports('animation-timeline: view()'))) return;
    document.querySelectorAll('[data-settle]').forEach((band) => {
      const img = band.querySelector('img');
      if (!img) return;
      let ticking = false;
      const scrub = () => {
        ticking = false;
        const r = band.getBoundingClientRect();
        const p = Math.min(1, Math.max(0, (innerHeight - r.top) / (innerHeight + r.height)));
        img.style.transform = `scale(${(1.06 - 0.06 * p).toFixed(4)})`;
      };
      addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(scrub); } }, { passive: true });
      scrub();
    });
  };

  window.EMCMotion = { on, layout };
  opening();
  const init = () => { photos(); settle(); };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
