"""EXA-121 · Benim Sayfam Yönetimi gerçek veriyle (sentetik yönetici API'si, sunucunun gerçek doğrulayıcıları, gerçek CSP).

21 bileşen; görünürlük, gizleme, sorumlu, hedef birim, 409, günlük; içerik listeleri kendi kaynağından, İK hesabında kapalı.
"""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import ik_gercek_fixture as gf  # noqa: E402
from aidexa_people import benim, calendar_service, content, city, feedback, social, support  # noqa: E402
from aidexa_people.domain import today  # noqa: E402
from aidexa_people.hr_definitions import COMPONENTS, visible  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
from test_ik_organizasyon_gercek_browser import Dizi  # noqa: E402
import test_ik_rapor_ayar_gercek_browser as ortak  # noqa: E402

YOL = '/insan-kaynaklari/benim-sayfam-yonetimi'
ESKI = "localStorage.setItem('aidexa-prototip-benimsayfam-yonetim-v1', JSON.stringify({v:1,k:{city:{on:false}},l:{},m:{},d:{},log:[{m:'Sahte Tarayıcı Kişisi',t:'',w:''}]}));"
cek, temiz = ortak.cek, ortak.temiz
SEHIR = {'cities': [dict(code='istanbul', name='İstanbul', latitude=41, longitude=29, active=True, interval_seconds=7, version=1), dict(code='ankara', name='Ankara', latitude=39, longitude=32, active=False, interval_seconds=9, version=1)],
         'images': [dict(city_code='istanbul', slot=1, title='Boğaz', note='', attribution='Örnek fotoğrafçı', active=True, version=1, uploaded=True), dict(city_code='istanbul', slot=2, title='', note='', attribution='', active=False, version=1, uploaded=False)], 'default': None}

Y1, T1, T2 = (gf.kimlik('sabit', x) for x in ('y1', 't1', 't2'))
PNG = (Path(__file__).resolve().parents[1] / 'portal/insan_kaynaklari/gorsel/kisiler.png').read_bytes()


