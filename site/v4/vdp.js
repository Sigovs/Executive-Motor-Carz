/* EMC v4 · the car page: the photo gallery (a native swipe track; arrows, thumbnails, keys and the counter on top), Save
   and Share on the photo, and the Ask form (until a lead endpoint exists, it opens the visitor's email with the message
   filled in). */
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
      var lt = dlg.querySelector('.pv__track'), lpos = dlg.querySelector('[data-lbpos]'), li = 0, built = false, opener = full;
      var lgo = function (i, inst) {
        i = Math.max(0, Math.min(slides.length - 1, i));
        lt.scrollTo({ left: i * lt.clientWidth, behavior: inst || still.matches ? 'auto' : 'smooth' });
      };
      // opens on photo i (the gallery's tile) or on the photo in view; focus returns to whatever opened it
      var open = function (i, from) {
        if (typeof i !== 'number') i = cur;
        opener = from || full;
        if (!built) {
          slides.forEach(function (s) {
            var im = s.querySelector('img'), big = (im.getAttribute('srcset') || '').split(',').pop().trim().split(' ')[0] || im.src;
            var l = document.createElement('li'); l.className = 'pv__s';
            l.innerHTML = '<img alt="" width="2048" height="1536" decoding="async" loading="lazy">';
            l.firstChild.src = big; l.firstChild.alt = im.alt;
            lt.appendChild(l);
          });
          built = true;
        }
        dlg.showModal();
        document.documentElement.classList.add('pv-open');
        li = i; lpos.textContent = i + 1;
        lgo(i, true);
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
        opener.focus({ preventScroll: true });
      });
      full.hidden = false;
      full.addEventListener('click', function () { open(); });
      slides.forEach(function (s) { s.addEventListener('click', function () { open(); }); s.style.cursor = 'zoom-in'; });
      [].forEach.call(document.querySelectorAll('[data-pv]'), function (t) {
        t.addEventListener('click', function () { open(Number(t.dataset.pv), t); });
      });
    }
    track.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowRight') { e.preventDefault(); go(cur + 1); }
      if (e.key === 'ArrowLeft') { e.preventDefault(); go(cur - 1); }
      if (e.key === 'Home') { e.preventDefault(); go(0); }
      if (e.key === 'End') { e.preventDefault(); go(slides.length - 1); }
    });
  }

  // Save: kept in this browser by the dealer's stock id (the same key inventory.html filters on: main.js). The link
  // above the gallery counts them and opens the floor on them, so a saved car is always one step away.
  var KEY = 'emc-saved';
  var read = function () { try { var a = JSON.parse(localStorage.getItem(KEY)); return Array.isArray(a) ? a : []; } catch (e) { return []; } };
  var saveBtns = [].slice.call(document.querySelectorAll('[data-save]'));
  var savedLink = document.querySelector('[data-saved-link]');
  var paint = function () {
    var ids = read();
    saveBtns.forEach(function (b) { b.setAttribute('aria-pressed', String(ids.indexOf(b.dataset.save) > -1)); });
    if (savedLink) {                                   // counted as inventory.html counts them: the ones still on the floor
      var floor = (savedLink.dataset.floor || '').split(' ');
      var n = ids.filter(function (id) { return floor.indexOf(id) > -1; }).length;
      savedLink.hidden = n === 0;
      savedLink.querySelector('[data-saved-n]').textContent = n;
    }
  };
  saveBtns.forEach(function (b) {
    b.addEventListener('click', function () {
      var ids = read(), id = b.dataset.save, k = ids.indexOf(id);
      if (k > -1) ids.splice(k, 1); else ids.push(id);
      try { localStorage.setItem(KEY, JSON.stringify(ids)); } catch (e) {}
      paint();
    });
  });
  window.addEventListener('storage', function (e) { if (e.key === KEY) paint(); });   // saved or removed in another tab
  paint();

  // Share: the system sheet where there is one; otherwise the address is copied and the photo says so for a moment.
  // Closing the sheet (AbortError) is not a failure and says nothing.
  var say = document.querySelector('.gal__say'), sayT;
  var tell = function (t) {
    if (!say) return;
    say.textContent = t;
    clearTimeout(sayT);
    sayT = setTimeout(function () { say.textContent = ''; }, 3200);
  };
  [].forEach.call(document.querySelectorAll('[data-share]'), function (b) {
    b.addEventListener('click', function () {
      var url = new URL(b.dataset.share, location.href).href, title = b.dataset.title || document.title;
      var fail = function (e) { if (!e || e.name !== 'AbortError') tell('Could not copy the link'); };
      var copy = function () {
        if (!navigator.clipboard) return fail();
        navigator.clipboard.writeText(url).then(function () { tell('Link copied'); }, fail);
      };
      if (!navigator.share) return copy();
      // a sheet the browser refuses (not one the visitor closed) falls back to the copy
      navigator.share({ title: title, url: url }).catch(function (e) { if (e && e.name === 'AbortError') return; copy(); });
    });
  });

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
