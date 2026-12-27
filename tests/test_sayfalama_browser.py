"""EXA-61: Destek, Geri bildirim, Kişisel Gelişim ve Eğitim oturumları listeleri AidexaUI.pager kullanır.
Her ekran için: düğmelerde SVG simge var, ileri/geri doğru sayfayı ister, sınırda düğme pasif kalır.
Sentetik API; canlı veri kullanılmaz."""
import json, re, sys
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright
import sys as _s; _s.path.insert(0, __file__.rsplit('/', 1)[0] or '.')
import marka_fixture

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_training_browser import open_page as training_open_page  # ortak Eğitim sentetik API'si

static = Path(__file__).resolve().parents[1] / 'aidexa_people/static'
P = '/panel/people-v1'
PAGES = {'/personel/destek': 'support.html', '/personel/geri-bildirim': 'feedback.html', '/personel/gelisim': 'development.html'}


def item(pg):
    return {'id': 'r%d' % pg, 'ref': 'R%d' % pg, 'title': 'Kayıt %d' % pg, 'status': 'open', 'state': 'open', 'category': 'hr',
            'priority': 'normal', 'kind': 'learning', 'rating': 5, 'unit': 'Test', 'first_name': 'Sentetik', 'last_name': 'Personel',
            'created_at': '2026-12-10T10:00:00Z', 'updated_at': '2026-12-10T10:00:00Z', 'provider': 'X', 'started': '2026-12-01',
            'completed': '', 'minutes': 1, 'certificate_ref': '', 'expires': '', 'level': 'x', 'target': 'x', 'assessed': '',
            'evidence': '', 'active': True, 'training_name': 'E', 'group_name': 'G', 'trainer': 'T', 'attended': 1, 'partial': 0,
            'absent': 0, 'ended': '2026-12-10', 'hours': 1}


def api_body(url):
    u = urlparse(url); q = parse_qs(u.query)
    if 'page' in q:
        pg = int(q['page'][0] or 1)
        return {'items': [item(pg)], 'page': pg, 'hasMore': pg < 2}
    if u.path.endswith('/admin/people'):
        return {'items': [{'id': 'p1', 'subject': 'sub-1', 'first_name': 'Sentetik', 'last_name': 'Personel', 'unit': 'Test', 'active': True, 'account_type': 'staff'}]}
    if u.path.endswith('/admin/units'):
        return {'items': [{'id': 'u1', 'name': 'Teknik Destek', 'active': True}]}
    if u.path.endswith('/context'):
        return {'csrf': 'synthetic'}
    return {'items': []}


def open_screen(b, errors, path):
    ctx = b.new_context(viewport={'width': 1440, 'height': 1000}); p = ctx.new_page()
    p.on('pageerror', lambda e: errors.append(str(e)))
    def handler(route):
        u = urlparse(route.request.url); name = u.path.rsplit('/', 1)[-1]
        if u.path == path:
            return route.fulfill(status=200, content_type='text/html; charset=utf-8', body=(static / PAGES[path]).read_text())
        if u.path.startswith(P) and not u.path.startswith(P + '/self-assets') and not u.path.startswith(P + '/ui'):
            return route.fulfill(status=200, content_type='application/json', body=json.dumps(api_body(route.request.url)))
        if name.endswith(('.js', '.css')) and (static / name).is_file():
            return route.fulfill(status=200, content_type='text/css' if name.endswith('.css') else 'text/javascript', body=(static / name).read_text())
        if u.path.startswith(P):
            return route.fulfill(status=200, content_type='application/json', body=json.dumps(api_body(route.request.url)))
        if marka_fixture.sun(route): return
        route.fulfill(status=404, body='')
    p.route('https://portal.test/**', handler)
    p.goto('https://portal.test' + path)
    return p


def pager_contract(p, label):
    nav = p.locator('nav.ui-pager'); nav.wait_for()
    btns = nav.locator('button'); info = nav.locator('.ui-pager-info')
    assert btns.nth(0).locator('svg').count() == 1 and btns.nth(1).locator('svg').count() == 1, label + ': düğmelerde SVG yok'
    assert info.inner_text() == 'Sayfa 1', (label, info.inner_text())
    assert btns.nth(0).is_disabled() and btns.nth(1).is_enabled(), label + ': ilk sayfada durum yanlış'
    with p.expect_request(lambda r: 'page=2' in r.url):
        btns.nth(1).click()
    info.filter(has_text='Sayfa 2').wait_for()
    assert btns.nth(1).is_disabled() and btns.nth(0).is_enabled(), label + ': son sayfada durum yanlış'
    with p.expect_request(lambda r: 'page=1' in r.url):
        btns.nth(0).click()
    info.filter(has_text='Sayfa 1').wait_for()
    assert btns.nth(0).is_disabled() and btns.nth(1).is_enabled(), label + ': geri sonrası durum yanlış'


def main():
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox']); errors = []
        p = open_screen(b, errors, '/personel/destek'); pager_contract(p, 'destek'); p.context.close()
        p = open_screen(b, errors, '/personel/geri-bildirim'); pager_contract(p, 'geri bildirim'); p.context.close()
        p = open_screen(b, errors, '/personel/gelisim'); pager_contract(p, 'kişisel gelişim'); p.context.close()
        # Eğitim oturumları: mevcut sentetik API üstünde yalnız oturum listesi sayfa-duyarlı yanıt verir
        p = training_open_page(b, errors)
        # Eğitim sayfası window.fetch'i kendi sentetik mock'uyla değiştirir; oturum listesi isteği ağa gitsin diye
        # aynı kökenli bir iframe'in özgün fetch'i ile yönlendirilir (sayfa kodu değişmez).
        p.evaluate("""()=>{const net=(u,o)=>new Promise((res,rej)=>{const x=new XMLHttpRequest();x.open('GET',new URL(String(u),location.href).href);
          x.onload=()=>res({ok:x.status>=200&&x.status<300,status:x.status,json:async()=>JSON.parse(x.responseText)});x.onerror=rej;x.send()}),mock=window.fetch;
          window.fetch=(u,o)=>String(u).includes('/admin/training-sessions?')?net(u,o):mock(u,o)}""")
        p.route(re.compile(r'.*/training-sessions\?.*'), lambda route: route.fulfill(status=200, content_type='application/json', body=json.dumps(api_body(route.request.url))))
        p.locator('#tabs button', has_text='Oturumlar ve rapor').click()
        pager_contract(p, 'eğitim oturumları'); p.context.close()
        assert errors == [], errors
        b.close()
    print('sayfalama-browser OK')


if __name__ == '__main__':
    main()
