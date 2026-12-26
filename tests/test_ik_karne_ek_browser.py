"""Çalışan Karnesi'nde sonradan açılan işlemler: ayrılış süreci, hareket talebi, vekalet, muayene sonucu.

Çalıştırma: python3 tests/test_ik_karne_ek_browser.py [--gorsel KLASÖR]
"""
import re
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import ik_gercek_fixture as gf  # noqa: E402
import ik_personel_fixture as pf  # noqa: E402
import insan_kaynaklari_fixture as fx  # noqa: E402
from playwright.sync_api import expect, sync_playwright  # noqa: E402
from test_ik_karne_gorev_gercek_browser import KARNE, bol, tasma_yok  # noqa: E402
from test_ik_organizasyon_gercek_browser import Dizi  # noqa: E402

BUGUN = date.today()
GORSEL = sys.argv[2] if __name__ == '__main__' and '--gorsel' in sys.argv else ''


def gun(n):
    return (BUGUN + timedelta(days=n)).isoformat()


def nokta(i):
    return '.'.join(reversed(i.split('-')))


def cek(p, ad, tam=False):
    if GORSEL:
        p.wait_for_timeout(150)
        p.screenshot(path='%s/%s.png' % (GORSEL, ad), full_page=tam)


def tamam(p, metin):
    p.wait_for_selector('.ok:has-text("%s")' % metin)


def ac(t, a, sub='kisi-1', *boyut):
    p = t.ac(a, KARNE + '#kisi=' + sub, *boyut)
    p.wait_for_selector('h3:has-text("%s")' % (a.kisi(sub)['first_name'] + ' ' + a.kisi(sub)['last_name']))
    return p


def ayrilis(t):
    a = pf.PersonelApi(gf.KISILER)
    a.hassas = dict(gor=True, yaz=True, saglik=True, saglik_yaz=True)
    a.hk['kisi-1'] = {'alan': {'ucret_brut': {'deger': '40000.00', 'version': 1}}, 'belge': {}}
    vek = gf.kimlik('vek', '1')
    a.vekalet_yaz('PUT', vek, dict(principal='kisi-1', deputy='kisi-3', reason='assignment', starts=gun(1), ends=gun(5)))
    p = ac(t, a)
    k = bol(p, 'Kurum kariyer hareketi')
    k.get_by_role('button', name='İşten ayrılış başlat').click()
    g = p.get_by_role('dialog')
    basla = g.get_by_role('button', name=re.compile('başlat', re.I)).last
    basla.click()
    assert 'zorunludur' in g.inner_text()
    p.locator('#lv-tarih').fill(gun(30))
    g.get_by_role('button', name='İşveren feshi').click()
    basla.click()
    assert 'en az 10 karakter' in g.inner_text() and not a.yazmalar
    g.get_by_role('button', name='İstifa', exact=True).click()
    cek(p, '01-ayrilis-pencere')
    basla.click()
    tamam(p, 'İşten ayrılış süreci başlatıldı')
    c = a.yazmalar[-1][2]['changes'][0]
    assert a.yazmalar[-1][:2] == ('PUT', '/admin/hr/records/kart') and c['kind'] == 'kayrilis' and c['subject'] == 'kisi-1' and c['version'] is None
    assert c['data'] == dict(tarih=gun(30), neden='istifa', ac='', durum='surec', borcOk=False, yontem='maas', kidemOk=False, hesap=[False] * 4)
    k.locator('text=Süreç açık').wait_for()
    assert not k.get_by_role('button', name='İşten ayrılış başlat').count() and 'Ayrılış süreci' in p.inner_text('main')
    # Ücret yalnız istenince açılır ve sunucuda görüntüleme kaydı oluşur.
    assert not a.goruntuleme
    k.locator('#ay-brut').click()
    k.locator('text=/Tahmini tutar/').wait_for()
    expect(k.locator('#ay-brut')).to_have_value(re.compile('40.000'))
    assert a.goruntuleme
    # Liste maddeleri kayda yazılır; açık madde varken tamamlanamaz.
    bitir = k.get_by_role('button', name=re.compile('Ayrılışı tamamla'))
    for x in k.locator('.cbx').all_inner_texts():
        k.locator('.cbx', has_text=x.strip()).click()
        expect(k.locator('.cbx', has_text=x.strip())).to_have_attribute('aria-checked', 'true')
        p.wait_for_timeout(120)
    k.get_by_role('button', name='Kıdem tazminatından mahsup').click()
    tamam(p, 'Mahsup yöntemi: Kıdem tazminatından mahsup')
    cek(p, '02-ayrilis-liste', True)
    k.get_by_role('button', name=re.compile('vekaleti? ?', re.I)).last.click()
    tamam(p, '1 açık vekalet sonlandırıldı')
    assert a.yazmalar[-1][1] == '/admin/hr/delegations/' + vek and a.yazmalar[-1][2]['reason'] == 'İşten ayrılış'
    bitir.click()
    tamam(p, 'İşten ayrılış tamamlandı')
    r = next(r for r in a.defter['kart'].values() if r['kind'] == 'kayrilis')
    assert r['data'] == dict(tarih=gun(30), neden='istifa', ac='', durum='bitti', borcOk=True, yontem='kidem', kidemOk=True, hesap=[True] * 4)
    p.wait_for_selector('text=Ayrılış planlı')
    cek(p, '03-ayrilis-tamam', True)
    # Açık süreç iptal edilince kayıt kalkar, statü Aktif olur.
    a = pf.PersonelApi(gf.KISILER)
    a.kayit('kart', 'kayrilis', dict(r['data'], durum='surec'), kisi='kisi-1')
    p = ac(t, a)
    k = bol(p, 'Kurum kariyer hareketi')
    k.get_by_role('button', name=re.compile('iptal', re.I)).first.click()
    k.get_by_role('button', name='Süreci iptal et').last.click()
    tamam(p, 'Ayrılış süreci iptal edildi')
    assert a.yazmalar[-1][2]['changes'][0]['data'] is None and k.get_by_role('button', name='İşten ayrılış başlat').count()


