"""EXA-121 · Mobil ekranlar (Ana Sayfa, İzin Talebi, Onaylar, Talepler) çalışanın kendi kayıtlarıyla (sentetik sunucu, gerçek CSP).

Okuma, örnek verinin görünmemesi, boş durum, izin gönderme, amir onayı, belge talebi, geri çekme, kapalı bölümler,
409, yanıtı kaybolan yazma, bağlanmamış hesap, yönetici ucu çağrılmaması, 390 piksel ve masaüstü.
"""
import json
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import ik_benim_fixture as bf  # noqa: E402
import ik_gercek_fixture as gf  # noqa: E402
import insan_kaynaklari_fixture as fx  # noqa: E402
from playwright.sync_api import expect, sync_playwright  # noqa: E402
from test_ik_organizasyon_gercek_browser import ESKI, ORNEK, Dizi  # noqa: E402

KOK = '/insan-kaynaklari/'
SAYFA = dict(ana='mobil-ana-sayfa', izin='mobil-izin-talebi', onay='mobil-onaylar', talep='mobil-talepler')
SAHTE = ORNEK + ('Mei Ota', 'Koharu Suzuki', 'Rin Kobayashi', 'Shota Saito', 'Erika Hara', 'Ema Yamaguchi', 'Mio Taniguchi', 'Ema Hara', 'Hinata Yamada', 'Aoi Kato', 'Makoto Harada', 'Akdeniz', 'TLP-1047', '(örnek', 'fis_16',
                 'bildirim gitti', '{{')
GORSEL = sys.argv[sys.argv.index('--gorsel') + 1] if __name__ == '__main__' and '--gorsel' in sys.argv else ''


class MobilApi(bf.BenimApi):
    """kayip=True: sonraki yazma sunucuda işlenir, yanıtı tarayıcıya ulaşmaz."""
    def __init__(self, dolu=True):
        super().__init__(dolu)
        self.kayip, self.yollar = False, []

    def handler(self, sonraki):
        asil = super().handler(sonraki)

        def handle(route):
            r = route.request
            if r.url.startswith(fx.BASE + gf.KOK):
                yol = r.url[len(fx.BASE + gf.KOK):]
                self.yollar.append(yol)
                if self.kayip and r.method != 'GET':
                    self.kayip = False
                    d = json.loads(r.post_data)
                    self.yazmalar.append((r.method, yol, d))
                    assert self.yaz(r.method, yol, d)[0] == 200
                    return route.abort()
            return asil(route)
        return handle


def onay_kaydi(n='1', bas=10, gun=3, **ek):
    r = dict(id=gf.kimlik('onay', n), version=1, status='pending', kind='annual', kind_name='Yıllık izin', starts=bf.gun(bas), ends=bf.gun(bas + gun - 1), return_date=bf.gun(bas + gun), requested=gun,
             created_at='2026-12-0%sT08:00:00+03:00' % n, first_name='Mei', last_name='Kimura', title='Yetim Birimi Yöneticisi', unit='Yetim Birimi', deputy_first=None, deputy_last=None, deputy_title=None)
    return dict(r, **ek)


def ac(t, a, s, w=390, **k):
    p = t.ac(a, KOK + SAYFA[s], w=w, h=844, bekle='nav[aria-label="Alt sekme çubuğu"]', **k)
    m = p.inner_text('body')
    assert not [x for x in SAHTE if x in m], [x for x in SAHTE if x in m]
    assert p.locator('.bky-ornek-veri').count() == 0
    assert p.evaluate('document.documentElement.scrollWidth') <= w
    return p


def cek(p, ad):
    if GORSEL:
        p.wait_for_timeout(150)
        p.screenshot(path='%s/mobil-%s.png' % (GORSEL, ad))
        k = p.evaluate("() => { const m = document.querySelector('main'); m.scrollTop = m.scrollHeight; return m.scrollHeight > m.clientHeight + 4 }")
        if k:
            p.screenshot(path='%s/mobil-%s-alt.png' % (GORSEL, ad))


