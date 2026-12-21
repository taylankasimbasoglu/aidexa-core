"""EXA-63 / DS-06 klavye akışı: sol menü modül düğmesi, flyout açma (Enter), ok tuşlarıyla flyout içinde gezinme, Escape ile kapatma.

Yalnız sentetik fixture (portal_v10_fixture); gerçek HTTP/Keycloak/Postgres ve canlı DSN yok.
Sağ ok ile flyout açma (EXA-61, PR #109) gerçek test olarak koşar.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from playwright.sync_api import sync_playwright  # noqa: E402
import portal_v10_fixture as fx  # noqa: E402

RESULTS = []


def record(name, status, detail=''):
    RESULTS.append((name, status, detail))
    print(f'{status:6} {name} {detail}'.rstrip())


def run():
    ctx = fx.make_context(fx.default_grants(), admin=False)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=None, args=['--no-sandbox'])
        try:
            # Yollar baglam duzeyinde: Enter ile acilan modul sekmesi de sentetik fixture'dan yuklenir.
            bctx = browser.new_context(viewport={'width': 1440, 'height': 900}, reduced_motion='reduce')
            bctx.route(fx.BASE + '/**', fx.make_handler(ctx, []))
            page = bctx.new_page()
            errors = []
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.goto(fx.BASE + '/panel')
            page.wait_for_selector('.groupbutton[data-group]')

            # 1) Odak halkası: klavye ile odaklanan modül düğmesi görünür odak göstergesi taşır.
            gb = '.groupbutton[data-group]'
            page.focus(gb)
            page.keyboard.press('Tab')
            page.keyboard.press('Shift+Tab')
            ring = page.evaluate("(s)=>{const c=getComputedStyle(document.querySelector(s));return [c.outlineStyle,c.boxShadow]}", gb)
            ok = ring[0] != 'none' or ring[1] != 'none'
            record('odak-halkasi', 'PASS' if ok else 'FAIL', f'outline={ring[0]} shadow={ring[1][:40]}')

            # 2) Enter ile flyout açılır (aria-expanded true), ok aşağı ile flyout içine odak gider.
            # EXA-61 karar cd52fe0f: Enter ana modul sayfasini acar (yeni sekme); flyout ok tusu ile acilir.
            want = '/' + (fx.CATALOG[0].get('path') or fx.CATALOG[0]['id'])
            with page.context.expect_page() as popup_info:
                page.keyboard.press('Enter')
            popup = popup_info.value
            try:
                popup.wait_for_url('**' + want, timeout=3000)
                popup_ok = True
            except Exception:
                popup_ok = popup.url.endswith(want)
            record('enter-modul-sayfasi', 'PASS' if popup_ok else 'FAIL', popup.url)
            page.bring_to_front()
            page.focus(gb)
            page.keyboard.press('ArrowRight')
            page.wait_for_timeout(150)
            flyout_open = page.evaluate("(s)=>document.querySelector(s).getAttribute('aria-expanded')", gb)
            record('sag-ok-flyout-acar', 'PASS' if flyout_open == 'true' else 'FAIL', f'aria-expanded={flyout_open}')

            page.keyboard.press('ArrowDown')
            inside = page.evaluate("()=>!!document.activeElement.closest('#moduleFlyout')")
            record('ok-asagi-flyout-icine', 'PASS' if inside else 'FAIL', f'focus_in_flyout={inside}')

            # 3) Escape flyout'u kapatır ve odağı modül düğmesine geri verir.
            page.keyboard.press('Escape')
            page.wait_for_timeout(150)
            closed = page.evaluate("()=>{const f=document.getElementById('moduleFlyout');return !f||f.hidden||getComputedStyle(f).display==='none'||!f.children.length}")
            record('escape-kapatir', 'PASS' if closed else 'FAIL')

            # 4) Sağ ok ile aç, sol ok ile kapat (EXA-61, PR #109, main 51989b1).
            page.focus(gb)
            page.keyboard.press('ArrowRight')
            page.wait_for_timeout(150)
            right_open = page.evaluate("(s)=>document.querySelector(s).getAttribute('aria-expanded')", gb)
            record('sag-ok-flyout-acar', 'PASS' if right_open == 'true' else 'FAIL', f'aria-expanded={right_open}')
            page.keyboard.press('ArrowLeft')
            page.wait_for_timeout(150)
            left_closed = page.evaluate("(s)=>document.querySelector(s).getAttribute('aria-expanded')", gb)
            record('sol-ok-flyout-kapatir', 'PASS' if left_closed != 'true' else 'FAIL', f'aria-expanded={left_closed}')

            if errors:
                record('sayfa-hatasi', 'FAIL', str(errors)[:200])
        finally:
            browser.close()
    counts = {s: sum(1 for r in RESULTS if r[1] == s) for s in ('PASS', 'FAIL', 'SKIP')}
    print('ÖZET', counts)
    assert counts['FAIL'] == 0, [r for r in RESULTS if r[1] == 'FAIL']


if __name__ == '__main__':
    run()
