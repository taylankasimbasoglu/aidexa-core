"""EXA-121 · Vekalet gerçek veriyle (sentetik yönetici API'si, sunucunun gerçek doğrulayıcıları, gerçek CSP).

Boş ve hata durumları; izin kaynaklı ve izin dışı kayıtlar, aday kuralı, atama, 409, iptal, kural kaydı; yetki devri kapalı.
"""
import sys
from datetime import timedelta
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import ik_gercek_fixture as gf  # noqa: E402
from aidexa_people.domain import today  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
from test_ik_organizasyon_gercek_browser import Dizi  # noqa: E402
import test_ik_rapor_ayar_gercek_browser as ortak  # noqa: E402

YOL = '/insan-kaynaklari/vekalet'
ESKI = "localStorage.setItem('aidexa-prototip-izin-vekalet-v1', JSON.stringify({izin:[],vek:[{id:1,eden:'Sahte Tarayıcı Kişisi',vekil:'Sahte Tarayıcı Kişisi'}]}));"
gun = lambda n: str(today() + timedelta(days=n))  # noqa: E731
cek, temiz = ortak.cek, ortak.temiz


def kayitlar(t):
    ortak.kapilar(t, YOL, '/admin/hr/delegations')
    p = t.ac(gf.Api(gf.KISILER), YOL)
    m = p.inner_text('main')
    assert 'Bugün yürürlükte vekalet yok' in m and 'Bu görünümde vekalet kaydı yok' in m and 'Henüz kayıt yok' in m and 'hiçbir sistem yetkisi' in m
    temiz(p)

    a = gf.Api(gf.KISILER)
    onayli = a.talep('kisi-3', 'annual', -2, 6, st='approved', charged=4, deputy='kisi-0')
    a.verilen[onayli['id']] = ['İzin Takvimi', 'Raporlar', 'Ücret', 'İK görev yetkisi']
    bek = a.talep('kisi-0', 'annual', 6, 3, deputy='kisi-3')  # uzman, müdürün vekili: kural dışı
    a.talep('kisi-1', 'annual', -60, 3, st='completed', charged=3, deputy='kisi-0')
    p = t.ac(a, YOL, once=ESKI)
    m = p.inner_text('main')
    assert 'Yui Nakamura izinde → Aiko Tanaka vekil' in m and p.locator('main table tbody tr').count() == 2, m[:900]
    p.get_by_role('button', name='Süresi dolan / iptal').click()
    assert p.locator('main table tbody tr').count() == 1 and 'Süresi doldu' in p.inner_text('main table')
    p.get_by_role('button', name='Tümü').click()
    # A-270: Admin'de verilen yetkiler listede görünür.
    m = p.inner_text('main table')
    assert '4 yetki' in m and 'İzin Takvimi, Raporlar, Ücret ve 1 yetki daha' in m and 'Seçilmedi' in m, m
    cek(p, 'vekalet-1-liste')
    p.get_by_role('tab', name='İK onayı bekleyenler').click()
    m = p.inner_text('main')
    assert '1 kayıt bekliyor' in m and 'Kural dışı vekil · Unvan grubu düşük' in m
    assert p.get_by_role('link', name='İzin talebinde değiştir').last.get_attribute('href').endswith('#izin=' + bek['id'])
    assert all(p.get_by_role('button', name=n, exact=True).is_disabled() for n in ('Onayla', 'Reddet'))
    temiz(p)
    cek(p, 'vekalet-2-bekleyen')
    p.get_by_role('button', name='Vekalet Kullanıcı Seçimi').click()
    d = p.get_by_role('dialog')
    assert 'Yui Nakamura' in d.inner_text() and d.get_by_role('button', name='Seç').is_disabled()
    cek(p, 'vekalet-3-secim')
    assert not a.yazmalar


