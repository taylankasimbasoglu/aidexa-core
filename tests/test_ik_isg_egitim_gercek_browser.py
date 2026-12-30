"""EXA-121 · İSG ve Uyum ile DF Eğitim Akademisi gerçek veriyle (sentetik yönetici API'si, gerçek CSP).

Kayıt kuralları gerçek sunucu modülünden (hr_records: coz, uygula) çalışır. Boş, 401, 403, sunucu hatası; kayıt, ret, sayfa yenilenince
kaydın durması; muayene kaydı ve rapor/test talebi; programın bildirilmesi; ortak eğitim ve birim kaydına yazma; zararlı metin; 390 piksel.
"""
import sys
from datetime import timedelta
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import ik_gercek_fixture as gf  # noqa: E402
import insan_kaynaklari_fixture as fx  # noqa: E402
from aidexa_people.domain import today  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
from test_ik_organizasyon_gercek_browser import Dizi  # noqa: E402

ISG, EGT = '/insan-kaynaklari/isg-ve-uyum', '/insan-kaynaklari/df-egitim-akademisi'
GORSEL = sys.argv[sys.argv.index('--gorsel') + 1] if __name__ == '__main__' and '--gorsel' in sys.argv else None
YASAK = ('Sakura', 'Kazuki', 'Akari', 'Asuka', 'Prototip', 'örnek', 'undefined', 'NaN', '[object', '{{', 'null', '16.12.2026')
ESKI = """for (const k of ['isg-v1','egitimakademisi-v1','ise-baslatma-v1'])
localStorage.setItem('aidexa-prototip-'+k, JSON.stringify({v:1,s:{talan:[{id:'x',ad:'Sahte Tarayıcı Alanı',aktif:true}]},ek:[['Sahte Tarayıcı Kişisi','x','x','x']]}));"""


def cek(p, ad):
    if GORSEL:
        p.wait_for_timeout(150)
        p.screenshot(path='%s/%s.png' % (GORSEL, ad), full_page=True)


def temiz(p):
    m = p.inner_text('body').replace('Ekranda örnek veri gösterilmez.', '')
    for x in YASAK:
        assert x not in m, (x, m[max(0, m.index(x) - 80):m.index(x) + 40])
    assert 'Sahte Tarayıcı' not in m and p.evaluate('window.__xss') is None and not p.locator('.bky-ornek-veri').count()


def sekme(p, ad):
    p.locator('main').get_by_role('tab', name=ad, exact=True).click()


def gun(n):
    return (today() + timedelta(days=n)).isoformat()


def son(a):
    return a.yazmalar[-1][2]['changes']


def sec(alan, metin):
    alan.select_option(label=next(x for x in alan.locator('option').all_inner_texts() if metin in x))


def durumlar(t):
    for yol, uc in ((ISG, '/admin/hr/records/isg'), (ISG, '/admin/hr/learning'), (EGT, '/admin/hr/records/egitim')):
        a = gf.Api(gf.KISILER)
        for zorla, metin, href in (({uc: 503}, 'Kayıtlar alınamadı', None), ({uc: 'kes'}, 'Sunucuya ulaşılamadı', None), ({'/admin/context': 401}, '', '/giris'),
                                   ({uc: 403}, '', '/giris/yeniden-dogrula?next=' + yol.replace('/', '%2F'))):
            a.zorla = zorla
            p = t.ac(a, yol, bekle='#bky-durum [role=alert]')
            assert metin in p.inner_text('#bky-durum') and 'Ren Kobayashi' not in p.inner_text('body')
            assert href is None or p.locator('#bky-durum a[href="%s"]' % href).count(), zorla
            temiz(p)
    # Canlıdaki bugünkü durum: birimler var, personel ve kayıt yok. Bütün sekmeler açılır.
    p = t.ac(gf.Api(), ISG)
    for s in p.locator('[aria-label="İSG bölümleri"] [role=tab]').all():
        s.click()
        temiz(p)
    p = t.ac(gf.Api(), EGT)
    assert 'Henüz eğitim dönemi oluşturulmadı' in p.inner_text('main') and 'Başarıyla Oluşturuldu' not in p.inner_text('main')
    cek(p, 'egitim-0-bos')
    p.get_by_role('button', name='Mentor Eşleştir').click()
    p.wait_for_selector('.tt:has-text("Önce")')
    for s in ('Tüm Dönemler', 'Kataloglar', 'Oryantasyon'):
        sekme(p, s)
        temiz(p)
    assert 'Oryantasyon programı yok' in p.inner_text('main')