def ana_sayfa(t):
    a = MobilApi()
    a.onay = [onay_kaydi()]
    p = ac(t, a, 'ana', once=ESKI)
    m = p.inner_text('body')
    for x in ('Merhaba, Ren Kobayashi', "Bakiyeniz 12,5 gün; onay Aiko Tanaka'ya gider.", 'kadar mevcut', 'Kalan 12,5', 'İleri tarihli 3', 'Kullanılan 6,5', 'Mei Kimura', 'Yıllık izin · 3 gün', 'Doğum günü', 'Hizmet yıl dönümü', 'Resmi tatil · 1 gün', 'Yılbaşı', 'Onaylandı', 'Bekliyor', 'Reddedildi'):
        assert x in m, x
    assert p.locator('header a[aria-label="Bildirimler, 2 yeni"]').inner_text() == '2'
    assert not [y for y in a.yollar if y.startswith('/admin')], a.yollar
    assert not p.evaluate('Object.keys(localStorage).some(k => k.indexOf("mobil") >= 0)')
    cek(p, 'ana')
    a = MobilApi(False)
    p = ac(t, a, 'ana')
    m = p.inner_text('body')
    for x in ('Bakiyeniz henüz girilmemiş', 'İK bakiyenizi henüz girmedi', 'Henüz izin talebiniz yok.', 'Yaklaşan kayıt yok.', 'Kalan —'):
        assert x in m, x
    assert p.locator('header a[aria-label="Bildirimler"]').inner_text() == ''
    cek(p, 'ana-bos')


def izin_talebi(t):
    a = MobilApi()
    p = ac(t, a, 'izin')
    assert p.locator('.tab').count() == len(gf.IZIN_TURLERI)
    cek(p, 'izin-bos')
    p.click('button:has-text("Yıllık izin")')
    expect(p.locator('button:has-text("Kuralı karşılamıyor")')).to_be_disabled()
    bas = bf.gun(200)
    p.fill('label:has-text("İzne çıkış") input', bas)
    p.fill('label:has-text("İzin dönüş") input', bf.gun(202))
    expect(p.locator('button:has-text("Sabah")')).to_be_disabled()
    assert 'Yarım gün seçimi henüz açılmadı' in p.inner_text('main')
    p.fill('input[type=search]', 'yok böyle biri')
    assert 'Eşleşen kişi yok.' in p.inner_text('main')
    p.fill('input[type=search]', '')
    p.locator('button.opt').first.click()
    assert 'vekil doğrudan aday' in p.inner_text('main') and 'Onay akışı: Aiko Tanaka, ardından İK' in p.inner_text('main')
    cek(p, 'izin-dolu')
    rev = a.rev
    a.rev = 99  # kayıt bu arada değişti: 409, ekran yenilenir, form durur
    p.click('button:has-text("Gönder")')
    expect(p.locator('[role=alert]')).to_contain_text('Kayıt değişti')
    ilk = a.yazmalar[-1]
    assert ilk[2]['version'] == rev and ilk[2]['start'] == bas and len(ilk[2]['deputy']) == 32
    a.kayip = True  # yanıt kaybolur, kayıt yazılmıştır: aynı kimlikle, ikinci kayıt oluşmaz
    n = len(a.talepler)
    p.click('button:has-text("Gönder")')
    p.wait_for_selector('text=Talep gönderildi')
    assert a.yazmalar[-1][1] == ilk[1] and a.yazmalar[-1][2]['version'] == 99 and len(a.talepler) == n + 1
    assert 'Aiko Tanaka' in p.inner_text('main') and 'Onay bekliyor' in p.inner_text('main')
    cek(p, 'izin-gonderildi')
    p.click('button:has-text("Yeni talep")')
    p.click('button:has-text("Evlilik izni")')
    p.fill('label:has-text("İzne çıkış") input', bas)
    expect(p.locator('label:has-text("İzin dönüş") input')).to_be_disabled()
    assert p.input_value('label:has-text("İzin dönüş") input') == bf.gun(202) and 'Bu tarihlerde zaten bir talebiniz var' in p.inner_text('[role=alert]')


