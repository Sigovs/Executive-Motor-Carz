/* EMC homepage v3 · the reviews rail (round S). The rail scrolls natively (scroll-snap) with or without this script;
   this adds the prev / next buttons in the head row, arrow keys while the rail has focus, and mouse drag (a drag never
   counts as a click). It never moves by itself. */
(() => {
  const rail = document.querySelector('.rev__rail');
  if (!rail) return;
  const prev = document.querySelector('.rev__prev');
  const next = document.querySelector('.rev__next');
  const still = matchMedia('(prefers-reduced-motion: reduce)');
  const step = () => {
    const c = rail.querySelector('.rev__card');
    const gap = parseFloat(getComputedStyle(rail.querySelector('.rev__cards')).columnGap) || 0;
    return c.getBoundingClientRect().width + gap;
  };
  const go = (dir) => rail.scrollBy({ left: dir * step(), behavior: still.matches ? 'auto' : 'smooth' });
  const ends = () => {
    prev.disabled = rail.scrollLeft <= 2;
    next.disabled = rail.scrollLeft + rail.clientWidth >= rail.scrollWidth - 2;
  };
  [prev, next].forEach((b) => { b.hidden = false; });
  prev.addEventListener('click', () => go(-1));
  next.addEventListener('click', () => go(1));
  rail.addEventListener('scroll', ends, { passive: true });
  addEventListener('resize', ends);
  ends();
  rail.addEventListener('keydown', (e) => {
    if (e.target !== rail) return;
    if (e.key === 'ArrowRight') { e.preventDefault(); go(1); }
    else if (e.key === 'ArrowLeft') { e.preventDefault(); go(-1); }
  });
  let down = null, moved = false;
  rail.addEventListener('pointerdown', (e) => {
    if (e.pointerType !== 'mouse' || e.button !== 0) return;
    down = { x: e.clientX, s: rail.scrollLeft }; moved = false;
  });
  addEventListener('pointermove', (e) => {
    if (!down) return;
    const dx = e.clientX - down.x;
    if (Math.abs(dx) > 5) { moved = true; rail.classList.add('is-drag'); }
    if (moved) rail.scrollLeft = down.s - dx;
  });
  addEventListener('pointerup', () => { if (!down) return; down = null; rail.classList.remove('is-drag'); });
  rail.addEventListener('click', (e) => { if (moved) { e.preventDefault(); e.stopPropagation(); moved = false; } }, true);
  rail.addEventListener('dragstart', (e) => e.preventDefault());
})();
