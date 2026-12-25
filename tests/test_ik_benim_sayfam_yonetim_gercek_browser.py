"""EXA-121 · Benim Sayfam Yönetimi gerçek veriyle (sentetik yönetici API'si, sunucunun gerçek doğrulayıcıları, gerçek CSP).

21 bileşen; görünürlük, gizleme, sorumlu, hedef birim, 409, günlük; içerik listeleri kendi kaynağından, İK hesabında kapalı.
"""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import ik_gercek_fixture as gf  # noqa: E402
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
            '/admin/life-news': {'items': [dict(id='y1', subject='kisi-1', first_name='Ren', last_name='Kobayashi', category='graduation', title='Mezuniyet', message='Tebrikler', starts=g, ends=g, status='pending', version=1, created_at=g)]},
            '/admin/recognition': {'items': []}, '/admin/cities': SEHIR,
            '/admin/calendar': {'items': [dict(id='t1', kind='religious_holiday', title='Ramazan Bayramı', starts='2027-03-10', ends='2027-03-12', half_day=False, source='Diyanet', active=False, version=1),
                                          dict(id='t2', kind='institutional', title='Kuruluş günü', starts='2027-05-01', ends='2027-05-01', half_day=False, source='Kurum', active=True, version=1)]}}
        if not admin:
            self.zorla = {k: 403 for k in self.icerik if k != '/admin/cities'}  # şehir listesi İK'ya açıktır

    def oku(self, yol):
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
    assert p.get_by_role('button', name='Duyuru ekle').get_attribute('title') == 'Henüz sunucuya kaydedilmiyor' and p.get_by_role('button', name='Duyuru ekle').is_disabled()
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
        # Prototipteki ekleme ve satır düğmeleri durur, kapalıdır.
        kapali = d.locator('section[aria-label]').nth(1).locator('button').all()
        assert kapali and all(b.is_disabled() and b.get_attribute('title') == 'Henüz sunucuya kaydedilmiyor' for b in kapali), ad
        temiz(p)
    assert p.evaluate('window.__xss') is None
    sec(p, 'Dernekten Haberler')
    p.wait_for_selector('text=11 kayıt')
    assert d.locator('.yo-i').count() == 8 and 'Haber 11' in d.locator('.yo-i').first.inner_text()
    d.get_by_role('button', name='Diğer 3 kaydı göster').click()
    assert d.locator('.yo-i').count() == 11
    cek(p, 'benim-3-haber')
    for ad, bas in (('Hizmet yılı ve kıdem', 'Rozet adları'), ('Sizi Dinliyoruz', 'Konular')):
        sec(p, ad)
        b = d.locator('section[aria-label="%s"] button' % bas)
        assert b.is_disabled() and b.get_attribute('title') == 'Henüz sunucuya kaydedilmiyor'
    assert 'Personelden gelenler' in d.inner_text() and not d.locator('a').count()
    assert p.get_by_role('button', name='Başlangıç ayarlarına dön').is_disabled() and 'henüz okumaz' in p.inner_text('main')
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


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        t = Dizi(b)
        tum = [ayar, icerikler]
        for f in [f for f in tum if f.__name__ in sys.argv] or tum:
            f(t)
        b.close()
        assert not t.hata, t.hata[:5]
    print('PASS')


if __name__ == '__main__':
    main()
