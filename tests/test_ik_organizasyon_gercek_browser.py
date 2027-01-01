"""EXA-121 · Organizasyon Tanımları ve iki Organizasyon Şeması gerçek veriyle (sentetik yönetici API'si, gerçek CSP).

Yükleniyor, boş, 401, 403, sunucu hatası ve kesinti; birim/tür/unvan ekleme, düzenleme, kapatma, birleştirme gövdeleri
(sunucunun gerçek doğrulayıcısından geçer); 409; tarayıcı kaydının etkisizliği; zararlı metin; 390 piksel.
"""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import ik_gercek_fixture as gf  # noqa: E402
import insan_kaynaklari_fixture as fx  # noqa: E402
import insan_kaynaklari as ik  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

TANIM, SEMA, TAM = ('/insan-kaynaklari/' + a for a in ('organizasyon-tanimlari', 'organizasyon-semasi', 'organizasyon-semasi-tam-sayfa'))
ORNEK = ('Sakura Ota', 'Sakura Ohno', 'Kazuki Kubo', 'Haruto Fujimoto', 'Örnek veri', 'Prototip')
ESKI = """const d=JSON.stringify({v:1,units:[{k:'SAHTE',ad:'Sahte Tarayıcı Birimi',tur:'BIRIM',ust:'',lok:'',mt:'',fb:'',ord:1,aktif:true}],kadro:[],titles:[],locs:[],types:[],p:[],s:{}});
for (const k of ['organizasyon-v1','personel-v1','personel-ek-v1','bildirimler-v1','talepler-v1','isebaslatma-v1','sema-v1','sema-tam-v1']) localStorage.setItem('aidexa-prototip-'+k, d);"""


