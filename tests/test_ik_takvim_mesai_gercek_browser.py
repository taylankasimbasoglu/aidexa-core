"""EXA-121 · Takvim ve Mesai Tanımları gerçek veriyle (sentetik yönetici API'si, sunucunun gerçek doğrulayıcıları, gerçek CSP).

Tatiller salt okunur; şablon, vardiya, atama, cihaz ve konum: boş durum, sınır, ekleme, düzenleme, 409, bağlı kayıt engeli, pasif, silme, günlük.
"""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import ik_gercek_fixture as gf  # noqa: E402
from aidexa_people.domain import today  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
from test_ik_organizasyon_gercek_browser import Dizi  # noqa: E402
import test_ik_rapor_ayar_gercek_browser as ortak  # noqa: E402

YOL = '/insan-kaynaklari/takvim-ve-mesai-tanimlari'
ESKI = "localStorage.setItem('aidexa-prototip-takvim-mesai-v1', JSON.stringify({ms:[{id:1,ad:'Sahte Tarayıcı Kişisi'}]}));"
UC = '/admin/hr/definitions/'
cek, temiz = ortak.cek, ortak.temiz
SABLON = dict(name='Genel mesai', start='09:00', end='18:00', rest=60, tolerance=10, days=5, default=True)


def sekme(p, ad):
    p.get_by_role('tab', name=ad).click()


def satir(p, ad):
    return p.locator('main table tbody tr', has_text=ad).first


def kaydet(p):
    p.get_by_role('dialog').get_by_role('button', name='Kaydet').click()


def bitti(p, metin):
    p.wait_for_selector('[role=status]:has-text("%s")' % metin)
    assert not p.get_by_role('dialog').count()


def hata(p, metin):
    p.wait_for_selector('[role=dialog] >> text=%s' % metin)


def tatil_ve_bos(t):
    ortak.kapilar(t, YOL, '/admin/hr/definitions')
    a = gf.Api(gf.KISILER)
    p = t.ac(a, YOL, once=ESKI)
    m = p.inner_text('main')
    yil = str(today().year)
    assert 'Cumhuriyet Bayramı' in m and '1 Ocak %s' % yil in m and 'Kurum takvimi' in m and 'Kaynak: AIDEXA sunucusu' in m, m[:900]
    for ad in ('Şimdi güncelle', 'Yayınla'):
        b = p.locator('main').get_by_role('button', name=ad)
        assert b.count() == 1 and b.is_disabled() and 'Portal Yöneticisi' in b.get_attribute('title'), ad
    temiz(p)
    cek(p, 'takvim-1-tatil')
    p.get_by_role('button', name=str(today().year + 1), exact=True).click()
    assert '1 Ocak %d' % (today().year + 1) in p.inner_text('main') and '1 Ocak %s' % yil not in p.inner_text('main table')
    for ad, metin in (('Mesai Şablonları', 'Henüz mesai şablonu yok'), ('Vardiyalar', 'Henüz vardiya ataması yok'), ('PDKS Cihazları', 'Henüz cihaz kaydı yok'), ('Mobil Konum', 'Tanımsız')):
        sekme(p, ad)
        m = p.inner_text('main')
        assert metin in m and ('Bağlı: Giriş-Çıkış, Puantaj' if ad == 'Mesai Şablonları' else 'Henüz bağlı değil') in m, (ad, m[:600])
        temiz(p)
        if ad == 'Vardiyalar':
            assert all(p.get_by_role('button', name=x).is_disabled() for x in ('Vardiya ekle', 'Birime vardiya ata'))
    assert not a.yazmalar


