"""EXA-121 · Raporlar ve Sistem Ayarları gerçek veriyle (sentetik yönetici API'si, gerçek CSP).

Raporlar: boş, 401, 403, sunucu hatası; on bir gerçek rapor, tarih aralığı, süzgeç, dört dosya biçimi, formül koruması, çalıştırma kaydı, şablon, kural, puantör yetkisi.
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
GORSEL = sys.argv[sys.argv.index('--gorsel') + 1] if '--gorsel' in sys.argv else None
YASAK = ('Sakura', 'Kazuki', 'Prototip', 'Örnek veri', '(örnek)', 'undefined', 'NaN', '[object', '{{', 'null')
ESKI = """for (const k of ['raporlar-v1','rapor-v1','sistem-ayarlari-v1','ayarlar-v1','personel-v1','talepler-v1'])
localStorage.setItem('aidexa-prototip-'+k, JSON.stringify({v:1,sab:[{ad:'Sahte Tarayıcı Şablonu'}],son:[{ad:'Sahte Tarayıcı Raporu'}],p:[{ad:'Sahte Tarayıcı Kişisi'}]}));"""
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


class RaporApi(gf.Api):
    def oku(self, yol):
        if yol == '/admin/para/harcama':
            n = str(today())
            return {'acik': True, 'neden': '', 'kategoriler': [], 'kisiler': [], 'log': [], 'items': [dict(id='h1', tur='harcama', subject='kisi-1', tarih=n, tutar=12_550, durum='onay', at=n), dict(id='h2', tur='avans', subject='kisi-3', tutar=100_000, durum='odendi', at='2019-01-05T10:00:00+03:00')]}
        if yol == '/admin/recruitment':
            u = self.b('IKM')['id']
            return {'definitions': [dict(id='s1', kind='stage', name='Görüşme')], 'log': [], 'positions': [dict(id='p1', unit_id=u, no='2026-001', title='İK Uzmanı', status='open', opened_on='2026-12-01'), dict(id='p2', unit_id=u, no='2026-002', title='Şoför', status='pending', opened_on=None)],
                    'candidates': [dict(id='c1', position_id='p1', full_name='Aday Deneme', stage_id='s1')]}
        return super().oku(yol)


def raporlar(t):
    kapilar(t, RAPOR, '/admin/leave-overview')
    p = t.ac(gf.Api(), RAPOR)
    olustur = lambda p: p.get_by_role('button', name='Oluştur', exact=True).click()
    olustur(p)
    p.wait_for_selector('main [role=alert]:has-text("Henüz aktif personel kaydı yok")')
    temiz(p)
    cek(p, 'rapor-1-bos')

    n = today()
    a = RaporApi(gf.KISILER)
    a.kisiler[1].update(basla=str(n.replace(year=n.year - 2) if (n.month, n.day) != (2, 29) else n - timedelta(days=730)), probation_end=str(n + timedelta(days=4)))
    a.kisiler[3]['first_name'] = '=HYPERLINK("x")'
    a.bakiye['kisi-1'] = dict(carry=4, earned=14, used=3, pending=0, as_of=n - timedelta(days=5), reference='İK-1')
    a.talep('kisi-1', 'annual', 5, 5, st='approved', charged=5)
    a.egitimler = [dict(id='e1', subject='kisi-1', training_id=gf.TEMEL_ISG, completed=str(n - timedelta(days=300)), expires=str(n + timedelta(days=20)))]
    kk = a.kayit('zimmet', 'zkat', dict(ad='Bilişim', ac='', on=True))
    km = a.kayit('zimmet', 'zkalem', dict(cat=kk, ad='Dizüstü bilgisayar', marka='X', model='Y', on=True))
    a.kayit('zimmet', 'zdemirbas', dict(no=1, k=km, seri='S1', d='2026-11-02', st='Zimmette', tut='İmzalı', alis='2026-01-02', bedel=1, loc='', raf='', used=False, yen=None, tpl=None, rtpl=None, hg=''), 'kisi-1')
    dn = a.kayit('egitim', 'egtdonem', dict(ad='2026 Güz', bas='2026-09-01', bit='2026-12-31', sinav=[dict(tarih='2026-10-01', gecme=60), dict(tarih='2026-12-01', gecme=70)], alanlar=[], norm=[]))
    a.kayit('egitim', 'egtsonuc', dict(donem=dn, sinav=1, puan=85), 'kisi-1')
    a.rapor_veri = {'mesai': [dict(subject='kisi-1', day=str(n), shift='Gündüz', worktime='Tam gün', source='manual', net=475, late=5, extra=0, **{'in': '09:05', 'out': '18:00'})], 'puantaj': [dict(subject='kisi-1', worked=10, normal=4800, overtime=90, leave=1, absent=0)]}
    a.rapor_aday, a.hatirlat = ['kisi-0', 'kisi-1'], {'probation': [{'date': str(n + timedelta(days=4)), 'text': 'Ren Kobayashi'}]}
    p = t.ac(a, RAPOR, once=ESKI)
    m = p.inner_text('main')
    assert '%d çalışan kaydı' % len(gf.KISILER) in m and 'Henüz rapor oluşturulmadı' in m and 'Henüz etkin kural yok' in m and 'Henüz sunucuya' not in m
    assert not p.locator('main button[disabled]').count() and p.locator('main .card', has=p.locator('b')).get_by_role('button', name='Seç').count() == 10
    cek(p, 'rapor-2-olustur')
    secim = p.locator('main select').first

    def al(tur, bicim):
        secim.select_option(label=tur)
        p.get_by_role('button', name=bicim, exact=True).click()
        olustur(p)
        p.wait_for_selector('main [role=status]:has-text("Rapor hazır")')
        with p.expect_download() as d:
            p.get_by_text('İndir (').click()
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
    assert p.locator('#son tbody tr').count() == 5 and [y[2]['name'] for y in a.yazmalar] == ['Personel listesi', 'İzin bakiye', 'Kıdem', 'Lokasyon dağılımı', 'Lokasyon dağılımı']
    csvden = lambda tur: list(csv.reader(io.StringIO(al(tur, 'CSV')[1].decode('utf-8-sig')), delimiter=';'))[1:]
    assert csvden('Mesai')[0][3:] == ['Gündüz', 'Tam gün', '09:05', '18:00', '7:55', '0:05', '0:00', 'Elle']
    assert csvden('İSG eğitim geçerlilikleri')[0][-2:] == ['20', 'Yaklaşıyor'] and csvden('Eğitim Akademisi başarı')[0][2:] == ['2026 Güz', 'Sınav 1', '85', 'Başarılı']
    assert [r[2:] for r in csvden('Harcama ve avans')] == [['Harcama', n.strftime('%d.%m.%Y'), '125,5', 'Onaylandı']]
    assert csvden('Zimmet')[0][2:] == ['Dizüstü bilgisayar', '02.11.2026', '—', 'Zimmette'] and [r[3:5] for r in csvden('İşe alım')] == [['Aday Deneme', 'Görüşme'], ['Aday yok', 'Onay bekliyor']]
    # Puantaj: yetki verilmeden oluşturulamaz; yetki portalda verilir, sonuncusu kaldırılamaz.
    secim.select_option(label='Puantaj raporu')
    olustur(p)
    p.wait_for_selector('main [role=alert]:has-text("puantör yetkiniz kapalı")')
    p.get_by_role('switch', name='Aiko Tanaka puantaj yetkisi').click()
    p.wait_for_selector('main [role=status]:has-text("puantör yapıldı")')
    assert csvden('Puantaj raporu')[0][2:] == ['10', '80:00', '1:30', '1', '0']
    p.get_by_role('switch', name='Aiko Tanaka puantaj yetkisi').click()
    p.wait_for_selector('main [role=status]:has-text("En az bir puantör kalmalı")')
    assert p.get_by_role('switch', name='Aiko Tanaka puantaj yetkisi').get_attribute('aria-checked') == 'true'
    # Aralık ters girilemez; listeden yeniden indirme güncel kayıtla çalışır.
    secim.select_option(label='Mesai')
    p.get_by_label('Başlangıç').fill(str(n + timedelta(days=1)))
    olustur(p)
    p.wait_for_selector('main [role=alert]:has-text("Bitiş tarihi başlangıçtan önce olamaz")')
    with p.expect_download():
        p.locator('#son').get_by_role('button', name='İndir').first.click()
    p.reload()
    p.wait_for_selector('#son tbody tr')
    sira = p.locator('#son tbody tr').count()
    assert sira == 12
    # Birim süzgeci alt birimleri de kapsar; kişisi olmayan seçimde rapor oluşmaz.
    secim.select_option(label='Personel listesi')
    p.locator('main').get_by_label('Birim').select_option(label=a.b('IKM')['name'])
    p.get_by_label('Çalışan türü').select_option(label='Deneme süresinde')
    olustur(p)
    p.wait_for_selector('main [role=status]:has-text("Rapor hazır")')
    assert p.locator('#son tbody tr').count() == sira + 1
    p.locator('main').get_by_label('Birim').select_option(label=a.b('IDM')['name'])
    olustur(p)
    p.wait_for_selector('main [role=alert]:has-text("Bu seçimde kayıt yok")')
    cek(p, 'rapor-3-son')
    p.get_by_role('tab', name='Şablonlar').click()
    assert 'Kayıtlı şablon yok' in p.inner_text('main') and 'Henüz kural yok' in p.inner_text('main')
    pen = p.get_by_role('dialog')
    p.get_by_role('button', name='Şablon ekle').click()
    pen.get_by_role('button', name='Şablonu kaydet').click()
    assert 'Şablon adı 3 ile 60 karakter' in pen.inner_text()
    pen.get_by_label('Şablon adı').fill('Aylık izin özeti')
    pen.get_by_label('Veri kaynağı (modül)').select_option(label='İzin Takvimi · İzin bakiye')
    pen.get_by_role('checkbox', name='Bakiye tarihi').click()
    pen.get_by_label('Zamanlama').select_option(label='Aylık')
    pen.get_by_role('button', name='Şablonu kaydet').click()
    assert 'Zamanlı şablonda en az bir alıcı seçin' in pen.inner_text()
    pen.get_by_role('checkbox', name='İK ekibi').click()
    cek(p, 'rapor-5-sablon-pencere')
    pen.get_by_role('button', name='Şablonu kaydet').click()
    p.wait_for_selector('main .tb td:has-text("Aylık izin özeti")')
    d = a.yazmalar[-1][2]['data']
    assert d['schedule'] == {'type': 'aylik', 'time': '08:00', 'monthday': 1} and d['recipients'] == ['ik'] and d['fields'] == ['ad', 'birim', 'hak', 'kullanilan', 'ileri', 'kalan'], d
    p.get_by_role('button', name='Aylık izin özeti şablonunu sil').click()
    assert 'zamanlaması etkin' in p.get_by_role('alertdialog').inner_text() and not p.get_by_role('alertdialog').get_by_role('button', name='Sil').count()
    p.get_by_role('alertdialog').get_by_role('button', name='Kapat').click()
    p.get_by_role('button', name='Aylık izin özeti şablonunu çoğalt').click()
    p.wait_for_selector('main .tb td:has-text("(kopya)")')
    p.get_by_role('button', name='Aylık izin özeti (kopya) şablonunu çalıştır').click()
    p.wait_for_selector('main [role=status]:has-text("çalıştırıldı")')
    assert a.raporlar[-1]['template_id'] == a.tanim[-1]['id'] and 'Şablon çalıştırıldı' in p.inner_text('main')
    a.zorla = {('PUT', '/admin/hr/definitions/report_template/' + a.tanim[-1]['id']): (409, 'Kayıt değişti')}
    p.get_by_role('button', name='Pasife al: Aylık izin özeti (kopya)').click()
    p.get_by_role('alertdialog').get_by_role('button', name='Pasife al').click()
    p.wait_for_selector('[role=alertdialog] [role=alert]:has-text("Kayıt değişti")')
    a.zorla = {}
    p.get_by_role('alertdialog').get_by_role('button', name='Pasife al').click()
    p.wait_for_selector('main .tb .ch.n')
    p.get_by_role('button', name='Aylık izin özeti (kopya) şablonunu sil').click()
    p.get_by_role('alertdialog').get_by_role('button', name='Sil').click()
    p.get_by_role('button', name='Aylık izin özeti (kopya) şablonunu sil').wait_for(state='detached')
    # Kural: eşik sınırı, kayıt, aç/kapat; sağlık muayenesi kuralı kurulamaz.
    p.get_by_role('button', name='Kural ekle').click()
    assert pen.locator('option[value=health]').get_attribute('disabled') is not None
    pen.get_by_label('Olay').select_option(value='probation')
    pen.get_by_label('Eşik (gün önce)').fill('400')
    pen.get_by_role('button', name='Kuralı kaydet').click()
    assert 'Eşik 1 ile 365' in pen.inner_text()
    pen.get_by_label('Eşik (gün önce)').fill('14')
    pen.get_by_role('button', name='Kuralı kaydet').click()
    p.wait_for_selector('main section[aria-label="Akıllı hatırlatma kuralları"]:has-text("Ren Kobayashi")')
    assert a.yazmalar[-1][2]['data'] == {'event': 'probation', 'threshold': 14, 'recipients': ['ik']}
    p.get_by_role('switch', name='Deneme süresi bitişi kuralı etkin').click()
    p.wait_for_selector('main:has-text("Pasif · hatırlatma gitmez")')
    assert 'Kural pasife alındı' in p.inner_text('main section[aria-label="Son değişiklikler"]')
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
        p.get_by_label('Kişi, işlem veya değer ara').fill('rol değişti')
        assert 'Bu süzgece uyan kayıt yok' in p.inner_text('main')
        p.get_by_role('button', name='Süzgeci temizle').click()
        satir = p.locator('main tbody tr')
        hepsi = satir.count()
        p.get_by_role('combobox', name='Sonuç').select_option(label='Reddedildi')
        assert 0 < satir.count() < hepsi
        p.get_by_role('button', name='Süzgeci temizle').click()
        p.get_by_role('searchbox').last.fill('→ 60')
        assert 0 < satir.count() < hepsi
        p.locator('main input.tarih-g').first.fill('2999-01-01')
        assert 'Bu süzgece uyan kayıt yok' in p.inner_text('main')
        p.get_by_role('button', name='Süzgeci temizle').click()
        assert satir.count() == hepsi
        # Modüllerin işlem kayıtları: sunucu süzer, sayfa sayfa gelir; dışa aktarma görünen satırları yazar.
        a.denetim = [dict(module=m, action=i, object=o, at='2026-12-%02dT09:00:00+03:00' % g, by=k, target=h) for m, i, o, g, k, h in (
            ('tanim', 'update', 'quiet_hours', 5, 'Ren Kobayashi', None), ('hassas', 'view', 'IBAN', 4, 'Aiko Tanaka', 'Yui Sato'), ('borc', 'Yeni avans kaydı', None, 3, 'Aiko Tanaka', '<img src=x onerror=window.__xss=1>'))]
        p.get_by_role('combobox', name='Modül').select_option('hassas')
        p.wait_for_selector('main tbody tr:has-text("IBAN")')
        assert satir.count() == 1 and 'Yui Sato' in satir.inner_text() and 'Hassas bilgi görüntüleme' in satir.inner_text()
        p.get_by_role('button', name='Süzgeci temizle').click()
        p.wait_for_selector('main tbody tr:has-text("Sessiz saat")')
        p.get_by_role('button', name='Daha fazla göster').click()
        p.wait_for_selector('main tbody tr:has-text("Yeni avans kaydı")')
        assert not p.get_by_role('button', name='Daha fazla göster').count() and satir.count() == hepsi + 3
        with p.expect_download() as ind:
            p.get_by_role('button', name='Dışa aktar (CSV)').click()
        metin = Path(ind.value.path()).read_text('utf-8')
        assert metin.startswith('\ufeffTarih;Kişi;Modül') and 'IBAN' in metin and ind.value.suggested_filename == 'Denetim_Kaydi.csv'
        assert 'Yetki tanımları' in sekme('Görev Yetkileri', '5-yetki')

        # Onay akışları: bütçe akışı düzenlenir; adım kaldırma, sıra, eşik, gerekçe zorunluluğu.
        m = sekme('Onay Akışları', '6-akis')
        assert all(x[1] in m for x in gf.IZIN_TURLERI) and '1 açık' in m and 'Aile bilgisi değişikliği' in m and 'Harcama (İK onaylı)' in m
        s2 = p.locator('main tbody tr', has_text='Bütçe revizyonu (yüksek tutar)')
        assert 'Varsayılan' in s2.inner_text() and s2.get_by_role('button', name='Sil').is_disabled() and p.locator('main tbody tr', has_text='Belge talebi').get_by_role('button', name='Düzenle').is_disabled()
        s2.get_by_role('button', name='Düzenle').click()
        d = p.get_by_role('dialog', name='Onay akışı')
        cek(p, 'ayar-6a-akis-pencere')
        d.get_by_role('button', name='Kaydet').click()
        assert 'gerekçesini yazın' in d.inner_text()
        d.get_by_role('button', name='Adımı sil').nth(1).click()
        p.wait_for_timeout(120)
        d.locator('.pd-cubuk').get_by_role('button', name='Kapat').click()  # KAR-055: düğmeyle yapılan değişiklik de sorulur
        d.get_by_role('button', name='Yazmaya devam et').click()
        d.get_by_label('Koşul: tutar farkı', exact=False).fill('15')
        d.get_by_label('Değişiklik gerekçesi', exact=False).fill('İki onay yeterli')
        d.get_by_role('button', name='Kaydet').click()
        p.wait_for_selector('.tt:has-text("akışı kaydedildi")')
        assert a.yazmalar[-1][2]['data'] == {'code': 'butce_yuksek', 'steps': ['İK Müdürü', 'Genel Müdür'], 'limit': 15, 'reason': 'İki onay yeterli'} and 'v1' in s2.inner_text() and '%15' in s2.inner_text()
        assert 'Eklendi · İki onay yeterli' in p.inner_text('main')
        p.get_by_role('button', name='Tümünü okundu say').click()
        p.wait_for_selector('.tt:has-text("okundu sayıldı")')
        assert a.tanim_okunan == 1 and p.get_by_role('button', name='Tümünü okundu say').is_disabled()
        s2.get_by_role('button', name='Düzenle').click()
        d.get_by_label('Koşul: tutar farkı', exact=False).fill('0')
        d.get_by_label('Değişiklik gerekçesi', exact=False).fill('Hatalı eşik')
        d.get_by_role('button', name='Kaydet').click()
        d.get_by_role('alert').wait_for()
        d.get_by_label('Koşul: tutar farkı', exact=False).fill('25')
        d.get_by_role('button', name='Kaydet').click()
        d.wait_for(state='detached')
        s2.get_by_role('button', name='Sürüm geçmişi').click()
        h = p.get_by_role('dialog', name='Sürüm geçmişi')
        h.locator('tbody tr').first.wait_for()
        assert 'Güncel' in h.locator('tbody tr').first.inner_text() and 'Eşik (%)' in h.inner_text()
        cek(p, 'ayar-6b-surum')
        h.get_by_role('button', name='Bu sürüme geri al').click()
        p.wait_for_selector('.tt:has-text("sürümüne geri alındı")')
        assert a.yazmalar[-1][2]['data']['limit'] == 15 and 'v3' in s2.inner_text()
        s2.get_by_role('button', name='Sil').click()
        p.get_by_role('dialog').get_by_role('button', name='Kaydet').click()
        p.wait_for_selector('.tt:has-text("varsayılana döndü")')
        assert 'Varsayılan' in s2.inner_text() and '%10' in s2.inner_text()

        # Bildirim: zorunlu kural kapatılamaz; metin ve değişken; sessiz saat.
        m2 = sekme('Bildirim Kuralları', '7-bildirim')
        assert 'E-posta ve SMS gönderilmez' in m2 and 'Bildirim şablonları' in m2
        assert p.get_by_role('switch', name='Yeni izin talebi bildirimi').is_disabled()
        p.get_by_role('switch', name='Akıllı hatırlatma bildirimi').click()
        g = p.get_by_role('dialog')
        g.get_by_label('Değişiklik gerekçesi', exact=False).fill('Şimdilik kapalı')
        g.get_by_role('button', name='Kaydet').click()
        p.wait_for_selector('.tt:has-text("bildirimi kapatıldı")')
        assert p.get_by_role('switch', name='Akıllı hatırlatma bildirimi').get_attribute('aria-checked') == 'false' and a.yazmalar[-1][2]['active'] is False
        sb = p.get_by_role('region', name='Bildirim şablonları').locator('tbody tr', has_text='Vekil seçildiniz')
        sb.get_by_role('button', name='Düzenle').click()
        k = p.get_by_role('dialog', name='Bildirim şablonu')
        k.get_by_label('Konu', exact=False).fill('{tc} yerine')
        k.get_by_label('Değişiklik gerekçesi', exact=False).fill('Metin kısaltıldı')
        k.get_by_role('button', name='Kaydet').click()
        k.get_by_role('alert').wait_for()
        assert 'yalnız şu değişkenler' in k.inner_text()
        k.get_by_label('Konu', exact=False).fill('Vekilsiniz:')
        k.get_by_role('button', name='{kisi}').click()
        assert 'Vekilsiniz: Ad Soyad' in k.inner_text()
        cek(p, 'ayar-7a-sablon')
        k.get_by_role('button', name='Kaydet').click()
        k.wait_for(state='detached')
        assert 'Vekilsiniz: {kisi}' in sb.inner_text()
        ss = p.get_by_role('region', name='Sessiz saat varsayılanı')
        assert ss.get_by_role('button', name='Kaydet').is_disabled()
        ss.get_by_label('Sessiz saat uygula').check()
        ss.get_by_label('Başlangıç').fill('21:30')
        ss.get_by_role('button', name='Kaydet').click()
        p.wait_for_selector('.tt:has-text("Sessiz saat varsayılanı kaydedildi")')
        assert a.yazmalar[-1][2]['data'] == {'on': True, 'start': '21:30', 'end': '07:00'} and ss.get_by_role('button', name='Kaydet').is_disabled()

        # Talep türü: pasife alma gerekçeyle; ad ve form alanları sabittir.
        m3 = sekme('Talep Tanımları', '8-talep')
        assert 'Çalışma belgesi' in m3 and 'Bilgi İşlem' in m3 and 'Mezuniyet' in m3
        tr = p.locator('main tbody tr', has_text='SGK hizmet dökümü')
        assert tr.get_by_role('button', name='Düzenle').is_disabled()
        tr.get_by_role('button', name='Pasife al').click()
        g.get_by_label('Değişiklik gerekçesi', exact=False).fill('Artık e-Devlet’ten alınıyor')
        g.get_by_role('button', name='Kaydet').click()
        p.wait_for_selector('.tt:has-text("pasife alındı")')
        assert 'Pasif' in tr.inner_text() and tr.get_by_role('button', name='Etkinleştir').is_enabled() and a.yazmalar[-1][2] == {'version': None, 'active': False, 'data': {'group': 'belge', 'code': 'sgk', 'reason': 'Artık e-Devlet’ten alınıyor'}}
        assert not p.evaluate('window.__xss') and p.evaluate('JSON.stringify(localStorage)').find('approval_flow') < 0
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
