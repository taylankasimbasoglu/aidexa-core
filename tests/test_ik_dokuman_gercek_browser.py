"""EXA-121 · Doküman Yönetimi ekranı sunucu kayıtlarıyla (sentetik sunucu, gerçek CSP).

Okuma, örnek verinin görünmemesi, boş durum, belge yükleme, görüntüleme ve indirme, yapı tanımları, talimat ve sürüm,
personel belgesi, geçersiz kılma, kapalı bölümler, yetkisiz ve anahtarsız durum, 409, kaybolan yanıt, 1440 ve 390 piksel.
"""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import hassas_ornek as O  # noqa: E402
import ik_dokuman_fixture as df  # noqa: E402
import insan_kaynaklari_fixture as fx  # noqa: E402
from playwright.sync_api import expect, sync_playwright  # noqa: E402
from test_ik_organizasyon_gercek_browser import ESKI, ORNEK, Dizi  # noqa: E402

YOL = '/insan-kaynaklari/dokuman-yonetimi'
SAHTE = ORNEK + ('Mei Ota', 'Riku', 'Disiplin Yönetmeliği', 'Prosedürler', 'Hakediş', 'İzin Talep Formu', 'Depo istifleme', 'Kurumsal davranış', '/143', '10 yıl', 'Süresiz', 'canlıda iletilecek', 'undefined', 'NaN', '{{')
PDF = dict(name='Yeni Kural.pdf', mimeType='application/pdf', buffer=O.pdf())
PNG = dict(name='tarama.png', mimeType='image/png', buffer=O.png())
GORSEL = sys.argv[sys.argv.index('--gorsel') + 1] if __name__ == '__main__' and '--gorsel' in sys.argv else ''


def ac(t, a, w=1440, **k):
    p = t.ac(a, YOL, w=w, h=1000, bekle='h1:has-text("Doküman Yönetimi")', **k)
    temiz(p, w)
    return p


def temiz(p, w=1440):
    m = p.inner_text('body')
    assert not [x for x in SAHTE if x in m], [x for x in SAHTE if x in m]
    assert p.locator('.bky-ornek-veri').count() == 0
    assert p.evaluate('document.documentElement.scrollWidth') <= w, p.evaluate('document.documentElement.scrollWidth')


def cek(p, ad):
    if GORSEL:
        p.screenshot(path=f'{GORSEL}/{ad}.png', full_page=True)


def sekme(p, ad): p.get_by_role('group', name='Doküman Yönetimi bölümleri').get_by_role('button', name=ad, exact=True).click()


def alan(p, ad): return p.get_by_role('dialog').get_by_label(ad, exact=True)


def bas(p, ad): p.get_by_role('dialog').get_by_role('button', name=ad, exact=True).click()


def satir(p, metin): return p.get_by_role('row').filter(has_text=metin).first  # aynı metin "Son değişiklikler" tablosunda da geçer


def son(a, yontem='PUT'):
    y, yol, d = a.yazmalar[-1][:3]
    assert y == yontem and len(a.yazmalar[-1]) == 3, a.yazmalar[-1]
    return yol, d


