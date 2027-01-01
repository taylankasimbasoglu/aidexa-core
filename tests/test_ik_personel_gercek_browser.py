"""EXA-121 · Personel Listesi, Yeni personel formu ve Personel kartı gerçek veriyle (sentetik yönetici API'si, gerçek CSP).

Boş liste, ilk kişinin eklenmesi (istek sırası ve gövdeleri), kısmi hata, yanıtı kaybolan yazma, yinelemesiz yeniden deneme,
düzenleme ve kariyer hareketi, çakışma, yetkisiz oturum, kendi kaydı, kapalı alanlar, tarayıcı deposu, zararlı metin, 390 piksel.
Yazma gövdeleri sunucunun gerçek doğrulayıcılarından geçer.
"""
import json
import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import ik_gercek_fixture as gf  # noqa: E402
import ik_personel_fixture as pf  # noqa: E402
import insan_kaynaklari_fixture as fx  # noqa: E402
from playwright.sync_api import expect, sync_playwright  # noqa: E402
from test_ik_organizasyon_gercek_browser import ESKI, ORNEK, Dizi  # noqa: E402

LISTE, YENI, KART = ('/insan-kaynaklari/' + a for a in ('personel-listesi', 'yeni-personel', 'personel-karti'))
KAPALI = 'Henüz sunucuya kaydedilmiyor'
BUGUN = gf.today().isoformat()
GORSEL = sys.argv[2] if __name__ == '__main__' and '--gorsel' in sys.argv else ''


def cek(p, ad):
    if GORSEL:
        p.wait_for_timeout(150)
        p.screenshot(path='%s/%s.png' % (GORSEL, ad))


def adim(p, n):
    p.locator('[aria-label="Form adımları"] button').nth(n - 1).click()
    p.wait_for_selector('text=%d / 10 · ' % n)


def doldur(p, **k):
    for a, v in k.items():
        e = p.locator('#np-' + a.replace('__', '-'))
        if e.evaluate('e=>e.tagName') == 'SELECT':
            e.select_option(v)
        else:
            e.fill(v)


def kisi_doldur(p, a, sub='yeni-1', birim='IKM', unvan='İnsan Kaynakları Yöneticisi'):
    p.wait_for_selector('#np-sub option[value="%s"]' % sub, state='attached')
    doldur(p, sub=sub, dogum='1994-05-06', cins='kadin')
    adim(p, 2)
    doldur(p, tel='+90 500 000 00 00', eposta='ad.soyad@aidexa.example', adres='Örnek Mah. No: 1', acil__0__ad='Rin Sato', acil__0__tel='0500 111 00 00', acil__0__sehir='Antalya')
    adim(p, 3)
    doldur(p, unit=a.b(birim)['id'])
    doldur(p, unv__0__id=a.unvan(unvan)['id'], giris='2026-01-05')


def kaydet(p):
    p.get_by_role('button', name=re.compile('^(Personeli|Değişiklikleri) kaydet$')).click()


def yollar(a):
    return [re.sub(r'[0-9a-f]{8}-[0-9a-f-]{27}', '*', y[0] + ' ' + y[1]) for y in a.yazmalar]


def depo_bos(p):
    assert p.evaluate('Object.keys(localStorage).filter(k => !k.startsWith("aidexa-zil-")).length + sessionStorage.length') == 0


