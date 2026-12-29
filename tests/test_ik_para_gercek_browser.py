"""EXA-121 · Personel Borçları, Harcama ve Avans, Bordro ve Puantaj, İK Bütçesi gerçek veriyle (sentetik sunucu, gerçek kurallar ve CSP).

Kayıtlar ve hesaplar, yazılan istekler, maske, 409, 401/403/503, yetkisiz ve boş durum, kapalı denetimler ve gerekçeleri,
tarayıcı deposu, zararlı metin ve 390 piksel. Sunucu kurallarının ayrıntısı test_para_postgres'tedir.
"""
import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import insan_kaynaklari_fixture as fx  # noqa: E402
from ik_para_fixture import FIS, ParaApi  # noqa: E402
from playwright.sync_api import expect, sync_playwright  # noqa: E402
from test_ik_organizasyon_gercek_browser import ESKI, ORNEK, Dizi  # noqa: E402

BORC, HARCAMA, BORDRO, BUTCE = ('/insan-kaynaklari/' + x for x in ('personel-borclari', 'harcama-ve-avans', 'bordro-ve-puantaj', 'ik-butcesi'))
UC = {BORC: 'borc', HARCAMA: 'harcama', BORDRO: 'bordro', BUTCE: 'butce'}
GORSEL = sys.argv[2] if __name__ == '__main__' and '--gorsel' in sys.argv else ''
# Prototipin kişileri ve bu ekranlara özgü örnek işaretleri
SAHTE = ORNEK + ('Akari Nomura', 'Asuka Murata', 'Ayaka Matsui', 'Hayato Ishii', 'Itsuki Noguchi', 'Kenta Sugiyama', 'Mai Sakamoto', 'Makoto Harada', 'Mio Taniguchi', 'Rin Okamoto', 'Tutarlar örnek', 'Sahte')
ZEHIR = ESKI + "for (const k of ['borc-v1','personelborclari-v1','harcama-v1','harcamaavans-v1','bordro-v1','bordropuantaj-v1','butce-v1','ikbutcesi-v1']) localStorage.setItem('aidexa-prototip-'+k, d);"
YAVAS = "(() => { const f = window.fetch; window.fetch = async (u, o) => { const r = await f(u, o); if (o && o.method && o.method !== 'GET') await new Promise((t) => setTimeout(t, 600)); return r; }; })();"
B = '\u00a0'
BOS = {BORC: ('Açık taksit planı yok.', 'Kayıt yok.', 'Kapanan borç yok.'), HARCAMA: ('Bu durumda harcama yok.',), BORDRO: (), BUTCE: ()}


def bol(p, ad): return p.get_by_role('region', name=ad, exact=True)
def dg(p): return p.get_by_role('dialog')
def dugme(p, ad): return p.get_by_role('button', name=ad, exact=True)
def yazildi(p, metin): expect(p.locator('main [role=status]').filter(has_text=metin)).to_be_visible()
def son(a): return a.yazmalar[-1]


def saglam(p, w):
    """Yatay taşma, örnek kişi, zararlı metnin çalışması ve tarayıcı deposuna yazma yok."""
    assert p.evaluate('document.documentElement.scrollWidth') <= w
    m = p.inner_text('main')
    assert not [x for x in SAHTE if x in m], [x for x in SAHTE if x in m]
    assert not p.evaluate('window.__xss') and not p.locator('main img[src="x"]').count()


def cek(p, ad):
    if GORSEL: p.screenshot(path='%s/%s.png' % (GORSEL, ad), full_page=True)