def belgeler(t):
    for w in (1440, 390):
        a = df.DokumanApi()
        p = ac(t, a, w, once=ESKI)
        expect(p.locator('.sh-user')).to_contain_text('Aiko Tanaka')
        expect(p.get_by_role('listitem').filter(has_text='Çalışma Kuralları')).to_contain_text('1 klasör')
        cek(p, f'belge-{w}')
        p.get_by_label('Belge ara').fill('mesai')
        expect(p.get_by_text('1 belge bulundu')).to_be_visible()
        p.get_by_label('Belge ara').fill('')
        p.get_by_role('button', name='Belge yükle (İK)').click()
        f = p.get_by_role('region', name='Belge yükle')
        f.get_by_role('button', name='Yükle ve yayınla').click()
        expect(f.get_by_role('alert')).to_have_text('Kategori ve klasör seçin.')
        f.get_by_role('button', name='Çalışma Kuralları').click()
        f.get_by_role('button', name='Mesai Düzeni').click()
        expect(f).to_contain_text('erişim Tüm personel · saklama karar bekliyor')
        f.locator('#u-dosya').set_input_files(dict(name='a.txt', mimeType='text/plain', buffer=b'x'))
        expect(f.get_by_role('alert')).to_contain_text('Yalnız PDF, JPEG ve PNG')
        f.locator('#u-dosya').set_input_files(PDF)
        expect(f.get_by_text('Seçilen:')).to_contain_text('Yeni Kural.pdf')
        f.locator('#u-surum').fill('bir')
        f.get_by_role('button', name='Yükle ve yayınla').click()
        expect(f.get_by_role('alert')).to_contain_text('Sürüm sayısal olmalı')
        f.locator('#u-surum').fill('1.0')
        f.get_by_role('button', name='Birim', exact=True).click()
        f.get_by_role('button', name='Yükle ve yayınla').click()
        expect(f.get_by_role('alert')).to_contain_text('en az bir birim grubu seçin')
        f.get_by_role('button', name='Bilgi İşlem Ekibi').click()
        cek(p, f'yukle-{w}')
        f.get_by_role('button', name='Yükle ve yayınla').click()
        expect(p.get_by_role('status').first).to_contain_text('Yeni Kural.pdf yüklendi · Çalışma Kuralları › Mesai Düzeni · hedef: Bilgi İşlem Ekibi')
        yol, d = son(a)
        assert yol.startswith('/admin/hr/documents/folder/') and (d['kitle'], d['okundu'], d['sablon'], d['klasor']) == ([a.grup], True, None, a.klasor)
        p.get_by_role('listitem').filter(has_text='Çalışma Kuralları').click()
        p.get_by_role('dialog').get_by_role('button', name='Mesai Düzeni').click()
        expect(satir(p, 'Yeni Kural.pdf')).to_contain_text('(0/1)')
        expect(satir(p, 'Mesai Kuralları.pdf')).to_contain_text('(0/7)')
        expect(satir(p, 'Mesai Kuralları.pdf')).to_contain_text('Ren Kobayashi')
        with p.context.expect_page() as yeni:
            satir(p, 'Mesai Kuralları.pdf').get_by_role('button', name='Görüntüle').click()
        expect(p.get_by_role('dialog')).to_contain_text('Mesai Kuralları.pdf yeni sekmede açıldı; görüntüleme denetim kaydına işlendi.')
        yeni.value.close()
        cek(p, f'klasor-{w}')
        with p.expect_download() as ind:
            satir(p, 'Yeni Kural.pdf').get_by_role('button', name='İndir').click()
        assert ind.value.suggested_filename == 'Yeni Kural.pdf' and Path(ind.value.path()).read_bytes() == O.pdf()
        expect(p.get_by_role('dialog').get_by_role('status')).to_contain_text('Yeni Kural.pdf indirildi.')
        assert [x[1] for x in a.erisim] == ['goruntule', 'indir']
        a.zorla['dosya'] = (403, 'Bu bilgi için etkin İK görev yetkisi gerekli')
        satir(p, 'Yeni Kural.pdf').get_by_role('button', name='Görüntüle').click()
        expect(p.get_by_role('dialog').get_by_role('status')).to_contain_text('etkin İK görev yetkisi gerekli')
        for _ in range(40):
            if len(p.context.pages) == 1:
                break
            p.wait_for_timeout(50)
        assert len(p.context.pages) == 1  # dosya gelmezse boş sekme kapanır
        temiz(p, w)
        p.context.close()


