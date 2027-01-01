"""EXA-121 · Çalışan Karnesi, Görevler ve Benim Sayfam yönlendirmesi gerçek veriyle (sentetik sunucu, gerçek CSP).

Karne: seçim, okuma, her yazma gövdesi (ayrıntı, amir, fotoğraf, hareket, deneyim), 409, yetkisiz, kapalı bölümler, PDF.
Görevler: ekle, başla, tamamla, yeniden aç, listeden çıkar, 409, kayıtsız ve pasif kullanıcı, yanıtı kaybolan yazma.
İkisinde tarayıcı deposu, zararlı metin ve 390 piksel. Gövdeler sunucunun gerçek doğrulayıcılarından geçer.
"""
import re
import sys
from datetime import timedelta
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import ik_gercek_fixture as gf  # noqa: E402
import ik_personel_fixture as pf  # noqa: E402
import insan_kaynaklari_fixture as fx  # noqa: E402
from aidexa_people import tasks  # noqa: E402
from aidexa_people.personnel import FIELDS  # noqa: E402
from playwright.sync_api import expect, sync_playwright  # noqa: E402
from test_ik_organizasyon_gercek_browser import ESKI, ORNEK, Dizi  # noqa: E402

KARNE, GOREV, LISTE, TAM = ('/insan-kaynaklari/' + a for a in ('calisan-karnesi', 'gorevler', 'personel-listesi', 'organizasyon-semasi-tam-sayfa'))
KAPALI = 'Henüz sunucuya kaydedilmiyor'
BUGUN = gf.today().isoformat()
GORSEL = sys.argv[2] if __name__ == '__main__' and '--gorsel' in sys.argv else ''
ZEHIR = ESKI + "for (const k of ['gorevler-v1','hedefler-v1','karne-v1']) localStorage.setItem('aidexa-prototip-'+k, JSON.stringify({ek:[{id:'x',baslik:'Sahte Görev',son:'2026-01-01'}],dur:{},h1:{il:99}}));"


class KarneApi(pf.PersonelApi):
    """Karnedeki dolu bölümler için kart ayrıntısı: bakiye, zincir, mesleki amir, ek görev."""

    def __init__(self, kisiler=gf.KISILER, kendi='yonetici'):
        super().__init__(kisiler, kendi)
        self.kart = {}

    def oku(self, yol):
        j = super().oku(yol)
        if isinstance(j, dict) and 'managerLine' in j:
            j.update(self.kart.get(j['subject'], {}))
        return j


def cek(p, ad, tam=True):
    if GORSEL:
        p.wait_for_timeout(150)
        p.screenshot(path='%s/%s.png' % (GORSEL, ad), full_page=tam)


def depo_bos(p):
    assert p.evaluate('Object.keys(localStorage).filter(k => !k.startsWith("aidexa-zil-")).length + sessionStorage.length') == 0


def bol(p, ad):
    return p.locator('section[aria-label="%s"]' % ad)


def tasma_yok(p):
    assert p.evaluate('document.documentElement.scrollWidth') <= 390, p.evaluate('document.documentElement.scrollWidth')
    # Kutular kartın dışına taşmaz.
    assert not p.evaluate("[...document.querySelectorAll('main section > *, main section > div > div')].filter(e => e.getBoundingClientRect().right > e.closest('section').getBoundingClientRect().right + 1).map(e => e.innerText.slice(0, 60))")


def dolu():
    a = KarneApi()
    k = a.kisi('kisi-1')
    k['detay'] = dict({f: None for f in FIELDS}, gender='kadin', birth_date='1994-05-06', mobile='+90 500 000 00 00', work_email='ren@aidexa.example', contract_type='belirli', contract_end='2027-06-30',
                      address='Örnek Mah. No: 1', version=3)
    k['den'] = {gf.kimlik('den', '1'): dict(title='Bordro Uzmanı', company='Kurgu Ltd.', sector='Hizmet', starts='2014-01-06', ends='2015-12-31', version=1),
                gf.kimlik('den', '2'): dict(title='Uzman Yardımcısı', company='Hayali A.Ş.', sector='', starts='2015-07-01', ends='2016-06-30', version=2)}
    k['hareket'] = [dict(id=gf.kimlik('har', '1'), kind='terfi', effective='2023-03-01', old_title='İnsan Kaynakları Uzmanı', new_title='İnsan Kaynakları Yöneticisi', old_unit='İnsan Kaynakları ve İdari İşler Müdürlüğü',
                         new_unit='İnsan Kaynakları ve İdari İşler Müdürlüğü', reason='Yıllık değerlendirme', document_no='K-12', created_at='2023-03-01T10:00:00')]
    a.kart['kisi-1'] = dict(leave=dict(carry=2, earned=20, used=6.5, pending=1, as_of='2026-12-01'), managerLine=['kisi-0', 'kisi-2'], functionalManager='kisi-2', duties=[dict(name='Kalite Temsilcisi', starts='2024-01-01', ends=None)])
    a.talep('kisi-1', 'annual', 10, 3, amir='approved', st='approved', charged=3, deputy='kisi-3')
    a.talep('kisi-3', 'annual', 12, 2)
    return a


