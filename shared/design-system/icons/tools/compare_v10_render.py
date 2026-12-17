"""EXA-61 kanıt aracı: eski portal.js ile çalışma kopyasındaki portal.js'i aynı sentetik bağlamda karşılaştırır.

Kullanım:  git show origin/main:portal/portal.js > /tmp/eski.js
           python shared/design-system/icons/tools/compare_v10_render.py <depo-kökü> /tmp/eski.js /tmp/sonuc.json
Yalnız tests/portal_v10_fixture.py sentetik route'ları; ağ, sunucu ve veritabanı yok. Her senaryoda DOM, görünür
SVG'lerin konum/ölçü/çizgi/renk/çizim/erişilebilir adı, erişilebilirlik ağacı ve bölge pikselleri (sidebar, flyout,
üst çubuk, içerik) eşit olmalıdır. Tam pencere ve tam sayfa pikseli bilgi amaçlı kaydedilir: bu ortamda aynı
portal.js ile bile değişkendir (metin kenar yumuşatma), bu yüzden PASS ölçütü değildir.
"""
import sys, json, hashlib
sys.path.insert(0, sys.argv[1] + '/tests')
from playwright.sync_api import sync_playwright
import portal_v10_fixture as fx
OLD = open(sys.argv[2], 'rb').read()
NEW = (fx.PORTAL / 'portal.js').read_bytes()
grants = [a['slug'] for g in fx.CATALOG for a in g['apps']]
ctx = fx.make_context(grants, admin=True)
SVG_INFO = """()=>[...document.querySelectorAll('svg')].filter(s=>s.getClientRects().length).map(s=>{const r=s.getBoundingClientRect(),c=getComputedStyle(s);let p=s.parentElement;while(p&&!(p.matches('button,a,[role]')))p=p.parentElement;return [s.closest('[id]')?.id||'',Math.round(r.x*100)/100,Math.round(r.y*100)/100,r.width,r.height,c.strokeWidth,c.color,s.innerHTML,p?(p.getAttribute('aria-label')||p.getAttribute('title')||p.textContent.trim()).slice(0,60):'']})"""
def scenarios():
    yield ('masaustu-ana', 1600, '/panel', [])
    for g in fx.CATALOG:
        yield (f'flyout-{g["id"]}', 1600, '/panel', [('hover', f'[data-group="{g["id"]}"]')])
        yield (f'modul-{g["id"]}', 1600, '/panel/' + g['id'], [])
    for g in fx.CATALOG:
        for a in g['apps']:
            yield (f'uygulama-{a["id"]}', 1600, '/' + a['id'], [])
    yield ('daraltilmis-flyout', 1600, '/panel', [('click', '#toggle'), ('hover', f'[data-group="{fx.CATALOG[6]["id"]}"]')])
    yield ('flyout-bolum-acik', 1600, '/panel', [('hover', f'[data-group="{fx.CATALOG[5]["id"]}"]'), ('click', '#moduleFlyout .fly-expand >> nth=0')])
    yield ('esc-kapat', 1600, '/panel', [('hover', f'[data-group="{fx.CATALOG[2]["id"]}"]'), ('key', 'Escape')])
    yield ('dis-tiklama', 1600, '/panel', [('hover', f'[data-group="{fx.CATALOG[2]["id"]}"]'), ('mouse', (900, 700))])
    yield ('arama', 1600, '/panel', [('key', 'Control+k'), ('wait', 400)])
    yield ('mobil-ana', 390, '/panel', [])
    yield ('mobil-acik', 390, '/panel', [('click', '#toggle')])
    yield ('mobil-acik-flyout', 390, '/panel', [('click', '#toggle'), ('click', f'[data-group="{fx.CATALOG[9]["id"]}"]')])
    yield ('mobil-uygulama', 390, '/' + fx.CATALOG[7]['apps'][0]['id'], [])
def capture(b, js, name, width, path, steps):
    page = b.new_page(viewport={'width': width, 'height': 1000 if width > 500 else 844})
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.route(fx.BASE + '/**', fx.make_handler(ctx, []))
    page.route(fx.BASE + '/portal-v127/portal.js', lambda r: r.fulfill(status=200, content_type='text/javascript', body=js))
    page.goto(fx.BASE + path); page.wait_for_selector('#nav .navbutton')
    for kind, arg in steps:
        if kind == 'hover': page.hover(arg)
        elif kind == 'click': page.click(arg)
        elif kind == 'key': page.keyboard.press(arg)
        elif kind == 'mouse': page.mouse.click(*arg)
        elif kind == 'wait': page.wait_for_timeout(arg)
    page.wait_for_timeout(350)
    out = dict(html=page.evaluate("document.body.outerHTML"), svgs=page.evaluate(SVG_INFO), aria=page.locator('body').aria_snapshot(),
               png=hashlib.sha256(page.screenshot(animations='disabled')).hexdigest(),
               parts={sel: hashlib.sha256(page.locator(sel).screenshot(animations='disabled')).hexdigest() for sel in ('.sidebar', '#moduleFlyout', '.topbar', '#content') if page.locator(sel).is_visible()},
               full=hashlib.sha256(page.screenshot(full_page=True, animations='disabled')).hexdigest(), errors=errs)
    page.close()
    return out
res = []
with sync_playwright() as w:
    b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])
    for name, width, path, steps in scenarios():
        o, n = capture(b, OLD, name, width, path, steps), capture(b, NEW, name, width, path, steps)
        row = dict(senaryo=name, genislik=width, svg_sayisi=len(n['svgs']), dom=o['html'] == n['html'], svg_olcu_cizim=o['svgs'] == n['svgs'],
                   erisilebilir_agac=o['aria'] == n['aria'], piksel=o['png'] == n['png'], bolge_piksel=o['parts'] == n['parts'], bolgeler=sorted(n['parts']), tam_sayfa_piksel=o['full'] == n['full'], hata=o['errors'] + n['errors'])
        res.append(row)
        print(json.dumps(row, ensure_ascii=False))
    b.close()
ok = all(r['dom'] and r['svg_olcu_cizim'] and r['erisilebilir_agac'] and r['bolge_piksel'] and not r['hata'] for r in res)
json.dump(res, open(sys.argv[3], 'w'), ensure_ascii=False, indent=1)
print('SONUC', 'PASS' if ok else 'FAIL', len(res), 'senaryo')
