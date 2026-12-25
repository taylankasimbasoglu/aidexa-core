"""EXA-121: İnsan Kaynakları Yönetimi açıkken sol menü; gerçek kayıt ekranları YÖNETİM › Bilgi ve Haber Tanımları içinde."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import portal_v10_fixture as fx  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

EKRANLAR = ['İçerik', 'Organizasyon', 'Kurumsal Bilgi', 'Şehir', 'Gelişim', 'Destek', 'Geri bildirim']
texts = lambda p, sel: p.eval_on_selector_all(sel, 'bs=>bs.map(b=>b.textContent.trim())')


def open_page(b, admin, hr):
    ctx = fx.make_context([a['slug'] for g in fx.CATALOG for a in g['apps']], admin=admin)
    ctx['hr_available'] = hr
    p = b.new_page(viewport={'width': 1366, 'height': 1000})
    errors = []
    p.on('pageerror', lambda e: errors.append(str(e)))
    p.add_init_script("window.__opens=[];window.open=(u,n)=>{window.__opens.push([u,n]);return {focus(){}}}")
    p.route('**/*', fx.make_handler(ctx, []))
    p.goto(fx.BASE + '/panel')
    p.wait_for_selector('#navBottom [data-action="settings"]')
    return p, errors


def main():
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])
        p, errors = open_page(b, True, True)
        assert p.locator('#nav [data-hr]').count() == 1 and p.locator('#nav [data-group="personel"]').count() == 0
        assert texts(p, '#navBottom > *') == ['YÖNETİM', 'Bilgi ve Haber Tanımları', 'Kullanıcılar ve Roller', 'Ayarlar']
        # A-18 (25.12.2026): yalniz "Yeni sekmede ac" simgesi modulu kendi sekmesinde acar; ada tiklamak ayni sekmede acar.
        assert p.get_attribute('#nav a[data-newtab-mod="insan-kaynaklari"]', 'href') == '/insan-kaynaklari'
        p.click('#nav a[data-newtab-mod="insan-kaynaklari"]')
        assert p.evaluate('window.__opens') == [['/insan-kaynaklari', 'aidexa-mod-insan-kaynaklari']]
        assert p.url == fx.BASE + '/panel' and p.locator('#moduleFlyout').is_hidden()
        # 204: istek gorulur, sayfa degismez; yarim kalan gecis sonraki acilisi kesmez.
        p.route(fx.BASE + '/insan-kaynaklari', lambda r: r.fulfill(status=204, body=''))
        with p.expect_request(lambda r: r.is_navigation_request() and r.frame == p.main_frame and r.url == fx.BASE + '/insan-kaynaklari'):
            p.click('#nav [data-hr]')
        p.goto(fx.BASE + '/panel'); p.wait_for_selector('#navBottom [data-action="settings"]')
        assert p.evaluate('window.__opens') == []
        p.click('#navBottom [data-admin-toggle]')  # A-20 ek: YONETIM ilk acilista kapali; ac
        for collapsed in (False, True):  # geniş ve daraltılmış menüde sağa açılır
            if collapsed:
                p.click('#toggle')
            p.click('#navBottom [data-group="personel"]')
            assert p.locator('#moduleFlyout').is_visible()
            box = p.locator('#moduleFlyout').bounding_box()
            assert box['y'] >= 0 and box['y'] + box['height'] <= 1000, box
            assert texts(p, '#moduleFlyout .fly-app') == EKRANLAR, texts(p, '#moduleFlyout .fly-app')
            p.keyboard.press('Escape')
            assert p.locator('#moduleFlyout').is_hidden()
            if collapsed:  # A-16 ek (25.12.2026): daraltilmis menude uzerine gelmek de alt menuyu acar
                p.mouse.move(900, 600); p.hover('#navBottom [data-group="personel"]')
                assert p.locator('#moduleFlyout').is_visible() and texts(p, '#moduleFlyout .fly-app') == EKRANLAR
                p.mouse.move(900, 600); p.wait_for_timeout(250)
                assert p.locator('#moduleFlyout').is_hidden()
                p.click('#toggle')
        p.click('#navBottom [data-group="personel"]')
        with p.expect_request(lambda r: r.is_navigation_request() and r.frame == p.main_frame and r.url == fx.BASE + '/organizasyon-yonetimi'):
            p.locator('#moduleFlyout .fly-app').nth(1).click()
        assert p.evaluate('window.__opens') == []  # A-18: ayni sekmede
        assert not errors, errors
        # İK yöneticisi rolü: modülü görür, yönetici ekranlarını görmez.
        p, errors = open_page(b, False, True)
        assert p.locator('#nav [data-hr]').count() == 1 and texts(p, '#navBottom > *') == ['Ayarlar'] and not errors
        # Yetkisiz kişi hiçbirini görmez.
        p, errors = open_page(b, False, False)
        assert p.locator('[data-hr],[data-group="personel"]').count() == 0 and not errors
        b.close()
    print('PASS')


if __name__ == '__main__':
    main()