class Api(gf.Api):
    """İçerik uçları yalnız portal yöneticisine açıktır; İK yöneticisi 403 alır."""
    def __init__(self, admin=True):
        super().__init__(gf.KISILER)
        g = str(today())
        ic = lambda i, tur, aktif=True, **p: dict(id=gf.kimlik('ic', str(i)), kind=tur, payload=p, active=aktif, origin='manual', version=1, verified_at=g)  # noqa: E731
        self.icerik = {
            '/admin/content/daily': {'items': [ic(1, 'daily', category='Özgün iyilik sözü', text='<img src=x onerror=window.__xss=1>', source='AIDEXA', url='', date='', reviewed=True)]},
            '/admin/content/news': {'items': [ic(n, 'news', title='Haber %02d' % n, body='Kısa bilgi', date='2026-01-%02d' % n, url='https://www.denizfeneri.org.tr/', image='') for n in range(1, 12)]},
            '/admin/content/price': {'items': [ic(30, 'price', False, title='Kumanya', region='Yurt içi', unit='1 koli', kind='listed', amount='1500.00', currency='TRY', url='https://www.denizfeneri.org.tr/')]},
            '/admin/life-news': {'items': [dict(id=Y1, subject='kisi-1', first_name='Ren', last_name='Kobayashi', category='graduation', title='Mezuniyet', message='Tebrikler', starts=g, ends=g, status='pending', version=1, created_at=g)]},
            '/admin/recognition': {'items': []}, '/admin/cities': SEHIR,
            '/admin/calendar': {'items': [dict(id=T1, kind='religious_holiday', title='Ramazan Bayramı', starts='2027-03-10', ends='2027-03-12', half_day=False, source='Diyanet', active=False, version=1),
                                          dict(id=T2, kind='institutional', title='Kuruluş günü', starts='2027-05-01', ends='2027-05-01', half_day=False, source='Kurum', active=True, version=1)]}}
        self.gorusler = [dict(id=gf.kimlik('g', '1'), category='suggestion', topic='Öneri', title='Asansör', message='Asansör yavaş', status='new', action_note='', version=1, created_on=g)]
        self.icerik['/admin/support?page=1'] = {'items': [dict(id=gf.kimlik('d', '1'), category='other', topic=None, unit=None, title='Klavye', description='Tuş takılıyor', status='open', version=1, created_at=g)]}
        if not admin:
            self.zorla = {k: 403 for k in self.icerik if k != '/admin/cities'}  # şehir listesi İK'ya açıktır

    def yaz(self, yontem, yol, d):
        """İçerik uçlarının yazmaları: gövde sunucunun gerçek işlevinden geçer, liste elle güncellenir."""
        S, b, D, C = gf.DogrulayanStore(), yol.split('/'), gf.dogrula, content.Content
        l = lambda k: self.icerik[k]['items']  # noqa: E731
        if b[2] == 'feedback':
            o = self.gorusler[0]
            feedback.feedback_change(d, o['status'])
            o.update(status=d['status'], version=o['version'] + 1)
        elif b[2] == 'support':
            o = l('/admin/support?page=1')[0]
            o.update(status=support.command(d, o['status'], True)[3], version=2)
        elif b[2] == 'content':
            D(C(S).put, 'a', b[3], b[4], d)
            k = '/admin/content/' + b[3]
            o = next((x for x in l(k) if x['id'] == b[4]), None)
            y = dict(o or dict(id=b[4], kind=b[3], origin='manual', verified_at=str(today())), payload=content.validate(b[3], d['payload']), active=d['active'], version=(d['version'] or 0) + 1)
            self.icerik[k] = {'items': [y if x is o else x for x in l(k)] + ([] if o else [y])}
        elif b[2] == 'life-news':
            if yontem == 'PATCH':
                l('/admin/life-news')[0].update(status=social.transition('pending', d['action'], False), version=2)
            else:
                D(social.Social(S).create, 'a', b[3], b[4], d, False)
        elif b[2] == 'recognition':
            D(social.Social(S).recognition, 'a', b[3], b[4], d)
        elif b[2] == 'cities':
            D(city.CityService(S).put_city, 'a', b[3], d)
        elif b[2] == 'city-image':
            D(city.CityService(S).put_image, 'a', b[3], int(b[4]), d)
        elif b[2] == 'calendar':
            D(calendar_service.CalendarService(S).put, 'a', b[3], d)
        elif b[2] == 'page-items':
            D(benim.Page(S).remove, 'a', b[3], b[4], d)
            self.silinen.append({'kind': b[3], 'id': b[4]})
        else:
            return super().yaz(yontem, yol, d)
        return 200, {'ok': True}

    def oku(self, yol):
        if yol == '/admin/feedback?page=1':
            return {'items': self.gorusler, 'page': 1, 'hasMore': False}
        return self.icerik[yol] if yol in self.icerik else super().oku(yol)


def sec(p, ad):
    p.locator('.yo-l .yo-b', has_text=ad).first.click()


def son(p, metin):
    p.wait_for_selector('[role=status]:has-text("%s")' % metin)