def bos_ve_ilk_kisi(t):
    a = pf.PersonelApi(kendi='yonetici')
    p = t.ac(a, LISTE)
    p.wait_for_selector('text=Henüz personel kaydı yok')
    metin = p.inner_text('body')
    assert not any(x in metin for x in ORNEK) and not p.locator('.bky-ornek-veri').count() and 'Rol önizleme' not in metin
    cek(p, '01-bos-liste')
    p.get_by_role('button', name='İlk personeli ekle').click()
    p.wait_for_selector('#np-sub option[value="yeni-1"]', state='attached')
    # Zorunlu alanlar boşken hiçbir istek gitmez.
    kaydet(p)
    p.wait_for_selector('text=Kaydedilmedi. Eksik veya hatalı alan var: Kimlik, İletişim ve acil durum, Görev.')
    assert not a.yazmalar
    kisi_doldur(p, a)
    expect(p.locator('#np-sicil')).to_have_value('P0034001')
    doldur(p, ctype='deneme')
    assert p.eval_on_selector('#np-denemeBitis', 'e => e.value') == '2026-03-05'
    doldur(p, arac='evet', yer='ofis')
    cek(p, '02-form-gorev')
    adim(p, 2)
    p.get_by_role('button', name=re.compile('Kayıt ekle')).click()
    doldur(p, aile__0__name='Riku Sato', aile__0__kind='child', aile__0__tur='birth', aile__0__tarih='2999-04-30')
    kaydet(p)
    p.wait_for_selector('text=Tarih 1900 yılından önce ve bugünden sonra olamaz.')
    doldur(p, aile__0__tarih='2016-04-30')
    adim(p, 5)
    p.get_by_role('button', name=re.compile('Deneyim ekle')).click()
    doldur(p, den__0__title='Uzman', den__0__company='Örnek Lojistik', den__0__starts='2018-01-01', den__0__ends='2020-12-31')
    adim(p, 7)
    p.get_by_role('button', name=re.compile('Ehliyet sınıfı ekle')).click()
    doldur(p, ehl__0__sinif='B', ehl__0__alinis='2015-06-01', ehlG='2030-06-01', gS='hayir', psiT='2025-01-01', psiG='2030-01-01', psiS='uygun')
    cek(p, '03-form-ehliyet')
    adim(p, 8)
    p.set_input_files('#np-foto', {'name': 'kucuk.jpg', 'mimeType': 'image/jpeg', 'buffer': pf.foto(300, 360)})
    p.wait_for_selector('text=en az 600×720 piksel olmalı')
    p.set_input_files('#np-foto', {'name': 'vesikalik.jpg', 'mimeType': 'image/jpeg', 'buffer': pf.FOTO})
    p.wait_for_selector('text=Seçilen: vesikalik.jpg')
    cek(p, '04-form-fotograf')
    assert not a.yazmalar
    kaydet(p)
    p.wait_for_selector('text=Hana Sato personel kaydına eklendi.')
    p.wait_for_selector('.pkart h2:has-text("Hana Sato")')
    assert yollar(a) == ['PUT /admin/people/yeni-1', 'PUT /admin/hr/people/yeni-1/detail', 'PUT /admin/hr/people/yeni-1/photo', 'PUT /admin/hr/people/yeni-1/vehicle',
                         'PUT /admin/hr/people/yeni-1/experience/*', 'PUT /admin/people/yeni-1/family/*'], yollar(a)
    assert a.yazmalar[0][2] == {'first': 'Hana', 'last': 'Sato', 'title': 'İnsan Kaynakları Yöneticisi', 'unitId': a.b('IKM')['id'], 'start': '2026-01-05', 'type': 'staff', 'active': True, 'version': None,
                                'registryNo': 'P0034001', 'titleIds': [a.unvan('İnsan Kaynakları Yöneticisi')['id']], 'hazardClass': None, 'vehicleUse': True}
    d = a.yazmalar[1][2]
    assert d['detail']['nationality'] == 'Türkiye' and d['detail']['emergency_contacts'] == [{'name': 'Rin Sato', 'relation': 'Eş', 'phone': '0500 111 00 00', 'city': 'Antalya'}], d['detail']
    assert d['version'] is None and (d['detail']['contract_type'], d['detail']['probation_end'], d['detail']['contract_end']) == ('belirsiz', '2026-03-05', None)
    assert a.yazmalar[3][2] == {'version': None, 'license': {'until': '2030-06-01', 'classes': [{'class': 'B', 'issued': '2015-06-01'}]}, 'src': [], 'psycho': {'date': '2025-01-01', 'until': '2030-01-01', 'suitable': True},
                                'required': {'license': True, 'src': False, 'psycho': True}, 'manual': None}
    assert a.yazmalar[5][2] == {'version': None, 'record': {'name': 'Riku Sato', 'kind': 'child', 'event': 'birth', 'date': '2016-04-30'}}
    cek(p, '05-yeni-kart')
    p.get_by_role('button', name='Ehliyet, SRC ve saha').click()
    assert '01.06.2030' in p.inner_text('.pkart')
    p.get_by_role('button', name='Kapat').click()
    assert p.locator('.row.plg').count() == 1 and '1 / 1 kişi' in p.inner_text('body')
    p.get_by_role('tab', name='Aile ve özel günler').click()
    p.wait_for_selector('text=Riku Sato · 30.04.2016')
    for s, metin in (('Zimmet', 'Kişiye bağlı zimmet yok.'), ('Disiplin', 'Disiplin kayıtlarını yalnız İK yetkisi olan roller görür'), ('Performans', 'Henüz değerlendirme yok'), ('Ücret', 'Ücret yetkisi yok'), ('Belgeler', 'Bu bölümü göremezsiniz.'), ('Sağlık ve İSG', 'Sağlık verisi izni yok')):
        p.get_by_role('tab', name=s, exact=True).click()
        p.wait_for_selector('[role=tabpanel] >> text=' + metin)
    cek(p, '06-secili-kisi')
    # Kıdem hesabı brüt ücret ister; ücret yetkisi olmayan oturumda nedeni yazar, tutar göstermez.
    p.get_by_role('button', name='Kıdem tazminatı hesapla').click()
    p.wait_for_selector('[role=dialog][aria-label="Kıdem tazminatı hesapla"] [role=alert]')
    assert '₺' not in p.inner_text('[role=dialog][aria-label="Kıdem tazminatı hesapla"]').replace('₺ 0', '')
    p.locator('[role=dialog][aria-label="Kıdem tazminatı hesapla"] .pd-cubuk').get_by_role('button', name='Kapat').click()
    assert p.get_by_role('link', name='Çalışan Karnesi').last.get_attribute('href') == 'CalisanKarnesi.dc.html#kisi=yeni-1'
    depo_bos(p)