def yapi(t):
    a = df.DokumanApi()
    p = ac(t, a)
    sekme(p, 'Yapı')
    expect(satir(p, 'Çalışma Kuralları')).to_contain_text('Karar bekliyor')
    p.get_by_role('button', name='Kategori ekle').click()
    alan(p, 'Kategori adı').fill('çalışma kuralları')
    alan(p, 'Açıklama').fill('Deneme')
    expect(alan(p, 'Saklama süresi')).to_be_disabled()
    bas(p, 'Kaydet')
    expect(p.get_by_role('dialog').get_by_role('alert')).to_have_text('Bu adla bir kategori zaten var.')
    alan(p, 'Kategori adı').fill('Duyuru Panosu')
    cek(p, 'kategori-form')
    bas(p, 'Kaydet')
    expect(p.get_by_role('status')).to_contain_text('Kategori eklendi: Duyuru Panosu')
    yol, d = son(a)
    assert yol == '/admin/hr/records/dokuman' and set(d['changes'][0]['data']) == {'ad', 'acik', 'ic', 'okundu', 'on'}
    expect(p.get_by_role('region', name='Son değişiklikler')).to_contain_text('Aiko Tanaka')
    p.get_by_role('button', name='Duyuru Panosu yukarı taşı').click()
    expect(p.get_by_role('status')).to_contain_text('sırası değişti: Duyuru Panosu yukarı')
    adlar = [r['data']['ad'] for r in sorted((r for r in a.defter['dokuman'].values() if r['kind'] == 'dkategori'), key=lambda r: r['sort'])]
    assert adlar == ['Çalışma Kuralları', 'Duyuru Panosu', 'Bilgi Formları'], adlar
    p.get_by_role('button', name='Çalışma Kuralları sil').click()
    expect(p.get_by_role('status')).to_contain_text('1 klasör bağlı, silinemez')
    p.get_by_role('button', name='Duyuru Panosu sil').click()
    p.get_by_role('alertdialog').get_by_role('button', name='Evet, sil').click()
    expect(p.get_by_role('status')).to_contain_text('Kategori silindi: Duyuru Panosu')
    b = p.get_by_role('group', name='Yapı bölümleri')
    b.get_by_role('button', name='Hedef kitle grupları').click()
    expect(satir(p, 'Tüm personel')).to_contain_text('Sabit grup')
    expect(satir(p, 'Bilgi İşlem Ekibi')).to_contain_text(a.b('BTM')['name'])
    for tur, uye, kod in (('Kişi grubu', 'Ren Kobayashi', 'kisi-1'), ('Görev yetkisi', 'İSG Sorumlusu', 'isg'), ('Lokasyon', 'Genel Merkez', a.b('0034')['id'])):
        p.get_by_role('button', name='Grup ekle').click()
        alan(p, 'Grup adı').fill('Yeni ' + tur)
        alan(p, 'Tür').select_option(tur)
        p.get_by_role('dialog').get_by_role('button', name=uye, exact=True).click()
        bas(p, 'Kaydet')
        expect(p.get_by_role('status')).to_contain_text('Hedef kitle grubu eklendi: Yeni ' + tur)
        assert son(a)[1]['changes'][0]['data']['uye'] == [kod]
        expect(satir(p, 'Yeni ' + tur)).to_contain_text(uye)
    b.get_by_role('button', name='Klasörler').click()
    p.get_by_role('button', name='Klasör ekle').click()
    alan(p, 'Klasör adı').fill('Vardiya')
    alan(p, 'Erişim (hedef kitle grubu)').select_option(label='Yeni Kişi grubu')
    a.zorla['/admin/hr/records/dokuman'] = (409, 'Kayıt başka bir oturumda değişti; ekran yenilendi')
    bas(p, 'Kaydet')
    expect(p.get_by_role('dialog').get_by_role('alert')).to_contain_text('başka bir oturumda değişti')
    a.zorla.clear()
    bas(p, 'Kaydet')
    expect(satir(p, 'Vardiya')).to_contain_text('Yeni Kişi grubu')
    b.get_by_role('button', name='Belge şablonları').click()
    p.get_by_role('button', name='Şablon ekle').click()
    alan(p, 'Şablon adı').fill('Vardiya Formu')
    alan(p, 'Klasör').select_option(label='Vardiya')
    alan(p, 'Dosya adı').fill('vardiya.xlsx')
    bas(p, 'Kaydet')
    expect(satir(p, 'Vardiya Formu')).to_contain_text('Çalışma Kuralları › Vardiya')
    cek(p, 'yapi')
    temiz(p)
    p.context.close()