def karne_okuma(t):
    a = KarneApi(kisiler=())
    p = t.ac(a, KARNE)
    p.wait_for_selector('text=Henüz personel kaydı yok')
    assert not p.locator('.bky-ornek-veri').count() and not any(x in p.inner_text('body') for x in ORNEK)
    a = dolu()
    p = t.ac(a, KARNE)
    p.wait_for_selector('text=Karnesini görmek istediğiniz personeli seçin')
    p.locator('#ck-kisi').select_option('kisi-1')
    p.wait_for_selector('h3:has-text("Ren Kobayashi")')
    assert p.url.endswith('#kisi=kisi-1')
    cek(p, '01-karne')
    # Kart, taşınabilen ve ekranı kaplayan penceresinde açılır.
    assert p.get_by_role('link', name='Kartı aç').first.get_attribute('href') == 'PersonelListesi.dc.html#kisi=kisi-1'
    m = p.inner_text('main')
    for x in ('+90 500 000 00 00', '6 Mayıs', 'P0034002', '06.01.2020', 'Yıllık değerlendirme', 'K-12', 'Bordro Uzmanı', 'İnsan Kaynakları Uzmanı', '01.03.2023 – günümüz', '06.01.2020 – 28.02.2023'):
        assert x in m, x
    assert 'Toplam deneyim: 2 yıl 5 ay' in m  # çakışan altı ay bir kez sayılır
    b = bol(p, 'Bağlılık').inner_text()
    assert 'Aiko Tanaka' in b and 'Haruto Sato' in b and 'Birim ağacından hesaplandı' in b and 'Yui Nakamura' in b and KAPALI not in b and 'Genel Merkez\'deki' in b
    d = bol(p, 'Diğer bölümler')
    for s in ('Sağlık ve İSG', 'Belgeler'):
        d.get_by_role('tab', name=s, exact=True).click()
        assert 'görev yetkisi gerekli' in d.inner_text() and not d.get_by_role('button', name='Güncelle').count(), s
    d.get_by_role('tab', name='Görev', exact=True).click()
    assert 'Kalite Temsilcisi' in d.inner_text() and 'Belirli süreli' in d.inner_text() and '30.06.2027' in d.inner_text()
    d.get_by_role('tab', name='İzin', exact=True).click()
    x = d.inner_text()
    assert '15,5 gün' in x and 'Onaylandı' in x and 'Yui Nakamura' in x and d.locator('tbody tr').count() == 1 and d.get_by_role('link', name='İzin ver').get_attribute('href') == 'IzinTakvimi.dc.html#izinver=kisi-1'
    assert d.locator('tbody a').get_attribute('href') == 'IzinTakvimi.dc.html#izin=' + a.talepler[0]['id']
    cek(p, '02-karne-izin', False)
    d.get_by_role('tab', name='Kurum aracı yetkisi').click()
    assert d.get_by_role('link', name='Personel formunda düzenle').get_attribute('href') == 'PersonelListesi.dc.html#duzenle=kisi-1&adim=6'
    assert p.get_by_role('button', name='İşten ayrılış başlat').is_enabled()
    p.get_by_role('button', name='Diğer işlemler').click()
    assert p.get_by_role('menuitem', name='İzin ver').get_attribute('href') == 'IzinTakvimi.dc.html#izinver=kisi-1' and p.get_by_role('menuitem', name='Vekalet ata').is_enabled()
    assert p.get_by_role('menuitem', name='Düzenle').get_attribute('href') == 'PersonelListesi.dc.html#duzenle=kisi-1&adim=0'
    p.get_by_role('menuitem', name='Karne PDF').click()
    p.wait_for_selector('text=TC kimlik, IBAN, ücret ve sağlık bilgisi PDF')
    p.wait_for_selector('img[alt="Karne sayfası 1"]')
    cek(p, '03-karne-pdf', False)
    with p.expect_download() as f:
        p.get_by_role('button', name=re.compile('indir', re.I)).click()
    icerik = Path(f.value.path()).read_bytes()
    assert icerik.startswith(b'%PDF-') and b'P0034002' in icerik and b'P-1111' not in icerik and f.value.suggested_filename == 'Karne_P0034002_%s.pdf' % BUGUN
    assert not a.yazmalar
    depo_bos(p)
    # Bağlantılar: amir adı kendi karnesini açar; listedeki ve şemadaki düğme kişinin karnesine gider.
    p = t.ac(a, KARNE + '#kisi=kisi-1')
    bol(p, 'Bağlılık').get_by_role('link', name='Aiko Tanaka').first.click()
    p.wait_for_selector('h3:has-text("Aiko Tanaka")')
    p = t.ac(a, LISTE)
    p.locator('text=Ren Kobayashi').first.click()
    p.get_by_role('button', name='Kapat').first.click()
    p.locator('main').get_by_role('link', name='Çalışan Karnesi').click()
    p.wait_for_url('**/calisan-karnesi#kisi=kisi-1')
    p.wait_for_selector('h3:has-text("Ren Kobayashi")')
    p = t.ac(a, TAM)
    p.locator('.pp', has_text='Ren Kobayashi').first.click()
    e = p.get_by_role('link', name='Çalışan Karnesi', exact=True).last
    assert e.get_attribute('href') == 'CalisanKarnesi.dc.html#kisi=kisi-1' and 'örnek veri' not in p.inner_text('body').lower()
    e.click()
    p.wait_for_selector('h3:has-text("Ren Kobayashi")')