def kismi_hata(t):
    a = pf.PersonelApi(gf.KISILER)
    p = t.ac(a, YENI)
    assert p.locator('#np-sub option[value="kisi-0"]').count() == 0 or p.locator('#np-sub option[value="kisi-0"]').is_disabled()
    kisi_doldur(p, a)
    adim(p, 5)
    p.get_by_role('button', name=re.compile('Deneyim ekle')).click()
    doldur(p, den__0__title='Uzman', den__0__company='Örnek Lojistik', den__0__starts='2018-01-01', den__0__ends='2020-12-31')
    # Kişi yazılır ama yanıt kaybolur: sonuç bilinmiyor denir, bağlı bölümler denenmez.
    a.sonra[('PUT', '/admin/people/yeni-1')] = 'yaz-kes'
    kaydet(p)
    p.wait_for_selector('[data-sonuc] >> text=Bilinmiyor')
    p.wait_for_selector('text=Kayıt tamamlanmadı')
    assert yollar(a) == ['PUT /admin/people/yeni-1'] and p.locator('[data-sonuc] li:has-text("Önceki hata nedeniyle denenmedi.")').count() == 2
    # Yeniden kaydet: kişi sunucuda bulunur, ikinci kez yazılmaz; ayrıntı 503 alır, deneyim yazılır.
    a.zorla[('PUT', '/admin/hr/people/yeni-1/detail')] = (503, 'Servis geçici olarak kapalı')
    kaydet(p)
    p.wait_for_selector('[data-sonuc] li:has-text("Yazılamadı"):has-text("Servis geçici olarak kapalı")')
    assert 'Kayıt tamamlanmadı' in p.inner_text('[role=dialog]') and p.input_value('#np-den-0-company') == 'Örnek Lojistik'
    assert yollar(a)[1:] == ['PUT /admin/hr/people/yeni-1/experience/*'], yollar(a)
    assert p.locator('[data-sonuc] li').count() == 3 and 'Birim ve unvan değişikliği' not in p.inner_text('[data-sonuc]')
    cek(p, '07-kismi-hata')
    adim(p, 1)
    assert p.locator('#np-sub').is_disabled()
    a.zorla.clear()
    kaydet(p)
    p.wait_for_selector('text=Hana Sato personel kaydına eklendi.')
    assert yollar(a)[2:] == ['PUT /admin/hr/people/yeni-1/detail']
    k = a.kisi('yeni-1')
    assert len(k['den']) == 1 and k['version'] == 1 and sum(x['subject'] == 'yeni-1' for x in a.kisiler) == 1
    # Dolu sicil: sunucunun metni görünür, form açık kalır.
    p.get_by_role('button', name='Kapat').click()
    p.get_by_role('button', name='Yeni personel').click()
    kisi_doldur(p, a, 'yeni-2')
    expect(p.locator('#np-sicil')).to_have_value(re.compile(r'^.{8}$'))
    doldur(p, sicil='P0034001')
    kaydet(p)
    p.wait_for_selector('[data-sonuc] >> text=Bu sicil numarası daha önce kullanıldı')
    assert not a.kisi('yeni-2') and p.input_value('#np-sicil') == 'P0034001'
    depo_bos(p)


def dizin_hatasi(t):
    a = pf.PersonelApi(gf.KISILER)
    a.zorla['/admin/directory-users'] = (502, 'Yönetim dizinine şu anda ulaşılamıyor')
    p = t.ac(a, YENI)
    p.wait_for_selector('text=Yönetim dizinine şu anda ulaşılamıyor')
    a.zorla.clear()
    p.get_by_role('dialog').get_by_role('button', name=re.compile('Yeniden dene')).click()
    p.wait_for_selector('#np-sub option[value="yeni-1"]', state='attached')
    assert p.locator('#np-sub option[value="kisi-0"]').is_disabled()


