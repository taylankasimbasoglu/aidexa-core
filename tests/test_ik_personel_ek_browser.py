"""EXA-121 · Personel Listesi'nde sonradan açılan alanlar: tanımlar, metin imzaları, ileri tarihli hareket, aile satırı silme, disiplin, zimmet, performans, kıdem.

Yazma gövdeleri sunucunun gerçek doğrulayıcılarından geçer; kişiler ve tutarlar uydurmadır.
"""
import json
import re
import sys
from datetime import timedelta
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import hassas_ornek as ho  # noqa: E402
import ik_gercek_fixture as gf  # noqa: E402
import ik_personel_fixture as pf  # noqa: E402
import insan_kaynaklari_fixture as fx  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
from test_ik_organizasyon_gercek_browser import Dizi  # noqa: E402
from test_ik_personel_gercek_browser import LISTE, adim, depo_bos, doldur, kaydet, kisi_doldur, yollar  # noqa: E402

TAM = dict.fromkeys(('gor', 'yaz', 'sil', 'saglik', 'saglik_yaz', 'saglik_sil'), True)
GORSEL = sys.argv[2] if __name__ == '__main__' and '--gorsel' in sys.argv else ''


def cek(p, ad):
    if GORSEL:
        p.wait_for_timeout(200)
        p.screenshot(path='%s/%s.png' % (GORSEL, ad))


def kart(a, tur, **kosul):
    return [r for r in a.defter['kart'].values() if r['kind'] == tur and all(r['data'][k] == v for k, v in kosul.items())]


def tanimlar(t):
    a = pf.PersonelApi(gf.KISILER)
    p = t.ac(a, LISTE)
    p.get_by_role('tab', name='Tanımlar').click()
    p.wait_for_selector('td:has-text("Deneme süreli")')
    satir = lambda ad: p.locator('tr', has=p.locator('td:first-child b', has_text=ad))  # noqa: E731
    # Çalışan türü ekle: aynı ad kabul edilmez, kayıt sunucuya gider.
    p.get_by_role('button', name='Çalışan türü ekle').click()
    p.fill('#tf-ad', 'kadrolu')
    p.locator('[role=dialog]').get_by_role('button', name='Kaydet').click()
    p.wait_for_selector('text=Bu adla bir kayıt zaten var')
    p.fill('#tf-ad', 'Stajyer')
    p.select_option('#tf-deneme', 'Evet')
    p.select_option('#tf-belirli', 'Evet')
    p.locator('[role=dialog]').get_by_role('button', name='Kaydet').click()
    satir('Stajyer').wait_for()
    x = kart(a, 'kturu', ad='Stajyer')[0]['data']
    assert x['kod'] is None and x['deneme'] and x['belirli'] and x['aktif']
    p.wait_for_selector('aside:has-text("Çalışan türü eklendi")')
    cek(p, '01-calisan-turleri')
    # Temel tür silinmez, kuralı değişmez; eklenen tür pasife alınır, sıralanır ve silinir.
    satir('Kadrolu').get_by_role('button', name='Sil', exact=True).click()
    p.wait_for_selector('text=temel çalışan türüdür')
    p.locator('[role=dialog]').get_by_role('button', name='Kapat').click()
    satir('Stajyer').get_by_role('button', name='Yukarı taşı').click()
    p.wait_for_selector('text=Çalışan türü sırası kaydedildi.')
    assert p.locator('tbody tr').nth(2).inner_text().startswith('Stajyer')
    satir('Stajyer').get_by_role('button', name='Pasife al').click()
    p.locator('[role=dialog]').get_by_role('button', name='Pasife al').click()
    satir('Stajyer').locator('text=Pasif').first.wait_for()
    assert not kart(a, 'kturu', ad='Stajyer')[0]['data']['aktif']
    satir('Stajyer').get_by_role('button', name='Sil', exact=True).click()
    p.locator('[role=dialog]').get_by_role('button', name='Sil', exact=True).click()
    satir('Stajyer').wait_for(state='detached')
    assert not kart(a, 'kturu', ad='Stajyer')
    # Belge türü: sağlıkla ilgili ad kendiliğinden sağlık verisi olur.
    p.get_by_role('tab', name='Özlük belge türleri').click()
    p.get_by_role('button', name='Belge türü ekle').click()
    p.fill('#tf-ad', 'Aşı kartı')
    p.select_option('#tf-zorunlu', 'Hayır')
    p.select_option('#tf-kosul', 'yabanci')
    p.locator('[role=dialog]').get_by_role('button', name='Kaydet').click()
    satir('Aşı kartı').wait_for()
    x = kart(a, 'kbelge', ad='Aşı kartı')[0]['data']
    assert x['saglik'] and not x['zorunlu'] and x['kosul'] == 'yabanci' and re.fullmatch('ek_[a-z]{16}', x['kod'])
    cek(p, '02-belge-turleri')
    # Deneme kuralı
    p.get_by_role('tab', name='Deneme süresi kuralı').click()
    assert p.get_by_role('button', name='Kuralı kaydet').is_disabled()
    p.fill('#tr-varsayilan', '3')
    p.get_by_role('button', name='Kuralı kaydet').click()
    p.wait_for_selector('text=Varsayılan süre azami süreyi (2 ay) aşamaz.')
    p.fill('#tr-azami', '4')
    p.get_by_role('button', name='Kuralı kaydet').click()
    p.wait_for_selector('text=Deneme süresi kuralı kaydedildi: varsayılan 3 ay, azami 4 ay.')
    assert kart(a, 'kdeneme')[0]['data'] == {'varsayilan': 3, 'azami': 4, 'hatirlat': '30, 7, 0', 'bitis': 'ik'}
    cek(p, '03-deneme-kurali')
    # Kural formda kullanılır.
    p.get_by_role('tab', name='Personel listesi').click()
    p.get_by_role('button', name='Yeni personel').first.click()
    kisi_doldur(p, a)
    doldur(p, ctype='deneme')
    assert p.eval_on_selector('#np-denemeBitis', 'e => e.value') == '2026-04-05'
    doldur(p, denemeBitis='2026-06-01')
    kaydet(p)
    p.wait_for_selector('text=Deneme süresi en çok 4 ay olabilir')
    depo_bos(p)


