"""EXA-121 · Raporlar ve Sistem Ayarları gerçek veriyle (sentetik yönetici API'si, gerçek CSP).

Raporlar: boş, 401, 403, sunucu hatası; dört gerçek rapor, süzgeç, dört dosya biçimi, formül koruması, kapalı raporlar, hatırlatmalar.
Sistem Ayarları: oturum süreleri (sunucunun gerçek kayıt sınıfı), 409, kesinti, denetim kaydı; İK yöneticisinde kapalı; sabit tanımlar.
"""
import csv
import io
import sys
import tempfile
import zipfile
from datetime import timedelta
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import ik_gercek_fixture as gf  # noqa: E402
import insan_kaynaklari_fixture as fx  # noqa: E402
import admin_backend as ab  # noqa: E402
from aidexa_people.domain import today  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
from test_ik_organizasyon_gercek_browser import Dizi  # noqa: E402

RAPOR, AYAR = '/insan-kaynaklari/raporlar', '/insan-kaynaklari/sistem-ayarlari'
GORSEL = sys.argv[sys.argv.index('--gorsel') + 1] if __name__ == '__main__' and '--gorsel' in sys.argv else None
YASAK = ('Sakura', 'Kazuki', 'Prototip', 'Örnek veri', '(örnek)', 'undefined', 'NaN', '[object', '{{', 'null')
ESKI = """for (const k of ['raporlar-v1','rapor-v1','sistem-ayarlari-v1','ayarlar-v1','personel-v1','talepler-v1'])
localStorage.setItem('aidexa-prototip-'+k, JSON.stringify({v:1,sab:[{ad:'Sahte Tarayıcı Şablonu'}],son:[{ad:'Sahte Tarayıcı Raporu'}],p:[{ad:'Sahte Tarayıcı Kişisi'}]}));"""
KAPALI_NOT = 'Henüz sunucuya kaydedilmiyor'
P, Y = 'portal_session_idle_minutes', 'admin_reverify_idle_minutes'


def cek(p, ad):
    if GORSEL:
        p.wait_for_timeout(150)
        p.screenshot(path='%s/%s.png' % (GORSEL, ad), full_page=True)


def temiz(p):
    m = p.inner_text('body')
    for x in YASAK + ('Sahte Tarayıcı',):
        assert x not in m, x
    assert p.evaluate('window.__xss') is None and not p.locator('.bky-ornek-veri').count()


def tasma(t, a, yol, ad, tikla=()):
    for w in (1024, 390):
        p = t.ac(a, yol, w=w, h=844)
        for s in (None,) + tuple(tikla):
            if s:
                p.get_by_role('tab', name=s).or_(p.get_by_role('button', name=s, exact=True)).first.click()
            assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'), (yol, w, s)
            if w == 390:
                cek(p, '%s-390-%s' % (ad, 'ilk' if s is None else tikla.index(s)))


def kapilar(t, yol, kaynak):
    a = gf.Api(gf.KISILER)
    for zorla, metin, href in (({kaynak: 503}, 'Kayıtlar alınamadı', None), ({kaynak: 'kes'}, 'Sunucuya ulaşılamadı', None),
                               ({'/admin/context': 401}, '', '/giris'), ({kaynak: 403}, '', '/giris/yeniden-dogrula?next=' + yol.replace('/', '%2F'))):
        a.zorla = zorla
        p = t.ac(a, yol, bekle='#bky-durum [role=alert]')
        assert metin in p.inner_text('#bky-durum') and 'Ren Kobayashi' not in p.inner_text('body')
        assert href is None or p.locator('#bky-durum a[href="%s"]' % href).count(), zorla
        temiz(p)


