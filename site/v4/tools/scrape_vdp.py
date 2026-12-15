"""v4 · read each car's page on executivemotorcarz.com once and keep what the VDP shows: the top-line specs (Exterior,
Interior, Engine, Transmission, Drivetrain, City / Hwy, Title…), the dealer's full description and the Installed
Equipment list by category and group. Facts only, as the dealer publishes them. Run from site/v4:
    python3 tools/scrape_vdp.py            -> data/vdp.json
"""
import html, json, re, time, urllib.request
from datetime import date
from pathlib import Path

V4 = Path(__file__).resolve().parent.parent
inv = json.loads((V4.parent / 'data/inventory.json').read_text(encoding='utf-8'))
UA = {'User-Agent': 'Mozilla/5.0 (Macintosh) EMC-site-build'}


def text(s):
    return ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', s)).split())


def page(url):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=40).read().decode('utf-8', 'ignore')


out = {'scraped': date.today().isoformat(), 'source': 'executivemotorcarz.com car pages', 'cars': {}}
for c in inv['cars']:
    cid = c['url'].rstrip('/').rsplit('/', 1)[-1]
    s = page(c['url'])
    top = re.search(r'<section id="topline">(.*?)</section>', s, re.S)
    specs = []
    if top:
        for k, v in re.findall(r'<dt[^>]*>(.*?)</dt>\s*<dd[^>]*>(.*?)</dd', top.group(1), re.S):
            k, v = text(k), text(v)
            if k and v and not v.startswith('*'):
                specs.append([k, re.sub(r'\s*\*Actual rating.*$', '', v).strip()])
    # the description: the section just before the installed equipment
    d = ''
    m = re.search(r'<section[^>]*id="(?:description|comments|vehicle_description)[^"]*"[^>]*>(.*?)</section>', s, re.S)
    if not m:
        i = s.find('<!-- Installed/Standard Options -->')
        j = s.rfind('<section', 0, i)
        m = re.match(r'<section[^>]*>(.*?)</section>', s[j:i], re.S) if j >= 0 else None
    if m:
        blk = re.sub(r'<h[1-6][^>]*>.*?</h[1-6]>', '', m.group(1), flags=re.S)
        paras = [text(p) for p in re.split(r'</p>|<br\s*/?>', blk)]
        d = '\n'.join(p for p in paras if p)
    eq = []
    sec = re.search(r'<section id="installed_options">(.*?)</section>', s, re.S)
    if sec:
        for cat, body in re.findall(r'<h4>(.*?)</h4>\s*<div>(.*?)</div>', sec.group(1), re.S):
            groups, cur = [], None
            for cls, li in re.findall(r"<li(?: class='([^']*)')?>(.*?)</li>", body, re.S):
                if 'sub_group_header' in (cls or ''):
                    cur = [text(li), []]; groups.append(cur)
                else:
                    if cur is None:
                        cur = ['', []]; groups.append(cur)
                    cur[1].append(text(li))
            eq.append([text(cat).title(), groups])
    out['cars'][cid] = {'specs': specs, 'desc': d, 'equipment': eq}
    print(cid, len(specs), 'specs', len(d), 'chars', sum(len(g[1]) for _, gs in eq for g in gs), 'items')
    time.sleep(1)

(V4 / 'data/vdp.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
