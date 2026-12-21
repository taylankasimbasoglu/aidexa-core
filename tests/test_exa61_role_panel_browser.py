"""EXA-61 / DS-04 rol paneli yuvasi tarayici testi (karar 566ba920). Sentetik fixture; canli veri yok."""
import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from playwright.sync_api import sync_playwright  # noqa: E402
import portal_v10_fixture as fx  # noqa: E402

RESULTS = []


def record(name, status, detail=''):
    RESULTS.append((name, status, detail))
    print(f'{status:6} {name} {detail}'.rstrip())


def open_summary(browser, role_panel, marker):
    ctx = fx.make_context(fx.default_grants(), admin=False)
    g0 = ctx['catalog'][0]
    if marker is not None:
        g0['role_panel'] = copy.deepcopy(marker)
    gpath = '/' + (g0.get('path') or g0['id'])
    bctx = browser.new_context(viewport={'width': 1440, 'height': 900}, reduced_motion='reduce')
    bctx.route(fx.BASE + '/**', fx.make_handler(ctx, []))
    page = bctx.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(fx.BASE + gpath)
    page.wait_for_selector('[data-role-slot]')
    return page, errors


def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=None, args=['--no-sandbox'])
        try:
            # 1) Bos durum: yuva ilk ekranda, bos panel SVG simgeli.
            page, errors = open_summary(browser, None, None)
            first = page.evaluate("()=>{const s=document.querySelector('[data-role-slot]');const k=document.querySelector('.kpis');return s.compareDocumentPosition(k)&Node.DOCUMENT_POSITION_FOLLOWING?'slot-first':'kpi-first'}")
            record('yuva-ilk-ekran', 'PASS' if first == 'slot-first' else 'FAIL', first)
            empty = page.locator('[data-role-slot] .statebox[data-state="empty"]')
            ok_empty = empty.count() == 1 and empty.locator('.stateico svg').count() == 1
            record('bos-durum-simgeli', 'PASS' if ok_empty else 'FAIL')
            page.close()

            # 2) Veri sozlesmesi: kartlar gelir, baglanti kartlari link olur.
            data = {'title': 'İSG rol paneli', 'items': [{'title': 'Açık kayıt', 'value': 3, 'url': '/'}, {'title': 'Bekleyen', 'value': 1}]}
            page, errors = open_summary(browser, None, data)
            cards = page.locator('[data-role-slot] .roleitem').count()
            links = page.locator('[data-role-slot] a.roleitem').count()
            record('veri-kartlari', 'PASS' if cards == 2 and links == 1 else 'FAIL', f'cards={cards} links={links}')
            page.close()

            # 3) Yetkisiz durum.
            page, errors = open_summary(browser, None, {'denied': True})
            denied = page.locator('[data-role-slot] .statebox[data-state="denied"]').count()
            record('yetkisiz-durum', 'PASS' if denied == 1 else 'FAIL')
            record('sayfa-hatasi', 'PASS' if not errors else 'FAIL', '; '.join(errors)[:120])
            page.close()
        finally:
            browser.close()
    failed = [r for r in RESULTS if r[1] == 'FAIL']
    print(f'SUMMARY total={len(RESULTS)} fail={len(failed)}')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(run())
