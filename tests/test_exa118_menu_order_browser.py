"""EXA-118 (kullanici karari 23.12.2026): sol menu sirasi, tek uygulamali moduller, gizli modul, Ayarlar ve Saklama.

Sira ve adlar bilerek elle yazilidir; catalog.json'dan turetilmez. Canli DB/Keycloak kullanilmaz.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import portal_v10_fixture as fx  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

ORDER = ['Eğitim Akademisi', 'İSG Yönetimi', 'Sosyal Yardım Yönetimi', 'Lojistik ve Dağıtım Yönetimi', 'Mali İşlem ve Kontrol Yönetimi',
         'Belge Koçan Yönetimi', 'Arşiv Yönetimi', 'İdari İşler Yönetimi', 'Kalite ve Denetim Yönetimi', 'Afet Acil Durum Yönetimi',
         'Küresel Araştırma ve Kaynak Geliştirme', 'Proje ve Kurumsal Gelişim']
SINGLE = {'isg-yonetimi': ('/isg', ['Risk değerlendirme', 'İSG kayıtları', 'Kontroller']),
          'belge-kocan-yonetimi': ('/belge-kocan', ['Görevlerim', 'Genel Durum', 'Talep', 'Belge Stoğu', 'İşlemler', 'Klasör İşlemleri', 'Raporlar', 'Ayarlar ve Tanımlar']),
          'arsiv-yonetimi': ('/arsiv', ['Arşiv kayıtları', 'Sınıflandırma', 'Arama'])}
HIDDEN = ('Kurumsal Bilgi, Belge ve Arşiv Yönetimi', 'Dijital Talimat ve Tebliğ', 'Dokümantasyon')
texts = lambda p, sel: p.eval_on_selector_all(sel, 'bs=>bs.map(b=>b.textContent.trim())')


def open_page(b, ctx, path, width=1366, name=None):
    p = b.new_page(viewport={'width': width, 'height': 1000}); errors = []
    if name: p.add_init_script(f"window.name={name!r}")
    p.on('pageerror', lambda e: errors.append(str(e)))
    p.add_init_script("window.__opens=[];window.open=(u,n)=>{window.__opens.push([u,n]);return {focus(){}}}")
    p.route('**/*', fx.make_handler(ctx, []))
    p.goto(fx.BASE + path); p.wait_for_selector('#navBottom [data-action="settings"]')
    return p, errors


def main():
    grants = [a['slug'] for g in fx.CATALOG for a in g['apps']]
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])
        for admin in (True, False):
            p, errors = open_page(b, fx.make_context(grants, admin=admin), '/panel')
            assert texts(p, '#nav [data-group] .navtext') == (['İnsan Kaynakları Yönetimi'] if admin else []) + ORDER, texts(p, '#nav [data-group] .navtext')
            assert texts(p, '#navBottom > *') == (['YÖNETİM', 'Kullanıcılar ve Roller'] if admin else []) + ['Ayarlar']
            body = p.inner_text('body')
            for t in HIDDEN: assert t not in body, t
            for gid, (url, sections) in SINGLE.items():
                p.click(f'[data-group="{gid}"] .chev')
                assert texts(p, '#nav .navsub .fly-app') == sections, (gid, texts(p, '#nav .navsub .fly-app'))
                assert p.locator('#nav .navsub .fly-expand').count() == 0
                # A-18 (25.12.2026): bolum ayni sekmede acilir; yeni pencere yok.
                nav_to = lambda pre: (lambda r: r.is_navigation_request() and r.frame == p.main_frame and r.url.startswith(fx.BASE + pre))
                with p.expect_request(nav_to(url + '/')):
                    p.locator('#nav .navsub .fly-app').nth(1).click()
                p.wait_for_selector('#navBottom [data-action="settings"]')
                assert p.evaluate('window.__opens') == [] and p.url.startswith(fx.BASE + url + '/'), p.url
                # Varilan sayfada ayni modulun alt menusu acik kalir.
                assert p.get_attribute(f'[data-group="{gid}"]', 'aria-expanded') == 'true' and texts(p, '#nav .navsub .fly-app') == sections
                p.goto(fx.BASE + '/panel'); p.wait_for_selector('#navBottom [data-action="settings"]')
                # Modul adina basinca sayfa degismez; alt menusu yerinde acilir (A-18, 25.12.2026).
                p.click(f'[data-group="{gid}"] .navtext')
                assert p.evaluate('window.__opens') == [] and p.url == fx.BASE + '/panel', p.url
                assert texts(p, '#nav .navsub .fly-app') == sections
                # Yalniz "Yeni sekmede ac" simgesi modulu kendi adli sekmesinde acar; ana sekme yerinde kalir.
                p.click(f'#nav a[data-newtab-mod="{gid}"]')
                assert p.evaluate('window.__opens') == [[url, 'aidexa-mod-' + gid]] and p.url == fx.BASE + '/panel', p.evaluate('window.__opens')
                p.reload(); p.wait_for_selector('#navBottom [data-action="settings"]')
            p.click('#navBottom [data-action="settings"]'); p.wait_for_selector('#detailModal.show')
            saklama = p.locator('#detailModal [data-go="/personel/saklama"]')
            assert saklama.count() == (1 if admin else 0), admin
            if admin: assert saklama.is_visible() and 'saklama' in saklama.inner_text()
            assert not errors, errors
            p.close()
        # Modul sekmesi (A-18 simgesiyle acilan): tek uygulamali modulde bolumler dogrudan; aktif bolum isaretli.
        p, errors = open_page(b, fx.make_context(grants), '/isg/kontroller', name='aidexa-mod-isg-yonetimi')
        assert texts(p, '#nav .navlabel') == ['İSG Yönetimi'] and texts(p, '#nav .subnav .appbutton') == SINGLE['isg-yonetimi'][1]
        assert texts(p, '#nav .subnav .active') == ['Kontroller'] and not errors, errors
        p.close()
        # Ana sekme (A-18, 25.12.2026): ayni sayfa; tam menu durur, ISG alt menusu acik ve Kontroller secili.
        p, errors = open_page(b, fx.make_context(grants), '/isg/kontroller')
        assert texts(p, '#nav [data-group] .navtext') == ORDER and p.get_attribute('[data-group="isg-yonetimi"]', 'aria-expanded') == 'true'
        assert texts(p, '#nav .navsub .fly-app') == SINGLE['isg-yonetimi'][1]
        assert texts(p, '#nav .navsub .selected .fly-app') == ['Kontroller'] and not errors, (texts(p, '#nav .navsub .selected .fly-app'), errors)
        p.close()
        # Menuden kalkan uygulamanin adresi yetkili kullanicida calismayi surdurur.
        p, errors = open_page(b, fx.make_context(grants), '/dokumantasyon')
        assert 'Dokümantasyon' in p.inner_text('#content') and not errors, errors
        b.close()
    print('PASS')


if __name__ == '__main__':
    main()
