"""EXA-114: Belge Koçan'ın bütün ekranları tarayıcıda: talep, transfer, kullanım, iade, klasör, panolar, raporlar, çıktı ve formlar. Gerçek uç, gerçek PostgreSQL,
portalın güvenlik kuralı (CSP). Veritabanı yoksa atlanır. Bütün kişiler ve kayıtlar uydurmadır. BKY_GORSEL=DİZİN: ekran görüntüleri."""
import os, re, sys, unittest
from datetime import timedelta
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import test_belge_akis_postgres as F, test_belge_stok_browser as T  # noqa: E402
from aidexa_people.belge_kocan import kurallar as K  # noqa: E402
from aidexa_people.domain import today  # noqa: E402

GM, AY = F.GM, F.AY


@unittest.skipUnless(F.HAZIR, 'Dedicated PostgreSQL test database not configured')
class BelgeAkisTarayici(unittest.TestCase):
    for _s, _l in ((T.BelgeStokTarayici, ('kok', 'al', 'temizle', 'istemci', 'gonder', 'is_', 'oku', 'belge', 'satir', 'giris', 'dsatir', 'setUp', 'ac', 'dugme', 'bekle', 'cek', 'saglam', 'tasma')), (F.BelgeAkis, ('ver', 'talep', 'bul', 'onayla', 'depoda', 'sevk', 'teslim', 'subeye', 'zimmetle', 'kayit', 'kayit_onayla', 'donemde', 'hata_'))):
        for _ad in _l:
            if hasattr(_s, _ad): locals()[_ad] = getattr(_s, _ad)
    del _s, _l, _ad

    def kur(self):
        T.A.BelgeStokPostgres.kur(self)
        for b in ((GM, 'mali', 'lalt', 's1', 's1a', 't1'), (AY, 'lalt', 's1a', 't1')): self.is_('adm', 'kullanan', id=self.tur[b[0]], birimler=[self.u[x] for x in b[1:]])
        self.giris('mby', self.satir(son='100500')); self.giris('lby', self.satir(AY, '', '1', '2000'))

    def doldur(self):
        """Her ekranda kayıt olsun: açık talep, yoldaki transfer, zimmetli koçan, onaylı ve bekleyen kayıt, iade, klasör, asgari stok."""
        self.kur(); self.ver('bos', 'gm.mud', 'loj'); self.subeye(4); k = self.zimmetle(); self.k1 = k; no = lambda n: K.numara(k[1], k[2] + n, k[4]); g = today()
        with self.kok() as c: c.execute("UPDATE aidexa_people.bky_kocan SET zimmet_tarih=zimmet_tarih-45 WHERE zimmet_tarih IS NOT NULL; UPDATE aidexa_people.bky_giris SET tarih=tarih-50; UPDATE aidexa_people.bky_transfer SET tarih=tarih-45,gonderim=gonderim-45,teslim=teslim-45; UPDATE aidexa_people.bky_talep SET tarih=tarih-46")
        for i, a in enumerate((40, 33, 25, 18, 12, 6, 2)): self.kayit('sal', k, no(i * 3), no(i * 3 + 1), tarih=g - timedelta(days=a))
        self.kayit('sal', k, no(21), kayit='İptal', tarih=g - timedelta(days=1)); self.kayit('sal', k, no(22), kayit='Zayi', tarih=g - timedelta(days=1)); self.kayit_onayla('sby', 'sbm'); self.kayit('sal', k, no(23), no(25)); self.kayit('sal', k, no(26), kayit='İptal')
        b = self.u['s1']; self.is_('sby', 'sirtlik', birim=b, ad='Gider Makbuzu Klasörü', kisa='GMK'); s = self.oku('sby')['sirtliklar'][0]['id']; self.is_('sby', 'klasor', satirlar=[{'sirtlik': s, 'belge': self.tur[GM], 'no': 1, 'seri': k[1], 'ilk': k[2], 'son': k[2] + 9}])
        self.is_('adm', 'asgari', birim=b, degerler={self.tur[GM]: 9}); no2, = self.talep('sby', 's1', (GM, 2))['yeni']; self.onayla('sbm', no2); self.no2 = no2; no3, = self.talep('tbs', 't1', (GM, 2))['yeni']; self.onayla('ttm', no3); self.onayla('mby', no3); self.onayla('mmd', no3); self.no3 = no3
        no4, = self.talep('lal', 'lalt', (AY, 1))['yeni']; self.onayla('lby', no4); self.onayla('bos', no4); self.sevk('lby', no4, AY, 'loj', 1, kisi=self.k['lal']); self.talep('sal', 's1a', (GM, 1), nereden='s1')

    def ekranlar(self, kim, **k):
        """Görevin gördüğü bütün ekranlar açılır: hata, kütüphane dışı simge ve taşma olmaz."""
        p = self.ac(kim, **k); L = p.evaluate('gorunen()'); self.assertTrue(L)
        for e in L:
            p.evaluate('e=>go(e)', e); p.wait_for_timeout(120); self.assertEqual(self.hata, [], (kim, e)); self.assertEqual(p.evaluate(T.SIMGE_DISI), [], (kim, e)); self.tasma(p); self.cek(p, f"{'tel-' if k.get('w') else ''}{kim}-{e}")
        self.saglam(p); return p

    def git(self, p, e): p.evaluate('e=>go(e)', e)
    def adim(self, kim, ekran, *dugmeler, mesaj=None, ad=None, once=None):
        """Kişi ekranı açar, sırayla düğmelere basar, sonucu bildirimde görür."""
        p = self.ac(kim, ekran); once and once(p)
        for d in dugmeler: yer, a = d if isinstance(d, tuple) else ('#view', d); self.dugme(p, a, yer)
        if mesaj: self.bekle(p, mesaj, '#toast')
        ad and self.cek(p, ad); self.saglam(p); self.tasma(p); return p

    def test_talepten_teslime(self):
        """Talep > üç onay > transfer > gönderim onayı > sayım (eksikli) > teslim onayı; her adım ilgili kişinin ekranından."""
        self.kur(); t = str(self.tur[GM]); p = self.ac('sby', 'yeni-talep'); self.dugme(p, 'Ekle'); self.bekle(p, 'belgeyi seçin', '#toast'); p.select_option('#yt-k', t); p.fill('#yt-m', '3'); self.dugme(p, 'Ekle'); p.fill('#yt-c', 'Stok azaldı ' + T.KOTU); self.cek(p, 'akis-1-talep')
        self.dugme(p, 'Onaya gönder'); self.dugme(p, 'Onaya gönder', '#ovl'); self.bekle(p, 'Taleplerim', '#view h1'); self.bekle(p, 'Onay aşamasında', '#tb-tls'); p.locator('#tb-tls tr').first.click(); self.bekle(p, 'Onay süreci'); self.cek(p, 'akis-2-talep-ayrinti'); self.saglam(p)
        for k in ('sbm', 'mby', 'mmd'): self.adim(k, 'gelen-talepler', 'İncele ve onayla', 'Onayla', mesaj=re.compile('onay', re.I), ad='akis-3-onay-' + k)
        p = self.ac('mby', 'giden-transferler'); self.dugme(p, 'Transfer hazırla'); self.assertEqual(p.input_value(f'#th-{t}-n'), '3'); p.fill(f'#th-{t}-n', '9'); self.dugme(p, 'Listele'); self.bekle(p, 'onaylanan 3 koçan', '#view'); p.fill(f'#th-{t}-n', '2'); self.dugme(p, 'Listeyi güncelle'); self.bekle(p, '0 / 2 satır onaylandı'); self.dugme(p, 'Tümünü onayla'); self.cek(p, 'akis-4-transfer'); self.dugme(p, 'Transfer et'); self.dugme(p, 'Transfer et', '#ovl'); self.bekle(p, 'Gönderim onayında', '#tb-gdn'); self.saglam(p)
        self.adim('mmd', 'giden-transferler', 'İncele ve onayla', 'Gönderimi onayla', mesaj=re.compile('onay', re.I)); p = self.ac('sby', 'gelen-transferler'); self.dugme(p, 'Say ve teslim al'); p.locator('.stk-kay input').nth(1).uncheck(); self.dugme(p, 'Sayımı gönder'); self.bekle(p, 'açıklama zorunlu', '#toast'); p.fill('#say-e', 'Koliden çıkmadı'); self.cek(p, 'akis-5-sayim'); self.dugme(p, 'Sayımı gönder'); self.dugme(p, 'Sayımı gönder', '#ovl'); self.bekle(p, 'Teslim onayında', '#view'); self.saglam(p)
        p = self.adim('sbm', 'gelen-transferler', 'Teslimi onayla', 'Teslimi onayla'); self.bekle(p, 'Kısmi kabul', '#view'); self.dugme(p, 'Önizle'); self.bekle(p, 'Koliden çıkmadı', '#ovl .fpage'); self.assertEqual(p.locator('#ovl .stk-filigran').count(), 0); self.cek(p, 'akis-6-tutanak'); self.saglam(p)
        d = self.oku('sby'); self.assertEqual((len(self.depoda('sby', GM, 's1', 9)), d['talepler'][0]['durum']), (1, 'kabul'))

    def test_talepsiz_ve_red(self):
        self.kur(); p = self.ac('mby', 'giden-transferler'); self.dugme(p, 'Talepsiz transfer hazırla'); p.select_option('#th-a', self.u['t1']); p.select_option('#th-b', str(self.tur[GM])); self.dugme(p, 'Listele'); self.dugme(p, 'Tümünü onayla'); self.dugme(p, 'Transfer et'); self.bekle(p, 'sebebi zorunlu', '#toast'); p.fill('#th-s', 'Açılış stoğu'); self.dugme(p, 'Transfer et'); self.dugme(p, 'Transfer et', '#ovl'); self.bekle(p, 'Gönderim onayında', '#view')
        p = self.ac('mmd', 'giden-transferler-temsilcilik' if 'giden-transferler-temsilcilik' in self.ac('mmd').evaluate('gorunen()') and not self.ac('mmd', 'giden-transferler').get_by_role('button', name='İncele ve onayla').count() else 'giden-transferler'); self.dugme(p, 'İncele ve onayla'); self.dugme(p, 'Reddet'); self.dugme(p, 'Reddet', '#ovl'); self.bekle(p, 'zorunlu', '#ovl'); p.locator('#ovl textarea').fill('Yanlış birim'); self.dugme(p, 'Reddet', '#ovl'); self.bekle(p, 'Reddedildi', '#view'); self.bekle(p, 'Yanlış birim', '#view'); self.saglam(p)

    def test_kullanim_celiski_iade_klasor(self):
        self.kur(); self.subeye(); k = self.zimmetle(); no = lambda n: K.numara(k[1], k[2] + n, k[4]); p = self.ac('sal', 'kullanimlar'); self.dugme(p, re.compile('Kullanım Ekle')); p.fill('#dlg-ilk', no(0)); p.fill('#dlg-son', no(4)); self.cek(p, 'kul-1-ekle'); self.dugme(p, 'Onaya gönder', '#ovl'); self.bekle(p, 'Şube Belge Yöneticisi onayında (5)', '#view')
        self.dugme(p, re.compile('Kullanım Ekle')); p.fill('#dlg-ilk', no(5).lower()); p.select_option('#dlg-durum', label='Zayi edildi'); self.dugme(p, 'Onaya gönder', '#ovl'); self.bekle(p, re.compile('çıklama'), '#ovl .ferr, #ovl [role=alert], #ovl .err'); p.fill('#dlg-aciklama', 'Kayboldu'); self.dugme(p, 'Onaya gönder', '#ovl'); self.bekle(p, 'onayında (6)', '#view'); self.dugme(p, re.compile("Excel'den aktar")); self.dugme(p, 'Örnek listeyle dene'); self.bekle(p, '2 uygun', '#x-sonuc'); self.cek(p, 'kul-2-excel'); self.saglam(p)
        for r, n in (('sby', 'Şube Belge Yöneticisi'), ('sbm', 'Şube birim müdürü')): p = self.ac(r, 'kullanimlar'); self.dugme(p, re.compile(n + ' onayında')); p.locator('#view thead input[type=checkbox]').check(); self.bekle(p, '6 kayıt seçildi', '#view'); self.cek(p, 'kul-3-' + r); self.dugme(p, 'Seçilenleri onayla'); self.bekle(p, re.compile('onay', re.I), '#toast'); self.saglam(p)
        p = self.ac('sal', 'kullanimlar'); self.bekle(p, 'Toplam 6 kayıt', '#view'); self.dugme(p, 'Çelişki raporunu aç'); self.bekle(p, no(5).lower(), '#view'); self.cek(p, 'kul-4-celiski'); self.dugme(p, 'Düzelt'); self.dugme(p, 'Düzelt', '#ovl'); self.bekle(p, 'Düzeltildi', '#view'); self.saglam(p)
        self.git(p, 'iade-islemleri'); p.locator('#view thead input[type=checkbox]').check(); self.bekle(p, '5 kayıt seçildi', '#view'); self.cek(p, 'iade-1'); self.dugme(p, re.compile('İade gönder')); self.dugme(p, re.compile('İade'), '#ovl .mf, #ovl .mfoot, #ovl'); self.bekle(p, 'Geçmiş', '#view'); self.assertEqual(len(self.oku('sal')['iadeler']), 1); self.saglam(p)
        p = self.ac('sby', 'iade-islemleri'); self.dugme(p, 'Say ve teslim al'); self.cek(p, 'iade-2-sayim'); self.dugme(p, 'Teslim al'); self.dugme(p, 'Teslim al', '#ovl'); self.bekle(p, 'İade teslimi tamamlandı', '#view'); self.dugme(p, 'Önizle'); self.bekle(p, 'İZ', '#ovl .fpage'); self.assertEqual(p.locator('#ovl .stk-imza').nth(1).inner_text().count('sby'), 1); self.cek(p, 'iade-3-tutanak'); p.keyboard.press('Escape'); self.dugme(p, 'İade işlemleri'); self.dugme(p, re.compile('Dönemlik')); self.cek(p, 'iade-4-donem'); self.saglam(p)
        self.git(p, 'klasor-islemleri'); self.dugme(p, 'Sırtlık Ekle'); p.fill('#dlg-ad', 'Gider Makbuzu Şube'); self.dugme(p, 'Kaydet', '#ovl'); self.bekle(p, 'Klasör no', '#view'); p.get_by_label('1. satır: belge türü').select_option(str(self.tur[GM])); p.fill('#ks-0-seri', k[1]); p.fill('#ks-0-ilk', str(k[2])); p.fill('#ks-0-son', str(k[2] + 299)); p.get_by_label('1. satır: sırtlık adı').select_option(index=1); self.assertEqual(p.input_value('#ks-0-no'), '1'); self.dugme(p, 'Kaydet')
        self.bekle(p, 'Klasör sınırı aşılsın mı?', '#ovl'); self.cek(p, 'klasor-1-sinir'); self.dugme(p, 'Yine de tak', '#ovl'); self.bekle(p, 'GMŞ-1', '#view'); self.dugme(p, 'Klasördekiler'); self.cek(p, 'klasor-2'); self.dugme(p, 'Klasörler ve sırtlıklar'); self.cek(p, 'klasor-3'); self.saglam(p)

    def test_formlar_ayarlar_ve_cikti(self):
        self.doldur(); p = self.ac('adm', 'formlar'); e = p.locator('#fm-kagit .fe').nth(1); e.click(); k = e.bounding_box(); p.mouse.move(k['x'] + 5, k['y'] + 5); p.mouse.down(); p.mouse.move(k['x'] + 45, k['y'] + 25, steps=4); p.mouse.up(); self.bekle(p, 'Sürüm 1 taslağı', '#view'); y = p.locator('#fm-kagit .fe').nth(1).bounding_box(); self.assertAlmostEqual(y['x'] - k['x'], 40, delta=3); self.assertAlmostEqual(y['y'] - k['y'], 20, delta=3); self.cek(p, 'form-1')
        p.keyboard.press('ArrowRight'); self.dugme(p, 'Ekle'); self.dugme(p, 'Serbest metin' if p.get_by_role('button', name='Serbest metin').count() else re.compile('etin')); p.fill('#fm-m', 'Kurum notu'); p.press('#fm-m', 'Tab'); self.dugme(p, 'Kaydet (yeni sürüm)'); self.bekle(p, 'Geçerli', '#view'); self.assertEqual([(f['form'], f['surum']) for f in self.oku('sal')['formlar']], [('stok-giris', 1)]); self.cek(p, 'form-2'); self.dugme(p, 'Önizle'); self.bekle(p, 'Kurum notu', '#ovl'); p.keyboard.press('Escape'); self.dugme(p, 'Klasör sırtlığı'); self.cek(p, 'form-3-sirtlik'); self.saglam(p); self.tasma(p)
        self.git(p, 'tanimlar'); self.dugme(p, 'Onay akışları'); self.cek(p, 'akislar'); p.get_by_role('button', name=re.compile('adımı çıkar')).first.click(); self.dugme(p, 'Kaydet'); self.bekle(p, 'onay adımları kaydedildi', '#toast'); self.dugme(p, 'Durumlar'); self.dugme(p, 'Durum Ekle'); p.fill('#dlg-ad', 'Yırtıldı'); p.select_option('#dlg-tur', 'İptal'); self.dugme(p, 'Kaydet', '#ovl'); self.bekle(p, 'Yırtıldı', '#view'); self.cek(p, 'durumlar'); self.saglam(p)
        self.git(p, 'ayarlar')
        for s in ('Onay ve kayıt kuralları', 'İade kuralları', 'Bildirimler', 'Raporlar', 'Kurum bilgileri'): self.dugme(p, s); self.cek(p, 'ayar-' + s.split()[0]); self.tasma(p)
        p.set_input_files('.stk-gz', {'name': 'a.png', 'mimeType': 'image/png', 'buffer': __import__('base64').b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==')}); self.bekle(p, 'Logoyu kaldır', '#view'); self.dugme(p, 'Onay ve kayıt kuralları'); p.fill('#ay-gecikme_saat', '48'); self.dugme(p, 'Kaydet'); self.bekle(p, re.compile('ayar|kaydedildi', re.I), '#toast'); self.assertEqual(self.oku()['genel']['gecikme_saat'], 48); self.saglam(p)
        self.git(p, 'rapor-birim-bazli-stok'); self.dugme(p, 'Önizle'); self.bekle(p, 'Sayfa 1 /', '#ovl'); self.cek(p, 'cikti-rapor'); p.keyboard.press('Escape')
        with p.expect_download() as d: self.dugme(p, 'Excel')
        self.assertTrue(d.value.suggested_filename.endswith('.xlsx')); self.git(p, 'stok-girisi'); self.assertEqual(p.inner_text('#ovl'), ''); self.dugme(p, 'İptal et'); p.locator('#ovl textarea').fill('Yanlış aralık'); self.dugme(p, 'Girişi iptal et', '#ovl'); self.bekle(p, re.compile('transfer edilmiş|iptal edildi', re.I)); self.saglam(p)

    def test_telefonda_butun_ekranlar(self): self.doldur(); self.ekranlar('sby', w=390, h=844); self.ekranlar('adm', w=390, h=844)

    def test_butun_gorevlerin_ekranlari(self):
        self.doldur(); self.assertEqual(set(self.ekranlar('adm').evaluate('gorunen()')), {e for e, r in K.EKRAN.items() if 'gm.adm' in r})
        for k in ('mby', 'mmd', 'lal', 'den', 'sby', 'sbm', 'sal', 'tbs', 'ttm'): self.ekranlar(k)


if __name__ == '__main__': unittest.main()