def talimat(t):
    for w in (1440, 390):
        a = df.DokumanApi()
        p = ac(t, a, w)
        sekme(p, 'Talimat ve kurallar')
        expect(satir(p, 'Ziyaretçi karşılama')).to_contain_text('0/7 (%0)')
        satir(p, 'Ziyaretçi karşılama').get_by_role('button', name='Okuma takibi').click()
        r = p.get_by_role('region', name='Okuma takibi')
        expect(r).to_contain_text('Hedef kitle: 7 kişi')
        r.get_by_role('button', name='Okumayanlara hatırlat').click()
        expect(p.get_by_role('status')).to_contain_text('hatırlatma bildirimi gitti')
        satir(p, 'Ziyaretçi karşılama').get_by_role('button', name='Sil').click()
        expect(p.get_by_role('status')).to_contain_text('silinemez. Yayından kaldırabilirsiniz.')
        assert [y[1] for y in a.yazmalar] == [f'/admin/hr/documents/instruction/{a.tal}/remind']
        a.onaylar = {a.tal: {'kisi-3': df.ZAMAN}}  # personel onayladı
        a.dosyalar[0].update(onaylayan=2, kisi=5)
        p.reload()
        sekme(p, 'Talimat ve kurallar')
        expect(satir(p, 'Ziyaretçi karşılama')).to_contain_text('1/7 (%14)')
        satir(p, 'Ziyaretçi karşılama').get_by_role('button', name='Okuma takibi').click()
        r.get_by_role('button', name='Okuyanlar').click()
        expect(r).to_contain_text('Yui Nakamura')
        expect(r).to_contain_text('20.12.2026')
        a.yazmalar.clear()
        cek(p, f'talimat-{w}')
        p.get_by_role('button', name='Talimat / kural ekle').click()
        alan(p, 'Belge adı').fill('Sunucu odası')
        alan(p, 'Kısa açıklama').fill('Giriş kuralları')
        bas(p, 'Yayınla ve bildir')
        expect(p.get_by_role('dialog').get_by_role('alert')).to_have_text('Bir dosya seçin.')
        alan(p, 'PDF dosya adı').set_input_files(PDF)
        bas(p, 'Yayınla ve bildir')
        expect(p.get_by_role('dialog').get_by_role('alert')).to_contain_text('en az bir birim')
        p.get_by_role('dialog').get_by_role('button', name=a.b('BTM')['name'], exact=True).click()
        alan(p, 'Kişi ara (ad, unvan veya birim)').fill('ren')
        p.get_by_role('dialog').get_by_role('button', name='Ren Kobayashi').click()
        expect(p.get_by_role('dialog')).to_contain_text('Seçime göre hedef kitle: 2 kişi')
        cek(p, f'talimat-form-{w}')
        a.kayip = True
        bas(p, 'Yayınla ve bildir')
        expect(p.get_by_role('dialog').get_by_role('alert')).to_contain_text('yazılıp yazılmadığı bilinmiyor')
        n = len(a.dosyalar)
        bas(p, 'Yayınla ve bildir')  # aynı kimlik: ikinci kayıt açılmaz
        expect(p.get_by_role('dialog').get_by_role('alert')).to_contain_text('zaten')
        assert len(a.dosyalar) == n
        bas(p, 'Vazgeç')
        s = satir(p, 'Sunucu odası')
        expect(s).to_contain_text('Kişi: Ren Kobayashi')
        s.get_by_role('button', name='Yeni sürüm').click()
        alan(p, 'Yeni sürüm').fill('1.0')
        alan(p, 'PDF dosya adı').set_input_files(PDF)
        alan(p, 'Değişiklik notu').fill('Giriş saati değişti')
        bas(p, 'Yayınla ve bildir')
        expect(p.get_by_role('dialog').get_by_role('alert')).to_contain_text('büyük olmalı')
        alan(p, 'Yeni sürüm').fill('1.1')
        bas(p, 'Yayınla ve bildir')
        expect(p.get_by_role('status')).to_contain_text('Yeni sürüm yayınlandı: Sunucu odası v1.1. Okundu onayı isteniyorsa')
        expect(s).to_contain_text('v1.1')
        assert (son(a)[1]['version'], son(a)[1]['note']) == (1, 'Giriş saati değişti')
        s.get_by_role('button', name='Düzenle').click()
        alan(p, 'Kısa açıklama').fill('Giriş ve çıkış kuralları')
        bas(p, 'Kaydet')
        expect(s).to_contain_text('Giriş ve çıkış kuralları')
        s.get_by_role('button', name='Yayından kaldır').click()
        p.get_by_role('alertdialog').get_by_role('button', name='Yayından kaldır').click()
        expect(s).to_contain_text('Yayından kaldırıldı')
        temiz(p, w)
        p.context.close()