def isg(t):
    a = gf.Api(gf.KISILER)
    p = t.ac(a, ISG, once=ESKI)
    temiz(p)
    cek(p, 'isg-1-egitim')
    # Eğitim kaydı ortak eğitim kaydına yazılır; geçerlilik satırı sunucu yanıtından sonra değişir.
    p.get_by_role('button', name='Eğitim kaydı').first.click()
    f = p.get_by_label('Eğitim kaydı formu')
    sec(f.get_by_label('Personel'), 'Yui Nakamura')
    f.get_by_label('Eğitim tarihi').fill(gun(-10))
    # İSG-K05: bitiş önerisi az tehlikelide 3, tehlikelide 2 yıldır
    assert f.get_by_label('Geçerlilik bitişi').input_value() == (lambda t: f'{t.day:02}.{t.month:02}.{t.year + 3}')(today() - timedelta(days=10))
    f.get_by_label('Geçerlilik bitişi').fill(gun(900))
    f.locator('button[type=submit]').click()
    p.wait_for_selector('.tt:has-text("kaydı eklendi")')
    y = a.yazmalar[-1]
    assert y[1].startswith('/admin/hr/people/kisi-3/learning/') and y[2] == {'trainingId': gf.TEMEL_ISG, 'completed': gun(-10), 'expires': gun(900)}
    p.reload()
    p.wait_for_selector('main h1, .sh-ttl')
    assert '.'.join(reversed(gun(900).split('-'))) in p.inner_text('main')
    # Sağlık: muayene kaydı ve rapor/test talebi kendi ucuna yazar; silme ve durum değişikliği sunucu yanıtından sonra görünür.
    a.kayit('isg', 'testset', dict(ad='Gıda seti', testler=['Portör'], aktif=True))
    p.reload()
    p.wait_for_selector('main h1, .sh-ttl')
    bolum = p.locator('[aria-label="İSG bölümleri"] [role=tab]').all_inner_texts()
    sekme(p, next(b for b in bolum if 'ağlık' in b).strip())
    p.get_by_role('button', name='Muayene kaydı ekle').click()
    d = p.locator('form.fm')
    d.locator('[type=submit]').click()
    p.locator('form.fm:has-text("Personel seçin")').wait_for()
    sec(d.get_by_label('Personel'), 'Yui Nakamura')
    d.locator('[type=submit]').click()
    p.wait_for_selector('.tt:has-text("Muayene kaydı eklendi: Yui Nakamura")')
    y = a.yazmalar[-1]
    assert y[1].startswith('/admin/hr/safety/health/') and (y[2]['version'], y[2]['subject'], y[2]['tur'], y[2]['data']['sonuc'], y[2]['data']['taken']) == (None, 'kisi-3', 'muayene', 'Uygun', gun(0))
    p.get_by_role('button', name='Rapor / test iste').click()
    d = p.get_by_label('Rapor ve test talebi formu')
    sec(d.locator('select').first, 'Ren Kobayashi')
    d.locator('[type=submit]').click()
    p.wait_for_selector('.tt:has-text("Rapor/test istendi: Ren Kobayashi")')
    assert a.yazmalar[-1][2]['data'] == {'tsid': a.saglik[-1]['data']['tsid'], 'son': gun(14), 'durum': 'Bekliyor', 'not': ''}
    satir = p.locator('tr:has-text("Ren Kobayashi"):has-text("Gıda seti")')
    for metin in ('hatırlatma bildirimi gitti', 'bugün zaten'):
        satir.get_by_role('button', name='Hatırlat').click()
        p.wait_for_selector('.tt:has-text("%s")' % metin)
    p.reload()
    p.wait_for_selector('main h1, .sh-ttl')
    sekme(p, next(b for b in bolum if 'ağlık' in b).strip())
    satir.get_by_role('button', name='Teslim').click()
    p.get_by_role('alertdialog').locator('.b.bx, .b.bp').first.click()
    p.wait_for_selector('.tt:has-text("teslim alındı")')
    assert a.yazmalar[-1][2]['data']['durum'] == 'Teslim alındı' and a.yazmalar[-1][2]['version'] == 1
    a.zorla = {('DELETE', '/admin/hr/safety/health/' + next(x['id'] for x in a.saglik if x['tur'] == 'muayene')): (403, 'Silme yetkiniz yok')}
    for metin in ('Silme yetkiniz yok', 'Muayene kaydı silindi'):
        p.locator('tr:has-text("Yui Nakamura")').get_by_role('button', name='Sil').click()
        p.get_by_role('alertdialog').locator('.b.bx, .b.bp').first.click()
        p.wait_for_selector('.tt:has-text("%s")' % metin)
        a.zorla = {}
    # Yetkisi ya da anahtarı olmayan oturum: kayıt görünmez, nedeni yazar, düğmeler kapalıdır.
    a.saglik_kapali = 'Sağlık bilgisi için ayrıca sağlık yetkisi gerekli'
    p.reload()
    p.wait_for_selector('main h1, .sh-ttl')
    sekme(p, next(b for b in bolum if 'ağlık' in b).strip())
    assert 'Ren Kobayashi' not in p.locator('main').inner_text() and a.saglik_kapali in p.inner_text('main')
    for ad in ('Muayene kaydı ekle', 'Rapor / test iste'):
        d = p.get_by_role('button', name=ad)
        assert d.is_disabled() and d.get_attribute('title') == a.saglik_kapali
    a.saglik_kapali = ''
    temiz(p)
    cek(p, 'isg-2-saglik')
    # Olay: DÖF'süz iş kazası kaydedilmez; DÖF ile kaydedilir.
    sekme(p, next(b for b in bolum if 'Kaza' in b).strip())
    p.get_by_role('button', name='Olay kaydı ekle').click()
    d = p.get_by_label('Olay kaydı formu')
    d.get_by_label('Olay türü').select_option(label='İş kazası')
    d.get_by_label('Olay tarihi').fill(gun(-4))
    d.get_by_label('Kısa olay tanımı').fill('Rampa <b>kaygan</b> zeminde düşme')
    d.locator('[type=submit]').click()
    p.locator('form.fm:has-text("DÖF sorumlusunu seçin")').wait_for()
    d.get_by_label('DÖF durumu').select_option(label='Açık')
    sec(d.get_by_label('Sorumlu'), 'Ren Kobayashi')
    d.get_by_label('Termin').fill(gun(10))
    d.get_by_label('Yapılacak iş').fill('Kaydırmaz bant')
    cek(p, 'isg-3-olay')
    d.locator('[type=submit]').click()
    p.wait_for_selector('.tt:has-text("Olay kaydı eklendi")')
    k = son(a)[0]
    assert (k['kind'], k['subject'], k['data']['dof'], k['data']['tur']) == ('olay', 'kisi-1', 'Açık', 'İş kazası') and 'Rampa <b>kaygan</b>' in p.inner_text('main')
    cek(p, 'isg-4-kaza')


