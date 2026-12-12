/* EMC v3 · motion layer. Vanilla, no dependencies: IntersectionObserver, CSS transitions, WAAPI for the walk-around
   dissolve, CSS scroll-driven animation for the pinned break (with a time-based fallback). Timing lives in motion.css.

   Progressive enhancement, in this order of safety:
   - Scripts off, this file failing, or reduced motion: nothing is ever hidden. The file returns before touching the page.
   - The pre-reveal state is applied only by this file, only to elements still BELOW the viewport when it runs, so nothing
     on screen can flash or go missing. On a reload, a back navigation or a #hash, it waits for the browser to restore
     the scroll position first.
   - Each reveal plays once. Scrolling back up leaves things where they are.
   - Focus landing inside a waiting element, the floor filter, or a resize mid-reveal finishes the reveal instantly.
   - Heading lines are the real rendered lines: split at the moment of the reveal, restored to the original markup the
     moment it ends, so later reflow (resize, font swap) is the browser's own. */
(() => {
  'use strict';
  const root = document.documentElement;
  const still = matchMedia('(prefers-reduced-motion: reduce)');
  if (still.matches || !('IntersectionObserver' in window) || !root.classList.contains('js')) return;
  root.classList.add('m-on');

  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const ms = (name) => parseFloat(getComputedStyle(root).getPropertyValue(name)) || 0;
  const fine = matchMedia('(hover: hover) and (pointer: fine)');
  const raf = (fn) => requestAnimationFrame(fn);

  /* ======================================================================================================== walk-around
     Calm by design: on a mouse, pointer POSITION never picks a frame. Moving across a card changes nothing beyond its
     quiet hover. Resting on the photo for --m-dwell starts a slideshow (each frame holds --m-hold, then crossfades over
     --m-dur-fade); only one card runs one at a time. The prev / next buttons (main.js) and the arrow keys step one
     frame with the shorter --m-dur-step crossfade and stop the slideshow for that visit. Leaving the photo fades back
     to the lead frame. Never more than two frames on screen: the base and one incoming; a crossfade on its way back to
     the base simply reverses; a frame shows only once decoded. The position mark glides in step.
     Touch: the native scroll-snap strip stays (one continuous strip under the finger); the mark follows the strip. */
  const walks = $$('[data-walk]');
  let activeShow = null;                                  // the one card running a slideshow
  walks.forEach((w) => {
    const track = $('.walk__track', w);
    const els = $$('.walk__f', w);
    const imgs = els.map((el) => $('img', el));
    const n = els.length;
    if (!track || n < 2) return;
    const pos = document.createElement('span');
    pos.className = 'walk__pos';
    pos.setAttribute('aria-hidden', 'true');
    w.appendChild(pos);
    w.classList.add('has-pos');

    let base = 0;          // the frame fully shown underneath
    let top = null;        // the one frame crossfading over it: { i, a, d }
    let want = 0;          // the frame most recently asked for
    let mode = 'manual';
    let tw = track.clientWidth || 1;
    new ResizeObserver(([e]) => { tw = e.contentRect.width || tw; }).observe(track);
    const ease = () => getComputedStyle(root).getPropertyValue('--m-ease-fade').trim() || 'ease-in-out';
    const durOf = (m) => ms(m === 'manual' ? '--m-dur-step' : '--m-dur-fade');
    const mark = (p, d) => {
      if (d != null) pos.style.setProperty('--m-pos-dur', `${d}ms`);
      pos.style.setProperty('--p', String(p));
    };

    const settle = (i) => {
      base = i; top = null;
      els.forEach((el, k) => {
        el.getAnimations().forEach((x) => x.cancel());
        el.classList.toggle('is-base', k === i);
        el.style.zIndex = '';
      });
    };
    const ready = (i) => {
      const img = imgs[i];
      if (!img) return Promise.resolve();
      if (!img.getAttribute('srcset') && img.dataset.srcset) { img.srcset = img.dataset.srcset; img.removeAttribute('data-srcset'); }
      if (img._ok === true) return Promise.resolve();
      if (!img._ok) img._ok = (img.decode ? img.decode() : Promise.resolve()).then(() => { img._ok = true; }, () => { img._ok = null; });
      return img._ok;
    };
    let pump = () => {};
    const start = (i) => {
      const el = els[i];
      const d = durOf(mode);
      el.getAnimations().forEach((x) => x.cancel());
      el.style.zIndex = '2';
      const a = el.animate([{ opacity: 0 }, { opacity: 1 }], { duration: d, easing: ease(), fill: 'forwards' });
      top = { i, a, d };
      a.onfinish = () => {
        if (!top || top.a !== a) return;
        if (a.playbackRate < 0) settle(base); else settle(i);       // reversed: it went back out; else it landed
        pump();
      };
    };
    const hurry = () => {                                          // land the running crossfade fast, then go on
      const a = top.a;
      const r = a.playbackRate;
      const t = a.currentTime || 0;
      const left = r > 0 ? top.d - t : t;
      const h = ms('--m-dur-hurry');
      if (left > h && Math.abs(r) === 1) a.updatePlaybackRate(Math.sign(r) * (left / h));
    };
    pump = () => {
      if (top) {
        const r = top.a.playbackRate;
        if (top.i === want) { if (r < 0) top.a.reverse(); return; }     // asked for it again: fade back in
        if (want === base) { if (r > 0) top.a.reverse(); return; }      // back to the base: the fade reverses
        hurry();
        return;
      }
      if (want === base) return;
      const i = want;
      ready(i).then(() => { if (top) return; if (want === i && base !== i) start(i); else pump(); });
    };

    /* the slideshow: dwell, then hold / crossfade, looping */
    let dwellT = 0;
    let showT = 0;
    let running = false;
    let paused = false;                                   // a manual step pauses the slideshow for this visit
    const stop = () => { clearTimeout(dwellT); clearTimeout(showT); running = false; if (activeShow === w) activeShow = null; };
    const next = () => {
      showT = setTimeout(() => {
        if (!running) return;
        w._go((want + 1) % n, 'auto');
        next();
      }, ms('--m-hold') + durOf('auto'));
    };
    const begin = () => {
      if (running || paused || !fine.matches) return;
      if (activeShow && activeShow !== w) activeShow._calm();
      activeShow = w;
      running = true;
      if (w._load) w._load();
      w._go((want + 1) % n, 'auto');
      next();
    };
    const arm = () => {
      clearTimeout(dwellT);
      if (running || paused) return;
      dwellT = setTimeout(begin, ms('--m-dwell'));
    };
    w.addEventListener('pointerenter', (e) => { if (e.pointerType === 'mouse') arm(); });
    w.addEventListener('pointermove', (e) => { if (e.pointerType === 'mouse' && !running) arm(); });   // resting, not passing
    w.addEventListener('pointerleave', (e) => {
      if (e.pointerType !== 'mouse') return;
      stop();
      paused = false;
      if (want !== 0 && w._go) w._go(0, 'leave');
    });
    w._calm = () => { stop(); paused = false; if (want !== 0 && w._go) w._go(0, 'leave'); };
    w._still = () => { stop(); paused = false; want = 0; settle(0); mark(0, 0); if (w._go) w._go(0, 'instant'); };

    const mode0 = () => {
      const s = fine.matches;
      w.classList.toggle('is-stack', s);
      stop();
      if (s) { track.scrollLeft = 0; settle(want); mark(want, 0); }
      else { settle(0); track.scrollLeft = want * tw; mark(want, 0); }
    };
    w._show = (i, m = 'manual') => {
      if (m === 'manual') { stop(); paused = true; }
      if (m === 'instant') { want = i; settle(i); mark(i, 0); return; }
      mode = m;
      want = i;
      if (fine.matches) { mark(i, durOf(m)); pump(); }
      else track.scrollTo({ left: i * tw, behavior: 'smooth' });
    };
    let sp = false;
    track.addEventListener('scroll', () => {
      if (fine.matches || sp) return;
      sp = true;
      raf(() => { sp = false; mark(Math.max(0, Math.min(n - 1, track.scrollLeft / tw)), 0); });
    }, { passive: true });
    fine.addEventListener('change', mode0);
    mode0();
  });

  /* ======================================================================================================== reveals
     Bound to roles, not to positions in the DOM: a group is a block that arrives as one; inside it, a heading (lines
     slide in), supporting parts (rise), a product photo (opens), a card body (rises further), the map pin (lands). */
  // Each entry is one arrival. `rise` is a list of steps (each step one selector, its parts move together), so a block
  // with many parts still arrives in two or three beats, never a cascade. `row: true` staggers siblings that enter
  // together, left to right. `media` limits an entry to wide ('w') or narrow ('n') screens, decided at load.
  const narrow = matchMedia('(max-width: 767px)').matches;
  // the About statement scrubs word by word where scroll-driven CSS exists and About is still below the viewport
  const about = $('#about');
  const words = about ? $$('.about__statement[data-words] .w', about) : [];
  const scrub = !!(about && words.length && window.CSS && CSS.supports && CSS.supports('animation-timeline: view()')
    && about.getBoundingClientRect().top > innerHeight);
  const PLAN = [
    { sel: '.floor__head', head: 'h2', rise: [':scope > :not(h2)'] },
    { sel: '#search', self: 'm-r' },                                             // the search bar rises as one bar
    { sel: '#cars > *', self: 'm-c', row: true },
    { sel: '.shop__eye', self: 'm-f' },                                          // the eyebrow fades in place: rising, it would cross the heading
    { sel: '.shop__top', head: '.shop__h', rise: ['.shop__line', '.shop__all-btn'] },
    { sel: '.shop__bodies > li', self: 'm-r', row: true },                       // rows rise, the stagger capped at three steps
    { sel: '.mk__vp', self: 'm-f' },                                             // the logo band: one quiet fade; its track already moves
    { sel: '.feat__mod', self: 'm-g' },                                          // its glow (::before) fades in with the module
    { sel: '.feat__g', head: '.feat__h' },                                       // the section heading wipes in first
    { sel: '.feat__stage', self: 'm-o' },                                        // then the module arrives together: the photo
    { sel: '.feat__thumbs', self: 'm-r' },                                       // opens, its thumbs rise with it,
    { sel: '.feat__info', self: 'm-c' },                                         // the card rises as one piece
    { sel: '.sell__copy', head: 'h2', rise: ['.sell__lead', '.sell__steps'] },  // heading wipes, lead rises, the steps rise as one beat; the photo stays still
    { sel: '.sell__panel', self: 'm-r' },
    { sel: '.vb__copy', head: '.vb__h', rise: ['.vb__lead, .ctas'] },
    { sel: '.rev__score', head: '.rev__num', rise: [':scope > :not(.rev__num)'] },
    { sel: '.rev__main', self: 'm-r' },                                          // the lead quote
    { sel: '.rev__railhead', self: 'm-r' },
    { sel: '.rev__rail', self: 'm-c' },                                          // the rail rises as one piece: cards clipped by it never wait
    { sel: '.about__copy', head: '.about__label', rise: scrub ? [] : ['.about__statement', '.about__fact'] },
    { sel: '.ig__head', head: '.ig__h', rise: ['.ig__sub', '.ig__ctl'] },
    { sel: '.ig__rail', self: 'm-c' },                                          // the rail arrives whole: tiles clipped by it never intersect, so no per-tile reveal
    { sel: '.visit__head', head: 'h2', rise: [':scope > :not(h2)'] },
    { sel: '.map__view', pin: '.map__pin', half: true },
    { sel: '.map__card', self: 'm-r' },
    { sel: '.ftr__top', self: 'm-r' },
    { sel: '.ftr__markw', head: '.ftr__mark', variant: 'm-h--rise' },              // the page's last image: one confident rise
    { sel: '.ftr__base', self: 'm-r' },
  ];
  const groups = [];
  const byEl = new Map();
  PLAN.forEach((p) => {
    if ((p.media === 'w' && narrow) || (p.media === 'n' && !narrow)) return;
    $$(p.sel).forEach((el) => {
      if (byEl.has(el)) return;
      const g = { el, parts: [], head: null, row: !!p.row, card: !!el.closest('#cars'), half: !!p.half, done: false, timer: 0, html: '' };
      if (p.self) g.parts.push([el, p.self, p.lead ? 1 : 0]);
      if (p.head) { g.head = $(p.head, el); if (g.head && p.variant) g.head.classList.add(p.variant); }
      if (p.rise) p.rise.forEach((sel, step) => $$(sel, el).forEach((r) => { if (!r.hidden && r !== g.head) g.parts.push([r, 'm-r', step + 1]); }));
      if (p.pin) { const pin = $(p.pin, el); if (pin) g.parts.push([pin, 'm-p', 1]); }
      groups.push(g);
      byEl.set(el, g);
    });
  });

  const classes = ['m-h', 'm-r', 'm-o', 'm-c', 'm-p', 'm-f', 'm-g', 'is-in', 'is-split', 'will-m'];
  const clean = (g) => {
    clearTimeout(g.timer);
    const all = [g.el, ...g.parts.map(([e]) => e)];
    if (g.head) all.push(g.head);
    all.forEach((e) => { e.classList.add('m-now'); e.classList.remove(...classes); e.style.removeProperty('--d'); });
    if (g.head && g.html) { g.head.innerHTML = g.html; g.head.style.width = ''; g.html = ''; }
    raf(() => all.forEach((e) => e.classList.remove('m-now')));
    g.el.dispatchEvent(new CustomEvent('m:revealed', { bubbles: true }));   // ig.js starts its reels only after this
  };

  // Split a heading into its rendered lines. Returns the original markup (restored when the reveal ends), or false
  // when it cannot be done safely (then the heading simply rises).
  const split = (h) => {
    const html = h.innerHTML;
    const plain = [...h.childNodes].every((n) => n.nodeType === 3 || n.nodeName === 'BR');
    const w = h.getBoundingClientRect().width;
    if (!plain) {
      if (h.getClientRects().length !== 1 || h.getBoundingClientRect().height > parseFloat(getComputedStyle(h).lineHeight) * 1.5) return false;
      h.style.width = `${w}px`;
      h.innerHTML = `<span class="ln"><span class="ln__i">${html}</span></span>`;
      return html;
    }
    // wrap each word in a measuring span, group the spans by the line they render on
    const words = [];
    const frag = document.createDocumentFragment();
    [...h.childNodes].forEach((n) => {
      if (n.nodeType !== 3) { frag.appendChild(n.cloneNode()); return; }
      n.data.split(/([ \t\n\r]+)/).forEach((t) => {
        if (!t) return;
        if (/^[ \t\n\r]+$/.test(t)) { frag.appendChild(document.createTextNode(t)); return; }
        const s = document.createElement('span');
        s.textContent = t;
        words.push(s);
        frag.appendChild(s);
      });
    });
    h.replaceChildren(frag);
    const lines = [];
    let top = null;
    for (const s of words) {
      const rs = s.getClientRects();
      if (rs.length !== 1) { h.innerHTML = html; return false; }   // a word broken across lines: keep the markup
      if (top === null || Math.abs(rs[0].top - top) > 4) { lines.push([]); top = rs[0].top; }
      lines[lines.length - 1].push(s.textContent);
    }
    h.style.width = `${w}px`;
    h.replaceChildren(...lines.map((l, i) => {
      const ln = document.createElement('span');
      const inner = document.createElement('span');
      ln.className = 'ln';
      inner.className = 'ln__i';
      inner.style.setProperty('--li', String(i));
      inner.textContent = l.join(' ');
      ln.appendChild(inner);
      return ln;
    }));
    return html;
  };

  const fontsReady = () => (document.fonts && document.fonts.status !== 'loaded'
    ? Promise.race([document.fonts.ready, new Promise((r) => setTimeout(r, 300))]) : Promise.resolve());   // a blink at most

  const reveal = (g, d0 = 0) => {
    if (g.done) return;
    g.done = true;
    (g.obs || io).unobserve(g.el);
    const lead = ms('--m-lead');
    const step = ms('--m-step');
    const go = () => {
      let lines = 0;
      if (g.head) {
        const html = split(g.head);
        if (html) {
          g.html = html;
          lines = g.head.querySelectorAll('.ln').length;
          g.head.style.setProperty('--d', `${d0}ms`);
          g.head.classList.add('is-split');
        } else {
          g.head.classList.remove('m-h');
          g.head.classList.add('m-r');
          g.head.style.setProperty('--d', `${d0}ms`);
        }
      }
      g.parts.forEach(([e, , k]) => {
        e.style.setProperty('--d', `${Math.round(d0 + (k ? lead + (k - 1) * step : 0))}ms`);
        e.classList.add('will-m');
      });
      void g.el.offsetWidth;                                         // commit the start state of the split lines
      raf(() => {
        if (g.head) g.head.classList.add('is-in');
        g.parts.forEach(([e]) => e.classList.add('is-in'));
      });
      const maxK = g.parts.reduce((m, [, , k]) => Math.max(m, k), 0);
      const end = d0 + Math.max(
        ms('--m-dur-head') + Math.max(0, lines - 1) * ms('--m-step-line'),
        (maxK ? lead + (maxK - 1) * step : 0) + ms('--m-dur-4'),
        ms('--m-dur-5'),                                             // the sell photo, the longest single part
      );
      g.timer = setTimeout(() => clean(g), end + 120);
    };
    if (g.head) fontsReady().then(go); else go();
  };

  // finish at once: focus, filter, resize
  const now = (g) => {
    if (!g.done) { g.done = true; (g.obs || io).unobserve(g.el); }
    clean(g);
  };

  const io = new IntersectionObserver((entries) => {
    const hit = entries.filter((e) => e.isIntersecting && byEl.get(e.target) && !byEl.get(e.target).done)
      .sort((a, b) => (a.boundingClientRect.top - b.boundingClientRect.top) || (a.boundingClientRect.left - b.boundingClientRect.left));
    let c = 0;
    hit.forEach((e) => {
      const g = byEl.get(e.target);
      reveal(g, g.row ? Math.min(c++, 3) * ms('--m-step') : 0);
    });
  }, { rootMargin: '0px 0px -8% 0px' });
  const ioHalf = new IntersectionObserver((entries) => {
    entries.forEach((e) => { if (e.isIntersecting) reveal(byEl.get(e.target), ms('--m-dur-1')); });
  }, { threshold: 0.55 });
  const ioEnd = new IntersectionObserver((entries) => {
    entries.forEach((e) => { if (e.isIntersecting) reveal(byEl.get(e.target), 0); });
  });

  let armed = false;
  const arm = () => {
    if (armed) return;
    armed = true;
    const vh = innerHeight;
    groups.forEach((g) => {
      const r = g.el.getBoundingClientRect();
      if (r.top < vh || (!r.width && !r.height)) { g.done = true; return; }   // on screen, above it, or not displayed
      if (g.head) g.head.classList.add('m-h');
      g.parts.forEach(([e, cls]) => e.classList.add(cls));
      // near the very end of the page an element may never cross the trigger line: watch it without the margin
      const nearEnd = r.top + scrollY > document.documentElement.scrollHeight - vh * 0.12;
      g.obs = g.half ? ioHalf : (nearEnd ? ioEnd : io);
      g.obs.observe(g.el);
    });
    // the class of bug, not one row: whatever is still waiting when the visitor reaches the end of the page (on a short
    // or very tall viewport the last rows may never cross a trigger line) is revealed, in place, at once
    const end = document.createElement('div');
    end.setAttribute('aria-hidden', 'true');
    end.style.cssText = 'height:1px;margin-top:-1px;pointer-events:none';
    document.body.appendChild(end);
    new IntersectionObserver(([e]) => {
      if (!e.isIntersecting) return;
      groups.forEach((g) => { if (!g.done && g.el.getBoundingClientRect().top < innerHeight) reveal(g, 0); });
    }).observe(end);
  };
  /* ======================================================================================================== About
     A full-screen statement that holds while its words come up to full ink one after another, linear to scroll and
     reversible; the fact line rises as the last word lands. Each word owns a slice of the pinned scroll (motion.css).
     Applied only here, only when motion is allowed and scroll-driven CSS exists: otherwise the statement is simply
     in full ink and nothing pins. Past the pin every word is at full ink, whatever the speed of the scroll. */
  if (scrub) {
    const n = words.length;
    const span = 82;                                   // % of the pin the words take; the rest lands the fact line
    words.forEach((w, i) => {
      w.style.setProperty('--a', `${((i / n) * span).toFixed(2)}%`);
      w.style.setProperty('--b', `${(((i + 1) / n) * span).toFixed(2)}%`);
    });
    // two stalls must not sit back to back: if the reviews sheet leaves less than a screen of ordinary scroll between
    // the break and this pin, the pin shortens in proportion (never below 40svh)
    const rev = $('.rev');
    if (rev) {
      const gap = (about.getBoundingClientRect().top - rev.getBoundingClientRect().top) / innerHeight;
      const base = parseFloat(getComputedStyle(root).getPropertyValue('--m-about-pin')) || 75;
      if (gap < 1) about.style.setProperty('--m-about-pin', `${Math.max(40, Math.round(base * gap))}svh`);
    }
    about.classList.add('m-scrub');
  }

  const nav = performance.getEntriesByType && performance.getEntriesByType('navigation')[0];
  const restoring = !!location.hash || (nav && nav.type !== 'navigate');
  if (restoring && document.readyState !== 'complete') addEventListener('load', () => setTimeout(() => raf(arm), 80), { once: true });
  else raf(arm);

  // keyboard focus landing inside something not yet revealed: show it now
  document.addEventListener('focusin', (e) => {
    groups.forEach((g) => { if ((!g.done || g.timer) && (g.el.contains(e.target) || (g.head && g.head.contains(e.target)))) now(g); });
  });
  // the floor filter shows cards that may never have scrolled into view: they appear at rest, the filter moves them
  // main.js fires floor:filter after every filter change (dropdowns by mouse or keyboard, shop-by tiles and marques):
  // cards shown by a filter appear at rest, the view transition moves them; a running slideshow returns to its lead
  document.addEventListener('floor:filter', () => {
    groups.forEach((g) => { if (g.card) now(g); });
    walks.forEach((w) => { if (w._still) w._still(); });
  });
  // a width change mid-reveal: finish it (the split lines belong to the old width)
  let lastW = innerWidth;
  addEventListener('resize', () => {
    if (innerWidth === lastW) return;
    lastW = innerWidth;
    groups.forEach((g) => { if (g.done && g.timer) now(g); });
  });

  /* ======================================================================================================== hero copy exit
     The copy block must be gone before the rising floor reaches its lowest line. The sheet's edge sits at
     (hero height - scroll); the block's bottom sits at (its layout bottom - the drift so far). Solving for the moment
     they would meet, less a margin, gives the scroll length of the fade: long on wide screens where the copy sits high,
     short on phones where it sits low. Measured from layout (offsets), so the scroll position never feeds back. */
  const heroBox = $('.hero');
  const heroCopy = heroBox && $('.hero__copy', heroBox);
  if (heroCopy) {
    const copyExit = () => {
      let y = 0;
      for (let e = heroCopy; e && e !== heroBox; e = e.offsetParent) y += e.offsetTop;
      const bottom = y + heroCopy.offsetHeight;
      const H = heroBox.offsetHeight;
      const vh = innerHeight;
      const D = Math.min(140, Math.max(80, vh * 0.12));          // the drift: 80-140px, by screen height
      const gap = H - bottom;                                     // block bottom to the sheet's starting edge
      const end = Math.max(48, Math.min(vh * 0.45, gap + D - 24));
      heroBox.style.setProperty('--m-copy-d', `${Math.round(D)}px`);
      heroBox.style.setProperty('--m-copy-end', `${Math.round(end)}px`);
    };
    copyExit();
    if (document.fonts) document.fonts.ready.then(copyExit);
    let ct = 0;
    addEventListener('resize', () => { cancelAnimationFrame(ct); ct = raf(copyExit); });
  }

  /* ======================================================================================================== the break
     With scroll-driven animation the exit is pure CSS (motion.css). Without it, the same exit plays by time when the
     sheet's edge passes a line: reversible, never scrubbed. */
  const vb = $('.vb');
  const sheet = $('.rev');
  if (vb && sheet && !(window.CSS && CSS.supports && CSS.supports('animation-timeline: view()'))) {
    root.classList.add('m-noscrub');
    const tall = matchMedia('(orientation: portrait) and (max-width: 1100px)').matches;
    new IntersectionObserver(([e]) => vb.classList.toggle('is-covering', e.isIntersecting),
      { rootMargin: `0px 0px ${tall ? 0 : -30}% 0px` }).observe(sheet);
  }
})();
