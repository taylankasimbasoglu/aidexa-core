"""EXA-121 · Hassas alanlar: Yeni Personel, Personel Listesi, Personel Kartı ve Çalışan Karnesi (sentetik API, gerçek CSP).

Maskeleme, istenince ve kayda geçerek açma, değişmeyen alanın gönderilmemesi, sürüm çakışması, belge yükleme/indirme/silme,
sağlık izni ayrımı ve tarayıcı deposunda iz kalmaması. TC ve IBAN çalışma anında üretilir.
"""
import json
import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import hassas_ornek as ho  # noqa: E402
import ik_gercek_fixture as gf  # noqa: E402
import ik_personel_fixture as pf  # noqa: E402
import insan_kaynaklari_fixture as fx  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
from test_ik_organizasyon_gercek_browser import Dizi  # noqa: E402
from test_ik_personel_gercek_browser import LISTE, KART, adim, depo_bos, doldur, kaydet, kisi_doldur, yollar  # noqa: E402

KARNE = '/insan-kaynaklari/calisan-karnesi'
TAM = dict.fromkeys(('gor', 'yaz', 'sil', 'saglik', 'saglik_yaz', 'saglik_sil'), True)
SAGLIKSIZ = {**TAM, 'saglik': False, 'saglik_yaz': False, 'saglik_sil': False}
SUB = 'kisi-4'
GORSEL = sys.argv[2] if '--gorsel' in sys.argv else ''


def cek(p, ad):
    if GORSEL:
        p.wait_for_timeout(200)
        p.screenshot(path='%s/%s.png' % (GORSEL, ad))


def kayitli(a):
    """Kişiye her hassas alandan bir sentetik kayıt koyar; açık değerleri döndürür."""
    d = {'tc_kimlik_no': ho.tc(), 'iban': ho.iban(), 'ucret_brut': '45000.00', 'engellilik': 'yok', 'pasaport': {'no': 'U00000000', 'gecerlilik': '2031-01-01'},
         'kan_grubu': {'grup': 'A Rh+', 'riza': True}, 'saglik_muayenesi': {'son': '2026-01-10', 'gecerlilik': '2031-01-10'}, 'renk_testi': '2026-02-01', 'gorme_testi': '2026-02-02',
         'isg_egitimleri': [{'ad': 'Temel İSG eğitimi', 'sure': '8 saat', 'alinis': '2026-01-12', 'tekrar': '2029-01-12'}]}
    a.hk[SUB] = {'alan': {k: {'deger': v, 'version': 1} for k, v in d.items()}, 'belge': {}}
    return d


def dosya(ad='belge.pdf', veri=None):
    return {'name': ad, 'mimeType': 'application/pdf', 'buffer': veri or ho.pdf()}