def raporlar(t):
    kapilar(t, RAPOR, '/admin/leave-overview')
    p = t.ac(gf.Api(), RAPOR)
    olustur = lambda p: p.get_by_role('button', name='Oluştur', exact=True).click()
    olustur(p)
    p.wait_for_selector('main [role=alert]:has-text("Henüz aktif personel kaydı yok")')
    temiz(p)
    cek(p, 'rapor-1-bos')

    n = today()
    a = gf.Api(gf.KISILER)
    a.kisiler[1].update(basla=str(n.replace(year=n.year - 2) if (n.month, n.day) != (2, 29) else n - timedelta(days=730)), probation_end=str(n + timedelta(days=4)))
    a.kisiler[3]['first_name'] = '=HYPERLINK("x")'
    a.bakiye['kisi-1'] = dict(carry=4, earned=14, used=3, pending=0, as_of=n - timedelta(days=5), reference='İK-1')
    a.talep('kisi-1', 'annual', 5, 5, st='approved', charged=5)
    p = t.ac(a, RAPOR, once=ESKI)
    m = p.inner_text('main')
    assert '%d çalışan kaydı' % len(gf.KISILER) in m and 'Bu oturumda henüz rapor oluşturulmadı' in m
    for ad in ('Mesai', 'Zimmet', 'İşe alım', 'Harcama ve avans'):
        b = p.locator('main .card', has=p.locator('b', has_text=ad)).get_by_role('button', name='Seç')
        assert b.is_disabled() and b.get_attribute('title') == KAPALI_NOT, ad
    assert 'Ren Kobayashi' in m  # deneme bitişi ve çalışma yılı hatırlatması
    cek(p, 'rapor-2-olustur')
    secim = p.locator('main select').first

    def al(tur, bicim):
        secim.select_option(label=tur)
        p.get_by_role('button', name=bicim, exact=True).click()
        olustur(p)
        with p.expect_download() as d:
            p.locator('#son').get_by_role('button', name='İndir').first.click()
        with tempfile.TemporaryDirectory() as k:
            yol = Path(k) / 'r'
            d.value.save_as(yol)
            return d.value.suggested_filename, yol.read_bytes()
    ad, b = al('Personel listesi', 'CSV')
    s = list(csv.reader(io.StringIO(b.decode('utf-8-sig')), delimiter=';'))
    assert ad.endswith(str(n) + '.csv') and len(s) == len(gf.KISILER) + 1 and s[0][0] == 'Ad soyad', (ad, s[:2])
    assert any(r[0].startswith("'=HYPERLINK") for r in s) and not any(r[0].startswith('=') for r in s)
    _, b = al('İzin bakiye', 'CSV')
    r = next(r for r in csv.reader(io.StringIO(b.decode('utf-8-sig')), delimiter=';') if r[0] == 'Ren Kobayashi')
    assert r[2:6] == ['18', '3', '5', '10'], r
    ad, b = al('Kıdem', 'Excel')
    z = zipfile.ZipFile(io.BytesIO(b))
    assert ad.endswith('.xlsx') and z.testzip() is None and '1–3 yıl' in ''.join(z.read(x).decode('utf-8') for x in z.namelist() if x.endswith('.xml'))
    assert al('Lokasyon dağılımı', 'PDF')[1][:5] == b'%PDF-' and al('Lokasyon dağılımı', 'PNG')[1][:4] == b'\x89PNG'
    assert p.locator('#son tbody tr').count() == 5 and not a.yazmalar
    # Birim süzgeci alt birimleri de kapsar; kişisi olmayan seçimde rapor oluşmaz.
    secim.select_option(label='Personel listesi')
    p.locator('main').get_by_label('Birim').select_option(label=a.b('IKM')['name'])
    p.get_by_label('Çalışan türü').select_option(label='Deneme süresinde')
    olustur(p)
    assert p.locator('#son tbody tr').count() == 6
    p.locator('main').get_by_label('Birim').select_option(label=a.b('IDM')['name'])
    olustur(p)
    p.wait_for_selector('main [role=alert]:has-text("Bu seçimde kayıt yok")')
    cek(p, 'rapor-3-son')
    p.get_by_role('tab', name='Şablonlar').click()
    assert 'Kayıtlı şablon yok' in p.inner_text('main')
    for ad in ('Şablon ekle', 'Kural ekle'):
        b = p.locator('main button', has_text=ad).first
        assert b.is_disabled() and b.get_attribute('title') == KAPALI_NOT, ad
    temiz(p)
    cek(p, 'rapor-4-sablon')
    tasma(t, a, RAPOR, 'rapor')


class AyarApi(gf.Api):
    """Oturum süresi ve denetim sunucunun gerçek kayıt sınıfından geçer; portal yöneticisi değilse 403."""
    def __init__(self, dizin, admin=True, **kw):
        super().__init__(gf.KISILER, **kw)
        self.admin, self.servis, self.kes = admin, ab.Admin(None, ab.Store(str(Path(dizin) / 'yonetim.sqlite'))), False

    def portal(self, yontem, islem, d):
        if not self.admin:
            return 403, None
        if self.kes:
            return 'kes', None
        if yontem == 'GET':
            return 200, {'session_view': lambda: {'session': self.servis.store.session_settings()}, 'audit': self.servis.store.audit}[islem]()
        self.yazmalar.append((islem, d))
        try:
            return 200, {'result': self.servis.mutate('kisi-0', islem, d)}
        except ab.Conflict as e:
            return 409, {'error': str(e)}
        except ab.Rejected as e:
            return 400, {'error': str(e)}