def dolu():
    """Avans planı, zimmet borcu, bekleyen ve onaylı harcama, bekleyen avans, bir onaylı izin ve fazla mesai."""
    from datetime import date
    a = ParaApi().ucretli()
    a.para_iban = {'kisi-3'}
    a.donem()
    a.is_('borc', 'kayit-ekle', subject='kisi-3', tur='avans', tutar=1_200_000, taksit=4, gerekce='Kira desteği için avans', belge='Avans talep formu')
    a.is_('borc', 'kayit-ekle', subject='kisi-4', tur='harcama', tutar=75_050, taksit=1, gerekce='Yol gideri iadesi', belge='Harcama fişi/faturası')
    h = dict(birim=a.b('0034')['id'], tarih='2026-12-14', ack='Saha ziyareti ulaşım gideri', bk='', ek=FIS)
    kat = a.bak('harcama')['kategoriler'][0]['id']
    a.is_('harcama', 'harcama-ekle', subject='kisi-3', kat=kat, tutar=40_000, fis=FIS, **h)
    a.is_('harcama', 'harcama-ekle', subject='kisi-6', kat=kat, tutar=30_000, fis=FIS, **dict(h, ack='<img src=x onerror=window.__xss=1> taksi'))
    a.is_('harcama', 'harcama-ekle', subject='kisi-1', kat=kat, tutar=20_000, fis=FIS, **h)
    a.is_('harcama', 'avans-ekle', subject='kisi-5', tutar=600_000, taksit=3)
    a.para_izin = [dict(subject='kisi-3', starts=date(2026, 12, 7), ends=date(2026, 12, 8), kind='annual', ad='Yıllık izin', paid=True)]
    a.para_mesai = [dict(subject='kisi-3', day=date(2026, 12, 9), dakika=120)]
    a.para_gor.clear()
    return a


def borc(t):
    a = dolu()
    p = t.ac(a, BORC, once=ZEHIR)
    pl = bol(p, 'Taksit planları')
    expect(pl).to_contain_text('Yui Nakamura')
    assert '₺' + B + '12.000' in pl.inner_text() and '₺' + B + '3.000' in pl.inner_text() and '0 / 4' in pl.inner_text()
    assert '₺' + B + '750,50' in bol(p, 'Kurum borcu ve alacağı').inner_text()
    assert ('kisi-3', 'borc') in a.para_gor and ('kisi-4', 'borc') in a.para_gor
    saglam(p, 1440)
    pl.get_by_role('button', name=re.compile('Yui Nakamura')).click()
    pn = bol(p, 'Taksit planı')
    assert 'Oca 2027' in pn.inner_text() and pn.locator('tbody tr').count() == 4
    cek(p, 'borc-1440')
    # Erteleme: isteyen de onaylayan da kendi borcu olmayan İK
    dugme(pn, 'Bir ay ertele').click()
    expect(pn).to_contain_text('Erteleme onay bekliyor')
    assert son(a)[2]['islem'] == 'erte-iste' and set(son(a)[2]) == {'islem', 'id', 'version'}
    dugme(pn, 'Ertelemeyi onayla').click()
    expect(pn).not_to_contain_text('Oca 2027')
    assert son(a)[2]['onay'] is True and 'Şub 2027' in pn.inner_text()
    pn.get_by_role('switch').click()
    expect(pn.get_by_role('switch')).to_have_attribute('aria-checked', 'false')
    # Yeni kayıt: sunucu kuralı pencerede kalır, geçerli kayıt listeye girer
    p.get_by_role('button', name='Yeni borç/alacak kaydı').click()
    d = dg(p)
    d.get_by_label('Personel').select_option('kisi-5')
    d.get_by_label('Tür').select_option('zimmet')
    d.get_by_label('Tutar (₺)').fill('900')
    d.get_by_label('Gerekçe').fill('Kayıp telsiz bedeli')
    d.get_by_label('Belge').select_option(index=1)
    d.get_by_role('button', name='Kaydı oluştur').click()
    expect(dg(p)).to_have_count(0)
    g = son(a)[2]
    assert (g['islem'], g['subject'], g['tur'], g['tutar'], g['taksit'], g['gerekce']) == ('kayit-ekle', 'kisi-5', 'zimmet', 90_000, 1, 'Kayıp telsiz bedeli') and len(son(a)) == 3
    expect(bol(p, 'Taksit planları')).to_contain_text('Mei Kimura')
    # 409: başkası arada değiştirdi; ileti görünür, liste yenilenir
    pl.get_by_role('button', name=re.compile('Yui Nakamura')).click() if not bol(p, 'Taksit planı').count() else None
    r = next(k for k in a.para['kayit'] if k['subject'] == 'kisi-3' and k['tur'] == 'plan')
    r['version'] += 1
    n = a.sayac
    bol(p, 'Taksit planı').get_by_role('switch').click()
    expect(p.locator('main')).to_contain_text('Kayıt siz açtıktan sonra değişti')
    assert a.sayac > n and r['veri']['mode'] == 'elle'
    # Erken kapatma
    p.get_by_role('button', name='Erken kapat').click()
    dg(p).get_by_role('button', name='Erken kapat').click()
    expect(bol(p, 'Kapanan borçlar')).to_contain_text('Yui Nakamura')
    assert son(a)[2]['islem'] == 'plan-kapat'
    p.get_by_role('tab', name='Tanımlar').click()
    t_ = p.get_by_role('tabpanel', name='Tanımlar')
    assert 'Avans' in t_.inner_text() and '%25' in t_.inner_text()
    cek(p, 'borc-tanim-1440')
    p = t.ac(dolu(), BORC, 390, 844)
    saglam(p, 390)
    cek(p, 'borc-390')