def duzenleme(t):
    a = pf.PersonelApi(gf.KISILER)
    a.kisi('kisi-3')['detay'] = dict(dict.fromkeys(pf.FIELDS), gender='kadin', group_start='2019-05-01', contract_type='belirsiz', version=4)
    p = t.ac(a, LISTE)
    p.get_by_role('listitem').filter(has_text='Yui Nakamura').click()
    p.wait_for_selector('.pkart h2:has-text("Yui Nakamura")')
    p.get_by_role('button', name='İletişim ve acil durum').click()
    p.locator('.pkart').get_by_role('button', name='Düzenle').first.click()
    p.wait_for_selector('text=2 / 10 · ')
    doldur(p, tel='0500 222 00 00')
    kaydet(p)
    p.wait_for_selector('text=Yui Nakamura kaydı güncellendi.')
    # Yalnız dokunulan bölüm yazılır; formda görünmeyen alan korunur.
    assert yollar(a) == ['PUT /admin/hr/people/kisi-3/detail']
    d = a.yazmalar[0][2]
    assert d['version'] == 4 and d['detail']['mobile'] == '0500 222 00 00' and d['detail']['group_start'] == '2019-05-01'
    # Birim değişikliği kariyer hareketi olarak yazılır; elle amir atanır.
    p.locator('.pkart .sk', has_text='Görev').first.click()
    p.locator('.pkart').get_by_role('button', name='Düzenle').first.click()
    p.wait_for_selector('#np-unit')
    a.yazmalar.clear()
    doldur(p, unit=a.b('BTM')['id'])
    kaydet(p)
    p.wait_for_selector('text=Değişiklik türünü seçin.')
    assert not a.yazmalar
    doldur(p, hTur='nakil', hNed='Yeni görev yeri', hBelge='2026/14', amir='kisi-1')
    kaydet(p)
    p.wait_for_selector('text=Elle amir atamasında gerekçe zorunludur.')
    doldur(p, amirNed='Proje süresince')
    cek(p, '08-hareket')
    kaydet(p)
    p.wait_for_selector('text=Yui Nakamura kaydı güncellendi.')
    assert yollar(a) == ['PUT /admin/hr/people/kisi-3/movements/*', 'PUT /admin/hr/people/kisi-3/manager'], yollar(a)
    h = a.yazmalar[0][2]
    assert (h['kind'], h['effective'], h['unitId'], h['documentNo']) == ('nakil', BUGUN, a.b('BTM')['id'], '2026/14') and len(h['titleIds']) == 2
    p.get_by_role('button', name='Görev geçmişi ve ayrılış').click()
    assert 'İdari İşler Müdürlüğü → Bilgi Teknolojileri Müdürlüğü' in p.inner_text('.pkart')
    cek(p, '09-gorev-gecmisi')
    # Kişi kartı açıkken başkası değiştirdi: üzerine habersiz yazılmaz.
    p.locator('.pkart .sk', has_text='İletişim').click()
    p.locator('.pkart').get_by_role('button', name='Düzenle').first.click()
    p.wait_for_selector('#np-tel')
    a.yazmalar.clear()
    k = a.kisi('kisi-3')
    k['detay'].update(address='Başkasının yazdığı', version=k['detay']['version'] + 1)
    doldur(p, tel='0500 333 00 00')
    kaydet(p)
    p.wait_for_selector('[data-sonuc] li:has-text("Çakışma")')
    assert not a.yazmalar and p.input_value('#np-tel') == '0500 333 00 00'
    cek(p, '10-cakisma')
    p.get_by_role('button', name='Vazgeç').click()
    # Kapatılan formun yerine kart döner. Okuma ile yazma arasında değişen kayıt: sunucunun 409 metni görünür.
    p.locator('.pkart').get_by_role('button', name='Düzenle').first.click()
    p.wait_for_selector('#np-ad')
    adim(p, 2)
    assert p.input_value('#np-adres') == 'Başkasının yazdığı'
    a.zorla[('PUT', '/admin/hr/people/kisi-3/detail')] = (409, 'Kayıt değişti. Güncel bilgiyi yeniden alın.')
    doldur(p, tel='0500 444 00 00')
    kaydet(p)
    p.wait_for_selector('[data-sonuc] >> text=Kayıt değişti. Güncel bilgiyi yeniden alın.')
    a.zorla.clear()
    kaydet(p)
    p.wait_for_selector('text=Yui Nakamura kaydı güncellendi.')
    assert k['detay']['mobile'] == '0500 444 00 00' and k['detay']['address'] == 'Başkasının yazdığı'
    depo_bos(p)


def ozel_gun_acil_uyruk(t):
    a = pf.PersonelApi(gf.KISILER)
    k, eski = a.kisi('kisi-3'), gf.kimlik('aile-eski')
    ilk = dict(name='Rin', relation='Eş', phone='0500 111 00 00', city='')
    k['detay'] = dict(dict.fromkeys(pf.FIELDS), nationality='T.C.', emergency_contacts=[ilk], version=1)
    k['aile'] = {eski: dict(name='Yıl dönümü', kind='marriage', event='marriage', year=None, month=11, day=19)}
    p = t.ac(a, LISTE + '#duzenle=kisi-3&adim=1')
    p.wait_for_selector('#np-acil-0-ad')
    # Yılı bilinmeyen eski kayıt kendi hâliyle durur, yıl uydurulmaz; dokunulmazsa kaydı engellemez.
    assert p.input_value('#np-aile-0-tarih') == '' and p.input_value('#np-aile-0-tur') == 'marriage' and p.input_value('#np-aile-0-kind') == 'spouse' and 'Kayıtlı gün: 19 Kasım' in p.inner_text('body')
    p.get_by_role('button', name=re.compile('Kişi ekle')).click()
    kaydet(p)
    p.wait_for_selector('text=Ad soyad yazın veya satırı silin.')
    doldur(p, acil__1__ad='Mio Sato', acil__1__yak='Kardeş', acil__1__tel='abc', acil__1__sehir='İzmir')
    kaydet(p)
    p.wait_for_selector('text=Yalnız rakam yazın')
    doldur(p, acil__1__tel='0500 222 00 00')
    for i, (ad, yak, tur, g) in enumerate((('Riku', 'child', 'birth', '2016-12-11'), ('Aki', 'other', 'death', '2019-03-05')), 1):
        p.get_by_role('button', name=re.compile('Kayıt ekle')).click()
        doldur(p, **{'aile__%d__name' % i: ad, 'aile__%d__kind' % i: yak, 'aile__%d__tur' % i: tur, 'aile__%d__tarih' % i: g})
    cek(p, '12-ozel-gun-acil')
    kaydet(p)
    p.wait_for_selector('text=Yui Nakamura kaydı güncellendi.')
    assert yollar(a) == ['PUT /admin/hr/people/kisi-3/detail'] + ['PUT /admin/people/kisi-3/family/*'] * 2, yollar(a)
    d = a.yazmalar[0][2]['detail']
    assert d['emergency_contacts'] == [ilk, dict(name='Mio Sato', relation='Kardeş', phone='0500 222 00 00', city='İzmir')], d
    assert sorted((y[2]['record']['kind'], y[2]['record']['event'], y[2]['record']['date']) for y in a.yazmalar[1:]) == [('child', 'birth', '2016-12-11'), ('other', 'death', '2019-03-05')]
    p.get_by_role('button', name='İletişim ve acil durum').click()
    m = p.inner_text('.pkart')
    assert re.search(r'Mio Sato\s+Kardeş\s+0500 222 00 00\s+İzmir', m), m
    p.get_by_role('button', name='Aile ve özel günler').click()
    m = p.inner_text('.pkart')
    assert '11.12.2016' in m and '05.03.2019' in m and '19 Kasım' in m and 'Vefat günü' in m, m
    # Eski kayda dokunulursa yıl istenir.
    p.locator('.pkart').get_by_role('button', name='Düzenle').first.click()
    p.wait_for_selector('[aria-label="Form adımları"]')
    adim(p, 2)
    sira = [i for i in range(3) if p.input_value('#np-aile-%d-tarih' % i) == ''][0]
    doldur(p, **{'aile__%d__name' % sira: 'Evliliğimiz'})
    kaydet(p)
    p.wait_for_selector('text=Tarihi gün, ay ve yılıyla girin.')
    # Uyruk: Türkiye başta, liste alfabetik, yazdıkça süzülür; yarım yazı kaydedilmez.
    adim(p, 1)
    u, l = p.locator('#np-uyruk'), p.locator('#np-uyruk-liste [role=option]')
    assert u.input_value() == 'Türkiye'
    u.click()
    adlar = l.all_inner_texts()
    assert adlar[:2] == ['Türkiye', 'Afganistan'] and len(adlar) == len(set(adlar)) == 198, adlar[:3]
    assert l.nth(0).get_attribute('aria-selected') == 'true'
    for yazi in ('Sur', 'sur', 'SUR'):
        u.fill(yazi)
        assert l.all_inner_texts() == ['Surinam', 'Suriye'], l.all_inner_texts()
    cek(p, '13-uyruk')
    u.fill('ISP')
    assert l.all_inner_texts() == ['İspanya']
    u.fill('ispanya')
    assert l.all_inner_texts() == ['İspanya']
    u.fill('xyz')
    p.wait_for_selector('text=Eşleşen ülke yok.')
    u.press('Escape')
    assert u.input_value() == 'Türkiye' and p.locator('#np-uyruk').is_visible() and not l.count()
    u.press('ArrowDown')
    u.fill('sur')
    u.press('ArrowDown')
    u.press('Enter')
    assert u.input_value() == 'Suriye' and not l.count()
    p.wait_for_selector('#np-izinBitis')
    u.click()
    u.fill('türk')
    l.first.click()
    assert u.input_value() == 'Türkiye' and not p.locator('#np-izinBitis').count()
    depo_bos(p)