def izinli(t):
    """A-287: DÖF sorumlusu bugün izinliyse şerit ve "Vekiline ver"; kısa satır yalnız açık DÖF'te. Seçim engellenmez."""
    a = gf.Api(gf.KISILER)
    a.isg_izin = [dict(subject='kisi-1', vekil='kisi-0'), dict(subject='kisi-3', vekil=None)]
    p = t.ac(a, ISG)
    sekme(p, next(b for b in p.locator('main [role=tab]').all_inner_texts() if 'Kaza' in b).strip())

    def ac(ad):
        p.get_by_role('button', name='Olay kaydı ekle').click()
        d = p.get_by_label('Olay kaydı formu')
        d.get_by_label('Kısa olay tanımı').fill(ad)
        d.get_by_label('DÖF durumu').select_option(label='Açık')
        d.get_by_label('Termin').fill(gun(10))
        d.get_by_label('Yapılacak iş').fill('Kaydırmaz bant')
        return d

    def kaydet(d, ad):
        d.locator('[type=submit]').click()
        r = p.locator('.rp', has_text=ad)
        r.wait_for()
        return r
    d = ac('Rampada kayma')
    serit = d.locator('[role=status]')
    assert not serit.count()
    sec(d.get_by_label('Sorumlu'), 'Ren Kobayashi')
    serit.wait_for()
    assert 'Ren Kobayashi bugün izinli. Vekili: Aiko Tanaka.' in serit.inner_text() and '· bugün izinli' in d.get_by_label('Sorumlu').locator('option:checked').inner_text()
    cek(p, 'isg-izinli')
    r = kaydet(d, 'Rampada kayma')
    assert son(a)[0]['subject'] == 'kisi-1' and 'DÖF sorumlusu bugün izinli · Vekili: Aiko Tanaka' in r.inner_text()
    cek(p, 'isg-izinli-liste')
    r.get_by_role('button', name='DÖF güncelle').click()
    d = p.get_by_label('Olay kaydı formu')
    d.get_by_label('DÖF durumu').select_option(label='Kapandı')
    assert not d.locator('[role=status]').count()
    r = kaydet(d, 'Rampada kayma')
    p.wait_for_timeout(300)
    assert 'bugün izinli' not in r.inner_text()
    d = ac('Merdivende kayma')
    sec(d.get_by_label('Sorumlu'), 'Ren Kobayashi')
    d.get_by_role('button', name='Vekiline ver').click()
    assert not d.locator('[role=status]').count() and d.get_by_label('Sorumlu').locator('option:checked').inner_text().startswith('Aiko Tanaka')
    k = next(k for k in a.kisiler if k['subject'] == 'kisi-3')
    x = k['first_name'] + ' ' + k['last_name']
    sec(d.get_by_label('Sorumlu'), x)
    assert x + ' bugün izinli. Vekil seçilmemiş.' in d.locator('[role=status]').inner_text() and not d.get_by_role('button', name='Vekiline ver').count()
    sec(d.get_by_label('Sorumlu'), 'Aiko Tanaka')
    r = kaydet(d, 'Merdivende kayma')
    assert son(a)[0]['subject'] == 'kisi-0' and 'bugün izinli' not in r.inner_text()
    temiz(p)
    p.close()


