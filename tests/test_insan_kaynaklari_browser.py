"""EXA-121 · İnsan Kaynakları Yönetimi: bütün ekranlar gerçek tarayıcıda, portalın güvenlik kuralı (CSP) altında.

Her ekran açılır; sayfa hatası, konsol hatası, CSP ihlali, dış adrese istek ve eksik dosya olmamalıdır.
Gerçek veriye bağlı ekranlar sentetik yönetici API'siyle açılır. Sol menüdeki her bağlantı modülün kendi kısa adresine gider. Gerçek HTTP/Keycloak/Postgres/canlı DSN yoktur.
"""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import ik_benim_fixture as bf  # noqa: E402
from ik_giris_cikis_fixture import GirisCikisApi  # noqa: E402
import insan_kaynaklari_fixture as fx  # noqa: E402
import insan_kaynaklari as ik  # noqa: E402
from test_ik_mobil_gercek_browser import onay_kaydi  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402


def main():
    class Api(bf.BenimApi, GirisCikisApi):
        pass
    api = Api().oryantasyon('kisi-3')
    api.hassas = dict.fromkeys(('gor', 'yaz', 'sil', 'saglik', 'saglik_yaz', 'saglik_sil'), True)
    api.onay = [onay_kaydi()]  # mobil Onaylar ekranı dolu açılsın
    handle = api.handler(fx.handler(fx.make_app(fx.YONETICI)))
    bad = []
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])
        ctx = b.new_context(viewport={'width': 1440, 'height': 1000})
        ctx.route('**/*', handle)
        for e in ik.ADRESLER:
            p = ctx.new_page()
            name = e['dosya']
            p.on('pageerror', lambda x, n=name: bad.append((n, 'sayfa', str(x)[:300])))
            p.on('console', lambda m, n=name: bad.append((n, 'konsol', m.text[:300])) if m.type == 'error' else None)
            p.on('request', lambda r, n=name: bad.append((n, 'dis', r.url[:120])) if not r.url.startswith((fx.BASE, 'data:', 'blob:')) else None)
            p.on('response', lambda r, n=name: bad.append((n, r.status, r.url[:120])) if r.status >= 400 else None)
            p.goto(fx.BASE + ik.TABAN + '/' + e['adres'])
            # wait_for_function ilk yoklamadan sonra sayfada eval çalıştırır; ekranın CSP'si (doğru olarak) engeller. Buradan yoklanır.
            for _ in range(150):
                if p.evaluate('document.body.innerText.length') > 200:
                    break
                p.wait_for_timeout(100)
            else:
                bad.append((name, 'bos', p.inner_text('body')[:200]))
            p.wait_for_timeout(150)
            if p.locator('.bky-ornek-veri').is_visible() == (name in ik.BAGLI):
                bad.append((name, 'isaret', 'Örnek veri işareti yalnız gerçek veriye bağlı olmayan ekranda görünmeli'))
            text = p.inner_text('body')
            if '{{' in text or '[object Object]' in text:
                bad.append((name, 'metin', 'çözülmemiş şablon'))
            for href in p.eval_on_selector_all('a[href]', 'a=>a.map(x=>x.href)'):
                path = href.split('#')[0].split('?')[0]
                if '.dc.html' in path and path.rsplit('/', 1)[1][:-8] not in ik.DOSYA_ADRES or 'claude.ai' in path:
                    bad.append((name, 'baglanti', href))
            if '--gorsel' in sys.argv:
                p.screenshot(path=sys.argv[-1] + '/' + name + '.png')
            p.close()
        for x in bad:
            print(x)
        assert not bad, len(bad)
        # Menü bağlantısı gerçek tıklamayla modülün kendi adresinde açılır.
        p = ctx.new_page()
        p.goto(fx.BASE + ik.TABAN + '/ik-paneli')
        p.wait_for_selector('nav a[href]')
        p.locator('nav a', has_text='İzin Takvimi').first.click()
        p.wait_for_url(fx.BASE + '/insan-kaynaklari/izin-takvimi*')
        b.close()
    print('PASS')


if __name__ == '__main__':
    main()