def ayarlar(t):
    with tempfile.TemporaryDirectory() as dizin:
        for alt in 'ab':
            (Path(dizin) / alt).mkdir()
        # İK yöneticisi: süreler ve denetim kapalı, kalan sekmeler açık.
        p = t.ac(AyarApi(dizin + '/a', admin=False), AYAR)
        p.wait_for_selector('main:has-text("yalnız Portal Yöneticisi görür")')
        assert not p.locator('input[type=number]').count() and not p.locator('main table').count()
        temiz(p)
        cek(p, 'ayar-1-ik')
        p.get_by_role('tab', name='Denetim Kaydı').click()
        assert 'yalnız Portal Yöneticisi görür' in p.inner_text('main') and not p.locator('main table').count()

        a = AyarApi(dizin + '/b')
        a.talep('kisi-1', 'annual', 5, 5)
        a.belge('kisi-3')
        p = t.ac(a, AYAR, once=ESKI)
        portal, yon, kaydet = p.get_by_label('Portal oturumu', exact=True), p.get_by_label('Yönetici yeniden doğrulama', exact=True), p.locator('main section').get_by_role('button', name='Kaydet')
        portal.wait_for()
        assert portal.input_value() == yon.input_value() == '120' and kaydet.is_disabled() and 'Henüz değişiklik kaydı yok' in p.inner_text('main')
        for kotu in ('14', '481', '60.5', ''):
            portal.fill(kotu)
            p.wait_for_selector('main [role=alert]:has-text("15 ile 480")')
            assert kaydet.is_disabled(), kotu
        portal.fill('60')
        assert '120 dk yerine 60 dk olur' in p.inner_text('main')
        cek(p, 'ayar-2-oturum')
        kaydet.click()
        d = p.get_by_role('dialog')
        assert 'Portal oturumu: 120 dk → 60 dk' in d.inner_text()
        cek(p, 'ayar-3-onay')
        d.get_by_role('button', name='Vazgeç').click()
        assert not a.yazmalar
        kaydet.click()
        d.get_by_role('button', name='Kaydet').click()
        p.wait_for_selector('.tt:has-text("Oturum süreleri kaydedildi")')
        assert a.yazmalar == [('session_settings', {'changes': [{'key': P, 'minutes': 60, 'version': 0}]})]
        assert a.servis.store.session_minutes(P) == 60 and 'Portal oturumu: 120 → 60 dk' in p.inner_text('main') and 'Aiko Tanaka' in p.inner_text('main table')
        # Başka yönetici aynı ayarı değiştirmiş: 409, güncel değer yeniden alınır; yanıt kesilirse başarı denmez.
        a.servis.store.set_session_settings('kisi-1', [{'key': P, 'minutes': 90, 'version': 1}])
        portal.fill('30')
        kaydet.click()
        d.get_by_role('button', name='Kaydet').click()
        p.wait_for_selector('main [role=alert]:has-text("başka bir yönetici")')
        p.wait_for_selector('main:has-text("Kayıtlı değer: 90 dk")')
        assert a.servis.store.session_minutes(P) == 90
        a.kes = True
        kaydet.click()
        d.get_by_role('button', name='Kaydet').click()
        p.wait_for_selector('main [role=alert]:has-text("bilinmiyor")')
        a.kes = False
        assert a.servis.store.session_minutes(P) == 90

        def sekme(ad, no):
            p.get_by_role('tab', name=ad).click()
            temiz(p)
            cek(p, 'ayar-%s' % no)
            return p.inner_text('main')
        m = sekme('Denetim Kaydı', '4-denetim')
        assert 'Reddedildi' in m and 'Oturum süresi değişti' in m
        p.get_by_role('combobox', name='İşlem').select_option(label='Rol değişti')
        assert 'Bu süzgece uyan kayıt yok' in p.inner_text('main')
        p.get_by_role('button', name='Süzgeci temizle').click()
        satir = p.locator('main tbody tr')
        hepsi = satir.count()
        p.get_by_role('combobox', name='Sonuç').select_option(label='Reddedildi')
        assert 0 < satir.count() < hepsi
        p.get_by_role('button', name='Süzgeci temizle').click()
        p.get_by_role('searchbox').last.fill('→ 60')
        assert 0 < satir.count() < hepsi
        p.locator('main input[type=date]').first.fill('2999-01-01')
        assert 'Bu süzgece uyan kayıt yok' in p.inner_text('main')
        p.get_by_role('button', name='Süzgeci temizle').click()
        assert satir.count() == hepsi and p.get_by_role('button', name='Dışa aktar (CSV)').is_disabled()
        assert 'Yetki tanımları' in sekme('Görev Yetkileri', '5-yetki')
        m = sekme('Onay Akışları', '6-akis')
        assert all(x[1] in m for x in gf.IZIN_TURLERI) and '1 açık' in m and 'Aile bilgisi değişikliği' in m
        m2 = sekme('Bildirim Kuralları', '7-bildirim')
        assert 'E-posta ve SMS gönderilmez' in m2 and 'Bildirim şablonları' in m2 and 'Sessiz saat henüz sunucuya kaydedilmiyor' in m2
        m3 = sekme('Talep Tanımları', '8-talep')
        assert 'Çalışma belgesi' in m3 and 'Bilgi İşlem' in m3 and 'Mezuniyet' in m3
        for b in p.locator('main section button').all():
            assert b.is_disabled() and b.get_attribute('title') == KAPALI_NOT
        tasma(t, a, AYAR, 'ayar', ('Onay Akışları', 'Denetim Kaydı'))
    kapilar(t, AYAR, '/admin/leave-overview')


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        t = Dizi(b)
        sec = [f for f in (raporlar, ayarlar) if f.__name__ in sys.argv] or [raporlar, ayarlar]
        for f in sec:
            f(t)
        b.close()
        assert not t.hata, t.hata[:5]
    print('PASS')


if __name__ == '__main__':
    main()