def harcama(t):
    a = dolu()
    a.kisiler[3]['past'] = [dict(until='2026-12-15', title='Eski Unvan', unit='Genel Müdürlük', unitId=None)]  # A-281: 14 Aralık harcaması
    p = t.ac(a, HARCAMA, once=ZEHIR)
    l = bol(p, 'Harcamalar')
    expect(l).to_contain_text('Yui Nakamura')
    assert '<img src=x onerror=window.__xss=1> taksi' in l.inner_text()
    saglam(p, 1440)
    cek(p, 'harcama-1440')
    satir = lambda ad: l.locator('tbody tr').filter(has_text=ad)  # noqa: E731
    assert a.kisiler[3]['subject'] == 'kisi-3' and 'Eski Unvan' in satir('Yui Nakamura').inner_text() and 'Eski Unvan' not in satir('Hina Abe').inner_text()
    # Kendi harcamasına karar veremez; düğme görünür ama kapalıdır
    ben = satir('Ren Kobayashi').get_by_role('button', name='Onayla')
    assert ben.is_disabled() and ben.get_attribute('title')
    satir('Yui Nakamura').get_by_role('button', name='Onayla').click()
    expect(satir('Yui Nakamura')).to_contain_text('Onaylandı')
    assert son(a)[2]['islem'] == 'onayla' and set(son(a)[2]) == {'islem', 'id', 'version'}
    satir('Hina Abe').get_by_role('button', name='Reddet').click()
    dg(p).locator('textarea, input').first.fill('Kısa')
    dg(p).get_by_role('button', name=re.compile('^Red')).click()
    expect(dg(p)).to_contain_text('en az 5 karakter')
    dg(p).locator('textarea, input').first.fill('Fiş başka bir güne ait')
    dg(p).get_by_role('button', name=re.compile('^Red')).click()
    expect(satir('Hina Abe')).to_contain_text('Reddedildi')
    assert son(a)[2]['gerekce'] == 'Fiş başka bir güne ait'
    # Yeni harcama: "Örnek fiş ekle" kapalı, gerçek dosya şifreli belge olarak gider
    y = bol(p, 'Yeni harcama')
    o = y.get_by_role('button', name='Örnek fiş ekle')
    assert o.is_disabled() and o.get_attribute('title')
    y.get_by_label('Personel').select_option('kisi-4')
    y.get_by_label('Tarih').fill('2026-12-15')
    y.get_by_label('Tutar (₺)').fill('125')
    y.get_by_label('Açıklama').fill('Tapu müdürlüğü ulaşımı')
    from hassas_ornek import png
    y.get_by_label('Fiş dosyası seç').set_input_files(dict(name='makbuz.png', mimeType='image/png', buffer=png()))
    y.get_by_label('Ek belge seç').set_input_files(dict(name='yol.png', mimeType='image/png', buffer=png()))
    expect(y).to_contain_text('makbuz.png')
    expect(y).to_contain_text('yol.png')
    dugme(y, 'Harcamayı gönder').click()
    expect(satir('Sora Mori')).to_contain_text('Tapu müdürlüğü ulaşımı')
    g = son(a)[2]
    assert g['birim'] == a.b('3435')['id'], g['birim']  # A-283: kişinin birimi kimliğiyle gider
    assert (g['subject'], g['tutar'], g['tarih'], g['fis']['ad'], g['ek']['ad']) == ('kisi-4', 12_500, '2026-12-15', 'makbuz.png', 'yol.png') and len(a.para['belge']) == 8
    # Avans: kural kontrolü sunucuyla aynı, onay taksit planını açar
    p.get_by_role('tab', name=re.compile('^Avanslar')).click()
    av = bol(p, 'Avanslar')
    assert '₺' + B + '6.000' in av.inner_text()
    av.locator('tbody tr').filter(has_text='Mei Kimura').get_by_role('button', name='Onayla').click()
    expect(av.locator('tbody tr').filter(has_text='Mei Kimura')).to_contain_text('Onaylandı')
    assert [k['subject'] for k in a.para['kayit'] if k['tur'] == 'plan'] == ['kisi-3', 'kisi-5']
    # Ödeme trafiği: hesap numarası görünmez, yalnız kayıtlı olup olmadığı
    p.get_by_role('tab', name=re.compile('^Ödeme Trafiği')).click()
    tr = bol(p, 'Ödeme trafiği')
    tr.locator('.ic').filter(has_text='Yui Nakamura').get_by_role('button').click()
    expect(tr.locator('.ic').filter(has_text='Yui Nakamura')).to_contain_text('TR•• ••••')
    assert son(a)[2]['islem'] == 'odeme' and son(a)[2]['durum'] == 'odenecek' and len(son(a)[2]['kayitlar']) == 1 and len(son(a)) == 3
    tr.locator('.ic').filter(has_text='Mei Kimura').get_by_role('button').click()
    expect(tr.locator('.ic').filter(has_text='Mei Kimura')).to_contain_text('IBAN kayıtlı değil')
    assert not re.search(r'TR\d', tr.inner_text())
    cek(p, 'harcama-odeme-1440')
    p.get_by_role('tab', name=re.compile('^Kategori')).click()
    assert bol(p, 'Kategori ve limitler').get_by_role('button', name='Kategori ekle').is_enabled()
    p = t.ac(dolu(), HARCAMA, 390, 844)
    saglam(p, 390)
    cek(p, 'harcama-390')
    p.get_by_role('tab', name=re.compile('^Ödeme Trafiği')).click()
    saglam(p, 390)


