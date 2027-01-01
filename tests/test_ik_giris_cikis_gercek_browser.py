"""EXA-121 · Giriş-Çıkış gerçek veriyle (sentetik sunucu, gerçek CSP).

Günlük liste, süzme, eksik çıkış, haftalık çizelge, elle kayıt ve geri alma, düzeltme ve fazla mesai akışı, 409, 401/403/503,
boş durum, kapalı cihaz, destekleyici belge, tarayıcı deposu, zararlı metin ve 390 piksel.
"""
import re
import sys
from datetime import date
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import hassas_ornek as O  # noqa: E402
import insan_kaynaklari_fixture as fx  # noqa: E402
from ik_giris_cikis_fixture import SAAT, GirisCikisApi  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
from test_ik_organizasyon_gercek_browser import ESKI, ORNEK, Dizi  # noqa: E402

YOL = '/insan-kaynaklari/giris-cikis'
KAPALI = 'Kart cihazı bağlı değil'
GORSEL = sys.argv[2] if __name__ == '__main__' and '--gorsel' in sys.argv else ''
ZEHIR = ESKI + SAAT + "localStorage.setItem('aidexa-prototip-giriscikis-v1', JSON.stringify({log:[{who:'Sahte',op:'Sahte kayıt',name:'',when:''}]}));"


def cek(p, ad, tam=True):
    if GORSEL:
        p.wait_for_timeout(200)
        p.screenshot(path='%s/%s.png' % (GORSEL, ad), full_page=tam)


def al(k, etiket):
    """Etiketi bu metinle başlayan alan (seçim kutusunun etiketi seçenek adlarını da içerir)."""
    return k.locator('label.fld', has_text=re.compile(r'^\s*' + re.escape(etiket))).locator('input,select,textarea')


def bol(p, ad):
    return p.locator('section[aria-label="%s"]' % ad)


def bildirim(p, metin):
    p.wait_for_selector('[role=status]:has-text("%s")' % metin)


def dolu():
    a = GirisCikisApi()
    a.b('IKM')['city'] = 'istanbul'
    b, d = date(2026, 12, 16), date(2026, 12, 15)
    a.gun('kisi-0', b, '08:52').gun('kisi-2', b, '09:34').gun('kisi-3', b, '08:47', '13:05')
    a.gun('kisi-0', d, '09:00', '20:05').gun('kisi-3', d, '08:58').gun('kisi-5', d, '09:00', '18:00')
    a.gun('kisi-0', date(2026, 12, 14), '08:55', '18:02', source='correction').gun('kisi-0', date(2026, 11, 25), '09:00', '18:30')
    a.gc_izin = [('kisi-5', b, date(2026, 12, 18), 'annual'), ('kisi-6', b, b, 'sick')]
    return a