def ayar(t):
    ortak.kapilar(t, YOL, '/admin/hr/definitions')
    a = Api(admin=False)
    p = t.ac(a, YOL, once=ESKI)
    m = p.inner_text('main')
    assert p.locator('.yo-l .yo-r').count() == len(COMPONENTS) == 21 and '21 bileşenin 21’i açık' in m and 'Bu ekranda henüz değişiklik yapılmadı' in m, m[:500]
    assert p.get_by_role('button', name='Duyuru ekle').is_enabled() and p.get_by_role('button', name='Başlangıç ayarlarına dön').is_disabled()
    temiz(p)
    cek(p, 'benim-1-ilk')
    kutu = p.get_by_label('Projeler ve yardım bedelleri açık')
    kutu.locator('..').click()
    son(p, 'Projeler ve yardım bedelleri kapatıldı')
    y = a.yazmalar[-1]
    assert y[1].startswith('/admin/hr/definitions/component/') and y[2] == {'version': None, 'active': True, 'data': dict(name='aidPrices', on=False, hideable=True, ownerUnitId=None, all=True, unitIds=[])}, y
    assert '21 bileşenin 20’si açık' in p.inner_text('main') and 'Projeler ve yardım bedelleri: kapatıldı' in p.inner_text('section[aria-label="Son değişiklikler"]')

    sec(p, 'Personel Destek Merkezi')
    d = p.locator('#yo-detay')
    d.get_by_label('Sorumlu').select_option(label='İdari İşler Müdürlüğü')
    son(p, 'sorumlusu: İdari İşler Müdürlüğü')
    d.get_by_label('Personel kendi sayfasında gizleyebilsin').locator('..').click()
    son(p, 'personel artık gizleyemez')
    d.get_by_label('Seçilen birim ve şubeler').click()
    son(p, 'seçilen yerler görecek')
    assert 'bu haliyle kimse görmez' in d.inner_text()
    d.get_by_label('İdari İşler Müdürlüğü', exact=True).click()
    son(p, 'görecek kişiler değişti')
    idm = a.b('IDM')['id']
    r = next(x for x in a.tanim if x['data']['name'] == 'support')
    assert r['data'] == dict(name='support', on=True, hideable=False, ownerUnitId=idm, all=False, unitIds=[idm]) and r['version'] == 4, r
    assert visible([r['data']], [idm]) == {'hidden': [], 'locked': ['support']} and visible([r['data']], []) == {'hidden': ['support'], 'locked': []}
    cek(p, 'benim-2-hedef')
    # Başka yönetici değiştirmiş: 409; ekran sunucudaki değere döner.
    r['version'], r['data'] = 9, dict(r['data'], all=True, unitIds=[])
    d.get_by_label('İdari İşler Müdürlüğü', exact=True).click(no_wait_after=True)
    p.wait_for_selector('main [role=alert]:has-text("değişti")')
    assert d.get_by_label('Herkes').is_checked() and r['data']['all'] is True
    # Pasifleşen birim kayıttan düşer, ayar yine değiştirilebilir.
    r['data'] = dict(r['data'], all=False, unitIds=[idm], ownerUnitId=idm)
    a.b('IDM')['active'] = False
    p = t.ac(a, YOL + '#support')
    assert 'İdari İşler Müdürlüğü (pasif)' in p.inner_text('#yo-detay')
    p.get_by_label('Personel kendi sayfasında gizleyebilsin').locator('..').click()
    son(p, 'personel gizleyebilir')
    assert r['data']['unitIds'] == [] and r['data']['ownerUnitId'] is None
    p.get_by_label('Bileşen ara').fill('hava')
    assert p.locator('.yo-l .yo-r').count() == 2
    p.get_by_label('Bileşen ara').fill('yokböyle')
    assert 'Bu adla bileşen bulunamadı' in p.inner_text('main')
    # İK hesabında içerik kayıtları kapalı, ayarlar açık.
    p.get_by_label('Bileşen ara').fill('')
    sec(p, 'Dernekten Haberler')
    p.wait_for_selector('text=yalnız Portal Yöneticisi görür')
    assert 'Haber 1' not in p.inner_text('main')
    temiz(p)


def icerikler(t):
    a = Api()
    p = t.ac(a, YOL)
    d = p.locator('#yo-detay')
    for ad, metinler in (
            ('Bugünün Mesajı', ('1 kayıt', '<img src=x', 'Yayında')), ('Projeler ve yardım bedelleri', ('Kumanya', '1.500 TL', 'Kapalı')),
            ('Çalışma arkadaşlarımdan haberler', ('Ren Kobayashi', 'İnceleme bekliyor')), ('Kurumsal Teşekkür ve Takdir', ('0 kayıt', 'Henüz kayıt yok')),
            ('Şehir ve hava durumu', ('İstanbul', '1 yayında fotoğraf', '7 saniye')), ('Şehir görselleri', ('1 kayıt', 'Boğaz')),
            ('Resmî tatiller', ('Ramazan Bayramı', '10.03.2027 – 12.03.2027', 'Diyanet')), ('Etkinlik takvimi', ('Kuruluş günü', 'Kurumsal'))):
        sec(p, ad)
        p.wait_for_selector('#yo-detay >> text=/\\d+ kayıt/')
        m = d.inner_text()
        assert all(x in m for x in metinler) and not d.locator('a').count(), (ad, m)
        dugme = d.locator('section[aria-label]').nth(1).locator('button').all()
        assert dugme and all(b.is_enabled() for b in dugme), ad
        temiz(p)
    assert p.evaluate('window.__xss') is None
    sec(p, 'Dernekten Haberler')
    p.wait_for_selector('text=11 kayıt')
    assert d.locator('.yo-i').count() == 8 and 'Haber 11' in d.locator('.yo-i').first.inner_text()
    d.get_by_role('button', name='Diğer 3 kaydı göster').click()
    assert d.locator('.yo-i').count() == 11
    cek(p, 'benim-3-haber')
    assert not p.locator('main a[href^="/personel"], main a[href^="/kurumsal"]').count()
    cek(p, 'benim-4-gorus')
    a.zorla = {'/admin/recognition': 503}
    p = t.ac(a, YOL + '#recognition')
    p.wait_for_selector('#yo-detay [role=alert]')
    a.zorla = {}
    p.get_by_role('button', name='Yeniden dene').click()
    p.wait_for_selector('text=0 kayıt')
    assert not a.yazmalar
    for w in (1024, 390):
        p = t.ac(a, YOL + '#achievements', w=w, h=844)
        p.wait_for_selector('text=11 kayıt')
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'), w
    cek(p, 'benim-390')