def ayar(t):
    a = gf.Api(gf.KISILER)
    a.kayit('isg', 'kk', dict(ad='Baret', kat='Baş koruma', ay=60, std='EN 397', aktif=True))
    p = t.ac(a, ISG)
    bolum = [b.strip() for b in p.locator('[aria-label="İSG bölümleri"] [role=tab]').all_inner_texts()]
    sekme(p, next(b for b in bolum if 'yar' in b or 'Tanım' in b))
    alt = p.locator('[aria-label="Ayar bölümleri"]').get_by_role('button')
    adlar = [x.strip() for x in alt.all_inner_texts()]

    def git(ad):
        alt.nth(next(i for i, x in enumerate(adlar) if ad in x)).click()
    # Eğitim türü: kilitli temel eğitim; yeni tür katalog kimliği olmadan gider, sunucu bağlar.
    p.get_by_role('button', name='Eğitim türü ekle').click()
    d = p.locator('form.fm')
    d.get_by_label('Eğitim adı').fill('Güvenli sürüş')
    d.get_by_label('Geçerlilik periyodu (ay)').fill('36')
    d.locator('[type=submit]').click()
    p.wait_for_selector('.tt:has-text("Güvenli sürüş")')
    k = son(a)[0]
    assert len(son(a)) == 1 and k['kind'] == 'egturu' and k['data'] == dict(kid=None, ad='Güvenli sürüş', per='sabit', ay=36, zor=k['data']['zor'], hedef=k['data']['hedef'], aktif=True)
    p.locator('tr:has-text("Güvenli sürüş")').get_by_role('button', name='Düzenle').click()
    d.get_by_label('Eğitim adı').fill('Güvenli araç kullanımı')
    d.locator('[type=submit]').click()
    p.wait_for_selector('tr:has-text("Güvenli araç kullanımı")')
    assert son(a)[0]['data']['kid'] and son(a)[0]['version'] == 1
    cek(p, 'isg-5-turler')
    # Tehlike sınıfı: kişi ataması ve birim sınıfı (birim kaydına yazar, yetkisi olmayana sunucu iletisi gösterilir).
    git('ehlike')
    p.get_by_role('button', name='Kişi ataması ekle').click()
    sec(d.get_by_label('Personel'), 'Sora Mori')
    d.get_by_label('Gerekçe').fill('Depoda çalışıyor')
    d.locator('[type=submit]').click()
    p.wait_for_selector('tr:has-text("Depoda çalışıyor")')
    assert son(a) == [dict(son(a)[0], kind='tehlike', subject='kisi-4', data=dict(sinif='tehlikeli', gerekce='Depoda çalışıyor'))]
    assert next(x for x in a.kisiler if x['subject'] == 'kisi-4')['hazard_class'] == 'tehlikeli'
    m = p.inner_text('main'); assert 'Eğitim 3 yıl · muayene 5 yıl' in m and 'Eğitim 2 yıl · muayene 3 yıl' in m
    b = p.locator('[aria-label="Birim ataması"] tr:has-text("Bilgi Teknolojileri")').first.get_by_label('Tehlike sınıfı')
    assert b.input_value() == '' and 'Girilmedi' in b.inner_text()
    b.select_option(label='Tehlikeli')
    p.wait_for_selector('.tt:has-text("birimi: Tehlikeli")')
    assert a.yazmalar[-1][1].startswith('/admin/units/') and a.yazmalar[-1][2]['hazardClass'] == 'tehlikeli' and b.input_value() == 'tehlikeli'
    a.zorla = {('PUT', a.yazmalar[-1][1]): (403, 'Bu alan için yetkiniz yok')}
    b.select_option(label='Az tehlikeli')
    p.wait_for_selector('.tt:has-text("Bu alan için yetkiniz yok")')
    assert b.input_value() == 'tehlikeli'
    a.zorla = {}
    cek(p, 'isg-6-tehlike')
    # Kişi ataması kaldırılınca kayıt silinmez, sınıf boşalır.
    p.locator('tr:has-text("Depoda çalışıyor")').get_by_role('button', name='Kaldır').click()
    p.get_by_role('alertdialog').locator('.b.bx').click()
    p.locator('tr:has-text("Depoda çalışıyor")').wait_for(state='detached')
    assert son(a)[0]['data'] == dict(sinif=None, gerekce='') and next(x for x in a.kisiler if x['subject'] == 'kisi-4')['hazard_class'] is None
    for ad in adlar:
        git(ad)
        temiz(p)
        cek(p, 'isg-7-' + str(adlar.index(ad)))
    # KKD: görev eşleşmesi eklenir, teslim ortak zimmet kaydına yazılır.
    git('KKD')
    p.get_by_role('button', name='Görev ekle').click()
    d.get_by_label('Görev adı').fill('Saha görevlisi')
    d.get_by_label('Riskler').fill('Düşen cisim')
    d.locator('select').first.select_option(value='all')
    d.get_by_role('button', name='Baret').click()
    d.locator('[type=submit]').click()
    p.wait_for_selector('.tt:has-text("Saha görevlisi")')
    sekme(p, next(b for b in bolum if 'KKD' in b))
    p.get_by_role('button', name='Teslim et').first.click()
    p.wait_for_selector('.tt:has-text("teslim")')
    k = son(a)[0]
    assert k['kind'] == 'kkt' and k['subject'] and k['data']['no'] == 1 and k['data']['tut'] == 'İmza bekliyor' and k['data']['teslim'] == gun(0)
    temiz(p)
    cek(p, 'isg-8-kkd')


