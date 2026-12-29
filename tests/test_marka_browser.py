"""KAR-051 (kullanıcı kararı, 27.12.2026): sabit logo, "Anlamı ?" penceresi, logodan ana sayfaya geçiş, "Ana Sayfaya dön", ana sayfada kalpli menü düğmesi ve alt menü oku.
Her sayfa kendi güvenlik kuralıyla denenir. Sentetik veri."""
import sys
from pathlib import Path
from urllib.parse import urlparse

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / 'portal')]
import ik_benim_fixture as bf  # noqa: E402
import insan_kaynaklari_fixture as ix  # noqa: E402
import insan_kaynaklari as ik  # noqa: E402
import isg_modulu  # noqa: E402
import marka_fixture  # noqa: E402
import portal_v10_fixture as fx  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

CORE = 'rgb(29, 99, 237)'
STATIC = Path(__file__).resolve().parents[1] / 'aidexa_people' / 'static'
AYAR_CSP = "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' blob:; font-src 'self'; connect-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'"
CEKIM = sys.argv[sys.argv.index('--gorsel') + 1] if '--gorsel' in sys.argv else None


def main():
    hata = []
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=ix.CHROME if Path(ix.CHROME).exists() else None, args=['--no-sandbox'])

        def sayfa(handle, g=1440, y=900):
            ctx = b.new_context(timezone_id='Europe/Istanbul', viewport={'width': g, 'height': y}, reduced_motion='reduce')
            ctx.route('**/*', handle)
            p = ctx.new_page()
            p.on('pageerror', lambda x: hata.append(str(x)))
            p.on('console', lambda m: hata.append(m.text + ' ' + str(m.location.get('url'))) if m.type == 'error' and not any(x in str(m.location.get('url')) for x in ('favicon', '/people-v1/')) else None)
            p.istek = []
            p.on('request', lambda r: p.istek.append(r.url))
            return p

        def cek(p, ad):
            if CEKIM:
                p.wait_for_timeout(400)
                p.screenshot(path=f'{CEKIM}/{ad}.png')

        def renk(p, s):
            return p.locator(s).first.evaluate('e => getComputedStyle(e).color')

        def denetle(p, ad, ana=False):
            p.wait_for_selector('.mrk')
            assert p.locator('.mrk').count() == 1 and p.locator('.mrk-alt').count() == 1, (ad, 'tek logo')
            assert renk(p, '.mrk b span') == CORE, ad
            r = p.locator('.mrk img')
            r.evaluate('i => i.decode()')
            o = r.bounding_box()
            assert (round(o['width']), round(o['height'])) == (54, 50), (ad, o)
            assert p.locator('.mrk').get_attribute('aria-label') == 'AIDEXA CORE: ana sayfaya git'
            assert p.locator('.mrk-don').count() == (0 if ana else 1), (ad, 'ana sayfanın kendisinde dönüş düğmesi olmaz')
            assert p.evaluate("document.querySelector('.mrk-alt').getBoundingClientRect().right <= innerWidth"), ad
            if not ana:
                assert p.locator('.mrk-don').inner_text().strip() == 'Ana Sayfaya dön' and p.locator('.mrk-don').get_attribute('href') == '/panel'
            assert not any('/marka/pencere.' in u for u in p.istek), (ad, 'pencere dosyaları ilk basışa kadar istenmez')
            p.locator('.mrk-anlam').click()
            d = p.locator('#logo-pencere')
            d.wait_for(state='visible')
            for y in ('Logomuzun anlamı', 'DERİN VE GİZLİ KÛFÎ TASARIM', 'OKUNUŞ ŞEMASI', 'İyiliği veriye, veriyi güvene dönüştürür.'):
                assert d.get_by_text(y, exact=True).is_visible(), (ad, y)
            assert d.get_by_role('tab').count() == 0 and 'Marka Kataloğu' not in d.inner_text()
            p.wait_for_function("[...document.querySelectorAll('#logo-pencere img')].every(i => i.complete && i.naturalWidth > 0)")
            assert p.evaluate("document.fonts.load('700 20px \"Logo Anlam\"', 'الله').then(f => f.length)") == 1, ad
            assert d.evaluate('e => e.scrollWidth <= e.clientWidth'), (ad, 'yana taşma')
            cek(p, ad + '-pencere')
            p.keyboard.press('Escape')
            assert not d.is_visible() and p.evaluate("document.activeElement.classList.contains('mrk-anlam')"), (ad, 'odak düğmeye döner')
            p.keyboard.press('Enter')
            d.wait_for(state='visible')
            d.get_by_role('button', name='Kapat').click()
            assert not d.is_visible()
            cek(p, ad)

        ana = fx.make_handler(fx.make_context([a['slug'] for g in fx.CATALOG for a in g['apps']], admin=True), [])

        def ayar(route):
            yol = urlparse(route.request.url).path
            if marka_fixture.sun(route, yol):
                return None
            if yol == '/panel':
                return route.fulfill(status=200, content_type='text/html', body='<title>ana</title>')
            if yol == '/ayar':
                return route.fulfill(status=200, content_type='text/html; charset=utf-8', headers={'Content-Security-Policy': AYAR_CSP},
                                     body='<!doctype html><html lang="tr"><meta charset="utf-8"><link rel="stylesheet" href="/s/management.css"><link rel="stylesheet" href="/s/ui-kit.css"><script defer src="/s/ui-kit.js"></script>'
                                          '<body data-crumb="Şehir yönetimi"><header><div><small>AIDEXA CORE / KURUMSAL AYARLAR</small><h1>Şehir ve Görsel Yönetimi</h1></div></header><main></main></body></html>')
            if yol.startswith('/s/'):
                return route.fulfill(status=200, content_type='text/css' if yol.endswith('.css') else 'text/javascript', body=(STATIC / yol[3:]).read_text(encoding='utf-8'))
            return route.fulfill(status=404)

        def isg(route):
            yol = urlparse(route.request.url).path
            if marka_fixture.sun(route, yol):
                return None
            if yol == '/idari-isler/isg':
                return route.fulfill(status=200, content_type='text/html; charset=utf-8', headers={'Content-Security-Policy': isg_modulu.CSP}, body=isg_modulu.SAYFA)
            return route.fulfill(status=200, content_type='text/html', body='<title>ana</title>')

        api = bf.BenimApi()
        insan = api.handler(ix.handler(ix.make_app(ix.YONETICI)))
        for ad, handle, adres in (('modul', ana, fx.BASE + '/' + fx.CATALOG[2]['path']), ('isg', isg, fx.BASE + '/idari-isler/isg'), ('ayar', ayar, fx.BASE + '/ayar'),
                                  ('personel', insan, ix.BASE + ik.TABAN + '/' + ik.DOSYA_ADRES['PersonelListesi']), ('benim', insan, ix.BASE + ik.TABAN + '/' + ik.DOSYA_ADRES['BenimSayfam'])):
            p = sayfa(handle)
            p.goto(adres)
            denetle(p, ad)
            if ad in ('personel', 'benim'):
                p.locator('#menu-dar').focus()
                p.keyboard.press('Enter')
                assert p.locator('.mrk-don span').is_hidden() and p.locator('.mrk-don svg').is_visible() and p.locator('.mrk-anlam i').is_visible(), 'dar menüde yalnız simgeler'
                cek(p, ad + '-dar')
            # Logo ve düğme aynı sekmede ana sayfaya götürür.
            with p.expect_navigation(url='**/panel', wait_until='commit'):
                p.locator('.mrk img').click()
            p.goto(adres)
            p.wait_for_selector('.mrk')
            with p.expect_navigation(url='**/panel', wait_until='commit'):
                p.locator('.mrk').focus()
                p.keyboard.press('Enter')
            p.context.close()
        for g, y in ((1024, 768), (390, 800)):
            p = sayfa(insan, g, y)
            p.goto(ix.BASE + ik.TABAN + '/' + ik.DOSYA_ADRES['PersonelListesi'])
            denetle(p, f'personel-{g}')
            p.context.close()

        # Ana sayfa: dönüş düğmesi yok; kalpli düğme ve ok.
        for adres in ('/panel', '/Anasayfa'):
            p = sayfa(ana)
            p.goto(fx.BASE + adres)
            denetle(p, 'ana' + adres.replace('/', '-'), ana=True)
        ok = p.locator('.groupbutton[aria-expanded=false] .chev').first
        assert ok.evaluate('e => new DOMMatrix(getComputedStyle(e).transform).b') == -1, 'kapalıyken ok sağa bakar'
        dugme = p.locator('.groupbutton[aria-expanded=false]').nth(2)
        kimlik = dugme.get_attribute('data-group')
        dugme.click()
        ac = p.locator(f'.groupbutton[data-group="{kimlik}"]')
        assert ac.get_attribute('aria-expanded') == 'true'
        p.wait_for_function("k => getComputedStyle(document.querySelector(`.groupbutton[data-group=\"${k}\"] .chev`)).transform === 'none'", arg=kimlik)  # açıkken aşağı bakar
        kalp = p.locator('#toggle')
        p.mouse.move(900, 500)
        assert kalp.evaluate('e => getComputedStyle(e).opacity') == '0', 'fare menüde değilken gizli'
        p.locator('#nav').hover()
        p.wait_for_function("getComputedStyle(document.getElementById('toggle')).opacity === '1'")
        assert kalp.locator('.kalp').is_visible() and renk(p, '#toggle') == CORE
        kalp.click()
        p.mouse.move(900, 500)
        assert p.locator('#shell.collapsed').count() == 1 and kalp.evaluate('e => getComputedStyle(e).opacity') == '1', 'menü darken hep görünür'
        assert p.locator('.mrk-anlam i').is_visible() and p.locator('.mrk b').is_hidden()
        cek(p, 'ana-dar')
        b.close()
    assert not hata, hata
    print('PASS')


if __name__ == '__main__':
    main()