def pencere(p):
    return p.locator('form[role=dialog]')


def kaydet(p, metin):
    pencere(p).get_by_role('button', name='Kaydet').click()
    son(p, metin)


def duyuru(t):
    """İK hesabı: duyuru yazma, hedefleme, yayından kaldırma, silme; kart metni, konu ve başlangıca dönüş."""
    a = Api(admin=False)
    p = t.ac(a, YOL)
    d = p.locator('#yo-detay')
    p.get_by_role('button', name='Duyuru ekle').click()
    f = pencere(p)
    f.get_by_role('button', name='Kaydet').click()
    p.wait_for_selector('form [role=alert]:has-text("Başlık boş bırakılamaz")')
    f.get_by_label('Başlık').fill('<b>Yıl sonu</b> mesai düzeni')
    f.get_by_label('Duyuru metni').fill('31 Aralık günü mesai yarım gündür.')
    f.get_by_label('Yayından kalkma').fill('2020-01-01')
    f.get_by_label('Gönderen').select_option(label='İdari İşler Müdürlüğü')
    f.get_by_label('Kimler görecek').select_option(label='İdari İşler Müdürlüğü')
    f.get_by_role('button', name='Kaydet').click()
    p.wait_for_selector('form [role=alert]:has-text("önce olamaz")')
    assert not a.yazmalar
    cek(p, 'benim-5-duyuru-form')
    f.get_by_label('Yayından kalkma').fill('')
    kaydet(p, 'Duyuru eklendi')
    idm, y = a.b('IDM')['id'], a.yazmalar[-1]
    assert y[1].startswith('/admin/hr/announcements/') and y[2] == {'version': None, 'active': True, 'payload': dict(title='<b>Yıl sonu</b> mesai düzeni', body='31 Aralık günü mesai yarım gündür.', date=str(today()), ends=None, senderUnitId=idm, all=False, unitIds=[idm])}, y
    assert '<b>Yıl sonu</b> mesai düzeni' in d.inner_text() and 'eklendi' in p.inner_text('section[aria-label="Son değişiklikler"]')
    cek(p, 'benim-6-duyuru')
    d.get_by_role('button', name='yayından kaldır').click()
    son(p, 'Duyuru yayından kaldırıldı')
    assert a.duyurular[0]['active'] is False and a.duyurular[0]['version'] == 2
    a.duyurular[0]['version'] = 7  # başka yönetici değiştirmiş
    a.zorla[('PUT', a.yazmalar[-1][1])] = (409, benim.CHANGED)
    d.get_by_role('button', name='düzenle').click()
    f.get_by_role('button', name='Kaydet').click()
    p.wait_for_selector('form [role=alert]:has-text("Kayıt değişti")')
    f.get_by_role('button', name='Vazgeç').click()
    a.zorla = {k: v for k, v in a.zorla.items() if not isinstance(k, tuple)}
    d.get_by_role('button', name=' sil').click()
    p.get_by_role('alertdialog').get_by_role('button', name='Evet, sil').click()
    son(p, 'Duyuru silindi')
    assert 'Henüz kayıt yok' in d.inner_text() and a.yazmalar[-1][0] == 'DELETE'
    # Kart metinleri
    sec(p, 'Otomatik slayt geçişi')
    d.get_by_role('button', name='Düzenle').click()
    f.get_by_label('Fotoğraf değişme süresi').fill('2')
    f.get_by_role('button', name='Kaydet').click()
    p.wait_for_selector('form [role=alert]:has-text("3 ile 60")')
    f.get_by_label('Fotoğraf değişme süresi').fill('12')
    kaydet(p, 'Geçiş süresi güncellendi')
    assert a.yazmalar[-1] == ('PUT', '/admin/hr/page/texts/hiz', {'version': None, 'values': {'hiz': 12}}) and '12' in d.inner_text()
    sec(p, 'Hizmet yılı ve kıdem')
    assert 'Yeni yolculuk' in d.inner_text() and '20. hizmet yılı' in d.inner_text()
    d.get_by_role('button', name='Düzenle').click()
    f.get_by_label('İlk yılını doldurmayan').fill('Hoş geldiniz')
    kaydet(p, 'Rozet adları güncellendi')
    assert a.metin['rutbe'][0]['r0'] == 'Hoş geldiniz' and a.metin['rutbe'][0]['r6'] == 'Kurumsal Emektar'
    # Konu ve personelin yazdıkları
    sec(p, 'Sizi Dinliyoruz')
    d.get_by_role('button', name='Konu ekle').click()
    f.get_by_label('Konu', exact=False).first.fill('Yemek')
    f.get_by_label('Kime gidecek').select_option(label='İdari İşler Müdürlüğü')
    kaydet(p, 'Konu eklendi')
    assert a.konular[-1]['name'] == 'Yemek' and a.konular[-1]['unitId'] == idm and 'Gider: İdari İşler Müdürlüğü' in d.inner_text()
    g = d.get_by_label('Asansör durumu')
    assert g.locator('option').all_inner_texts() == ['Yeni', 'İnceleniyor'] and 'Öneri' in d.inner_text()
    cek(p, 'benim-7-gorus')
    g.select_option(label='İnceleniyor')
    son(p, 'Durum “İnceleniyor” yapıldı')
    assert a.gorusler[0]['status'] == 'reviewing' and g.locator('option').all_inner_texts() == ['İnceleniyor', 'Yanıtlandı', 'Kapandı']
    sec(p, 'Personel Destek Merkezi')
    p.wait_for_selector('text=Destek taleplerini yalnız Portal Yöneticisi görür')
    p.get_by_role('button', name='Başlangıç ayarlarına dön').click()
    p.get_by_role('alertdialog').get_by_role('button', name='Evet, geri dön').click()
    son(p, 'Başlangıç ayarlarına dönüldü')
    assert not a.metin and p.get_by_role('button', name='Başlangıç ayarlarına dön').is_disabled()
    assert not any('RED' in x for x in a.yazmalar)
    temiz(p)
    assert p.evaluate('window.__xss') is None


