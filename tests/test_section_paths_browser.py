"""A-69 eki: modul alt menu adresleri gercek tarayicida (gercek portal.js; HTTP/Keycloak/DB sentetik)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import portal_v10_fixture as fx  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

APPS = [a for g in fx.CATALOG for a in g['apps']]


def main():
    ctx = fx.make_context([a['slug'] for a in APPS])
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])
        # A-18 (25.12.2026): ana sekmede menu tiklamasi ayni sekmede kalir ve tam menu durur; acik modul ve secili alt menu yerinde.
        mc = b.new_context(viewport={'width': 1440, 'height': 900}); mc.route(fx.BASE + '/**', fx.make_handler(ctx, [], None))
        m = mc.new_page(); merr = []; m.on('pageerror', lambda e: merr.append(str(e)))
        multi = next(g for g in fx.CATALOG if not g.get('single') and len(g['apps']) > 1); app = multi['apps'][0]; secs = app['workspace']['sections']
        m.goto(fx.BASE + '/%s/%s' % (app['id'], secs[1]['path'])); m.wait_for_selector('#nav .navsub .fly-section')
        assert m.evaluate('window.name') == 'aidexa-calisma' and 'MODÜLLER' in m.inner_text('#nav')
        assert m.get_attribute(f'[data-group="{multi["id"]}"]', 'aria-expanded') == 'true'
        assert m.locator('#nav .navsub .fly-row.selected .fly-app').get_attribute('href') == '/' + app['id']
        assert m.locator('#nav .navsub .fly-section.selected').inner_text() == secs[1]['title']
        m.locator('#nav .navsub .fly-section').nth(0).click()
        m.wait_for_function('u=>location.pathname===u', arg='/%s/%s' % (app['id'], secs[0]['path'])); m.wait_for_selector('#nav .navsub .fly-section.selected')
        assert len(mc.pages) == 1 and m.locator('#nav .navsub .fly-section.selected').inner_text() == secs[0]['title'] and not merr, merr
        mc.close()
        # Asagidaki denetimler modul sekmesindedir ("Yeni sekmede ac" simgesiyle acilan adli pencere): sol menude yalniz o modul.
        bc = b.new_context(viewport={'width': 1440, 'height': 900}); bc.route(fx.BASE + '/**', fx.make_handler(ctx, [], None))
        bc.add_init_script("if(!window.name)window.name='aidexa-mod-test'")
        p = bc.new_page(); errors = []; p.on('pageerror', lambda e: errors.append(str(e)))

        def shows(app, i, path):
            p.wait_for_function('u=>location.pathname===u', arg=path)
            p.wait_for_function('t=>document.querySelector(".tab.active")?.textContent===t', arg=app['workspace']['sections'][i]['title'])
            assert p.url == fx.BASE + path, p.url
            assert p.locator('#nav .subnav .active').inner_text() == app['workspace']['sections'][i]['title']

        for app in APPS:
            secs = app['workspace']['sections']; url = lambda i: '/%s/%s' % (app['id'], secs[i]['path'])
            last = len(secs) - 1
            p.goto(fx.BASE + url(last)); shows(app, last, url(last))                    # dogrudan acilis
            p.reload(); shows(app, last, url(last))                                      # yenileme
            p.locator('.tab').nth(0).click(); shows(app, 0, url(0))                      # sekme
            p.locator('#nav .subnav .appbutton').nth(1).click(); shows(app, 1, url(1))   # sol menu
            p.go_back(); shows(app, 0, url(0)); p.go_back(); shows(app, last, url(last))  # geri
            p.go_forward(); shows(app, 0, url(0))                                        # ileri
            p.goto('about:blank'); p.goto(fx.BASE + '/%s#s%d' % (app['id'], last)); shows(app, last, url(last))  # eski yer imi
            p.goto('about:blank'); root = '/' + app.get('path', app['id']); p.goto(fx.BASE + root); shows(app, 0, root)  # uygulama adresi

        for g in fx.CATALOG:  # ana modul ozet adresi
            if g.get('single'):  # EXA-118: ozet adresi uygulamanin adresidir (yukarida denetlendi); sol menude bolumler dogrudan listelenir
                assert '/' + g['path'] == '/' + g['apps'][0].get('path', g['apps'][0]['id']), g['id']
                p.goto('about:blank'); p.goto(fx.BASE + '/' + g['path']); p.wait_for_selector('#nav .subnav .appbutton')
                assert p.locator('#nav .navlabel').inner_text() == g['title'] and p.locator('#nav .modapp').count() == 0, g['id']
                continue
            p.goto('about:blank'); p.goto(fx.BASE + '/' + g['path']); p.wait_for_function('t=>document.getElementById("crumbTitle").textContent===t', arg=g['title'])
            assert p.url == fx.BASE + '/' + g['path'] and p.locator('#nav .modapp').count() == len(g['apps']), g['id']

        app = APPS[0]; first = '/%s/%s' % (app['id'], app['workspace']['sections'][0]['path'])
        p.goto('about:blank'); p.goto(fx.BASE + '/' + app['id'] + '#s99'); shows(app, 0, first)   # gecersiz eski numara ilk alt menuye gider
        p.evaluate("location.hash='#s1'"); shows(app, 1, '/%s/%s' % (app['id'], app['workspace']['sections'][1]['path']))
        # Geri tusu acik pencereyi kapatir, alt ekran degisir.
        p.click('[data-action="columns"]'); p.wait_for_selector('#detailModal.show'); p.wait_for_timeout(500)
        p.go_back(); p.wait_for_selector('#detailModal', state='hidden')
        assert not errors, errors
        b.close()
    print('alt menu adresleri:', len(APPS), 'uygulama tamam')


if __name__ == '__main__':
    main()
