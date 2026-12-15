"""v4 · build inventory.html (the SRP) from the approved homepage (index.html) and data/inventory.json.

The SRP reuses the homepage's parts as they are: head, icon set, header, menu sheet, the floor's search bar and its
cards, the Visit section and the footer. What it adds: an h1, a sort listbox, a grid/list switch, and every car on the
floor instead of one row. Run from site/v4:  python3 tools/build_srp.py
"""
import html, json, re
from pathlib import Path

V4 = Path(__file__).resolve().parent.parent
home = (V4 / 'index.html').read_text(encoding='utf-8')
inv = json.loads((V4.parent / 'data/inventory.json').read_text(encoding='utf-8'))
miles = {c['url'].rstrip('/').rsplit('/', 1)[-1]: c['miles'] for c in inv['cars']}
desc = {c['url'].rstrip('/').rsplit('/', 1)[-1]: ' '.join((c.get('desc') or '').split()) for c in inv['cars']}
# where the inventory feed has no text (the S-Class), take the car page's own: its "This …" paragraph, not the headline lines
_vdp = json.loads((V4 / 'data/vdp.json').read_text(encoding='utf-8'))['cars']
for _cid, _t in desc.items():
    if not _t and _vdp.get(_cid, {}).get('desc'):
        _lines = [l.strip() for l in _vdp[_cid]['desc'].split('\n') if l.strip()]
        desc[_cid] = next((l for l in _lines if l.startswith('This ')), max(_lines, key=len))
AS_OF = 'Dec 10, 2026'


def cut(a, b, s=home, incl=True):
    i = s.index(a); j = s.index(b, i) + (len(b) if incl else 0)
    return s[i:j]


# ---- head: own title and description; only the js class (no hero entrance on this page)
head = cut('<!doctype html>', '</head>')
head = re.sub(r'<title>.*?</title>', '<title>Inventory | Executive Motor Carz, Lake Forest, IL</title>', head)
head = re.sub(r'<meta name="description" content="[^"]*">',
              f'<meta name="description" content="Every pre-owned luxury car on the Executive Motor Carz floor in Lake Forest, IL: {len(inv["cars"])} cars with price, mileage and photos.">', head)
head = re.sub(r'<script>.*?</script>', "<script>document.documentElement.classList.add('js');</script>", head, flags=re.S)

# ---- body top: icons, header, sheet. Inventory is the current page; the homepage sections are linked by address.
top = cut('<body>', '<main id="main">', incl=False)
top = top.replace('<body>', '<body class="srp">')
top = top.replace('<header class="hdr" id="hdr" data-s="top">', '<header class="hdr" id="hdr" data-s="solid">')


def nav(s):
    s = s.replace('<a href="./" aria-current="page">Home</a>', '<a href="./">Home</a>')
    s = s.replace('<a href="inventory.html">Inventory</a>', '<a href="inventory.html" aria-current="page">Inventory</a>')
    s = s.replace('href="#sell"', 'href="./#sell"').replace('href="#financing"', 'href="./#financing"')
    return s


top = nav(top)

# ---- the floor: search bar and cards from the homepage
floor = cut('<section class="floor" id="floor"', '</section>')
form = cut('<form class="search"', '</form>', floor)
form = form.replace('aria-label="Search the cars on the floor" hidden>', 'aria-label="Search the inventory" hidden>')
form = form.replace('<a class="btn btn--red search__go"', '<a hidden class="btn btn--red search__go"')
form = re.sub(r'\s*<!-- v4 · keyword search.*?-->', '', form, flags=re.S)
cards = cut('<ul class="cars" id="cars">', '</ul>\n', floor)
cards = cards.rstrip('\n')
n = 0


def card(m):
    global n
    n += 1
    li = m.group(0)
    cid = re.search(r'data-id="(\d+)"', li).group(1)
    li = re.sub(r'data-n="\d+"', f'data-n="{n}" data-miles="{miles.get(cid, 0)}"', li, count=1)
    # the dealer's own description (client, Dec 10 meeting: "we do a lot of servicing… we'll put that in our description…
    # having the secondary view where we can add that benefits me"). Shown in the list view only; full text on the car page.
    if desc.get(cid):
        li = li.replace('<ul class="car__specs">', f'<p class="car__desc">{html.escape(desc[cid])}</p><ul class="car__specs">', 1)
    if n > 6:  # below the first screen: the first photo waits for the scroll
        li = li.replace(' decoding="async" fetchpriority="high">', ' decoding="async" loading="lazy">', 1)
    return li


cards = re.sub(r'<li class="car[ "].*?(?=<li class="car[ "]|</ul>$)', card, cards, flags=re.S)
empty = cut('<div class="floor__empty" id="floorEmpty" hidden>', '      <p class="sr" aria-live="polite" id="floorLive"></p>', floor, incl=False)
empty = re.sub(r'\s*<a class="lnk" href="inventory.html">See all[^\n]*', '', empty)