def karne_yazma(t):
    a = dolu()
    p = t.ac(a, KARNE + '#kisi=kisi-1')
    p.wait_for_selector('h3:has-text("Ren Kobayashi")')
    d = bol(p, 'Diğer bölümler')
    # Ayrıntı: bütün alanlar gider, dokunulmayanlar korunur.
    d.get_by_role('tab', name='Görev', exact=True).click()
    d.get_by_role('button', name='Güncelle').click()
    p.locator('#ck-contract_type').select_option('belirsiz')
    d.get_by_role('button', name='Kaydet').click()
    assert 'yalnız belirli süreli' in d.locator('[role=alert]').inner_text() and not a.yazmalar
    p.locator('#ck-contract_end').fill('')
    p.locator('#ck-work_place').select_option('karma')
    cek(p, '04-karne-gorev-duzenle', False)
    d.get_by_role('button', name='Kaydet').click()
    p.wait_for_selector('.ok:has-text("Görev bilgileri kaydedildi")')
    y, yol, g = a.yazmalar[-1]
    assert (y, yol, g['version']) == ('PUT', '/admin/hr/people/kisi-1/detail', 3) and set(g['detail']) == set(FIELDS)
    assert {k: v for k, v in g['detail'].items() if v is not None} == dict(gender='kadin', birth_date='1994-05-06', mobile='+90 500 000 00 00', work_email='ren@aidexa.example', address='Örnek Mah. No: 1', contract_type='belirsiz', work_place='karma')
    p.wait_for_selector('section[aria-label="Diğer bölümler"] >> text=Karma')
    # 409: girilenler durur, güncel sürümle yeniden kaydedilir.
    d.get_by_role('tab', name='İletişim', exact=True).click()
    d.get_by_role('button', name='Güncelle').click()
    p.locator('#ck-mobile').fill('0500 222 00 00')
    a.kisi('kisi-1')['detay'].update(version=9, extension='412')
    d.get_by_role('button', name='Kaydet').click()
    p.wait_for_selector('text=Güncel kayıt alındı')
    expect(p.locator('#ck-extension')).to_have_value('412')
    assert p.locator('#ck-mobile').input_value() == '0500 222 00 00'
    d.get_by_role('button', name='Kaydet').click()
    p.wait_for_selector('.ok:has-text("İletişim bilgileri kaydedildi")')
    assert a.yazmalar[-1][2]['version'] == 9 and a.yazmalar[-1][2]['detail']['extension'] == '412'
    # Doğrudan amir: kişinin kendisi ve ekibi seçilemez.
    p.get_by_role('button', name='Doğrudan amir ata (İK)').click()
    g = p.get_by_role('dialog')
    p.locator('#am-q').fill('Ren')
    assert 'Eşleşen personel yok' in g.inner_text()
    p.locator('#am-q').fill('yui')
    g.get_by_role('button', name=re.compile('Yui Nakamura')).click()
    g.get_by_role('button', name='Kaydet').click()
    assert 'Gerekçe zorunludur' in g.inner_text()
    p.locator('#am-ger').fill('Proje süresince')
    cek(p, '05-karne-amir', False)
    g.get_by_role('button', name='Kaydet').click()
    p.wait_for_selector('.ok:has-text("Doğrudan amir atandı")')
    assert a.yazmalar[-1] == ('PUT', '/admin/hr/people/kisi-1/manager', dict(managerSubject='kisi-3', starts=BUGUN, reason='Proje süresince'))
    b = bol(p, 'Bağlılık')
    b.locator('text=Elle atanmış doğrudan amir').wait_for()
    b.get_by_role('button', name='Elle atamayı kaldır').click()
    b.get_by_role('button', name='Evet, kaldır').click()
    p.wait_for_selector('.ok:has-text("Elle amir ataması kaldırıldı")')
    assert a.yazmalar[-1][2] == dict(managerSubject=None, starts=BUGUN, reason='')
    # Fotoğraf
    p.get_by_role('button', name='Fotoğraf yükle / değiştir').click()
    g = p.get_by_role('dialog')
    p.set_input_files('#kk-foto', {'name': 'kucuk.jpg', 'mimeType': 'image/jpeg', 'buffer': pf.foto(300, 360)})
    p.wait_for_selector('text=en az 600×720 piksel olmalı')
    p.set_input_files('#kk-foto', {'name': 'yeni.jpg', 'mimeType': 'image/jpeg', 'buffer': pf.FOTO})
    p.wait_for_selector('img[alt="Seçilen fotoğraf"]')
    g.get_by_role('button', name='Yakınlaştır').click()
    cek(p, '06-karne-fotograf', False)
    g.get_by_role('button', name='Kaydet').click()
    p.wait_for_selector('.ok:has-text("Biyometrik fotoğraf kaydedildi")')
    assert a.yazmalar[-1][1].endswith('/photo') and set(a.yazmalar[-1][2]) == {'content'}
    p.wait_for_selector('img[alt="Ren Kobayashi fotoğrafı"]')
    # Kariyer hareketi: önce tarayıcı denetimi, sonra 409, sonra kayıt.
    k = bol(p, 'Kurum kariyer hareketi')
    k.get_by_role('button', name='Yeni hareket').click()
    g = p.get_by_role('dialog')
    kaydet = g.get_by_role('button', name='Kaydet ve işle')
    g.get_by_role('button', name='Nakil', exact=True).click()
    p.locator('#mv-ger').fill('Kadro ihtiyacı')
    kaydet.click()
    assert 'Unvan veya birim değişmedi' in g.inner_text()
    g.get_by_label('Yeni birim').select_option(a.b('BTM')['id'])
    p.locator('#mv-tarih').fill('2022-01-01')
    kaydet.click()
    assert '01.03.2023 tarihinden önce olamaz' in g.inner_text()
    p.locator('#mv-tarih').fill(BUGUN)
    p.locator('#mv-belge').fill('K-77')
    cek(p, '07-karne-hareket', False)
    n = len(a.yazmalar)
    a.kisi('kisi-1')['version'] += 1
    kaydet.click()
    p.wait_for_selector('[role=dialog] >> text=Güncel kayıt alındı')
    p.wait_for_timeout(300)
    kaydet.click()
    p.wait_for_selector('.ok:has-text("Kariyer hareketi işlendi: Nakil")')
    ilk, son = a.yazmalar[n:]
    assert ilk[1] == son[1] and re.fullmatch(r'/admin/hr/people/kisi-1/movements/[0-9a-f-]{36}', son[1]) and son[2]['version'] == ilk[2]['version'] + 1
    assert {x: son[2][x] for x in son[2] if x != 'version'} == dict(kind='nakil', effective=BUGUN, titleIds=[a.unvan('İnsan Kaynakları Yöneticisi')['id']], unitId=a.b('BTM')['id'], reason='Kadro ihtiyacı', documentNo='K-77')
    k.locator('text=Belge: K-77').wait_for()
    # Kurum dışı deneyim: ekle, düzenle, sil.
    e = bol(p, 'Kurum dışı iş deneyimi')
    e.get_by_role('button', name='Düzenle', exact=True).first.click()
    for i, v in (('unvan', 'Stajyer'), ('firma', 'Uydurma Koop.'), ('bas', '2012-06-01'), ('bit', '2012-01-01')):
        p.locator('#d-' + i).fill(v)
    e.get_by_role('button', name='Kayıt ekle').click()
    assert 'başlangıçtan önce olamaz' in e.inner_text()
    p.locator('#d-bit').fill('2012-08-31')
    e.get_by_role('button', name='Kayıt ekle').click()
    p.wait_for_selector('.ok:has-text("Deneyim satırı eklendi")')
    assert a.yazmalar[-1][2] == dict(version=None, title='Stajyer', company='Uydurma Koop.', sector='', starts='2012-06-01', ends='2012-08-31')
    e.get_by_role('button', name='Stajyer satırını düzenle').click()
    p.locator('#d-sektor').fill('Tarım')
    e.get_by_role('button', name='Değişikliği kaydet').click()
    p.wait_for_selector('.ok:has-text("Deneyim satırı güncellendi")')
    assert a.yazmalar[-1][2]['version'] == 1 and a.yazmalar[-1][2]['sector'] == 'Tarım' and a.yazmalar[-1][1] == a.yazmalar[-2][1]
    e.get_by_role('button', name='Stajyer satırını sil').click()
    n = len(a.yazmalar)
    e.get_by_role('button', name='Evet, sil').click()
    p.wait_for_selector('.ok:has-text("Deneyim satırı silindi")')
    assert a.yazmalar[n][0] == 'DELETE' and a.yazmalar[n][2] == {'version': 2} and not any(len(y) > 3 for y in a.yazmalar)
    e.locator('text=Stajyer').wait_for(state='detached')
    bol(p, 'Kurum kariyer hareketi').locator('text=İş deneyimi satırı silindi').wait_for()  # sunucunun denetim kaydından
    cek(p, '08-karne-son')
    depo_bos(p)


