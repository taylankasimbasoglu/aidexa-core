"""EXA-133 · Benim Sayfam › Kural ve talimat › Tebliğler: okuma şartı, ekler, kısa sınav, soru, imzalı belge (sentetik sunucu, gerçek CSP).

Süre, kişi, dosya ve onay kuralları gerçek PostgreSQL ile tests/test_teblig_okuma_postgres.py içindedir; burada ekranın davranışı denenir.
"""
import base64
import sys
import time
from datetime import timedelta
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import ik_benim_fixture as bf  # noqa: E402
import ik_gercek_fixture as gf  # noqa: E402
from aidexa_people import teblig_okuma as mo  # noqa: E402
from aidexa_people.domain import today  # noqa: E402
from hassas_ornek import png  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
from test_ik_benim_sayfam_gercek_browser import ac, bekle, sekme  # noqa: E402
from test_ik_organizasyon_gercek_browser import Dizi  # noqa: E402
from test_ik_rapor_ayar_gercek_browser import cek  # noqa: E402

T1, T2, PDF, RESIM = (gf.kimlik('tb', x) for x in ('1', '2', 'pdf', 'resim'))
gun = lambda n: str(today() + timedelta(days=n))  # noqa: E731
AN = '2026-12-20T09:00:00+03:00'
SORU = [dict(s='Kapı kaçta açılır?', o=['08.00', '09.00'], d=1)]
BOLUM = 'section[aria-label="Tebliğler"]'


