"""KAR-052 (kullanıcı kararı, 27.12.2026): ortak üst şerit. Simgelerin sırası, üzerine gelince adı, Yenilikler ve Kullanım kılavuzu pencereleri; ana sayfa, İSG ve İnsan Kaynakları. Sentetik veri."""
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / 'portal')]
import ik_benim_fixture as bf  # noqa: E402
import insan_kaynaklari as ik  # noqa: E402
import insan_kaynaklari_fixture as ix  # noqa: E402
import isg_modulu  # noqa: E402
import marka_fixture  # noqa: E402
import portal_v10_fixture as fx  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

KOK = Path(__file__).resolve().parents[1]
SIRA = ['Yardım', 'Yenilikler', 'Kullanım kılavuzu', 'Görev ekle', 'Bildirimler, hepsi okundu']
CEKIM = sys.argv[sys.argv.index('--gorsel') + 1] if '--gorsel' in sys.argv else None
NOT = [{'id': f'00000000-0000-4000-8000-00000000000{i}', 'appVersion': '1.0', 'title': f'<b>Örnek</b> yenilik {i}', 'publishedAt': f'2026-12-2{i}T09:00:00+00:00', 'read': i < 5,
        'items': [{'kind': 'yeni', 'kindLabel': 'Yeni', 'text': 'Örnek', 'module': 'genel', 'moduleTitle': 'Genel'}] + ([{'kind': 'duzeltildi', 'kindLabel': 'Düzeltildi', 'text': 'Örnek', 'module': 'isg', 'moduleTitle': 'İSG'}] if i == 6 else [])}
       for i in range(6, 0, -1)]
KILAVUZ = {'/insan-kaynaklari': {'adres': '/kilavuz/ik', 'bolumler': [{'ad': 'Hızlı başlangıç', 'not': 'İlk kez girenler için', 'adres': '/kilavuz/ik#hizli'}, {'ad': 'Dış', 'adres': '//kotu.test'}],
                                 'ekranlar': {'/insan-kaynaklari/' + ik.DOSYA_ADRES['PersonelListesi'].lower(): {'ad': 'Personel Listesi', 'adres': '/kilavuz/ik#liste'}}}}


