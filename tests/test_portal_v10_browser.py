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
    denied_groups = [fx.CATALOG[i] for i in (1, 4, 5, 6, 7, 8, 9, 10, 11, 12)]
    permitted_apps = [a for g in permitted_groups for a in g['apps'] if a['slug'] in grants]
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])

        # 1) Ana Sayfa: yalniz yetkili modul/uygulamalar; ornek veri yok; paneller yerinde ve durust bos durumda.
        me = {'status': 'linked', 'social': {'unread': 2, 'openTasks': 4}, 'calendarUnread': 1}
        p, errors, posts = run(b, ctx, '/panel', people_me=me)
        assert p.locator('[data-group]').count() == 3, p.locator('[data-group]').count()
        names = p.eval_on_selector_all('[data-group]', 'bs=>bs.map(b=>b.title)')
        assert names == [g['title'] for g in sorted(permitted_groups, key=lambda g: g['order'])], names  # EXA-118: sira catalog.json order
        text = p.inner_text('body')
        for g in denied_groups:
            assert g['title'] not in text, g['title']
        for a in fx.CATALOG[0]['apps'][2:]:
            assert a['title'] not in text and (a.get('short') or '') not in text.replace(fx.CATALOG[0]['title'], ''), a['title']
        for bad in FORBIDDEN:
            assert bad not in text, bad
        assert p.locator('.apptile').count() == len(permitted_apps), p.locator('.apptile').count()
        p.wait_for_function("document.querySelector('.bellbutton .zl-say')?.textContent==='3'")
        kp = p.eval_on_selector_all('.kpi strong', 'bs=>bs.map(b=>b.textContent)')
        assert kp[:2] == ['3', str(len(permitted_apps))] and kp[2:] == ['4', '—'], kp  # EXA-109: Görevlerim gerçek sayıyı gösterir
        assert p.locator('.topbar #addTask').get_attribute('data-go') == '/benim-sayfam?ekran=gorevler&yeni=1'
        for panel in ('Haftalık iş hareketleri', 'İş durumu dağılımı', 'Görevler ve bildirimler', 'Çalışma modülleri', 'Duyurular', 'Sık kullandıklarım', 'Kaldığım yerden'):
            assert panel in text, panel
        assert p.locator('svg.chartsvg, svg.donut').count() == 0
        assert 'Canlı duyuru servisi henüz bağlı değil.' in text
        # Gercek bildirim kaynagi (people API) baglanir.
        p.wait_for_function("document.querySelector('.bellbutton .zl-say')?.textContent==='3'")
        assert p.inner_text('.taskrow .count') == '3'
        # Benim Sayfam ogesi (personel modulu bagli) ve V8'e donus.
        assert p.locator('#nav [data-go="/benim-sayfam"]').count() == 1
        assert p.inner_text('#topName') == 'Sentetik Kullanıcı'
        p.click('#nav [data-go="/benim-sayfam"]')
        p.wait_for_url(fx.BASE + '/benim-sayfam')
        # A-15: gecis dugmesi kaldirildi; V10'a donus sol menudeki Calisma Sayfam ile.
        assert 'goWork' not in p.content() and 'Çalışma Alanına Geçiş Yapınız' not in p.content()
        assert p.locator('[data-page=work]').count() == 1
        assert not errors, errors
        p.close()

        # 2) Personel modulu bagli degilse Benim Sayfam ogesi yok.
        ctx_off = fx.make_context(grants, personal=False)
        p, errors, _ = run(b, ctx_off, '/panel')
        assert p.locator('#nav [data-go="/benim-sayfam"]').count() == 0
        assert 'Benim Sayfam' not in p.inner_text('#nav')
        assert p.inner_text('.taskrow .count') == 'Bağlı değil'
        p.click('#profileBtn')
        assert p.eval_on_selector_all('#profileMenu button', 'bs=>bs.map(b=>b.textContent)') == ['Oturumu kapat']
        assert not errors, errors
        p.close()

        # 3) Menu (KAR-031, 22.12.2026): genis menude ok alt menuyu ASAGI acar (akordeon); daraltilmis menude A-16 flyout; Esc.
        p, errors, _ = run(b, ctx, '/panel')
        g0 = fx.CATALOG[0]['id']
        p.click(f'[data-group="{g0}"] .chev')  # EXA-61 cd52fe0f: alt menu oku; ad tiklamasi modul sayfasini acar
        assert p.locator('#nav .subnav').count() == 0 and p.locator('#nav .appbutton').count() == 0
        assert not p.locator('#moduleFlyout').is_visible()
        sub = p.locator('#nav .navsub')
        assert sub.count() == 1 and sub.locator('.fly-app').count() == 2
        assert p.get_attribute(f'[data-group="{g0}"]', 'aria-expanded') == 'true' and p.get_attribute(f'[data-group="{g0}"]', 'aria-controls') == sub.get_attribute('id')
        gb, sb = p.locator(f'[data-group="{g0}"]').bounding_box(), sub.bounding_box()
        assert sb['y'] >= gb['y'] + gb['height'] - 1 and sb['x'] >= gb['x'], (gb, sb)  # grup dugmesinin hemen altinda, menu icinde
        p.wait_for_function('k => getComputedStyle(document.querySelector(`[data-group="${k}"] .chev`)).transform === "none"', arg=g0)  # KAR-051: acikken ok asagi, kapaliyken saga bakar
        p.click(f'[data-group="{g0}"] .chev')  # ikinci tiklama kapatir
        assert p.locator('#nav .navsub').count() == 0 and p.get_attribute(f'[data-group="{g0}"]', 'aria-expanded') == 'false'
        p.hover(f'[data-group="{g0}"]'); p.wait_for_timeout(200)
        assert not p.locator('#moduleFlyout').is_visible()  # genis menude fare ile ustune gelmek flyout acmaz
        p.click(f'[data-group="{g0}"] .chev')  # acik akordeon daraltinca kaldirilir, flyout'a donulur
        p.hover('.mrk'); p.click('#toggle')
        assert p.locator('#nav .navsub').count() == 0
        assert 'collapsed' in p.get_attribute('#shell', 'class')
        p.click(f'[data-group="{g0}"]')  # daraltilmis menu: simge tiklamasi flyout acar (ad/ok gizli)
        assert p.locator('#moduleFlyout').is_visible()
        assert p.locator('#moduleFlyout .fly-app').count() == 2
        p.keyboard.press('Escape')
        assert not p.locator('#moduleFlyout').is_visible()
        assert not errors, errors
        p.close()

        # 3a) DS-06 klavye (KAR-031): genis menude sag ok alt menuyu asagi acar ve ilk ogeye odak verir; sol ok/Esc kapatir, odak gruba doner.
        p, errors, _ = run(b, ctx, '/panel')
        p.focus(f'[data-group="{g0}"]')
        p.keyboard.press('ArrowRight')
        assert p.locator('#nav .navsub').count() == 1 and not p.locator('#moduleFlyout').is_visible()
        assert p.evaluate("document.activeElement.classList.contains('fly-app') && !!document.activeElement.closest('.navsub')"), p.evaluate("document.activeElement.className")
        p.keyboard.press('ArrowDown')
        assert p.evaluate("!!document.activeElement.closest('.navsub')")
        p.keyboard.press('ArrowLeft')
        assert p.locator('#nav .navsub').count() == 0
        assert p.evaluate(f"document.activeElement.dataset.group==='{g0}'"), p.evaluate("document.activeElement.outerHTML.slice(0,120)")
        p.keyboard.press('ArrowRight'); p.keyboard.press('Escape')
        assert p.locator('#nav .navsub').count() == 0 and p.evaluate(f"document.activeElement.dataset.group==='{g0}'")
        # Daraltilmis menude (A-16): sag ok flyout'u acar ve ilk ogeye odak verir; flyout icinde sol ok kapatir, odak gruba doner.
        p.hover('.mrk'); p.click('#toggle')
        p.focus(f'[data-group="{g0}"]')
        p.keyboard.press('ArrowRight')
        assert p.locator('#moduleFlyout').is_visible()
        assert p.evaluate("document.activeElement.classList.contains('fly-app')"), p.evaluate("document.activeElement.className")
        p.keyboard.press('ArrowLeft')
        assert not p.locator('#moduleFlyout').is_visible()
        assert p.evaluate(f"document.activeElement.dataset.group==='{g0}'"), p.evaluate("document.activeElement.outerHTML.slice(0,120)")
        p.keyboard.press('ArrowRight')
        assert p.locator('#moduleFlyout').is_visible()
        p.keyboard.press('Escape')
        assert not p.locator('#moduleFlyout').is_visible()
        assert not errors, errors
        p.close()

        # 3b) A-16: daraltma dugmesi menunun ustunde, ilk baslik satirinda; ikon degisir; menuler fare ile acilip kapanir.
        p, errors, _ = run(b, ctx, '/panel')
        g1, g2 = fx.CATALOG[2]['id'], fx.CATALOG[3]['id']
        box = lambda sel: p.locator(sel).first.bounding_box()
        # KAR-051: koseli kalp menunun kenarinda; fare menudeyken gorunur (ayrintisi test_marka_browser.py).
        p.hover('.mrk')
        tog, side = box('#toggle'), box('.sidebar')
        assert tog['x'] < side['x'] + side['width'] < tog['x'] + tog['width'] and tog['y'] < side['y'] + 140, (tog, side)
        assert p.inner_text('.navhead .navlabel') == 'ÇALIŞMA ALANI'
        fold = p.inner_html('#toggle')
        assert 'm13.250 8.500-3 3 3 3' in fold and p.get_attribute('#toggle', 'aria-label') == 'Menüyü daralt' and p.get_attribute('#toggle', 'aria-expanded') == 'true'
        # KAR-031: genis menude fare ile ustune gelmek flyout acmaz.
        p.hover(f'[data-group="{g0}"]'); p.wait_for_timeout(200)
        assert not p.locator('#moduleFlyout').is_visible()
        # Daraltilmis menu: dugme ustte gorunur, ikon degisir; A-16 flyout fare ile acilip kapanir.
        p.hover('.mrk'); p.click('#toggle')
        assert 'collapsed' in p.get_attribute('#shell', 'class')
        unfold = p.inner_html('#toggle')
        assert unfold != fold and 'm10.750 8.500 3 3-3 3' in unfold and p.get_attribute('#toggle', 'aria-label') == 'Menüyü genişlet' and p.get_attribute('#toggle', 'aria-expanded') == 'false'
        # KAR-051: genis ekranda dugme koseli kalptir ve menunun kenarinda durur (kenarin iki yanina tasar).
        tog, side = box('#toggle'), box('.sidebar')
        kenar = side['x'] + side['width']
        assert p.locator('#toggle .kalp').is_visible() and tog['x'] < kenar < tog['x'] + tog['width'], (tog, side)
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
        # Daraltilmis menude hover ve tiklama.
        p.hover(f'[data-group="{g0}"]')
        assert p.locator('#moduleFlyout').is_visible()
        p.hover(f'[data-group="{g1}"]')
        assert p.locator('.fly-head b').inner_text() == fx.CATALOG[2]['title'] and p.locator('.groupbutton.fly-active').count() == 1
        p.mouse.move(900, 700, steps=4)
        p.wait_for_timeout(300)
        assert not p.locator('#moduleFlyout').is_visible()
        p.click(f'[data-group="{g0}"]')  # daraltilmis menu: simge tiklamasi flyout acar (ad/ok gizli); fare ayrilinca acik kalir
        assert p.locator('#moduleFlyout').is_visible()
        p.mouse.move(900, 700, steps=4)
        p.wait_for_timeout(300)
        assert p.locator('#moduleFlyout').is_visible()
        p.keyboard.press('Escape')
        assert not p.locator('#moduleFlyout').is_visible()
        p.hover('.mrk'); p.click('#toggle')
        assert 'collapsed' not in p.get_attribute('#shell', 'class') and p.inner_html('#toggle') == fold
        assert not errors, errors
        p.close()

        # 3d) A-18 (25.12.2026): menu tiklamasi ayni sekmede kalir; menu, acik modul ve alt menu yerinde kalir.
        # Ana modul yalniz satirindaki "Yeni sekmede ac" simgesiyle kendi adli sekmesinde acilir; ayni modul tekrar secilince ayni sekme.
        p, errors, _ = run(b, ctx, '/panel')
        assert p.evaluate('window.name') == 'aidexa-calisma'
        p.add_init_script("window.__opens=[];window.open=(u,n)=>{window.__opens.push([u,n]);return {focus(){}}}")
        p.reload(); p.wait_for_selector('#nav .navbutton')
        a0 = fx.CATALOG[0]['apps'][0]
        gpath = lambda g: '/' + (g.get('path') or g['id'])
        g0path = gpath(fx.CATALOG[0])
        # Genis menu: ok alt menuyu acar, alt menu ogesi ayni sekmede acilir; yeni pencere yok.
        p.click(f'[data-group="{g0}"] .chev')
        p.click('#nav .navsub .fly-app >> nth=0')
        p.wait_for_url(fx.BASE + '/' + a0['id']); p.wait_for_selector('#nav .navbutton')
        assert p.evaluate('window.__opens') == [] and p.evaluate('window.name') == 'aidexa-calisma'
        # Varilan sayfada tam menu durur; acik modul ve secili alt menu yerinde.
        assert p.locator('#nav [data-group]').count() == 3 and 'MODÜLLER' in p.inner_text('#nav')
        assert p.locator('#nav .navsub').count() == 1 and p.get_attribute(f'[data-group="{g0}"]', 'aria-expanded') == 'true'
        assert p.locator('#nav .navsub .fly-row.selected .fly-app').get_attribute('href') == '/' + a0['id']
        assert p.locator('#nav .navsub .fly-section').count() == len(a0['workspace']['sections'])
        # Modul adina basinca sayfa degismez: alt menusu yerinde acilir, tekrar basinca kapanir (A-18, 25.12.2026).
        here = p.url
        p.click(f'[data-group="{g1}"] .navtext')
        assert p.url == here and p.evaluate('window.__opens') == [] and p.get_attribute(f'[data-group="{g1}"]', 'aria-expanded') == 'true'
        assert p.locator(f'[data-group="{g1}"]').evaluate("b=>b.closest('.grouprow').nextElementSibling.classList.contains('navsub')")
        p.click(f'[data-group="{g1}"] .navtext')
        assert p.url == here and p.get_attribute(f'[data-group="{g1}"]', 'aria-expanded') == 'false'
        # Panodaki modul kartlari da ayni sekmede acilir.
        p.goto(fx.BASE + '/panel'); p.wait_for_selector('#nav .navbutton')
        tile = p.locator(f'.apptile[data-mod="{g0}"]').first
        href = tile.get_attribute('href'); assert href.startswith('/')
        tile.click(); p.wait_for_url(fx.BASE + href); assert p.evaluate('window.__opens') == []
        # Yeni sekme simgesi: her ana modul satirinda, okun solunda; yalniz o modulu kendi adli sekmesinde acar.
        p.goto(fx.BASE + '/panel'); p.wait_for_selector('#nav .navbutton')
        tabs = p.locator('#nav .grouprow > a[data-newtab-mod]')
        assert tabs.count() == 3 and p.locator('#nav .grouprow > a[data-newtab-mod] svg').count() == 3
        t0 = p.locator(f'#nav a[data-newtab-mod="{g0}"]')
        assert t0.get_attribute('href') == g0path and t0.get_attribute('target') == 'aidexa-mod-' + g0
        assert t0.get_attribute('aria-label') == fx.CATALOG[0]['title'] + ' – yeni sekmede aç'
        tb, cb = t0.bounding_box(), p.locator(f'[data-group="{g0}"] .chev').bounding_box()
        assert t0.is_visible() and tb['x'] + tb['width'] <= cb['x'] and abs((tb['y'] + tb['height'] / 2) - (cb['y'] + cb['height'] / 2)) < 3, (tb, cb)
        t0.click()
        assert p.evaluate('window.__opens') == [[g0path, 'aidexa-mod-' + g0]] and p.url == fx.BASE + '/panel'
        assert p.locator('#nav .navsub').count() == 0  # simge alt menuyu acmaz
        # Daraltilmis menude simge gizli; A-16 flyout ogesi de ayni sekmede acilir.
        p.hover('.mrk'); p.click('#toggle')
        assert not t0.is_visible()
        p.hover(f'[data-group="{g0}"]')
        assert p.locator('#nav .subnav').count() == 0
        assert p.locator('#moduleFlyout .fly-app').count() == 2 and p.get_attribute('#moduleFlyout .fly-app >> nth=0', 'href') == '/' + a0['id']
        p.click('#moduleFlyout .fly-app >> nth=0')
        p.wait_for_url(fx.BASE + '/' + a0['id']); p.wait_for_selector('#nav .navbutton')
        assert p.evaluate('window.__opens') == [] and p.locator('#nav [data-group]').count() == 3
        # A-16 ek: daraltilmis menude alt menusuz ogenin uzerine gelince adi yazili yan panel; tiklaninca oge calisir.
        if 'collapsed' not in p.get_attribute('#shell', 'class'):
            p.hover('.mrk'); p.click('#toggle')
        p.hover('#nav [data-action="Bildirimler"]')
        assert p.locator('#navTip').is_visible() and p.inner_text('#navTip') == 'Bildirimler'
        nb, tp = p.locator('#nav [data-action="Bildirimler"]').bounding_box(), p.locator('#navTip').bounding_box()
        assert tp['x'] >= p.locator('.sidebar').bounding_box()['x'] + p.locator('.sidebar').bounding_box()['width'] and abs((tp['y'] + tp['height'] / 2) - (nb['y'] + nb['height'] / 2)) < 3, (nb, tp)
        p.hover(f'[data-group="{g0}"]')
        assert not p.locator('#navTip').is_visible() and p.locator('#moduleFlyout').is_visible()  # tek panel acik
        p.hover('#nav [data-action="Bildirimler"]'); p.click('#navTip .nav-tip-item')
        p.wait_for_selector('#detailModal.show'); assert p.inner_text('#modalTitle') == 'Bildirimler' and not p.locator('#navTip').is_visible()
        p.wait_for_timeout(600); p.keyboard.press('Escape'); p.wait_for_selector('#detailModal', state='hidden')
        p.hover('#navBottom [data-action="settings"]')
        assert p.locator('#navTip').is_visible() and p.inner_text('#navTip') == 'Ayarlar'
        p.mouse.move(900, 600); p.wait_for_timeout(250)
        assert not p.locator('#navTip').is_visible()
        p.hover('.mrk'); p.click('#toggle')  # genis menu: yan panel yok
        p.hover('#nav [data-action="Bildirimler"]'); p.wait_for_timeout(100)
        assert not p.locator('#navTip').is_visible()
        assert not errors, errors
        p.close()

        # Gercek yeni sekme: simge adli pencereyi acar ve yeniden kullanir; modul sekmesinde yalniz o modulun uygulamalari.
        bc = b.new_context(viewport={'width': 1600, 'height': 1000})
        bc.route(fx.BASE + '/**', fx.make_handler(ctx, [], None))
        main = bc.new_page(); main.goto(fx.BASE + '/panel'); main.wait_for_selector('#nav .navbutton')
        with bc.expect_page() as pi:
            main.click(f'#nav a[data-newtab-mod="{g0}"]')
        mod = pi.value; mod.wait_for_selector('#nav .navbutton')
        assert mod.evaluate('window.name') == 'aidexa-mod-' + g0 and len(bc.pages) == 2
        assert mod.url == fx.BASE + g0path, mod.url
        mod.click(f'#nav .modapp[data-go="/{a0["id"]}"]')  # modul sekmesinde uygulama ayni (modul) sekmede
        mod.wait_for_url(fx.BASE + '/' + a0['id']); mod.wait_for_selector('#nav .navbutton')
        assert mod.evaluate('window.name') == 'aidexa-mod-' + g0 and len(bc.pages) == 2
        listed = mod.eval_on_selector_all('#nav .modapp', 'bs=>bs.map(b=>b.title)')
        assert listed == [a['title'] for a in fx.CATALOG[0]['apps'] if a['slug'] in grants], listed
        assert mod.locator('#nav [data-group]').count() == 0 and mod.locator('#nav .subnav .appbutton').count() == len(a0['workspace']['sections'])
        assert fx.CATALOG[2]['title'] not in mod.inner_text('#nav') and 'MODÜLLER' not in mod.inner_text('#nav')
        # A-20: modul sekmesi iskeleti. Ust: Ana Sayfa, Benim Sayfam, Bildirimler; orta: modul uygulamalari; alt: Ayarlar (YONETIM yok: yonetici degil).
        tops = mod.eval_on_selector_all('#nav > *', 'bs=>bs.map(b=>b.textContent.trim())')
        assert tops[:5] == ['Ana Sayfa', 'Benim Sayfam', 'GörevlerGörevler – yeni sekmede aç', 'BugünTüm görevlerGörev takvimiGelen görevlerEkip görevleriKabul ve onayRaporlar', 'Bildirimler'] and tops[5:7] == ['GörevlerTakvimSosyal', fx.CATALOG[0]['title']], tops  # GRV-K29: Görevler satırı ve bölümleri  # EXA-96: Yenilikler sol menüden kalktı (üst çubuk simgesi)
        assert mod.eval_on_selector_all('#navBottom > *', 'bs=>bs.map(b=>b.textContent.trim())') == ['Ayarlar']
        assert 'YÖNETİM' not in mod.inner_text('body') and 'Ayarlar ve Tanımlar' not in mod.inner_text('body')
        ys = lambda sel: mod.locator(sel).first.bounding_box()
        assert ys('#navBottom [data-action="settings"]')['y'] > mod.locator('#nav .modapp').last.bounding_box()['y'] + 20
        assert ys('#nav [data-action="Bildirimler"]')['y'] < mod.locator('#nav .modapp').first.bounding_box()['y']
        # Ayni modulun simgesi tekrar secilince acik modul sekmesi yeniden kullanilir; ikinci sekme acilmaz.
        main.bring_to_front(); main.click(f'#nav a[data-newtab-mod="{g0}"]')
        mod.wait_for_url(fx.BASE + g0path)
        assert len(bc.pages) == 2, len(bc.pages)
        # Modul sekmesinden Ana Sayfa: Calisma Sayfam sekmesi yeniden kullanilir.
        # A-18 inceltme: Ana Sayfa acik ana sekmeye GECER; yeni sekme acilmaz, ana sekme yeniden yuklenmez (isaret degiskeni korunur).
        assert mod.get_attribute('#nav [data-home-main]', 'href') == '/panel' and mod.get_attribute('#nav [data-home-main]', 'target') == 'aidexa-calisma'
        main.evaluate('window.__marker=42'); main_url = main.url
        mod.click('#nav [data-home-main]')
        main.wait_for_timeout(500)
        assert len(bc.pages) == 2 and main.evaluate('window.name') == 'aidexa-calisma'
        assert main.evaluate('window.__marker') == 42 and main.url == main_url, 'ana sekme yeniden yuklendi'
        # V8 Benim Sayfam'in Calisma Sayfam ogesi de ayni davranir (modul sekmesinden V8'e gidilmis olsun).
        v8 = {'/panel/people-v1/home-assets/live-home.js': lambda r: r.fulfill(status=200, content_type='text/javascript', body=(fx.STATIC / 'live-home.js').read_text(encoding='utf-8')),
              '/panel/people-v1/home-assets/live-sync.js': lambda r: r.fulfill(status=200, content_type='text/javascript', body=(fx.STATIC / 'live-sync.js').read_text(encoding='utf-8'))}
        bc.unroute(fx.BASE + '/**'); bc.route(fx.BASE + '/**', fx.make_handler(ctx, [], None, extra=v8))
        mod.goto(fx.BASE + '/benim-sayfam'); mod.wait_for_selector('[data-page=work]')
        assert mod.evaluate('window.name') == 'aidexa-mod-' + g0
        mod.click('[data-page=work]')
        main.wait_for_timeout(500)
        assert len(bc.pages) == 2 and main.evaluate('window.__marker') == 42 and main.url == main_url
        # Ana sekme kapaliysa 'aidexa-calisma' adli yeni sekmede /panel acilir.
        main.close()
        with bc.expect_page() as pn:
            mod.click('[data-page=work]')
        newmain = pn.value; newmain.wait_for_url(fx.BASE + '/panel'); newmain.wait_for_selector('#nav .navbutton')
        assert newmain.evaluate('window.name') == 'aidexa-calisma' and len(bc.pages) == 2
        main = newmain
        bc.unroute(fx.BASE + '/**'); bc.route(fx.BASE + '/**', fx.make_handler(ctx, [], None))
        # Ikinci modulun simgesi ikinci modul sekmesini acar.
        main.bring_to_front()
        with bc.expect_page() as pi2:
            main.click(f'#nav a[data-newtab-mod="{g1}"]')
        assert pi2.value.evaluate('window.name') == 'aidexa-mod-' + g1 and len(bc.pages) == 3
        bc.close()

        # 3c) A-17 (yenilendi) / A-20: Personel ve Organizasyon bir MODULDUR (MODULLER'in ilk ogesi, yalniz yonetici); Ayarlar ve YONETIM menunun altinda.
        PEOPLE_URLS = ['/personel/icerik', '/organizasyon-yonetimi', '/kurumsal-bilgi-yonetimi', '/personel/sehir', '/personel/gelisim', '/personel/destek', '/personel/geri-bildirim']  # EXA-118: Saklama menuden Ayarlar penceresine tasindi
        # (kw, personel modulu gorunur mu, Kullanicilar ve Roller gorunur mu)
        for kw, expect_people, expect_users in (
                (dict(admin=True), True, True), (dict(admin=True, personal=False), False, True),
                (dict(admin=False, is_admin=True), True, False), (dict(admin=False, is_admin=True, personal=False), False, False),
                (dict(admin=False, is_admin=False), False, False)):
            pa, errs, _ = run(b, fx.make_context(grants, **kw), '/panel')
            labels = pa.eval_on_selector_all('#nav .navlabel', 'bs=>bs.map(b=>b.textContent)')
            assert labels == ['MODÜLLER'], (kw, labels)
            groups = pa.eval_on_selector_all('#nav [data-group]', 'bs=>bs.map(b=>b.dataset.group)')
            assert groups == (['personel'] if expect_people else []) + [g['id'] for g in sorted(permitted_groups, key=lambda g: g['order'])], (kw, groups)
            assert pa.locator('#nav [data-go^="/personel"]').count() == 0, kw  # personel ekranlari ana menude dogrudan yok; flyout'ta
            # Alt katman: Ayarlar her zaman; YONETIM yalniz yonetici servisi acikken (Kullanicilar ve Roller), aksi halde bolum gizli.
            bottom = pa.eval_on_selector_all('#navBottom > *', 'bs=>bs.map(b=>b.textContent.trim())')
            # EXA-96: YONETIM > Yenilikler sol menuden kaldirildi; yonetici yonetim ekranina /yenilikler sayfasindaki baglantidan girer.
            assert bottom == (['YÖNETİM', 'Kullanıcılar ve Roller'] if expect_users else []) + ['Ayarlar'], (kw, bottom)  # EXA-118: Ayarlar YONETIM altinda; yonetici olmayan basliksiz gorur
            assert (pa.locator('#navBottom [data-go="/admin"]').count() == 1) == expect_users, kw
            assert 'YÖNETİM' not in pa.inner_text('#nav') and 'Ortak Tanımlar' not in pa.inner_text('body'), kw
            if not (expect_users or expect_people):
                assert 'YÖNETİM' not in pa.inner_text('body'), kw
            # Ayarlar ana menu orta katmaninda degil; ust katman: Ana Sayfa, Benim Sayfam, Bildirimler.
            assert pa.locator('#nav [data-action="settings"]').count() == 0, kw
            assert pa.eval_on_selector_all('#nav > :nth-child(-n+%d)' % (7 if kw.get('personal', True) else 3), 'bs=>bs.map(b=>b.textContent.trim())') == ['Ana Sayfa'] + (['Benim Sayfam', 'GörevlerGörevler – yeni sekmede aç', 'BugünTüm görevlerGörev takvimiGelen görevlerEkip görevleriKabul ve onayRaporlar'] if kw.get('personal', True) else []) + ['Bildirimler'] + (['GörevlerTakvimSosyal'] if kw.get('personal', True) else []) + ['MODÜLLER'], kw  # GRV-K27: bildirim grupları, GRV-K29: Görevler bölümleri
            # Konum: Ayarlar ve YONETIM, MODULLER ogelerinin altinda; A-20 ek (25.12.2026): sol alttaki profil karti kaldirildi, profil yalniz sag ustte.
            assert pa.locator('.sidebar .staff, #sideName, #sideAvatar').count() == 0 and pa.locator('#profileBtn').is_visible(), kw
            lastgrp = pa.locator('#nav [data-group]').last.bounding_box()
            side = pa.locator('.sidebar').bounding_box()
            st = pa.locator('#navBottom [data-action="settings"]').bounding_box()
            assert st['y'] > lastgrp['y'] + lastgrp['height'] and st['y'] + st['height'] <= side['y'] + side['height'], (kw, st, lastgrp, side)
            if expect_users:
                # A-20 ek: YONETIM basligi ac/kapa dugmesi; ilk acilista kapali, Ayarlar gorunur kalir; secim hatirlanir.
                tg = pa.locator('#navBottom [data-admin-toggle]')
                assert tg.inner_text().strip() == 'YÖNETİM' and tg.get_attribute('aria-expanded') == 'false' and tg.locator('svg').count() == 1, kw
                assert pa.locator('#navBottom [data-admin-item]:visible').count() == 0 and pa.locator('#navBottom [data-action="settings"]').is_visible(), kw
                tg.click()
                assert tg.get_attribute('aria-expanded') == 'true' and pa.locator('#navBottom [data-admin-item]:visible').count() == pa.locator('#navBottom [data-admin-item]').count() > 0, kw
                pa.reload(); pa.wait_for_selector('#navBottom [data-action="settings"]')
                assert pa.get_attribute('#navBottom [data-admin-toggle]', 'aria-expanded') == 'true', kw
                st = pa.locator('#navBottom [data-action="settings"]').bounding_box()
            if expect_users:
                yl, yb = pa.locator('#navBottom .navlabel').bounding_box(), pa.locator('#navBottom [data-go="/admin"]').bounding_box()
                assert yl['y'] > lastgrp['y'] and yb['y'] > yl['y'] and st['y'] > yb['y'], (yl, yb, st)
            if expect_users:
                pa.click('#navBottom [data-admin-toggle]')
                assert pa.locator('#navBottom [data-admin-item]:visible').count() == 0, kw
                pa.hover('.mrk'); pa.click('#toggle')  # daraltilmis menude YONETIM ogeleri simge olarak kalir (A-16 yan panel)
                assert pa.locator('#navBottom [data-admin-item]:visible').count() == pa.locator('#navBottom [data-admin-item]').count(), kw
                pa.hover('.mrk'); pa.click('#toggle')
                pa.click('#navBottom [data-admin-toggle]')  # sonraki adimlar icin acik birak
            if expect_people:
                # Personel ve Organizasyon MODULLER'in ILK ogesi; diger moduller gibi hover flyout'u acar ve tum ekranlari listeler.
                assert pa.locator('#nav [data-group]').first.get_attribute('data-group') == 'personel'
                assert pa.locator('#nav [data-group="personel"]').bounding_box()['y'] < pa.locator('#nav [data-group]').nth(1).bounding_box()['y']
                # KAR-031: genis menude sanal Personel grubuna tiklamak alt menuyu asagi acar; tum ekranlar listelenir.
                pa.click('[data-group="personel"]')
                assert not pa.locator('#moduleFlyout').is_visible()
                assert pa.eval_on_selector_all('#nav .navsub [data-fly-url]', 'bs=>bs.map(b=>b.dataset.flyUrl)') == PEOPLE_URLS
                pa.click('[data-group="personel"]')
                assert pa.locator('#nav .navsub').count() == 0
                pa.hover('.mrk'); pa.click('#toggle')  # A-16 flyout daraltilmis menude
                pa.hover('[data-group="personel"]')
                assert pa.locator('#moduleFlyout').is_visible() and pa.locator('.fly-head b').inner_text() == 'İnsan Kaynakları Yönetimi'
                assert pa.get_attribute('#moduleFlyout .fly-title', 'href') == '/kaynak-yonetimi'
                urls = pa.eval_on_selector_all('#moduleFlyout [data-fly-url]', 'bs=>bs.map(b=>b.dataset.flyUrl)')
                assert urls == PEOPLE_URLS, urls
                titles = pa.eval_on_selector_all('#moduleFlyout [data-fly-url] span', 'bs=>bs.map(b=>b.textContent)')
                assert titles == ['İçerik', 'Organizasyon', 'Kurumsal Bilgi', 'Şehir', 'Gelişim', 'Destek', 'Geri bildirim'], titles
                pa.hover('[data-group="' + fx.CATALOG[0]['id'] + '"]')  # moduller arasi gecis: personel flyout'u hemen kapanir
                assert pa.locator('.fly-head b').inner_text() == fx.CATALOG[0]['title'] and pa.locator('.groupbutton.fly-active').count() == 1
                # Alt menu ogesine gelmek acik flyout'u kapatir.
                pa.hover('[data-group="personel"]')
                pa.hover('#navBottom [data-action="settings"]')
                assert not pa.locator('#moduleFlyout').is_visible()
                # A-18 (25.12.2026): flyout ogesi ve modul basligi ayni sekmede acilir; yeni pencere yok.
                pa.add_init_script("window.__opens=[];window.open=(u,n)=>{window.__opens.push([u,n]);return {focus(){}}}")
                pa.reload(); pa.wait_for_selector('#nav .navbutton')
                pa.hover('[data-group="personel"]')
                assert pa.evaluate('window.__opens') == []
                with pa.expect_request(lambda r: r.url == fx.BASE + PEOPLE_URLS[1] and r.is_navigation_request() and r.frame == pa.main_frame):
                    pa.click('#moduleFlyout [data-fly-url] >> nth=1')
                pa.goto(fx.BASE + '/panel'); pa.wait_for_selector('#nav .navbutton')
                assert pa.evaluate('window.__opens') == []
                pa.hover('[data-group="personel"]')
                with pa.expect_request(lambda r: r.url == fx.BASE + '/kaynak-yonetimi' and r.is_navigation_request() and r.frame == pa.main_frame):
                    pa.click('#moduleFlyout .fly-title')
                pa.goto(fx.BASE + '/panel'); pa.wait_for_selector('#nav .navbutton')
                assert pa.evaluate('window.__opens') == []
            else:
                assert pa.locator('#nav [data-group="personel"]').count() == 0 and 'Personel ve Organizasyon' not in pa.inner_text('#nav'), kw
            assert not errs, errs
            pa.close()

        # 3e) EXA-121: /personel ekrani silindi, adres yeni ekrana yonlenir (tests/test_personel_paket1.py). Yonetici olmayana menude gorunmez.
        pn, errs, _ = run(b, fx.make_context(grants, admin=False, is_admin=False), '/panel')
        assert pn.locator('#nav [data-go^="/personel"]').count() == 0 and 'Personel ve Organizasyon' not in pn.inner_text('#nav')
        pn.close()

        # 3f) A-69: Bildirimler penceresi acikken adres /bildirim; kapaninca /panel. Dogrudan /bildirim pencereyi acar.
        pb, errs, _ = run(b, ctx, '/panel')
        path = lambda: pb.evaluate('location.pathname')
        pb.click('#nav [data-action="Bildirimler"]'); pb.wait_for_selector('#detailModal.show')
        assert path() == '/bildirim' and pb.inner_text('#modalTitle') == 'Bildirimler', path()
        pb.wait_for_timeout(400); pb.keyboard.press('Escape'); pb.wait_for_function("location.pathname==='/panel'")
        pb.goto(fx.BASE + '/bildirim'); pb.wait_for_selector('#detailModal.show')
        assert path() == '/bildirim' and pb.inner_text('#modalTitle') == 'Bildirimler' and pb.evaluate('window.name') == 'aidexa-calisma'
        pb.wait_for_timeout(400); pb.keyboard.press('Escape'); pb.wait_for_function("location.pathname==='/panel'")
        # Modul sekmesinde bildirim penceresi acilir, adres degismez.
        pb.goto(fx.BASE + '/' + g0); pb.wait_for_selector('#nav .navbutton')
        pb.click('#nav [data-action="Bildirimler"]'); pb.wait_for_selector('#detailModal.show')
        assert path() == '/' + g0, path()
        assert not errs, errs
        pb.close()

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
        p, errors, _ = run(b, ctx, '/' + fx.CATALOG[2]['path'])
        assert p.locator('.apptile').count() == len(fx.CATALOG[2]['apps'])
        assert not errors, errors
        p.close()

        # 6) Profil menusu ve cikis onay penceresi (A-11).
        p, errors, posts = run(b, ctx, '/panel')
        # KAR-033 (EXA-103): profil dugmesinde bas harf korunur ve sagda tek asagi ok SVG (aria-hidden) vardir.
        # A-20 ek (25.12.2026): sol alttaki profil karti kaldirildi; profil yalniz sag ustte, tek dugme.
        assert p.locator('[data-profile]').count() == 1 and p.locator('.staff').count() == 0
        assert p.locator('#profileBtn .avatar').count() == 1
        assert p.locator('#profileBtn > .profilechev svg[aria-hidden=true]').count() == 1
        assert p.locator('#profileBtn .profilechev').is_visible()
        assert p.get_attribute('#profileBtn', 'aria-haspopup') == 'menu'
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
        p.click('#profileBtn')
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