def talep(t):
    a = pf.PersonelApi(gf.KISILER)
    p = ac(t, a)
    k = bol(p, 'Kurum kariyer hareketi')

    def yeni(mod, tarih):
        k.get_by_role('button', name='Yeni hareket').click()
        g = p.get_by_role('dialog')
        g.get_by_role('button', name='Nakil', exact=True).click()
        g.get_by_label('Yeni birim').select_option(a.b('BTM')['id'])
        g.get_by_role('button', name=mod).click()
        p.locator('#mv-tarih').fill(tarih)
        p.locator('#mv-ger').fill('Kadro ihtiyacı')
        return g
    g = yeni('Onay akışına gönder', gun(3))
    assert 'Doğrudan amir' in g.inner_text() and 'İnsan Kaynakları' in g.inner_text()
    cek(p, '04-talep-pencere')
    g.get_by_role('button', name='Onaya gönder').click()
    tamam(p, 'Nakil talebi onay akışına gönderildi')
    y = a.yazmalar[-1]
    assert y[0] == 'PUT' and '/kisi-1/movement-requests/' in y[1] and y[2]['mode'] == 'akis' and y[2]['effective'] == gun(3) and a.kisi('kisi-1')['birim'] != 'BTM'
    k.locator('text=Onay bekliyor').wait_for()
    k.get_by_role('button', name=re.compile('Reddet')).click()
    g = p.get_by_role('dialog')
    g.get_by_role('button', name=re.compile('Reddet')).click()
    assert 'en az 5 karakter' in g.inner_text()
    g.locator('textarea').fill('Bütçe yok')
    g.get_by_role('button', name=re.compile('Reddet')).click()
    tamam(p, 'Nakil talebi reddedildi')
    assert a.yazmalar[-1][2] == dict(version=1, action='reject', note='Bütçe yok')
    k.locator('text=Bütçe yok').wait_for()
    # Onay adımları tek tek kaydedilir; son adımda ileri tarihli hareket planlanır, sonra iptal edilebilir.
    yeni('Onay akışına gönder', gun(3)).get_by_role('button', name='Onaya gönder').click()
    k.locator('text=Onay bekliyor').wait_for()
    for rol in ('Doğrudan amir', 'İnsan Kaynakları'):
        k.get_by_role('button', name=re.compile('Onayla')).click()
        tamam(p, rol + ' onayı kaydedildi')
        p.wait_for_timeout(200)
    k.locator('.ch', has_text='Planlı').wait_for()
    cek(p, '05-talep-planli', True)
    k.get_by_role('button', name=re.compile('^İptal')).first.click()
    tamam(p, 'kaydı iptal edildi')
    assert a.yazmalar[-1][2]['action'] == 'cancel'
    # İK'nın onaylı ileri tarihli hareketi doğrudan planlanır; iki yıldan ilerisi olmaz.
    g = yeni('Onaylı hareketi işle (İK)', gun(900))
    n = len(a.yazmalar)
    g.get_by_role('button', name='Kaydet ve işle').click()
    assert 'iki yıl' in g.inner_text() and len(a.yazmalar) == n
    p.locator('#mv-tarih').fill(gun(20))
    g.get_by_role('button', name='Kaydet ve işle').click()
    tamam(p, 'planlandı; ' + nokta(gun(20)))
    assert a.yazmalar[-1][2]['mode'] == 'isle' and a.kisi('kisi-1')['birim'] != 'BTM'
    k.get_by_role('button', name='İşten ayrılış başlat').click()
    p.locator('#lv-tarih').fill(gun(30))
    p.get_by_role('dialog').get_by_role('button', name='İstifa', exact=True).click()
    p.get_by_role('dialog').get_by_role('button', name=re.compile('başlat', re.I)).last.click()
    assert 'önce sonuçlandırın' in p.get_by_role('dialog').inner_text()