def icerik_yaz(t):
    """Portal yöneticisi: içerik kayıtlarının ekleme, düzenleme, yayın ve silme gövdeleri sunucunun doğrulayıcısından geçer."""
    a = Api()
    p = t.ac(a, YOL + '#inspiration')
    d, f, b = p.locator('#yo-detay'), pencere(p), lambda: a.yazmalar[-1]
    d.get_by_role('button', name='Mesaj ekle').click()
    f.get_by_label('Tür').select_option('Ayet bilgisi')
    f.get_by_label('Mesaj', exact=False).first.fill('Örnek metin')
    f.get_by_role('button', name='Kaydet').click()
    p.wait_for_selector('form [role=alert]:has-text("kaynak ve https")')
    f.get_by_label('Tür').select_option('Özgün iyilik sözü')
    kaydet(p, 'Mesaj eklendi')
    assert b()[2]['payload']['reviewed'] is True and b()[2]['payload']['source'] == 'AIDEXA · özgün mesaj'
    sec(p, 'Projeler ve yardım bedelleri')
    d.get_by_role('button', name='Kumanya yayına al').click()
    son(p, 'Proje yayına alındı')
    assert b()[2] == {'version': 1, 'active': True, 'payload': dict(title='Kumanya', region='Yurt içi', unit='1 koli', kind='listed', amount='1500.00', currency='TRY', url='https://www.denizfeneri.org.tr/')}, b()
    d.get_by_role('button', name='Kumanya düzenle').click()
    f.get_by_label('Tutar türü').select_option('free')
    assert not f.get_by_label('Para birimi').count()
    kaydet(p, 'Proje güncellendi')
    assert b()[2]['payload']['amount'] is None
    sec(p, 'Çalışma arkadaşlarımdan haberler')
    d.get_by_role('button', name='Mezuniyet yayına al').click()
    son(p, 'Yaşam haberi yayına alındı')
    assert b() == ('PATCH', '/admin/life-news/' + Y1, {'version': 1, 'action': 'publish'})
    d.get_by_role('button', name='Haber ekle').click()
    f.get_by_label('İlgili personel').select_option('kisi-3')
    f.get_by_label('Başlık').fill('Yeni görev')
    f.get_by_label('Kısa metin').fill('Hayırlı olsun')
    assert 'personelin onayına gider' in f.inner_text()
    kaydet(p, 'Yaşam haberi eklendi')
    assert b()[1].startswith('/admin/life-news/kisi-3/') and b()[2]['consent'] is False and b()[2]['event'] == str(today())
    sec(p, 'Kurumsal Teşekkür ve Takdir')
    d.get_by_role('button', name='Takdir ekle').click()
    f.get_by_label('Personel').select_option('kisi-1')
    f.get_by_label('Takdir başlığı').fill('Örnek davranış')
    f.get_by_label('Teşekkür mesajı').fill('Teşekkür ederiz')
    kaydet(p, 'Takdir eklendi')
    assert b()[1].startswith('/admin/recognition/kisi-1/') and b()[2]['date'] == str(today())
    sec(p, 'Şehir ve hava durumu')
    d.get_by_role('button', name='Şehir ekle').click()
    f.get_by_label('Şehir adı').fill('İğdır')
    f.get_by_label('Enlem').fill('39.9')
    f.get_by_label('Boylam').fill('44.04')
    kaydet(p, 'Şehir eklendi')
    assert b() == ('PUT', '/admin/cities/igdir', dict(name='İğdır', latitude=39.9, longitude=44.04, active=True, interval=7, version=None)), b()
    sec(p, 'Şehir görselleri')
    d.locator('label.fl select').select_option('istanbul')
    d.get_by_role('button', name='Fotoğraf ekle').click()
    f.get_by_label('Fotoğraf adı').fill('Kız Kulesi')
    f.get_by_label('Fotoğraf (PNG').set_input_files(files=[dict(name='a.png', mimeType='image/png', buffer=PNG)])
    f.locator('img').wait_for()
    f.get_by_label('Fotoğrafçı').fill('Örnek')
    cek(p, 'benim-8-foto-form')
    kaydet(p, 'Fotoğraf eklendi')
    assert b()[1] == '/admin/city-image/istanbul/2' and b()[2]['version'] == 1 and set(b()[2]) == {'title', 'note', 'attribution', 'active', 'version', 'image'}
    sec(p, 'Resmî tatiller')
    d.get_by_role('button', name='Ramazan Bayramı düzenle').click()
    assert f.get_by_label('Süre').input_value() == '3'
    kaydet(p, 'Tatil güncellendi')
    assert b()[2]['ends'] == '2027-03-12' and b()[2]['active'] is False
    sec(p, 'Etkinlik takvimi')
    d.get_by_role('button', name='Etkinlik ekle').click()
    f.get_by_label('Etkinlik adı').fill('Tanışma')
    f.get_by_label('Tarih').fill('2027-01-05')
    f.get_by_label('Yer').fill('Konferans salonu')
    f.get_by_label('Kimler görecek').select_option(label='İdari İşler Müdürlüğü')
    kaydet(p, 'Etkinlik eklendi')
    assert b()[2]['start_time'] == '10:00' and b()[2]['place'] == 'Konferans salonu' and b()[2]['audience_units'] == [a.b('IDM')['id']] and b()[2]['include_descendants'] is True
    d.get_by_role('button', name='Kuruluş günü sil').click()
    p.get_by_role('alertdialog').get_by_role('button', name='Evet, sil').click()
    son(p, 'Etkinlik silindi')
    assert b() == ('DELETE', '/admin/page-items/calendar/' + T2, {'version': 1}) and 'Kuruluş günü' not in d.locator('.yo-i').all_inner_texts().__str__()
    sec(p, 'Personel Destek Merkezi')
    g = d.get_by_label('Klavye durumu')
    g.select_option(label='İnceleniyor')
    son(p, 'Durum “İnceleniyor” yapıldı')
    assert b()[2]['action'] == 'start' and not any('RED' in x for x in a.yazmalar)
    temiz(p)


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        t = Dizi(b)
        tum = [ayar, icerikler, duyuru, icerik_yaz]
        for f in [f for f in tum if f.__name__ in sys.argv] or tum:
            f(t)
        b.close()
        assert not t.hata, t.hata[:5]
    print('PASS')


if __name__ == '__main__':
    main()