def karne_durumlari(t):
    a = dolu()
    # Olmayan kişi, alınamayan kayıt, yetkisiz okuma ve yazma, kendi kaydı.
    p = t.ac(a, KARNE + '#kisi=yok')
    p.wait_for_selector('text=Karne açılamadı: Personel kartı bulunamadı')
    a.zorla = {'/admin/hr/people/kisi-1': 503}
    p = t.ac(a, KARNE + '#kisi=kisi-1')
    p.wait_for_selector('text=Karne açılamadı')
    a.zorla = {}
    p.get_by_role('button', name='Yeniden dene').click()
    p.wait_for_selector('h3:has-text("Ren Kobayashi")')
    e = bol(p, 'Kurum dışı iş deneyimi')
    e.get_by_role('button', name='Düzenle', exact=True).first.click()
    e.get_by_role('button', name='Uzman Yardımcısı satırını sil').click()
    a.zorla = {('DELETE', '/admin/hr/people/kisi-1/experience/' + gf.kimlik('den', '2')): 403}
    e.get_by_role('button', name='Evet, sil').click()
    p.wait_for_selector('text=yönetici doğrulamanızın süresi doldu')
    assert 'Uzman Yardımcısı' in e.inner_text()
    a.zorla = {}
    a.kendi = 'kisi-1'
    p.get_by_role('button', name='Doğrudan amir ata (İK)').click()
    p.locator('#am-q').fill('yui')
    p.get_by_role('dialog').get_by_role('button', name=re.compile('Yui')).click()
    p.locator('#am-ger').fill('x')
    p.get_by_role('dialog').get_by_role('button', name='Kaydet').click()
    p.wait_for_selector('[role=dialog] .err')
    assert 'Kendi' in p.inner_text('[role=dialog] .err')
    a.zorla = {'/admin/hr/people': 403}
    p = t.ac(a, KARNE, bekle='#bky-durum [role=alert]')
    assert p.get_by_role('link', name='Yeniden doğrula').get_attribute('href') == '/giris/yeniden-dogrula?next=%2Finsan-kaynaklari%2Fcalisan-karnesi'
    # Pasif kişi, zararlı ad, eski tarayıcı kayıtları ve dar ekran.
    a.zorla = {}
    a.kisi('kisi-6').update(active=False)
    p = t.ac(a, KARNE + '#kisi=kisi-6', w=390, h=844, once=ZEHIR)
    p.wait_for_selector('h3:has-text("onerror")')
    assert p.evaluate('window.__xss') is None and 'Sahte' not in p.inner_text('body') and p.get_by_role('button', name='Yeni hareket').is_disabled()
    tasma_yok(p)
    cek(p, '09-karne-390')
    p = t.ac(a, KARNE + '#kisi=kisi-1', w=390, h=844)
    p.wait_for_selector('h3:has-text("Ren Kobayashi")')
    tasma_yok(p)


