"""EXA-61 / DS-04 modul ozet sayfalari tarayici testi (karar cd52fe0f, e8bb5656).

Yalnız sentetik fixture (portal_v10_fixture); gercek HTTP/Keycloak/Postgres ve canli DSN yok.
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
    g0 = fx.CATALOG[0]
    gpath = '/' + (g0.get('path') or g0['id'])
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=None, args=['--no-sandbox'])
        try:
            # Yollar baglam duzeyinde: yeni sekmeler (modul acma) da sentetik fixture'dan yuklenir.
            bctx = browser.new_context(viewport={'width': 1440, 'height': 900}, reduced_motion='reduce')
            # Bilinmeyen adres: portal kabugu yuklenir, yetkisiz durum paneli gosterilir (route missing).
            shell = (fx.PORTAL / 'index.html').read_text(encoding='utf-8')
            extra = {'/olmayan-modul': lambda r: r.fulfill(status=200, content_type='text/html', body=shell)}
            bctx.route(fx.BASE + '/**', fx.make_handler(ctx, [], extra=extra))
            page = bctx.new_page()
            errors = []
            page.on('pageerror', lambda e: errors.append(str(e)))

            # 1) Modul sayfasi: gostergeler ve uygulama kartlari.
            page.goto(fx.BASE + gpath)
            page.wait_for_selector('.kpis .kpi')
            kpis = page.locator('.kpis .kpi').count()
            record('ozet-gostergeler', 'PASS' if kpis == 3 else 'FAIL', f'kpi={kpis}')
            tiles = page.locator('.appsgrid .apptile').count()
            record('ozet-uygulama-karti', 'PASS' if tiles == len(g0['apps']) else 'FAIL', f'tile={tiles}')

            # 2) Ana sayfada ad tiklamasi modul sayfasini yeni sekmede acar; ok alt menuyu acar.
            page.goto(fx.BASE + '/panel')
            page.wait_for_selector('.groupbutton[data-group]')
            with page.context.expect_page() as pi:
                page.click(f'.groupbutton[data-group="{g0["id"]}"] .navtext')
            popup = pi.value
            try:
                popup.wait_for_url('**' + gpath, timeout=3000)
                ok = True
            except Exception:
                ok = popup.url.endswith(gpath)
            record('ad-tiklama-sayfa', 'PASS' if ok else 'FAIL', popup.url)
            page.click(f'.groupbutton[data-group="{g0["id"]}"] .chev')
            page.wait_for_selector('#nav .navsub .fly-app')  # KAR-031: genis menude alt menu asagi acilir
            record('ok-alt-menu', 'PASS', 'alt menu asagi acildi')
            page.click('#toggle')
            page.click(f'.groupbutton[data-group="{g0["id"]}"]')
            page.wait_for_selector('#moduleFlyout:not([hidden])')  # daraltilmis menude A-16 flyout
            record('daraltilmis-flyout', 'PASS', 'flyout acildi')
            page.keyboard.press('Escape'); page.click('#toggle')

            # 3) Yetkisiz / bilinmeyen adres: yetkisiz durum paneli, simge ile.
            page.goto(fx.BASE + '/olmayan-modul')
            page.wait_for_selector('.statebox[data-state="denied"]')
            has_icon = page.locator('.statebox[data-state="denied"] .stateico svg').count() == 1
            record('yetkisiz-durum', 'PASS' if has_icon else 'FAIL')

            # 4) Ana buton rengi proje mavisi.
            color = page.evaluate("()=>{const b=document.createElement('button');b.className='btn btn-primary';document.body.append(b);const c=getComputedStyle(b).backgroundColor;b.remove();return c}")
            record('ana-buton-rengi', 'PASS' if color == 'rgb(49, 95, 151)' else 'FAIL', color)
            record('sayfa-hatasi', 'PASS' if not errors else 'FAIL', '; '.join(errors)[:120])
        finally:
            browser.close()
    failed = [r for r in RESULTS if r[1] == 'FAIL']
    print(f'SUMMARY total={len(RESULTS)} fail={len(failed)}')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(run())
