"""A-14 tarayici testi: V10 Calisma Sayfam kabugu (/panel, /panel/<grup>, /<uygulama>) gercek baglam ile.

Yalniz sentetik route/fixture; gercek HTTP/Keycloak/Postgres yok. Ornek veri paneli/rozeti, yetkisiz modul ve
ornek kayit bulunmadigini; menu, flyout, arama, profil menusu ve cikis penceresini dogrular.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from playwright.sync_api import sync_playwright  # noqa: E402
import portal_v10_fixture as fx  # noqa: E402

FORBIDDEN = ['Örnek veri', 'Arayüz önizlemesi', 'Tasarım önizlemesi', 'Örnek görev', 'Örnek kayıt', 'Örnek Personel', 'ARAYÜZ PROTOTİPİ',
             'Canlı sisteme bağlı değil']


def run(browser, ctx, path, people_me=None, personal=None):
    page = browser.new_page(viewport={'width': 1600, 'height': 1000})
    errors, posts = [], []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.route(fx.BASE + '/**', fx.make_handler(ctx, posts, people_me))
    page.goto(fx.BASE + path)
    page.wait_for_selector('#nav .navbutton')
    return page, errors, posts


def main():
    grants = fx.default_grants()
    ctx = fx.make_context(grants, publication={fx.CATALOG[2]['apps'][0]['slug']: 'in_development'})
    permitted_groups = [fx.CATALOG[i] for i in (0, 2, 3)]
    denied_groups = [fx.CATALOG[i] for i in (1, 4, 5, 6, 7, 8, 9)]
    permitted_apps = [a for g in permitted_groups for a in g['apps'] if a['slug'] in grants]
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])

        # 1) Ana Sayfa: yalniz yetkili modul/uygulamalar; ornek veri yok; paneller yerinde ve durust bos durumda.
        me = {'status': 'linked', 'social': {'unread': 2}, 'calendarUnread': 1}
        p, errors, posts = run(b, ctx, '/panel', people_me=me)
        assert p.locator('[data-group]').count() == 3, p.locator('[data-group]').count()
        names = p.eval_on_selector_all('[data-group]', 'bs=>bs.map(b=>b.title)')
        assert names == [g['title'] for g in permitted_groups], names
        text = p.inner_text('body')
        for g in denied_groups:
            assert g['title'] not in text, g['title']
        for a in fx.CATALOG[0]['apps'][2:]:
            assert a['title'] not in text and (a.get('short') or '') not in text.replace(fx.CATALOG[0]['title'], ''), a['title']
        for bad in FORBIDDEN:
            assert bad not in text, bad
        assert p.locator('.apptile').count() == len(permitted_apps), p.locator('.apptile').count()
        kp = p.eval_on_selector_all('.kpi strong', 'bs=>bs.map(b=>b.textContent)')
        assert kp[:2] == ['3', str(len(permitted_apps))] and kp[2:] == ['—', '—'], kp
        for panel in ('Haftalık iş hareketleri', 'İş durumu dağılımı', 'Görevler ve bildirimler', 'Çalışma modülleri', 'Duyurular', 'Sık kullandıklarım', 'Kaldığım yerden'):
            assert panel in text, panel
        assert p.locator('svg.chartsvg, svg.donut').count() == 0
        assert 'Canlı duyuru servisi henüz bağlı değil.' in text
        # Gercek bildirim kaynagi (people API) baglanir.
        p.wait_for_function("document.getElementById('navUnread').textContent==='3'")
        assert p.inner_text('.taskrow .count') == '3'
        # Benim Sayfam ogesi (personel modulu bagli) ve V8'e donus.
        assert p.locator('#nav [data-go="/panel/people-v1/me/home-ui"]').count() == 1
        assert p.inner_text('#topName') == 'Sentetik Kullanıcı'
        p.click('#nav [data-go="/panel/people-v1/me/home-ui"]')
        p.wait_for_url(fx.BASE + '/panel/people-v1/me/home-ui')
        # A-15: gecis dugmesi kaldirildi; V10'a donus sol menudeki Calisma Sayfam ile.
        assert 'goWork' not in p.content() and 'Çalışma Alanına Geçiş Yapınız' not in p.content()
        assert p.locator('[data-page=work]').count() == 1
        assert not errors, errors
        p.close()

        # 2) Personel modulu bagli degilse Benim Sayfam ogesi yok.
        ctx_off = fx.make_context(grants, personal=False)
        p, errors, _ = run(b, ctx_off, '/panel')
        assert p.locator('#nav [data-go="/panel/people-v1/me/home-ui"]').count() == 0
        assert 'Benim Sayfam' not in p.inner_text('#nav')
        assert p.inner_text('.taskrow .count') == 'Bağlı değil'
        p.click('#profileBtn')
        assert p.eval_on_selector_all('#profileMenu button', 'bs=>bs.map(b=>b.textContent)') == ['Oturumu kapat']
        assert not errors, errors
        p.close()

        # 3) Menu: acilir alt menu, daraltilmis menude flyout, Esc.
        p, errors, _ = run(b, ctx, '/panel')
        g0 = fx.CATALOG[0]['id']
        p.click(f'[data-group="{g0}"]')
        # A-18: ana menude moduller asagiya dogru acilmaz; uygulamalar yan flyout'ta secilir.
        assert p.locator('#nav .subnav').count() == 0 and p.locator('#nav .appbutton').count() == 0
        assert p.locator('#moduleFlyout').is_visible() and p.locator('#moduleFlyout .fly-app').count() == 2
        p.keyboard.press('Escape')
        p.click('#toggle')
        assert 'collapsed' in p.get_attribute('#shell', 'class')
        p.click(f'[data-group="{g0}"]')
        assert p.locator('#moduleFlyout').is_visible()
        assert p.locator('#moduleFlyout .fly-app').count() == 2
        p.keyboard.press('Escape')
        assert not p.locator('#moduleFlyout').is_visible()
        assert not errors, errors
        p.close()

        # 3b) A-16: daraltma dugmesi menunun ustunde, ilk baslik satirinda; ikon degisir; menuler fare ile acilip kapanir.
        p, errors, _ = run(b, ctx, '/panel')
        g1, g2 = fx.CATALOG[2]['id'], fx.CATALOG[3]['id']
        box = lambda sel: p.locator(sel).first.bounding_box()
        cap, tog, side, first_nav = box('.navhead .navlabel'), box('#toggle'), box('.sidebar'), box('#nav .navbutton')
        assert tog['y'] < cap['y'] + cap['height'] and tog['y'] + tog['height'] > cap['y'], (tog, cap)  # ayni satir
        assert tog['x'] > cap['x'] + cap['width'] - 1 and tog['x'] + tog['width'] <= side['x'] + side['width'], (tog, cap, side)  # saga hizali, menu icinde
        assert tog['y'] + tog['height'] <= first_nav['y'] and tog['y'] < side['y'] + 140, (tog, first_nav)  # menunun ustunde
        assert p.inner_text('.navhead .navlabel') == 'ÇALIŞMA ALANI'
        fold = p.inner_html('#toggle')
        assert 'M8 9l-3 3 3 3' in fold and p.get_attribute('#toggle', 'aria-label') == 'Menüyü daralt' and p.get_attribute('#toggle', 'aria-expanded') == 'true'
        # Fare ile ustune gelince acilir; baska moduluna gecince oncekisi hemen kapanir (tek acik flyout).
        p.hover(f'[data-group="{g0}"]')
        assert p.locator('#moduleFlyout').is_visible() and p.locator('.fly-head b').inner_text() == fx.CATALOG[0]['title']
        p.hover(f'[data-group="{g1}"]')
        assert p.locator('#moduleFlyout').is_visible() and p.locator('.fly-head b').inner_text() == fx.CATALOG[2]['title']  # bekleme yok
        assert p.locator('.groupbutton.fly-active').count() == 1 and p.locator('#moduleFlyout .fly-head').count() == 1
        assert p.get_attribute(f'[data-group="{g0}"]', 'aria-expanded') == 'false' and p.get_attribute(f'[data-group="{g1}"]', 'aria-expanded') == 'true'
        # Flyout'a gecis (capraz hareket) acik kalir; menu+flyout disina cikinca kapanir.
        fb = p.locator('#moduleFlyout').bounding_box()
        p.mouse.move(fb['x'] + 40, fb['y'] + 30, steps=6)
        p.wait_for_timeout(300)
        assert p.locator('#moduleFlyout').is_visible()
        p.mouse.move(900, 700, steps=4)
        p.wait_for_timeout(300)
        assert not p.locator('#moduleFlyout').is_visible() and p.locator('.groupbutton.fly-active').count() == 0
        # Moduller disindaki menu ogesine gelmek acik flyout'u hemen kapatir.
        p.hover(f'[data-group="{g2}"]')
        assert p.locator('#moduleFlyout').is_visible()
        p.hover('#nav [data-go="/panel"]')
        assert not p.locator('#moduleFlyout').is_visible()
        # Esc kapatir; disariya tiklama kapatir.
        p.hover(f'[data-group="{g0}"]')
        assert p.locator('#moduleFlyout').is_visible()
        p.keyboard.press('Escape')
        assert not p.locator('#moduleFlyout').is_visible()
        p.hover(f'[data-group="{g0}"]')
        p.mouse.click(900, 700)
        assert not p.locator('#moduleFlyout').is_visible()
        # Daraltilmis menu: dugme ustte gorunur, ikon degisir, hover ve tiklama calisir.
        p.click('#toggle')
        assert 'collapsed' in p.get_attribute('#shell', 'class')
        unfold = p.inner_html('#toggle')
        assert unfold != fold and 'M4 9l3 3-3 3' in unfold and p.get_attribute('#toggle', 'aria-label') == 'Menüyü genişlet' and p.get_attribute('#toggle', 'aria-expanded') == 'false'
        tog, side, first_nav = box('#toggle'), box('.sidebar'), box('#nav .navbutton')
        assert p.locator('#toggle').is_visible() and side['x'] <= tog['x'] and tog['x'] + tog['width'] <= side['x'] + side['width'] and tog['y'] + tog['height'] <= first_nav['y'], (tog, side)
        p.hover(f'[data-group="{g0}"]')
        assert p.locator('#moduleFlyout').is_visible()
        p.hover(f'[data-group="{g1}"]')
        assert p.locator('.fly-head b').inner_text() == fx.CATALOG[2]['title'] and p.locator('.groupbutton.fly-active').count() == 1
        p.mouse.move(900, 700, steps=4)
        p.wait_for_timeout(300)
        assert not p.locator('#moduleFlyout').is_visible()
        p.click(f'[data-group="{g0}"]')  # tiklama hala acar ve fare ayrilinca acik kalir
        assert p.locator('#moduleFlyout').is_visible()
        p.mouse.move(900, 700, steps=4)
        p.wait_for_timeout(300)
        assert p.locator('#moduleFlyout').is_visible()
        p.keyboard.press('Escape')
        assert not p.locator('#moduleFlyout').is_visible()
        p.click('#toggle')
        assert 'collapsed' not in p.get_attribute('#shell', 'class') and p.inner_html('#toggle') == fold
        assert not errors, errors
        p.close()

        # 3d) A-18: her ana modul kendi adli sekmesinde; ayni modul tekrar secilince ayni sekme.
        p, errors, _ = run(b, ctx, '/panel')
        assert p.evaluate('window.name') == 'aidexa-calisma'
        p.add_init_script("window.__opens=[];window.open=(u,n)=>{window.__opens.push([u,n]);return {focus(){}}}")
        p.reload(); p.wait_for_selector('#nav .navbutton')
        a0 = fx.CATALOG[0]['apps'][0]
        p.hover(f'[data-group="{g0}"]')
        assert p.locator('#nav .subnav').count() == 0
        assert p.locator('#moduleFlyout .fly-app').count() == 2 and p.get_attribute('#moduleFlyout .fly-app >> nth=0', 'href') == '/' + a0['id']
        p.click('#moduleFlyout .fly-app >> nth=0')
        assert p.evaluate('window.__opens') == [['/' + a0['id'], 'aidexa-mod-' + g0]], p.evaluate('window.__opens')
        assert not p.locator('#moduleFlyout').is_visible()
        p.hover(f'[data-group="{g0}"]')
        p.click('#moduleFlyout .fly-title')
        assert p.evaluate('window.__opens')[-1] == ['/panel/' + g0, 'aidexa-mod-' + g0]
        p.hover(f'[data-group="{g1}"]')
        p.click('#moduleFlyout .fly-app >> nth=0')
        assert p.evaluate('window.__opens')[-1][1] == 'aidexa-mod-' + g1 and len(p.evaluate('window.__opens')) == 3
        # Panodaki modul kartlari da ayni adli sekmeyi kullanir; orta tus/Ctrl+tikla normal baglanti olarak kalir.
        tile = p.locator(f'.apptile[data-mod="{g0}"]').first
        assert tile.get_attribute('href').startswith('/')
        tile.click()
        assert p.evaluate('window.__opens')[-1][1] == 'aidexa-mod-' + g0 and len(p.evaluate('window.__opens')) == 4
        assert not errors, errors
        p.close()

        # Gercek yeni sekme: adli pencere yeniden kullanilir, ikinci sekme acilmaz; modul sekmesinde yalniz o modulun uygulamalari.
        bc = b.new_context(viewport={'width': 1600, 'height': 1000})
        bc.route(fx.BASE + '/**', fx.make_handler(ctx, [], None))
        main = bc.new_page(); main.goto(fx.BASE + '/panel'); main.wait_for_selector('#nav .navbutton')
        main.hover(f'[data-group="{g0}"]')
        with bc.expect_page() as pi:
            main.click('#moduleFlyout .fly-app >> nth=0')
        mod = pi.value; mod.wait_for_selector('#nav .navbutton')
        assert mod.evaluate('window.name') == 'aidexa-mod-' + g0 and len(bc.pages) == 2
        assert mod.url == fx.BASE + '/' + a0['id'], mod.url
        listed = mod.eval_on_selector_all('#nav .modapp', 'bs=>bs.map(b=>b.title)')
        assert listed == [a['title'] for a in fx.CATALOG[0]['apps'] if a['slug'] in grants], listed
        assert mod.locator('#nav [data-group]').count() == 0 and mod.locator('#nav .subnav .appbutton').count() == len(a0['workspace']['sections'])
        assert fx.CATALOG[2]['title'] not in mod.inner_text('#nav') and 'MODÜLLER' not in mod.inner_text('#nav')
        main.bring_to_front(); main.hover(f'[data-group="{g0}"]')
        main.click('#moduleFlyout .fly-title')
        mod.wait_for_url(fx.BASE + '/panel/' + g0)
        assert len(bc.pages) == 2, len(bc.pages)
        # Modul sekmesinden Ana Sayfa: Calisma Sayfam sekmesi yeniden kullanilir.
        mod.click('#nav [data-home-main]')
        main.wait_for_timeout(300)
        assert len(bc.pages) == 2 and main.evaluate('window.name') == 'aidexa-calisma'
        # Ikinci modul ikinci sekmede acilir.
        main.bring_to_front(); main.hover(f'[data-group="{g1}"]')
        with bc.expect_page() as pi2:
            main.click('#moduleFlyout .fly-app >> nth=0')
        assert pi2.value.evaluate('window.name') == 'aidexa-mod-' + g1 and len(bc.pages) == 3
        bc.close()

        # 3c) A-17: YONETIM bolumu yalniz portal-admin rolunde; personel ogeleri personel modulune, Yonetici Ayarlar admin servisine bagli.
        PA = '/panel/people-v1/admin'
        for kw, expect_label, expect_people, expect_settings in (
                (dict(admin=True), True, True, True), (dict(admin=True, personal=False), True, False, True),
                (dict(admin=False, is_admin=True), True, True, False), (dict(admin=False, is_admin=True, personal=False), False, False, False),
                (dict(admin=False, is_admin=False), False, False, False)):
            pa, errs, _ = run(b, fx.make_context(grants, **kw), '/panel')
            labels = pa.eval_on_selector_all('#nav .navlabel', 'bs=>bs.map(b=>b.textContent)')
            assert labels == (['MODÜLLER', 'YÖNETİM'] if expect_label else ['MODÜLLER']), (kw, labels)
            assert (pa.locator('#nav [data-group="yonetim-personel"]').count() == 1) == expect_people, kw
            assert (pa.locator('#nav [data-go="/admin"]').count() == 1) == expect_settings, kw
            if not expect_label:
                assert 'YÖNETİM' not in pa.inner_text('#nav') and pa.locator('#nav [data-go^="/panel/people-v1/admin"]').count() == 0, kw
            if expect_label and expect_people:
                # YONETIM, MODULLER'in altindadir; flyout fare ile acilir ve tum personel yonetim ekranlarini listeler.
                assert pa.locator('#nav .navlabel').nth(1).bounding_box()['y'] > pa.locator('#nav [data-group]').nth(2).bounding_box()['y']
                pa.hover('[data-group="yonetim-personel"]')
                assert pa.locator('#moduleFlyout').is_visible() and pa.locator('.fly-head b').inner_text() == 'Personel ve Organizasyon'
                urls = pa.eval_on_selector_all('#moduleFlyout [data-fly-url]', 'bs=>bs.map(b=>b.dataset.flyUrl)')
                assert urls == [PA + u for u in ('/ui', '/content-ui', '/city-ui', '/calendar-ui', '/development-ui', '/support-ui', '/feedback-ui', '/retention-ui')], urls
                pa.hover('[data-group="' + fx.CATALOG[0]['id'] + '"]')  # moduller arasi gecis: yonetim flyout'u hemen kapanir
                assert pa.locator('.fly-head b').inner_text() == fx.CATALOG[0]['title'] and pa.locator('.groupbutton.fly-active').count() == 1
            assert not errs, errs
            pa.close()

        p, errors, _ = run(b, ctx, '/panel')
        # Arama yalniz yetkili icerikte.
        p.keyboard.press('Control+k')
        p.fill('#searchInput', fx.CATALOG[1]['apps'][0]['short'])
        assert p.locator('#searchResults [data-searchgo]').count() == 0
        p.fill('#searchInput', permitted_apps[0]['short'])
        assert p.locator('#searchResults [data-searchgo]').count() >= 1
        assert not errors, errors
        p.close()

        # 4) Uygulama sayfasi: yayin durumu, ornek kayit yok, dolu filtre/tablo duzeni, bos durum, kayit penceresi.
        app = fx.CATALOG[2]['apps'][0]
        p, errors, _ = run(b, ctx, '/' + app['id'])
        p.wait_for_selector('#publicationState')
        assert p.inner_text('#publicationState') == 'Geliştirme aşamasında'
        assert p.locator('tbody tr').count() == 0
        assert 'Kayıt bulunmuyor' in p.inner_text('#tableEmpty')
        assert p.locator('[data-filter]').count() >= len(app['workspace']['sections'][0]['columns'])
        text = p.inner_text('body')
        for bad in FORBIDDEN:
            assert bad not in text, bad
        assert p.locator('.tab').count() == len(app['workspace']['sections'])
        p.locator('.tab').nth(1).click()
        assert p.locator('.tab.active').inner_text() == app['workspace']['sections'][1]['title']
        p.click('[data-action="new"]')
        p.wait_for_selector('#recordForm')
        assert p.locator('#recordForm input:not([disabled])').count() == 0
        assert p.locator('#modalSave').is_hidden()
        p.wait_for_timeout(600)
        p.keyboard.press('Escape')
        p.wait_for_selector('#detailModal', state='hidden')
        assert not errors, errors
        p.close()
        # Yayimlanmamis durum etiketi.
        p, errors, _ = run(b, ctx, '/' + fx.CATALOG[0]['apps'][0]['id'])
        p.wait_for_selector('#publicationState')
        assert p.inner_text('#publicationState') == 'Henüz yayımlanmadı'
        p.close()

        # 5) Grup sayfasi.
        p, errors, _ = run(b, ctx, '/panel/' + fx.CATALOG[2]['id'])
        assert p.locator('.apptile').count() == len(fx.CATALOG[2]['apps'])
        assert not errors, errors
        p.close()

        # 6) Profil menusu ve cikis onay penceresi (A-11).
        p, errors, posts = run(b, ctx, '/panel')
        p.click('#profileBtn')
        assert p.locator('#profileMenu').is_visible()
        p.click('#menuLogout')
        assert p.evaluate("document.getElementById('logoutDialog').open") is True
        assert p.inner_text('#logoutTitle') == 'Oturumu kapat'
        assert p.inner_text('#logoutText') == 'Oturumu kapatmak istiyor musunuz?'
        assert p.eval_on_selector_all('#logoutDialog button', 'bs=>bs.map(b=>b.textContent)') == ['Vazgeç', 'Oturumu kapat']
        assert p.evaluate("document.activeElement.id") == 'logoutCancel' and posts == []
        p.click('#logoutCancel')
        assert p.evaluate("document.getElementById('logoutDialog').open") is False and posts == []
        p.click('.staff')
        p.click('#menuLogout')
        p.keyboard.press('Escape')
        assert p.evaluate("document.getElementById('logoutDialog').open") is False and posts == []
        p.click('#profileBtn')
        p.click('#menuLogout')
        with p.expect_navigation():
            p.click('#logoutConfirm')
        assert len(posts) == 1 and posts[0][0] == 'POST' and 'csrf=' + fx.CSRF in posts[0][1], posts
        assert not errors, errors
        p.close()
        b.close()
    print('portal-v10-browser OK')


if __name__ == '__main__':
    main()
