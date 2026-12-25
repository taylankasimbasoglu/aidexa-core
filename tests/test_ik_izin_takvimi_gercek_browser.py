"""EXA-121 · İzin Takvimi gerçek veriyle (sentetik yönetici API'si, gerçek CSP).

Boş, 401, 403, sunucu hatası; takvim, talepler, onay, ret, iptal, tamamlama, amir bekleyen, kendi talebi, 409; bakiye kaydı
(gövdeler sunucunun gerçek doğrulayıcısından geçer); kapalı bölümler; tarayıcı kaydının etkisizliği; zararlı metin; 390 piksel.
"""
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import ik_gercek_fixture as gf  # noqa: E402
import insan_kaynaklari_fixture as fx  # noqa: E402
from aidexa_people.domain import today  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
from test_ik_organizasyon_gercek_browser import Dizi  # noqa: E402

YOL = '/insan-kaynaklari/izin-takvimi'
GORSEL = sys.argv[sys.argv.index('--gorsel') + 1] if __name__ == '__main__' and '--gorsel' in sys.argv else None
YASAK = ('Sakura', 'Kazuki', 'Prototip', 'Örnek veri', '(örnek)', 'undefined', 'NaN', '[object', '{{', 'null', '16 Aralık 2026 tarihine')
ESKI = """for (const k of ['izin-v1','izin-takvimi-v1','izin-vekalet-v1','organizasyon-v1','personel-v1','talepler-v1'])
localStorage.setItem('aidexa-prototip-'+k, JSON.stringify({v:1,izin:[{id:'L9',name:'Sahte Tarayıcı Kişisi',tur:'ya',s:'2026-12-21',e:'2026-12-24'}],vek:[]}));"""


def cek(p, ad):
    if GORSEL:
        p.wait_for_timeout(150)
        p.screenshot(path='%s/%s.png' % (GORSEL, ad), full_page=True)


def temiz(p):
    m = p.inner_text('body')
    for x in YASAK:
        assert x not in m, x
    assert p.evaluate('window.__xss') is None and not p.locator('.bky-ornek-veri').count()


def sekme(p, ad):
    p.get_by_role('tab', name=ad).first.click()


def mesaj(p, metin, rol='status'):
    p.wait_for_selector('main [role=%s]:has-text("%s")' % (rol, metin))


def sunucu():
    a = gf.Api(gf.KISILER)
    a.bakiye['kisi-1'] = dict(carry=4, earned=14, used=3, pending=0, as_of=today() - timedelta(days=5), reference='İK-2026-01')
    a.b('IKM')['yon'] = 'kisi-0'
    a.talep('kisi-1', 'annual', 5, 5, amir='approved', manager='kisi-0', manager_note='<i>Uygundur</i>', deputy='kisi-0')
    a.talep('kisi-3', 'marriage', 6, 3, amir='pending', manager='kisi-2')
    a.talep('kisi-0', 'unpaid', 7, 2)
    a.talep('kisi-4', 'annual', 8, 3)
    a.talep('kisi-6', 'sick', -4, 3, st='approved', charged=3)
    a.talep('kisi-5', 'unpaid', 9, 2, st='approved', charged=2)
    a.talep('kisi-2', 'unpaid', -20, 1, st='rejected')
    return a


def durumlar(t):
    a = sunucu()
    for zorla, metin, href in (({'/admin/leave-requests': 503}, 'Kayıtlar alınamadı', None), ({'/admin/leave-overview': 'kes'}, 'Sunucuya ulaşılamadı', None),
                               ({'/admin/context': 401}, '', '/giris'), ({'/admin/leave-overview': 403}, '', '/giris/yeniden-dogrula?next=' + YOL.replace('/', '%2F'))):
        a.zorla = zorla
        p = t.ac(a, YOL, bekle='#bky-durum [role=alert]')
        assert metin in p.inner_text('#bky-durum') and 'Ren Kobayashi' not in p.inner_text('body')
        assert href is None or p.locator('#bky-durum a[href="%s"]' % href).count(), zorla
        temiz(p)
    a.zorla = {}
    # Canlıdaki bugünkü durum: birimler var, personel ve talep yok.
    p = t.ac(gf.Api(), YOL)
    assert 'Henüz aktif personel kaydı yok' in p.inner_text('main') and 'Seçili izin yok' in p.inner_text('main')
    cek(p, '1-bos')
    sekme(p, 'İzin Talepleri')
    assert 'Henüz izin talebi yok' in p.inner_text('main')
    sekme(p, 'İzin Bakiyeleri')
    assert 'Henüz aktif personel kaydı yok' in p.inner_text('main')
    sekme(p, 'İzin Türleri')
    assert 'Yıllık izin' in p.inner_text('main')
    temiz(p)