def atama(t):
    a = gf.Api(gf.KISILER)
    p = t.ac(a, YOL)
    p.get_by_role('button', name='Vekalet ata').click()
    d = p.get_by_role('dialog')
    kaydet = d.get_by_role('button', name='Kaydet')
    kaydet.click()
    p.wait_for_selector('[role=dialog] [role=alert]:has-text("listeden seçin")')
    for ad in ('İzin', 'Rapor'):
        assert d.get_by_role('button', name=ad, exact=True).is_disabled()
    d.get_by_label('Vekil edilen kişi').fill('ren kob')
    d.get_by_role('button', name='Ren Kobayashi').click()
    assert d.get_by_role('option', name='Aiko Tanaka').inner_text().count('Doğrudan') == 1
    d.get_by_label('Vekil *', exact=True).fill('sora')
    d.get_by_role('option', name='Sora Mori').click()
    assert 'Kural dışı vekil' in d.inner_text()
    d.get_by_label('Vekil *', exact=True).fill('aiko')
    d.get_by_role('option', name='Aiko Tanaka').click()
    d.get_by_label('Başlangıç').fill(gun(0))
    d.get_by_label('Bitiş').fill(gun(-1))
    kaydet.click()
    p.wait_for_selector('[role=dialog] [role=alert]:has-text("önce olamaz")')
    d.get_by_label('Bitiş').fill(gun(4))
    assert 'Kural içi: Aynı birim' in d.inner_text()
    # A-270: yetki burada seçilmez; Admin'deki yeri yazar.
    assert not d.get_by_role('checkbox').count() and 'Admin › Roller ve yetkiler › Vekalet' in d.inner_text()
    cek(p, 'vekalet-4-ata')
    kaydet.click()
    p.wait_for_selector('main [role=status]:has-text("Vekalet kaydedildi: Ren Kobayashi → Aiko Tanaka")')
    y = a.yazmalar[-1]
    assert y[0] == 'PUT' and y[2] == dict(principal='kisi-1', deputy='kisi-0', reason='assignment', starts=gun(0), ends=gun(4)), y
    assert 'Seçilmedi' in p.inner_text('main table')
    assert 'Ren Kobayashi görevlendirmede → Aiko Tanaka vekil' in p.inner_text('main') and 'Vekalet atandı' in p.inner_text('main')
    # Çakışma sunucudan gelir; form kapanmaz, girilenler kalır.
    p.get_by_role('button', name='Vekalet ata').click()
    d.get_by_label('Vekil edilen kişi').fill('ren')
    d.get_by_role('button', name='Ren Kobayashi').click()
    d.get_by_role('option', name='Aiko Tanaka').click()
    d.get_by_label('Başlangıç').fill(gun(1))
    d.get_by_label('Bitiş').fill(gun(2))
    kaydet.click()
    p.wait_for_selector('[role=dialog] [role=alert]:has-text("başka vekili var")')
    assert d.get_by_label('Bitiş').evaluate('e => e.value') == gun(2) and len(a.vekalet) == 1
    d.get_by_role('button', name='Vazgeç').click()
    # İptal: gerekçe zorunlu; bu arada kayıt değişmişse 409.
    p.locator('main table').get_by_role('button', name='İptal et').click()
    i = p.get_by_role('alertdialog')
    i.get_by_role('button', name='İptal et').click()
    p.wait_for_selector('[role=alertdialog] [role=alert]:has-text("gerekçesini")')
    i.get_by_label('İptal gerekçesi').fill('Görevlendirme erken bitti')
    cek(p, 'vekalet-5-iptal')
    a.vekalet[0]['version'] = 2
    i.get_by_role('button', name='İptal et').click()
    p.wait_for_selector('[role=alertdialog] [role=alert]:has-text("Kayıt değişti")')
    i.get_by_role('button', name='İptal et').click()
    p.wait_for_selector('main [role=status]:has-text("iptal edildi")')
    assert a.vekalet[0]['status'] == 'cancelled' and a.yazmalar[-1][2] == {'version': 2, 'reason': 'Görevlendirme erken bitti'}
    assert 'Bugün yürürlükte vekalet yok' in p.inner_text('main') and 'gerekçe: Görevlendirme erken bitti' in p.inner_text('main')
    temiz(p)


def kurallar(t):
    a = gf.Api(gf.KISILER)
    p = t.ac(a, YOL)
    p.get_by_role('tab', name='Vekalet Kuralları').click()
    kaydet = p.locator('main').get_by_role('button', name='Kaydet')
    assert kaydet.is_disabled()
    p.locator('#on-k').select_option(label='Yui Nakamura · Satın Alma Uzmanı, Kalite Yönetim Sistemi Uzmanı')
    assert 'Doğrudan adaylar (0)' not in p.inner_text('main')
    p.get_by_role('button', name='Yalnız aynı birim').click()
    assert 'Doğrudan adaylar (0)' in p.inner_text('main')
    p.get_by_role('button', name='30 gün', exact=True).click()
    p.get_by_label('Azami süreyi aşan').uncheck()
    cek(p, 'vekalet-6-kural')
    kaydet.click()
    p.wait_for_selector('main [role=status]:has-text("kuralları kaydedildi")')
    y = a.yazmalar[-1]
    assert y[1].startswith('/admin/hr/definitions/delegation_rule/') and y[2] == {'version': None, 'active': True, 'data': dict(scope='same', group='equal', maxDays=30, overLimit=False, expired='fade')}
    assert kaydet.is_disabled() and 'aşan kayıt kaydedilemez' in p.inner_text('main')
    # Başka yönetici kuralı değiştirmiş: 409, seçimler kalır.
    a.tanim[0]['version'] = 5
    p.get_by_role('button', name='90 gün', exact=True).click()
    kaydet.click()
    p.wait_for_selector('main [role=alert]:has-text("Kayıt değişti")')
    assert a.tanim[0]['data']['maxDays'] == 30 and not kaydet.is_disabled()
    temiz(p)
    a.talep('kisi-3', 'annual', -2, 6, st='approved', charged=4, deputy='kisi-0')
    ortak.tasma(t, a, YOL, 'vekalet', ('İK onayı bekleyenler', 'Vekalet Kuralları'))
    p = t.ac(a, YOL, w=390, h=844)
    p.get_by_role('button', name='Vekalet ata').click()
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    cek(p, 'vekalet-390-ata')


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        t = Dizi(b)
        tum = [kayitlar, atama, kurallar]
        for f in [f for f in tum if f.__name__ in sys.argv] or tum:
            f(t)
        b.close()
        assert not t.hata, t.hata[:5]
    print('PASS')


if __name__ == '__main__':
    main()