def gorev_akisi(t):
    a = gf.Api(gf.KISILER)
    a.zorla = {'/admin/context': 403}  # yönetici doğrulaması olmayan oturum: ekran yine açılır
    a.gorev('kisi-0', 'kisi-2', 'Geciken rapor', gun=-3, oncelik='urgent')
    a.gorev('kisi-0', 'kisi-0', 'Kendi notum', gun=2)
    a.gorev('kisi-0', 'kisi-6', '<img src=x onerror=window.__xss=1>', description='ilk satır\nikinci satır')
    a.gorev('kisi-0', 'kisi-2', 'Biten iş', durum='done', note='Tamam')
    a.gorev('kisi-3', 'kisi-0', 'Verdiğim iş', gun=5, oncelik='high')
    p = t.ac(a, GOREV, once=ZEHIR)
    g, v = bol(p, 'Görevlerim'), bol(p, 'Verdiğim görevler')
    p.wait_for_selector('article[aria-label="Geciken rapor"]')
    m = p.inner_text('main')
    assert '3 açık görev' in m and '1 gecikmiş' in m and '3 gün geçti' in m and 'ilk satır\nikinci satır' in m and 'Sahte' not in m and not any(x in m for x in ORNEK)
    assert p.evaluate('window.__xss') is None and not p.locator('.bky-ornek-veri').count() and 'Aiko Tanaka' in p.inner_text('.sh-user')
    assert 'Size veya biriminize tanımlı hedef yok.' in bol(p, 'Hedeflerim').inner_text()
    assert v.locator('article').count() == 1 and 'Yui Nakamura' in v.inner_text() and not v.get_by_role('button', name=re.compile('tamamla')).count()
    assert not g.get_by_role('button', name='Geciken rapor görevini listeden çıkar').count()  # başkasının verdiği görev çıkarılamaz
    cek(p, '10-gorevler')
    g.get_by_role('button', name=re.compile('^Tümü')).click()
    assert g.locator('article').count() == 4 and 'Not: Tamam' in g.inner_text()
    g.get_by_role('button', name=re.compile('^Kendi görevim')).click()
    assert g.locator('article').count() == 1
    g.get_by_role('button', name=re.compile('^Hepsi')).click()
    # Kendine ve başkasına görev
    ekle = lambda: p.get_by_role('button', name='Görev ekle').first.click()  # noqa: E731
    ekle()
    d = p.get_by_role('dialog')
    kaydet = d.get_by_role('button', name='Görev ekle')
    kaydet.click()
    assert 'başlığı zorunludur' in d.inner_text() and not a.yazmalar
    d.get_by_label('Görev başlığı').fill('Yeni liste')
    kaydet.click()
    p.wait_for_selector('.tt:has-text("Görev eklendi")')
    y, yol, b = a.yazmalar[-1]
    assert y == 'PUT' and re.fullmatch('/me/tasks/[0-9a-f-]{36}', yol) and b == dict(to=None, title='Yeni liste', description='', due=None, priority='normal')
    ekle()
    son = (gf.today() + timedelta(days=4)).isoformat()
    d.get_by_label('Kime').select_option(label='Sora Mori · ' + a.b('3435')['name'])
    d.get_by_label('Görev başlığı').fill('Saha ziyareti')
    d.get_by_label('Açıklama').fill('Bir\nİki')
    d.get_by_label('Son tarih').fill(son)
    d.get_by_label('Öncelik').select_option('high')
    cek(p, '11-gorev-ekle', False)
    kaydet.click()
    p.wait_for_selector('.tt:has-text("Görev verildi")')
    assert a.yazmalar[-1][2] == dict(to=tasks.key('kisi-4'), title='Saha ziyareti', description='Bir\nİki', due=son, priority='high')
    assert v.locator('article').count() == 2
    # Başla, tamamla (not), yeniden aç
    g.get_by_role('button', name='Geciken rapor görevine başla').click()
    p.wait_for_selector('.tt:has-text("Göreve başlandı")')
    assert a.yazmalar[-1][2] == dict(version=1, action='start', note=None)
    g.get_by_role('button', name='Geciken rapor görevini tamamla').click()
    d.get_by_label('Not').fill('Bitti\nteslim edildi')
    d.get_by_role('button', name='Tamamla').click()
    p.wait_for_selector('.tt:has-text("Görev tamamlandı")')
    assert a.yazmalar[-1][2] == dict(version=2, action='finish', note='Bitti teslim edildi')
    g.get_by_role('button', name='Geciken rapor görevini yeniden aç').click()
    p.wait_for_selector('.tt:has-text("Görev yeniden açıldı")')
    assert a.yazmalar[-1][2] == dict(version=3, action='reopen', note=None)
    # Listeden çıkar: 409 sonrası pencere güncel sürümle açık kalır.
    n = len(a.yazmalar)
    a.gorevler[4]['version'] = 7
    v.get_by_role('button', name='Verdiğim iş görevini listeden çıkar').click()
    c = p.get_by_role('alertdialog')
    c.get_by_role('button', name='Listeden çıkar').click()
    p.wait_for_selector('[role=alertdialog] >> text=Liste yenilendi, tekrar deneyin')
    c.get_by_role('button', name='Listeden çıkar').click()
    p.wait_for_selector('.tt:has-text("listeden çıkarıldı")')
    assert [y[2] for y in a.yazmalar[n:]] == [dict(version=1, action='cancel', note=None), dict(version=7, action='cancel', note=None)]
    assert v.locator('article').count() == 1 and not any(len(y) > 3 for y in a.yazmalar)
    # Başka sekmede değişen görevde düğme eski sürümü yollar: uyarı çıkar, liste yenilenir.
    a.gorevler[1].update(status='doing', version=4)
    g.get_by_role('button', name='Kendi notum görevine başla').click()
    p.wait_for_selector('main > [role=alert]:has-text("Liste yenilendi")')
    assert not g.get_by_role('button', name='Kendi notum görevine başla').count()
    assert not [k for k in p.evaluate('Object.keys(localStorage)') if not k.startswith(('aidexa-prototip-', 'aidexa-zil-'))]