def gozden(t):
    """Gözden geçirme tarihi, süzgeç, "değişiklik yok" kaydı ve talimata özel aralık."""
    for w in (1440, 390):
        a = df.DokumanApi()
        a.gozden = {a.tal: {'sonraki': '2027-01-10', 'kalan': 21, 'ozel': None, 'kontroller': [{'gun': '2025-12-30', 'ad': 'Aiko Tanaka', 'not': 'Adres kontrol edildi'}]}}
        p = ac(t, a, w)
        sekme(p, 'Talimat ve kurallar')
        s, suz = satir(p, 'Ziyaretçi karşılama'), p.get_by_role('button', name='Gözden geçirilecekler')
        expect(s).to_contain_text('10.01.2027')
        expect(s).to_contain_text('21 gün kaldı')
        expect(suz).to_contain_text('(1)')
        suz.click()
        expect(s).to_be_visible()
        cek(p, f'gozden-{w}')
        s.get_by_role('button', name='gözden geçirme aralığı').click()
        alan(p, 'Ne sıklıkta gözden geçirilsin?').select_option(label='24 ayda bir')
        bas(p, 'Kaydet')
        expect(p.get_by_role('status')).to_contain_text('aralığı kaydedildi')
        assert son(a) == (f'/admin/hr/documents/instruction/{a.tal}/review-interval', {'ay': 24})
        s.get_by_role('button', name='karşılama gözden geçir', exact=False).first.click()
        expect(p.get_by_role('dialog')).to_contain_text('30.12.2025 Aiko Tanaka (Adres kontrol edildi)')
        alan(p, 'Not (isteğe bağlı)').fill('Yönetmelikle karşılaştırıldı')
        cek(p, f'gozden-form-{w}')
        bas(p, 'Gözden geçirildi, değişiklik yok')
        expect(p.get_by_role('status')).to_contain_text('Gözden geçirme kaydedildi: Ziyaretçi karşılama')
        assert son(a) == (f'/admin/hr/documents/instruction/{a.tal}/review', {'dosya': a.dosyalar[1]['id'], 'not': 'Yönetmelikle karşılaştırıldı'})
        expect(suz).to_contain_text('(0)')
        expect(p.get_by_text('Bu türde belge yok.')).to_be_visible()
        p.get_by_role('group', name='Belge türü süzgeci').get_by_role('button', name='Tümü').click()
        expect(s).to_contain_text('20.12.2027')
        s.get_by_role('button', name='gözden geçirme aralığı').click()
        assert alan(p, 'Ne sıklıkta gözden geçirilsin?').input_value() == '24'
        alan(p, 'Ne sıklıkta gözden geçirilsin?').select_option(label='Gözden geçirilmesin')
        bas(p, 'Kaydet')
        expect(s).to_contain_text('Belirlenmedi')
        assert son(a)[1] == {'ay': 0}
        temiz(p, w)
        p.context.close()


