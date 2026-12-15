/* EMC homepage v3: header state, menu sheet, the walk-around, the floor filter, the sell form's listboxes and states.
   Vanilla, no dependencies. With this file absent the page is complete: every car shows its lead photo, price and
   history, the hero links go to the floor, and the form's fields are plain text inputs. */
(() => {
  'use strict';
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const still = matchMedia('(prefers-reduced-motion: reduce)');
  const idle = (fn, timeout = 2500) => ('requestIdleCallback' in window ? requestIdleCallback(fn, { timeout }) : setTimeout(fn, 900));

  /* ---------- header: transparent over the hero; solid black once the hero's bottom edge passes under it */
  const hdr = $('#hdr');
  const hero = $('.hero');
  const floorTop = $('#floor');
  let ticking = false;
  const srp = document.body.classList.contains('srp');            // v4 · the inventory page: no hero, the bar is solid from the top
  const setHdr = () => {
    ticking = false;
    if (!hero) { hdr.dataset.s = 'solid'; return; }
    // the floor's top edge, not the hero's bottom: the hero may stay pinned while the floor rises over it (motion.css)
    const edge = floorTop ? floorTop.getBoundingClientRect().top : hero.getBoundingClientRect().bottom;
    const s = edge <= hdr.offsetHeight ? 'solid' : 'top';
    if (hdr.dataset.s !== s) hdr.dataset.s = s;
  };
  addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(setHdr); } }, { passive: true });
  addEventListener('resize', setHdr);
  setHdr();

  /* ---------- menu sheet (below 1180px) */
  const burger = $('.burger');
  const sheet = $('#sheet');
  const openSheet = (open) => {
    sheet.hidden = !open;
    burger.setAttribute('aria-expanded', String(open));
    document.documentElement.style.overflow = open ? 'hidden' : '';
    (open ? $('.sheet__close', sheet) : burger).focus();
  };
  burger.addEventListener('click', () => openSheet(true));
  $('.sheet__close', sheet).addEventListener('click', () => openSheet(false));
  sheet.addEventListener('click', (e) => { if (e.target.closest('a')) openSheet(false); });
  sheet.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') openSheet(false);
    if (e.key !== 'Tab') return;
    const f = $$('a, button', sheet);
    if (e.shiftKey && document.activeElement === f[0]) { e.preventDefault(); f[f.length - 1].focus(); }
    else if (!e.shiftKey && document.activeElement === f[f.length - 1]) { e.preventDefault(); f[0].focus(); }
  });
  matchMedia('(min-width: 1180px)').addEventListener('change', (m) => { if (m.matches && !sheet.hidden) openSheet(false); });

  /* ---------- the walk-around: prev / next buttons on the photo (mouse), swipe on touch, arrow keys on the card link.
     Pointer position never picks a frame; motion.js adds the dwell slideshow and the crossfade. */
  const walkLive = $('#walkLive');
  const loaders = new WeakMap();
  $$('[data-walk]').forEach((w) => {
    const card = w.closest('.car');
    const track = $('.walk__track', w);
    const segs = $$('.walk__seg li', w);
    const link = $('.car__link', card);
    const n = segs.length;
    let at = 0;
    let loaded = false;
    const load = () => {
      if (loaded) return;
      loaded = true;
      $$('img[data-srcset]', w).forEach((img) => { img.srcset = img.dataset.srcset; img.removeAttribute('data-srcset'); });
    };
    loaders.set(w, load);
    const mark = (i) => {
      if (i === at) return;
      segs[at].removeAttribute('aria-current');
      segs[i].setAttribute('aria-current', 'true');
      at = i;
    };
    const go = (i, mode) => {
      i = ((i % n) + n) % n;                                   // the buttons loop; keys clamp before they call
      // motion.js (when loaded, motion allowed) crossfades one frame over the other and moves the position mark;
      // without it, or under reduced motion, the swap is instant: one state at a time
      if (w._show && !still.matches) w._show(i, mode);
      else track.scrollLeft = Math.round(i * track.getBoundingClientRect().width);
      mark(i);
    };
    w._go = go;
    w._load = load;
    w.addEventListener('touchstart', load, { passive: true });
    // previous / next on the photo, for the mouse. Keyboard users keep one tab stop per card and step with the arrow
    // keys on its link (announced), so these stay out of the tab order and out of the accessibility tree.
    [['prev', -1, 'm14.5 6-6 6 6 6'], ['next', 1, 'm9.5 6 6 6-6 6']].forEach(([dir, step, d]) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = `walk__btn walk__btn--${dir}`;
      b.tabIndex = -1;
      b.setAttribute('aria-hidden', 'true');
      b.innerHTML = `<svg viewBox="0 0 24 24"><path d="${d}"/></svg>`;
      b.addEventListener('mousedown', (e) => e.preventDefault());
      b.addEventListener('click', (e) => { e.preventDefault(); load(); go(at + step); });
      w.appendChild(b);
    });
    let st = false;
    track.addEventListener('scroll', () => {
      if (st) return;
      st = true;
      requestAnimationFrame(() => { st = false; mark(Math.max(0, Math.min(n - 1, Math.round(track.scrollLeft / track.getBoundingClientRect().width)))); });
    }, { passive: true });
    link.addEventListener('focus', load);
    link.addEventListener('keydown', (e) => {
      const k = { ArrowRight: at + 1, ArrowLeft: at - 1, Home: 0, End: n - 1 }[e.key];
      if (k === undefined) return;
      e.preventDefault();
      go(Math.max(0, Math.min(n - 1, k)));
      walkLive.textContent = `Photo ${at + 1} of ${n}`;
    });
    addEventListener('resize', () => { if (at) go(at); });
  });

  // Frames 2-6 of the cards on screen load once the page is idle; never on first paint.
  const startIdleLoading = () => {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((en) => {
        if (!en.isIntersecting) return;
        io.unobserve(en.target);
        idle(() => loaders.get(en.target)());
      });
    }, { rootMargin: '300px 0px' });
    $$('[data-walk]').forEach((w) => io.observe(w));
  };
  if (document.readyState === 'complete') idle(startIdleLoading);
  else addEventListener('load', () => idle(startIdleLoading), { once: true });

  /* ---------- custom listboxes (select-only combobox, WAI-ARIA APG pattern). No native option list. */
  const boxes = [];
  $$('[data-lb]').forEach((f) => {
    const input = $('.fld__i--plain', f);
    const lb = $('.lb', f);
    const btn = $('.lb__btn', f);
    const list = $('.lb__list', f);
    const opts = $$('[role="option"]', list);
    const val = $('.lb__v', btn);
    const label = $('label', f);
    lb.hidden = false;
    input.classList.add('is-enhanced');
    input.tabIndex = -1;
    input.setAttribute('aria-hidden', 'true');
    val.dataset.empty = '';
    label.addEventListener('click', (e) => { e.preventDefault(); btn.focus(); });

    let active = -1;
    let typed = '';
    let typedT = 0;
    const isOpen = () => !list.hidden;
    const ok = (o) => o && !o.hidden && o.getAttribute('aria-disabled') !== 'true';
    const selected = () => opts.findIndex((o) => o.getAttribute('aria-selected') === 'true');
    const setActive = (i, scroll = true, dir = 1) => {
      i = Math.max(0, Math.min(opts.length - 1, i));
      // step over options that are hidden or have no match under the other choices
      let k = i;
      while (opts[k] && !ok(opts[k])) k += dir;
      if (!opts[k]) { k = i; while (opts[k] && !ok(opts[k])) k -= dir; }
      if (!opts[k]) return;
      i = k;
      if (opts[active]) opts[active].classList.remove('is-active');
      active = i;
      opts[i].classList.add('is-active');
      btn.setAttribute('aria-activedescendant', opts[i].id);
      if (scroll) {
        const o = opts[i];
        if (o.offsetTop < list.scrollTop) list.scrollTop = o.offsetTop - 8;
        else if (o.offsetTop + o.offsetHeight > list.scrollTop + list.clientHeight) list.scrollTop = o.offsetTop + o.offsetHeight - list.clientHeight + 8;
      }
    };
    const show = (at) => {
      boxes.forEach((b) => b !== api && b.hide());
      list.hidden = false;
      // open upward when the space below cannot hold the list and the space above can
      const r = btn.getBoundingClientRect();
      const need = Math.min(list.scrollHeight, 292) + 8;
      list.classList.toggle('is-up', innerHeight - r.bottom < need && r.top - (parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--hdr')) || 80) > need);
      btn.setAttribute('aria-expanded', 'true');
      setActive(at ?? Math.max(0, selected()));
    };
    const hide = () => {
      if (!isOpen()) return;
      list.hidden = true;
      btn.setAttribute('aria-expanded', 'false');
      btn.removeAttribute('aria-activedescendant');
    };
    const paint = (o) => {
      const shown = o.dataset.label ?? o.dataset.value;
      val.textContent = shown || val.dataset.ph;
      if (shown) delete val.dataset.empty; else val.dataset.empty = '';
    };
    const choose = (i, refocus = true) => {
      if (!ok(opts[i])) return;
      opts.forEach((o, k) => o.setAttribute('aria-selected', String(k === i)));
      input.value = opts[i].dataset.value;
      paint(opts[i]);
      input.dispatchEvent(new Event('input', { bubbles: true }));
      hide();
      if (refocus) btn.focus();
    };
    // set a value from outside (the search bar's Clear, the Shop by links); silent: no input event
    const set = (v) => {
      const i = opts.findIndex((o) => o.dataset.value === v);
      if (i < 0) return;
      opts.forEach((o, k) => o.setAttribute('aria-selected', String(k === i)));
      input.value = v;
      paint(opts[i]);
    };
    const typeahead = (ch) => {
      clearTimeout(typedT);
      typed += ch.toLowerCase();
      typedT = setTimeout(() => { typed = ''; }, 600);
      const from = typed.length === 1 ? active + 1 : active;
      const order = opts.slice(from).concat(opts.slice(0, from));
      const hit = order.find((o) => ok(o) && (o.dataset.label || o.dataset.value).toLowerCase().startsWith(typed));
      if (hit) setActive(opts.indexOf(hit));
    };
    btn.addEventListener('click', () => (isOpen() ? hide() : show()));
    btn.addEventListener('keydown', (e) => {
      const k = e.key;
      if (!isOpen()) {
        if (['ArrowDown', 'ArrowUp', 'Enter', ' '].includes(k)) { e.preventDefault(); show(); return; }
        if (k === 'Home') { e.preventDefault(); show(0); return; }
        if (k === 'End') { e.preventDefault(); show(opts.length - 1); return; }
        if (k.length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey) { show(); typeahead(k); }
        return;
      }
      if (k === 'ArrowDown') { e.preventDefault(); setActive(active + 1); }
      else if (k === 'ArrowUp') { e.preventDefault(); if (e.altKey) { choose(active); } else setActive(active - 1, true, -1); }
      else if (k === 'Home') { e.preventDefault(); setActive(0); }
      else if (k === 'End') { e.preventDefault(); setActive(opts.length - 1, true, -1); }
      else if (k === 'PageDown') { e.preventDefault(); setActive(active + 10); }
      else if (k === 'PageUp') { e.preventDefault(); setActive(active - 10, true, -1); }
      else if (k === 'Enter' || (k === ' ' && !typed)) { e.preventDefault(); choose(active); }
      else if (k === 'Escape') { e.preventDefault(); hide(); }
      else if (k === 'Tab') { choose(active, false); }
      else if (k.length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey) { e.preventDefault(); typeahead(k); }
    });
    list.addEventListener('mousedown', (e) => e.preventDefault());       // keep focus on the combobox
    list.addEventListener('click', (e) => { const o = e.target.closest('[role="option"]'); if (o) choose(opts.indexOf(o)); });
    list.addEventListener('pointermove', (e) => { const o = e.target.closest('[role="option"]'); if (o && opts.indexOf(o) !== active) setActive(opts.indexOf(o), false); });
    btn.addEventListener('blur', () => setTimeout(() => { if (document.activeElement !== btn) hide(); }, 0));
    const api = { hide, set, btn, input, opts, key: f.dataset.key, err: $('.fld__e', f) };
    boxes.push(api);
  });
  document.addEventListener('pointerdown', (e) => { boxes.forEach((b) => { if (!b.btn.parentElement.contains(e.target)) b.hide(); }); });

  /* ---------- the floor's search bar. Every choice filters the cards here at once (up to six, in the floor's own order,
     with the same view transition the tabs had); the button opens the dealer's inventory search with the same choices
     (make[], model[], vehicle_type[], end_price, start_year: each verified on their site). Options that would match no
     car under the other choices are disabled; Model lists only the chosen make's models. */
  const GRID = srp ? Infinity : 4;                                                 // v4 · one row: CSS shows 4 from 1800px, 3 below (a swipe rail under 1024)
  const search = $('#search');
  const cars = $$('#cars .car');
  const floorLive = $('#floorLive');
  if (search && cars.length) {
    search.hidden = false;
    const fields = {};
    boxes.forEach((b) => { if (b.key && b.key !== 'sort') fields[b.key] = b; });
    const go = $('.search__go', search);
    const countEl = $('[data-count]', go);
    const status = $('#searchStatus');
    const clears = $$('.search__clear');
    const empty = $('#floorEmpty');
    const order = cars.slice();                                    // the build's running order (featured first)
    const val = (k) => (fields[k] ? fields[k].input.value : '');
    const kwIn = $('#skw', search);                                // v4 · keyword: every word must appear in the card's name, trim or facts
    const norm = (t) => t.toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
    // v4 · Saved (inventory page): the cars saved on their own pages (vdp.js, localStorage by stock id). The switch shows
    // only while one of them is on the floor; pressed, it is one more choice in the filter, so the count, the status and the
    // empty state follow it as they follow the others.
    const savedBtn = $('[data-saved-filter]');
    let saved = [];
    const paintSaved = () => {
      let ids = [];
      try { const a = JSON.parse(localStorage.getItem('emc-saved')); if (Array.isArray(a)) ids = a; } catch (e) { /* no storage: nothing saved */ }
      saved = ids.filter((id) => cars.some((c) => c.dataset.id === id));      // a sold car drops out of the count
      if (!savedBtn) return;
      savedBtn.parentNode.hidden = saved.length === 0;
      $('[data-saved-n]', savedBtn).textContent = saved.length;
      if (!saved.length) savedBtn.setAttribute('aria-pressed', 'false');
    };
    const savedOn = () => !!savedBtn && savedBtn.getAttribute('aria-pressed') === 'true';
    cars.forEach((c) => { c._kw = ` ${norm(`${c.dataset.year} ${c.dataset.make} ${c.dataset.model} ${c.dataset.body} ${(c.querySelector('h3, .car__name') || c).textContent} ${c.textContent}`)} `; });
    const test = (c, sel, skip) => Object.entries(sel).every(([k, v]) => {
      if (!v || k === skip) return true;
      if (k === 'make') return c.dataset.make === v;
      if (k === 'model') return c.dataset.model === v;
      if (k === 'body') return c.dataset.body === v;
      if (k === 'price') return Number(c.dataset.price) <= Number(v);
      if (k === 'year') return Number(c.dataset.year) >= Number(v);
      if (k === 'kw') return norm(v).split(' ').every((w) => c._kw.includes(` ${w}`));
      if (k === 'saved') return saved.includes(c.dataset.id);
      return true;
    });
    const current = () => ({ make: val('make'), model: val('model'), body: val('body'), price: val('price'), year: val('year'), kw: kwIn ? kwIn.value.trim() : '', saved: savedOn() ? '1' : '' });
    const refresh = () => {
      const sel = current();
      // each list's counts: the cars that match every other choice plus this option
      Object.entries(fields).forEach(([k, f]) => {
        f.opts.forEach((o) => {
          const v = o.dataset.value;
          if (k === 'model') o.hidden = !!(sel.make && o.dataset.make !== sel.make);
          if (!v) return;
          const n = cars.filter((c) => test(c, { ...sel, [k]: v })).length;
          const nEl = $('.lb__n', o);
          if (nEl) nEl.textContent = n;
          o.setAttribute('aria-disabled', String(n === 0));
        });
      });
    };
    const apply = (withVT) => {
      const sel = current();
      const hits = order.filter((c) => test(c, sel));
      const any = Object.values(sel).some(Boolean);
      const run = () => {
        let n = 0;
        order.forEach((c) => { c.dataset.n = hits.includes(c) && n < GRID ? String(++n) : '0'; });
        if (!any) order.forEach((c) => { c.dataset.n = c.dataset.n0; });     // nothing chosen: the curated six
        empty.hidden = hits.length > 0;
        $('#cars').hidden = hits.length === 0;
        const shown = cars.filter((c) => c.offsetParent !== null).length;
        status.textContent = any ? (hits.length ? `${hits.length} ${hits.length === 1 ? 'car matches' : 'cars match'}${hits.length > shown ? `, ${shown} shown here` : ''}` : 'No car matches') : '';
        floorLive.textContent = status.textContent;
      };
      if (withVT && document.startViewTransition && !still.matches) {
        const before = new Set(cars.filter((c) => c.offsetParent !== null));
        document.startViewTransition(() => {
          run();
          const step = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--m-step')) || 0;
          const css = cars.filter((c) => c.offsetParent !== null && !before.has(c))
            .sort((a, b) => Number(a.dataset.n) - Number(b.dataset.n))
            .map((c, j) => `::view-transition-new(${c.style.viewTransitionName}):only-child{animation-delay:${240 + j * step}ms}`).join('');
          let st = $('#vtStagger');
          if (!st) { st = document.createElement('style'); st.id = 'vtStagger'; document.head.appendChild(st); }
          st.textContent = css;
        });
      } else run();
      // the button: the same choices on the dealer's own search
      const q = [];
      Object.entries(fields).forEach(([k, f]) => { const o = f.opts.find((x) => x.getAttribute('aria-selected') === 'true'); if (o && o.dataset.q) q.push(o.dataset.q); });
      if (kwIn && kwIn.value.trim()) q.push(`searchstring=${encodeURIComponent(kwIn.value.trim())}`);
      go.href = go.dataset.base + (q.length ? `?${q.join('&')}` : '');
      if (countEl) countEl.textContent = hits.length;                       // (round X: the button no longer shows a count)
      const noun = $('[data-noun]', go); if (noun) noun.textContent = hits.length === 1 ? 'car' : 'cars';
      // a body type chosen from a Shop by tile shows as a removable chip (the bar has no body dropdown)
      const chip = $('.search__chip', search);
      if (chip && fields.body) {
        const o = fields.body.opts.find((x) => x.getAttribute('aria-selected') === 'true' && x.dataset.value);
        chip.hidden = !o;
        if (o) $('[data-chip]', chip).textContent = o.dataset.label || o.dataset.value;
      }
      clears.forEach((b) => { b.hidden = !any; });
      refresh();
      // for the motion layer (cards shown by a filter appear at rest) and the inventory count. The count travels with the
      // event: under a view transition the cards change after this line, so counting them here would read the old floor.
      document.dispatchEvent(new CustomEvent('floor:filter', { detail: { hits: any ? hits.length : cars.length } }));
    };
    cars.forEach((c) => { c.dataset.n0 = c.dataset.n; });
    Object.entries(fields).forEach(([k, f]) => f.input.addEventListener('input', () => {
      if (k === 'make' && fields.model) {                             // a new make clears a model of another make
        const m = fields.model.opts.find((o) => o.getAttribute('aria-selected') === 'true');
        if (m && m.dataset.make && m.dataset.make !== f.input.value) fields.model.set('');
      }
      if (k === 'model' && fields.make && f.input.value) {            // a model sets its make
        const o = f.opts.find((x) => x.dataset.value === f.input.value);
        if (o && o.dataset.make) fields.make.set(o.dataset.make);
      }
      apply(true);
    }));
    const clearAll = (focus) => {
      Object.values(fields).forEach((f) => f.set(''));
      if (kwIn) kwIn.value = '';
      if (savedBtn) savedBtn.setAttribute('aria-pressed', 'false');
      apply(true);
      if (focus) fields.make.btn.focus();
    };
    clears.forEach((b) => b.addEventListener('click', () => clearAll(true)));
    if (kwIn) {                                                       // typing filters after a short pause (one transition, not one per key)
      let kt;
      kwIn.addEventListener('input', () => { clearTimeout(kt); kt = setTimeout(() => apply(true), 220); });
    }
    if (savedBtn) {
      paintSaved();
      savedBtn.addEventListener('click', () => { savedBtn.setAttribute('aria-pressed', String(!savedOn())); apply(true); });
      window.addEventListener('storage', (e) => {                     // saved or removed on a car page in another tab
        if (e.key !== 'emc-saved') return;
        const was = savedOn();
        paintSaved();
        if (was) apply(false);
      });
    }
    const chipBtn = $('.search__chip', search);
    if (chipBtn) chipBtn.addEventListener('click', () => { fields.body.set(''); apply(true); fields.make.btn.focus(); });
    search.addEventListener('submit', (e) => { e.preventDefault(); if (!srp) location.href = go.href; });
    // v4 · the inventory page's sort: reorders the floor's running order, then the filter runs again
    const sortBox = boxes.find((b) => b.key === 'sort');
    if (sortBox) {
      const list = $('#cars');
      const by = {
        '': (a, b) => order0.indexOf(a) - order0.indexOf(b),
        'price-asc': (a, b) => a.dataset.price - b.dataset.price,
        'price-desc': (a, b) => b.dataset.price - a.dataset.price,
        'year-desc': (a, b) => b.dataset.year - a.dataset.year || b.dataset.price - a.dataset.price,
        'miles-asc': (a, b) => a.dataset.miles - b.dataset.miles,
      };
      const order0 = order.slice();
      sortBox.input.addEventListener('input', () => {
        order.sort(by[sortBox.input.value] || by['']);
        order.forEach((c, i) => { list.appendChild(c); c.dataset.n0 = String(i + 1); });
        apply(true);
      });
    }
    // Shop by: a body tile or a marque sets the bar (alone) and returns to the cards
    $$('[data-set-body], [data-set-make]').forEach((a) => a.addEventListener('click', (e) => {
      e.preventDefault();
      Object.values(fields).forEach((f) => f.set(''));
      if (a.dataset.setBody) fields.body.set(a.dataset.setBody);
      if (a.dataset.setMake) fields.make.set(a.dataset.setMake);
      apply(false);                                                   // the cards are off screen: no transition
      search.scrollIntoView({ behavior: still.matches ? 'auto' : 'smooth', block: 'start' });
      (a.dataset.setBody ? fields.body : fields.make).btn.focus({ preventScroll: true });
    }));
    // v4 · the inventory page opens with the homepage bar's choices (the same query the button builds)
    if (srp && location.search) {
      const got = new Set(decodeURIComponent(location.search.slice(1)).split('&'));
      Object.values(fields).forEach((f) => {
        const o = f.opts.find((x) => x.dataset.q && got.has(decodeURIComponent(x.dataset.q)));
        if (o) f.set(o.dataset.value);
      });
      const kw = new URLSearchParams(location.search).get('searchstring');
      if (kw && kwIn) kwIn.value = kw;
      if (savedBtn && got.has('saved') && saved.length) savedBtn.setAttribute('aria-pressed', 'true');   // from a car page's "Saved cars"
      apply(false);
    }
    refresh();
  }

  /* ---------- the visual break: the video loads only as the section approaches, plays only while it is on screen,
     never autoplays under reduced motion, and has a pause / play control (WCAG 2.2.2). Without this script the poster
     still, the text and both actions are all there. */
  const vb = $('.vb__stage');
  if (vb) {
    const video = $('.vb__video', vb);
    const toggle = $('.vb__toggle', vb);
    const label = $('.sr', toggle);
    const tall = matchMedia('(orientation: portrait) and (max-width: 767px)');   // tablets use the wide loop (sign + car face)
    let loaded = false;
    let userPaused = still.matches;            // reduced motion: start paused, the visitor may choose to play
    let visible = false;
    const setUi = () => {
      const paused = video.paused;
      toggle.toggleAttribute('data-paused', paused);           // icon state only; the label carries the meaning
      label.textContent = paused ? 'Play background video' : 'Pause background video';
    };
    const load = () => {
      if (loaded) return;
      loaded = true;
      const k = tall.matches ? 'tall' : 'wide';
      [['webm', 'video/webm'], ['mp4', 'video/mp4']].forEach(([ext, type]) => {
        const s = document.createElement('source');
        s.src = video.dataset[`${k}${ext[0].toUpperCase()}${ext.slice(1)}`];
        s.type = type;
        video.appendChild(s);
      });
      video.load();
      toggle.hidden = false;
    };
    const sync = () => {
      if (visible && !userPaused) {
        const p = video.play();
        if (p) p.then(() => { video.classList.add('is-on'); setUi(); }).catch(() => setUi());
      } else {
        video.pause();
        setUi();
      }
    };
    video.addEventListener('playing', () => video.classList.add('is-on'));
    new IntersectionObserver((en) => {
      en.forEach((e) => {
        if (e.isIntersecting && !still.matches) load();     // reduced motion: nothing downloads unless asked to play
      });
    }, { rootMargin: '600px 0px' }).observe(vb);
    // "visible" means on screen and not yet covered by the sheet that slides over it
    const sheet = $('.rev');
    let inView = false;
    const check = () => {
      const v = inView && sheet.getBoundingClientRect().top > innerHeight * 0.1;
      if (v !== visible) { visible = v; if (loaded) sync(); }
    };
    new IntersectionObserver((en) => { en.forEach((e) => { inView = e.isIntersecting; check(); }); }, { threshold: 0.15 }).observe(vb);
    let vt = false;
    addEventListener('scroll', () => { if (!vt) { vt = true; requestAnimationFrame(() => { vt = false; check(); }); } }, { passive: true });
    video.addEventListener('loadeddata', sync, { once: true });
    toggle.addEventListener('click', () => {
      load();
      userPaused = !video.paused;
      if (userPaused) { video.pause(); setUi(); } else { visible = true; sync(); }
    });
    if (still.matches) toggle.hidden = false;
    setUi();
  }

  /* ---------- the map band: OSM embed lazy-loaded over the static poster at the same zoom; a shield keeps wheel and
     touch scrolling the page until the visitor clicks, taps or uses two fingers; leaving the map re-arms the shield. */
  const map = $('[data-map]');
  if (map) {
    const view = $('.map__view', map);
    const frame = $('.map__frame', map);
    const shield = $('.map__shield', map);
    const lat = Number(map.dataset.lat);
    const lon = Number(map.dataset.lon);
    const z = Number(map.dataset.z);
    const src = () => {
      // bounds 90% of the frame at zoom z, so the embed fits them at exactly z: the same scale as the poster
      const deg = 360 / (256 * 2 ** z);
      const w = frame.offsetWidth * deg * 0.9;
      const h = frame.offsetHeight * deg * Math.cos((lat * Math.PI) / 180) * 0.9;
      const b = [lon - w / 2, lat - h / 2, lon + w / 2, lat + h / 2].map((v) => v.toFixed(5)).join('%2C');
      return `https://www.openstreetmap.org/export/embed.html?bbox=${b}&layer=mapnik&marker=${lat}%2C${lon}`;
    };
    const io = new IntersectionObserver((en) => {
      en.forEach((e) => {
        if (e.isIntersecting && !frame.src) {
          frame.hidden = false;
          frame.addEventListener('load', () => { frame.classList.add('is-in'); map.classList.add('is-live'); }, { once: true });
          frame.src = src();
        }
        if (!e.isIntersecting) map.removeAttribute('data-active');
      });
    }, { rootMargin: '400px 0px' });
    io.observe(view);
    const on = () => { map.setAttribute('data-active', ''); map.setAttribute('data-explored', ''); };
    shield.addEventListener('click', on);
    shield.addEventListener('touchstart', (e) => { if (e.touches.length > 1) on(); }, { passive: true });
    view.addEventListener('pointerleave', (e) => { if (e.pointerType === 'mouse') map.removeAttribute('data-active'); });
    document.addEventListener('pointerdown', (e) => { if (!view.contains(e.target)) map.removeAttribute('data-active'); });
  }

  /* ---------- sell form: validate in place; input survives a failure; states idle / submitting / sent / failed */
  const form = $('#offer');
  if (!form) return;                                              // pages without the sell form (the inventory page)
  const live = $('#offerLive');
  const fail = $('#offerFail');
  const sent = $('#offerSent');
  const go = $('.offer__go', form);
  const fields = $$('.fld', form).map((f) => {
    const box = boxes.find((b) => f.contains(b.btn));
    const input = box ? box.input : $('.fld__i', f);
    return { input, ctrl: box ? box.btn : input, err: $('.fld__e', f) };
  });
  const check = (fd) => {
    const v = fd.input.value.trim();
    const p = fd.input.getAttribute('pattern');
    const ok = v !== '' && (!p || new RegExp(`^(?:${p})$`).test(v));
    fd.ctrl.setAttribute('aria-invalid', String(!ok));
    fd.err.hidden = ok;
    return ok;
  };
  fields.forEach((fd) => fd.input.addEventListener('input', () => { if (fd.ctrl.getAttribute('aria-invalid') === 'true') check(fd); }));
  const setState = (s) => { form.dataset.state = s; go.setAttribute('aria-busy', String(s === 'submitting')); };
  addEventListener('pageshow', () => setState('idle'));
  form.addEventListener('submit', async (e) => {
    const bad = fields.filter((fd) => !check(fd));
    if (bad.length) {
      e.preventDefault();
      bad[0].ctrl.focus();
      live.textContent = `${bad.length} field${bad.length > 1 ? 's' : ''} to check.`;
      return;
    }
    const endpoint = form.dataset.endpoint;
    if (!endpoint) { setState('submitting'); return; }      // no lead endpoint wired yet: hand off to the dealer's sell page
    e.preventDefault();
    if (form.dataset.state === 'submitting') return;
    setState('submitting');
    fail.hidden = true;
    live.textContent = 'Sending.';
    const ctl = new AbortController();
    const t = setTimeout(() => ctl.abort(), 12000);
    try {
      const r = await fetch(endpoint, { method: 'POST', body: new FormData(form), signal: ctl.signal, headers: { Accept: 'application/json' } });
      if (!r.ok) throw new Error(String(r.status));
      const d = new FormData(form);
      $('[data-sent-car]', sent).textContent = `${d.get('year')} ${d.get('make')} ${d.get('model')}`.trim();
      $('[data-sent-next]', sent).href = `${form.action}?${new URLSearchParams(d)}`;
      form.hidden = true;
      sent.hidden = false;
      sent.focus();
      setState('sent');
    } catch (err) {
      setState('failed');
      fail.hidden = false;
      fail.focus();
      live.textContent = 'That didn’t go through. Your details are still in the form.';
    } finally {
      clearTimeout(t);
    }
  });
})();
