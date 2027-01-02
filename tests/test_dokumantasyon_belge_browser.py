"""EXA-16: doküman ekranları tarayıcıda; yükleme, onay, yayın, kilit ve dosya açma. Gerçek uç ve gerçek PostgreSQL, clamd taklidi; veritabanı yoksa atlanır. Bütün kişiler ve kayıtlar uydurmadır."""
import io, sys, unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import test_dokumantasyon_belge_postgres as P  # noqa: E402
import test_dokumantasyon_browser as Q  # noqa: E402

A = P.A


def pdf(sayfa=2):
    from reportlab.pdfgen import canvas
    b = io.BytesIO(); c = canvas.Canvas(b)
    for i in range(sayfa): c.setFont('Helvetica-Bold', 24); c.drawString(72, 740, 'Deneme sayfa %d' % (i + 1)); c.setFillColorRGB(.1, .4, .9); c.rect(72, 500, 300, 180, fill=1); c.showPage()
    c.save(); return b.getvalue()
def png():
    from PIL import Image
    b = io.BytesIO(); Image.new('RGB', (800, 500), (29, 99, 237)).save(b, 'PNG'); return b.getvalue()


@unittest.skipUnless(A.HAZIR, 'Dedicated PostgreSQL test database not configured')
class BelgeTarayici(P.Kurulum, unittest.TestCase):
    for _ad in P.ORTAK: locals()[_ad] = getattr(A.DokumantasyonPostgres, _ad)
    for _ad in ('sunucu', 'menu', 'git', 'bas', 'bekle', 'kapandi', 'cek', 'saglam'): locals()[_ad] = getattr(Q.DokumantasyonTarayici, _ad)
    ekran = Q.DokumantasyonTarayici.ac; del _ad

    def setUp(self):
        P.Kurulum.setUp(self); self.hata_ = []; self.pw = Q.sync_playwright().start(); self.addCleanup(self.pw.stop); self.tar = Q.DT.tarayici(self.pw); self.addCleanup(self.tar.close)
    def sec(self, p, ad, b): p.locator('dialog [name=dosya]').set_input_files({'name': ad, 'mimeType': 'application/octet-stream', 'buffer': b})
    def dolu(self, p): return p.evaluate("()=>{const c=document.querySelector('.sayfalar canvas');if(!c||!c.width)return 0;const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;for(let i=0;i<d.length;i+=4)if(d[i]<80&&d[i+2]>180)n++;return n}")
    def cizildi(self, p): p.wait_for_selector('.sayfalar canvas'); p.wait_for_function("()=>{const c=document.querySelector('.sayfalar canvas'),d=c.getContext('2d').getImageData(c.width/3|0,c.height/3|0,1,1).data;return d[2]>180&&d[0]<80}")

    def test_yuklemeden_yayina(self):
        self.kur(); p = self.ekran('sef'); self.bekle(p, 'Hareket yok'); self.cek(p, 'd01-bos'); self.git(p, 'Kütüphane'); p.get_by_role('button', name='Lojistik Dolabı').click(); self.bekle(p, 'Bu dolapta doküman yok'); self.bas(p, 'Yeni doküman')
        self.bas(p, 'Taslak olarak kaydet', 'dialog'); self.bekle(p, 'Bir dosya seçin.', 'dialog'); self.sec(p, 'zararli.exe', b'x'); self.bekle(p, 'Bu dosya türü eklenemez.', 'dialog'); self.sec(p, Q.KOTU.replace('"', '').replace('/', '') + '.pdf', pdf()); p.locator('dialog [name=ad]').fill(Q.KOTU[:60])
        p.locator('dialog [name=tip]').select_option(label='Sözleşme'); p.locator('dialog [name=firma]').fill('Deneme Firma'); self.cek(p, 'd02-yeni'); self.bas(p, 'Taslak olarak kaydet', 'dialog'); self.kapandi(p); self.bekle(p, 'SOZ-0001'); self.assertEqual(p.evaluate('location.hash')[:5], '#dok-'); self.cek(p, 'd03-taslak')
        self.bas(p, 'Onaya gönder'); self.bekle(p, 'Onay bekliyor'); p.get_by_role('tab', name='Onay').click(); self.bekle(p, 'Kenji Sato'); self.cek(p, 'd04-onay')
        o = self.ekran('gm'); self.assertIn('Onay Bekleyenler', self.menu(o)); self.git(o, 'Onay Bekleyenler'); self.cek(o, 'd05-bekleyen'); o.locator('main .bag').first.click(); self.bekle(o, 'Doküman bilgileri'); self.bas(o, 'Görüntüle'); self.cizildi(o); self.assertEqual(o.locator('.sayfalar>div').count(), 2); self.assertEqual(o.inner_text('.dam'), 'TASLAK'); self.cek(o, 'd06-gor'); self.bas(o, 'Kapat', 'dialog'); self.kapandi(o)
        self.bas(o, 'Onayla'); self.bekle(o, 'yayınlandı', '#bildir'); self.bekle(o, 'Yayında'); self.assertEqual(o.locator('.dz .ax-dugme', has_text='Düzeltmeye al').count(), 0)
        p.reload(); self.bekle(p, 'R0'); self.bas(p, 'Düzeltmeye al'); self.bekle(p, 'Haruto Mori düzeltiyor.'); self.cek(p, 'd07-kilitli'); self.bas(p, 'Geri ver'); self.bas(p, 'Geri ver', 'dialog'); self.bekle(p, 'en az 5 karakterle', 'dialog'); p.locator('dialog textarea').fill('Madde 4 değişti'); self.sec(p, 'Yeni.pdf', pdf(1)); self.cek(p, 'd08-geriver'); self.bas(p, 'Geri ver', 'dialog'); self.kapandi(p)
        p.get_by_role('tab', name='Sürümler').click(); self.bekle(p, 'Madde 4 değişti'); self.cek(p, 'd09-surumler'); p.get_by_role('tab', name='Hareketler').click(); self.bekle(p, 'R0 görüntülendi'); self.git(p, 'Üzerimdekiler'); self.cek(p, 'd10-uzerimde'); self.git(p, 'Genel Durum'); self.bekle(p, 'Son hareketler'); self.cek(p, 'd11-genel'); self.saglam(p)

    def test_hassas_resim_tarama_ve_telefon(self):
        self.kur(); self.yeni(dosya='Tarama.png', icerik=png(), hassas=True, ad='Taranmış Sözleşme'); p = self.ekran('sef', w=390, h=844); self.cek(p, 'm01-genel'); p.locator('#menu-ac').click(); self.git(p, 'Üzerimdekiler'); self.bekle(p, 'Arşiv numarası bekleniyor'); self.cek(p, 'm02-uzerimde'); p.locator('main .bag').first.click(); self.bekle(p, 'Hassas'); self.cek(p, 'm03-dokuman')
        self.assertEqual(p.get_by_role('button', name='İndir').count(), 0); self.bas(p, 'Görüntüle'); self.cizildi(p); self.bekle(p, 'Ekran görüntüsü tamamen engellenemez', 'dialog'); self.cek(p, 'm04-gor'); self.bas(p, 'Kapat', 'dialog'); self.kapandi(p)
        self.bas(p, 'Arşiv numarasını yaz'); p.locator('dialog [name=arsiv_no]').fill('2026-000415'); self.bas(p, 'Kaydet', 'dialog'); self.kapandi(p); p.get_by_role('button', name='Onaya gönder').wait_for(); self.bas(p, 'Yetkiyi daralt'); p.locator('dialog label', has_text='Aiko Kondo').click(); self.cek(p, 'm05-yetki'); self.bas(p, 'Kaydet', 'dialog'); self.kapandi(p); self.bekle(p, 'Kişiye özel'); self.saglam(p)

    def test_ayarlar_siralama_suzme_ve_kilit(self):
        self.kur(); a, b = self.yayinda(ad='Zemin Sözleşmesi'), self.yayinda(ad='Araç Sözleşmesi'); self.yap('ipk', 'dok_al', a); p = self.ekran('dy'); self.git(p, 'Ayarlar ve Tanımlar'); p.get_by_role('tab', name='Doküman tipleri').click(); self.cek(p, 'd20-tipler'); p.locator('tr', has_text='Talimat').get_by_role('button', name='Düzenle').click()
        for ad in ('Kenji Sato', 'Haruto Mori'): p.locator('dialog label', has_text=ad).click()
        self.bekle(p, 'Seçim sırası: 1. Kenji Sato, 2. Haruto Mori', 'dialog'); self.cek(p, 'd21-tip'); self.bas(p, 'Kaydet', 'dialog'); self.kapandi(p); self.assertEqual([k['ad'] for k in next(t for t in self.oku('dy')['yapi']['tipler'] if t['ad'] == 'Talimat')['onaylayanlar']], ['Kenji Sato', 'Haruto Mori'])
        p.get_by_role('tab', name='Uyarılar ve sınırlar').click(); p.get_by_label('Dosya sınırı, MB').fill('20'); p.get_by_label('Dosya sınırı, MB').blur(); p.get_by_role('switch').click(); self.bekle(p, 'Değişti'); self.cek(p, 'd22-sinir'); self.bas(p, 'Kaydet'); self.bekle(p, 'Ayarlar kaydedildi.', '#bildir'); self.assertEqual(self.oku('dy')['yapi']['ayar'], {'dosya_mb': 20, 'onay_hatirlat': False}); self.saglam(p)
        s = self.ekran('sef'); self.git(s, 'Kütüphane'); s.get_by_role('button', name='Lojistik Dolabı').click(); adlar = lambda: s.locator('tbody .bag').all_inner_texts(); s.get_by_label('Doküman: sırala').click(); self.assertEqual(adlar(), ['Araç Sözleşmesi', 'Zemin Sözleşmesi']); self.cek(s, 'd23-dolap'); s.get_by_label('Durum: filtrele').click(); s.locator('#suzac label', has_text='Düzeltiliyor').click(); self.assertEqual(adlar(), ['Zemin Sözleşmesi']); s.keyboard.press('Escape'); self.assertEqual(s.locator('#suzac').count(), 0)
        self.git(s, 'Birim Yetkileri'); self.bekle(s, 'Kilitli dokümanlar'); self.cek(s, 'd24-yetki'); self.bas(s, 'Kilidi aç'); self.bekle(s, 'Aiko Kondo', 'dialog'); self.bas(s, 'Kilidi aç', 'dialog'); self.kapandi(s); self.assertEqual(self.dok('sef', a)['durum'], 'yayinda'); self.saglam(s)

    def test_kalite_yetkisi_olmayan_vekil_ve_bildirim_adresi(self):
        self.kur(onay=('ipk',)); no = self.yeni()['dokuman']; self.yap('sef', 'dok_gonder', no); self.izin('ipk', 'dis'); p = self.ekran('dis', Q.B + f'#dok-{no}'); self.bekle(p, 'Doküman bilgileri'); self.assertEqual(self.menu(p), ['Onay Bekleyenler', 'Dolap Talepleri']); self.cek(p, 'd30-vekil'); self.bas(p, 'Geri gönder'); p.locator('dialog textarea').fill('Ek eksik'); self.bas(p, 'Geri gönder', 'dialog'); self.kapandi(p); self.bekle(p, 'Yazara geri gönderildi.', '#bildir'); self.bekle(p, 'Sizi bekleyen onay yok'); self.saglam(p)
        s = self.ekran('sef', Q.M + f'#dok-{no}'); self.bekle(s, 'Geri gönderildi:'); self.cek(s, 'd31-geri'); s.evaluate("location.hash='#dok-999999'"); self.bekle(s, 'size açık değil'); self.saglam(s)

    def test_tarama_kurulu_degilse_ve_virus(self):
        self.kur(); p = self.ekran('sef'); self.bas(p, 'Yeni doküman'); self.sec(p, 'Kötü.pdf', b'%PDF-' + P.VIRUS); self.bas(p, 'Taslak olarak kaydet', 'dialog'); self.bekle(p, 'virüs bulundu', 'dialog'); self.cek(p, 'd40-virus'); self.sec(p, 'Bozuk.pdf', b'%PDF-1.4 bozuk'); self.bas(p, 'Taslak olarak kaydet', 'dialog'); self.kapandi(p); self.bas(p, 'Görüntüle'); self.bekle(p, 'PDF açılamadı', 'dialog'); self.hata_.clear() if all('pdf' in x.lower() for x in self.hata_) else None
        with P.mock.patch.dict(P.os.environ, {P.tarama.ANAHTAR: ''}): p.reload(); self.bekle(p, 'Doküman bilgileri'); self.git(p, 'Genel Durum'); self.bas(p, 'Yeni doküman'); self.bekle(p, 'virüs taraması kurulu değil', 'dialog'); self.sec(p, 'Deneme.pdf', pdf()); self.bas(p, 'Taslak olarak kaydet', 'dialog'); self.bekle(p, 'Sistem yöneticisine', 'dialog')
        self.saglam(p)


if __name__ == '__main__': unittest.main()
