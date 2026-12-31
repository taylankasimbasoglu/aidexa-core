"""EXA-121 · Performans ve Zimmet Paneli gerçek veriyle (sentetik yönetici API'si, gerçek CSP).

Kayıt kuralları gerçek sunucu modülünden (hr_records: coz, uygula) çalışır. Boş, 401, 403, sunucu hatası; kayıt, 409, yarım kalan
yanıt, sayfa yenilenince kaydın durması; kapalı gönderim düğmeleri; tarayıcı kaydının etkisizliği; zararlı metin; 390 piksel.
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

PERF, ZIM = '/insan-kaynaklari/performans', '/insan-kaynaklari/zimmet-paneli'
GORSEL = sys.argv[sys.argv.index('--gorsel') + 1] if __name__ == '__main__' and '--gorsel' in sys.argv else None
YASAK = ('Sakura', 'Kazuki', 'Akari', 'Asuka', 'Prototip', 'örnek veridir', '(örnek)', 'undefined', 'NaN', '[object', '{{', 'null', '16.12.2026')
ESKI = """for (const k of ['performans-v1','zimmet-v1','ise-baslatma-v1','isg-v1'])
localStorage.setItem('aidexa-prototip-'+k, JSON.stringify({v:1,items:[{id:'ZMT-9999',seri:'SAHTE-1'}],kisi:'Sahte Tarayıcı Kişisi'}));"""


def cek(p, ad):
    if GORSEL:
        p.wait_for_timeout(150)
        p.screenshot(path='%s/%s.png' % (GORSEL, ad), full_page=True)


def temiz(p):
    m = p.inner_text('body')
    for x in YASAK:
        assert x not in m, x
    assert 'Sahte Tarayıcı' not in m and 'SAHTE-1' not in m
    assert p.evaluate('window.__xss') is None and not p.locator('.bky-ornek-veri').count()


def sekme(p, ad):
    p.get_by_role('tab', name=ad, exact=True).click()


def mesaj(p, metin, rol='status'):
    p.wait_for_selector('[role=%s]:has-text("%s")' % (rol, metin))


def gun(n):
    return (today() + timedelta(days=n)).isoformat()


def son(a):
    return a.yazmalar[-1][2]['changes']


def formlar(a):
    for ad, kitle in (('Çalışan formu', 'Tüm çalışanlar'), ('Yönetici formu', 'Yöneticiler')):
        a.kayit('performans', 'form', dict(ad=ad, kitle=kitle, aktif=True, bolumler=[dict(id='b1', ad='Yetkinlikler', ag=100, yet=[dict(id='y1', ad='İletişim', ag=100, sorular=[dict(id='s1', m='Açık iletişim kurar.')])])]))


def durumlar(t):
    for yol, uc in ((PERF, 'performans'), (ZIM, 'zimmet')):
        a = gf.Api(gf.KISILER)
        for zorla, metin, href in (({'/admin/hr/records/' + uc: 503}, 'Kayıtlar alınamadı', None), ({'/admin/hr/records/' + uc: 'kes'}, 'Sunucuya ulaşılamadı', None),
                                   ({'/admin/context': 401}, '', '/giris'), ({'/admin/hr/records/' + uc: 403}, '', '/giris/yeniden-dogrula?next=' + yol.replace('/', '%2F'))):
            a.zorla = zorla
            p = t.ac(a, yol, bekle='#bky-durum [role=alert]')
            assert metin in p.inner_text('#bky-durum') and 'Ren Kobayashi' not in p.inner_text('body')
            assert href is None or p.locator('#bky-durum a[href="%s"]' % href).count(), zorla
            temiz(p)
        # Canlıdaki bugünkü durum: birimler var, personel ve kayıt yok.
        p = t.ac(gf.Api(), yol)
        temiz(p)
        cek(p, uc + '-0-bos')


def performans(t):
    a = gf.Api(gf.KISILER)
    formlar(a)
    p = t.ac(a, PERF, once=ESKI)
    # Dönem: eklenir, açılır; başka dönemle çakışan tarih sunucuda reddedilir ve pencere açık kalır.
    sekme(p, 'Tanımlar')
    p.get_by_role('button', name='Dönem ekle').click()
    d = p.get_by_role('dialog')
    d.get_by_label('Dönem adı').fill('Yıl sonu değerlendirmesi')
    for k, v in (('Başlangıç', -30), ('Bitiş', 60), ('Son gün', 40)):
        d.get_by_label(k, exact=True).fill(gun(v))
    for k, x, y in (('Hedef belirleme', -30, -20), ('Öz değerlendirme', -10, 5), ('Yönetici değerlendirmesi', 6, 15), ('360 geri bildirim', 6, 20)):
        d.get_by_label(k + ' başlangıç').fill(gun(x))
        d.get_by_label(k + ' bitiş').fill(gun(y))
    d.get_by_label('Kalibrasyon toplantısı').fill(gun(25))
    d.get_by_label('Sonuçların paylaşılması').fill(gun(45))
    cek(p, 'performans-1-donem')
    d.get_by_role('button', name='Kaydet').click()
    p.wait_for_selector('td:has-text("Yıl sonu değerlendirmesi")')
    assert son(a)[0]['kind'] == 'donem' and son(a)[0]['data']['durum'] == 'Planlandı' and a.yazmalar[-1][1] == '/admin/hr/records/performans'
    p.get_by_role('button', name='Dönemi aç').click()
    p.get_by_role('alertdialog').get_by_role('button').last.click()
    p.wait_for_selector('button:has-text("Dönemi kapat")')
    assert son(a)[0]['data']['durum'] == 'Açık' and son(a)[0]['version'] == 1
    # Değerlendirme: kişi eklenir, puan girilir, sayfa yenilenince durur; gönderim düğmeleri kapalıdır.
    sekme(p, 'Değerlendirmeler')
    p.get_by_label('Listeye kişi ekle').select_option(label=next(x for x in p.get_by_label('Listeye kişi ekle').inner_text().split('\n') if 'Ren Kobayashi' in x).strip())
    p.get_by_role('button', name='Değerlendirmeye ekle').click()
    p.wait_for_selector('tbody tr:has-text("Ren Kobayashi")', timeout=3000)
    assert son(a)[0]['subject'] == 'kisi-1' and son(a)[0]['data']['durum'] == 'Başlamadı'
    p.get_by_role('button', name='Değerlendir', exact=True).first.click()
    d = p.get_by_role('dialog', name='Değerlendirme')
    cek(p, 'performans-2-degerlendirme')
    for k, v in (('Hedef gerçekleşme (%)', '80'), ('Öz değerlendirme puanı', '4'), ('Yönetici puanı', '4'), ('Görüş', 'Uygun <i>bulundu</i>')):
        d.get_by_label(k).fill(v)
    d.get_by_role('button', name='Kaydet').click()
    d.wait_for(state='detached')
    r = son(a)[0]['data']
    assert (r['hedef'], r['oz'], r['yon'], r['durum']) == (80, 4, 4, 'Tamamlandı'), r
    cek(p, 'performans-3-liste')
    # Hedef: kaydedilir; başka oturum değiştirmişse 409, ekran sunucudaki hâle döner.
    sekme(p, 'Hedefler')
    p.get_by_label('Hedefin adı').fill('Ulaşılan hane <b>sayısı</b>')
    p.get_by_label('Hedefin ağırlığı (%)').fill('40')
    p.get_by_label('Hedef değeri').fill('500 hane')
    p.get_by_role('button', name='Oluştur', exact=True).click()
    p.wait_for_selector('main :text("Ulaşılan hane <b>sayısı</b>")')
    h = son(a)[0]
    assert h['kind'] == 'hedef' and h['data']['ag'] == 40
    cek(p, 'performans-4-hedefler')
    a.defter['performans'][h['id']]['version'] = 9
    once = len(a.defter_gunluk['performans'])
    p.get_by_role('button', name='Hedefi sil').first.click()
    if p.get_by_role('alertdialog').count():
        p.get_by_role('alertdialog').get_by_role('button').last.click()
    p.wait_for_selector('main :text("başka bir oturumda değişti")')
    assert h['id'] in a.defter['performans'] and len(a.defter_gunluk['performans']) == once and 'Ulaşılan hane' in p.inner_text('main')
    # 360°: başlatılır, aynı kişi için ikincisi açılmaz.
    sekme(p, '360° Geri Bildirim')
    p.get_by_role('button', name='Değerlendirmeyi başlat').click()
    mesaj(p, 'başlat')
    g = son(a)[0]
    assert g['kind'] == 'geri360' and g['data']['yanit'] == [] and g['data']['deg'] == 90 * len({k['il'] for k in g['data']['kisiler']})
    cek(p, 'performans-5-360')
    for b in ('Gelişim', 'Performans Paneli'):
        sekme(p, b)
        temiz(p)
        cek(p, 'performans-6-' + b.split()[0])
    n = len(a.yazmalar)
    next(x for x in a.defter['performans'].values() if x['kind'] == 'degerlendirme' and x['subject'] == 'kisi-1')['data'].update(durum='Yöneticide', yon=None)
    p = t.ac(a, PERF)
    sekme(p, 'Değerlendirmeler')
    assert 'Ren Kobayashi' in p.inner_text('tbody') and 'Yıl sonu değerlendirmesi' in p.inner_text('main')
    p.get_by_role('button', name='Hatırlat', exact=True).first.click()
    d = p.get_by_role('dialog', name='Hatırlatma gönder')
    cek(p, 'performans-7-hatirlat')
    assert 'portal bildirimi gönderilir' in d.inner_text()
    for metin in ('hatırlatma bildirimi gitti', 'bugün zaten hatırlatma gitti'):
        if not d.is_visible():
            p.get_by_role('button', name='Hatırlat', exact=True).first.click()
        d.get_by_role('button', name='Hatırlat (').click()
        p.locator('[role=status]:has-text("%s")' % metin).wait_for()
    assert len(a.yazmalar) == n + 2 and a.yazmalar[-1][1:] == ('/admin/hr/performance/remind', {'groups': ['oz', 'yon', 'bas'], 'subject': None})
    p.locator('tbody').get_by_role('button', name='Hatırlat').first.click()
    p.locator('tbody .chip:has-text("Hatırlatıldı")').first.wait_for()
    assert a.yazmalar[-1][2]['subject'] == 'kisi-1'
    # Yanıt kesilirse başarı denmez, durum sunucudan yeniden okunur.
    temiz(p)
    assert not any('RED' in x for x in a.yazmalar)


def ayni_ad(t):
    """Aynı adlı çalışanlar (sicilli, sicilsiz, aynı unvanlı) ayrı kalır; ekran oturumdaki kişiyle açılır."""
    a = gf.Api(gf.KISILER)
    ben = next(k for k in a.kisiler if k['subject'] == 'kisi-0')
    ayni = [k for k in a.kisiler if k['subject'] in ('kisi-1', 'kisi-2', 'kisi-3')]
    for k in ayni:
        k.update(first_name=ben['first_name'], last_name=ben['last_name'], registry_no=None, unvan=ayni[0]['unvan'], birim=ayni[0]['birim'])
    p = t.ac(a, PERF)
    K = p.evaluate("BKY_GERCEK.kadro().map((k) => [k.sub, k.ad])")
    assert len({ad for _, ad in K}) == len(K) == len(a.kisiler), K
    ad = dict(K)
    assert ad['kisi-0'].endswith('(' + ben['registry_no'] + ')') and 'sicil yok' not in str(K), K
    assert len([1 for k in ayni if ayni[0]['unvan'][0] in ad[k['subject']]]) == 3, K
    assert p.evaluate("BKY_GERCEK.kadro().filter((k) => k.ad.startsWith('Aiko Tanaka')).map((k) => BKY_GERCEK.harf(k.ad))") == ['AT'] * 4
    # Ad, kayıtların geliş sırasına bağlı değildir.
    a.kisiler.reverse()
    assert dict(t.ac(a, PERF).evaluate("BKY_GERCEK.kadro().map((k) => [k.sub, k.ad])")) == ad
    p = t.ac(a, PERF)
    sekme(p, '360° Geri Bildirim')
    secili = p.evaluate("Array.from(document.querySelectorAll('select')).map((s) => s.value)")
    assert ad['kisi-0'] in secili, secili
    cek(p, 'performans-10-ayni-ad')


def kaydet(p, metin=None):
    p.get_by_role('dialog').locator('button[type=submit]').click()
    if metin:
        mesaj(p, metin)


def zimmet(t):
    a = gf.Api(gf.KISILER)
    p = t.ac(a, ZIM, once=ESKI)
    p.get_by_role('button', name='Envanter').first.click()

    def bolum(ad):
        p.get_by_role('button', name=ad).first.click()

    d = p.get_by_role('dialog')
    bolum('Kategoriler')
    p.get_by_role('button', name='Kategori ekle').click()
    d.get_by_label('Kategori adı').fill('Bilgisayar')
    kaydet(p, 'Bilgisayar')
    p.get_by_role('button', name='Kategori ekle').click()
    d.get_by_label('Kategori adı').fill('bilgisayar')
    kaydet(p)
    d.locator('[role=alert]').wait_for()
    p.get_by_role('dialog').get_by_role('button', name='Kapat').first.click()
    p.get_by_role('button', name='Kaydetmeden kapat').click()
    bolum('Kalem tanımları')
    p.get_by_role('button', name='Kalem tanımı ekle').click()
    for k, v in (('Kalem adı', 'Dizüstü bilgisayar'), ('Marka', 'Lenovo'), ('Model', 'T14')):
        d.get_by_label(k, exact=True).fill(v)
    kaydet(p, 'Dizüstü')
    bolum('Tutanak şablonları')
    p.get_by_role('button', name='Şablon ekle').click()
    d.get_by_label('Şablon adı').fill('Zimmet teslim tutanağı')
    d.get_by_label('Tutanak metni').fill('Ben [KİŞİ], [DEMİRBAŞ] ([DNO], [SERİ]) demirbaşını [TARİH] günü teslim aldım.')
    cek(p, 'zimmet-1-sablon')
    kaydet(p, 'Zimmet teslim tutanağı')
    assert son(a)[0]['data']['def'] is True
    bolum('Demirbaş envanteri')
    p.get_by_role('button', name='Demirbaş ekle').first.click()
    d.get_by_label('Seri no').fill('SN-0001')
    d.get_by_label('Alış tarihi').fill(gun(-100))
    d.get_by_label('Alış bedeli (₺)').fill('32000')
    kaydet(p, 'ZMT-')
    x = son(a)[0]
    assert x['data']['st'] == 'Depoda' and x['subject'] is None and a.bid(x['data']['loc'])
    cek(p, 'zimmet-2-envanter')
    # Zimmet ver: tutanak imza bekler; sayfa yenilenince kayıt durur.
    p.get_by_role('button', name='Zimmet listesi').first.click()
    p.get_by_role('button', name='Zimmet ver', exact=True).first.click()
    s = p.locator('#zmform select').first
    s.select_option(label=next(o.strip() for o in s.locator('option').all_inner_texts() if 'Ren Kobayashi' in o))
    p.get_by_label('Demirbaş (depoda boşta olanlar)').select_option(index=1)
    cek(p, 'zimmet-3-ver')
    p.locator('#zmform button[type=submit]').click()
    p.wait_for_selector('tbody tr:has-text("Ren Kobayashi")', timeout=3000)
    x = son(a)[0]
    assert x['subject'] == 'kisi-1' and x['data']['st'] == 'Zimmette' and x['data']['tut'] == 'İmza bekliyor', x
    cek(p, 'zimmet-4-liste')
    p = t.ac(a, ZIM)
    assert 'Ren Kobayashi' in p.inner_text('tbody') and 'SN-0001' in p.inner_text('tbody')
    temiz(p)
    a.kayit('zimmet', 'ztutanak', {'tur': 'İade', 'ad': 'İade tutanağı', 'metin': '[KİŞİ], [DEMİRBAŞ] demirbaşını iade etti.', 'on': True, 'def': True})
    p = t.ac(a, ZIM)
    # Başka oturum değiştirmişse kayıt yazılmaz, başarı mesajı çıkmaz.
    a.defter['zimmet'][x['id']]['version'] = 7
    p.locator('tbody tr', has_text='SN-0001').get_by_role('button', name='İade').first.click()
    i = p.get_by_role('dialog', name='Zimmet iade akışı')
    cek(p, 'zimmet-5-iade')
    for _ in range(6):
        if not i.count() or a.yazmalar[-1][-1] == 'RED':
            break
        b = i.locator('button.bp:enabled, button.b:enabled')
        if not b.count():
            break
        b.last.click()
        p.wait_for_timeout(150)
        if p.locator('.tt').count():
            break
    m = p.locator('.tt').inner_text()
    assert 'başka bir oturumda değişti' in m, m
    assert a.defter['zimmet'][x['id']]['data']['st'] == 'Zimmette'
    # KKD: kalem ve görev tanımı İSG ve Uyum kaydından okunur; teslim kaydı yazılır.
    kk = a.kayit('zimmet', 'kk', dict(ad='Baret', kat='Baş koruma', ay=12, std='EN 397', aktif=True))
    a.kayit('zimmet', 'gr', dict(ad='Saha görevlisi', risk='', hedef='all', items=[kk], per=[]))
    p = t.ac(a, ZIM)
    p.get_by_role('button', name='KKD teslimi').first.click()
    assert 'Baret' in p.inner_text('main')
    cek(p, 'zimmet-6-kkd')
    p.get_by_role('button', name='KKD teslim et').first.click()
    d = p.get_by_role('dialog')
    s = d.locator('select').first
    s.select_option(label=next(o.strip() for o in s.locator('option').all_inner_texts() if 'Sora Mori' in o))
    d.get_by_label('KKD kalemi').select_option(kk)
    cek(p, 'zimmet-7-kkd-form')
    kaydet(p, 'Sora Mori')
    x = son(a)[0]
    assert x['kind'] == 'kkt' and x['subject'] == 'kisi-4' and x['data']['durum'] == 'Aktif'
    temiz(p)
    cek(p, 'zimmet-8-son')


def istek(t):
    """İşe Başlatma planından gelen zimmet isteği: form hazır dolar, verilince istek işlenir, hepsi verilince kart kalkar."""
    a = gf.Api(gf.KISILER)
    kat = a.kayit('zimmet', 'zkat', dict(ad='Bilgisayar', ac='', on=True))
    kalem = [a.kayit('zimmet', 'zkalem', dict(cat=kat, ad=ad, marka='Örnek', model='A1', on=True)) for ad in ('Dizüstü bilgisayar', 'İş Telefonu')]
    a.kayit('zimmet', 'ztutanak', {'tur': 'Zimmet teslim', 'ad': 'Teslim tutanağı', 'metin': '[KİŞİ], [DEMİRBAŞ] demirbaşını teslim aldı.', 'on': True, 'def': True})
    dem = lambda no, k: a.kayit('zimmet', 'zdemirbas', dict(no=no, k=k, seri='SN-%d' % no, d=gun(-9), st='Depoda', tut='—', alis=gun(-9), bedel=1, loc=a.birimler[0]['id'], raf='', used=False, yen=None, tpl=None, rtpl=None, hg=''))
    dem(1001, kalem[0])
    p = t.ac(a, ZIM)
    p.wait_for_selector('text=SN-1001')
    assert 'İşe başlatmadan gelen' not in p.inner_text('main')
    a.zimmet_planlari.append(dict(subject='kisi-4', start_date=gun(3), clothing_size='L', shoe_size='42', steps=[dict(tip='zimmet', g=gun(-2), bit='', son=gun(-1), istek=[dict(m='M2', v=''), dict(m='M1', v='')])]))
    p = t.ac(a, ZIM)
    b = p.get_by_role('region', name='İşe başlatmadan gelen zimmet istekleri')
    m = b.inner_text()
    for x in ('1 kişi bekliyor', 'Sora Mori', '0 / 2 verildi', 'Depoda hazır: SN-1001', 'Depoda boşta yok', 'Beden L · Ayakkabı 42'):
        assert x in m, (x, m)
    assert b.get_by_role('link', name='Planı aç').get_attribute('href') == 'IseBaslatma.dc.html#plan=kisi-4'
    cek(p, 'zimmet-10-istek')
    b.get_by_role('button', name='Demirbaş ekle').click()
    assert p.get_by_role('dialog').locator('select').first.input_value() == kalem[1]
    p.get_by_role('dialog').get_by_role('button', name='Kapat').first.click()
    b.get_by_role('button', name='Sora Mori için Dizüstü bilgisayar zimmeti ver').click()
    p.locator('#zmform button[type=submit]').click()
    p.wait_for_selector('text=İşe başlatma isteği işlendi')
    x = son(a)[0]
    assert x['subject'] == 'kisi-4' and x['data']['seri'] == 'SN-1001', x
    assert '1 / 2 verildi' in b.inner_text() and 'SN-1001' in b.inner_text()
    dem(1002, kalem[1])
    p = t.ac(a, ZIM)
    p.get_by_role('button', name='Sora Mori için İş telefonu zimmeti ver').click()
    p.locator('#zmform button[type=submit]').click()
    p.wait_for_selector('text=İşe başlatma zimmet adımı tamamlandı')
    assert not p.get_by_role('region', name='İşe başlatmadan gelen zimmet istekleri').count()
    temiz(p)
    a = gf.Api(gf.KISILER)
    a.zimmet_planlari.append(dict(subject='kisi-4', start_date=gun(3), clothing_size=None, shoe_size='', steps=[dict(tip='zimmet', g=gun(-2), bit='', son=gun(1), istek=[dict(m='M3', v='')])]))
    p = t.ac(a, ZIM, w=390)
    p.get_by_role('button', name='Demirbaş ekle').first.click()
    assert '“Tablet” adıyla kalem tanımı ekleyin' in p.get_by_role('dialog').inner_text()
    cek(p, 'zimmet-11-istek-dar')


def dar(t):
    a = gf.Api(gf.KISILER)
    formlar(a)
    for w in (390, 1024):
        p = t.ac(a, PERF, w, 844)
        for s in ('Performans Paneli', 'Değerlendirmeler', 'Hedefler', '360° Geri Bildirim', 'Gelişim', 'Tanımlar'):
            sekme(p, s)
            p.wait_for_timeout(80)
            g = p.evaluate('document.documentElement.scrollWidth')
            assert g <= w, (w, s, g)
        cek(p, 'performans-9-%d' % w)
        p = t.ac(a, ZIM, w, 844)
        for s in ('Zimmet listesi', 'Envanter', 'KKD teslimi'):
            p.get_by_role('button', name=s).first.click()
            p.wait_for_timeout(80)
            g = p.evaluate('document.documentElement.scrollWidth')
            assert g <= w, (w, s, g)
        cek(p, 'zimmet-9-%d' % w)


def amir(t):
    """A-277: 360° "Üst" organizasyondaki amirdir; eski özel seçim kullanılmaz, birim yöneticisi değişince değişir."""
    a = gf.Api(gf.KISILER)
    k = {x['subject']: x for x in a.kisiler}
    b = a.b(k['kisi-1']['birim'])
    k['kisi-3']['birim'] = k['kisi-1']['birim']
    adi = lambda s: k[s]['first_name'] + ' ' + k[s]['last_name']  # noqa: E731
    ust = lambda p: p.locator('.card:has(> div [aria-label="Üst"])').last.inner_text()  # noqa: E731
    a.defter['performans']['eski'] = dict(id='eski', kind='amir360', subject='kisi-3', sort=0, version=1, created_at='2026-12-01T08:00:00+00:00', updated_at='2026-12-01T08:00:00+00:00', data={'birim': b['id']})
    for yon in ('kisi-0', 'kisi-3'):
        b['yon'] = yon
        p = t.ac(a, PERF)
        sekme(p, '360° Geri Bildirim')
        p.locator('#ks').select_option(adi('kisi-1'))
        assert adi(yon) in ust(p) and 'Organizasyondaki amiri' in ust(p), (yon, ust(p))
        sekme(p, 'Tanımlar')
        p.get_by_text('360° amirleri', exact=True).first.click()
        satir = p.locator('tbody tr', has_text=adi(yon)).first
        assert 'Birim yöneticisi' in satir.inner_text() and p.locator('main tbody select').count() == 0, satir.inner_text()
        temiz(p)
        cek(p, 'performans-11-amir-' + yon)
    # Hiç amir yoksa uydurulmaz; açıkça yazılır.
    for x in a.birimler:
        x['yon'] = None
    p = t.ac(a, PERF)
    sekme(p, '360° Geri Bildirim')
    p.locator('#ks').select_option(adi('kisi-1'))
    assert 'Organizasyonda amiri tanımlı değil' in ust(p), ust(p)
    sekme(p, 'Tanımlar')
    p.get_by_text('360° amirleri', exact=True).first.click()
    assert 'Amir tanımlı değil' in p.inner_text('tbody') and 'Eksik' in p.inner_text('tbody')
    assert not a.yazmalar and 'eski' in a.defter['performans']


def arac(t):
    """EXA-144: araca zimmetli demirbaş plakasıyla görünür; panelden yapılan başka değişiklik araç bağını bozmaz."""
    a = gf.Api(gf.KISILER)
    kat = a.kayit('zimmet', 'zkat', {'ad': 'Telsiz', 'ac': '', 'on': True})
    kalem = a.kayit('zimmet', 'zkalem', {'cat': kat, 'ad': 'El telsizi', 'marka': 'A', 'model': 'B', 'on': True})
    dem = a.kayit('zimmet', 'zdemirbas', {'no': 1, 'k': kalem, 'seri': 'SN-ARAC', 'd': '2026-12-01', 'st': 'Zimmette', 'tut': 'İmza bekliyor', 'alis': '2026-01-05', 'bedel': 10, 'loc': a.birimler[0]['id'], 'raf': '', 'used': True, 'yen': None, 'tpl': None, 'rtpl': None, 'hg': '', 'arac': 7, 'aracDurum': 'Hasarlı'})
    a.zimmet_arac = {'araclar': {'7': '99 TST 007'}, 'aracZimmetleri': [{'no': 'AZM-0001', 'subject': 'kisi-1', 'plaka': '99 TST 007', 'ad': 'Deneme Araç', 'veris': '2026-12-01', 'tutanak': 'İmzalı', 'malzeme': []}]}
    p = t.ac(a, ZIM)
    m = p.inner_text('main')
    assert '99 TST 007 (araç)' in m and 'Araç zimmetleri' in m and 'Deneme Araç' in m, m[:900]
    cek(p, 'zimmet-9-arac')
    p.locator('tbody tr', has_text='SN-ARAC').get_by_role('button', name='imzalandı olarak işaretle').click()
    p.wait_for_timeout(400)
    x = a.defter['zimmet'][dem]
    assert x['subject'] is None and (x['data']['tut'], x['data']['arac'], x['data']['aracDurum']) == ('İmzalı', 7, 'Hasarlı'), x
    p.get_by_role('button', name='Zimmet ver', exact=True).first.click()
    assert not any('99 TST 007' in o for o in p.locator('#zmform select').first.locator('option').all_inner_texts())


def main():
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])
        t = Dizi(b)
        secili = [f for f in (durumlar, performans, ayni_ad, amir, zimmet, arac, istek, dar) if f.__name__ in sys.argv] or (durumlar, performans, ayni_ad, amir, zimmet, arac, istek, dar)
        for f in secili:
            f(t)
        b.close()
        assert not t.hata, t.hata
    print('PASS')


if __name__ == '__main__':
    main()