def yeni_kisi(t):
    a = pf.PersonelApi(kendi='yonetici')
    a.hassas = TAM
    tc, iban = ho.tc(), ho.iban()
    p = t.ac(a, LISTE)
    p.get_by_role('button', name='İlk personeli ekle').click()
    kisi_doldur(p, a)
    adim(p, 1)
    p.wait_for_selector('#np-tc:not([disabled]), button:has-text("Göster ve düzenle")')
    p.get_by_role('button', name='Göster ve düzenle').click()
    assert not a.goruntuleme  # kayıt yokken görüntüleme de yok
    kaydet(p)
    p.wait_for_selector('text=Kaydedilmedi. Eksik veya hatalı alan var: Kimlik.')
    p.fill('#np-tc', tc[:-1] + str((int(tc[-1]) + 1) % 10))
    kaydet(p)
    p.wait_for_selector('text=TC kimlik no geçersiz')
    assert not a.yazmalar
    p.fill('#np-tc', tc)
    p.select_option('#np-engel', 'yok')
    cek(p, '01-form-kimlik')
    assert not p.locator('#np-askerlik').count() and not p.locator('#np-izinBitis').count()  # kadın, T.C.
    adim(p, 3)
    assert p.input_value('#np-haftalik') == '45'
    doldur(p, haftalik='46', meslek='4321', beden='M', ayak='38')
    kaydet(p)
    p.wait_for_selector('text=Haftalık süre 1–45 saat olmalıdır.')
    doldur(p, haftalik='22,5')
    cek(p, '02-form-gorev')
    adim(p, 4)
    for _ in range(2):
        p.get_by_role('button', name='Göster ve düzenle').first.click()
    p.fill('#np-brut', '45.000,50')
    p.fill('#np-iban', iban)
    cek(p, '03-form-ucret')
    adim(p, 5)
    doldur(p, ogrenim='lisans', okul='Örnek Bölüm, 2016')
    p.get_by_role('button', name='Dil ekle').click()
    doldur(p, diller__0__dil='İngilizce', diller__0__sev='B2')
    p.get_by_role('button', name='Eğitim ekle').click()
    doldur(p, egt__0__ad='Forklift operatörlüğü', egt__0__tarih='2024-03-01')
    cek(p, '04-form-ogrenim')
    adim(p, 6)
    assert p.locator('#np-kanRiza').is_disabled()
    p.select_option('#np-kan', 'A Rh+')
    p.select_option('#np-kanRiza', 'Hayır')
    kaydet(p)
    p.wait_for_selector('text=Kan grubu yalnız açık rıza alındıysa kaydedilir.')
    p.select_option('#np-kanRiza', 'Evet')
    p.fill('#np-muaSon', '2026-01-10')
    assert p.eval_on_selector('#np-muaYen', 'e => e.value') == '2031-01-10'
    p.get_by_role('button', name='İSG eğitimi ekle').click()
    doldur(p, isg__0__ad='Temel İSG eğitimi', isg__0__sure='8 saat', isg__0__a='2026-01-12')
    cek(p, '05-form-saglik')
    adim(p, 7)
    doldur(p, pasNo='u0000 0000', pasG='2031-01-01', saha='uygun')
    adim(p, 9)
    assert '0 / 10 zorunlu belge' in p.get_by_role('dialog').inner_text()
    p.set_input_files('#np-bl-diploma', dosya('sahte.pdf', b'bu bir pdf degil'))
    p.wait_for_selector('.nwbody [role=alert]')
    p.set_input_files('#np-bl-diploma', dosya('diploma.pdf'))
    p.wait_for_selector('text=1 / 10 zorunlu belge teslim alındı')
    cek(p, '06-form-belgeler')
    assert not a.yazmalar
    a.zorla[('PUT', '/admin/hr/people/yeni-1/hassas/iban')] = 503
    kaydet(p)
    p.wait_for_selector('text=Servis hazır değil')
    kalan = lambda: [y for y in yollar(a) if 'hassas' in y]
    n = len(a.yazmalar)
    assert not [y for y in a.yazmalar if 'RED' in y]
    a.zorla.clear()
    kaydet(p)
    p.wait_for_selector('.pkart h2:has-text("Hana Sato")')
    assert [y for y in yollar(a)[n:]] == ['PUT /admin/hr/people/yeni-1/hassas/iban'], yollar(a)[n:]  # yalnız yazılamayan alan yeniden gider
    k = {x: v['deger'] for x, v in a.hk['yeni-1']['alan'].items()}
    assert k == {'tc_kimlik_no': tc, 'engellilik': 'yok', 'ucret_brut': k['ucret_brut'], 'iban': iban, 'kan_grubu': {'grup': 'A Rh+', 'riza': True}, 'saglik_muayenesi': {'son': '2026-01-10', 'gecerlilik': '2031-01-10'},
                 'isg_egitimleri': [{'ad': 'Temel İSG eğitimi', 'sure': '8 saat', 'alinis': '2026-01-12', 'tekrar': None}], 'pasaport': {'no': 'U00000000', 'gecerlilik': '2031-01-01'}}, sorted(k)
    assert str(k['ucret_brut']) == '45000.50'
    assert [b['tur'] for b in a.hk['yeni-1']['belge'].values()] == ['diploma'] and len([y for y in kalan() if 'belge' in y]) == 1
    d = [y for y in a.yazmalar if y[1].endswith('/detail')][0][2]['detail']
    assert (d['weekly_hours'], d['sgk_code'], d['insurance_type'], d['clothing_size'], d['shoe_size'], d['education_level'], d['field_suitability'], d['military_status']) == ('22.5', '4321', '4a', 'M', '38', 'lisans', 'uygun', None)
    assert d['languages'] == [{'name': 'İngilizce', 'level': 'B2', 'document': ''}] and d['trainings'] == [{'name': 'Forklift operatörlüğü', 'provider': '', 'taken': '2024-03-01', 'until': None}]
    govde = p.content()
    assert tc not in govde and iban not in govde and not a.goruntuleme
    depo_bos(p)