def liste(t):
    a = dolu()
    p = t.ac(a, YOL, once=ZEHIR)
    m = p.inner_text('body')
    assert not [x for x in ORNEK + ('Sahte', 'tarayıcı', 'Mei Ota') if x in m], [x for x in ORNEK + ('Sahte', 'tarayıcı', 'Mei Ota') if x in m]
    assert not p.locator('.bky-ornek-veri').count() and not p.evaluate('window.__xss') and '<img src=x' in m
    assert 'Bugün: 16 Aralık 2026, Çarşamba' in m and 'Ren Kobayashi' in p.inner_text('header') and 'Listede 8 çalışan' in m
    assert [x.split('\n')[1] for x in p.locator('.kp').all_inner_texts()] == ['2', '1', '1', '5', '—'], p.locator('.kp').all_inner_texts()
    assert 'Yui Nakamura için 15 Aralık çıkış kaydı yok.' in m and 'Şu an 14:20' in m
    g = bol(p, 'Bugünkü giriş-çıkış')
    satir = lambda ad: g.locator('tbody tr', has_text=ad).inner_text()  # noqa: E731
    assert 'Geç kaldı +34 dk' in satir('Haruto Sato') and 'İçeride' in satir('Aiko Tanaka') and 'Erken çıktı' in satir('Yui Nakamura') and 'İzinde' in satir('Mei Kimura') and 'Raporlu' in satir('Hina Abe') and 'Kayıt yok' in satir('Sora Mori')
    cek(p, '20-giris-cikis')
    g.get_by_role('button', name=re.compile('Geç kalan')).click()
    assert g.locator('tbody tr').count() == 1
    g.get_by_role('button', name=re.compile('Tümü')).click()
    g.get_by_label('Lokasyon filtresi').select_option(label='Ankara')
    assert g.locator('tbody tr').count() == 1 and 'Mei Kimura' in g.inner_text()
    # Kapalı kısım: cihaz
    c = bol(p, 'PDKS eşleşmesi')
    assert c.get_by_role('button', name='Şimdi eşleştir').is_disabled() and KAPALI in c.inner_text() and 'Kapalı' in c.inner_text()
    assert p.get_by_role('button', name=re.compile('Kanıt ekle')).is_enabled()
    # Haftalık çizelge: bu hafta, geçen hafta, daha eski hafta sunucudan
    h = bol(p, 'Haftalık çizelge')
    h.get_by_label('Personel seç').select_option('kisi-0')
    m = h.inner_text()
    assert '14–20 Aralık 2026' in m and '9 sa 07 dk' not in m and '8 sa 07 dk' in m and 'düzeltildi' in m and '10 sa 05 dk' in m and 'devam ediyor' in m and 'Hafta sonu' in m
    n = a.sayac
    h.get_by_role('button', name='Önceki hafta').click()
    assert '7–13 Aralık 2026' in h.inner_text() and a.sayac == n
    for _ in range(2):
        h.get_by_role('button', name='Önceki hafta').click()
    h.locator('text=18:30').wait_for()
    assert '23–29 Kasım 2026' in h.inner_text() and a.sayac == n + 2
    assert p.evaluate('localStorage.length') >= 1 and not a.yazmalar  # eski kayda dokunulmaz, okunmaz
    p = t.ac(a, YOL, w=390, h=844, once=SAAT)
    assert p.evaluate('Object.keys(localStorage).filter(k => !k.startsWith("aidexa-zil-")).length + sessionStorage.length') == 0 and p.evaluate('document.documentElement.scrollWidth') <= 390
    cek(p, '21-giris-cikis-390')


def elle(t):
    a = dolu()
    p = t.ac(a, YOL, once=SAAT)
    p.get_by_role('button', name='Elle kayıt', exact=True).click()
    d = p.get_by_role('dialog')
    d.get_by_role('button', name='Kaydı ekle').click()
    assert all(x in d.inner_text() for x in ('Personel seçin.', 'en az biri girilmeli', 'Gerekçe zorunlu')) and not a.yazmalar
    al(d, 'Personel').select_option('kisi-6')
    al(d, 'Giriş saati').fill('15:00')
    assert 'raporlu görünüyor' in d.inner_text() and 'şu andan (14:20) sonra olamaz' in d.inner_text()
    al(d, 'Personel').select_option('kisi-2')
    al(d, 'Giriş saati').fill('08:50')
    al(d, 'Gerekçe').fill('Kapı cihazı okumadı, yönetici doğruladı.')
    assert '09:34 / —' in d.inner_text() and 'Ren Kobayashi' in d.inner_text() and 'Mevcut kaydın yerine geçmesini onaylayın.' in d.inner_text()
    d.locator('input[type=checkbox]').check()
    cek(p, '22-elle-kayit', False)
    d.get_by_role('button', name='Kaydı ekle').click()
    bildirim(p, 'Haruto Sato için listedeki kayıt güncellendi')
    y = a.yazmalar[-1][2]
    assert y == dict(subject='kisi-2', day='2026-12-16', out=None, night=False, reason='Kapı cihazı okumadı, yönetici doğruladı.', version=1, **{'in': '08:50'}), y
    e = bol(p, 'Elle kayıtlar')
    assert '09:34 / —' in e.inner_text() and 'Giriş 08:50' in e.inner_text() and 'Elle kayıt eklendi' in bol(p, 'Son değişiklikler').inner_text()
    e.get_by_role('button', name='Geri al').click()
    p.get_by_role('alertdialog').get_by_role('button', name='Geri al').click()
    bildirim(p, 'önceki değer geri yüklendi')
    assert a.gunler['kisi-2', date(2026, 12, 16)]['in'].isoformat() == '09:34:00' and 'Geri alındı' in e.inner_text()
    # Kendi kaydı ve başkasının araya giren değişikliği: form açık kalır, neden yazar
    p.get_by_role('button', name='Elle kayıt', exact=True).click()
    al(d, 'Personel').select_option('kisi-1')
    al(d, 'Giriş saati').fill('09:00')
    al(d, 'Gerekçe').fill('Kendi kaydımı giriyorum.')
    d.get_by_role('button', name='Kaydı ekle').click()
    d.locator('text=Kendi kaydınızı buradan değiştiremezsiniz').wait_for()
    al(d, 'Personel').select_option('kisi-4')
    a.gun('kisi-4', date(2026, 12, 16), '10:00')
    d.get_by_role('button', name='Kaydı ekle').click()
    d.locator('text=Kayıt siz açtıktan sonra değişti').wait_for()
    assert al(d, 'Gerekçe').input_value() == 'Kendi kaydımı giriyorum.' and '10:00 / —' in d.inner_text()
    p.keyboard.press('Escape')


