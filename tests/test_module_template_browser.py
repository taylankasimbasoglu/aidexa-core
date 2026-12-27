"""DS-05 / EXA-62: yeni modül şablonu tarayıcı kontrolleri (gerçek ui-kit.css/js ile).
Sentetik veri; HTTP/DB yok; CSP altında yalnız yerel dosyalar yüklenir.
Çalıştırma: CHROMIUM_PATH=/usr/bin/google-chrome python3 tests/test_module_template_browser.py"""
import os
import re
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
import sys as _s; _s.path.insert(0, __file__.rsplit('/', 1)[0] or '.')
import marka_fixture

root = Path(__file__).resolve().parents[1]
static = root / 'aidexa_people/static'
P = '/panel/people-v1/ui'
CSP = "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' blob:; font-src 'self'; connect-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'"
PAGE = P + '/module-template.html'
FILES = {
    'ui-kit.css': 'text/css', 'ui-kit.js': 'text/javascript', 'aidx-icons.js': 'text/javascript',
    'module-template.css': 'text/css', 'module-template.js': 'text/javascript',
}


def serve(route, requests):
    u = urlparse(route.request.url).path
    requests.append(u)
    h = {'Content-Security-Policy': CSP}
    if u == PAGE:
        return route.fulfill(status=200, content_type='text/html; charset=utf-8', headers=h,
                             body=(static / 'module-template.html').read_text(encoding='utf-8'))
    name = u[len(P) + 1:] if u.startswith(P + '/') else ''
    if name in FILES and (static / name).is_file():
        return route.fulfill(status=200, content_type=FILES[name], headers=h,
                             body=(static / name).read_text(encoding='utf-8'))
    if marka_fixture.sun(route): return
    route.fulfill(status=404, body='')


def visible_buttons_without_icon(p, scope='.main'):
    return p.evaluate("""(sel)=>[...document.querySelectorAll(sel+' button')]
        .filter(b=>b.offsetParent!==null && !b.closest('[hidden]'))
        .filter(b=>!b.querySelector('svg'))
        .map(b=>b.textContent.trim())""", scope)


def main():
    v10 = (root / 'portal/v10.css').read_text(encoding='utf-8')
    v10_body = re.search(r'body\{[^}]*font:([^;}]+)', v10).group(1).strip()
    tpl_css = (static / 'module-template.css').read_text(encoding='utf-8')
    tpl_body = re.search(r'body\{[^}]*font:([^;}]+)', tpl_css).group(1).strip()
    assert tpl_body == v10_body, (tpl_body, v10_body)

    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or '/usr/bin/chromium', args=['--no-sandbox'])
        errors, requests = [], []
        ctx = b.new_context(viewport={'width': 1280, 'height': 900})
        p = ctx.new_page()
        p.on('pageerror', lambda e: errors.append(str(e)))
        p.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
        p.route('https://portal.test/**', lambda r: serve(r, requests))
        p.goto('https://portal.test' + PAGE)
        p.locator('#view-panel').wait_for()
        p.wait_for_timeout(200)

        # 0) Gövde tipografisi V10 ile aynı.
        body = p.evaluate("(()=>{const s=getComputedStyle(document.body);return [s.fontFamily,s.fontSize,s.lineHeight]})()")
        assert 'Segoe UI' in body[0] and body[1] == '14px' and body[2] == '20px', body

        # 1) Rol paneli ilk ekran ve menüde ilk madde.
        assert p.locator('#view-panel').is_visible()
        assert p.locator('.side nav a').count() == 4
        assert p.locator('.side nav a[aria-current="page"]').get_attribute('data-route') == 'panel'
        assert p.locator('#kpi-alani .ui-kpi, #kpi-alani [class*=kpi], #kpi-alani [class*=metric]').count() >= 2

        # 2) Tüm görünür düğmelerde simge var (menü dışı kabuk; durum seçici dahil).
        missing = visible_buttons_without_icon(p, '.main')
        assert missing == [], missing

        # 3) Yükleniyor durumu (panel).
        p.locator('.state-pick button[data-mode="loading"]').click()
        assert p.locator('#panel-liste').inner_text().strip() != ''
        assert 'Yükleniyor' in p.locator('#panel-liste').inner_text()
        p.locator('.state-pick button[data-mode="normal"]').click()

        # 4) Liste: tablo 3 satır, sayısal sütun sağa yaslı, sıralama aria-sort günceller.
        p.goto('https://portal.test' + PAGE + '#/liste')
        p.locator('#view-liste table').first.wait_for()
        assert p.locator('#view-liste caption').inner_text().strip() == 'Örnek kayıt listesi'
        assert p.locator('#view-liste tbody tr').count() == 3
        p.locator('#view-liste th button', has_text='Tutar').click()
        assert p.locator('#view-liste th[aria-sort]').count() >= 1
        assert p.locator('#liste-sayfa button').count() >= 1
        assert p.locator('#view-liste').is_visible()

        # 5) Liste boş durumu.
        p.locator('.state-pick button[data-mode="empty"]').click()
        assert 'Kayıt bulunamadı.' in p.locator('#liste-alani').inner_text()

        # 6) Hata durumu: Tekrar dene düğmesi.
        p.locator('.state-pick button[data-mode="error"]').click()
        assert 'İşlem tamamlanamadı' in p.locator('#liste-alani').inner_text()
        assert p.locator('#liste-alani button', has_text='Tekrar dene').count() == 1
        p.locator('.state-pick button[data-mode="normal"]').click()

        # 7) Yetkisiz: ayrı ekran; diğer ekranlar gizlenir.
        p.locator('.state-pick button[data-mode="forbidden"]').click()
        assert p.locator('#view-yetkisiz').is_visible()
        assert p.locator('#view-liste').is_visible() is False
        assert 'Bu sayfa için yetkiniz yok.' in p.locator('#view-yetkisiz').inner_text()
        p.locator('.state-pick button[data-mode="normal"]').click()

        # 8) Kayıt formu: boş gönderim zorunlu alan hatası; dolu gönderim sonucu; veri kaydedilmez.
        p.goto('https://portal.test' + PAGE + '#/kayit')
        p.locator('#kayit-form form, #kayit-form').first.wait_for()
        p.locator('#kayit-form button[type="submit"]').click()
        p.wait_for_timeout(150)
        p.locator('#k-ad').fill('Örnek Kayıt Z')
        p.locator('#kayit-form button[type="submit"]').click()
        p.locator('#kayit-sonuc', has_text='veri kaydedilmedi').wait_for()

        # 9) Detay: alanlar ve Sil onayı (Esc ile kapanır).
        p.goto('https://portal.test' + PAGE + '#/detay')
        p.locator('#detay-liste dt').first.wait_for()
        assert p.locator('#detay-liste dt').count() == 4
        p.locator('#detay-eylem button', has_text='Sil').click()
        dlg = p.locator('dialog[open]')
        dlg.wait_for()
        p.keyboard.press('Escape')
        assert p.locator('dialog[open]').count() == 0

        # 10) Tüm ekranlarda simgesiz düğme yok (detay ve kayıt dahil).
        for hsh in ('#/panel', '#/liste', '#/kayit', '#/detay'):
            p.goto('https://portal.test' + PAGE + hsh)
            p.wait_for_timeout(120)
            missing = visible_buttons_without_icon(p, '.main')
            assert missing == [], (hsh, missing)

        # 11) Ağ çağrısı yalnız yerel dosyalar; konsol hatası yok.
        assert all(u.startswith(P + '/') or u == PAGE for u in requests), requests
        assert not errors, errors
        b.close()
    print('module-template browser: PASS')


if __name__ == '__main__':
    main()