def onaylar(t):
    a = MobilApi()
    pzt = next(i for i in range(10, 20) if gf.date.fromisoformat(bf.gun(i)).weekday() == 0)
    a.onay = [onay_kaydi('1', pzt, 3), onay_kaydi('2', pzt + 1, 1, first_name='<b>Sora</b>', last_name='Abe', kind_name='Mazeret izni')]
    ek = lambda x, st='pending', **k: dict({c: x[c] for c in ('id', 'starts', 'ends', 'first_name', 'last_name', 'title')}, status=st, **k)  # noqa: E731
    a.ekip_izin = [ek(x) for x in a.onay] + [dict(id=gf.kimlik('onay', '9'), starts=bf.gun(pzt + 2), ends=bf.gun(pzt + 8), status='approved', first_name='Hana', last_name='Ueda', title='Uzman')]
    p = ac(t, a, 'onay')
    k = p.locator('section[aria-label="İzin talebi"]')
    assert k.count() == 2 and 'Bekleyen 2' in p.inner_text('header')
    m = k.first.inner_text()
    for x in ('Mei Kimura', 'Hana Ueda', '<b>Sora</b> Abe', '3 gün', 'Sizin onayınız', 'İnsan Kaynakları', 'Ren Kobayashi'):
        assert x in m, x
    assert k.first.locator('[title="Bu talep"]').evaluate('e => e.style.gridColumn.replace(/ /g, "")') == '1/4'
    expect(k.first.locator('button:has-text("Reddet")')).to_be_disabled()
    assert 'Ret için gerekçe yazmak gerekir' in m
    cek(p, 'onay')
    a.onay[0]['version'] = 2
    k.first.locator('button:has-text("Onayla")').click()
    expect(p.locator('[role=alert]')).to_contain_text('Karar kaydedilemedi')
    k.first.locator('button:has-text("Onayla")').click()
    expect(k.first).to_contain_text('Onaylandı · İK onayına iletildi')
    assert a.yazmalar[-1] == ('PATCH', '/me/leave-approvals/' + gf.kimlik('onay', '1'), {'version': 2, 'action': 'approve'})
    assert 'Bekleyen 1' in p.inner_text('header') and k.count() == 2
    a.kayip = True
    k.nth(1).locator('button:has-text("Onayla")').click()
    p.wait_for_selector('text=Bekleyen talep kalmadı')
    cek(p, 'onay-bitti')
    p = ac(t, MobilApi(False), 'onay')
    assert 'Bekleyen 0' in p.inner_text('header') and 'Bekleyen talep kalmadı' in p.inner_text('main')