def main():
    hata = []
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=ix.CHROME if Path(ix.CHROME).exists() else None, args=['--no-sandbox'])

        def sayfa(taban, durum, g=1440, y=900):
            ctx = b.new_context(timezone_id='Europe/Istanbul', viewport={'width': g, 'height': y})
            p = ctx.new_page()
            p.yazma = []

            def sun(route):
                yol = urlparse(route.request.url).path
                if yol.endswith('/update-notice.js'):
                    return route.fulfill(status=200, content_type='text/javascript', body=(KOK / 'aidexa_people' / 'static' / 'update-notice.js').read_text(encoding='utf-8'))
                if yol.endswith('/me/bildirimler'): return marka_fixture.sun(route)  # KAR-062: ortak zil
                if yol.endswith('/me/releases/status'):
                    return route.fulfill(json={'unread': durum['okunmamis'], 'running': '1', 'update': None, 'key': 'k'})
                if yol.endswith('/me/releases/read'):
                    p.yazma.append((route.request.headers.get('x-csrf-token'), json.loads(route.request.post_data)))
                    return route.fulfill(json={'marked': 2})
                if yol.endswith('/people-v1/context') and durum.get('ctx'):
                    return route.fulfill(json={'csrf': 'jeton'})
                if yol.endswith('/me/releases'):
                    return route.fulfill(status=503, json={}) if durum.get('kapali') else route.fulfill(json={'items': durum['notlar'], 'unread': durum['okunmamis'], 'running': '1'})
                if yol.endswith('/kilavuz.json') and durum.get('kilavuz'):
                    return route.fulfill(json=durum['kilavuz'])
                return taban(route)
            ctx.route('**/*', sun)
            p.on('pageerror', lambda x: hata.append(str(x)))
            p.on('console', lambda m: hata.append(m.text) if 'Content Security Policy' in m.text else None)
            return p

        def cek(p, ad):
            if CEKIM:
                p.screenshot(path=f'{CEKIM}/ust-{ad}.png')

        def isg(route):
            yol = urlparse(route.request.url).path
            if marka_fixture.sun(route, yol):
                return None
            if yol == '/idari-isler/isg':
                return route.fulfill(status=200, content_type='text/html; charset=utf-8', headers={'Content-Security-Policy': isg_modulu.CSP}, body=isg_modulu.SAYFA)
            return route.fulfill(status=404)

        ana = fx.make_handler(fx.make_context([a['slug'] for g in fx.CATALOG for a in g['apps']], admin=True, personal=True), [])
        insan = bf.BenimApi().handler(ix.handler(ix.make_app(ix.YONETICI)))
        for ad, taban, adres, modul in (('ana', ana, fx.BASE + '/panel', 'Çalışma Sayfam'), ('isg', isg, fx.BASE + '/idari-isler/isg', 'İş Sağlığı ve Güvenliği'),
                                        ('ik', insan, ix.BASE + ik.TABAN + '/' + ik.DOSYA_ADRES['PersonelListesi'], 'İnsan Kaynakları'), ('benim', insan, ix.BASE + ik.TABAN + '/' + ik.DOSYA_ADRES['BenimSayfam'], None)):
            p = sayfa(taban, {'okunmamis': 2, 'notlar': NOT, 'ctx': ad != 'ana'})
            p.goto(adres)
            p.wait_for_selector('[data-us=kilavuz]')
            p.wait_for_function("document.querySelector('.us-nokta')?.hidden === false")
            serit = p.locator(':is(.topactions,.sh-top .sh-actions)')
            ip = p.locator('.us-ad')
            dugmeler = serit.locator(':is(button,a)[aria-label]:not(.profilebutton):visible')
            assert dugmeler.evaluate_all('L => L.map(e => e.getAttribute("aria-label"))') == SIRA, ad
            for i, isim in enumerate(SIRA):
                dugmeler.nth(i).hover()
                assert ip.is_visible() and ip.inner_text() == isim and not dugmeler.nth(i).get_attribute('title'), (ad, isim)
                assert dugmeler.nth(i).evaluate('e => getComputedStyle(e).color') == 'rgb(17, 71, 184)', (ad, isim)
            cek(p, ad + '-ad')
            p.mouse.move(700, 600)
            assert not ip.is_visible()
            dugmeler.nth(1).click()
            pen = p.locator('.us-pen')
            pen.locator('.us-alt').wait_for()
            assert not ip.is_visible() and pen.locator('.us-sat').count() == 5 and pen.locator('.us-sat b').first.inner_text() == '<b>Örnek</b> yenilik 6', 'metin HTML olarak işlenmez'
            assert pen.locator('.us-sat small').first.inner_text() == '26.12.2026 · Birden çok modül' and pen.locator('.us-sat small').nth(1).inner_text() == '25.12.2026 · Genel'
            assert pen.locator('.us-alt').get_attribute('href') == '/yenilikler'
            assert pen.evaluate('e => { const r = e.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth }')
            cek(p, ad + '-yenilik')
            if ad != 'ana':
                p.wait_for_function("document.querySelector('.us-nokta').hidden")
                assert p.yazma == [('jeton', {'scope': 'list', 'ids': [NOT[0]['id'], NOT[1]['id']]})], p.yazma
            p.keyboard.press('Escape')
            assert pen.count() == 0 and p.evaluate("document.activeElement.dataset.us") == 'yenilik'
            dugmeler.nth(2).click()
            pen.get_by_text('Bu modülün kılavuzu hazırlanıyor').wait_for()
            if modul:
                assert pen.locator('header small').inner_text() == modul
            cek(p, ad + '-kilavuz')
            p.mouse.click(520, 6)
            assert pen.count() == 0, 'dışarı basınca kapanır'
            p.context.close()

        # Okunmamış yok, liste boş, servis kapalı, kılavuzu olan modül.
        liste = ix.BASE + ik.TABAN + '/' + ik.DOSYA_ADRES['PersonelListesi']
        for durum, dugme, yazi in (({'okunmamis': 0, 'notlar': []}, 'yenilik', 'Henüz yayınlanmış bir yenilik yok.'), ({'okunmamis': 0, 'notlar': [], 'kapali': 1}, 'yenilik', 'Yenilikler şu anda alınamadı.'),
                                   ({'okunmamis': 0, 'notlar': [], 'kilavuz': KILAVUZ}, 'kilavuz', 'Bu ekran nasıl kullanılır?')):
            p = sayfa(insan, durum)
            p.goto(liste)
            p.locator(f'[data-us={dugme}]').click()
            p.locator('.us-pen').get_by_text(yazi).wait_for()
            assert p.locator('.us-nokta').is_hidden()
            if dugme == 'kilavuz':
                assert p.locator('.us-pen a').evaluate_all('L => L.map(a => a.getAttribute("href"))') == ['/kilavuz/ik#liste', '/kilavuz/ik#hizli', '/kilavuz/ik'], 'dış adres alınmaz'
                cek(p, 'ik-kilavuz-dolu')
            p.context.close()

        # Dar ekran: bütün simgeler görünür, sayfa yana taşmaz.
        for g in (1024, 390):
            for ad, taban, adres in (('ik', insan, liste), ('ana', ana, fx.BASE + '/panel'), ('isg', isg, fx.BASE + '/idari-isler/isg')):
                p = sayfa(taban, {'okunmamis': 1, 'notlar': NOT}, g, 800)
                p.goto(adres)
                p.wait_for_selector('[data-us=kilavuz]')
                p.wait_for_timeout(300)
                cek(p, f'{ad}-{g}')
                o = p.locator('[data-us=kilavuz]').evaluate('e => { const r = e.getBoundingClientRect(); return [r.left >= 0 && r.right <= innerWidth, document.documentElement.scrollWidth <= innerWidth] }')
                assert o == [True, True], (ad, g, o)
                p.context.close()
        b.close()
    assert not hata, hata
    print('PASS')


if __name__ == '__main__':
    main()
