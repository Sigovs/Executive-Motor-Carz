/* EMC v4 · the inventory page: the grid/list switch and the "Showing n of N" count. The filter and the sort live in
   main.js with the homepage's; this file only changes how the cards are laid out, and remembers the choice. */
(function () {
  'use strict';
  var cars = document.getElementById('cars');
  if (!cars) return;
  var btns = [].slice.call(document.querySelectorAll('.srp__vbtn[data-view]'));
  var KEY = 'emc-srp-view';
  var floor = document.getElementById('floor');
  function set(v) {
    cars.classList.toggle('is-list', v === 'list');
    if (floor) floor.classList.toggle('is-list', v === 'list');      // the list view's layout: search at the side (CSS)
    btns.forEach(function (b) { b.setAttribute('aria-pressed', String(b.dataset.view === v)); });
    try { localStorage.setItem(KEY, v); } catch (e) {}
  }
  var saved = null;
  try { saved = localStorage.getItem(KEY); } catch (e) {}
  if (saved === 'list') set('list');
  btns.forEach(function (b) { b.addEventListener('click', function () { set(b.dataset.view); }); });

  // the count follows the filter (main.js fires floor:filter after every change)
  var shown = document.querySelector('[data-shown]');
  function count(e) {
    if (!shown) return;
    if (e && e.detail && typeof e.detail.hits === 'number') { shown.textContent = e.detail.hits; return; }   // every match shows here
    var n = 0;
    [].forEach.call(cars.querySelectorAll('.car'), function (c) { if (c.offsetParent !== null) n++; });
    shown.textContent = cars.hidden ? 0 : n;
  }
  document.addEventListener('floor:filter', count);
  count();      // a page opened with choices (?make=…, ?saved) was filtered by main.js before this file listened
})();