def kararlar(t):
    a = sunucu()
    p = t.ac(a, YOL, once=ESKI)
    m = p.inner_text('main')
    for x in ('Ren Kobayashi', 'Amir onayladı', '<i>Uygundur</i>', 'Bakiye yeterli', '10 gün kalır', 'Aiko Tanaka'):
        assert x in m, x
    assert 'Sahte Tarayıcı' not in p.inner_text('body')
    temiz(p)
    assert p.get_by_role('button', name='İzin girişi').is_disabled()
    cek(p, '2-takvim')
    onayla, reddet = p.get_by_role('button', name='Onayla', exact=True), p.get_by_role('button', name='Reddet', exact=True)
    # Geçersiz gün sunucuya gönderilmez; geçerli gün İK'nın yazdığı değerle gider.
    p.get_by_label('Onaylanan gün').fill('0')
    onayla.click()
    mesaj(p, 'Onaylanan gün sayısını girin', 'alert')
    assert not a.yazmalar
    p.get_by_label('Onaylanan gün').fill('4')
    onayla.click()
    mesaj(p, 'talep onaylandı')
    r = a.talepler[0]
    assert a.yazmalar[-1] == ('PATCH', '/admin/leave-requests/kisi-1/' + r['id'], {'version': 1, 'action': 'approve', 'charged': '4'}), a.yazmalar[-1]
    assert r['status'] == 'approved' and '4 gün onaylandı' in p.inner_text('main')
    # Bitmemiş izin tamamlanamaz; iptal onay penceresinden geçer.
    assert p.get_by_role('button', name='Tamamla', exact=True).is_disabled()
    p.get_by_role('button', name='İzni iptal et').click()
    p.get_by_role('alertdialog').get_by_role('button', name='Vazgeç').click()
    assert len(a.yazmalar) == 1
    p.get_by_role('button', name='İzni iptal et').click()
    p.get_by_role('alertdialog').get_by_role('button', name='İzni iptal et').click()
    mesaj(p, 'onaylı izin iptal edildi')
    assert a.yazmalar[-1][2] == {'version': 2, 'action': 'cancel'} and 'Bu talep sonuçlandı: İptal edildi' in p.inner_text('main')

    def sec(ad):
        sekme(p, 'İzin Talepleri')
        p.locator('tbody tr', has_text=ad).first.get_by_role('button').first.click()
        p.wait_for_selector('aside:has-text("%s")' % ad)

    # Listede izin türü, amir adı ve amir adımı görünür (amiri olmayan talep dahil).
    sekme(p, 'İzin Talepleri')
    satir = lambda ad: p.locator('tbody tr', has_text=ad).first.inner_text()  # noqa: E731
    assert all(x in satir('Yui Nakamura') for x in ('Evlilik izni', 'Haruto Sato', 'Bekliyor')) and 'Amiri yok' in satir('Aiko Tanaka') and 'Onayladı' in satir('Ren Kobayashi')
    # Amir onayı bekleyen: onay kapalı ve nedeni görünür, ret açık.
    sec('Yui Nakamura')
    assert onayla.is_disabled() and 'İK onayı, amir onayladıktan sonra açılır' in p.inner_text('main')
    cek(p, '3-amir-bekliyor')
    reddet.click()
    p.get_by_role('alertdialog').get_by_role('button', name='Reddet').click()
    mesaj(p, 'talep reddedildi')
    assert a.yazmalar[-1][2] == {'version': 1, 'action': 'reject'} and a.talepler[1]['status'] == 'rejected'
    # Kendi talebi: sunucunun 403 metni görünür, kayıt değişmez.
    sec('Aiko Tanaka')
    assert 'Bu sizin talebiniz' in p.inner_text('main')
    yol = '/admin/leave-requests/kisi-0/' + a.talepler[2]['id']
    a.zorla[('PATCH', yol)] = (403, 'Kendi kaydınızı buradan değiştiremezsiniz')
    onayla.click()
    mesaj(p, 'Kendi kaydınızı buradan değiştiremezsiniz', 'alert')
    a.zorla.clear()
    # Doğrulanmış bakiyesi olmayan yıllık izin uyarılır; başka oturum değiştirmişse 409.
    sec('Sora Mori')
    assert 'Doğrulanmış bakiye yok' in p.inner_text('main')
    a.talepler[3]['version'] = 7
    onayla.click()
    mesaj(p, 'Kayıt değişti. Güncel bilgiyi yeniden alın. Liste yenilendi', 'alert')
    assert a.talepler[3]['status'] == 'pending' and not p.locator('main [role=status]:has-text("onaylandı")').count()
    # Yanıt kesilirse başarı denmez.
    a.zorla[('PATCH', '/admin/leave-requests/kisi-4/' + a.talepler[3]['id'])] = 'kes'
    onayla.click()
    mesaj(p, 'bilinmiyor', 'alert')
    a.zorla.clear()
    # Biten onaylı izin tamamlanır; zararlı ad metin olarak kalır.
    sec('<img src=x')
    p.get_by_role('button', name='Tamamla', exact=True).click()
    p.get_by_role('alertdialog').get_by_role('button', name='Tamamla').click()
    mesaj(p, 'tamamlandı olarak işlendi')
    assert a.yazmalar[-1][2] == {'version': 1, 'action': 'complete'}
    sekme(p, 'İzin Talepleri')
    assert p.locator('main table').first.locator('tbody tr').count() == 7 and 'Reddedildi' in p.inner_text('main')
    cek(p, '4-talepler')
    temiz(p)
    assert not any('RED' in x for x in a.yazmalar)
    # Tarayıcıdaki eski deneme kayıtları okunmaz, silinmez, değiştirilmez.
    assert p.evaluate('localStorage.length') == 6 and 'Kobayashi' not in p.evaluate('JSON.stringify(localStorage)') and p.evaluate('sessionStorage.length') == 0