def gorev_yeni_durumlar(t):
    """Yeni Görevler'den kalan durum ve öncelikler adıyla görünür; görev burada kilitli kalmaz."""
    a = gf.Api(gf.KISILER)
    a.gorev('kisi-0', 'kisi-2', 'Takılan iş', durum='blocked', oncelik='critical')
    a.gorev('kisi-0', 'kisi-2', 'Onaydaki iş', durum='review', oncelik='low')
    a.gorev('kisi-3', 'kisi-0', 'Verdiğim iş', durum='review')
    p = t.ac(a, GOREV)
    g, v = bol(p, 'Görevlerim'), bol(p, 'Verdiğim görevler')
    kart = lambda y, ad: y.locator(f'article[aria-label="{ad}"]')  # noqa: E731
    kart(g, 'Takılan iş').wait_for()
    for ad, l in (('Takılan iş', ('Takılı', 'Kritik')), ('Onaydaki iş', ('Onay bekliyor', 'Düşük'))):
        assert all(x in kart(g, ad).inner_text() for x in l), ad
    assert 'Onay bekliyor' in kart(v, 'Verdiğim iş').inner_text() and '2 açık görev' in p.inner_text('main')
    g.get_by_role('button', name='Takılan iş görevine devam et').click()
    p.wait_for_selector('.tt:has-text("Göreve başlandı.")')
    assert a.gorevler[0]['status'] == 'doing' and 'Devam ediyor' in kart(g, 'Takılan iş').inner_text()
    g.get_by_role('button', name='Onaydaki iş görevini tamamla').click()
    p.get_by_role('dialog').get_by_role('button', name='Tamamla').click()
    p.wait_for_selector('.tt:has-text("Görev tamamlandı.")')
    assert a.gorevler[1]['status'] == 'done'