def liste_ve_duzenleme(t):
    a = pf.PersonelApi(gf.KISILER)
    a.hassas = TAM
    d = kayitli(a)
    p = t.ac(a, LISTE)
    p.locator('.row.plg', has_text='Sora Mori').first.click()
    p.wait_for_selector('.pkart h2:has-text("Sora Mori")')
    p.get_by_role('button', name='Kapat').click()
    p.get_by_role('tab', name='Temel').first.click()
    p.wait_for_selector('[role=tabpanel] >> text=•••••••' + d['tc_kimlik_no'][-4:])
    assert not a.goruntuleme and d['tc_kimlik_no'] not in p.content()
    cek(p, '07-liste-temel')
    p.locator('[role=tabpanel]').get_by_role('button', name=re.compile('Göster')).first.click()
    p.wait_for_selector('text=' + d['tc_kimlik_no'])
    assert a.goruntuleme == [(SUB, 'tc_kimlik_no')]
    p.get_by_role('tab', name='Ücret').click()
    assert d['tc_kimlik_no'] not in p.content()
    p.locator('[role=tabpanel]').get_by_role('button', name=re.compile('Göster')).first.click()
    p.wait_for_selector('text=45.000')
    cek(p, '08-liste-ucret')
    p.get_by_role('tab', name='Sağlık ve İSG').click()
    cek(p, '09-liste-saglik')
    # Belgeler: yükle, indir, onaylı sil
    p.get_by_role('tab', name=re.compile('^Belgeler')).click()
    p.set_input_files('#bl-kimlik', dosya('kimlik.pdf'))
    p.wait_for_selector('text=1 / 10 tamam')
    cek(p, '10-liste-belgeler')
    with p.expect_download() as i:
        p.get_by_role('button', name=re.compile(': indir$')).click()
    assert Path(i.value.path()).read_bytes() == ho.pdf() and a.goruntuleme[-1] == (SUB, 'belge:kimlik')
    p.get_by_role('button', name=re.compile(': Sil$')).click()
    assert len(a.hk[SUB]['belge']) == 1
    p.get_by_role('button', name=re.compile(': Silmeyi onayla$')).click()
    p.wait_for_selector('text=0 / 10 tamam')
    assert not a.hk[SUB]['belge']
    # Düzenleme: dokunulmayan alan gönderilmez, yalnız açıp gizlemek de yazma değildir.
    a.goruntuleme.clear()
    a.yazmalar.clear()
    p.evaluate("location.hash='#duzenle=%s&adim=0'" % SUB)
    p.reload()
    p.wait_for_selector('#np-ad')
    p.get_by_role('button', name='Göster ve düzenle').first.click()
    p.wait_for_selector('input#np-tc')
    assert p.input_value('#np-tc') == d['tc_kimlik_no']
    p.get_by_role('dialog').get_by_role('button', name='Gizle', exact=True).first.click()
    assert d['tc_kimlik_no'] not in p.content()
    adim(p, 4)
    p.get_by_role('button', name='Göster ve düzenle').first.click()
    p.wait_for_selector('input#np-brut')
    assert p.input_value('#np-brut').startswith('45.000')
    p.fill('#np-brut', '50000')
    assert a.goruntuleme == [(SUB, 'tc_kimlik_no'), (SUB, 'ucret_brut')]
    a.hk[SUB]['alan']['ucret_brut']['version'] = 2  # başka biri değiştirdi
    kaydet(p)
    p.wait_for_selector('text=Yeniden kaydederseniz sizin girdiğiniz geçerli olur.')
    assert a.hk[SUB]['alan']['ucret_brut']['version'] == 2
    cek(p, '11-cakisma')
    kaydet(p)
    p.wait_for_selector('.pkart h2:has-text("Sora Mori")')
    assert str(a.hk[SUB]['alan']['ucret_brut']['deger']) == '50000.00'
    assert [y for y in yollar(a) if 'hassas' in y] == ['PUT /admin/hr/people/kisi-4/hassas/ucret_brut'] * 2, yollar(a)
    depo_bos(p)