def talepler(t):
    a = dolu()
    p = t.ac(a, YOL, once=SAAT)
    # Eksik çıkıştan düzeltme: iki onay sonra kayıt düzelir
    bol(p, 'Bugünkü giriş-çıkış').get_by_role('button', name='Düzeltme talebi').click()
    f = bol(p, 'Düzeltme talebi')
    assert al(f, 'Personel').input_value() == 'kisi-3' and al(f, 'Tarih').evaluate('e => e.value') == '2026-12-15'
    f.get_by_role('button', name='Talebi gönder').click()
    assert 'Doğru saati girin.' in f.inner_text()
    al(f, 'Doğru saat').fill('08:00')
    al(f, 'Gerekçe').fill('Cihaz çıkış kaydını almadı.')
    f.get_by_role('button', name='Talebi gönder').click()
    f.locator('text=Çıkış, girişten sonra olmalı (08:58).').wait_for()
    a.yazmalar.clear()
    al(f, 'Doğru saat').fill('18:05')
    for ad in ('not.txt', 'kanıt.pdf', None, 'kanıt.pdf'):  # tür dışı dosya reddedilir; seçilen belge kaldırılabilir
        if ad is None:
            f.get_by_role('button', name='kanıt.pdf · kaldır').click()
            continue
        with p.expect_file_chooser() as s:
            f.get_by_role('button', name=re.compile('Kanıt ekle')).click()
        s.value.set_files({'name': ad, 'mimeType': 'application/pdf' if ad.endswith('pdf') else 'text/plain', 'buffer': O.pdf() if ad.endswith('pdf') else b'metin'})
        f.get_by_role('button', name='kanıt.pdf · kaldır').wait_for() if ad.endswith('pdf') else f.locator('text=Yalnız PDF').wait_for()
    f.get_by_role('button', name='Talebi gönder').click()
    bildirim(p, 'birim yöneticisi onayı bekleniyor')
    assert a.yazmalar[-1][1].startswith('/admin/attendance/corrections/%s/file/' % a.duzeltme[0]['id']) and a.yazmalar.pop()[2]['ad'] == 'kanıt.pdf'
    p.locator('text=(1/3)').first.wait_for()
    f.get_by_role('button', name='Yönetici onayı').click()
    bildirim(p, 'talep İK onayına geçti')
    a.duzeltme[0]['version'] += 1
    f.get_by_role('button', name='İK onayı').click()
    bildirim(p, 'Kayıt siz açtıktan sonra değişti')
    f.get_by_role('button', name='İK onayı').click()
    bildirim(p, 'kaydı düzeltildi (çıkış 18:05)')
    r = a.gunler['kisi-3', date(2026, 12, 15)]
    assert r['out'].isoformat() == '18:05:00' and r['source'] == 'correction' and not p.locator('text=Eksik çıkış uyarısı').count()
    al(f, 'Tarih').fill('2026-11-20')
    assert 'önceki bir döneme ait' in f.inner_text()
    cek(p, '23-duzeltme')
    # Fazla mesai: eşleşme, iki onay, eşleşmeyen talep, geri çekme
    p.get_by_role('button', name='Fazla mesai talebi', exact=True).click()
    d = p.get_by_role('dialog')
    assert 'Takvim ve Mesai Tanımları kaydı yok; standart şablon' in d.inner_text()
    assert 'Ren Kobayashi' in d.locator('select').first.locator('option:checked').inner_text() and 'Kayıt yok' in d.inner_text()
    al(d, 'Neden').fill('Bağış raporu teslimi')
    d.get_by_role('button', name='Talebi gönder').click()
    bildirim(p, 'eşleşmeden onaylanamaz')
    m = bol(p, 'Fazla mesai talepleri')
    assert 'talep eden: siz' in m.inner_text() and m.get_by_role('button', name='Birim amiri onayı').get_attribute('aria-disabled') == 'true'
    n = len(a.yazmalar)
    m.get_by_role('button', name='Birim amiri onayı').click(force=True)
    p.wait_for_timeout(150)
    assert len(a.yazmalar) == n
    m.get_by_role('button', name='Geri çek').click()
    p.get_by_role('alertdialog').get_by_role('button', name='Geri çek').click()
    bildirim(p, 'Talebiniz geri çekildi')
    p.get_by_role('button', name='Fazla mesai talebi', exact=True).click()
    al(d, 'Personel').select_option('kisi-0')
    assert 'Kayıtla eşleşti' in d.inner_text() and 'kayıtlı fazla süre 2 sa 5 dk' in d.inner_text() and d.get_by_role('button', name=re.compile('Görev emri')).is_enabled()
    al(d, 'Neden').fill('Yıl sonu bağış raporu')
    cek(p, '24-fazla-mesai', False)
    d.get_by_role('button', name='Talebi gönder').click()
    bildirim(p, 'birim amiri onayı bekleniyor.')
    assert a.yazmalar[-1][2]['minutes'] == 120 and a.yazmalar[-1][2]['shift'] == {'name': 'Gündüz', 'start': '09:00', 'end': '18:00', 'weekDays': 5}
    m.get_by_role('button', name='Birim amiri onayı').click()
    bildirim(p, 'İK onayına geçti')
    m.get_by_role('button', name='İK onayı').click()
    bildirim(p, 'İK tarafından onaylandı')
    assert [o['status'] for o in a.mesai] == ['approved', 'withdrawn'] and not [x for x in a.yazmalar if len(x) > 3]
    cek(p, '25-talepler')