def hedefler(t):
    """Hedeflerim: Performans kaydındaki hedefler; ilerleme kişinin kendi bildirimi olarak yazılır."""
    a = gf.Api(gf.KISILER)
    a.hedefler = [dict(id=gf.kimlik('h', str(i)), name=ad, detail='Sentetik hedef.', type='Sayısal', weight=ag, actual='37 / 50', progress=il, note='', updatedAt=None, version=None) for i, ad, ag, il in ((1, 'Taleplerin zamanında sonuçlanması', 40, 74), (2, 'Dosya tamamlama', 60, 40))]
    p = t.ac(a, GOREV)
    h = bol(p, 'Hedeflerim')
    h.get_by_text('Genel ilerleme').first.wait_for()  # hedefler ayrı istekle gelir; yanıtı beklenir
    for x in ('2026 yıl sonu', 'Genel ilerleme: %54', 'Ağırlık %40', 'Gerçekleşen: 37 / 50'):
        assert x in h.inner_text(), x
    h.get_by_role('button', name='Dosya tamamlama ilerlemesini güncelle').click()
    w = p.get_by_role('dialog')
    w.get_by_label('İlerleme (%)').fill('101')
    w.get_by_role('button', name='Kaydet').click()
    w.get_by_text('0 ile 100 arasında').wait_for()
    w.get_by_label('İlerleme (%)').fill('65')
    w.get_by_label('İlerleme notu (zorunlu)').fill('kısa')
    w.get_by_role('button', name='Kaydet').click()
    w.get_by_text('En az 10 karakterlik not yazın.').wait_for()
    w.get_by_label('İlerleme notu (zorunlu)').fill('On dosyanın eksiği tamamlandı')
    cek(p, '14-hedef')
    a.zorla = {('PUT', '/me/goals/' + a.hedefler[1]['id']): (409, 'Hedef ilerlemesi değişti. Güncel bilgiyi yeniden alın')}
    w.get_by_role('button', name='Kaydet').click()
    w.get_by_text('Hedef ilerlemesi değişti').wait_for()
    a.zorla = {}
    w.get_by_role('button', name='Kaydet').click()
    w.wait_for(state='detached')
    assert a.yazmalar[-1] == ('PUT', '/me/goals/' + a.hedefler[1]['id'], {'version': None, 'progress': 65, 'note': 'On dosyanın eksiği tamamlandı'})
    assert 'Genel ilerleme: %69' in h.inner_text() and 'On dosyanın eksiği tamamlandı' in h.inner_text()
    a.zorla = {'/me/goals': 503}
    p = t.ac(a, GOREV)
    bol(p, 'Hedeflerim').get_by_text('Hedefler alınamadı').wait_for()  # hedefler ayrı istekle gelir; yanıtı beklenir
    p.locator('button:enabled', has_text='Görev ekle').first.wait_for()
    assert 'Hedefler alınamadı' in bol(p, 'Hedeflerim').inner_text() and p.get_by_role('button', name='Görev ekle').is_enabled()


