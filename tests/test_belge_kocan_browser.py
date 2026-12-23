"""EXA-74 · Belge Koçan Yönetimi: 66 ekran gerçek tarayıcıda, prototiple birebir (K-94) ve portal CSP'si altında.

Her ekran masaüstü (1440) ve mobil (390) genişlikte iki kez açılır:
1. Canlı modül: gerçek portal_backend + belge_kocan (CSP etkin, /belge-kocan/<ekran>).
2. Referans: tuvaldeki prototip motoru (tests/fixtures/belge_kocan_prototip/runtime.js) aynı ekran dosyalarıyla.
Tam sayfa görüntüler karşılaştırılır; fark oranı (değişen piksel / toplam) <= %0,1 olmalıdır. Canlı sayfadaki
"Örnek veri" işareti karşılaştırma dışında tutulur. Ayrıca: sayfa hatası ve CSP ihlali olmamalı, ekranlar arası
bağlantılar kısa adrese gitmeli, yazdırma için yalnız iki sabit A4 stili çalışabilmeli.
Sentetik düzen: gerçek HTTP/Keycloak/Postgres/canlı DSN yok; dış adreslere (Google Fonts) çıkılmaz.
"""
import io
import json
import os
import sys
from pathlib import Path

from PIL import Image, ImageChops

sys.path.insert(0, str(Path(__file__).resolve().parent))
import belge_kocan_fixture as fx  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

ROOT = fx.ROOT
EKRANLAR = ROOT / 'portal/belge_kocan/ekranlar'
STATIK = ROOT / 'portal/belge_kocan/static'
PROTOTIP = ROOT / 'tests/fixtures/belge_kocan_prototip'
ADRESLER = json.loads((ROOT / 'portal/belge_kocan/adresler.json').read_text(encoding='utf-8'))
# Yerel hata ayıklama için tek ekran: BKY_EKRAN=Kullanimlar (CI'da verilmez; 66 ekranın tamamı çalışır).
if os.environ.get('BKY_EKRAN'):
    ADRESLER = [e for e in ADRESLER if e['dosya'] == os.environ['BKY_EKRAN']]
WIDTHS = {1440: 900, 390: 844}
THRESHOLD = 0.001
FONT_CSS = '\n'.join(l.replace('url(fonts/', 'url(%s/portal-v127/belge-kocan/fonts/' % fx.BASE)
                     for l in (STATIK / 'bky.css').read_text(encoding='utf-8').splitlines() if l.startswith('@font-face'))


def reference_handler():
    """Tuval prototipi: ekran dosyası doğrudan sayfa olarak açılır, ./support.js = Preact + prototip motoru."""
    support = (STATIK / 'preact.min.js').read_bytes() + b'\n' + (PROTOTIP / 'runtime.js').read_bytes()

    def handle(route):
        url = route.request.url
        if url.startswith('https://fonts.googleapis.com/'):
            return route.fulfill(status=200, content_type='text/css', body=FONT_CSS)
        if not url.startswith(fx.BASE):
            return route.fulfill(status=404, body='')
        path = url[len(fx.BASE):].split('?')[0]
        if path == '/prototip/support.js':
            return route.fulfill(status=200, content_type='text/javascript', body=support)
        if path.startswith('/prototip/') and path.endswith('.dc.html'):
            f = EKRANLAR / path[len('/prototip/'):]
            if f.is_file():
                return route.fulfill(status=200, content_type='text/html', body=f.read_bytes())
        if path.startswith('/portal-v127/belge-kocan/'):
            f = STATIK / path[len('/portal-v127/belge-kocan/'):]
            if f.is_file():
                ct = {'.png': 'image/png', '.woff2': 'font/woff2'}.get(f.suffix, 'application/octet-stream')
                return route.fulfill(status=200, content_type=ct, body=f.read_bytes())
        return route.fulfill(status=404, body='')
    return handle


def settle(page):
    page.wait_for_function("() => { const r = document.getElementById('bky-root'); return r && r.childElementCount > 0; }",
                           timeout=30000)
    page.evaluate('() => document.fonts.ready')
    page.wait_for_load_state('networkidle')
    page.wait_for_timeout(400)


def shot(page, hide=None):
    png = page.screenshot(full_page=True, animations='disabled', caret='hide')
    img = Image.open(io.BytesIO(png)).convert('RGB')
    if hide:
        img.paste((0, 0, 0), hide)
    return img


def ratio(a, b):
    if a.size != b.size:
        return 1.0, 'boyut farklı %s / %s' % (a.size, b.size)
    diff = ImageChops.difference(a, b).convert('L').point(lambda v: 255 if v > 0 else 0)
    return sum(1 for v in diff.getdata() if v) / (a.size[0] * a.size[1]), ''