class Dizi:
    def __init__(self, b):
        self.b, self.hata = b, []

    def ac(self, api, yol, w=1440, h=1000, once=None, bekle='main h1, .sh-ttl, header'):
        c = self.b.new_context(timezone_id='Europe/Istanbul', viewport={'width': w, 'height': h})
        c.route('**/*', api.handler(fx.handler(fx.make_app(fx.YONETICI))))
        if once:
            c.add_init_script(once)
        p = c.new_page()
        p.on('pageerror', lambda x: self.hata.append((yol, str(x)[:300])))
        p.on('console', lambda m: self.hata.append((yol, m.text[:300])) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
        p.goto(fx.BASE + yol)
        p.wait_for_selector(bekle)
        return p


def form(p, etiket):
    return p.get_by_role('dialog').get_by_label(etiket)


def kaydet(p, metin):
    p.get_by_role('dialog').get_by_role('button', name='Kaydet').click()
    p.wait_for_selector('.tt:has-text("%s")' % metin)


def durumlar(t):
    a = gf.Api()
    a.zorla['/admin/units'] = 503
    for yol in (TANIM, SEMA, TAM):
        a.zorla = {'/admin/units': 503}
        p = t.ac(a, yol, bekle='#bky-durum [role=alert]')
        assert 'Kayıtlar alınamadı' in p.inner_text('body') and 'Yönetim Kurulu' not in p.inner_text('body')
        a.zorla = {}
        p.get_by_role('button', name='Yeniden dene').click()
        p.wait_for_selector('text=Genel Müdürlük')
        assert not p.locator('#bky-durum').count() and not p.locator('.bky-ornek-veri').count()
        a.zorla = {'/admin/context': 401}
        p = t.ac(a, yol, bekle='#bky-durum [role=alert]')
        assert p.locator('#bky-durum a').first.get_attribute('href') == '/giris'
        a.zorla = {'/admin/units': 403}
        p = t.ac(a, yol, bekle='#bky-durum [role=alert]')
        assert p.get_by_role('link', name='Yeniden doğrula').get_attribute('href') == '/giris/yeniden-dogrula?next=' + yol.replace('/', '%2F')
        a.zorla = {'/admin/units': 'kes'}
        p = t.ac(a, yol, bekle='#bky-durum [role=alert]')
        assert 'Sunucuya ulaşılamadı' in p.inner_text('#bky-durum')
        for x in ORNEK[:4]:
            assert x not in p.inner_text('body')
    # Yükleniyor: birim yanıtı bekletilirken ekran kurulmaz.
    c = t.b.new_context(timezone_id='Europe/Istanbul')
    a.zorla, bekleyen = {}, []
    ele = a.handler(fx.handler(fx.make_app(fx.YONETICI)))
    c.route('**/*', lambda r: bekleyen.append(r) if r.request.url.endswith('/admin/units') else ele(r))
    p = c.new_page()
    p.goto(fx.BASE + SEMA)
    p.wait_for_selector('#bky-durum [role=status]')
    assert 'Kayıtlar yükleniyor' in p.inner_text('body') and not p.locator('header').count()
    p.wait_for_timeout(200)
    ele(bekleyen[0])
    p.wait_for_selector('text=Genel Müdürlük')
    # Boş: hiç birim yok.
    for yol in (SEMA, TAM):
        p = t.ac(gf.Api(bos=True), yol, bekle='#bky-durum')
        p.wait_for_selector('text=Henüz birim tanımı yok')
    p = t.ac(gf.Api(bos=True), TANIM)
    assert 'Henüz birim tanımı yok' in p.inner_text('main')


def birimler(t):
    a = gf.Api(gf.KISILER)
    p = t.ac(a, TANIM)
    assert '39 / 39 birim aktif' in p.inner_text('main') and p.locator('tbody tr').count() == 39
    assert 'Aiko Tanaka' in p.inner_text('.sh-user')
    assert 'Henüz sunucuya kaydedilmiyor' not in p.content()
    kok = p.locator('tbody tr', has=p.locator('code', has_text='YK')).first
    assert kok.get_by_label('Yukarı taşı').is_disabled() and kok.get_by_label('Aşağı taşı').is_disabled() and kok.get_by_label('Sil').is_enabled()
    p.get_by_role('button', name='Birim ekle').click()
    kaydet_btn = p.get_by_role('dialog').get_by_role('button', name='Kaydet')
    kaydet_btn.click()
    assert 'Birim kodu boş olamaz' in p.inner_text('[role=dialog]') and not a.yazmalar
    form(p, 'Birim kodu').fill('veri')
    form(p, 'Birim adı').fill('Veri Birimi')
    form(p, 'Üst birim').select_option('BTM')
    form(p, 'Lokasyon').select_option(label='Genel Merkez')
    form(p, 'Birim yöneticisi unvanı').select_option('Temsilci')
    form(p, 'Fonksiyonel bağ').select_option('IKM')
    kaydet(p, 'Birim sunucuya kaydedildi')
    m, y, g = a.yazmalar[-1]
    assert m == 'PUT' and y.startswith('/admin/units/') and g == {
        'code': 'VERI', 'name': 'Veri Birimi', 'parentId': a.b('BTM')['id'], 'active': True, 'version': None, 'typeId': gf.kimlik('tur', 'BIRIM'),
        'managerTitle': 'Temsilci', 'functionalUnitId': a.b('IKM')['id'], 'locationId': gf.kimlik('lok', '0034')}, g
    satir = p.locator('tbody tr', has=p.locator('code', has_text='VERI'))
    assert 'Veri Birimi' in satir.inner_text() and 'Genel Merkez' in satir.inner_text()
    # Düzenleme: yalnız değişen ek alan gider, birim yöneticisi gibi alanlar gövdede yer almaz.
    satir.get_by_label('Düzenle').click()
    assert form(p, 'Birim kodu').is_disabled()
    form(p, 'Birim adı').fill('Veri ve Rapor Birimi')
    kaydet(p, 'Birim sunucuya kaydedildi')
    assert a.yazmalar[-1][2] == {'code': 'VERI', 'name': 'Veri ve Rapor Birimi', 'parentId': a.b('BTM')['id'], 'active': True, 'version': 1}
    # Başka oturum kaydı değiştirmişse: 409 metni görünür, form açık kalır, başarı bildirilmez.
    satir.get_by_label('Düzenle').click()
    a.b('VERI')['version'] = 9
    form(p, 'Birim adı').fill('Eski Sayfa')
    p.wait_for_selector('.tt', state='detached')
    kaydet_btn.click()
    p.wait_for_selector('[role=dialog] [role=alert]')
    assert 'Kayıt değişti. Güncel bilgiyi yeniden alın. Liste yenilendi' in p.inner_text('[role=dialog]')
    assert not p.locator('.tt').count() and a.b('VERI')['name'] == 'Veri ve Rapor Birimi'
    p.get_by_role('button', name='Vazgeç').click()
    # Yanıt kesilirse başarı denmez.
    satir.get_by_label('Düzenle').click()
    form(p, 'Birim adı').fill('Kesinti')
    a.zorla[('PUT', '/admin/units/' + a.b('VERI')['id'])] = 'kes'
    kaydet_btn.click()
    p.wait_for_selector('[role=dialog] [role=alert]')
    assert 'yazılıp yazılmadığı bilinmiyor' in p.inner_text('[role=dialog]') and not p.locator('.tt').count()
    a.zorla.clear()
    p.get_by_role('button', name='Vazgeç').click()
    satir.get_by_label('Pasife al').click()
    p.get_by_role('dialog').get_by_role('button', name='Pasife al').click()
    p.wait_for_selector('.tt:has-text("pasife alındı")')
    assert a.yazmalar[-1][2] == {'code': 'VERI', 'name': 'Veri ve Rapor Birimi', 'parentId': a.b('BTM')['id'], 'active': False, 'version': 9}
    # Personeli olan birim kapatılamaz; istek gönderilmez.
    n = len(a.yazmalar)
    p.locator('tbody tr', has=p.locator('code', has_text='IKM')).get_by_label('Pasife al').click()
    assert '2 personel bu birime bağlı' in p.inner_text('[role=dialog]') and len(a.yazmalar) == n
    p.get_by_role('button', name='Tamam').click()
    assert not any('RED' in x for x in a.yazmalar)
    return a, p


def turler_unvanlar(t, a, p):
    p.get_by_role('tab', name='Birim türleri').click()
    p.get_by_role('button', name='Tür ekle').click()
    form(p, 'Tür adı').fill('Atölye')
    form(p, 'Kod').fill('atolye')
    assert form(p, 'Varsayılan yönetici unvanı').evaluate('e => e.tagName') == 'SELECT'
    p.get_by_role('dialog').get_by_role('button', name='Kaydet').click()
    assert 'Varsayılan yönetici unvanını seçin.' in p.inner_text('[role=dialog]')
    form(p, 'Varsayılan yönetici unvanı').select_option('Temsilci')
    kaydet(p, 'Birim türü sunucuya kaydedildi')
    assert a.yazmalar[-1][2] == {'code': 'ATOLYE', 'name': 'Atölye', 'defaultManagerTitle': 'Temsilci', 'sortOrder': 110, 'active': True, 'version': None}
    satir = p.locator('tbody tr', has=p.locator('code', has_text='ATOLYE'))
    satir.get_by_label('Sil').click()
    p.get_by_role('dialog').get_by_role('button', name='Sil').click()
    p.wait_for_selector('.tt:has-text("Atölye silindi")')
    assert a.yazmalar[-1][0] == 'DELETE' and a.yazmalar[-1][2] == {'version': 1} and not satir.count()

    p.locator('tbody tr', has=p.locator('code', has_text='DIREKTORLUK')).get_by_label('Düzenle').click()
    assert form(p, 'Varsayılan yönetici unvanı').evaluate('e => e.selectedOptions[0].text') == 'Direktör (unvan listesinde yok)'
    p.get_by_role('button', name='Vazgeç').click()

    # A-289: unvanın adı değişince birimin yönetici unvanı da değişir; kullanılan unvan kapatılamaz
    p.get_by_role('tab', name='Unvanlar').click()
    p.locator('tbody tr', has=p.locator('button.nm', has_text='Bilgi Teknolojileri Müdürü')).get_by_label('Düzenle').click()
    form(p, 'Unvan adı').fill('Bilgi Teknolojileri ve Yazılım Müdürü')
    kaydet(p, 'Unvan sunucuya kaydedildi · 1 birimin yönetici unvanı da değişti')
    p.get_by_role('tab', name='Birimler').click()
    p.locator('tbody tr', has=p.locator('code', has_text='BTM')).first.get_by_label('Düzenle').click()
    assert form(p, 'Birim yöneticisi unvanı').input_value() == 'Bilgi Teknolojileri ve Yazılım Müdürü'
    p.get_by_role('button', name='Vazgeç').click()

    p.get_by_role('tab', name='Unvanlar').click()
    p.get_by_role('button', name='Unvan ekle').click()
    form(p, 'Unvan adı').fill('Veri Uzmanı')
    form(p, 'Unvan grubu').select_option(label='Uzman Kadrosu')
    kaydet(p, 'Unvan sunucuya kaydedildi')
    assert a.yazmalar[-1] == ('POST', '/admin/titles', {'name': 'Veri Uzmanı', 'groupId': gf.kimlik('grup', 'Uzman Kadrosu')})
    satir = p.locator('tbody tr', has=p.locator('button.nm', has_text='Veri Uzmanı'))
    satir.get_by_label('Düzenle').click()
    form(p, 'Unvan adı').fill('Veri Kıdemli Uzmanı')
    kaydet(p, 'Unvan sunucuya kaydedildi')
    assert a.yazmalar[-1][2] == {'version': 1, 'name': 'Veri Kıdemli Uzmanı'}
    p.locator('tbody tr', has=p.locator('button.nm', has_text='Bilgi Teknolojileri Uzmanı')).get_by_label('Birleştir').click()
    p.get_by_role('dialog').get_by_label('Hedef unvan').select_option(gf.kimlik('unvan', 'Veri Uzmanı'))
    assert '1 kişi "Veri Kıdemli Uzmanı" unvanına taşınır' in p.inner_text('[role=dialog]')
    p.get_by_role('dialog').get_by_role('button', name='Birleştir').click()
    p.wait_for_selector('.tt:has-text("1 kişi taşındı")')
    assert a.yazmalar[-1][2] == {'targetId': gf.kimlik('unvan', 'Veri Uzmanı'), 'version': 1}

    p.get_by_role('tab', name='Kadro').click()
    p.locator('button.pk', has_text='Bilgi Teknolojileri Müdürlüğü').click()
    m = p.inner_text('main')
    assert '<img src=x' in m and 'Veri Kıdemli Uzmanı' in m and p.evaluate('window.__xss') is None
    assert not any('RED' in x for x in a.yazmalar)


def tost(p, metin):
    p.wait_for_selector('.tt:has-text("%s")' % metin)


def sayi(satir, n):
    satir.locator('td').nth(1).get_by_text(str(n), exact=True).wait_for()


def sira_ve_silme(t):
    a = gf.Api(gf.KISILER)
    p = t.ac(a, TANIM)
    satir = lambda k: p.locator('tbody tr', has=p.locator('code', has_text=k))
    kodlar = lambda: [x for x in p.locator('tbody code').all_inner_texts() if x in ('IKM', 'IDM', 'MIFM')]
    assert kodlar() == ['IKM', 'IDM', 'MIFM'] and satir('IKM').get_by_label('Yukarı taşı').is_disabled()
    satir('IDM').get_by_label('Yukarı taşı').click()
    tost(p, 'sıra yukarı alındı')
    assert a.yazmalar[-1] == ('POST', '/admin/units/%s/move' % a.b('IDM')['id'], {'direction': 'up', 'version': 1}) and kodlar() == ['IDM', 'IKM', 'MIFM']
    p.reload()  # sıra sunucudan gelir
    p.wait_for_selector('tbody code')
    assert kodlar() == ['IDM', 'IKM', 'MIFM'] and 'Sıra değiştirildi (yukarı)' in p.inner_text('aside.au')
    # Bağlı kişi ve alt birim: istek gitmeden nedeni yazılır.
    n = len(a.yazmalar)
    satir('IKM').get_by_label('Sil').click()
    assert '2 personel bu birime bağlı' in p.inner_text('[role=dialog]') and len(a.yazmalar) == n
    p.get_by_role('button', name='Tamam').click()
    satir('KGID').get_by_label('Sil').click()
    assert 'alt birim bu birime bağlı' in p.inner_text('[role=dialog]') and len(a.yazmalar) == n
    p.get_by_role('button', name='Tamam').click()
    # Ekranda görünmeyen bağın nedenini sunucu yazar.
    a.b('KBIM')['titles'] = ['Temsilci']
    satir('KBIM').get_by_label('Sil').click()
    p.get_by_role('dialog').get_by_role('button', name='Sil').click()
    p.wait_for_selector('[role=dialog]:has-text("İşlem yapılamadı")')
    assert '1 unvan kadrosu tanımlı' in p.inner_text('[role=dialog]') and satir('KBIM').count() == 1
    p.get_by_role('button', name='Tamam').click()
    a.b('KBIM')['titles'] = []
    satir('KBIM').get_by_label('Sil').click()
    p.get_by_role('dialog').get_by_role('button', name='Sil').click()
    tost(p, 'silindi')
    assert a.yazmalar[-1] == ('DELETE', '/admin/units/' + gf.kimlik('birim', 'KBIM'), {'version': 1}) and not satir('KBIM').count() and 'Birim silindi' in p.inner_text('aside.au')
    p.context.close()


def lokasyon_kadro(t):
    a = gf.Api(gf.KISILER)
    p = t.ac(a, TANIM)
    p.get_by_role('tab', name='Lokasyonlar').click()
    satir = lambda ad: p.locator('tbody tr', has=p.locator('button.nm', has_text=ad))
    assert p.locator('thead th').all_inner_texts() == ['Ad', 'Tür', 'Şehir', 'Adres', 'Bağlı olduğu yer', 'Personel', 'Durum', 'İşlem']
    assert [x.strip() for x in satir('Ege Temsilciliği').locator('td').all_inner_texts()][:7] == ['Ege Temsilciliği', 'Temsilcilik', 'İzmir', '—', 'Genel Merkez', '1', 'Aktif']
    p.get_by_role('button', name='Lokasyon ekle').click()
    p.get_by_role('dialog').get_by_role('button', name='Kaydet').click()
    assert 'Lokasyon adı boş olamaz' in p.inner_text('[role=dialog]')
    form(p, 'Ad').first.fill('Deneme Şubesi')
    form(p, 'Tür').select_option('sube')
    form(p, 'Şehir').select_option('ankara')
    form(p, 'Bağlı olduğu yer').select_option(label='Ankara Şube')
    form(p, 'Adres').fill('Örnek Mah. No 1')
    kaydet(p, 'Lokasyon sunucuya kaydedildi')
    m, y, g = a.yazmalar[-1]
    assert m == 'PUT' and y.startswith('/admin/locations/') and g == {'name': 'Deneme Şubesi', 'kind': 'sube', 'cityCode': 'ankara', 'address': 'Örnek Mah. No 1', 'parentId': gf.kimlik('lok', '0006'), 'active': True, 'version': None}, g
    assert 'Örnek Mah. No 1' in satir('Deneme Şubesi').inner_text() and 'Lokasyon eklendi' in p.inner_text('aside.au')
    satir('Genel Merkez').first.get_by_label('Düzenle').click()  # kendisine bağlı olan seçilemez
    assert 'Ege Temsilciliği' not in form(p, 'Bağlı olduğu yer').inner_text()
    p.get_by_role('button', name='Vazgeç').click()
    satir('Ege Temsilciliği').get_by_label('Pasife al').click()
    assert '1 personel ve 1 aktif birim bu lokasyona bağlı' in p.inner_text('[role=dialog]')
    p.get_by_role('dialog').get_by_role('button', name='Pasife al').click()
    tost(p, 'pasife alındı')
    assert a.yazmalar[-1][2]['active'] is False and a.yazmalar[-1][2]['version'] == 1

    p.get_by_role('tab', name='Kadro').click()
    p.locator('button.pk', has_text='İnsan Kaynakları Müdürlüğü').click()
    ky = p.locator('tbody tr', has_text='İnsan Kaynakları Yöneticisi')
    huc = lambda r: [x.strip() for x in r.locator('td').all_inner_texts()][1:4]
    assert huc(ky) == ['—', '1', '0'] and ky.get_by_label('Kadroyu azalt').is_disabled()
    for n, v in ((1, 1), (2, 2), (3, 3)):
        ky.get_by_label('Kadroyu artır').click()
        sayi(ky, n)
        assert a.yazmalar[-1][2] == {'norm': n, 'version': v}, a.yazmalar[-1]
    assert huc(ky) == ['3', '1', '2']
    for n in (2, 1):
        ky.get_by_label('Kadroyu azalt').click()
        sayi(ky, n)
    assert ky.get_by_label('Kadroyu azalt').is_disabled() and ky.get_by_label('Kadroyu azalt').get_attribute('title') == 'Dolu kadro azaltılamaz'
    p.get_by_label('Eklenecek unvan').select_option(label='Temsilci (%s)' % next(g['name'] for g in a.gruplar if g['id'] == a.unvan('Temsilci')['group_id']))
    p.get_by_role('button', name='Kadro ekle').click()
    tost(p, 'Temsilci kadrosu eklendi')
    tm = p.locator('tbody tr', has_text='Temsilci')
    assert huc(tm) == ['1', '0', '1'] and a.yazmalar[-1] == ('PUT', '/admin/units/%s/titles/%s' % (a.b('IKM')['id'], a.unvan('Temsilci')['id']), {'norm': 1, 'version': None})
    tm.get_by_label('Kadroyu azalt').click()
    tm.wait_for(state='detached')
    assert 'Kadro: Temsilci 1 → 0' in p.inner_text('aside.au') and 'Seçili kayıt: İnsan Kaynakları Müdürlüğü' in p.inner_text('aside.au')
    assert not any('RED' in x for x in a.yazmalar)
    p.context.close()


def gizle_ve_gecmis(t):
    a = gf.Api(gf.KISILER)
    a.norm['IKM', 'İnsan Kaynakları Yöneticisi'] = [3, 1]
    if 'İnsan Kaynakları Yöneticisi' not in a.b('IKM')['titles']:
        a.b('IKM')['titles'].append('İnsan Kaynakları Yöneticisi')
    for yol in (SEMA, TAM):
        p = t.ac(a, yol)
        p.get_by_role('button', name='İstisnalar').first.click()
        sec = p.get_by_label('Pozisyon ekle')
        l = [x for x in sec.locator('option').all_inner_texts() if 'İnsan Kaynakları Yöneticisi' in x]
        assert len(l) == 3 and sum('Boş kadro' in x for x in l) == 2, (yol, l)  # norm 3, dolu 1: iki boş kadro
        sec.select_option(label=next(x for x in l if 'Ren Kobayashi' in x))
        p.get_by_role('button', name='Şemada gösterme').click()
        tost(p, 'şemada gösterilmeyecek')
        assert a.gizli['items'] == ['k:kisi-1'], a.gizli
        p.reload()
        p.wait_for_selector('text=Genel Müdürlük')
        assert 'Ren Kobayashi' not in p.inner_text('body'), yol
        diger = t.ac(a, TAM if yol == SEMA else SEMA)  # liste iki şemada ortaktır
        diger.wait_for_selector('text=Genel Müdürlük')
        assert 'Ren Kobayashi' not in diger.inner_text('body')
        diger.context.close()
        p.get_by_role('button', name='İstisnalar').first.click()
        a.gizli['version'] += 1  # başka oturum değiştirdi: uyarı, liste yenilenir
        p.get_by_role('button', name='İstisnaları kaldır').click()
        tost(p, 'Gizlenenler listesi değişti')
        assert a.gizli['items'] == ['k:kisi-1']
        p.get_by_role('button', name='İstisnaları kaldır').click()
        tost(p, 'İstisnalar kaldırıldı')
        assert a.gizli['items'] == [] and 'Ren Kobayashi' in p.inner_text('body')
        p.context.close()
    # Geçmiş tarihli yapı: o günün birimleri ve yerleşimi; güncel kayıt değişmez.
    import copy
    eski = copy.deepcopy(a)
    eski.b('BTM')['name'] = 'Bilgi İşlem Müdürlüğü'
    eski.kisiler[1]['birim'] = 'BTM'
    a.gecmis['2026-12-01'] = {'day': '2026-12-01', 'units': eski.oku('/admin/units')['items'], 'people': [{k: x[k] for k in ('subject', 'unit_id', 'active', 'titles', 'manager')} for x in eski.oku('/admin/hr/people')['items'][:6]]}
    p = t.ac(a, TAM)
    assert 'Bilgi Teknolojileri Müdürlüğü' in p.inner_text('body') and p.get_by_label('Yapı tarihi').locator('option').all_inner_texts()[1:] == ['01.12.2026']
    p.get_by_label('Yapı tarihi').select_option('2026-12-01')
    p.wait_for_url('**?tarih=2026-12-01')
    p.wait_for_selector('text=Yapı tarihi 01.12.2026')
    m = p.inner_text('body')
    assert 'Bilgi İşlem Müdürlüğü' in m and 'Bilgi Teknolojileri Müdürlüğü' not in m and '6 personel' in m and p.get_by_label('Yapı tarihi').input_value() == '2026-12-01'
    p.get_by_label('Yapı tarihi').select_option('')
    p.wait_for_function('() => document.body && document.body.innerText.includes("Bilgi Teknolojileri Müdürlüğü")')
    assert 'tarih=' not in p.url
    p = t.ac(a, TAM + '?tarih=2020-01-01', bekle='#bky-durum [role=alert]')
    assert 'Bu tarih için yapı kaydı yok' in p.inner_text('body')
    p.context.close()


def semalar(t):
    a = gf.Api(gf.KISILER)
    a.b('0006-IK')['fb'] = a.b('IKM')['id']
    for w, h in ((1440, 1000), (390, 844)):
        for yol in (SEMA, TAM, TANIM):
            p = t.ac(a, yol, w, h, once=ESKI)
            p.wait_for_timeout(200)
            m = p.inner_text('body')
            for x in ORNEK + ('Sahte Tarayıcı Birimi', 'undefined', 'NaN', '[object', '{{', '16.12.2026'):
                assert x not in m, (yol, x)
            assert p.evaluate('window.__xss') is None and not p.locator('.bky-ornek-veri, .urz').count()
            assert p.evaluate('document.documentElement.scrollWidth') <= w, (yol, w, p.evaluate('document.documentElement.scrollWidth'))
            if yol == TANIM:
                continue
            tum = p.evaluate('document.body.textContent')
            for b in a.birimler:  # hiçbir birim şemadan düşmez
                assert b['name'] in tum or b['code'].startswith('34') or b['code'] == '0034', (yol, b['name'])
            for k in ('Aiko Tanaka', 'Haruto Sato', 'Sora Mori', '7 personel', 'Boş kadro'):
                assert k in m, (yol, k)
    # Tarayıcıya gerçek kayıt yazılmaz: yalnız testin koyduğu eski kayıtlar durur.
    p = t.ac(a, TAM)
    p.locator('.pp', has_text='Ren Kobayashi').click()
    p.wait_for_timeout(200)
    assert 'Aiko Tanaka' in p.inner_text('aside, [role=dialog], main')
    for g in ('Kişi şeması', 'Temsilcilik şeması', 'Fonksiyonel bağlılık şeması'):
        p.get_by_role('button', name=g).or_(p.get_by_role('tab', name=g)).first.click()
        p.wait_for_timeout(200)
        m = p.inner_text('body')
        assert 'undefined' not in m and 'NaN' not in m, g
    assert p.evaluate('Object.keys(localStorage).filter(k => !k.startsWith("aidexa-zil-")).length + sessionStorage.length') == 0
    p = t.ac(a, SEMA)
    for g in ('Kişi şeması', 'Fonksiyonel şema'):
        p.get_by_role('button', name=g).first.click()
        p.wait_for_timeout(200)
        assert 'undefined' not in p.inner_text('body'), g
    with p.expect_download() as d:
        p.get_by_role('button', name='PDF indir').click()
    assert d.value.suggested_filename.endswith('.pdf')
    p.get_by_label('Ekran, personel ya da birim ara').fill('yetim')
    p.wait_for_selector('.ua .sn')
    assert 'Mei Kimura' in p.inner_text('.ua .sn') and 'Yetim Birimi' in p.inner_text('.ua .sn') and 'Haruto Fujimoto' not in p.inner_text('.ua .sn')
    assert p.evaluate('Object.keys(localStorage).filter(k => !k.startsWith("aidexa-zil-")).length + sessionStorage.length') == 0


def resimler(t):
    """Şema kartında fotoğrafı olanın resmi, olmayanın baş harfi görünür (prototipteki kişi resmi)."""
    a = gf.Api(gf.KISILER)
    a.fotolar['kisi-0'] = 3
    for yol in (SEMA, TAM):
        p = t.ac(a, yol)
        p.get_by_text('Aiko Tanaka').first.wait_for()
        r = p.evaluate("""() => [...document.querySelectorAll('main .av, body .av')].filter((e) => ['AT', 'RK'].includes(e.textContent.trim()) && !e.closest('.sh-user'))
          .map((e) => [e.textContent.trim(), getComputedStyle(e).backgroundImage, getComputedStyle(e).color])""")
        at, rk = [x for x in r if x[0] == 'AT'], [x for x in r if x[0] == 'RK']
        assert at and all('/admin/hr/people/kisi-0/photo?v=3' in x[1] and x[2] == 'rgba(0, 0, 0, 0)' for x in at), (yol, at)
        assert rk and all(x[1] == 'none' for x in rk), (yol, rk)
        p.context.close()


def main():
    assert set(ik.BAGLI) >= {'OrganizasyonTanimlari', 'OrganizasyonSemasi', 'OrganizasyonSemasiTam'}  # diğer bağlı ekranların kendi testi vardır
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])
        t = Dizi(b)
        durumlar(t)
        turler_unvanlar(t, *birimler(t))
        sira_ve_silme(t)
        lokasyon_kadro(t)
        gizle_ve_gecmis(t)
        semalar(t)
        resimler(t)
        b.close()
        assert not t.hata, t.hata
    print('PASS')


if __name__ == '__main__':
    main()