def gorev_durumlari(t):
    # Kaydı olmayan yönetici: açık mesaj, yazma düğmesi yok, örnek veri yok.
    a = gf.Api(gf.KISILER)
    a.ben = 'yonetici'
    p = t.ac(a, GOREV)
    p.wait_for_selector('text=Personel kaydınız yok')
    assert not p.get_by_role('button', name='Görev ekle').count() and not p.locator('article').count() and '0 açık görev' not in p.inner_text('main')
    assert 'YeniPersonel.dc.html' in p.locator('main a').first.get_attribute('href')
    cek(p, '12-gorev-kayitsiz')
    depo_bos(p)
    a.ben = 'kisi-0'
    p = t.ac(a, GOREV)
    p.wait_for_selector('text=Henüz göreviniz yok')
    assert 'Başkasına verdiğiniz görev yok' in p.inner_text('main')
    for kod, metin in ((403, 'Görevler açılamadı'), (401, 'Oturumunuz sona ermiş'), (503, 'Görevler alınamadı'), ('kes', 'Sunucuya ulaşılamadı')):
        a.zorla = {'/me/tasks': kod}
        p = t.ac(a, GOREV)
        p.wait_for_selector('text=' + metin)
        assert not p.get_by_role('button', name='Görev ekle').count(), kod
    a.zorla = {'/me': (403, 'Personel kaydı pasif')}
    p = t.ac(a, GOREV)
    p.wait_for_selector('text=Personel kaydı pasif')
    a.zorla = {'/context': 403}
    p = t.ac(a, GOREV, bekle='#bky-durum [role=alert]')
    assert 'yetkiniz yok' in p.inner_text('#bky-durum') and 'doğrula' not in p.inner_text('#bky-durum').lower()
    # Yanıtı kaybolan ekleme: sunucu yazdıysa ikinci kez yazılmaz.
    a.zorla = {}
    asil, a.kes = a.handler, True

    def handler(sonraki):
        h = asil(sonraki)

        def f(route):
            r = route.request
            if a.kes and r.method == 'PUT':
                a.kes = False
                a.yaz('PUT', r.url[len(fx.BASE + gf.KOK):], r.post_data_json)
                return route.abort()
            return h(route)
        return f
    a.handler = handler
    p = t.ac(a, GOREV, w=390, h=844)
    p.get_by_role('button', name='Görev ekle').click()
    p.get_by_role('dialog').get_by_label('Görev başlığı').fill('Uzun' + 'x' * 120)
    p.get_by_role('dialog').get_by_role('button', name='Görev ekle').click()
    p.wait_for_selector('.tt:has-text("Görev eklendi")')
    assert len(a.gorevler) == 1 and p.locator('article').count() == 1 and not a.yazmalar
    tasma_yok(p)
    cek(p, '13-gorev-390')
    # Yetki işlem sırasında düşerse görevler ekrandan silinir.
    a.zorla = {('PATCH', '/me/tasks/' + a.gorevler[0]['id']): 403}
    p.get_by_role('button', name=re.compile('görevine başla')).click()
    p.wait_for_selector('text=Görevler açılamadı')
    assert not p.locator('article').count()


def main():
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])
        t = Dizi(b)
        secim = [x for x in sys.argv[1:] if x in globals()]
        for f in (karne_okuma, karne_yazma, karne_durumlari, gorev_akisi, gorev_yeni_durumlar, hedefler, gorev_durumlari):
            if not secim or f.__name__ in secim:
                f(t)
        assert not t.hata, t.hata
        b.close()
    print('PASS')


if __name__ == '__main__':
    main()
