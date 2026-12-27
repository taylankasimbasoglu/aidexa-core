"""EXA-121: İnsan Kaynakları Yönetimi açıkken sol menü; gerçek kayıt ekranları YÖNETİM › Bilgi ve Haber Tanımları içinde."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import portal_v10_fixture as fx  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

EKRANLAR = ['İçerik', 'Organizasyon', 'Kurumsal Bilgi', 'Şehir', 'Gelişim', 'Destek', 'Geri bildirim']
texts = lambda p, sel: p.eval_on_selector_all(sel, 'bs=>bs.map(b=>b.textContent.trim())')


def open_page(b, admin, hr, acik=False, yol='/panel'):
    ctx = fx.make_context([a['slug'] for g in fx.CATALOG for a in g['apps']], admin=admin)
    ctx['hr_available'] = hr
    ctx['hr_open'] = acik
    p = b.new_page(viewport={'width': 1366, 'height': 1000})
    errors = []
    p.on('pageerror', lambda e: errors.append(str(e)))
    p.add_init_script("window.__opens=[];window.open=(u,n)=>{window.__opens.push([u,n]);return {focus(){}}}")
    yeni = lambda r: r.fulfill(status=200, content_type='text/html', body='<p>yeni ekran</p>')
    p.route('**/*', fx.make_handler(ctx, [], extra={EGITIM: yeni, ZIMMET: yeni}))
    p.goto(fx.BASE + yol)
    if yol == '/panel':
        p.wait_for_selector('#navBottom [data-action="settings"]')
    return p, errors


EGITIM, ZIMMET = '/insan-kaynaklari/df-egitim-akademisi', '/insan-kaynaklari/zimmet-paneli'


def egitim_ve_zimmet(b):
    """A-261: modül açıkken Eğitim Akademisi çalışan ekranı açar, boş Zimmet Yönetimi kalkar, İSG Yönetimi kalır."""
    p, errors = open_page(b, True, True, True)
    assert texts(p, '#nav .grouprow .navtext')[:3] == ['İnsan Kaynakları Yönetimi', 'Eğitim Akademisi', 'İSG Yönetimi'], texts(p, '#nav .grouprow .navtext')
    assert texts(p, '#nav .navtext').count('Eğitim Akademisi') == 1
    assert p.get_attribute('#nav a[data-newtab-mod="egitim-akademisi"]', 'href') == EGITIM
    p.click('#nav [data-group="idari-isler-ve-kurumsal-varlik-yonetimi"]')
    alt = ' '.join(texts(p, '#nav .navsub .fly-app'))
    assert 'Demirbaş' in alt and 'Zimmet' not in alt, alt
    assert p.locator('a[href="/zimmet"],a[href="/akademi"]').count() == 0
    p.route(fx.BASE + EGITIM, lambda r: r.fulfill(status=204, body=''))
    with p.expect_request(lambda r: r.is_navigation_request() and r.url == fx.BASE + EGITIM):
        p.click(f'#nav [data-hr="{EGITIM}"]')
    assert not errors, errors
    for eski, yeni in (('/egitim', EGITIM), ('/akademi', EGITIM), ('/zimmet', ZIMMET), ('/zimmet/devir', ZIMMET)):  # eski yer imleri
        p, errors = open_page(b, True, True, True, eski)
        p.wait_for_url(fx.BASE + yeni)
        assert not errors, errors
    # İnsan Kaynakları yetkisi olmayan kişi boş sayfaları da görmez; diğer modülleri sürer.
    p, errors = open_page(b, False, False, True)
    ad = texts(p, '#nav .navtext')
    assert 'Eğitim Akademisi' not in ad and 'İSG Yönetimi' in ad and p.locator('[data-hr]').count() == 0 and not errors
    p, errors = open_page(b, False, False, True, '/zimmet')
    p.wait_for_selector('text=Sayfa bulunamadı')
    assert not errors, errors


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
                p.hover('.mrk'); p.click('#toggle')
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
                p.hover('.mrk'); p.click('#toggle')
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
        egitim_ve_zimmet(b)
        b.close()
    print('PASS')


if __name__ == '__main__':
    main()