def metin_ve_tur(t):
    a = pf.PersonelApi(gf.KISILER)
    tur = a.kayit('kart', 'kturu', dict(kod=None, ad='Proje çalışanı', ack='', deneme=False, belirli=True, aktif=True), sort=5, ad='proje')
    p = t.ac(a, LISTE)
    p.get_by_role('button', name='Yeni personel').first.click()
    kisi_doldur(p, a)
    doldur(p, ctype=tur, sozBitis='2027-12-31', arac='evet')
    adim(p, 10)
    assert '0 / 9 imzalandı' in p.inner_text('[role=dialog]')  # araç taahhüdü yalnız araç kullananda
    p.select_option('#np-mt-m1', 'imza')
    assert p.eval_on_selector('#np-mt-m1-t', 'e => e.value') == gf.today().isoformat()
    p.select_option('#np-mt-m4', 'red')
    p.fill('#np-mt-m1-t', '2099-01-01')
    kaydet(p)
    p.wait_for_selector('text=İmza tarihi gelecekte olamaz.')
    p.fill('#np-mt-m1-t', '2026-01-05')
    cek(p, '04-metinler')
    kaydet(p)
    p.wait_for_selector('text=Hana Sato personel kaydına eklendi.')
    k = [r for r in kart(a, 'kkart') if r['subject'] == 'yeni-1']
    assert len(k) == 1 and k[0]['data'] == {'yaka': '', 'yemek': '', 'yol': '', 'tur': tur, 'metin': [{'id': 'm1', 'd': 'imza', 't': '2026-01-05'}, {'id': 'm4', 'd': 'red', 't': None}]}, k
    d = a.kisi('yeni-1')['detay']
    assert (d['contract_type'], d['contract_end'], d['probation_end']) == ('belirli', '2027-12-31', None)
    # Yeniden açılınca tür ve imzalar gelir; dokunulmazsa yazılmaz.
    p.get_by_role('button', name='Kapat', exact=True).last.click()
    p.locator('.row.plg', has_text='Hana Sato').click()
    p.locator('.pkart').get_by_role('button', name='Düzenle').first.click()
    p.wait_for_selector('#np-ad')
    adim(p, 3)
    assert p.input_value('#np-ctype') == tur
    adim(p, 10)
    assert p.input_value('#np-mt-m1') == 'imza' and p.input_value('#np-mt-m4') == 'red'
    a.yazmalar.clear()
    p.select_option('#np-mt-m6', 'imza')
    kaydet(p)
    p.wait_for_selector('text=Hana Sato kaydı güncellendi.')
    assert yollar(a) == ['PUT /admin/hr/records/kart'], yollar(a)