def vekalet(t):
    a = pf.PersonelApi(gf.KISILER)
    p = ac(t, a)
    b = bol(p, 'Bağlılık')
    b.get_by_role('button', name='Vekalet ata').click()
    g = p.get_by_role('dialog')
    kaydet = g.get_by_role('button', name=re.compile('kaydet', re.I)).last
    kaydet.click()
    assert 'Vekili listeden seçin' in g.inner_text() and 'Devredilecek' not in g.inner_text()
    g.get_by_role('button', name='İzin', exact=True).click()
    assert 'izin talebinden açılır' in g.inner_text()
    s = g.locator('select').first
    s.select_option('kisi-3')
    tar = g.locator('input[type=date]')
    tar.nth(0).fill(gun(1))
    tar.nth(1).fill(gun(4))
    cek(p, '06-vekalet')
    kaydet.click()
    tamam(p, 'Vekalet kaydedildi: Yui Nakamura')
    assert a.yazmalar[-1][2] == dict(principal='kisi-1', deputy='kisi-3', reason='assignment', starts=gun(1), ends=gun(4))
    b.locator('text=Yui Nakamura').first.wait_for()
    cek(p, '07-bagli', True)
    b.get_by_role('button', name='Yui Nakamura vekaletini iptal et').click()
    g = p.get_by_role('alertdialog')
    g.locator('textarea, input').first.fill('Plan değişti')
    g.get_by_role('button', name='İptal et').click()
    tamam(p, 'Yui Nakamura vekaleti iptal edildi')
    assert a.yazmalar[-1][0] == 'PATCH' and a.yazmalar[-1][2] == dict(version=1, reason='Plan değişti')
    # Görev yetkisi listesi sunucu verince görünür ve yalnız işaretlenenler gönderilir.
    asil = a.oku

    def yetkili(yol):
        j = asil(yol)
        if yol.endswith('/admin/hr/delegations') and isinstance(j, dict):
            j.update(duties=[dict(code='x1', name='Sentetik görev', delegable=True), dict(code='x2', name='Devredilemez', delegable=False)], held={'kisi-1': ['x1', 'x2']})
        return j
    a.oku = yetkili
    p = ac(t, a)
    bol(p, 'Bağlılık').get_by_role('button', name='Vekalet ata').click()
    g = p.get_by_role('dialog')
    assert 'Sentetik görev' in g.inner_text() and 'Devredilemez' not in g.inner_text()


def muayene(t):
    a = pf.PersonelApi(gf.KISILER)
    a.hassas = dict(gor=True, yaz=True, saglik=True, saglik_yaz=True)
    p = ac(t, a)
    d = bol(p, 'Diğer bölümler')
    d.get_by_role('tab', name='Sağlık ve İSG', exact=True).click()
    d.get_by_role('button', name='Güncelle').click()
    p.locator('#ck-muayene_sonucu').select_option('Koşullu uygun')
    d.get_by_role('button', name='Kaydet').click()
    tamam(p, 'Muayene sonucu kaydedildi')
    assert a.hk['kisi-1']['alan']['muayene_sonucu']['deger'] == 'Koşullu uygun'
    cek(p, '08-muayene')
    a.hassas = dict(a.hassas, saglik_yaz=False)
    p = ac(t, a)
    d = bol(p, 'Diğer bölümler')
    d.get_by_role('tab', name='Sağlık ve İSG', exact=True).click()
    assert not d.get_by_role('button', name='Güncelle').count()


def dar(t):
    a = pf.PersonelApi(gf.KISILER)
    a.kayit('kart', 'kayrilis', dict(tarih=gun(10), neden='sure', ac='', durum='surec', borcOk=False, yontem='maas', kidemOk=False, hesap=[False] * 4), kisi='kisi-1')
    p = ac(t, a, 'kisi-1', 390, 844)
    tasma_yok(p)
    cek(p, '09-dar', True)


def main():
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])
        t = Dizi(b)
        for f in (ayrilis, talep, vekalet, muayene, dar):
            f(t)
            for c in b.contexts:
                c.close()
        b.close()
        assert not t.hata, t.hata
    print('PASS')


if __name__ == '__main__':
    main()
