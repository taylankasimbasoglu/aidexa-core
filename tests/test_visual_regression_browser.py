"""EXA-63 / DS-06 (aşama 1): görsel regresyon. Sentetik fixture; gerçek HTTP/Keycloak/Postgres ve canlı DSN yok.

Ekran x genişlik x tema için tam sayfa PNG alınır ve tests/visual/baseline/<ekran>-<genişlik>-<tema>.png ile karşılaştırılır.
- Fark oranı (değişen piksel / toplam) <= %0,1 ise PASS; üstü FAIL.
- Temel görüntü yoksa SKIP (ayrı raporlanır, PASS sayılmaz). Temel görüntüler kullanıcı onaylı karar numarasıyla üretilir.
- Temel üretimi: VISUAL_UPDATE=1 ve VISUAL_DECISION=<karar no> birlikte verilmelidir; yoksa üretim reddedilir.
"""
import io
import json
import os
import sys
from pathlib import Path

from PIL import Image, ImageChops

sys.path.insert(0, str(Path(__file__).resolve().parent))
from playwright.sync_api import sync_playwright  # noqa: E402
import portal_v10_fixture as fx  # noqa: E402
sys.path.insert(0, str(fx.ROOT))

BASELINE_DIR = fx.ROOT / 'tests/visual/baseline'
WIDTHS = [1440, 1150, 768, 390]
THEMES = {'acik': None}  # KAR-031 (22.12.2026): tek açık tema; koyu tema (portal-night) kaldırıldı
THRESHOLD = 0.001
PORTAL = fx.PORTAL
ADMIN_EXTRA = {
    '/admin': lambda r: r.fulfill(status=200, content_type='text/html', body=(PORTAL / 'admin.html').read_text(encoding='utf-8')),
    '/portal-admin-v128/admin.js': lambda r: r.fulfill(status=200, content_type='text/javascript', body=(PORTAL / 'admin.js').read_bytes()),
    '/portal-admin-v128/admin.css': lambda r: r.fulfill(status=200, content_type='text/css', body=(PORTAL / 'admin.css').read_bytes()),
    '/portal-v127/ui.css': lambda r: r.fulfill(status=200, content_type='text/css', body=(PORTAL / 'ui.css').read_bytes()),
}


def _collapse(page):
    page.hover('.mrk'); page.click('#toggle')
    page.wait_for_timeout(200)


def _flyout(page):
    _collapse(page)
    page.hover('.groupbutton[data-group]')
    page.wait_for_timeout(200)


STATIC = fx.ROOT / 'aidexa_people/static'
UI = '/panel/people-v1/ui/'
API = '/panel/people-v1'
CTYPES = {'.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css'}


def _static(names):
    """Statik dosyaları /panel/people-v1/ui/<ad> yoluna sunar (Flask asset kuralının sentetik karşılığı)."""
    out = {}
    for name in names:
        data = (STATIC / name).read_bytes()
        ct = CTYPES[Path(name).suffix]
        out[UI + name] = (lambda d, c: (lambda r: r.fulfill(status=200, content_type=c, body=d)))(data, ct)
    return out


def _json(fn):
    return lambda r: r.fulfill(status=200, content_type='application/json', body=json.dumps(fn(r), default=str))


def _theme_api():
    """Tema sayfası için sahte API. Katalog ve doğrulama raporu gerçek Theme sınıfından (veritabanı yok) üretilir."""
    from aidexa_people.theme import Theme
    from aidexa_people.theme_logo import LIMITS
    theme = Theme(store=None)
    catalog = theme.catalog()

    def preview(r):
        body = r.request.post_data_json or {}
        scope = body.get('scope', 'v10')
        return {'area': 'color', 'scope': scope, 'report': theme.check('color', scope, body.get('overrides') or {})}

    api = {
        API + '/admin/context': _json(lambda r: {'subject': {}, 'csrf': fx.CSRF}),
        API + '/admin/theme': _json(lambda r: {'items': [], 'active': [], 'catalog': catalog}),
        API + '/admin/theme/logo': _json(lambda r: {'active': None, 'items': [], 'factory': {'sha256': '0' * 64, 'bytes': 0}, 'limits': LIMITS}),
        API + '/admin/theme/audit': _json(lambda r: {'items': []}),
        API + '/admin/theme/preview': _json(preview),
        API + '/me/theme': _json(lambda r: {'effective': [], 'options': []}),
    }
    api.update(_static(['theme-admin.js', 'theme-admin.css', 'theme-panel.mjs', 'theme-panel-api.mjs', 'ui-kit.css', 'ui-kit.js']))
    api[API + '/admin/theme-ui'] = lambda r: r.fulfill(status=200, content_type='text/html', body=(STATIC / 'theme-admin.html').read_text(encoding='utf-8'))
    return api


