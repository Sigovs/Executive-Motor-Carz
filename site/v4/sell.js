/* Sell your car (sell.html): the 1-2-3 rows rise in as they scroll into view, and the offer form validates in place.
   A VIN alone is enough; without one, year, make, model and mileage are needed (the dealer's own rule: "If you have
   your VIN, that's all we need"). Prefills from the URL, so the homepage form can hand its four fields over. */
(() => {
  // 1-2-3: each photo and its words rise in once, as they enter
  const io = 'IntersectionObserver' in window && new IntersectionObserver((es) => es.forEach((en) => {
    if (en.isIntersecting) { en.target.classList.add('is-in'); io.unobserve(en.target); }
  }), { threshold: 0.2, rootMargin: '0px 0px -8% 0px' });
  document.querySelectorAll('.sellp__step [data-in]').forEach((el) => (io ? io.observe(el) : el.classList.add('is-in')));

  const form = document.getElementById('sellForm');
  if (!form) return;
  const $ = (id) => document.getElementById(id);
  const f = { vin: $('vin'), year: $('year'), make: $('make'), model: $('model'), miles: $('miles'),
              first: $('first'), last: $('last'), phone: $('phone'), email: $('email') };
  const live = $('sellLive');
  const sent = $('sellSent');

  // a listbox field (main.js has already enhanced it): set its value without focusing it
  const setBox = (input, v) => {
    const fld = input.closest('[data-lb]');
    const o = fld && [...fld.querySelectorAll('[role="option"]')].find((x) => x.dataset.value.toLowerCase() === String(v).toLowerCase());
    if (!o) return;
    fld.querySelectorAll('[role="option"]').forEach((x) => x.setAttribute('aria-selected', String(x === o)));
    input.value = o.dataset.value;
    const val = fld.querySelector('.lb__v');
    val.textContent = o.dataset.value; delete val.dataset.empty;
  };
  const q = new URLSearchParams(location.search);
  if (q.get('year')) setBox(f.year, q.get('year'));
  if (q.get('make')) setBox(f.make, q.get('make'));
  if (q.get('model')) f.model.value = q.get('model');
  if (q.get('mileage')) f.miles.value = q.get('mileage');
  if (q.get('vin')) f.vin.value = q.get('vin');

  const vinOk = () => /^[A-HJ-NPR-Z0-9]{17}$/i.test(f.vin.value.trim());
  const checks = {
    vin: () => !f.vin.value.trim() || vinOk(),
    year: () => vinOk() || !!f.year.value,
    make: () => vinOk() || !!f.make.value,
    model: () => vinOk() || !!f.model.value.trim(),
    miles: () => vinOk() || /^[0-9][0-9,]{0,7}$/.test(f.miles.value.trim()),
    first: () => !!f.first.value.trim(),
    last: () => !!f.last.value.trim(),
    phone: () => f.phone.value.replace(/\D/g, '').length >= 10,
    email: () => !f.email.value.trim() || /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(f.email.value.trim()),
  };
  const target = (k) => (f[k].classList.contains('is-enhanced') ? f[k].closest('[data-lb]').querySelector('.lb__btn') : f[k]);
  const mark = (k, bad) => {
    target(k).setAttribute('aria-invalid', String(bad));
    const e = $(k + 'E');
    if (e) e.hidden = !bad;
  };

  f.vin.addEventListener('input', () => { const p = f.vin.selectionStart; f.vin.value = f.vin.value.toUpperCase(); f.vin.setSelectionRange(p, p); });
  form.addEventListener('input', () => {
    Object.keys(checks).forEach((k) => { if (target(k).getAttribute('aria-invalid') === 'true' && checks[k]()) mark(k, false); });
  });

  form.addEventListener('submit', (e) => {
    const bad = Object.keys(checks).filter((k) => !checks[k]());
    Object.keys(checks).forEach((k) => mark(k, bad.includes(k)));
    if (bad.length) {
      e.preventDefault();
      const t = target(bad[0]);
      t.closest('.fld').scrollIntoView({ block: 'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
      t.focus({ preventScroll: true });
      live.textContent = bad.length === 1 ? 'One field needs attention.' : bad.length + ' fields need attention.';
      return;
    }
    const endpoint = form.dataset.endpoint;
    if (!endpoint) return;                         // no lead endpoint wired yet: the dealer's own sell page takes it
    e.preventDefault();
    fetch(endpoint, { method: 'POST', body: new FormData(form), headers: { Accept: 'application/json' } })
      .then((r) => { if (!r.ok) throw 0; form.hidden = true; sent.hidden = false; sent.focus(); })
      .catch(() => { live.textContent = 'That didn’t go through. Try again, or call (847) 549-3333.'; });
  });
})();