def pasif_deneyim_amir(t):
    a = pf.PersonelApi(gf.KISILER)
    k = a.kisi('kisi-1')
    uid = gf.kimlik('deneyim')
    k.update(amir=dict(manager_subject='kisi-2', starts='2026-01-01', reason='Geçici'), den={uid: dict(title='Uzman', company='Eski Firma', sector='', starts='2015-01-01', ends='2018-01-01', version=3)})
    p = t.ac(a, LISTE + '#duzenle=kisi-1&adim=4')
    p.wait_for_selector('#np-den-0-company')
    p.get_by_role('button', name=re.compile('1. iş: Sil')).click()
    adim(p, 3)
    doldur(p, unit=a.b('BTM')['id'], hTur='nakil', hNed='Son görev yeri', amir='', aktif='hayir', ayrTar='2026-11-30', ayrNed='İstifa')
    kaydet(p)
    p.wait_for_selector('text=Ren Kobayashi kaydı güncellendi.')
    assert yollar(a) == ['PUT /admin/hr/people/kisi-1/detail', 'PUT /admin/hr/people/kisi-1/movements/*', 'PUT /admin/hr/people/kisi-1/manager', 'DELETE /admin/hr/people/kisi-1/experience/*',
                         'PUT /admin/people/kisi-1'], yollar(a)  # pasife alma en sonda: sunucu pasif kişiye hareket yazmaz
    assert a.yazmalar[4][2]['active'] is False and a.yazmalar[2][2]['managerSubject'] is None and a.yazmalar[3][2] == {'version': 3} and k['birim'] == 'BTM' and not k['active']
    p.get_by_role('button', name='Kapat').click()
    p.get_by_role('button', name=re.compile('^Ayrılan')).click()
    assert 'Ren Kobayashi' in p.inner_text('[aria-label="Personel"][role=list]')


