/* EMC v2 — header state, mobile menu, featured stepper, inventory rail + filters, body types, sell form.
   Vanilla, no dependencies. Every block works or degrades to readable content without this file. */
(() => {
  'use strict';
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const still = matchMedia('(prefers-reduced-motion: reduce)');
  const wait = (ms) => new Promise((r) => setTimeout(r, still.matches ? 0 : ms));

  /* ---------- header: transparent over the hero; fades to solid black once ~60% of the hero has scrolled */
  const hdr = $('#hdr');
  const hero = $('.hero');
  let ticking = false;
  const setHdr = () => {
    ticking = false;
    const s = scrollY > (hero ? hero.offsetHeight * 0.6 : 0) ? 'solid' : 'top';
    if (hdr.dataset.s !== s) hdr.dataset.s = s;
  };
  addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(setHdr); } }, { passive: true });
  addEventListener('resize', setHdr);
  setHdr();

  /* ---------- mobile menu */
  const burger = $('.burger');
  const sheet = $('#sheet');
  const openSheet = (open) => {
    sheet.hidden = !open;
    burger.setAttribute('aria-expanded', String(open));
    document.body.style.overflow = open ? 'hidden' : '';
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

  /* ---------- swap on one base: the outgoing state leaves before the incoming one arrives */
  /* Every item loses is-on first; the incoming one gets it only if no newer swap started during the wait,
     so rapid clicks can never leave two items on. */
  const tokens = new WeakMap();
  const swap = async (items, next) => {
    const t = (tokens.get(items) || 0) + 1;
    tokens.set(items, t);
    const on = items.filter((el) => el.classList.contains('is-on'));
    if (on.length === 1 && on[0] === next) return;
    items.forEach((el) => el.classList.toggle('is-on', false));
    await wait(160);
    if (tokens.get(items) === t) next.classList.add('is-on');
  };

  /* ---------- featured stepper */
  const slides = $$('.slide');
  const circles = $$('.feat__circle img');
  const live = $('#featLive');
  let at = 0;
  $$('[data-step]').forEach((b) => b.addEventListener('click', () => {
    at = (at + Number(b.dataset.step) + slides.length) % slides.length;
    swap(slides, slides[at]);
    swap(circles, circles[at]);
    live.textContent = `Car ${at + 1} of ${slides.length}: ${$('.slide__t', slides[at]).textContent}`;
  }));

  /* ---------- inventory rail: filters, arrows, position */
  const rail = $('#cards');
  const cars = $$('.cc:not(.cc--all)', rail);
  const pos = $('#invPos');
  const invLive = $('#invLive');
  const backB = $('[data-scroll="-1"]');
  const fwdB = $('[data-scroll="1"]');
  const step = () => { const c = $('.cc:not([hidden])', rail); return c ? c.offsetWidth + parseFloat(getComputedStyle(rail).columnGap || 20) : 300; };
  const shown = () => cars.filter((c) => !c.hidden);
  const updPos = () => {
    const list = shown();
    const r = rail.getBoundingClientRect();
    const vis = list.filter((c) => { const b = c.getBoundingClientRect(); return Math.min(b.right, r.right) - Math.max(b.left, r.left) >= b.width * .6; });
    const first = vis.length ? list.indexOf(vis[0]) + 1 : 1;
    const last = vis.length ? list.indexOf(vis[vis.length - 1]) + 1 : Math.min(list.length, 1);
    pos.textContent = vis.length ? `${first}–${last} of ${list.length} cars` : `${list.length} cars`;
    backB.setAttribute('aria-disabled', String(rail.scrollLeft <= 2));
    fwdB.setAttribute('aria-disabled', String(rail.scrollLeft + rail.clientWidth >= rail.scrollWidth - 2));
  };
  let pt = false;
  rail.addEventListener('scroll', () => { if (!pt) { pt = true; requestAnimationFrame(() => { pt = false; updPos(); }); } }, { passive: true });
  addEventListener('resize', updPos);
  [backB, fwdB].forEach((b) => b.addEventListener('click', () => {
    const n = Math.max(1, Math.floor(rail.clientWidth / step()) - 1);
    rail.scrollBy({ left: Number(b.dataset.scroll) * n * step(), behavior: still.matches ? 'auto' : 'smooth' });
  }));

  const fbtn = $$('.chip--f');
  const names = { all: 'cars', suv: 'SUVs', sedan: 'sedans', sport: 'sports cars and convertibles' };
  const setFilter = (k) => {
    fbtn.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.body === k)));
    cars.forEach((c) => { c.hidden = k !== 'all' && c.dataset.body !== k; });
    const n = shown().length;
    rail.scrollLeft = 0;
    updPos();
    invLive.textContent = `Showing ${n} ${names[k]}`;
  };
  fbtn.forEach((b) => b.addEventListener('click', () => setFilter(b.dataset.body)));
  updPos();

  /* ---------- section 2: the rail's dots choose the body type; the image and the chip follow */
  const railB = $$('.rail__b');
  const typeImgs = $$('.about__media img');
  const go = $('#typesGo');
  const typesLive = $('#typesLive');
  railB.forEach((w) => w.addEventListener('click', () => {
    railB.forEach((x) => x.setAttribute('aria-pressed', String(x === w)));
    swap(typeImgs, typeImgs.find((i) => i.dataset.body === w.dataset.body));
    go.dataset.body = w.dataset.body;
    go.textContent = `View the ${w.dataset.n} ${w.dataset.label}`;
    typesLive.textContent = `${w.dataset.label}: ${w.dataset.n} cars`;
  }));
  go.addEventListener('click', () => setFilter(go.dataset.body));

  /* ---------- sell form: validate in place, input survives, then hand off to the dealer's own form */
  const form = $('#offer');
  const offerLive = $('#offerLive');
  const check = (inp) => {
    const v = inp.value.trim();
    const ok = v !== '' && (!inp.pattern || new RegExp(`^(?:${inp.pattern})$`).test(v));
    inp.setAttribute('aria-invalid', String(!ok));
    $(`#${inp.getAttribute('aria-describedby')}`).hidden = ok;
    return ok;
  };
  $$('input', form).forEach((inp) => inp.addEventListener('input', () => { if (inp.getAttribute('aria-invalid') === 'true') check(inp); }));
  form.addEventListener('submit', (e) => {
    const bad = $$('input', form).filter((i) => !check(i));
    if (bad.length) {
      e.preventDefault();
      bad[0].focus();
      offerLive.textContent = `${bad.length} field${bad.length > 1 ? 's' : ''} to check.`;
    }
  });
})();