def kart(t):
    a = pf.PersonelApi(gf.KISILER)
    a.hassas = TAM
    d = kayitli(a)
    p = t.ac(a, KART)
    p.select_option('#pk-kisi', SUB)
    p.wait_for_selector('.pkart h2:has-text("Sora Mori")')
    k, goster = p.locator('.pkart'), lambda: p.locator('.pkart').get_by_role('button', name=re.compile('Göster$'))
    p.locator('.sk').nth(0).click()
    goster().first.click()
    p.wait_for_selector('.pkart >> text=' + d['tc_kimlik_no'])
    cek(p, '12-kart-kimlik')
    p.locator('.sk').nth(3).click()
    assert d['tc_kimlik_no'] not in p.content() and '45.000' not in k.inner_text()
    goster().click()
    p.wait_for_selector('.pkart >> text=45.000')
    cek(p, '13-kart-ucret')
    p.locator('.sk').nth(4).click()
    cek(p, '14-kart-egitim')
    p.locator('.sk').nth(5).click()
    assert 'A Rh+' not in k.inner_text()
    a.goruntuleme.clear()
    goster().click()
    p.wait_for_selector('.pkart >> text=A Rh+')
    p.wait_for_selector('.pkart >> text=Temel İSG eğitimi')
    assert sorted(x[1] for x in a.goruntuleme) == ['gorme_testi', 'isg_egitimleri', 'kan_grubu', 'renk_testi', 'saglik_muayenesi']
    cek(p, '15-kart-saglik')
    k.get_by_role('button', name=re.compile('Gizle$')).click()
    assert 'A Rh+' not in k.inner_text()
    p.locator('.sk').nth(6).click()
    cek(p, '16-kart-saha')
    p.locator('.sk').nth(8).click()
    assert 'Yüklenmiş belge yok.' in k.inner_text()
    cek(p, '17-kart-belge')
    assert not a.yazmalar
    # Karne: kimlikte yalnız maske, sağlıkta istenince değer.
    p = t.ac(a, KARNE + '#kisi=' + SUB)
    p.wait_for_selector('[role=tab]:has-text("Sağlık ve İSG")')
    assert d['tc_kimlik_no'] not in p.content() and '•••••••' + d['tc_kimlik_no'][-4:] in p.inner_text('body')
    cek(p, '18-karne-kimlik')
    a.goruntuleme.clear()
    p.get_by_role('tab', name='Sağlık ve İSG', exact=True).click()
    p.get_by_role('button', name='Göster', exact=True).click()
    p.wait_for_selector('text=10.01.2031')
    assert sorted(x[1] for x in a.goruntuleme) == ['isg_egitimleri', 'saglik_muayenesi']
    cek(p, '19-karne-saglik')
    p.get_by_role('tab', name='Belgeler', exact=True).click()
    p.wait_for_selector('text=0 / 10 tamam')
    depo_bos(p)


def saglik_izni_yok(t):
    a = pf.PersonelApi(gf.KISILER)
    a.hassas = SAGLIKSIZ
    kayitli(a)
    p = t.ac(a, LISTE + '#duzenle=%s&adim=0' % SUB)
    p.wait_for_selector('#np-ad')
    assert p.locator('#np-engel').is_disabled()
    adim(p, 6)
    assert 'Sağlık ve İSG adımı kilitli.' in p.get_by_role('dialog').inner_text()
    cek(p, '20-saglik-kilitli')
    adim(p, 9)
    x = p.get_by_role('dialog').inner_text()
    assert '0 / 9 zorunlu belge' in x and 'Sağlık raporu' not in x
    # Anahtar yoksa bölüm nedenini söyler, ekranın kalanı çalışır.
    a.hassas = 'Hassas veri anahtarı tanımlı değil'
    p = t.ac(a, KART + '#kisi=' + SUB)
    p.wait_for_selector('.pkart h2:has-text("Sora Mori")')
    p.locator('.sk').nth(3).click()
    assert 'Hassas veri anahtarı tanımlı değil' in p.inner_text('.pkart')
    # 390 piksel
    a.hassas = TAM
    for yol, n in ((LISTE + '#duzenle=%s&adim=8' % SUB, 'belge'), (KART + '#kisi=' + SUB, 'kart')):
        p = t.ac(a, yol, 390, 844)
        p.wait_for_selector('.nwbody li, .pkart h2')
        if n == 'kart':
            p.locator('.sk').nth(5).click()
        assert p.evaluate('document.documentElement.scrollWidth') <= 391, n
        cek(p, '21-mobil-' + n)


def main():
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])
        t = Dizi(b)
        for f in (yeni_kisi, liste_ve_duzenleme, kart, saglik_izni_yok):
            f(t)
            for c in b.contexts:
                c.close()
        b.close()
        assert not t.hata, json.dumps(t.hata, ensure_ascii=False)
    print('PASS')


if __name__ == '__main__':
    main()
