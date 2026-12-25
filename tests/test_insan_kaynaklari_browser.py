"""EXA-121 · İnsan Kaynakları Yönetimi: bütün ekranlar gerçek tarayıcıda, portalın güvenlik kuralı (CSP) altında.

Her ekran açılır; sayfa hatası, konsol hatası, CSP ihlali, dış adrese istek ve eksik dosya olmamalıdır.
Gerçek veriye bağlı ekranlar sentetik yönetici API'siyle açılır. Sol menüdeki her bağlantı modülün kendi kısa adresine gider. Gerçek HTTP/Keycloak/Postgres/canlı DSN yoktur.
"""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import ik_gercek_fixture as gf  # noqa: E402
import insan_kaynaklari_fixture as fx  # noqa: E402
import insan_kaynaklari as ik  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402


def main():
    handle = gf.Api(gf.KISILER).handler(fx.handler(fx.make_app(fx.YONETICI)))
    bad = []
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])
        ctx = b.new_context(viewport={'width': 1440, 'height': 1000})
        ctx.route('**/*', handle)
        for e in ik.ADRESLER:
            p = ctx.new_page()
            name = e['dosya']
            if name in ik.YONLENEN:  # modül kopyası yok: gerçek portal sayfasına yönlenir (aşağıda tıklamayla denenir)
                p.close()
                continue
            p.on('pageerror', lambda x, n=name: bad.append((n, 'sayfa', str(x)[:300])))
            p.on('console', lambda m, n=name: bad.append((n, 'konsol', m.text[:300])) if m.type == 'error' else None)
            p.on('request', lambda r, n=name: bad.append((n, 'dis', r.url[:120])) if not r.url.startswith((fx.BASE, 'data:', 'blob:')) else None)
            p.on('response', lambda r, n=name: bad.append((n, r.status, r.url[:120])) if r.status >= 400 else None)
            p.goto(fx.BASE + ik.TABAN + '/' + e['adres'])
            try:
                p.wait_for_function("document.body.innerText.length>200", timeout=15000)
            except Exception:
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
        # Benim Sayfam menüsü araya modül adresi girmeden gerçek sayfaya gider (eski adresin yönlenmesi: test_insan_kaynaklari).
        ctx.route(fx.BASE + '/benim-sayfam', lambda r: r.fulfill(status=200, content_type='text/html; charset=utf-8', body='<!doctype html><title>x</title><h1>Gerçek Benim Sayfam</h1>'))
        istek = []
        p.on('request', lambda r: istek.append(r.url[len(fx.BASE):]) if r.is_navigation_request() else None)
        p.locator('nav a', has_text='Benim Sayfam').first.click()
        p.wait_for_selector('text=Gerçek Benim Sayfam')
        assert istek == ['/benim-sayfam'], istek
        b.close()
    print('PASS')


if __name__ == '__main__':
    main()
