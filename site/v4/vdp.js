/* EMC v4 · the car page: the photo gallery (a native swipe track; arrows, thumbnails, keys and the counter on top) and the
   Ask form (until a lead endpoint exists, it opens the visitor's email with the message filled in). */
(function () {
  'use strict';
  var still = matchMedia('(prefers-reduced-motion: reduce)');
  var g = document.querySelector('[data-gal]');
  if (g) {
    var track = g.querySelector('.gal__track');
    var slides = [].slice.call(track.children);
    var thumbs = [].slice.call(g.querySelectorAll('.gal__t'));
    var prev = g.querySelector('.gal__btn--prev'), next = g.querySelector('.gal__btn--next');
    var pos = g.querySelector('[data-pos]');
    var cur = 0;
    var go = function (i) {
      i = Math.max(0, Math.min(slides.length - 1, i));
      track.scrollTo({ left: slides[i].offsetLeft, behavior: still.matches ? 'auto' : 'smooth' });
    };
    var mark = function (i) {
      if (i === cur) return;
      cur = i;
      pos.textContent = i + 1;
      thumbs.forEach(function (t, k) { if (k === i) t.setAttribute('aria-current', 'true'); else t.removeAttribute('aria-current'); });
      var t = thumbs[i], strip = t.parentNode.parentNode;
      var l = t.parentNode.offsetLeft, w = t.parentNode.offsetWidth;
      if (l < strip.scrollLeft || l + w > strip.scrollLeft + strip.clientWidth) strip.scrollTo({ left: l - (strip.clientWidth - w) / 2, behavior: still.matches ? 'auto' : 'smooth' });
      prev.disabled = i === 0; next.disabled = i === slides.length - 1;
    };
    var raf = 0;
    track.addEventListener('scroll', function () {
      if (raf) return;
      raf = requestAnimationFrame(function () { raf = 0; mark(Math.round(track.scrollLeft / track.clientWidth)); });
    }, { passive: true });
    prev.hidden = next.hidden = false; prev.disabled = true;
    prev.addEventListener('click', function () { go(cur - 1); });
    next.addEventListener('click', function () { go(cur + 1); });
    thumbs.forEach(function (t, k) { t.addEventListener('click', function (e) { e.preventDefault(); go(k); }); });
    // full screen: a native modal dialog (focus kept inside, Esc closes); its own swipe track of the large photos, built on first open
    var dlg = g.parentNode.querySelector('.pv'), full = g.querySelector('.gal__full');
    if (dlg && dlg.showModal) {
      var lt = dlg.querySelector('.pv__track'), lpos = dlg.querySelector('[data-lbpos]'), li = 0, built = false;
      var lgo = function (i, inst) {
        i = Math.max(0, Math.min(slides.length - 1, i));
        lt.scrollTo({ left: i * lt.clientWidth, behavior: inst || still.matches ? 'auto' : 'smooth' });
      };
      var open = function () {
        if (!built) {
          slides.forEach(function (s) {
            var im = s.querySelector('img'), big = (im.getAttribute('srcset') || '').split(',').pop().trim().split(' ')[0] || im.src;
            var l = document.createElement('li'); l.className = 'pv__s';
            l.innerHTML = '<img alt="" decoding="async" loading="lazy">';
            l.firstChild.src = big; l.firstChild.alt = im.alt;
            lt.appendChild(l);
          });
          built = true;
        }
        dlg.showModal();
        document.documentElement.classList.add('pv-open');
        li = cur; lpos.textContent = cur + 1;
        lgo(cur, true);
        lt.focus({ preventScroll: true });
      };
      lt.addEventListener('scroll', function () {
        var i = Math.round(lt.scrollLeft / lt.clientWidth);
        if (i !== li) { li = i; lpos.textContent = i + 1; }
      }, { passive: true });
      dlg.querySelector('.pv__btn--prev').addEventListener('click', function () { lgo(li - 1); });
      dlg.querySelector('.pv__btn--next').addEventListener('click', function () { lgo(li + 1); });
      dlg.querySelector('.pv__x').addEventListener('click', function () { dlg.close(); });
      dlg.addEventListener('click', function (e) { if (e.target === dlg || e.target.classList.contains('pv__s')) dlg.close(); });
      lt.addEventListener('keydown', function (e) {
        if (e.key === 'ArrowRight') { e.preventDefault(); lgo(li + 1); }
        if (e.key === 'ArrowLeft') { e.preventDefault(); lgo(li - 1); }
      });
      dlg.addEventListener('close', function () {
        document.documentElement.classList.remove('pv-open');
        track.scrollTo({ left: slides[li].offsetLeft, behavior: 'auto' });
        full.focus({ preventScroll: true });
      });
      full.hidden = false;
      full.addEventListener('click', open);
      slides.forEach(function (s) { s.addEventListener('click', open); s.style.cursor = 'zoom-in'; });
    }
    track.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowRight') { e.preventDefault(); go(cur + 1); }
      if (e.key === 'ArrowLeft') { e.preventDefault(); go(cur - 1); }
      if (e.key === 'Home') { e.preventDefault(); go(0); }
      if (e.key === 'End') { e.preventDefault(); go(slides.length - 1); }
    });
  }

  var f = document.querySelector('.ask__form');
  if (f) {
    f.addEventListener('submit', function (e) {
      e.preventDefault();
      if (!f.reportValidity()) return;
      var v = function (n) { return (f.elements[n].value || '').trim(); };
      var body = v('body') + '\n\n' + v('name') + '\n' + v('email') + (v('phone') ? '\n' + v('phone') : '');
      location.href = 'mailto:' + f.dataset.to + '?subject=' + encodeURIComponent(f.dataset.subject) + '&body=' + encodeURIComponent(body);
      f.querySelector('.ask__note').textContent = 'Your email app should open with the message ready to send. If it does not, call (847) 549-3333.';
    });
  }
})();