def yavas(t):
    """Kayıt sürerken basılan ikinci düğme kaybolmaz: kayıt bitene kadar kapalıdır, sonra işler."""
    a = dolu()
    p = t.ac(a, HARCAMA, once=YAVAS)
    satir = lambda ad: bol(p, 'Harcamalar').locator('tbody tr').filter(has_text=ad)  # noqa: E731
    n = len(a.yazmalar)
    satir('Yui Nakamura').get_by_role('button', name='Onayla').click()
    assert p.locator('[aria-busy=true]').count() == 1
    satir('Hina Abe').get_by_role('button', name='Onayla').click()
    for ad in ('Yui Nakamura', 'Hina Abe'): expect(satir(ad)).to_contain_text('Onaylandı')
    expect(p.locator('[aria-busy=true]')).to_have_count(0)
    assert len(a.yazmalar) == n + 2


def bordro(t):
    a = dolu()
    p = t.ac(a, BORDRO, once=ZEHIR)
    pt = bol(p, 'Puantaj tablosu')
    expect(pt).to_contain_text('Yui Nakamura')
    saglam(p, 1440)
    # Tutar, düğmeye basılmadan sunucudan istenmez
    oz = bol(p, 'Bordro özeti')
    assert '•••' in oz.inner_text() and '60.000' not in p.content() and not [x for x in a.para_gor if x[1].startswith('ucret') or x[1] == 'bordro'], a.para_gor
    assert 'Net tutarlar tahminidir; resmî bordro değildir.' in oz.inner_text() and 'Net (örnek)' not in oz.inner_text()
    dugme(oz, 'Ücretleri göster (yetkili)').click()
    expect(oz).to_contain_text('₺' + B + '60.000')
    assert {s for s, _ in a.para_gor} >= {'kisi-0', 'kisi-3', 'kisi-6'}
    dugme(oz, 'Ücretleri gizle').click()
    assert '60.000' not in oz.inner_text()
    satir = pt.locator('tbody tr').filter(has_text='Yui Nakamura')
    assert '2 gün' in satir.inner_text() and '2 sa' in satir.inner_text()
    satir.get_by_role('button', name=re.compile('gün ızgarasını aç')).click()
    iz = bol(p, 'Gün ızgarası')
    assert '2 gün izin' in iz.inner_text() and '2 saat fazla mesai' in iz.inner_text()
    iz.get_by_role('button', name=re.compile('^10 · ')).click()
    iz.get_by_label('Puantaj kodu').select_option('M')
    iz.get_by_label('Saat', exact=True).fill('1,5')
    dugme(iz, 'Günü kaydet').click()
    yazildi(p, 'kaydı güncellendi')
    assert son(a)[2] == dict(islem='gun-yaz', donem='2026-12', subject='kisi-3', gun='2026-12-10', kod='M', dakika=90)
    expect(iz).to_contain_text('3,5 saat fazla mesai')
    cek(p, 'bordro-1440')
    # Rol denemesi ve yetki tablosu görünür ama kapalıdır
    for r in ('Muhasebe', 'Birim'):
        b = bol(p, 'Dönem ve rol').get_by_role('button', name=re.compile(r)).first
        assert b.is_disabled() and b.get_attribute('title')
    s = bol(p, 'Puantaj yetkilendirme').get_by_role('switch')
    assert s.count() == 15 and all(s.nth(i).is_disabled() and s.nth(i).get_attribute('title') for i in range(15))
    # Onay bekleyen satır varken puantaj kapanmaz; hepsi onaylanınca süreç ilerler, son adım kapalı kalır
    ad = bol(p, 'Sıradaki adım')
    ad.locator('button.bp').click()
    expect(dg(p).get_by_role('alert')).to_contain_text('Eksik onay tamamlanmadan puantaj kapatılamaz')
    assert dg(p).get_by_role('button', name='Puantajı kapat').get_attribute('aria-disabled') == 'true'
    dg(p).get_by_role('button', name='Vazgeç').click()
    assert a.bak('bordro')['donem'] == '2026-12' and a.para['tanim'][-1]['veri']['adim'] == 1
    for x in range(7 + 1):
        if not a._bekleyen(): break
        a.is_('bordro', 'onay', donem='2026-12', subject=a._bekleyen()[0], actor='kisi-2')
    a.is_('bordro', 'kapat', donem='2026-12')
    a.is_('bordro', 'aktar', donem='2026-12')
    p.reload()
    expect(bol(p, 'Sıradaki adım').locator('button.bp')).to_be_enabled()
    bol(p, 'Sıradaki adım').locator('button.bp').click()
    p.wait_for_timeout(400)
    if dg(p).count(): dg(p).locator('button.bp').click()
    expect(bol(p, 'Dönem ve rol')).to_contain_text('Açık · Ödeme adımında')
    assert son(a)[2] == dict(islem='hazirla', donem='2026-12')
    k = bol(p, 'Sıradaki adım').get_by_role('button', name=re.compile('Ödeme listesini oluştur'))
    assert k.is_disabled() and 'banka talimatı henüz bağlı değil' in k.get_attribute('title')
    # Tanımlar
    p.get_by_role('tab', name='Tanımlar').click()
    tb = p.get_by_role('tabpanel', name='Tanımlar')
    assert '60.000' not in tb.inner_text() and tb.get_by_role('button', name=re.compile('^Geçmiş')).first.is_disabled()
    tb.get_by_role('button', name='Ücret değiştir').first.click()
    d = dg(p)
    d.get_by_label('Yeni brüt ücret (aylık, ₺)').fill('72500,50')
    d.get_by_label('Geçerlilik tarihi').fill('2027-01-01')
    d.get_by_label('Değişiklik gerekçesi').fill('Yıllık artış')
    d.get_by_role('button', name='Değişikliği kaydet').click()
    expect(dg(p)).to_have_count(0)
    g = son(a)[2]
    assert (g['islem'], g['brut'], g['tarih'], g['gerekce']) == ('ucret-ekle', 7_250_050, '2027-01-01', 'Yıllık artış') and len(son(a)) == 3
    for x in ('Bordro kalemleri', 'Puantaj kodları', 'Katsayı ve sınırlar', 'Dönem takvimi'):
        dugme(tb, x).click()
        saglam(p, 1440)
    p = t.ac(dolu(), BORDRO, 390, 844)
    saglam(p, 390)
    cek(p, 'bordro-390')