def tanim(t):
    # Şablon ve vardiya Takvim ve Mesai Tanımları kaydından gelir; pasif vardiya sunulmaz
    a = dolu()
    m = a.tanim_ekle('worktime', dict(name='Altı gün çalışma', start='08:30', end='16:30', rest=60, tolerance=5, days=6, default=True))
    a.tanim_ekle('shift', dict(name='Akşam', start='15:00', end='23:00', rest=60, worktimeId=m['id']))
    a.tanim_ekle('shift', dict(name='Eski vardiya', start='07:00', end='15:00', rest=60, worktimeId=m['id']), False)
    p = t.ac(a, YOL, once=SAAT)
    assert 'mesai 08:30–16:30, geç kalma toleransı 5 dakika (Altı gün çalışma)' in p.inner_text('main') and p.locator('.kp').nth(1).inner_text().split('\n')[1] == '3'
    p.get_by_role('button', name='Fazla mesai talebi', exact=True).click()
    d = p.get_by_role('dialog')
    assert al(d, 'Vardiya').locator('option').all_inner_texts() == ['Akşam (15:00–23:00)'] and 'Varsayılan şablon: Altı gün çalışma 08:30–16:30' in d.inner_text()


def durumlar(t):
    a = GirisCikisApi()
    a.zorla = {'/admin/attendance': 503}
    p = t.ac(a, YOL, bekle='#bky-durum [role=alert]')
    a.zorla = {}
    p.get_by_role('button', name='Yeniden dene').click()
    p.wait_for_selector('#bky-durum', state='detached')
    a.zorla = {'/admin/attendance': 403}
    p = t.ac(a, YOL, bekle='#bky-durum [role=alert]')
    assert p.get_by_role('link', name='Yeniden doğrula').get_attribute('href').endswith(YOL.replace('/', '%2F'))
    a.zorla = {'/admin/attendance': 401}
    p = t.ac(a, YOL, bekle='#bky-durum [role=alert]')
    assert p.get_by_role('link', name='Giriş yap').count()
    a = GirisCikisApi()
    p = t.ac(a, YOL, once=SAAT)
    assert 'Henüz elle kayıt yok.' in p.inner_text('main') and not p.locator('text=Eksik çıkış uyarısı').count()
    # Hafta sonu: kaydı olmayan kişi "gelmedi" sayılmaz
    a.simdi = a.simdi.replace(day=19)
    p = t.ac(a, YOL, once=SAAT)
    assert p.locator('.kp').nth(3).inner_text().split('\n')[1] == '0' and 'Hafta sonu' in bol(p, 'Bugünkü giriş-çıkış').inner_text()


def main():
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])
        t = Dizi(b)
        secim = [x for x in sys.argv[1:] if x in globals()]
        for f in (liste, elle, talepler, tanim, durumlar):
            if not secim or f.__name__ in secim:
                f(t)
        assert not t.hata, t.hata
        b.close()
    print('PASS')


if __name__ == '__main__':
    main()