def yetki(t):
    a = pf.PersonelApi(gf.KISILER)
    for z, metin in ((401, 'Oturumunuz sona ermiş'), (403, 'Yönetici doğrulaması gerekiyor'), (503, 'Kayıtlar alınamadı')):
        for yol in (LISTE, YENI, KART):
            a.zorla = {'/admin/hr/people': z}
            p = t.ac(a, yol, bekle='#bky-durum [role=alert]')
            assert metin in p.inner_text('#bky-durum') and 'Aiko' not in p.inner_text('body') and not any(x in p.inner_text('body') for x in ORNEK[:4])
            p.context.close()
    # İK yöneticisi kendi kaydını değiştiremez: sunucunun açıklaması görünür, kalan bölümler denenmez.
    a.zorla = {}
    p = t.ac(a, LISTE + '#duzenle=kisi-0&adim=1')
    p.wait_for_selector('#np-tel')
    doldur(p, tel='0500 000 00 11')
    p.get_by_role('button', name=re.compile('Kayıt ekle')).click()
    doldur(p, aile__0__name='Mio', aile__0__kind='child', aile__0__tur='birth', aile__0__tarih='2016-01-01')
    kaydet(p)
    p.wait_for_selector('[data-sonuc] >> text=Kendi kaydınızı buradan değiştiremezsiniz')
    assert len(a.yazmalar) == 1 and p.input_value('#np-tel') == '0500 000 00 11' and p.locator('[data-sonuc] li').count() == 2
    cek(p, '11-kendi-kaydi')
    # Yazma sırasında doğrulama süresi dolar.
    p = t.ac(a, LISTE + '#duzenle=kisi-1&adim=1')
    p.wait_for_selector('#np-tel')
    doldur(p, tel='0500 000 00 12')
    a.zorla[('PUT', '/admin/hr/people/kisi-1/detail')] = 401
    kaydet(p)
    p.wait_for_selector('[data-sonuc] >> text=Oturumunuz sona ermiş')
    assert p.input_value('#np-tel') == '0500 000 00 12'
    # Tek kişinin kaydı alınamazsa form boş bilgiyle açılmaz.
    a.zorla = {'/admin/hr/people/kisi-1/vehicle': 503}
    p = t.ac(a, LISTE + '#duzenle=kisi-1')
    p.wait_for_selector('text=Personel kaydı alınamadı')
    assert not p.locator('#np-ad').count() and p.get_by_role('button', name='Değişiklikleri kaydet').is_disabled()


def kapali_alanlar(t):
    a = pf.PersonelApi(gf.KISILER)
    p = t.ac(a, YENI)
    # Görev yetkisi olmayan İK: hassas alanlar kilitli, geri kalan her alan açıktır.
    for n in range(1, 11):
        adim(p, n)
        g = p.get_by_role('dialog')
        for k in {1: ['tc', 'engel'], 7: ['pasNo']}.get(n, []):
            e = p.locator('#np-' + k)
            assert e.is_disabled() and e.input_value() == '' and 'görev yetkisi gerekli' in e.locator('xpath=ancestor::div[contains(@class,"fld")]').inner_text(), k
        if n in (4, 6, 9):
            assert 'adımı kilitli.' in g.inner_text() and 'görev yetkisi gerekli' in g.inner_text() and not g.locator('.nwbody .grid2 .inp, .nwbody li input').count(), n
        assert KAPALI not in g.inner_text().replace('Lokasyon', ''), n
        if n == 10:
            assert '0 / 8 imzalandı' in g.inner_text() and g.locator('li select:not([disabled])').count() == 8 and not g.locator('li input:not([disabled])').count()
        if n in (1, 4, 10):
            cek(p, '12-kapali-%d' % n)
    p.get_by_role('button', name='Vazgeç').click()
    p.get_by_role('tab', name='Tanımlar').click()
    assert KAPALI not in p.inner_text('main')
    p.get_by_role('tab', name='Kadro doluluğu').click()
    p.wait_for_selector('text=İnsan Kaynakları Müdürlüğü · İnsan Kaynakları Yöneticisi')


