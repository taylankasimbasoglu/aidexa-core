"""EXA-114: Belge Koçan 1. aşama ekranları tarayıcıda, portalın güvenlik kuralıyla (CSP), gerçek uç ve gerçek PostgreSQL ile. Veritabanı yoksa atlanır
(GitHub'da acceptance/run-postgres.sh içinde çalışır). Bütün kişiler ve kayıtlar uydurmadır. BKY_GORSEL=DİZİN: ekran görüntüleri."""
import io, os, re, sys, unittest, zipfile
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import test_belge_stok_postgres as A  # noqa: E402

if A.HAZIR:
    import arsiv_tarayici as AT, belge_stok
    from test_arsiv_browser import SIMGE_DISI
    from playwright.sync_api import sync_playwright
GORSEL = os.getenv('BKY_GORSEL')
KOTU = '<img src=x onerror="window.kotu=1">'  # ekranda yazı olarak görünmeli, çalışmamalı


@unittest.skipUnless(A.HAZIR, 'Dedicated PostgreSQL test database not configured')
class BelgeStokTarayici(unittest.TestCase):
    """Kurulum ve yardımcılar test_belge_stok_postgres ile aynıdır."""
    for _ad in ('kok', 'al', 'temizle', 'istemci', 'gonder', 'is_', 'oku', 'belge', 'kur', 'satir', 'giris', 'dsatir'): locals()[_ad] = getattr(A.BelgeStokPostgres, _ad)
    del _ad

    def setUp(self):
        A.BelgeStokPostgres.setUp(self); self.addCleanup(A.BelgeStokPostgres.tearDown, self); self.hata = []
        with self.kok() as c: c.execute("UPDATE aidexa_people.person SET first_name=%s WHERE subject=%s", (KOTU, self.k['bos'])); c.execute("UPDATE aidexa_people.person SET registry_no='P9999001' WHERE subject=%s", (self.k['sal'],))
        self.pw = sync_playwright().start(); self.addCleanup(self.pw.stop); self.tar = AT.tarayici(self.pw); self.addCleanup(self.tar.close)

    def ac(self, kim, ekran='', zil=None, **k):
        def yanit(m, yol, g): c = self.istemci(kim); r = c.get(self.e.P + '/belge-kocan' + yol) if m == 'GET' else c.post(self.e.P + '/belge-kocan' + yol, json=g, headers=self.e.H); return r.status_code, r.get_json()
        s = AT.Sunucu(yanit); s.sayfa, s.kok, s.uc, s.grup = belge_stok, '/belge-kocan', '/panel/people-v1/belge-kocan', ('belge-kocan', 'Belge Koçan Yönetimi'); s.zil = zil and (lambda: zil.liste(self.k[kim]))
        p = AT.ac(self.tar, s, '/belge-kocan' + (ekran and '/' + ekran), hata=self.hata, **k); p.sunucu = s; return p
    def dugme(self, p, ad, yer='#view'): p.locator(yer).get_by_role('button', name=ad, exact=isinstance(ad, str)).first.click()
    def bekle(self, p, metin, yer='body'):
        try: p.locator(yer).get_by_text(metin).first.wait_for()
        except Exception: raise AssertionError((metin, p.inner_text('#toast'), p.inner_text('#ovl')[:300], p.inner_text('#view')[:900], self.hata)) from None
    def cek(self, p, ad):
        if GORSEL: p.wait_for_timeout(200); p.screenshot(path=f'{GORSEL}/{ad}.png', full_page=False)
    def saglam(self, p): self.assertEqual(self.hata, []); self.assertIsNone(p.evaluate('window.kotu||null')); self.assertEqual(p.evaluate(SIMGE_DISI), [])
    def tasma(self, p): self.assertLessEqual(p.evaluate('document.documentElement.scrollWidth-innerWidth'), 0); self.assertLessEqual(p.evaluate("$('view').scrollWidth-$('view').clientWidth"), 1, p.url)

    def test_ilk_kurulum_ve_stok_girisi(self):
        """Modül ilk açıldığında Tanımlar açılır; belge sahibi, depo ve rol girilir, sonra stok girişi yapılır."""
        p = self.ac('adm'); self.assertTrue(p.url.endswith('/belge-kocan/tanimlar')); self.cek(p, 'tanimlar-ilk')
        t = self.tur['Gider Makbuzu']; p.select_option(f'#bt-{t}-sahip', self.u['mali']); self.dugme(p, 'Kaydet'); self.bekle(p, 'Gider Makbuzu kaydedildi'); self.assertEqual(p.locator('.stk-tur').get_by_role('button', name='Kaydet').count(), 0)
        p.press(f'#bt-{t}-ad', 'End'); p.keyboard.type(' X1'); self.dugme(p, 'Kaydet'); self.bekle(p, 'Gider Makbuzu X1 kaydedildi'); p.fill(f'#bt-{t}-ad', 'Gider Makbuzu'); self.dugme(p, 'Kaydet'); self.bekle(p, re.compile('Gider Makbuzu kaydedildi'))
        self.dugme(p, 'Birim seç'); p.fill('#ovl .stk-kul .inp', 'deneme mali'); p.locator('#kul label:visible').click(); self.dugme(p, 'Kaydet', '#ovl'); self.bekle(p, '1 birim', '#view')
        self.dugme(p, 'Depolar'); self.dugme(p, 'Depo Ekle'); p.select_option('#dlg-birim', self.u['mali']); self.dugme(p, 'Kaydet', '#ovl'); self.bekle(p, 'Depo adı zorunlu', '#ovl'); p.fill('#dlg-ad', 'Deneme deposu ' + KOTU); p.select_option('#dlg-sorumlu', self.k['bos']); self.cek(p, 'depo-ekle'); self.dugme(p, 'Kaydet', '#ovl'); self.bekle(p, 'Deneme deposu <img', '#view')
        self.dugme(p, 'Roller ve kişiler'); self.dugme(p, 'Rol Ver'); p.select_option('#dlg-kisi', self.k['bos']); p.select_option('#dlg-rol', 'tem.tm'); self.assertEqual(p.locator('#dlg-birim option').all_inner_texts(), ['Deneme Temsilciliği']); self.cek(p, 'rol-ver'); self.dugme(p, 'Rolü ver', '#ovl'); self.bekle(p, 'Temsilci rolü verildi'); self.cek(p, 'roller')
        # stok girişi: sayı yazılınca son numara, son numara yazılınca sayı gelir
        self.dugme(p, 'İşlemler', '#menu'); self.assertTrue(p.url.endswith('/stok-girisi')); self.dugme(p, 'Listele'); self.bekle(p, 'Eksik bilgi girişi var', '#gr-sag'); self.bekle(p, 'Belge girilmedi.', '#gr-sag')
        p.fill(f'#gr-{t}-s1', 'a'); p.fill(f'#gr-{t}-n1', '100001'); p.fill(f'#gr-{t}-t', '2'); self.assertEqual((p.input_value(f'#gr-{t}-s2'), p.input_value(f'#gr-{t}-n2')), ('A', '100100')); p.fill(f'#gr-{t}-n2', '100150'); self.assertEqual(p.input_value(f'#gr-{t}-t'), '3')
        p.fill(f'#gr-{t}-n1', '100002'); p.fill('#gr-karar', '2027/4'); p.fill('#gr-tarih', p.evaluate('TODAY')); p.press('#gr-tarih', 'Tab'); self.dugme(p, 'Listele'); self.bekle(p, 'bir koçan başlangıcı olmalı', '#gr-sag'); self.cek(p, 'stok-hata')
        p.fill(f'#gr-{t}-n1', '100001'); self.bekle(p, 'Girişler değişti', '#gr-sag'); p.fill(f'#gr-{t}-n2', '100100'); self.dugme(p, 'Listele'); self.bekle(p, 'A100001 - A100100 · 2 Cilt', '#gr-sag'); self.cek(p, 'stok-dolu')
        self.dugme(p, 'Stoklara ekle'); self.cek(p, 'stok-onay'); p.sunucu.kopar = 1; self.dugme(p, 'Stoklara ekle', '#ovl'); self.bekle(p, 'Belgeler stoklara eklendi'); self.assertEqual(len(self.oku()['kocan']), 2); self.assertEqual(p.input_value(f'#gr-{t}-n1'), '')
        self.saglam(p)

    def doldur(self):
        self.kur(); self.giris('mby', self.satir(son='101500'), self.satir('Gider Makbuzu A4', '', '600001', '602000')); self.giris('sby', self.satir(seri='C'), yer='s1')
        self.is_('adm', 'devir', satirlar=[self.dsatir(ilk='151', son='200', depo='Deneme Şube deposu', zimmet_birim='Deneme Şube Birimi', zimmet_sicil='P9999001', kalan=12), self.dsatir(ilk='1', son='100', zimmet_birim='Deneme Mağaza')])

    def test_listeler_ve_gorev_secimi(self):
        self.doldur(); p = self.ac('adm', zil=None); self.assertTrue(p.url.endswith('/genel-durum')); p.evaluate("()=>go('kocan-belge-listesi')"); self.bekle(p, 'Toplam 39 kayıt', '#view'); self.assertEqual(p.locator('#tb-ls tr').count(), 20); self.cek(p, 'liste')
        p.fill('#ls-q', 'A101023'); self.bekle(p, 'Koçan A101001 - A101050', '#view'); self.assertEqual(p.locator('#tb-ls tr').count(), 1); p.fill('#ls-q', ''); self.dugme(p, 'Zimmet: Şube'); self.assertEqual(p.locator('#tb-ls tr').count(), 1); self.bekle(p, 'Deneme Şube Birimi', '#tb-ls'); self.dugme(p, 'Tümü')
        p.select_option('#ls-depo', label='Deneme Şube deposu'); self.assertEqual(p.locator('#tb-ls tr').count(), 3); p.select_option('#ls-depo', ''); p.select_option('#tf-ls select', '50'); self.assertEqual(p.locator('#tb-ls tr').count(), 39)
        self.dugme(p, 'Yetkiler'); self.bekle(p, 'Yalnız görür (salt okunur)', '.stk-yt'); self.cek(p, 'yetkiler'); p.keyboard.press('Escape'); self.assertEqual(p.locator('.stk-yt .pop').count(), 0)
        self.dugme(p, 'Zimmetli', '#menu'); self.bekle(p, 'Kapsam: tüm birimler', '#view'); self.dugme(p, 'Aralıklar'); self.bekle(p, 'E151 - E200', '.stk-ar'); self.cek(p, 'zimmetli'); self.dugme(p, 'GM birimleri'); self.assertEqual(p.locator('.stk-ar').count(), 0); self.dugme(p, 'Aralıklar'); self.bekle(p, 'E1 - E100', '.stk-ar')
        self.dugme(p, 'Zimmetsiz', '#menu'); self.dugme(p, 'GM depoları'); self.assertEqual(p.evaluate("getComputedStyle(document.querySelector('.stk-sec [aria-pressed=true]')).backgroundColor"), 'rgb(29, 99, 237)'); self.assertEqual(p.locator('#tb-zimmetsiz tr').count(), 2); self.cek(p, 'zimmetsiz'); self.assertEqual(p.locator('#sekme > span').count(), 4); p.go_back(); self.assertTrue(p.url.endswith('/zimmetli')); self.bekle(p, 'GM birimleri', '#view')
        # iki görevi olan kişi kendi görevleri arasında geçer
        self.is_('adm', 'rol_ver', kisi=self.k['mby'], verilen='sube.sby', birim=self.u['s1']); p = self.ac('mby', 'kocan-belge-listesi'); self.assertEqual(p.locator('#menu .it').all_inner_texts().count('Tanımlar'), 0); self.bekle(p, 'Toplam 39 kayıt', '#view')
        p.select_option('#u-rol', label='Şube Belge Yöneticisi'); self.bekle(p, 'Toplam 3 kayıt', '#view'); p.reload(); self.bekle(p, 'Toplam 3 kayıt', '#view'); self.saglam(p)

    def test_yetki_ayar_ve_salt_okunur(self):
        self.doldur(); p = self.ac('adm', 'rol-yetkileri'); self.cek(p, 'rol-yetkileri'); p.get_by_role('button', name='Şube Şube Müdürü, Stok girişi: Yok').click(); self.bekle(p, '1 değişiklik.', '#view'); self.dugme(p, 'Kaydet'); self.bekle(p, 'Rol yetkileri kaydedildi'); self.assertEqual(self.oku()['tablo']['stok-girisi']['sube.sm'], 'i')
        self.dugme(p, 'Varsayılana dön'); self.dugme(p, 'Kaydet'); self.bekle(p, 'Değişiklik yok.', '#view')
        self.dugme(p, 'Ayarlar', '#menu .gb-in'); t = self.tur['Gider Makbuzu']; p.select_option('#asg-b', self.u['mali']); p.fill(f'#asg-{t}', '5'); self.cek(p, 'ayarlar'); self.dugme(p, 'Kaydet'); self.bekle(p, 'asgari stok kaydedildi'); self.assertEqual(self.oku()['asgari'], {self.u['mali']: {str(t): 5}})
        self.dugme(p, 'Numaralandırma'); p.fill('#num-S-n', '1'); self.dugme(p, 'Kaydet'); self.bekle(p, 'numarasına kadar verildi', '#toast'); p.fill('#num-S-n', '90'); self.dugme(p, 'Kaydet'); self.bekle(p, 'Stok Giriş Zimmet Belgesi kaydedildi', '#toast'); self.cek(p, 'numaralandirma'); self.saglam(p)
        p = self.ac('den', 'stok-girisi'); self.assertTrue(p.locator(f'#gr-{t}-n1').is_disabled()); self.assertEqual(p.locator('#view .btn.p:enabled').count(), 0); p = self.ac('sal'); self.assertTrue(p.url.endswith('/gorevlerim')); p.evaluate("()=>go('zimmetli')"); self.bekle(p, 'Gider Makbuzu', '#view'); p = self.ac('bos'); self.bekle(p, 'rolün henüz verilmedi'); self.saglam(p)

    def test_excelden_aktar(self):
        self.kur(); p = self.ac('adm', 'kocan-belge-listesi'); self.dugme(p, re.compile("Excel'den aktar")); self.dugme(p, 'Örnek listeyle dene'); self.bekle(p, '2 uygun', '#x-sonuc'); self.cek(p, 'excel'); self.assertEqual(p.locator('#x-sonuc .btn.p').count(), 0)
        with p.expect_download() as d: self.dugme(p, 'Şablonu indir')
        x = Path(d.value.path()).read_bytes(); z = zipfile.ZipFile(io.BytesIO(x)); self.assertIn('Zimmetli kişi sicil no', z.read('xl/worksheets/sheet1.xml').decode()); self.assertIn('name="Belge Koçan"', z.read('xl/workbook.xml').decode())
        bas = 'Belge türü;Seri;İlk sıra no;Son sıra no;Depo;Yön.Kur. karar no;Karar tarihi;Zimmetli birim;Zimmetli kişi sicil no;Kalan yaprak\n'; sat = 'Gider Makbuzu;E;1;100;Deneme Mali İşler deposu;2025/3;05.02.2025;;;\nGider Makbuzu;E;101;150;Deneme Şube deposu;;;Deneme Şube Birimi;P9999001;7\n'
        sec = lambda m: p.set_input_files('input[type=file]', {'name': 'eldeki.csv', 'mimeType': 'text/csv', 'buffer': ('\ufeff' + m).encode()})
        sec('Yanlış;Başlık\n1;2\n'); self.bekle(p, 'başlıkları şablonla aynı değil', '#toast'); sec(bas + sat + 'Gider Makbuzu;E;151;199;Yok;;;;;\n'); self.bekle(p, 'Depo tanımlarda yok', '#x-sonuc'); self.assertTrue(p.get_by_role('button', name='Önce hatalı satırları düzeltin').is_disabled())
        self.dugme(p, 'Vazgeç', '#x-sonuc'); sec(bas + sat); self.bekle(p, '2 uygun', '#x-sonuc'); self.cek(p, 'excel-uygun'); self.dugme(p, '2 satırı aktar', '#x-sonuc'); self.bekle(p, '3 koçan ve paket aktarıldı'); self.assertEqual([r[7] for r in self.oku()['kocan'] if r[8]], [7]); self.saglam(p)
        # indirilen şablon Excel dosyası olarak geri okunur
        self.dugme(p, re.compile("Excel'den aktar")); p.set_input_files('input[type=file]', {'name': 's.xlsx', 'mimeType': 'application/octet-stream', 'buffer': x}); self.bekle(p, '1 uygun', '#x-sonuc')

    def test_telefon_ve_bildirim(self):
        self.doldur()
        for w in (390, 320, 1024):
            p = self.ac('adm', 'stok-girisi', w=w, h=844)
            for e in belge_stok.ADRESLER:
                p.evaluate('e=>go(e)', e); self.tasma(p); self.cek(p, f'tel-{w}-{e}') if w == 390 else None
                if e == 'tanimlar':
                    for k in ('birim', 'alt', 'depo', 'rol', 'durum', 'akis', 'tur'): p.evaluate('k=>{S.tn=k;render()}', k); self.tasma(p)
            self.saglam(p)
        p.evaluate("()=>{S.excel=true;go('kocan-belge-listesi')}"); self.tasma(p)
        from aidexa_people.belge_kocan import aidexa as bag
        p = self.ac('mmd', zil=bag.Bildirimler(self.s)); p.locator('.sh-actions .zl').first.click(); self.bekle(p, 'Belgeler GM stoğuna alındı'); self.cek(p, 'zil'); self.saglam(p)


if __name__ == '__main__': unittest.main()