class OkumaApi(bf.BenimApi):
    """sn: bütün belgelerde en az okuma süresi. Ek dosyaları gerçek PDF ve PNG'dir."""
    def __init__(self, pdf, sn=2, ekler=True, sinav=True, imza=True):
        super().__init__(); self.tb_sn, self.tb_dosya, self.tb_acildi, self.tb_okundu, self.tb_parca, self.tb_sorular = sn, {PDF: ('application/pdf', pdf), RESIM: ('image/png', png())}, {}, {}, {}, []
        self.tb_satirlar = {T1: dict(id=T1, no='DFD-TBL-2026-0007', revizyon=1, rev='R1', konu='Depo giriş saatleri', tur='Tebliğ', oncelik='Önemli', imza=imza, yururluk=gun(3), hazirlayanAd='Aiko Tanaka', yayinAt=AN, yayinDurumu='yayinda', acildi=None, onay=None, imzaAt=None, dosya=None, son=gun(5), bitti=False, gecikti=False, izinli=False, durum='yeni'),
                         T2: dict(id=T2, no='DFD-TBL-2026-0002', revizyon=0, rev='R0', konu='Eski duyuru', tur='Duyuru', oncelik='Normal', imza=False, yururluk=gun(-9), hazirlayanAd='Aiko Tanaka', yayinAt=AN, yayinDurumu='yayinda', acildi=AN, onay=AN, imzaAt=None, dosya=None, son=gun(-5), bitti=True, gecikti=False, izinli=False, durum='tamam')}
        self.tb_metin = '\n\n'.join('%d. madde: depo kapısı saat 09.00’da açılır. <b>kalın değil</b>' % i for i in range(1, 60)); self.tb_ekler = [(PDF, 'Kılavuz', 'onay'), (RESIM, 'Kroki', 'bilgi')] if ekler else []; self.tb_sinav = SORU if sinav else []

    def tb_belgeler(self, i):
        L = [dict(belge=i, ad='Tebliğ metni', tip='ana', bicim=None, boyut=None)] + ([dict(belge=d, ad=a, tip=t, bicim=self.tb_dosya[d][0], boyut=len(self.tb_dosya[d][1])) for d, a, t in self.tb_ekler] if i == T1 else [])
        for b in L: k = (i, b['belge']); b.update(okundu=AN if i == T2 else self.tb_okundu.get(k), kalan=self.tb_kalan(k), acildi=k in self.tb_acildi)
        return L

    def tb_kalan(self, k): return max(0, -int(-(self.tb_sn - (time.time() - self.tb_acildi[k])) // 1)) if k in self.tb_acildi else self.tb_sn

    def oku(self, yol):
        if yol == '/me/notices': return dict(today=gun(0), items=list(self.tb_satirlar.values()))
        if yol.startswith('/me/notices/'):
            i = yol.split('/')[3]; return dict(self.tb_satirlar[i], metin=self.tb_metin if i == T1 else 'Kısa metin.', belgeler=self.tb_belgeler(i), sinav=[dict(s=q['s'], o=q['o']) for q in self.tb_sinav] if i == T1 else [], sorular=self.tb_sorular, dosyaMb=1, beyan=mo.BEYAN)
        return super().oku(yol)

    def yaz(self, yontem, yol, d):
        if not yol.startswith('/me/notices/'): return super().yaz(yontem, yol, d)
        _, _, _, i, islem, *ek = yol.split('/'); t = self.tb_satirlar[i]; k = (i, d.get('belge')); O = mo.TebligOkuma(gf.DogrulayanStore(), None)
        if islem == 'open': gf.dogrula(O.ac, self.ben, i, d); self.tb_acildi.setdefault(k, time.time()); t.update(acildi=AN, durum='okunuyor'); return 200, dict(kalan=self.tb_kalan(k))
        if islem == 'questions': gf.dogrula(O.sor, self.ben, i, ek[0], d); self.tb_sorular.append(dict(id=ek[0], soru=d['soru'], at=AN, yanit=None, yanit_at=None)); return 200, dict(id=ek[0])
        if islem == 'signed' and len(ek) == 1: gf.dogrula(O.baslat, self.ben, ek[0], d, 'imza', i); self.tb_parca[ek[0]] = [b'', -(-d['boyut'] // mo.PARCA)]; return 200, dict(parca=self.tb_parca[ek[0]][1], parcaBoyu=mo.PARCA)
        if islem == 'signed':
            p = self.tb_parca[ek[0]]; p[0] += base64.b64decode(d['icerik']); son = int(ek[1]) == p[1] - 1
            if son: self.tb_dosya[ek[0]] = ('application/pdf', p[0]); t.update(dosya=ek[0], imzaAt=AN, durum='tamam', bitti=True)
            return 200, dict(hazir=son)
        assert islem == 'ack'; gf.dogrula(O.onayla, self.ben, i, d)
        if not self.tb_okundu.get(k):
            if self.tb_kalan(k) or d['sona'] is not True: return 409, {'error': 'Belge sonuna kadar okunmadan onaylanamaz'}
            self.tb_okundu[k] = AN
        n = sum(not b['okundu'] for b in self.tb_belgeler(i))
        if n: return 200, dict(onay=False, kalan=n)
        if self.tb_sinav and d['yanitlar'] is None: return 200, dict(onay=False, kalan=0, sinav=True)
        y = sum(a != q['d'] for a, q in zip(d['yanitlar'] or [], self.tb_sinav))
        if y: return 200, dict(onay=False, kalan=0, sinav=True, yanlis=y)
        t.update(onay=AN, durum='imza' if t['imza'] else 'tamam', bitti=not t['imza']); return 200, dict(onay=True, at=AN, imza=t['imza'])

    def handler(self, sonraki):
        asil = super().handler(sonraki)

        def handle(route):
            y = route.request.url
            if '/me/notices/' in y and '/files/' in y: self.acilan.append(y); b = self.tb_dosya[y.split('/files/')[1]]; return route.fulfill(status=200, content_type=b[0], body=b[1], headers={'Content-Disposition': 'attachment'})
            return asil(route)
        return handle


def kutu(p): return p.get_by_role('checkbox', name='Okudum, anladım, kabul ediyorum')
def sona(p): p.evaluate("() => { const k = document.getElementById('tb-kutu'); k.scrollTop = k.scrollHeight }")


def onayla(p, ad):
    bekle(p, "!document.querySelector('.tbonay input').disabled"); kutu(p).check(); p.get_by_role('button', name=ad, exact=True).click()


def okuma(t, pdf):
    a = OkumaApi(pdf); p = ac(t, a); p.wait_for_selector('text=Bekleyen 1 tebliğiniz var'); cek(p, 'okuma-0-ozet'); p.get_by_role('button', name='Tebliğleri aç').click(); b = p.locator(BOLUM); b.wait_for(); assert 'Eski duyuru' not in b.inner_text(); cek(p, 'okuma-1-liste')
    b.get_by_role('button', name='Tamamlananları göster (1)').click(); assert 'Eski duyuru' in b.inner_text(); b.get_by_role('button', name='Depo giriş saatleri: oku').click(); p.wait_for_selector('.tbmetin'); assert '<b>kalın değil</b>' in b.inner_text()
    assert kutu(p).is_disabled() and p.get_by_role('button', name='Onayla ve sıradakine geç').is_disabled(); p.wait_for_selector('.tbsart:has-text("saniye var")'); cek(p, 'okuma-2-metin')
    bekle(p, "document.querySelector('.tbsart').innerText === 'Belgeyi sonuna kadar okuyun.'"); p.wait_for_timeout(1000); assert kutu(p).is_disabled() and p.inner_text('.tbsart') == 'Belgeyi sonuna kadar okuyun.'  # süre doldu, sona inilmedi
    sona(p); onayla(p, 'Onayla ve sıradakine geç')
    p.wait_for_selector('#tb-pdf canvas'); assert p.locator('#tb-pdf > div').count() == 3 and kutu(p).is_disabled() and p.locator('.tbtab[aria-pressed=true]').inner_text().startswith('Kılavuz'); sona(p); p.wait_for_selector('.tbsart:has-text("Kutunun açılmasına")'); p.wait_for_timeout(400)
    koyu = p.evaluate("() => { const c = [...document.querySelectorAll('#tb-pdf canvas')].pop(), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 0; i < d.length; i += 4) if (d[i] < 90) n++; return n }"); assert koyu > 200, koyu; cek(p, 'okuma-3-pdf')
    onayla(p, 'Onayla ve sıradakine geç'); p.wait_for_selector('.tbkutu img'); onayla(p, 'Onayla'); p.wait_for_selector('h3:has-text("Kısa sınav")'); g = p.get_by_role('button', name='Yanıtları gönder ve onayla'); g.click(); p.wait_for_selector('[role=alert]:has-text("Bütün soruları")')
    p.get_by_label('08.00').check(); g.click(); p.wait_for_selector('[role=alert]:has-text("1 yanıt yanlış")'); assert not a.tb_satirlar[T1]['onay']; p.get_by_label('09.00').check(); cek(p, 'okuma-4-sinav'); g.click(); p.wait_for_selector('text=ıslak imzalı belgeyi de yükleyin'); assert a.tb_satirlar[T1]['onay'] and 'Okudum, anladım, kabul ediyorum' in b.inner_text()
    d = p.locator('#tb-imza'); d.set_input_files(dict(name='belge.docx', mimeType='application/msword', buffer=b'PK\x03\x04')); p.wait_for_selector('[role=alert]:has-text("önce PDF olarak kaydedin")'); d.set_input_files(dict(name='b.pdf', mimeType='application/pdf', buffer=b'%PDF-1.4 bozuk')); p.wait_for_selector('[role=alert]:has-text("PDF açılamadı")')
    d.set_input_files(dict(name='b.png', mimeType='image/png', buffer=b'\x89PNG\r\n\x1a\n' + b'0' * 1048576)); p.wait_for_selector('[role=alert]:has-text("en çok 1 MB")'); buyuk = png() + b'\0' * 900000; d.set_input_files(dict(name='Ad Soyad.png', mimeType='image/png', buffer=buyuk)); p.wait_for_selector('text=İmzalı belgeniz yüklendi'); assert a.tb_dosya[a.tb_satirlar[T1]['dosya']][1] == buyuk; cek(p, 'okuma-5-imza')
    p.get_by_role('button', name='Tebliğlere dön').click(); p.wait_for_selector('text=Bekleyen tebliğiniz yok'); sekme(p, 'ozet'); p.wait_for_timeout(200); assert 'tebliğiniz var' not in p.inner_text('main')


def kisa(t, pdf):
    """Kutuya sığan metin sona gelmiş sayılır; yalnız süre beklenir. Soru, hata ve telefon görünümü."""
    a = OkumaApi(pdf, sn=1, ekler=False, sinav=False, imza=False); a.tb_metin = 'Tek satır.'; p = ac(t, a, w=390, h=844); sekme(p, 'talimat'); p.get_by_role('button', name='Depo giriş saatleri: oku').click(); p.wait_for_selector('.tbmetin')
    p.get_by_role('button', name='Sorum var').click(); p.get_by_label('Sorunuz').fill('Cumartesi de geçerli mi?'); p.get_by_role('button', name='Soruyu gönder').click(); p.wait_for_selector('text=Yanıt bekleniyor'); assert len(a.tb_sorular) == 1; cek(p, 'okuma-6-telefon'); assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    y = '/me/notices/%s/ack' % T1; bekle(p, "!document.querySelector('.tbonay input').disabled"); a.zorla = {('PUT', y): 503}; kutu(p).check(); p.get_by_role('button', name='Onayla', exact=True).click(); p.wait_for_selector('[role=alert]:has-text("Servis hazır değil")'); assert not a.tb_satirlar[T1]['onay']
    a.zorla = {}; p.get_by_role('button', name='Onayla', exact=True).click(); p.wait_for_selector('text=Tebliğ tamamlandı'); assert a.tb_satirlar[T1]['bitti']
    a = OkumaApi(pdf); a.zorla = {'/me/notices': 503}; p = ac(t, a); sekme(p, 'talimat'); p.wait_for_selector(BOLUM + ' [role=alert]'); a.zorla = {}; p.locator(BOLUM).get_by_role('button', name='Yeniden dene').click(); p.wait_for_selector('text=Depo giriş saatleri')


def hazir(t, pdf):
    """Dışarıda hazırlanan ana belge: metin açıklama olarak üstte durur, belge açılıp sonuna inilmeden onaylanmaz."""
    a = OkumaApi(pdf, sn=1, ekler=False, sinav=False, imza=False); a.tb_metin = 'Önce kapağı okuyun.'; asil = a.tb_belgeler; a.tb_belgeler = lambda i: asil(i) if i != T1 else [dict(belge=PDF, ad='Depo Talimatı', tip='ana', bicim='application/pdf', boyut=len(pdf), okundu=a.tb_okundu.get((i, PDF)), kalan=a.tb_kalan((i, PDF)), acildi=(i, PDF) in a.tb_acildi)]
    p = ac(t, a, w=390, h=844); sekme(p, 'talimat'); p.get_by_role('button', name='Depo giriş saatleri: oku').click(); p.wait_for_selector('#tb-pdf canvas'); b = p.locator(BOLUM); assert 'Önce kapağı okuyun.' in b.inner_text() and 'DFD-TBL-2026-0007 / R1' in b.inner_text() and not p.locator('.tbmetin').count()
    p.wait_for_timeout(1300); assert kutu(p).is_disabled(); cek(p, 'okuma-7-hazir-belge'); sona(p); onayla(p, 'Onayla'); p.wait_for_selector('text=Tebliğ tamamlandı'); assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch(); s = b.new_page(); s.set_content(''.join('<div style="break-after:%s"><h1>Sayfa %d</h1><p>Depo kılavuzu ğüşıöç</p></div>' % ('auto' if i == 3 else 'page', i) for i in (1, 2, 3))); pdf = s.pdf(format='A4'); t = Dizi(b)
        for f in [f for f in (okuma, kisa, hazir) if f.__name__ in sys.argv] or (okuma, kisa, hazir): f(t, pdf)
        b.close(); assert not t.hata, t.hata[:5]
    print('PASS')


if __name__ == '__main__': main()