def liste_guvenlik_mobil(t):
    a = pf.PersonelApi(gf.KISILER)
    a.kisi('kisi-4').update(foto=2, detay=dict(dict.fromkeys(pf.FIELDS), gender='erkek', birth_place='"><img src=x onerror=window.__xss=1>', probation_end='2099-01-01', version=1))
    istek = []
    p = t.ac(a, LISTE, once=ESKI)
    p.on('request', lambda r: istek.append(r.url))
    p.wait_for_selector('.row.plg')
    metin = p.inner_text('body')
    assert 'Sahte Tarayıcı Birimi' not in metin and not any(x in metin for x in ORNEK) and '7 / 7 kişi' in metin and '<img src=x' in metin
    once = p.evaluate('JSON.stringify(localStorage)')
    assert p.locator('.row.plg:has-text("Sora Mori") img').count() == 1 and 'Deneme' in p.locator('.row.plg:has-text("Sora Mori")').inner_text()
    # Süzgeçler
    p.get_by_label('Personel ara', exact=True).fill('P0034003')
    assert p.locator('.row.plg').count() == 1
    p.get_by_label('Personel ara', exact=True).fill('')
    p.get_by_role('button', name=re.compile('^Şu kişinin ekibi')).click()
    p.get_by_role('option', name=re.compile('Haruto Sato')).click()
    assert p.locator('.row.plg').count() == 4, p.locator('.row.plg').count()
    p.get_by_role('button', name='Temizle').click()
    p.get_by_role('button', name='Birime göre süz').click()
    p.get_by_role('group', name='Birim seçimi').get_by_role('button', name=re.compile('^İnsan Kaynakları Müdürlüğü')).click()
    assert p.locator('.row.plg').count() == 2
    cek(p, '13-birim-suzgeci')
    p.get_by_role('button', name='Temizle').click()
    # Fotoğraf değiştirme
    p.locator('.row.plg:has-text("Sora Mori")').click()
    p.wait_for_selector('.pkart h2:has-text("Sora Mori")')
    assert 'onerror' in p.inner_text('.pkart') and p.evaluate('window.__xss') is None
    p.get_by_role('button', name='Kapat').click()
    p.get_by_role('button', name='Fotoğraf yükle / değiştir').click()
    assert p.get_by_role('dialog').get_by_role('button', name='Kaydet').is_disabled()
    p.set_input_files('#pm-foto', {'name': 'yeni.jpg', 'mimeType': 'image/jpeg', 'buffer': pf.FOTO})
    p.wait_for_selector('text=Yakınlaştır')
    cek(p, '14-fotograf')
    p.get_by_role('dialog').get_by_role('button', name='Kaydet').click()
    p.wait_for_selector('text=Sora Mori fotoğrafı kaydedildi.')
    assert yollar(a) == ['PUT /admin/hr/people/kisi-4/photo'] and a.kisi('kisi-4')['foto'] == 3
    assert p.evaluate('JSON.stringify(localStorage)') == once and p.evaluate('sessionStorage.length') == 0 and p.evaluate('window.__xss') is None
    # Henüz örnek olan ekranlara giden adreslerde kişi bilgisi taşınmaz.
    for h in p.eval_on_selector_all('a[href]', 'l=>l.map(x=>x.href)'):
        if h == fx.BASE + '/insan-kaynaklari/CalisanKarnesi.dc.html#kisi=kisi-4':  # gerçek kayda bağlı ekran
            continue
        assert 'kisi-' not in h and '#ib=' not in h, h
    # Tek başına personel kartı
    p = t.ac(a, KART)
    p.wait_for_selector('text=Kartını görmek istediğiniz personeli seçin.')
    p.select_option('#pk-kisi', 'kisi-4')
    p.wait_for_selector('.pkart h2:has-text("Sora Mori")')
    for i in range(14):
        p.locator('.sk').nth(i).click()
        x = p.inner_text('.pkart')
        assert 'undefined' not in x and 'NaN' not in x and '[object' not in x, i
        assert KAPALI not in x, i
        if i in (9, 10):
            assert {9: 'İmza', 10: 'Kişiye bağlı zimmet yok.'}[i] in x, x[:600]
        if i in (3, 5, 8):
            assert 'görev yetkisi gerekli' in x and not p.locator('.pkart').get_by_role('button', name='Göster').count()
    p.locator('.sk').nth(1).click()
    p.get_by_role('link', name='Düzenle').click()
    p.wait_for_url('**' + LISTE + '#*')
    p.wait_for_selector('text=2 / 10 · ')
    p.wait_for_selector('#np-tel')
    # 390 piksel
    for yol, ad in ((LISTE, '15-mobil-liste'), (YENI, '16-mobil-form'), (KART + '#kisi=kisi-4', '17-mobil-kart')):
        p = t.ac(a, yol, 390, 844)
        p.wait_for_selector({LISTE: '.row.plg', YENI: '#np-sub'}.get(yol, '.pkart h2:has-text("Sora Mori")'))
        assert p.evaluate('document.documentElement.scrollWidth') <= 391, (ad, p.evaluate('document.documentElement.scrollWidth'))
        cek(p, ad)