def dolu():
    a = gf.Api(gf.KISILER)
    al = [a.kayit('egitim', 'egtalan', dict(ad=x, acik='', aktif=True), ad=x) for x in ('İnsan Kaynakları Müdürlüğü', 'Bilgi Teknolojileri Müdürlüğü')]
    yt = a.kayit('egitim', 'egtyetkinlik', dict(kid=gf.kimlik('katalog', 'Raporlama'), ad='Raporlama', acik='', alan=None, aktif=True))
    sv = [a.kayit('egitim', 'egtseviye', dict(ad=x, acik=''), sort=i, ad=x) for i, x in enumerate(('Başlangıç', 'Yetkin', 'Usta'))]
    a.kayit('egitim', 'egtayar', dict(hedef=sv[1]))
    ad = [a.kayit('egitim', 'egtadim', dict(ad=x, acik='', hafta=2), sort=i, ad=x) for i, x in enumerate(('Uyum', 'Uygulama', 'Belge'))]
    return a, al, yt, sv, ad


def egitim(t):
    a, al, yt, sv, ad = dolu()
    p = t.ac(a, EGT, once=ESKI)
    temiz(p)
    # Dönem: çakışan ve geçersiz tarih reddedilir, geçerli dönem eklenir.
    p.get_by_role('button', name='Dönem Oluştur').click()
    d = p.get_by_role('dialog')
    d.get_by_label('Dönem adı').fill('Güz dönemi')
    for k, v in (('Başlangıç', -30), ('Bitiş (dönem kapanış)', 60), ('1. Sınav tarihi', -5), ('2. Sınav tarihi', 70)):
        d.get_by_label(k).fill(gun(v))
    for b in d.locator('.cb').all()[:2]:
        b.click()
    d.locator('.b.bp').click()
    d.locator('text=Sınav tarihleri dönem aralığında').wait_for()
    d.get_by_label('2. Sınav tarihi').fill(gun(30))
    cek(p, 'egitim-1-donem')
    d.locator('.b.bp').click()
    p.wait_for_selector('.tt:has-text("Dönem oluşturuldu")')
    assert son(a)[0]['kind'] == 'egtdonem' and len(son(a)[0]['data']['alanlar']) == 2 and 'Başarıyla Oluşturuldu' in p.inner_text('main')
    don = son(a)[0]['id']
    # Norm
    p.locator('.spl button').last.click()
    p.get_by_role('menuitem', name='Norm Belirle').click()
    d.locator('input.nin').first.fill('4')
    cek(p, 'egitim-2-norm')
    d.locator('.b.bp').click()
    p.wait_for_selector('.tt:has-text("Normlar kaydedildi")')
    assert [n['n'] for n in son(a)[0]['data']['norm']] == [4] and '/ 4' in p.inner_text('[aria-label="Öğrenci tanımlama durumu"]')
    # Mentor eşleştirme: aynı alandan mentor listelenir.
    p.get_by_role('button', name='Mentor Eşleştir').click()
    f = p.get_by_label('Mentor eşleştir formu')
    sec(f.locator('select').nth(0), 'Ren Kobayashi')
    assert 'Aiko Tanaka' in f.locator('select').nth(1).inner_text() and 'Haruto' not in f.locator('select').nth(1).inner_text()
    sec(f.locator('select').nth(1), 'Aiko Tanaka')
    f.get_by_label('Başlangıç').fill(gun(-20))
    f.get_by_role('button', name='Raporlama').click()
    cek(p, 'egitim-3-esle')
    f.locator('[type=submit]').click()
    p.wait_for_selector('.tt:has-text("Eşleştirme kaydedildi")')
    k = son(a)[0]
    assert (k['subject'], k['data']) == ('kisi-1', dict(donem=don, mentor='kisi-0', yet=[yt], adim=ad[0], bas=gun(-20)))
    assert 'Sınav bekliyor' in p.inner_text('[aria-label="Mentor eşleştirmeleri"]')
    # Sonuç: 0-100 dışı reddedilir; kayıt yenilemeden sonra durur ve halkaya yansır.
    sekme(p, 'Kataloglar')
    sekme(p, 'Sonuç girişi')
    p.get_by_label('sınav puanı').fill('140')
    p.locator('[aria-label="Sonuç girişi"] .b.bp').click()
    p.locator('[role=status]:has-text("0 ile 100")').wait_for()
    p.get_by_label('sınav puanı').fill('85')
    p.locator('[aria-label="Sonuç girişi"] .b.bp').click()
    p.locator('[role=status]:has-text("sonuçları kaydedildi")').wait_for()
    assert (son(a)[0]['kind'], son(a)[0]['subject'], son(a)[0]['data']) == ('egtsonuc', 'kisi-1', dict(donem=don, sinav=1, puan=85))
    cek(p, 'egitim-4-sonuc')
    p.reload()
    p.wait_for_selector('main h1')
    m = p.inner_text('main')
    assert '1. sınav: 85 · Geçti' in m and '1 · %100' in m and 'Ren Kobayashi' in m
    temiz(p)
    cek(p, 'egitim-5-anlik')
    sekme(p, 'Tüm Dönemler')
    assert '%100' in p.inner_text('[aria-label="Tüm dönemler"]')


