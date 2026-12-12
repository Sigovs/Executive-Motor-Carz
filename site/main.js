/* Executive Motor Carz — homepage behaviour. Everything works without it: all cars are in the markup. */
(() => {
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;

  // Header: transparent over the hero, solid once the page moves.
  const hdr = document.getElementById('hdr');
  const setHdr = () => hdr.classList.toggle('is-solid', window.scrollY > 60);
  setHdr();
  addEventListener('scroll', setHdr, { passive: true });

  // Mobile sheet: a modal. While open, the page behind is inert and Tab cycles inside the sheet.
  const sheet = document.getElementById('sheet');
  const burger = document.querySelector('.burger');
  const closeBtn = sheet.querySelector('.sheet__close');
  const behind = [document.getElementById('main'), document.querySelector('.ftr'), document.querySelector('.skip')];
  const openSheet = (open) => {
    sheet.classList.toggle('is-open', open);
    burger.setAttribute('aria-expanded', String(open));
    document.documentElement.style.overflow = open ? 'hidden' : '';
    behind.forEach((el) => { if (el) el.inert = open; });
    hdr.inert = open;
    (open ? closeBtn : burger).focus();
  };
  burger.addEventListener('click', () => openSheet(true));
  closeBtn.addEventListener('click', () => openSheet(false));
  sheet.addEventListener('click', (e) => { if (e.target.closest('nav a')) openSheet(false); });
  addEventListener('keydown', (e) => {
    if (!sheet.classList.contains('is-open')) return;
    if (e.key === 'Escape') { openSheet(false); return; }
    if (e.key !== 'Tab') return;
    const f = [...sheet.querySelectorAll('a[href], button')].filter((el) => el.offsetParent);
    const first = f[0], last = f[f.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  });

  // ---------- Inventory: body-type filter (the strip), sort, grid/list ----------
  const list = document.getElementById('invList');
  const tools = document.getElementById('invTools');
  const strip = document.getElementById('bodies');
  const stat = document.getElementById('invStat');
  const count = document.getElementById('invCount');
  const reset = document.getElementById('invReset');
  const showing = document.getElementById('invShowing');
  const cars = [...list.querySelectorAll('.car')];
  const end = list.querySelector('.inv__end');   // optional: the hand-off cell
  const bts = [...strip.querySelectorAll('.bt')];
  const btName = (b) => b.querySelector('.bt__t').textContent.trim();
  const views = [...tools.querySelectorAll('[data-view]')];
  const sortBtn = document.getElementById('sortBtn');
  const sortList = document.getElementById('sortList');
  const sortVal = document.getElementById('sortVal');
  const opts = [...sortList.querySelectorAll('[role="option"]')];
  const state = { body: 'all', sort: 'price-d', view: 'grid' };
  // Filter, sort and view changes re-park the floor through motion.js; without it (or under reduced motion) they apply at once.
  const items = () => [...cars, end];
  const park = (mutate, whole) => (window.EMCMotion ? window.EMCMotion.layout(list, items(), mutate, whole) : mutate(true));
  tools.hidden = false;
  strip.hidden = false;   // the strip is a filter: without JS it would be a dead control, so it ships hidden

  // The hand-off tile (a photo tile the size of a card) takes an open slot in the last row, so no car is left alone
  // there. When the last row is already full it would itself stand alone, so it steps aside and the plain link under
  // the grid shows instead. In list view it is a link row at the end of the list.
  const more = document.getElementById('invMore');
  const fitEnd = () => {
    if (!end) return;
    const cols = state.view === 'list' ? 1 : getComputedStyle(list).gridTemplateColumns.split(' ').length;
    const shown = cars.filter((c) => !c.hidden).length;
    const left = shown % cols;
    const tile = state.view === 'list' || left !== 0;
    end.hidden = !tile;
    if (more) more.hidden = tile;
    // it spans whatever the last row leaves open, so the row always ends flush
    const span = state.view === 'list' || !left ? 1 : cols - left;
    end.style.setProperty('--span', span);
    end.classList.toggle('is-wide', span > 1);
  };

  const SORTS = {
    'price-d': (a, b) => b.dataset.price - a.dataset.price,
    'price-a': (a, b) => a.dataset.price - b.dataset.price,
    'miles-a': (a, b) => a.dataset.miles - b.dataset.miles,
    'year-d': (a, b) => b.dataset.year - a.dataset.year || b.dataset.price - a.dataset.price,
  };
  const render = (announce) => {
    cars.forEach((c) => { c.hidden = state.body !== 'all' && c.dataset.body !== state.body; });
    [...cars].sort(SORTS[state.sort]).forEach((c) => list.insertBefore(c, end || null));
    list.dataset.view = state.view;
    fitEnd();
    const n = cars.filter((c) => !c.hidden).length;
    const pick = bts.find((b) => b.dataset.body === state.body);
    const label = pick ? btName(pick) : 'All cars';
    count.textContent = pick ? `${n} of ${cars.length} cars` : `${cars.length} cars`;
    reset.hidden = !pick;
    showing.textContent = `${label} · ${n}`;
    strip.classList.toggle('has-pick', !!pick);
    if (announce) stat.textContent = `Showing ${n} of ${cars.length} cars, ${pick ? label : 'all body types'}, ${sortVal.textContent.toLowerCase()}, ${state.view} view.`;
  };

  // A body-type card filters the grid below it; pressing it again (or "Show all") clears the filter.
  const setBody = (k) => {
    state.body = k;
    bts.forEach((x) => x.setAttribute('aria-pressed', String(x.dataset.body === k)));
    park((first) => render(first));
  };
  bts.forEach((b) => b.addEventListener('click', () => {
    setBody(state.body === b.dataset.body ? 'all' : b.dataset.body);
    if (state.body !== 'all') {
      const top = tools.getBoundingClientRect().top;
      if (top > innerHeight * .8 || top < 0) tools.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' });
    }
  }));
  reset.addEventListener('click', () => { setBody('all'); strip.querySelector('.bt').focus(); });
  const setView = (v, announce) => {
    state.view = v;
    views.forEach((x) => x.setAttribute('aria-pressed', String(x.dataset.view === v)));
    if (announce) park((first) => render(first), true); else render(false);
  };
  views.forEach((b) => b.addEventListener('click', () => { if (state.view !== b.dataset.view) setView(b.dataset.view, true); }));
  addEventListener('resize', fitEnd);

  // Sort: a custom listbox (no native <select>, whose OS list ignores the page's tokens).
  let active = 0;
  const setActive = (i) => {
    active = (i + opts.length) % opts.length;
    opts.forEach((o, k) => o.classList.toggle('is-active', k === active));
    sortList.setAttribute('aria-activedescendant', opts[active].id);
  };
  const openSort = () => {
    sortList.hidden = false;
    sortBtn.setAttribute('aria-expanded', 'true');
    setActive(opts.findIndex((o) => o.getAttribute('aria-selected') === 'true'));
    sortList.focus();
  };
  const closeSort = (refocus) => {
    if (sortList.hidden) return;
    sortList.hidden = true;
    sortBtn.setAttribute('aria-expanded', 'false');
    if (refocus) sortBtn.focus();
  };
  const choose = (i) => {
    const o = opts[i];
    opts.forEach((x) => x.setAttribute('aria-selected', String(x === o)));
    state.sort = o.dataset.sort;
    sortVal.textContent = o.textContent.trim();
    closeSort(true);
    park((first) => render(first));
  };
  sortBtn.addEventListener('click', () => (sortList.hidden ? openSort() : closeSort(false)));
  sortBtn.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); openSort(); }
  });
  sortList.addEventListener('keydown', (e) => {
    const k = e.key;
    if (k === 'ArrowDown') setActive(active + 1);
    else if (k === 'ArrowUp') setActive(active - 1);
    else if (k === 'Home') setActive(0);
    else if (k === 'End') setActive(opts.length - 1);
    else if (k === 'Enter' || k === ' ') choose(active);
    else if (k === 'Escape') closeSort(true);
    else if (k === 'Tab') { closeSort(false); return; }
    else return;
    e.preventDefault();
  });
  opts.forEach((o, i) => {
    o.addEventListener('click', () => choose(i));
    o.addEventListener('mousemove', () => { if (active !== i) setActive(i); });
  });
  document.addEventListener('pointerdown', (e) => { if (!e.target.closest('#sort')) closeSort(false); });
  sortList.addEventListener('focusout', (e) => { if (!e.relatedTarget || !e.relatedTarget.closest('#sort')) closeSort(false); });

  // Card photos: native scroll-snap does the swipe; arrows step it (wrapping), dots follow it. The arrow buttons are
  // for the pointer; keyboard users step the photos with ← / → on the card's link, so each card is one tab stop.
  list.addEventListener('keydown', (e) => {
    if ((e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') || !e.target.classList.contains('car__a')) return;
    const nav = e.target.closest('.car').querySelector(e.key === 'ArrowLeft' ? '.car__nav--prev' : '.car__nav--next');
    if (nav) { e.preventDefault(); nav.click(); }
  });
  list.querySelectorAll('.car__media').forEach((m) => {
    const track = m.querySelector('.car__track');
    const dots = [...m.querySelectorAll('.car__dots i')];
    if (dots.length < 2) return;
    const at = () => Math.round(track.scrollLeft / (track.clientWidth || 1));
    const mark = () => { const i = at(); dots.forEach((d, k) => d.classList.toggle('is-on', k === i)); };
    const go = (step) => {
      const i = (at() + step + dots.length) % dots.length;
      track.scrollTo({ left: i * track.clientWidth, behavior: reduce ? 'auto' : 'smooth' });
    };
    m.querySelector('.car__nav--prev').addEventListener('click', () => go(-1));
    m.querySelector('.car__nav--next').addEventListener('click', () => go(1));
    track.addEventListener('scroll', () => requestAnimationFrame(mark), { passive: true });
    mark();
  });

  // Phones open on the compact list: 25 full cards would be a 10,000px column.
  setView(matchMedia('(max-width: 599px)').matches ? 'list' : 'grid', false);

  // The room's settle lives in motion.js ([data-settle]): scroll-driven CSS, with a JS fallback.

  // ---------- Offer form: validate on submit, then live once a field has been touched ----------
  const form = document.getElementById('offer');
  const check = (input) => {
    const ok = input.checkValidity();
    input.setAttribute('aria-invalid', String(!ok));
    document.getElementById(input.getAttribute('aria-describedby')).hidden = ok;
    return ok;
  };
  form.addEventListener('submit', (e) => {
    const bad = [...form.querySelectorAll('input')].filter((i) => !check(i));
    if (bad.length) { e.preventDefault(); bad[0].focus(); }
  });
  form.querySelectorAll('input').forEach((i) => i.addEventListener('input', () => { if (i.hasAttribute('aria-invalid')) check(i); }));
})();