def main():
    app = fx.make_app(fx.GRANTED)
    failures = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox', '--font-render-hinting=none'])
        for width, height in WIDTHS.items():
            live_ctx = b.new_context(viewport={'width': width, 'height': height}, device_scale_factor=1)
            live_ctx.route('**/*', fx.handler(app))
            ref_ctx = b.new_context(viewport={'width': width, 'height': height}, device_scale_factor=1)
            ref_ctx.route('**/*', reference_handler())
            for e in ADRESLER:
                name, adres = e['dosya'], e['adres']
                live = live_ctx.new_page(); errors = []
                live.on('pageerror', lambda err, n=name: errors.append('%s: %s' % (n, err)))
                live.on('console', lambda m, n=name: errors.append('%s: %s' % (n, m.text))
                        if m.type == 'error' or 'Content Security Policy' in m.text else None)
                live.goto(fx.BASE + '/belge-kocan/' + adres)
                settle(live)
                badge = live.locator('.bky-ornek-veri').bounding_box()
                hide = None
                if badge:
                    sy = live.evaluate('() => window.scrollY')
                    hide = (int(badge['x']) - 1, int(badge['y'] + sy) - 1,
                            int(badge['x'] + badge['width']) + 2, int(badge['y'] + sy + badge['height']) + 2)
                # Rozet position:fixed; tam sayfa görüntüde ilk görünüm konumunda kalır.
                img_live = shot(live, hide)
                ref = ref_ctx.new_page()
                ref.goto(fx.BASE + '/prototip/%s.dc.html' % name)
                settle(ref)
                img_ref = shot(ref, hide)
                r, why = ratio(img_live, img_ref)
                if r > THRESHOLD:
                    failures.append('%s @%d: fark %.4f%% %s' % (name, width, r * 100, why))
                    img_live.save('/tmp/bky-%s-%d-canli.png' % (name, width)); img_ref.save('/tmp/bky-%s-%d-prototip.png' % (name, width))
                failures.extend(errors)
                live.close(); ref.close()
                print('%-34s %4d  fark %.4f%%' % (name, width, r * 100), flush=True)
            live_ctx.close(); ref_ctx.close()

        # Ekranlar arası bağlantılar kısa adrese gider; prototip adı adres çubuğunda görünmez.
        ctx = b.new_context(viewport={'width': 1440, 'height': 900}); ctx.route('**/*', fx.handler(app))
        p = ctx.new_page()
        p.goto(fx.BASE + '/belge-kocan/kullanimlar'); settle(p)
        # Menü grubu kapalı olabilir; bağlantıya kullanıcı tıklaması gibi basılır (aynı olay işleyicisi).
        p.evaluate("() => document.querySelector('a[href$=\"Taleplerim.dc.html\"]').click()")
        p.wait_for_function("() => location.pathname === '/belge-kocan/taleplerim'"); settle(p)
        if 'dc.html' in p.url:
            failures.append('bağlantı kısa adrese gitmedi: ' + p.url)
        # Betikle kurulan prototip adresi (X.dc.html) sunucuda kısa adrese yönlenir: test_belge_kocan.py.
        # Yazdırma: yalnız iki sabit A4 stili uygulanabilir, başka satır içi stil engellenir (CSP).
        allowed = p.evaluate("""() => ['@page{size:A4 portrait;margin:0}', '@page{size:A4 landscape;margin:0}', 'body{color:red}']
            .map(t => { const s = document.createElement('style'); s.textContent = t; document.head.appendChild(s);
                        const ok = !!s.sheet; s.remove(); return ok; })""")
        if allowed != [True, True, False]:
            failures.append('yazdırma stili CSP sonucu beklenmedik: %s' % allowed)
        # Görevlerim seçili role göre açılır (K-89).
        p.evaluate("() => localStorage.setItem('bky_rol', JSON.stringify({yapi: 'tem', rol: 'tm'}))")
        p.goto(fx.BASE + '/belge-kocan/gorevlerim'); settle(p)
        # Rol değiştirme ve yeni sekmede açma göreli adres kurar; Görevlerim'de /belge-kocan/ altında çözülmeli
        # (denetim bulgusu 1: kökte /Baslangic_X.dc.html olup 404 veriyordu; kök artık Görevlerim'e yönlenir).
        rel = p.evaluate("() => new URL('Baslangic_Denetmen.dc.html', location.href).pathname")
        if rel != '/belge-kocan/Baslangic_Denetmen.dc.html':
            failures.append('göreli ekran adresi yanlış çözüldü: ' + rel)
        if 'Temsilci' not in p.title() and 'Temsilci' not in p.locator('body').inner_text()[:4000]:
            failures.append('Görevlerim seçili role göre açılmadı')
        ctx.close(); b.close()

    if failures:
        print('\n'.join(['HATA: ' + f for f in failures]))
        raise SystemExit(1)
    print('TAMAM: %d ekran x %d genişlik prototiple birebir, CSP ihlali yok' % (len(ADRESLER), len(WIDTHS)))


if __name__ == '__main__':
    main()