chev = '<svg class="lb__chev" viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>'
SORTS = [('', 'Newest listings'), ('price-desc', 'Price: high to low'), ('price-asc', 'Price: low to high'),
         ('year-desc', 'Year: newest first'), ('miles-asc', 'Mileage: lowest first')]
opts = ''.join(f'<li role="option" id="so-{v or "new"}" data-value="{v}" data-label="{"" if not v else t}" data-q="" '
               f'aria-selected="{"true" if not v else "false"}"><span class="lb__t">{t}</span></li>' for v, t in SORTS)
sort = f'''<div class="fld srp__sort" data-lb data-key="sort">
            <label class="fld__l" id="soL">Sort by<input class="fld__i fld__i--plain" type="text" id="so" name="so" value="" hidden></label>
            <div class="lb" hidden>
              <div class="fld__i lb__btn" role="combobox" tabindex="0" id="soC" aria-labelledby="soL soC" aria-haspopup="listbox" aria-expanded="false" aria-controls="soList"><span class="lb__v" data-ph="Newest listings">Newest listings</span>{chev}</div>
              <ul class="lb__list" role="listbox" id="soList" aria-labelledby="soL" tabindex="-1" hidden>{opts}</ul>
            </div>
          </div>'''
ico_grid = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="4" y="4" width="6.5" height="6.5" rx="1"/><rect x="13.5" y="4" width="6.5" height="6.5" rx="1"/><rect x="4" y="13.5" width="6.5" height="6.5" rx="1"/><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1"/></svg>'
ico_save = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.5 4h11v16L12 16l-5.5 4z"/></svg>'   # the car page's Save mark
ico_list = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="4" y="5" width="6" height="5" rx="1"/><rect x="4" y="14" width="6" height="5" rx="1"/><path d="M13.5 7.5H20M13.5 16.5H20"/></svg>'

main = f'''<main id="main">

  <!-- SRP · every car on the floor. The homepage's search bar and cards, all of them; a sort and a grid/list switch
       (srp.js) on top. Built by tools/build_srp.py from index.html. -->
  <section class="floor srp__floor" id="floor" aria-labelledby="floor-h">
    <div class="wrap">
      <div class="floor__head srp__head">
        <h1 class="h2" id="floor-h">Every car on the&nbsp;floor.</h1>
        <p class="srp__asof">{len(inv['cars'])} cars in Lake Forest, as of {AS_OF}</p>
      </div>
      {form}
      <div class="srp__bar">
        <p class="srp__count" aria-hidden="true">Showing <span data-shown>{len(inv['cars'])}</span> of {len(inv['cars'])}</p>
        <div class="srp__tools">
          <!-- Saved: the cars saved on their own pages (vdp.js keeps their stock ids in this browser). Shown by main.js
               only once one of them is on the floor; pressed, the floor shows only those. inventory.html?saved opens on it. -->
          <div class="srp__view srp__saved" hidden><button class="srp__vbtn" type="button" data-saved-filter aria-pressed="false">{ico_save}<span>Saved (<span data-saved-n>0</span>)</span></button></div>
          {sort}
          <div class="srp__view" role="group" aria-label="Layout">
            <button class="srp__vbtn" type="button" data-view="grid" aria-pressed="true">{ico_grid}<span>Grid</span></button>
            <button class="srp__vbtn" type="button" data-view="list" aria-pressed="false">{ico_list}<span>List</span></button>
          </div>
        </div>
      </div>
      <p class="sr" id="walkHint">Left and right arrow keys walk around the car.</p>
      {cards}
      {empty}      <p class="sr" aria-live="polite" id="floorLive"></p>
    </div>
  </section>

  '''
rest = cut('<!-- 8 · Visit.', '</html>')
rest = nav(rest)
rest = rest.replace('<a href="#floor">Inventory</a>', '<a href="inventory.html">Inventory</a>')
rest = re.sub(r'<script src="(spread|ig|rev)\.js\?v=\d+" defer></script>\n', '', rest)
rest = rest.replace('<script src="motion.js', '<script src="srp.js?v=3" defer></script>\n<script src="motion.js')

out = head + '\n' + top + main + rest + '\n'
# every card opens our car page (tools/build_vdp.py writes data/car-pages.json); run build_vdp.py first
pages = V4 / 'data/car-pages.json'
if pages.exists():
    files = json.loads(pages.read_text(encoding='utf-8'))
    for c in inv['cars']:
        cid = c['url'].rstrip('/').rsplit('/', 1)[-1]
        if cid in files:
            out = out.replace(f'href="{c["url"]}"', f'href="{files[cid]}"')
(V4 / 'inventory.html').write_text(out, encoding='utf-8')
print('inventory.html:', n, 'cars,', len(out), 'bytes')