def katalog(t):
    a, al, yt, sv, ad = dolu()
    p = t.ac(a, EGT)
    sekme(p, 'Kataloglar')
    cek(p, 'egitim-6-katalog')
    d = p.get_by_role('dialog')
    # Yeni yetkinlik ve alan kapsamı; sıralama; hedef seviye silinemez.
    p.get_by_role('button', name='Yetkinlik ekle').click()
    d.get_by_label('Yetkinlik adı').fill('<img src=x onerror=window.__xss=1>')
    d.get_by_label('Alan kapsamı').select_option(label='Bilgi Teknolojileri Müdürlüğü')
    d.locator('.b.bp').click()
    p.locator('[role=status]:has-text("kaydedildi")').wait_for()
    assert son(a)[0]['data']['alan'] == al[1] and son(a)[0]['data']['kid'] is None
    p.locator('[aria-label="Yetkinlikler"] tbody tr').first.get_by_label('Aşağı al').click()
    p.locator('[aria-label="Yetkinlikler"] tbody tr:first-child:has-text("onerror")').wait_for()
    assert {x['sort'] for x in son(a)} == {0, 1}
    p.get_by_label('Seviyeyi sil: Yetkin').click()
    p.locator('[role=status]:has-text("hedef seviye olduğu için silinemez")').wait_for()
    # Sunucu reddi pencerede görünür, pencere açık kalır.
    p.get_by_role('button', name='Alan ekle').click()
    d.get_by_label('Alan adı').fill('Hukuk')
    a.zorla = {('PUT', '/admin/hr/records/egitim'): (409, 'Bu adla başka bir alan var')}
    d.locator('.b.bp').click()
    d.locator('[role=alert]:has-text("Bu adla başka bir alan var")').wait_for()
    a.zorla = {}
    d.locator('.b.bp').click()
    p.wait_for_selector('[aria-label="Alanlar"] tr:has-text("Hukuk")')
    p.get_by_label('Alanı sil: Hukuk').click()
    p.get_by_role('alertdialog').get_by_role('button').last.click()
    p.locator('[role=status]:has-text("Alan silindi")').wait_for()
    assert son(a)[0]['data'] is None
    # Eğitim içeriği: eğitmen kişi kimliğiyle saklanır.
    sekme(p, 'Eğitim içeriği')
    p.get_by_role('button', name='İçerik ekle').click()
    d.get_by_label('Eğitim içeriği adı').fill('Kayıt ve raporlama')
    sec(d.get_by_label('Eğitmen'), 'Aiko Tanaka')
    d.get_by_label('Gelişim adımı').select_option(label='Uygulama')
    d.locator('.b.bp').click()
    p.wait_for_selector('td:has-text("Kayıt ve raporlama")')
    assert son(a)[0]['data'] == dict(kid=None, ad='Kayıt ve raporlama', sure=4, alan=None, egitmen='kisi-0', adim=ad[1], aktif=True)
    assert 'Aiko Tanaka' in p.inner_text('[aria-label="Eğitim içerikleri"] tbody')
    cek(p, 'egitim-7-icerik')
    sekme(p, 'Gelişim adımı şablonu')
    p.get_by_label('Adımı sil: Uygulama').click()
    p.get_by_role('alertdialog').get_by_role('button').last.click()
    p.locator('[role=status]:has-text("kullanılan adım silinemez")').wait_for()
    temiz(p)


def dar(t):
    a, *_ = dolu()
    for w in (390, 1024):
        p = t.ac(a, ISG, w, 844)
        for s in p.locator('[aria-label="İSG bölümleri"] [role=tab]').all():
            s.click()
            p.wait_for_timeout(80)
            g = p.evaluate('document.documentElement.scrollWidth')
            assert g <= w, (w, s.inner_text(), g)
        cek(p, 'isg-9-%d' % w)
        p = t.ac(a, EGT, w, 844)
        for s in ('Tüm Dönemler', 'Kataloglar', 'Oryantasyon', 'Anlık Durum'):
            sekme(p, s)
            p.wait_for_timeout(80)
            g = p.evaluate('document.documentElement.scrollWidth')
            assert g <= w, (w, s, g)
        cek(p, 'egitim-9-%d' % w)


def main():
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])
        t = Dizi(b)
        hepsi = (durumlar, isg, izinli, ayar, egitim, katalog, dar)
        for f in [f for f in hepsi if f.__name__ in sys.argv] or hepsi:
            f(t)
        b.close()
        assert not t.hata, t.hata
    print('PASS')


if __name__ == '__main__':
    main()