def hareket_ve_aile(t):
    a = pf.PersonelApi(gf.KISILER)
    ile = (gf.today() + timedelta(days=40)).isoformat()
    a.kisi('kisi-3')['aile'][gf.kimlik('aile-1')] = dict(name='Ren Nakamura', kind='child', event='birth', year=2015, month=4, day=30)
    p = t.ac(a, LISTE + '#duzenle=kisi-3&adim=1')
    p.wait_for_selector('#np-tel')
    p.get_by_role('button', name=re.compile(r'^1\. kayıt: Sil$')).click()
    kaydet(p)
    p.wait_for_selector('text=Yui Nakamura kaydı güncellendi.')
    assert yollar(a) == ['DELETE /admin/people/kisi-3/family/*'] and not a.kisi('kisi-3')['aile'], yollar(a)
    # İleri tarihli hareket planlanır; kişinin bugünkü birimi değişmez.
    a.yazmalar.clear()
    p.locator('.pkart .sk', has_text='Görev').first.click()
    p.locator('.pkart').get_by_role('button', name='Düzenle').first.click()
    p.wait_for_selector('#np-unit')
    doldur(p, unit=a.b('BTM')['id'], hTur='nakil', hNed='Yeni görev yeri', hTar='2099-01-01')
    kaydet(p)
    p.wait_for_selector('text=iki yıldan ileri olamaz')
    doldur(p, hTar=ile)
    p.wait_for_selector('text=bu tarihte kendiliğinden geçerli olur')
    cek(p, '05-ileri-tarihli')
    kaydet(p)
    p.wait_for_selector('text=Yui Nakamura kaydı güncellendi.')
    assert yollar(a) == ['PUT /admin/hr/people/kisi-3/movement-requests/*'], yollar(a)
    h = a.yazmalar[0][2]
    assert (h['mode'], h['effective'], h['unitId']) == ('isle', ile, a.b('BTM')['id']) and a.kisi('kisi-3')['birim'] != 'BTM'