def talepler(t):
    a = MobilApi()
    p = ac(t, a, 'talep')
    sek = lambda x: p.click('nav[aria-label="Talep türleri"] button:has-text("%s")' % x)  # noqa: E731
    for s, not_ in (('Harcama', 'Harcama bildirimi henüz açılmadı'), ('Avans', 'Avans talebi henüz açılmadı'), ('Fazla mesai', 'Fazla mesai talebi mobilde henüz açılmadı'), ('Giriş-Çıkış', 'Konumla giriş-çıkış henüz açılmadı')):
        sek(s)
        m = p.inner_text('main')
        assert not_ in m, s
        assert '₺ ' not in m and '36,88' not in m and not [x for x in SAHTE if x in m], m
        assert p.locator('main input:enabled, main select:enabled, main textarea:enabled, main button.mb:enabled').count() == 0, s
        cek(p, 'talep-' + s.split('-')[0].split(' ')[0])
    p.click('button:has-text("Alan dışında")')
    expect(p.locator('button:has-text("Talep gönder")')).to_be_disabled()
    assert not a.yazmalar
    sek('Belge')
    p.click('main button:has-text("Maaş yazısı")')
    p.click('main button:has-text("Gönder")')
    assert 'Hitap edilecek kurumu yazın.' in p.inner_text('main') and 'Gerekçe yazın.' in p.inner_text('main')
    p.click('main button:has-text("bordro pusulası")')
    p.fill('main textarea', 'Kira sözleşmesi için gerekiyor')
    cek(p, 'talep-belge')
    a.kayip = True
    p.click('main button:has-text("Gönder")')
    p.wait_for_selector("text=Talebiniz İK'ya iletildi")
    y = a.yazmalar[-1]
    assert y[0] == 'PUT' and y[2]['kind'] == 'payslip' and len(y[2]['period']) == 7 and y[2]['institution'] is None and y[2]['period'] < bf.gun(0)[:7]
    cek(p, 'talep-gonderildi')
    p.click('text=Taleplerim\'e git')
    m = p.inner_text('main')
    assert m.count('TLP-') == 6 and 'Yıllık izin · 3 gün' in m and 'Maaş yazısı' in m and 'Bekliyor' in m, m
    cek(p, 'talep-liste')
    p.locator('main .rw:has-text("Ücretsiz izin")').click()
    m = p.inner_text('main')
    assert 'İzin talebi' in m and 'Birim amiri' in m and 'İnsan Kaynakları' in m and 'Bekliyor' in m
    cek(p, 'talep-detay')
    p.click('button:has-text("Geri çek")')
    p.click('[role=dialog] button:has-text("Geri çek")')
    p.wait_for_selector('text=geri çekildi')
    assert a.yazmalar[-1][2] == {'version': 1, 'action': 'cancel'}
    p.locator('main .rw:has-text("bordro pusulası)"):has-text("Bekliyor")').click()
    a.zorla[('PATCH', '/me/document-requests/' + y[1].split('/')[-1])] = (409, 'Talep artık iptal edilemez')
    p.click('button:has-text("Geri çek")')
    p.click('[role=dialog] button:has-text("Geri çek")')
    expect(p.locator('[role=alert]')).to_contain_text('Talep artık iptal edilemez')
    a.zorla.clear()
    p.click('button:has-text("Geri çek")')
    p.click('[role=dialog] button:has-text("Geri çek")')
    p.wait_for_selector('text=geri çekildi')
    assert a.yazmalar[-1][2] == {'version': 1} and not [x for x in a.yollar if x.startswith('/admin')]
    p = ac(t, MobilApi(False), 'talep')
    p.click('nav[aria-label="Talep türleri"] button:has-text("Taleplerim")')
    assert 'Henüz talep yok.' in p.inner_text('main')


def durumlar(t):
    for s in SAYFA:
        ac(t, MobilApi(), s, w=1440)  # masaüstünde de aynı 390 piksellik çerçeve
        for kod, metin in ((401, 'Oturumunuz sona ermiş'), (403, 'Bu sayfayı açma yetkiniz yok'), ((503, 'Kayıt servisi hazır değil'), 'Kayıtlar alınamadı')):
            a = MobilApi()
            a.zorla['/me'] = kod
            p = t.ac(a, KOK + SAYFA[s], w=390, h=844, bekle='#bky-durum h1:has-text("%s")' % metin)
            assert p.locator('nav').count() == 0 and not [x for x in SAHTE if x in p.inner_text('body')]
    a = MobilApi()
    a.ben = 'baglanmamis'
    p = t.ac(a, KOK + SAYFA['ana'], w=390, h=844, bekle='#bky-durum h1')
    p.wait_for_selector('text=Personel kaydınız henüz tanımlanmamış')


SIRA = (ana_sayfa, izin_talebi, onaylar, talepler, durumlar)


def main():
    with sync_playwright() as w:
        b = w.chromium.launch(executable_path=fx.CHROME, args=['--no-sandbox'])
        t = Dizi(b)
        secim = [x for x in sys.argv[1:] if x in globals()]
        for f in SIRA:
            if not secim or f.__name__ in secim:
                f(t)
        assert not t.hata, t.hata
        b.close()
    print('PASS')


if __name__ == '__main__':
    main()
