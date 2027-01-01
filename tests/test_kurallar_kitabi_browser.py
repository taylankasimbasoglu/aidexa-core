"""KAR-060: Tasarım Kuralları Kitabı sayfası gerçek dosyalarla, güvenlik kuralı (CSP) altında çalışır. Ağ çağrısı ve veri yoktur."""
import os
import sys
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright
sys.path.insert(0, __file__.rsplit('/', 1)[0] or '.')
import marka_fixture

STATIC = Path(__file__).resolve().parents[1] / 'aidexa_people/static'
P = '/panel/people-v1/ui/'
CSP = "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' blob:; font-src 'self'; connect-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'"
TUR = {'html': 'text/html; charset=utf-8', 'css': 'text/css', 'js': 'text/javascript'}


def sun(route):
    u = urlparse(route.request.url).path
    ad = u[len(P):] if u.startswith(P) else ''
    if ad and '/' not in ad and (STATIC / ad).is_file():
        return route.fulfill(status=200, content_type=TUR[ad.rsplit('.', 1)[1]], headers={'Content-Security-Policy': CSP}, body=(STATIC / ad).read_text(encoding='utf-8'))
    if not marka_fixture.sun(route):
        route.fulfill(status=404, body='')


def ac(b, en, hata, ad='kurallar-kitabi.html'):
    p = b.new_context(viewport={'width': en, 'height': 900}, reduced_motion='reduce').new_page()
    p.on('pageerror', lambda e: hata.append(str(e)))
    p.on('console', lambda m: hata.append(m.text) if m.type == 'error' else None)
    p.route('https://portal.test/**', sun)
    p.goto('https://portal.test' + P + ad)
    return p


def run():
    hata, resim = [], os.getenv('KITAP_RESIM')
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None)
        p = ac(b, 1366, hata)
        kural = p.locator('[data-kural]:visible')
        toplam = kural.count()
        assert toplam == p.locator('[data-kural]').count() > 40
        assert p.evaluate("[...document.images].every(i=>i.complete&&i.naturalWidth>0)")
        assert p.get_by_role('link', name='Ana Sayfaya dön').first.get_attribute('href') == '/panel' and p.get_by_role('button', name='Logomuzun anlamı').is_visible()  # KAR-051
        # düğme köşeli, süzme kutusu oval (KAR-059)
        dogru = p.locator('#dugme .k-dogru')
        assert dogru.locator('.ax-dugme').first.evaluate('e=>parseFloat(getComputedStyle(e).borderRadius)') <= 8
        assert dogru.locator('.ax-suz').first.evaluate('e=>parseFloat(getComputedStyle(e).borderRadius)>=e.offsetHeight/2')
        ara = p.get_by_label('Kurallarda ara')
        ara.fill('OVAL')
        assert 0 < kural.count() < toplam and all('oval' in t.lower() for t in kural.all_inner_texts())
        ara.fill('zzz')
        assert p.get_by_text('Bu sözle eşleşen kural yok.').is_visible() and kural.count() == 0
        ara.fill('')
        assert kural.count() == toplam
        p.locator('.k-nav a[href="#pencere"]').click()
        p.locator('.k-nav a.sec[href="#pencere"]').wait_for()
        a = p.get_by_role('switch').first
        a.click()
        assert a.get_attribute('aria-checked') == 'false'
        p.evaluate('window.print=()=>{window.basildi=1}')
        p.get_by_role('button', name='Yazdır').click()
        assert p.evaluate('window.basildi') == 1
        for en in (1366, 1150, 768, 390):
            p.set_viewport_size({'width': en, 'height': 900})
            assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'), en
            if resim:
                p.evaluate('scrollTo(0,0)')
                p.screenshot(path=f'{resim}/kitap-{en}.png', full_page=True)
        k = ac(b, 1366, hata, 'design-catalog.html')
        k.get_by_role('link', name='Tasarım Kuralları Kitabı').click()
        k.get_by_role('heading', level=1, name='Tasarım Kuralları Kitabı').wait_for()
        if resim:
            ac(b, 1366, hata, 'design-catalog.html').screenshot(path=f'{resim}/katalog.png')
        b.close()
    assert not hata, hata
    print('kurallar-kitabi-browser: PASS')


if __name__ == '__main__':
    run()