def bakiyeler(t):
    a = sunucu()
    p = t.ac(a, YOL)
    sekme(p, 'İzin Bakiyeleri')
    satir = p.locator('tbody tr', has_text='Ren Kobayashi').first
    assert '15' in satir.inner_text() and p.locator('tbody tr', has_text='Girilmedi').count() == 6
    cek(p, '5-bakiyeler')
    p.get_by_label('Bakiyelerde ara').fill('sora')
    assert p.locator('main table').first.locator('tbody tr').count() == 1
    p.get_by_role('button', name='Bakiye gir', exact=True).click()
    kaydet = p.locator('aside').get_by_role('button', name='Kaydet')
    kaydet.click()
    p.wait_for_selector('aside [role=alert]:has-text("Devreden gününü girin")')
    assert not a.yazmalar
    for k, v in (('Devreden (gün)', '2'), ('Hak edilen (gün)', '14'), ('Kullanılan (gün)', '1.5'), ('Harici bekleyen / ayrılan', '0'), ('Doğrulama tarihi', today().isoformat()), ('İK kayıt referansı', 'İK-7')):
        p.get_by_label(k).fill(v)
    p.get_by_label('Doğrulama tarihi').dispatch_event('change')
    assert 'Kaydedilirse kullanılabilir bakiye: 14,5 gün' in p.inner_text('main aside')
    cek(p, '6-bakiye-girisi')
    # Başka oturum kaydetmiş: 409, form değerleriyle açık kalır.
    kisi = next(x for x in a.kisiler if x['subject'] == 'kisi-4')
    kisi['version'] = 5
    kaydet.click()
    p.wait_for_selector('aside [role=alert]:has-text("Kayıt değişti")')
    assert 'kisi-4' not in a.bakiye and p.get_by_label('İK kayıt referansı').input_value() == 'İK-7'
    p.get_by_label('Personel', exact=True).select_option('')
    p.get_by_label('Personel', exact=True).select_option('kisi-4')
    for k, v in (('Devreden (gün)', '2'), ('Hak edilen (gün)', '14'), ('Kullanılan (gün)', '1.5'), ('Harici bekleyen / ayrılan', '0'), ('Doğrulama tarihi', today().isoformat()), ('İK kayıt referansı', 'İK-7')):
        p.get_by_label(k).fill(v)
    p.get_by_label('Doğrulama tarihi').dispatch_event('change')
    kaydet.click()
    mesaj(p, 'izin bakiyesi sunucuya kaydedildi')
    assert a.yazmalar[-1] == ('PUT', '/admin/leave/kisi-4', {'version': 5, 'carry': '2', 'earned': '14', 'used': '1.5', 'pending': '0', 'asOf': today().isoformat(), 'reference': 'İK-7'}), a.yazmalar[-1]
    assert not any('RED' in x for x in a.yazmalar) and 'Sora Mori' in p.inner_text('main table')
    assert p.evaluate('localStorage.length+sessionStorage.length') == 0
    # Kapalı bölümler açıkça söylenir; tür bilgisi sunucudandır.
    p.get_by_role('tab', name='İzin Türleri ve Kurallar', exact=True).click()
    p.get_by_role('button', name='İzin türleri', exact=True).click()
    assert p.get_by_role('button', name='Yeni tür ekle').is_disabled() and 'En çok 30 gün geriye' in p.inner_text('main')
    cek(p, '7-turler')
    for ad in ('Kıdem', 'Birim eşi'):
        p.locator('main button.sub', has_text=ad).click()
        assert 'Henüz sunucuya kaydedilmiyor' in p.inner_text('main')
    temiz(p)