def butce(t):
    a = dolu()
    p = t.ac(a, BUTCE, once=ZEHIR)
    expect(p.locator('main')).to_contain_text('Tutarlar brüt ücret')
    saglam(p, 1440)
    assert not re.search(r'%\s?\d', bol(p, 'Sapma uyarıları').inner_text())
    p.get_by_role('tab', name='Bütçe Planı').click()
    pl = bol(p, 'Bütçe planı')
    pl.get_by_role('combobox', name='Plan yılı').select_option('2026')
    assert 'Bu planda henüz kalem yok.' in pl.inner_text()

    def ekle(ad, tur, yillik):
        dugme(pl, 'Kalem ekle').click()
        d = dg(p)
        d.get_by_label('Kalem adı').fill(ad)
        d.get_by_label('Tür').select_option(tur)
        d.get_by_label('Yıllık tutar (₺)').fill(yillik)
        d.locator('button.bp').click()
        expect(dg(p)).to_have_count(0)
        expect(pl).to_contain_text(ad)
    ekle('Aylık ücretler', 'Ücret', '6000000')
    g = son(a)[2]
    assert (g['islem'], g['yil'], g['version'], g['veri']['yillik'], g['veri']['baz']) == ('kalem-yaz', 2026, None, 6_000_000, 'sabit')
    ekle('Eğitim programı', 'Eğitim', '120000')
    dugme(pl, 'Kişi sayısına göre').click()
    dugme(pl, 'Norm kadroya göre').click()
    dugme(pl, 'Payları kaydet').click()
    p.wait_for_timeout(300)
    assert son(a)[2]['islem'] == 'pay-yaz' and all(abs(sum(x.values()) - 100) <= .05 for x in son(a)[2]['pay'].values()) and len(son(a)) == 3
    dugme(pl, 'Planı onayla').click()
    p.get_by_role('alertdialog').get_by_role('button', name='Onayla').click()
    expect(dugme(pl, 'Bütçe revizyonu iste')).to_be_visible()
    cek(p, 'butce-plan-1440')
    # Revizyon: %10 üstü fark yüksek tutar akışını ister; talep eden kendi talebini ilerletemez
    p.get_by_role('tab', name=re.compile('^Revizyonlar')).click()
    rv = bol(p, 'Bütçe revizyonları')
    dugme(rv, 'Yeni revizyon talebi').click()
    d = dg(p)
    d.get_by_label('Yeni tutar (₺, yıllık)').fill('9000000')
    d.locator('textarea').fill('Yıl ortası ücret artışı bütçeye eklenmeli')
    d.locator('button.bp').click()
    expect(d.get_by_role('alert').first).to_be_visible()
    assert a.bak('butce')['revizyonlar'] == []
    d.get_by_label('Yeni tutar (₺, yıllık)').fill('6300000')
    d.locator('button.bp').click()
    expect(dg(p)).to_have_count(0)
    g = son(a)[2]
    assert (g['islem'], g['eski'], g['yeni'], g['akis']) == ('rev-ekle', 6_000_000, 6_300_000, 0)
    for b in rv.locator('tbody tr').first.get_by_role('button').all():
        assert b.is_enabled() == ('Geri çek' in b.inner_text()), b.inner_text()
        assert b.is_enabled() or b.get_attribute('title')
    cek(p, 'butce-rev-1440')
    # Gerçekleşen yalnız hazırlanan bordrodan gelir; eğitimin kaynağı bağlı değildir
    for _ in range(9):
        if not a._bekleyen(): break
        a.is_('bordro', 'onay', donem='2026-12', subject=a._bekleyen()[0], actor='kisi-2')
    for i in ('kapat', 'aktar', 'hazirla'): a.is_('bordro', i, donem='2026-12', actor='kisi-2')
    ucret = a.bak('butce')['gercek']['2026']['11']['ucret']
    assert ucret == 480_000
    p = t.ac(a, BUTCE)
    g = bol(p, 'Bütçe ve gerçekleşen')
    expect(g).to_contain_text('Aylık ücretler')
    assert 'Gerçekleşen kaynağı bağlı değil' in g.inner_text() and '— gerçekleşen' in g.inner_text(), g.inner_text()
    assert '₺0,48 M gerçekleşen' in g.inner_text() and '−4,0%' in g.inner_text(), g.inner_text()
    with p.expect_download() as inen: p.get_by_role('button', name='Raporu indir').click()
    assert 'Aylık ücretler' in Path(inen.value.path()).read_text(encoding='utf-8-sig')
    cek(p, 'butce-1440')
    p = t.ac(a, BUTCE, 390, 844)
    saglam(p, 390)
    cek(p, 'butce-390')
    for x in ('Bütçe Planı', 'Revizyonlar'):
        p.get_by_role('tab', name=re.compile('^' + x)).click()
        saglam(p, 390)


