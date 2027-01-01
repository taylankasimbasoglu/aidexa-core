"""EXA-121 · İzin Takvimi gerçek veriyle (sentetik yönetici API'si, gerçek CSP).

Boş, 401, 403, sunucu hatası; takvim, talepler, onay, ret, iptal, tamamlama, amir bekleyen, kendi talebi, 409; bakiye kaydı
(gövdeler sunucunun gerçek doğrulayıcısından geçer); İK adına giriş, vekil değiştirme, tür ve kural tanımları; tarayıcı kaydının etkisizliği; zararlı metin; 390 piksel.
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


def o_gunku(t):
    """A-281: eski talepte o günkü unvan ve birim, yeni talepte ve takvimde bugünkü."""
    a = sunucu()
    k = next(x for x in a.kisiler if x['subject'] == 'kisi-6')
    k['past'] = [dict(until=(today() - timedelta(days=1)).isoformat(), title='Eski Unvan', unit='İnsan Kaynakları Müdürlüğü', unitId=a.b('IKM')['id'])]
    a.talep('kisi-6', 'annual', 15, 2)
    p = t.ac(a, YOL)
    sekme(p, 'İzin Talepleri')
    l = [x for x in p.locator('main tbody tr').all_inner_texts() if k['last_name'] in x and 'İncele' in x]
    assert len(l) == 2 and sum('Eski Unvan' in x and 'İnsan Kaynakları Müdürlüğü' in x for x in l) == 1 and sum(k['unvan'][0] in x for x in l) == 1, l
    # Tarih biçimleri: gün, zaman damgası (İstanbul günü), "gg.aa.yyyy saat"; geçerlilik gününde yeni bilgi
    dun = today() - timedelta(days=1)
    once = dun - timedelta(days=1)
    s = p.evaluate("(l) => l.map((g) => (window.BKY_GERCEK.oGun('kisi-6', g) || {}).unvan || null)", [once.isoformat(), dun.isoformat(), once.isoformat() + 'T20:30:00Z', once.isoformat() + 'T21:30:00Z', once.strftime('%d.%m.%Y') + ' 10:00', '', None])
    assert s == ['Eski Unvan', None, 'Eski Unvan', None, 'Eski Unvan', None, None], s
    temiz(p)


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
    assert p.get_by_role('button', name='İzin girişi').is_enabled() and 'sunucuya kaydedilmiyor' not in m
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
    assert p.evaluate('Object.keys(localStorage).filter(k => !k.startsWith("aidexa-zil-")).length') == 6 and 'Kobayashi' not in p.evaluate('JSON.stringify(localStorage)') and p.evaluate('sessionStorage.length') == 0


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
    assert p.evaluate('Object.keys(localStorage).filter(k => !k.startsWith("aidexa-zil-")).length + sessionStorage.length') == 0
    temiz(p)


def yaz_(p, etiket, deger, kok='main'):
    k = p.locator(kok).get_by_label(etiket, exact=True)
    k.fill(deger)
    k.dispatch_event('change')


def giris(t):
    a = sunucu()
    a.izin_turleri[1]['document_name'] = 'Evlilik belgesi'
    p = t.ac(a, YOL + '#izinver=kisi-1')
    form, kaydet = p.locator('main .card', has=p.locator('#fk')), p.locator('main .card', has=p.locator('#fk')).get_by_role('button', name='Kaydet')
    # Çalışan Karnesi'nden gelen adres formu o kişiyle açar.
    form.wait_for()
    assert form.get_by_label('Personel').input_value() == 'kisi-1' and 'yıllık izin bakiyesi 15 gün' in form.inner_text()
    # Çakışma ve yetersiz bakiye sunucuya gitmeden söylenir.
    yaz_(p, 'Başlangıç', (today() + timedelta(days=5)).isoformat())
    kaydet.click()
    form.get_by_role('alert').filter(has_text='çakışıyor').wait_for()
    yaz_(p, 'Başlangıç', (today() + timedelta(days=40)).isoformat())
    yaz_(p, 'Süre (iş günü)', '16')
    kaydet.click()
    form.get_by_role('alert').filter(has_text='bakiyesi yetersiz').wait_for()
    # Kanuni sabit süre kilitlidir; belge zorunluluğu tanımdan gelir.
    form.get_by_label('İzin türü').select_option('marriage')
    assert form.get_by_label('Süre (takvim günü)').is_disabled() and form.get_by_label('Süre (takvim günü)').input_value() == '3'
    kaydet.click()
    form.get_by_role('alert').filter(has_text='belge zorunlu').wait_for()
    assert not a.yazmalar
    cek(p, '10-izin-girisi')
    form.get_by_label('Belge: Evlilik belgesi (zorunlu)').fill('EB-1')
    form.get_by_label('Belge: Evlilik belgesi (zorunlu)').dispatch_event('change')
    kaydet.click()
    mesaj(p, 'kaydedildi · onay bekliyor')
    y, yol, g = a.yazmalar[-1]
    bas = today() + timedelta(days=40)
    assert y == 'PUT' and yol.startswith('/admin/leave-requests/kisi-1/') and not form.count(), a.yazmalar[-1]
    assert g == {'version': a.kisiler[1]['version'], 'kind': 'marriage', 'start': bas.isoformat(), 'end': (bas + timedelta(days=2)).isoformat(), 'days': '3', 'returnDate': g['returnDate'], 'document': 'EB-1'} and g['returnDate'] > g['end']
    m = p.inner_text('main')
    assert 'İK girdi' in m and 'Giren: Aiko Tanaka' in m and 'Evlilik belgesi: EB-1' in m
    # İş günü sayımı hafta sonunu atlar; sunucunun reddi formda kalır.
    p.get_by_role('button', name='İzin girişi').click()
    form.get_by_label('İzin türü').select_option('unpaid')
    pzt = today() + timedelta(days=60)
    while pzt.weekday() != 3:
        pzt += timedelta(days=1)
    yaz_(p, 'Başlangıç', pzt.isoformat())
    yaz_(p, 'Süre (iş günü)', '3')
    a.kisiler[1]['version'] += 1
    kaydet.click()
    form.get_by_role('alert').filter(has_text='Liste yenilendi').wait_for()
    kaydet.click()
    mesaj(p, 'kaydedildi · onay bekliyor')
    assert a.yazmalar[-1][2]['end'] >= (pzt + timedelta(days=4)).isoformat() and float(a.yazmalar[-1][2]['days']) >= 3
    temiz(p)


def vekil(t):
    a = sunucu()
    p = t.ac(a, YOL)
    assert 'Aiko Tanaka' in p.inner_text('aside[aria-label="Seçili izin talebi"]')
    p.get_by_role('button', name='Vekil değiştir').click()
    p.wait_for_selector('.vko')
    assert 'Adaylar (kurala uygun)' in p.inner_text('main') and not p.locator('.vko', has_text='Ren Kobayashi').count()
    p.get_by_label('Vekil ara').fill('sora')
    cek(p, '11-vekil')
    a.talepler[0]['version'] = 4
    p.locator('.vko', has_text='Sora Mori').click()
    mesaj(p, 'Liste yenilendi', 'alert')
    p.get_by_label('Vekil ara').fill('sora')
    p.locator('.vko', has_text='Sora Mori').click()
    mesaj(p, 'Vekil değiştirildi: Sora Mori')
    assert a.yazmalar[-1] == ('PATCH', '/admin/leave-requests/kisi-1/' + a.talepler[0]['id'] + '/deputy', {'version': 4, 'deputy': 'kisi-4'}) and 'İK ataması' in p.inner_text('main')
    # Sonuçlanmış talepte vekil değiştirilemez.
    p.evaluate("location.hash='izin=%s'" % a.talepler[6]['id'])
    p.wait_for_selector('text=Talep eden vekil seçmedi')
    assert not p.get_by_role('button', name='Vekil ekle').count()
    temiz(p)


def tanimlar(t):
    a = sunucu()
    p = t.ac(a, YOL)
    p.get_by_role('tab', name='İzin Türleri ve Kurallar', exact=True).click()
    kart = lambda ad: p.locator('main .card', has=p.locator('b', has_text=ad)).filter(has=p.get_by_role('button', name='Düzenle'))  # noqa: E731
    m = p.inner_text('main')
    assert 'en çok 30 gün geriye' in m and not kart('Yıllık izin').get_by_role('button', name='Sil').count() and not kart('Yıllık izin').get_by_role('button', name='Pasife al').count()
    assert kart('Ücretsiz izin').get_by_role('button', name='Sil').is_disabled()
    assert p.locator('#tfu').inner_text().split('\n') == ['Ücretli', 'Ücretsiz', 'SGK ödeneği']
    cek(p, '7-turler')
    # Ekleme
    yan = p.locator('main aside')
    yan.get_by_role('button', name='Kaydet').click()
    yan.get_by_role('alert').filter(has_text='adını yazın').wait_for()
    yaz_(p, 'Adı', 'Taşınma <b>izni</b>')
    yaz_(p, 'Açıklama', 'Taşınma nedeniyle')
    yaz_(p, 'Süre (gün / hafta)', '2')
    yaz_(p, 'Asgari bildirim (gün önce)', '3')
    yan.get_by_role('switch', name='Belge zorunlu mu').click()
    yaz_(p, 'Belgenin adı', 'Taşınma belgesi')
    yan.get_by_role('button', name='Kaydet').click()
    yan.get_by_role('status').filter(has_text='listeye eklendi').wait_for()
    assert a.yazmalar[-1][2] == {'version': None, 'name': 'Taşınma <b>izni</b>', 'hint': 'Taşınma nedeniyle', 'duration': 'workday', 'days': 2, 'pay': 'paid', 'noticeDays': 3, 'maxRun': 0, 'approval': 'manager_hr', 'document': 'Taşınma belgesi'}
    k = kart('Taşınma')
    assert 'En çok 2 iş günü' in k.inner_text() and '3 gün önceden' in k.inner_text() and 'İster: Taşınma belgesi' in k.inner_text()
    # Sıralama, pasife alma, aktifleştirme, silme
    k.get_by_role('button', name='yukarı taşı').click()
    mesaj(p, 'sırası değişti (4. sıra)')
    assert [x['code'] for x in a.izin_turleri][-1] == 'sick'
    k.get_by_role('button', name='Pasife al').click()
    p.get_by_role('alertdialog').get_by_role('button', name='Pasife al').click()
    mesaj(p, 'pasife alındı')
    assert 'Pasif' in k.inner_text()
    p.get_by_role('button', name='İzin girişi').click()
    assert 'Taşınma' not in p.locator('#ft').inner_text()
    p.get_by_role('button', name='İzin girişi').click()
    k.get_by_role('button', name='Aktifleştir').click()
    mesaj(p, 'yeniden aktif')
    k.get_by_role('button', name='Sil').click()
    p.get_by_role('alertdialog').get_by_role('button', name='Sil').click()
    mesaj(p, 'silindi')
    assert len(a.izin_turleri) == 4 and a.yazmalar[-1][0] == 'DELETE'
    # Kanuni tür: ad, süre ve ücret kilitli; başka oturumun değişikliği ezilmez.
    kart('Evlilik izni').get_by_role('button', name='Düzenle').click()
    assert all(yan.locator('#' + x).is_disabled() for x in ('tfa', 'tft', 'tfg', 'tfu')) and yan.locator('#tfm').is_enabled()
    cek(p, '12-kanuni-tur')
    a.izin_turleri[1]['version'] = 9
    yan.get_by_role('button', name='Güncelle').click()
    yan.get_by_role('alert').filter(has_text='türü yeniden açın').wait_for()
    kart('Evlilik izni').get_by_role('button', name='Düzenle').click()
    yan.get_by_label('Onay akışı').select_option('hr')
    yan.get_by_role('button', name='Güncelle').click()
    yan.get_by_role('status').filter(has_text='Güncellendi').wait_for()
    assert a.izin_turleri[1]['approval'] == 'hr' and 'personel → İK' in kart('Evlilik izni').inner_text()
    # Kıdem hakkı ve devir
    p.locator('main button.sub', has_text='Kıdem').click()
    yaz_(p, '5–15 yıl kurum ek hakkı', '31')
    p.get_by_role('button', name='Kaydet', exact=True).first.click()
    mesaj(p, '0–30 arasında', 'alert')
    yaz_(p, '5–15 yıl kurum ek hakkı', '2')
    p.get_by_role('button', name='Kaydet', exact=True).first.click()
    mesaj(p, 'önerisi yeni tanımla')
    assert a.izin_ayar['tenure'] == {'data': {'b1': 0, 'b2': 2, 'b3': 0}, 'version': 1} and 'kurum ek hakkı 2 gün. Yıllık hak: 22 gün' in p.inner_text('main')
    p.get_by_role('switch', name='Devir uygulansın mı').click()
    yaz_(p, 'Azami devir (gün)', '7')
    a.izin_ayar['carry'] = {'data': {'on': True, 'when': 'anniversary', 'max': 3}, 'version': 1}
    p.get_by_role('button', name='Kaydet', exact=True).last.click()
    mesaj(p, 'Liste yenilendi', 'alert')
    assert p.get_by_label('Azami devir (gün)').input_value() == '3'
    yaz_(p, 'Azami devir (gün)', '7')
    p.get_by_role('button', name='Kaydet', exact=True).last.click()
    mesaj(p, 'yeni kurala göre')
    assert a.izin_ayar['carry'] == {'data': {'on': True, 'when': 'anniversary', 'max': 7}, 'version': 2} and 'yıldönümü · azami 7 gün' in p.inner_text('main')
    cek(p, '13-kidem-devir')
    # Birim eşiği: varsayılan, birime özel, uyarı
    p.locator('main button.sub', has_text='Birim eşi').click()
    assert 'varsayılan tanımlı değil' in p.inner_text('main')
    yaz_(p, 'Varsayılan eşik (kişi)', '1')
    p.get_by_role('button', name='Varsayılanı kaydet').click()
    mesaj(p, 'Varsayılan eşik 1 kişi')
    ozel = p.get_by_label('birime özel eşik').first
    ozel.fill('99')
    ozel.dispatch_event('change')
    mesaj(p, 'kişi sayısı', 'alert')
    ozel.fill('1')
    ozel.dispatch_event('change')
    mesaj(p, 'eşik 1 kişi olarak kaydedildi; takvim')
    cek(p, '14-birim-esigi')
    p.get_by_role('button', name='Varsayılana dön').first.click()
    mesaj(p, 'varsayılan uygulanır')
    assert list(a.izin_ayar) == ['tenure', 'carry', 'threshold']
    p.get_by_role('tab', name='Takvim', exact=True).click()
    assert 'Birim eşiği' in p.inner_text('aside[aria-label="Seçili izin talebi"]')
    cek(p, '15-esik-takvim')
    temiz(p)
    assert not any('RED' in x for x in a.yazmalar)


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
        o_gunku(t)
        kararlar(t)
        bakiyeler(t)
        giris(t)
        vekil(t)
        tanimlar(t)
        takvim(t)
        b.close()
        assert not t.hata, t.hata
    print('PASS')


if __name__ == '__main__':
    main()