def takvim(t):
    a = sunucu()
    a.talep_toplam = 1012
    y = today().year
    a.talep('kisi-5', 'unpaid', date(y, 4, 22), 3, st='completed', charged=3)
    p = t.ac(a, YOL)
    assert '1004 eski talep' in p.inner_text('main')
    p.evaluate("location.hash='izin=%s'" % a.talepler[-1]['id'])
    p.wait_for_selector('text=Nisan %d' % y)
    m = p.inner_text('main')
    assert '23 Nisan Ulusal Egemenlik' in m and 'Mei Kimura' in m and 'Bu talep sonuçlandı: Tamamlandı' in m
    with p.expect_download() as d:
        p.get_by_role('button', name='izin raporu').click()
    metin = Path(d.value.path()).read_text(encoding='utf-8-sig')
    assert 'Mei Kimura' in metin and len(metin.splitlines()) == 2 and d.value.suggested_filename == 'izin-raporu_%d-04.csv' % y
    p.get_by_label('Şehir').select_option(index=1)
    temiz(p)
    for w, ad in ((390, '8-390'), (1024, '9-1024')):
        p = t.ac(a, YOL, w, 844)
        for s in ('Takvim', 'İzin Talepleri', 'İzin Bakiyeleri', 'İzin Türleri'):
            sekme(p, s)
            p.wait_for_timeout(80)
            g = p.evaluate('document.documentElement.scrollWidth')
            assert g <= w, (w, s, g)
            cek(p, ad + '-' + s.split()[-1])


def main():
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])
        t = Dizi(b)
        durumlar(t)
        kararlar(t)
        bakiyeler(t)
        takvim(t)
        b.close()
        assert not t.hata, t.hata
    print('PASS')


if __name__ == '__main__':
    main()
