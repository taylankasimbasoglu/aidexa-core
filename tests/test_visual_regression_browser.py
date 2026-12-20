"""EXA-63 / DS-06 (aşama 1): görsel regresyon. Sentetik fixture; gerçek HTTP/Keycloak/Postgres ve canlı DSN yok.

Ekran x genişlik x tema için tam sayfa PNG alınır ve tests/visual/baseline/<ekran>-<genişlik>-<tema>.png ile karşılaştırılır.
- Fark oranı (değişen piksel / toplam) <= %0,1 ise PASS; üstü FAIL.
- Temel görüntü yoksa SKIP (ayrı raporlanır, PASS sayılmaz). Temel görüntüler kullanıcı onaylı karar numarasıyla üretilir.
- Temel üretimi: VISUAL_UPDATE=1 ve VISUAL_DECISION=<karar no> birlikte verilmelidir; yoksa üretim reddedilir.
"""
import io
import os
import sys
from pathlib import Path

from PIL import Image, ImageChops

sys.path.insert(0, str(Path(__file__).resolve().parent))
from playwright.sync_api import sync_playwright  # noqa: E402
import portal_v10_fixture as fx  # noqa: E402

BASELINE_DIR = fx.ROOT / 'tests/visual/baseline'
WIDTHS = [1440, 1150, 768, 390]
THEMES = {'acik': None, 'portal-night': 'night'}  # None: varsayılan açık tema (data-theme yok)
THRESHOLD = 0.001
PORTAL = fx.PORTAL
ADMIN_EXTRA = {
    '/admin': lambda r: r.fulfill(status=200, content_type='text/html', body=(PORTAL / 'admin.html').read_text(encoding='utf-8')),
    '/portal-admin-v128/admin.js': lambda r: r.fulfill(status=200, content_type='text/javascript', body=(PORTAL / 'admin.js').read_bytes()),
    '/portal-admin-v128/admin.css': lambda r: r.fulfill(status=200, content_type='text/css', body=(PORTAL / 'admin.css').read_bytes()),
    '/portal-v127/ui.css': lambda r: r.fulfill(status=200, content_type='text/css', body=(PORTAL / 'ui.css').read_bytes()),
}


def _collapse(page):
    page.click('#toggle')
    page.wait_for_timeout(200)


def _flyout(page):
    _collapse(page)
    page.hover('.groupbutton[data-group]')
    page.wait_for_timeout(200)


# (ekran, yol, hazırlık, ek yönlendirme). /tasarim-yonetimi, bileşen kataloğu ve /personel sekmeleri
# için sentetik fixture yolu henüz yok; sonraki dilimde eklenecek.
SCREENS = [
    ('panel', '/panel', None, None),
    ('panel-daraltilmis', '/panel', _collapse, None),
    ('panel-flyout', '/panel', _flyout, None),
    ('admin', '/admin', None, ADMIN_EXTRA),
]


def capture(browser, path, width, theme, prepare=None, extra=None):
    ctx = fx.make_context(fx.default_grants(), admin=bool(extra))
    page = browser.new_page(viewport={'width': width, 'height': 900}, reduced_motion='reduce')
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    try:
        page.route(fx.BASE + '/**', fx.make_handler(ctx, [], extra=extra))
        page.goto(fx.BASE + path)
        page.wait_for_selector('#nav .navbutton' if not extra else 'body')
        if prepare:
            prepare(page)
        if theme:
            page.evaluate("t=>document.documentElement.setAttribute('data-theme', t)", theme)
        page.wait_for_timeout(300)
        if errors:
            raise AssertionError(f'sayfa hatası {path}: {errors}')
        return page.screenshot(animations='disabled', caret='hide', full_page=True)
    finally:
        page.close()


def diff_ratio(png_bytes, baseline_path):
    got = Image.open(io.BytesIO(png_bytes)).convert('RGB')
    want = Image.open(baseline_path).convert('RGB')
    if got.size != want.size:
        return 1.0
    changed = ImageChops.difference(got, want).convert('L').point(lambda v: 255 if v else 0).histogram()[255]
    return changed / (got.size[0] * got.size[1])


def run():
    update = os.getenv('VISUAL_UPDATE') == '1'
    if update and not os.getenv('VISUAL_DECISION'):
        raise SystemExit('VISUAL_UPDATE=1 için VISUAL_DECISION (kullanıcı onaylı karar no) zorunlu')
    BASELINE_DIR.mkdir(parents=True, exist_ok=True)
    rows, failed = [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None, args=['--no-sandbox'])
        try:
            for name, path, prepare, extra in SCREENS:
                for width in WIDTHS:
                    for tname, theme in THEMES.items():
                        fn = f'{name}-{width}-{tname}.png'
                        png = capture(browser, path, width, theme, prepare, extra)
                        target = BASELINE_DIR / fn
                        if update:
                            target.write_bytes(png)
                            rows.append((fn, 'GÜNCELLENDİ', '-'))
                        elif not target.exists():
                            rows.append((fn, 'SKIP', 'temel görüntü yok'))
                        else:
                            ratio = diff_ratio(png, target)
                            ok = ratio <= THRESHOLD
                            rows.append((fn, 'PASS' if ok else 'FAIL', f'{ratio:.5f}'))
                            if not ok:
                                failed.append(fn)
        finally:
            browser.close()
    for fn, status, detail in rows:
        print(f'{status:12} {fn} {detail}')
    counts = {s: sum(1 for r in rows if r[1] == s) for s in ('PASS', 'FAIL', 'SKIP', 'GÜNCELLENDİ')}
    print('ÖZET', counts)
    assert not failed, f'görsel fark eşiği aşıldı: {failed}'


if __name__ == '__main__':
    run()
