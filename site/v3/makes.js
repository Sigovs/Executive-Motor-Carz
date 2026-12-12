/* EMC homepage v3 · Shop by make (round P): the band of marks.
   The motion itself is CSS (styles.css, .mk): three identical sets, the track moves by exactly one. This script only
   - pauses the band while it is off screen (.is-in), and
   - when a mark gets keyboard focus, stops the band and glides it so that mark sits in the middle of the screen
     (clear of the faded ends); when focus leaves the band it resumes from exactly where it stood.
   Scripts off: the band still moves (pure CSS), hover and focus still pause it, every mark is a working link. */
(() => {
  const band = document.querySelector('.mk');
  if (!band) return;
  const vp = band.querySelector('.mk__vp');
  const track = band.querySelector('.mk__track');
  const still = matchMedia('(prefers-reduced-motion: reduce)');

  if ('IntersectionObserver' in window) {
    new IntersectionObserver(([e]) => band.classList.toggle('is-in', e.isIntersecting)).observe(band);
  } else band.classList.add('is-in');

  const x = () => new DOMMatrixReadOnly(getComputedStyle(track).transform).m41;
  const setW = () => track.scrollWidth / 3;

  band.addEventListener('focusin', (e) => {
    const a = e.target.closest('.mk__a');
    if (!a || still.matches || !a.matches(':focus-visible')) return;
    vp.scrollLeft = 0;                                            // older engines scroll a hidden box to a focused child
    const now = x();
    if (!band.classList.contains('is-kb')) {
      track.style.transform = `translate3d(${now}px,0,0)`;       // freeze where it stands, then glide
      band.classList.add('is-kb');
      void track.offsetWidth;
    }
    const tr = track.getBoundingClientRect(), r = a.getBoundingClientRect();
    const left = r.left - tr.left;                                 // the mark's place on the untransformed track
    const want = vp.clientWidth / 2 - left - r.width / 2;
    const min = vp.clientWidth - track.scrollWidth;
    track.style.transform = `translate3d(${Math.max(min, Math.min(0, want))}px,0,0)`;
  });

  band.addEventListener('focusout', (e) => {
    if (band.contains(e.relatedTarget) || !band.classList.contains('is-kb')) return;
    const w = setW(), now = x();
    const p = (((-now) % w) + w) % w / w;                          // 0..1 along one set
    band.classList.remove('is-kb');
    track.style.transform = '';
    const dur = parseFloat(getComputedStyle(track).animationDuration) || 0;
    track.style.animationDelay = `${-p * dur}s`;                   // resume from the same place
  });
})();