def disiplin_zimmet_kidem(t):
    a = pf.PersonelApi(gf.KISILER)
    a.hassas = TAM
    a.hk['kisi-3'] = {'alan': {'ucret_brut': {'deger': '45000.00', 'version': 1}}, 'belge': {}}
    kat = a.kayit('zimmet', 'zkat', dict(ad='Bilgisayar', ac='', on=True), ad='kat')
    kal = a.kayit('zimmet', 'zkalem', dict(cat=kat, ad='Dizüstü bilgisayar', marka='Örnek', model='14', on=True), ad='kalem')
    a.kayit('zimmet', 'zdemirbas', dict(no=1201, k=kal, seri='SN-1', d='2026-02-03', st='Zimmette', tut='İmzalı', alis='2026-01-01', bedel=1000, loc=kat, raf='', used=False, yen=None, tpl=None, rtpl=None, hg=''), kisi='kisi-3', ad='dem')
    dn = a.kayit('performans', 'donem', dict(ad='2026 yıl sonu', bas='2026-01-01', durum='Açık'), ad='donem')
    a.kayit('performans', 'degerlendirme', dict(donem=dn, hedef=90, oz=4, yon=4.5, not_='', durum='Tamamlandı'), kisi='kisi-3', ad='deg')
    p = t.ac(a, LISTE + '#kisi=kisi-3')
    p.wait_for_selector('.pkart')
    p.get_by_role('button', name='Kapat', exact=True).last.click()
    p.get_by_role('tab', name='Zimmet', exact=True).click()
    p.wait_for_selector('td:has-text("ZMT-1201 · SN-1")')
    assert 'Dizüstü bilgisayar · Örnek · 14' in p.inner_text('[role=tabpanel]') and '03.02.2026' in p.inner_text('[role=tabpanel]')
    p.get_by_role('tab', name='Performans', exact=True).click()
    p.wait_for_selector('[role=tabpanel] >> text=%90')
    p.wait_for_selector('[role=tabpanel] >> text=4,5 / 5')
    # Ücret: brüt gösterilince sunucunun tahmini neti de gelir.
    p.get_by_role('tab', name='Ücret', exact=True).click()
    assert '45.000' not in p.inner_text('[role=tabpanel]')
    p.locator('[role=tabpanel]').get_by_role('button', name='Göster').click()
    p.wait_for_selector('[role=tabpanel] >> text=(tahmini)')
    cek(p, '06-ucret')
    # Disiplin
    p.get_by_role('tab', name='Disiplin', exact=True).click()
    p.wait_for_selector('text=Disiplin kaydı yok')
    p.get_by_role('button', name='Disiplin kaydı ekle').click()
    kutu = p.get_by_role('dialog', name='Disiplin kaydı ekle')
    kutu.get_by_role('button', name='Kaydı ekle').click()
    p.wait_for_selector('text=Olay tarihi zorunludur.')
    for k, v in {'tarih': '2026-10-01', 'konu': 'Örnek konu', 'yon': 'Disiplin Yönetmeliği', 'madde': 'Madde 12', 'savTarih': '2026-10-05', 'savMetin': 'Örnek savunma özeti', 'karar': 'Örnek karar metni', 'kararTarih': '2026-10-10'}.items():
        p.fill('#dm-' + k, v)
    p.set_input_files('#dm-ek', {'name': 'tutanak.pdf', 'mimeType': 'application/pdf', 'buffer': ho.pdf()})
    p.wait_for_selector('text=Seçilen dosya: tutanak.pdf')
    cek(p, '07-disiplin-form')
    # KAR-055: pencere yana yaslıyken listeden başka kişi seçilirse önce sorulur; kayıt yine pencerenin açıldığı kişiye yazılır.
    kutu.get_by_role('button', name='Sola yasla').click()
    satir = lambda ad: p.locator('[aria-label="Personel"][role=list] .row', has_text=ad)
    satir('Ren Kobayashi').click()
    kutu.get_by_text('Arkadaki sayfada işlem yaparsanız silinebilir.').wait_for()
    assert not p.locator('[data-kwin]').count()
    kutu.get_by_role('button', name='Yine de işlemi yap').click()
    p.locator('[data-kwin]', has_text='Ren Kobayashi').get_by_role('button', name='Kapat', exact=True).click()
    assert 'Yui Nakamura' in kutu.inner_text() and p.input_value('#dm-konu') == 'Örnek konu'
    kutu.get_by_role('button', name='Kaydı ekle').click()
    p.wait_for_selector('text=Disiplin kaydı eklendi: Yui Nakamura')
    assert not a.kisi('kisi-1').get('disiplin') and len(a.kisi('kisi-3')['disiplin']) == 1
    satir('Yui Nakamura').click()
    p.locator('[data-kwin]').get_by_role('button', name='Kapat', exact=True).click()
    p.wait_for_selector('text=1 kayıt')
    assert 'Örnek karar metni' not in p.inner_text('[role=tabpanel]') and len(a.kisi('kisi-3')['disiplin']) == 1
    p.get_by_role('button', name='Ayrıntıyı göster').click()
    p.wait_for_selector('[role=tabpanel] >> text=Örnek karar metni')
    assert any(x[1].startswith('disiplin:') for x in a.goruntuleme)
    cek(p, '08-disiplin')
    # Kıdem: brüt ücret yalnız pencere açılınca alınır.
    n = len(a.goruntuleme)
    p.get_by_role('button', name='Kıdem tazminatı hesapla').click()
    p.wait_for_selector('[role=dialog] >> text=₺ 45.000')
    assert len(a.goruntuleme) == n + 1
    p.fill('#cm-cikis', '2020-06-01')
    p.wait_for_selector('text=en az 1 yıllık çalışma gerekir')
    p.fill('#cm-cikis', '2026-01-04')
    cek(p, '09-kidem')
    assert 'hak doğmaz' not in p.inner_text('[role=dialog][aria-label="Kıdem tazminatı hesapla"]')
    depo_bos(p)


def main():
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])
        t = Dizi(b)
        for f in (tanimlar, metin_ve_tur, hareket_ve_aile, disiplin_zimmet_kidem):
            f(t)
            for c in b.contexts:
                c.close()
        b.close()
        assert not t.hata, json.dumps(t.hata, ensure_ascii=False)
    print('PASS')


if __name__ == '__main__':
    main()