def durumlar(t):
    for yol, uc in UC.items():
        u = '/admin/para/' + uc
        a = ParaApi()
        for z, bekle in ((503, 'Kayıtlar alınamadı'), ('kes', 'Sunucuya ulaşılamadı')):
            a.zorla = {u: z}
            p = t.ac(a, yol, bekle='#bky-durum [role=alert]')
            assert bekle in p.inner_text('body') and not [x for x in SAHTE if x in p.inner_text('body')]
        a.zorla = {}
        dugme(p, 'Yeniden dene').click()
        p.wait_for_selector('#bky-durum', state='detached')
        a.zorla = {u: 403}
        p = t.ac(a, yol, bekle='#bky-durum [role=alert]')
        assert p.get_by_role('link', name='Yeniden doğrula').get_attribute('href') == '/giris/yeniden-dogrula?next=' + yol.replace('/', '%2F')
        a.zorla = {u: 401}
        p = t.ac(a, yol, bekle='#bky-durum [role=alert]')
        assert p.get_by_role('link', name='Giriş yap').count()
        # Boş kurum: örnek satır değil, boş durum
        for w in (1440, 390):
            p = t.ac(ParaApi(), yol, w)
            saglam(p, w)
            m = p.inner_text('main')
            assert all(x in m for x in BOS[yol]), (yol, w, m)
            if yol in (BORDRO, BUTCE): assert not re.search('₺' + B + r'[1-9]', m), (yol, w)
    # Görev yetkisi yoksa kayıt dönmez; ekran açılır, yazma düğmeleri nedeniyle kapalıdır
    for yol, ad in ((BORC, 'Yeni borç/alacak kaydı'), (HARCAMA, 'Harcamayı gönder'), (BUTCE, 'Bütçe revizyonu iste')):
        a = dolu()
        a.para_yetki = {k: False for k in a.para_yetki}
        p = t.ac(a, yol)
        b = p.get_by_role('button', name=ad, exact=True).first
        assert b.is_disabled() and 'görev yetki' in b.get_attribute('title').lower(), yol
        assert '₺' + B + '12.000' not in p.inner_text('main') and not a.para_gor
    a = dolu()
    a.para_yetki = {k: False for k in a.para_yetki}
    p = t.ac(a, BORDRO)
    assert not bol(p, 'Puantaj tablosu').locator('tbody tr').count() and not a.para_gor and 'Görev Yetkileri' in p.inner_text('main')
    # Şifre anahtarı yoksa da ekran açılır ve nedeni görünür
    a = dolu()
    a.para_kapali = 'Hassas bilgiler kapalı: sunucuda anahtar dosyası yok'
    p = t.ac(a, BORC)
    assert 'anahtar dosyası yok' in p.get_by_role('button', name='Yeni borç/alacak kaydı').get_attribute('title')


def main():
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])
        t = Dizi(b)
        secim = [x for x in sys.argv[1:] if x in globals()]
        for f in (borc, harcama, yavas, bordro, butce, durumlar):
            if not secim or f.__name__ in secim:
                f(t)
        assert not t.hata, t.hata
        b.close()
    print('PASS')


if __name__ == '__main__':
    main()