def sablon_vardiya(t):
    a = gf.Api(gf.KISILER)
    p = t.ac(a, YOL)
    sekme(p, 'Mesai Şablonları')
    p.get_by_role('button', name='Şablon ekle').click()
    d = p.get_by_role('dialog')
    kaydet(p)
    hata(p, 'Ad 3–60 karakter')
    d.get_by_label('Şablon adı').fill('  Genel   mesai ')
    d.get_by_label('Haftalık çalışma günü').fill('6')
    kaydet(p)
    hata(p, 'Haftalık çalışma 45 saati aşamaz')
    d.get_by_label('Haftalık çalışma günü').fill('5')
    d.get_by_label('Mola (dakika)').fill('30')
    kaydet(p)
    hata(p, 'en az 60 dakika mola')
    assert not a.yazmalar
    cek(p, 'takvim-2-sablon-form')
    d.get_by_label('Mola (dakika)').fill('60')
    kaydet(p)
    bitti(p, 'Mesai şablonu eklendi')
    y = a.yazmalar[-1]
    assert y[0] == 'PUT' and y[1].startswith(UC + 'worktime/') and y[2] == {'version': None, 'active': True, 'data': dict(SABLON, default=False)}, y
    m = p.inner_text('main')
    assert 'Varsayılan' in satir(p, 'Genel mesai').inner_text() and '8 saat' in m and 'sınıra 5 saat' in m and 'Aiko Tanaka' in m
    # Varsayılan şablon silinmez; ikinci şablon varsayılan yapılınca ilki bırakır.
    satir(p, 'Genel mesai').get_by_role('button', name='Sil').click()
    d = p.get_by_role('dialog')
    assert 'Varsayılan şablon silinemez' in d.inner_text() and not d.get_by_role('button', name='Sil', exact=True).count()
    d.get_by_role('button', name='Kapat').click()
    a.tanim_ekle('worktime', dict(name='Kısa mesai', start='10:00', end='16:00', rest=30, tolerance=0, days=5, default=False))
    p = t.ac(a, YOL)
    sekme(p, 'Mesai Şablonları')
    satir(p, 'Kısa mesai').get_by_role('button', name='Varsayılan yap').click()
    p.get_by_role('dialog').get_by_role('button', name='Onayla').click()
    bitti(p, 'Varsayılan şablon değişti')
    assert [r['data']['default'] for r in a.tanim] == [False, True]
    # Düzenlerken başka yönetici değiştirmiş: 409, girilenler kalır, ikinci kayıtta yeni sürüm gider.
    satir(p, 'Genel mesai').get_by_role('button', name='Düzenle').click()
    d = p.get_by_role('dialog')
    d.get_by_label('Tolerans (dakika)').fill('5')
    a.tanim[0]['version'] = 7
    kaydet(p)
    p.wait_for_selector('[role=dialog] [role=alert]:has-text("değişti")')
    assert d.get_by_label('Tolerans (dakika)').input_value() == '5' and a.tanim[0]['data']['tolerance'] == 10
    d.get_by_role('button', name='Vazgeç').click()
    satir(p, 'Genel mesai').get_by_role('button', name='Düzenle').click()
    d.get_by_label('Tolerans (dakika)').fill('5')
    kaydet(p)
    bitti(p, 'Mesai şablonu güncellendi')
    assert a.tanim[0]['data']['tolerance'] == 5 and a.yazmalar[-1][2]['version'] == 7

    sekme(p, 'Vardiyalar')
    p.get_by_role('button', name='Vardiya ekle').click()
    d.get_by_label('Vardiya adı').fill('Gece')
    d.get_by_label('Başlangıç').fill('22:00')
    d.get_by_label('Bitiş').fill('06:30')
    d.get_by_label('Mesai şablonu').select_option(label='Genel mesai')
    assert 'Gece vardiyası' in d.inner_text()
    kaydet(p)
    bitti(p, 'Vardiya eklendi')
    p.get_by_role('button', name='Birime vardiya ata').click()
    kaydet(p)
    hata(p, 'Birim seçin')
    d.get_by_label('Birim').select_option(a.b('IDM')['id'])
    d.locator('select').nth(1).select_option(index=1)
    d.get_by_label('Başlangıç tarihi').fill('2020-01-01')
    kaydet(p)
    hata(p, 'Başlangıç geçmişte olamaz')
    d.get_by_label('Başlangıç tarihi').fill(str(today()))
    kaydet(p)
    bitti(p, 'Vardiya ataması eklendi')
    y = a.yazmalar[-1]
    assert y[1].startswith(UC + 'shift_unit/') and y[2]['data'] == dict(unitId=a.b('IDM')['id'], shiftId=next(r['id'] for r in a.tanim if r['kind'] == 'shift'), starts=str(today())), y
    m = p.inner_text('main')
    assert '1 birim' in m and 'İdari İşler Müdürlüğü' in m
    temiz(p)
    cek(p, 'takvim-3-vardiya')
    # Atanmış vardiya silinmez; atama kalkınca silinir. Kullanılan şablon da korunur.
    satir(p, 'Gece').get_by_role('button', name='Sil').click()
    assert 'Bu vardiya şu birimlere atanmış: İdari İşler Müdürlüğü' in p.get_by_role('dialog').inner_text()
    p.get_by_role('dialog').get_by_role('button', name='Kapat').click()
    p.get_by_label('Lokasyon süzgeci').select_option(index=1)
    p.get_by_label('Lokasyon süzgeci').select_option('')
    satir(p, 'İdari İşler').get_by_role('button', name='Atamayı kaldır').click()
    p.get_by_role('dialog').get_by_role('button', name='Atamayı kaldır').click()
    bitti(p, 'Vardiya ataması kaldırıldı')
    assert a.yazmalar[-1][0] == 'DELETE' and a.yazmalar[-1][2] == {'version': 1}
    satir(p, 'Gece').get_by_role('button', name='Pasife al').click()
    p.get_by_role('dialog').get_by_role('button', name='Pasife al').click()
    bitti(p, 'Vardiya pasife alındı')
    assert p.get_by_role('button', name='Birime vardiya ata').is_disabled() and 'pasife alındı' in p.inner_text('aside[aria-label="Son değişiklikler"]')
    satir(p, 'Gece').get_by_role('button', name='Sil').click()
    p.get_by_role('dialog').get_by_role('button', name='Sil', exact=True).click()
    bitti(p, 'Vardiya silindi')
    assert not any(r['kind'] == 'shift' for r in a.tanim)
    temiz(p)


