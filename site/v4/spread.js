/* EMC homepage v3 · the featured spread: the strip of photos swaps the large one.
   Click, tap, Enter or Space on a photo shows it; Left / Right (and Home / End) move along the strip (one tab stop,
   roving focus). The change is a crossfade on the motion scale (--m-dur-fade, --m-ease-fade); the new photo is shown
   only once it has decoded, so the stage never flashes empty. Reduced motion: the swap is instant (styles.css).
   Round W: previous / next buttons on the photo and a horizontal swipe step through the same frames (wrapping at the
   ends); the strip follows, and a polite live region says "Photo n of 6". Scripts off: the strip and the arrows are
   hidden and the first photo stands alone. Nothing here runs on its own: no autoplay. */
(() => {
  const root = document.querySelector('[data-feat]');
  if (!root) return;
  const frames = [...root.querySelectorAll('.feat__f')];
  const thumbs = [...root.querySelectorAll('.feat__t')];
  if (frames.length < 2 || frames.length !== thumbs.length) return;
  let cur = 0;
  let ticket = 0;
  const live = root.querySelector('[data-feat-live]');
  const said = (i) => { if (live) live.textContent = thumbs[i].querySelector('.sr').textContent; };

  const load = (img) => {
    if (img.dataset.srcset) { img.srcset = img.dataset.srcset; delete img.dataset.srcset; }
    return img.decode ? img.decode().catch(() => {}) : Promise.resolve();
  };

  const show = (i) => {
    if (i === cur) return;
    const t = ++ticket;
    thumbs.forEach((b, j) => { b.setAttribute('aria-pressed', String(j === i)); b.tabIndex = j === i ? 0 : -1; });
    const next = frames[i];
    const prev = frames[cur];
    cur = i;
    load(next).then(() => {
      if (t !== ticket) return;                    // a later choice won; it will run its own fade
      frames.forEach((f) => { f.classList.remove('is-top'); });
      prev.classList.add('is-under');
      next.classList.add('is-top', 'is-on');
      next.removeAttribute('aria-hidden');
      frames.forEach((f) => { if (f !== next && f !== prev) { f.classList.remove('is-on', 'is-under'); f.setAttribute('aria-hidden', 'true'); } });
      const done = () => {
        if (t !== ticket) return;
        prev.classList.remove('is-on', 'is-under');
        prev.setAttribute('aria-hidden', 'true');
      };
      const dur = parseFloat(getComputedStyle(next).transitionDuration) || 0;
      if (dur === 0) done(); else setTimeout(done, dur * 1000 + 40);
    });
  };

  const focusThumb = (i) => {
    thumbs.forEach((b, j) => { b.tabIndex = j === i ? 0 : -1; });
    thumbs[i].focus();
  };

  thumbs.forEach((b, i) => {
    b.addEventListener('click', () => { thumbs.forEach((x, j) => { x.tabIndex = j === i ? 0 : -1; }); show(i); });
    b.addEventListener('keydown', (e) => {
      const n = thumbs.length;
      let k = null;
      if (e.key === 'ArrowRight' || e.key === 'ArrowDown') k = (i + 1) % n;
      else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') k = (i - 1 + n) % n;
      else if (e.key === 'Home') k = 0;
      else if (e.key === 'End') k = n - 1;
      if (k === null) return;
      e.preventDefault();
      focusThumb(k);
      show(k);
    });
    // a pointer resting on a thumb fetches its photo early, so the click lands on a decoded frame
    b.addEventListener('pointerenter', () => load(frames[i]), { once: true });
  });

  // previous / next on the photo, and a horizontal swipe (touch only; vertical moves are left to the page)
  const step = (d) => { const k = (cur + d + frames.length) % frames.length; show(k); said(k); };
  root.querySelectorAll('.feat__nav').forEach((b) => {
    b.hidden = false;
    b.addEventListener('click', () => step(b.classList.contains('feat__nav--prev') ? -1 : 1));
    b.addEventListener('pointerenter', () => { load(frames[(cur + 1) % frames.length]); load(frames[(cur - 1 + frames.length) % frames.length]); }, { once: true });
  });
  const stage = root.querySelector('.feat__stage');
  let sx = null, sy = 0;
  stage.addEventListener('touchstart', (e) => { const t = e.touches[0]; sx = t.clientX; sy = t.clientY; }, { passive: true });
  stage.addEventListener('touchend', (e) => {
    if (sx === null) return;
    const t = e.changedTouches[0], dx = t.clientX - sx, dy = t.clientY - sy;
    sx = null;
    if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy) * 1.5) step(dx < 0 ? 1 : -1);
  }, { passive: true });

  // the rest of the set loads when the spread comes near, never on first paint
  if ('IntersectionObserver' in window) {
    const io = new IntersectionObserver((en) => {
      if (!en.some((e) => e.isIntersecting)) return;
      io.disconnect();
      const idle = window.requestIdleCallback || ((f) => setTimeout(f, 200));
      idle(() => frames.slice(1).forEach(load));
    }, { rootMargin: '400px 0px' });
    io.observe(root);
  }
})();
