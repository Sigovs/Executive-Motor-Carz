/* EMC homepage v3 · the Instagram rail (round L).
   - Nothing video-related loads on first paint: sources are attached only when the section comes within 600px.
   - A reel plays only while at least half of it is on screen; off screen it pauses.
   - Reduced motion, or autoplay blocked by the browser: nothing plays by itself. Then (and only then) .ig.no-auto shows a
     light play glyph on each paused reel; the tiles carry no other control.
   - One control in the head pauses or plays all reels (WCAG 2.2.2); a reel the visitor paused stays paused.
   - The rail scrolls by wheel (shift), touch, drag (mouse), arrow keys when focused, and the prev / next buttons.
   - Phones (coarse pointer, narrow): only the reel nearest the centre plays, to keep frames smooth.
   Scripts off: each tile is its poster image and a link to the post; the buttons stay hidden. */
(() => {
  const sec = document.querySelector('.ig');
  if (!sec) return;
  const rail = sec.querySelector('.ig__rail');
  const tiles = [...sec.querySelectorAll('.ig__tile--v')];
  const toggle = sec.querySelector('.ig__toggle');
  const prev = sec.querySelector('.ig__prev');
  const next = sec.querySelector('.ig__next');
  const still = matchMedia('(prefers-reduced-motion: reduce)');
  const phone = matchMedia('(max-width: 767px) and (pointer: coarse)');
  let loaded = false;
  let allPaused = still.matches;            // the head control's state
  const vis = new Map();                    // tile -> visible ratio

  const reels = tiles.map((t) => ({ t, v: t.querySelector('.ig__v'), b: t.querySelector('.ig__play'), user: null }));

  const load = () => {
    if (loaded) return;
    loaded = true;
    reels.forEach(({ v }) => {
      [['webm', 'video/webm'], ['mp4', 'video/mp4']].forEach(([k, type]) => {
        if (!v.dataset[k]) return;
        const s = document.createElement('source');
        s.src = v.dataset[k];
        s.type = type;
        v.appendChild(s);
      });
      v.addEventListener('playing', () => v.classList.add('is-on'));
    });
  };

  const label = (r) => { r.t.classList.toggle('is-playing', !r.v.paused); };
  const noAuto = (on) => sec.classList.toggle('no-auto', on);
  noAuto(still.matches);
  const setHead = () => {
    toggle.toggleAttribute('data-paused', allPaused);
    toggle.querySelector('.sr').textContent = allPaused ? 'Play the reels' : 'Pause the reels';
  };

  // which reels may play now: on screen, not paused by the visitor, not globally paused, and on phones only the centred one
  const sync = () => {
    let centred = null;
    if (phone.matches) {
      const mid = rail.getBoundingClientRect().left + rail.clientWidth / 2;
      let best = Infinity;
      reels.forEach((r) => {
        const b = r.t.getBoundingClientRect();
        const d = Math.abs(b.left + b.width / 2 - mid);
        if ((vis.get(r.t) || 0) > 0 && d < best) { best = d; centred = r; }
      });
    }
    // motion.js keeps .m-c on the rail until its rise has finished (then fires m:revealed): no autoplay under the fade
    const held = rail.classList.contains('m-c');
    reels.forEach((r) => {
      const onScreen = (vis.get(r.t) || 0) >= 0.5;
      const want = r.user === true || (r.user !== false && !allPaused && !held && onScreen && (!phone.matches || r === centred));
      if (want && onScreen && loaded) {
        const p = r.v.play();
        if (p) p.then(() => label(r)).catch((err) => { if (err && err.name === 'NotAllowedError') noAuto(true); label(r); });
      } else if (!r.v.paused) {
        r.v.pause();
      }
      label(r);
    });
  };

  // load as the section approaches
  new IntersectionObserver((en) => {
    if (en.some((e) => e.isIntersecting)) { load(); sync(); }
  }, { rootMargin: '600px 0px' }).observe(sec);
  // per-tile visibility (in the page and inside the rail)
  const io = new IntersectionObserver((en) => {
    en.forEach((e) => vis.set(e.target, e.intersectionRatio));
    sync();
  }, { threshold: [0, 0.5, 1] });
  reels.forEach((r) => io.observe(r.t));
  let rt = 0;
  rail.addEventListener('scroll', () => { cancelAnimationFrame(rt); rt = requestAnimationFrame(sync); }, { passive: true });
  rail.addEventListener('m:revealed', sync);

  // controls: the play glyph (shown only in the no-autoplay state) starts that reel; the head toggle stops or starts all
  reels.forEach((r) => {
    r.b.hidden = false;
    r.b.addEventListener('click', () => {
      load();
      r.user = true;
      r.v.play().then(() => label(r)).catch(() => label(r));
    });
    r.v.addEventListener('pause', () => label(r));
    r.v.addEventListener('play', () => label(r));
  });
  toggle.hidden = false;
  toggle.addEventListener('click', () => {
    allPaused = !allPaused;
    reels.forEach((r) => { r.user = null; });
    setHead();
    sync();
  });
  setHead();

  // the rail: one tile per step
  const step = () => {
    const a = sec.querySelector('.ig__tile');
    const gap = parseFloat(getComputedStyle(sec.querySelector('.ig__list')).columnGap) || 0;
    return a.getBoundingClientRect().width + gap;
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

  // drag with a mouse; a drag never counts as a click on the tile under it
  let down = null;
  let moved = false;
  rail.addEventListener('pointerdown', (e) => {
    if (e.pointerType !== 'mouse' || e.button !== 0 || e.target.closest('button')) return;
    down = { x: e.clientX, s: rail.scrollLeft };
    moved = false;
  });
  addEventListener('pointermove', (e) => {
    if (!down) return;
    const dx = e.clientX - down.x;
    if (Math.abs(dx) > 5) { moved = true; rail.classList.add('is-drag'); }
    if (moved) rail.scrollLeft = down.s - dx;
  });
  addEventListener('pointerup', () => {
    if (!down) return;
    down = null;
    rail.classList.remove('is-drag');
  });
  rail.addEventListener('click', (e) => { if (moved) { e.preventDefault(); e.stopPropagation(); moved = false; } }, true);
  rail.addEventListener('dragstart', (e) => e.preventDefault());

  still.addEventListener('change', () => { noAuto(still.matches); if (still.matches) { allPaused = true; setHead(); sync(); } });
})();