def _personnel_api():
    """Personel ve organizasyon sayfası için sahte API: tamamen sentetik kişi ve birim verisi (gerçek veri yok)."""
    people = [
        {'subject': 'sentetik-1', 'first_name': 'Ayşe', 'last_name': 'Örnek', 'registry_no': 'S-0001', 'unit_id': 'u1', 'status': 'active', 'version': 1},
        {'subject': 'sentetik-2', 'first_name': 'Mehmet', 'last_name': 'Deneme', 'registry_no': 'S-0002', 'unit_id': 'u2', 'status': 'active', 'version': 1},
    ]
    units = [
        {'id': 'u1', 'code': 'GEN', 'name': 'Genel Merkez', 'parent_id': None, 'version': 1, 'active': True},
        {'id': 'u2', 'code': 'SAH', 'name': 'Saha Birimi', 'parent_id': 'u1', 'version': 1, 'active': True},
    ]
    unit_types = [{'id': 't1', 'code': 'MERKEZ', 'name': 'Merkez', 'active': True, 'version': 1}]
    titles = {'groups': [{'id': 'g1', 'name': 'Genel'}], 'items': [{'id': 'ti1', 'name': 'Uzman', 'group_id': 'g1', 'group_name': 'Genel', 'active': True, 'vehicle_use': False, 'version': 1}]}
    api = {
        '/organizasyon-yonetimi': lambda r: r.fulfill(status=200, content_type='text/html', body=(STATIC / 'management.html').read_text(encoding='utf-8')),
        API + '/admin/context': _json(lambda r: {'subject': {}, 'csrf': fx.CSRF}),
        API + '/admin/people': _json(lambda r: {'items': people}),
        API + '/admin/units': _json(lambda r: {'items': units}),
        API + '/admin/unit-types': _json(lambda r: {'items': unit_types}),
        API + '/admin/titles': _json(lambda r: titles),
        API + '/admin/directory-users': _json(lambda r: {'items': []}),
        API + '/admin/cities': _json(lambda r: {'cities': []}),
        API + '/admin/leave-requests': _json(lambda r: {'items': []}),
        API + '/admin/life-news': _json(lambda r: {'items': []}),
        API + '/admin/recognition': _json(lambda r: {'items': []}),
        API + '/admin/vehicle-notice': _json(lambda r: {'warnDays': 30, 'nearDays': 15, 'expireDays': 0, 'version': 1}),
    }
    api.update(_static(['management.js', 'management.css', 'aidx-icons.js', 'field-help-texts.js', 'searchable-select.js', 'ui-kit.js', 'ui-kit.css']))
    return api


PERSONNEL_EXTRA = _personnel_api()
CATALOG_EXTRA = _static(['design-catalog.html', 'design-catalog.js', 'design-catalog.css', 'tarih-secici.js', 'tarih-secici.css', 'bilesenler.js', 'bilesenler.css', 'ui-kit.js', 'ui-kit.css', 'aidx-icons.js'])  # EXA-100: sayfa stili de sunulur (önceki temel stilsizdi)
THEME_EXTRA = _theme_api()

# (ekran, yol, hazırlık, ek yönlendirme). /tasarim-yonetimi, bileşen kataloğu ve /organizasyon-yonetimi sekmeleri
# için sentetik fixture yolu henüz yok; sonraki dilimde eklenecek.
SCREENS = [
    ('panel', '/panel', None, None),
    ('panel-daraltilmis', '/panel', _collapse, None),
    ('panel-flyout', '/panel', _flyout, None),
    ('admin', '/admin', None, ADMIN_EXTRA),
    ('bilesen-katalogu', UI + 'design-catalog.html', None, CATALOG_EXTRA),
    ('kurallar-kitabi', UI + 'kurallar-kitabi.html', None, _static(['kurallar-kitabi.html', 'kurallar-kitabi.js', 'kurallar-kitabi.css', 'bilesenler.css', 'ui-kit.css'])),
    ('tasarim-yonetimi', API + '/admin/theme-ui', None, THEME_EXTRA),
    ('personel', '/organizasyon-yonetimi', None, PERSONNEL_EXTRA),  # EXA-121: eski /personel silindi; aynı dosyanın (management.html) kalan ekranı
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
        page.wait_for_load_state('networkidle')
        if theme:
            page.evaluate("t=>document.documentElement.setAttribute('data-theme', t)", theme)
        page.wait_for_timeout(300)
        if errors:
            raise AssertionError(f'sayfa hatası {path}: {errors}')
        # Logo, sayfa açılırken başka boyda da çizildiyse tarayıcı küçük hâlini o çizimden türetir ve kenarları koşudan koşuya değişir.
        # Aynı dosya son yerleşimde yeni adla bir kez yüklenir; tek boyda çizilir (eşik değişmez).
        page.evaluate("""async()=>{const r=[...document.images].filter(i=>i.naturalWidth&&/\\.png$/.test(i.src)),kare=()=>new Promise(f=>requestAnimationFrame(()=>requestAnimationFrame(f)));
          r.forEach(i=>i.src+='?son');await Promise.all(r.map(i=>i.decode()));await kare()}""")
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