def eski_ekrandan_tasinan(t):
    """Eski /personel ekranında denetlenen davranışlar: kullanıcı seçimi, sicil önerisi ve uyarısı, eksik bilgi süzgeci, elle araç yetkisi, pasif unvan."""
    a = pf.PersonelApi(gf.KISILER)
    a.kisi('kisi-5')['registry_no'] = None
    a.b('IKM')['hazard'] = 'az_tehlikeli'
    a.unvan('Temsilci')['vehicle_use'] = True
    p = t.ac(a, LISTE)
    p.wait_for_selector('.row.plg')
    p.get_by_role('button', name=re.compile('^Eksik bilgi')).click()
    p.get_by_role('option', name=re.compile('Sicil numarası yok')).click()
    assert p.locator('.row.plg').count() == 1 and 'Mei Kimura' in p.locator('.row.plg').inner_text() and 'Sicil girilmemiş' in p.locator('.row.plg').inner_text()
    p.get_by_role('button', name=re.compile('^Eksik bilgi')).click()
    p.get_by_role('option', name=re.compile('Tehlike sınıfı atanmadı')).click()
    assert p.locator('.row.plg').count() == 5  # birimi tehlike sınıfı taşıyan iki kişi dışında
    cek(p, '18-eksik-bilgi')
    p.get_by_role('button', name='Temizle').click()
    # Kullanıcı seçimi: ad ve soyad dolar, kartı olan seçilemez.
    p.get_by_role('button', name='Yeni personel').first.click()
    p.wait_for_selector('#np-sub option[value="yeni-1"]', state='attached')
    assert p.locator('#np-sub option[value="kisi-0"]').is_disabled() and '@' not in p.locator('#np-sub').inner_text()
    doldur(p, sub='yeni-1')
    assert (p.input_value('#np-ad'), p.input_value('#np-soyad')) == ('Hana', 'Sato')
    # Sicil önerisi birime göre değişir; öneri yoksa neden yazar; elle yazılan ezilmez.
    adim(p, 3)
    oneri = lambda kod: '/admin/registry-no/suggest?unit_id=' + a.b(kod)['id']  # noqa: E731
    a.zorla[oneri('BTM')] = (503, 'yok')
    doldur(p, unit=a.b('IKM')['id'])
    p.wait_for_selector('text=Bu birim için önerilen: P')
    assert re.fullmatch(r'P\w{7}', p.input_value('#np-sicil'))
    assert 'Birimden: Az tehlikeli' in p.inner_text('[role=dialog]')
    doldur(p, unit=a.b('BTM')['id'])
    p.wait_for_selector('text=Sicil numarası önerisi alınamadı; elle girin.')
    assert p.input_value('#np-sicil') == '' and 'Birimde tehlike sınıfı atanmadı' in p.inner_text('[role=dialog]') and 'Unvana göre: Hayır' in p.inner_text('[role=dialog]')
    doldur(p, unv__0__id=a.unvan('Temsilci')['id'])
    assert 'Unvana göre: Evet' in p.inner_text('[role=dialog]')
    # Yer kodu olmayan birimde sunucunun uyarısı aynen görünür.
    eski = a.oku
    a.oku = lambda yol: {'suggestion': None, 'warning': 'Yer kodu yok; elle girin.'} if '/suggest?' in yol else eski(yol)
    doldur(p, unit=a.b('IDM')['id'])
    p.wait_for_selector('text=Yer kodu yok; elle girin.')
    a.oku = eski
    doldur(p, sicil='P0034555')
    doldur(p, unit=a.b('IKM')['id'])
    p.wait_for_timeout(300)
    assert p.input_value('#np-sicil') == 'P0034555' and not a.yazmalar
    p.get_by_role('button', name='Vazgeç').click()
    # Araç yetkisi: gerekçesiz elle değişiklik gönderilmez; kartta gerekçesiyle görünür; hesaba geri alınabilir.
    p = t.ac(a, LISTE + '#duzenle=kisi-3&adim=6')
    p.wait_for_selector('#np-elD')
    assert not p.locator('#np-elN').count()
    p.get_by_role('button', name=re.compile('Ehliyet sınıfı ekle')).click()
    kaydet(p)
    p.wait_for_selector('text=Sınıf seçin.')  # eksik ehliyet satırı gönderilmez
    p.get_by_role('button', name=re.compile('^1\\. .*: Sil')).click()
    doldur(p, elD='aktif')
    kaydet(p)
    p.wait_for_selector('text=Elle değişiklik için gerekçe yazın.')
    assert not a.yazmalar
    doldur(p, elN='Geçici görevlendirme')
    cek(p, '19-elle-arac-yetkisi')
    kaydet(p)
    p.wait_for_selector('text=Yui Nakamura kaydı güncellendi.')
    assert yollar(a) == ['PUT /admin/hr/people/kisi-3/vehicle'] and a.yazmalar[0][2] == {'version': None, 'license': None, 'src': [], 'psycho': None, 'required': {'license': True, 'src': True, 'psycho': True},
                                                                                        'manual': {'status': 'aktif', 'reason': 'Geçici görevlendirme'}}, a.yazmalar
    p.locator('.pkart').get_by_role('button', name='Ehliyet, SRC ve saha').click()
    assert 'Elle değiştirildi: Geçici görevlendirme' in p.inner_text('.pkart')
    p.locator('.pkart').get_by_role('button', name='Düzenle').first.click()
    p.wait_for_selector('#np-elN')
    assert (p.input_value('#np-elD'), p.input_value('#np-elN')) == ('aktif', 'Geçici görevlendirme')
    doldur(p, elD='')
    a.yazmalar.clear()
    kaydet(p)
    p.wait_for_selector('text=Yui Nakamura kaydı güncellendi.')
    assert a.yazmalar[0][2]['manual'] is None and a.yazmalar[0][2]['version'] == 1
    # Sicili olmayan eski kart görüntülenir; kaydetmek için sicil zorunludur.
    p = t.ac(a, LISTE + '#duzenle=kisi-5&adim=2')
    p.wait_for_selector('#np-sicil')
    a.yazmalar.clear()
    assert p.input_value('#np-sicil') == ''
    doldur(p, tehlike='tehlikeli')
    kaydet(p)
    p.wait_for_selector('text=Sicil numarası P ve 7 rakamdan oluşur')
    assert not a.yazmalar
    doldur(p, sicil='P0006001')
    kaydet(p)
    p.wait_for_selector('text=Mei Kimura kaydı güncellendi.')
    assert (a.yazmalar[0][2]['registryNo'], a.yazmalar[0][2]['hazardClass']) == ('P0006001', 'tehlikeli')
    # Form açılmadan önce pasife alınmış unvan harekette korunur.
    a.unvan('Satın Alma Uzmanı')['active'] = False
    p = t.ac(a, LISTE + '#duzenle=kisi-3&adim=2')
    p.wait_for_selector('#np-unit')
    a.yazmalar.clear()
    doldur(p, unit=a.b('BTM')['id'], hTur='nakil', hNed='Görev değişikliği')
    kaydet(p)
    p.wait_for_selector('text=Yui Nakamura kaydı güncellendi.')
    assert set(a.yazmalar[0][2]['titleIds']) == {a.unvan(x)['id'] for x in ('Satın Alma Uzmanı', 'Kalite Yönetim Sistemi Uzmanı')}


def main():
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])
        t = Dizi(b)
        for f in (bos_ve_ilk_kisi, kismi_hata, dizin_hatasi, duzenleme, ozel_gun_acil_uyruk, pasif_deneyim_amir, yetki, kapali_alanlar, liste_guvenlik_mobil, eski_ekrandan_tasinan):
            f(t)
            for c in b.contexts:
                c.close()
        b.close()
        assert not t.hata, json.dumps(t.hata, ensure_ascii=False)
    print('PASS')


if __name__ == '__main__':
    main()