def personel(t):
    for w in (1440, 390):
        a = df.DokumanApi()
        p = ac(t, a, w)
        sekme(p, 'Personel belgeleri')
        s = satir(p, 'İş sözleşmesi')
        expect(s).to_contain_text('Yui Nakamura')
        with p.context.expect_page() as yeni:
            s.get_by_role('button', name='PDF aç').click()
        expect(p.get_by_text('yeni sekmede açıldı; görüntüleme denetim kaydına işlendi.')).to_be_visible()
        yeni.value.close()
        assert a.erisim == [(a.pb, 'goruntule')]
        cek(p, f'personel-{w}')
        p.get_by_role('button', name='Personel belgesi ekle').click()
        alan(p, 'Personel').select_option('kisi-1')
        alan(p, 'Belge adı').fill('Araç protokolü')
        alan(p, 'Belge türü').select_option('Protokol')
        alan(p, 'İmza tarihi').fill('2026-02-03')
        alan(p, 'PDF dosya adı').set_input_files(PNG)
        expect(p.get_by_role('dialog').get_by_role('alert')).to_contain_text('.pdf ile bitmeli')
        alan(p, 'PDF dosya adı').set_input_files(PDF)
        expect(p.get_by_role('dialog').get_by_role('alert')).to_have_count(0)
        cek(p, f'personel-form-{w}')
        bas(p, 'Belgeyi ekle')
        expect(p.get_by_role('status')).to_contain_text('Personel belgesi eklendi: Ren Kobayashi · Araç protokolü v1.0')
        assert son(a)[1]['subject'] == 'kisi-1'
        y = satir(p, 'Araç protokolü')
        y.get_by_role('button', name='Düzenle').click()
        expect(alan(p, 'Personel')).to_be_disabled()
        expect(alan(p, 'PDF dosya adı')).to_be_disabled()
        alan(p, 'Sürüm').fill('1.1')
        bas(p, 'Kaydet')
        expect(y).to_contain_text('v1.1')
        y.get_by_role('button', name='Geçersiz kıl').click()
        neden = p.get_by_role('dialog').get_by_role('textbox')
        neden.fill('kısa')
        bas(p, 'Geçersiz kıl')
        expect(p.get_by_role('dialog').get_by_role('alert')).to_contain_text('en az 10 karakter')
        neden.fill('Yanlış kişiye taranmış')
        next(x for x in a.dosyalar if x['subject'] == 'kisi-1')['version'] = 9
        bas(p, 'Geçersiz kıl')
        expect(p.get_by_role('dialog').get_by_role('alert')).to_contain_text('başka bir oturumda değişti')
        bas(p, 'Geçersiz kıl')
        expect(y).to_contain_text('Geçersiz kılma gerekçesi: Yanlış kişiye taranmış')
        expect(y.get_by_role('button', name='Düzenle')).to_be_disabled()
        p.get_by_label('Personel veya belge ara').fill('yui')
        expect(y).to_have_count(0)
        p.get_by_label('Belge türü').select_option('Tutanak')
        expect(p.get_by_text('Eşleşen personel belgesi yok.')).to_be_visible()
        temiz(p, w)
        p.context.close()


def durumlar(t):
    a = df.DokumanApi(dolu=False)
    p = ac(t, a, 390)
    expect(p.get_by_text('Henüz kategori yok.')).to_be_visible()
    cek(p, 'bos-390')
    sekme(p, 'Talimat ve kurallar')
    expect(p.get_by_text('Bu türde belge yok.')).to_be_visible()
    p.context.close()
    a = df.DokumanApi()
    a.kapali = 'Bu bilgi için etkin İK görev yetkisi gerekli (Sistem Ayarları › Görev Yetkileri)'
    p = ac(t, a)
    expect(p.get_by_role('status')).to_contain_text('Belge dosyaları kapalı: Bu bilgi için etkin İK görev yetkisi gerekli')
    cek(p, 'kapali')
    sekme(p, 'Personel belgeleri')
    expect(p.get_by_role('status')).to_contain_text('Belge dosyaları kapalı')
    expect(satir(p, 'İş sözleşmesi')).to_have_count(0)
    p.context.close()
    for kod in (401, 403, 503):
        a.zorla = {'/admin/hr/records/dokuman': kod}
        p = t.ac(a, YOL, bekle='#bky-durum [role=alert]')
        assert not [x for x in SAHTE if x in p.inner_text('body')]
        p.context.close()


def main():
    secim = [x for x in sys.argv[1:] if x in ('belgeler', 'yapi', 'talimat', 'gozden', 'personel', 'durumlar')]
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        t = Dizi(b)
        for f in (belgeler, yapi, talimat, gozden, personel, durumlar):
            if not secim or f.__name__ in secim:
                f(t)
                print('GECTI', f.__name__, flush=True)
        b.close()
        assert not t.hata, t.hata
    print('DOKUMAN YONETIMI TAMAM')


if __name__ == '__main__':
    main()