def cihaz_konum(t):
    a = gf.Api(gf.KISILER)
    p = t.ac(a, YOL)
    sekme(p, 'PDKS Cihazları')
    p.get_by_role('button', name='Cihaz ekle').click()
    d = p.get_by_role('dialog')
    d.get_by_label('Cihaz adı').fill('<img src=x onerror=window.__xss=1>')
    d.get_by_label('Lokasyon').select_option(index=1)
    kaydet(p)
    bitti(p, 'Cihaz eklendi')
    m = p.inner_text('main')
    assert 'Bağlantı kurulmadı' in m and '<img src=x' in m and p.evaluate('window.__xss') is None
    r = p.locator('main table tbody tr').first
    r.get_by_role('button', name='Sil').click()
    assert 'Yalnız pasif cihaz silinebilir' in p.get_by_role('dialog').inner_text()
    p.get_by_role('dialog').get_by_role('button', name='Kapat').click()
    r.get_by_role('button', name='Pasife al').click()
    p.get_by_role('dialog').get_by_role('button', name='Pasife al').click()
    bitti(p, 'Cihaz pasife alındı')
    assert a.tanim[0]['data']['state'] == 'off' and a.tanim[0]['active'] is True
    cek(p, 'takvim-4-cihaz')
    r.get_by_role('button', name='Sil').click()
    p.get_by_role('dialog').get_by_role('button', name='Sil', exact=True).click()
    bitti(p, 'Cihaz silindi')

    sekme(p, 'Mobil Konum')
    r = p.locator('main table tbody tr').first
    r.get_by_role('button').first.click()
    d.get_by_label('Enlem').fill('51')
    d.get_by_label('Boylam').fill('28,9784')
    kaydet(p)
    hata(p, 'Enlem 35,5–42,5')
    d.get_by_label('Enlem').fill('41,0082')
    kaydet(p)
    bitti(p, 'Konum alanı eklendi')
    y = a.yazmalar[-1]
    assert y[1].startswith(UC + 'place/') and {k: y[2]['data'][k] for k in ('mode', 'lat', 'lng', 'radius')} == dict(mode='required', lat=41.0082, lng=28.9784, radius=100), y
    assert '41,0082' in r.inner_text() and 'Zorunlu' in r.inner_text() and 'saklanmaz' in p.inner_text('main')
    temiz(p)
    cek(p, 'takvim-5-konum')
    ms = a.tanim_ekle('worktime', SABLON)
    a.tanim_ekle('shift', dict(name='Sabah', start='08:00', end='17:00', rest=60, worktimeId=ms['id']))
    ortak.tasma(t, a, YOL, 'takvim', ('Mesai Şablonları', 'Vardiyalar', 'PDKS Cihazları', 'Mobil Konum'))
    p = t.ac(a, YOL, w=390, h=844)
    sekme(p, 'Mesai Şablonları')
    p.get_by_role('button', name='Şablon ekle').click()
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    cek(p, 'takvim-390-form')


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        t = Dizi(b)
        tum = [tatil_ve_bos, sablon_vardiya, cihaz_konum]
        for f in [f for f in tum if f.__name__ in sys.argv] or tum:
            f(t)
        b.close()
        assert not t.hata, t.hata[:5]
    print('PASS')


if __name__ == '__main__':
    main()
