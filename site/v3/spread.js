/* EMC homepage v3 · the featured spread: the strip of photos swaps the large one.
   Click, tap, Enter or Space on a photo shows it; Left / Right (and Home / End) move along the strip (one tab stop,
   roving focus). The change is a crossfade on the motion scale (--m-dur-fade, --m-ease-fade); the new photo is shown
   only once it has decoded, so the stage never flashes empty. Reduced motion: the swap is instant (styles.css).
   Scripts off: the strip is hidden and the first photo stands alone. Nothing here runs on its own: no autoplay. */
(() => {
  const root = document.querySelector('[data-feat]');
  if (!root) return;
  const frames = [...root.querySelectorAll('.feat__f')];
  const thumbs = [...root.querySelectorAll('.feat__t')];
  if (frames.length < 2 || frames.length !== thumbs.length) return;
  let cur = 0;
  let ticket = 0;

  const load = (img) => {
    if (img.dataset.srcset) { img.srcset = img.dataset.srcset; delete img.dataset.srcset; }
    return img.decode ? img.decode().catch(() => {}) : Promise.resolve();
  };

  const show = (i) => {
    if (i === cur) return;
    const t = ++ticket;
    thumbs.forEach((b, j) => b.setAttribute('aria-pressed', String(j === i)));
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
