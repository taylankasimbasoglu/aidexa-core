"""EXA-151: Arşiv Yönetimi ekranları tarayıcıda, portalın güvenlik kuralıyla (CSP), gerçek uç ve gerçek PostgreSQL ile. Veritabanı yoksa atlanır
(GitHub'da acceptance/run-postgres.sh içinde çalışır). Bütün kişiler ve kayıtlar uydurmadır. ARSIV_GORSEL=DİZİN: ekran görüntüleri."""
import io, json, os, re, sys, unittest, zipfile
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import test_arsiv_postgres as A  # noqa: E402

if A.HAZIR:
    import arsiv_tarayici as AT
    from playwright.sync_api import sync_playwright
GORSEL = os.getenv('ARSIV_GORSEL')
KOTU = '<img src=x onerror="window.kotu=1">'  # ekranda yazı olarak görünmeli, çalışmamalı
EKRAN = "GROUPS.flatMap(g=>g.items.map(x=>x[0])).filter(x=>x!=='-'&&!R().hide.includes(x))"


SIMGE_DISI = r"""()=>{const k=[],g=/[\u2190-\u21ff\u2300-\u23ff\u25a0-\u27bf\u2900-\u2bff\u203a\ufe0f]|\p{Extended_Pictographic}/u;const t=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);while(t.nextNode())if(g.test(t.currentNode.data))k.push(t.currentNode.data.slice(0,60));
document.querySelectorAll('img').forEach(x=>{if(!x.src.endsWith('/marka/logo.png'))k.push(x.src.slice(0,80))});return k}"""  # kullanıcı kararı 01.01.2027: her simge SVG'dir; logo marka dosyasıdır


@unittest.skipUnless(A.HAZIR, 'Dedicated PostgreSQL test database not configured')
class ArsivTarayici(unittest.TestCase):
    """Kurulum ve yardımcılar test_arsiv_postgres ile aynıdır; oradaki testler burada yinelenmez."""
    for _ad in ('kok', 'al', 'rolver', 'temizle', 'istemci', 'is_', 'oku', 'satir', 'aktar', 'paketle', 'depola', 'arsivle', 'raf'): locals()[_ad] = getattr(A.ArsivPostgres, _ad)
    del _ad

    def setUp(self):
        A.ArsivPostgres.setUp(self); self.addCleanup(A.ArsivPostgres.tearDown, self); self.hata = []
        with self.kok() as c: c.execute("UPDATE aidexa_people.person SET first_name=%s WHERE subject=%s", (KOTU, self.k['sor']))
        self.pw = sync_playwright().start(); self.addCleanup(self.pw.stop); self.tar = AT.tarayici(self.pw); self.addCleanup(self.tar.close)

    def sunucu(self, kim):
        R = ('portal-access', 'portal-admin', 'access-corporate-archive') if kim == 'ben' else A.ROL
        def yanit(m, yol, g):
            c = self.istemci(kim, R); r = c.get(self.e.P + '/arsiv' + yol) if m == 'GET' else c.post(self.e.P + '/arsiv' + yol, json=g, headers=self.e.H)
            return r.status_code, r.get_json()
        return AT.Sunucu(yanit)

    def ac(self, kim, yol='/arsiv', zil=None, **k): s = self.sunucu(kim); s.zil = zil and (lambda: zil.liste(self.k[kim])); p = AT.ac(self.tar, s, yol, hata=self.hata, **k); p.sunucu = s; return p
    def git(self, p, e): p.evaluate('e=>go(e)', e); p.wait_for_selector('#view .ph h1')
    def dugme(self, p, ad, yer='#view'): p.locator(yer).get_by_role('button', name=ad, exact=isinstance(ad, str)).first.click()
    def bekle(self, p, metin, yer='body'):
        try: p.locator(yer).get_by_text(metin).first.wait_for()
        except Exception: raise AssertionError((metin, p.inner_text('#toast'), p.inner_text('#ovl')[:300], p.inner_text('#view')[:900])) from None
    def okut(self, p, *kod):
        for k in kod: p.fill('#sci', k); p.press('#sci', 'Enter')
    def cek(self, p, ad):
        if GORSEL: p.wait_for_timeout(150); p.screenshot(path=f'{GORSEL}/{ad}.png')
    def saglam(self, p): self.assertEqual(self.hata, []); self.assertIsNone(p.evaluate('window.kotu||null'))

    def test_belgeden_rafa_ve_talebe(self):
        p = self.ac('ay'); self.assertEqual(p.inner_text('#ekran-adi'), 'Genel Durum'); self.assertIn('Arşiv Yöneticisi', p.inner_text('#kim')); self.assertEqual(p.locator('.ax-gosterge').count(), 10)
        # depo ve raf
        self.git(p, 't-depo'); self.dugme(p, 'Yeni depo'); self.dugme(p, 'Kaydet'); p.locator('#dp-err:not(:empty)').wait_for(); p.fill('#dp-ad', 'Bodrum ' + KOTU); p.fill('#dp-o', 'Oda 1'); self.dugme(p, 'Kaydet'); self.bekle(p, 'Bodrum <img', '#view')
        # seri elle eklenir, koçanlar sayılır, paketlenir
        self.git(p, 'entegre'); self.dugme(p, 'Elle seri ekle'); D = p.locator('[role=dialog]'); D.get_by_role('button', name='Ekle').click(); self.bekle(p, 'zorunlu', '#ovl')
        for k, v in (('tur', 'Gider Makbuzu'), ('on_ek', 'a'), ('ilk', '1'), ('son', '500')): self.alan(p, k, v)
        self.cek(p, 'seri-ekle'); D.get_by_role('button', name='Ekle').click(); D.wait_for(state='detached'); self.git(p, 'gelen'); self.bekle(p, 'A0001 – A0500', '#view'); self.dugme(p, 'Hemen paketle'); p.fill('#yk-s', 'A0001'); p.press('#yk-s', 'Enter'); self.bekle(p, '1 / 10 koçan sayıldı', '#view')
        self.cek(p, 'kocan-sayimi'); self.dugme(p, re.compile('^Kontrolü bitir')); self.bekle(p, '9 koçan sayılmadı', '#view'); self.dugme(p, re.compile('[Kk]alan|[Hh]epsi')); self.dugme(p, re.compile('^Kontrolü bitir')); self.bekle(p, 'P-0001', '#view'); self.assertEqual(self.oku()['paket'][0]['yk'], [50] * 10)
        # koli, sandık, raf: okutulanlar tamamlanınca kaydedilir
        self.git(p, 'olustur'); p.select_option('#k-tur', label='Gider Makbuzu'); self.dugme(p, 'Koli tanımla'); self.bekle(p, 'Koli K-001 tanımlandı', '#view'); self.okut(p, 'P-0099', 'P-0001'); self.cek(p, 'okutma'); self.assertIsNone(self.oku()['paket'][0]['koli']); self.dugme(p, re.compile('tamamla$'), '.scan'); self.bekle(p, 'tamamlandı'); self.assertEqual(self.oku()['koli'][0]['durum'], 'Tamamlandı')
        self.dugme(p, re.compile('ADIM 2')); p.fill('#s-ad', '1'); self.dugme(p, 'Ardışık tanımla'); self.bekle(p, 'AS-001', '#view'); self.dugme(p, 'Okutmaya başla'); self.okut(p, 'AS-001', 'K-001'); self.dugme(p, re.compile('tamamla$'), '.scan'); self.bekle(p, 'K-001', '#view'); self.assertEqual(self.oku()['koli'][0]['sandik'], 'AS-001')
        self.dugme(p, re.compile('ADIM 3')); self.dugme(p, 'Raf tanımla'); self.bekle(p, 'R-01', '#view'); self.dugme(p, 'Okutmaya başla'); self.okut(p, 'R-01', 'AS-001'); self.dugme(p, re.compile('tamamla$'), '.scan'); self.bekle(p, 'AS-001', '#view'); self.assertEqual(self.oku()['sandik'][0]['raf'], 'R-01'); self.cek(p, 'raf')
        # onay
        self.git(p, 'onay'); self.dugme(p, re.compile('[Oo]naya gönder')); p.wait_for_timeout(300); self.assertEqual(self.oku()['paket'][0]['on'], 1)
        t = self.ac('tem'); self.git(t, 'onay'); self.cek(t, 'onay'); self.dugme(t, re.compile('^Onayla')); t.wait_for_timeout(400); self.assertEqual(self.oku()['paket'][0]['on'], 2)
        # talep: birim sorumlusu ister, sırayla onaylanır, teslim edilir, geri alınır
        q = self.ac('sor', '/arsiv#ytalep'); self.assertEqual(q.inner_text('#ekran-adi'), 'Yeni talep'); self.assertIn('<img', q.inner_text('#kim')); q.select_option('#tt-tur', label='Gider Makbuzu'); q.fill('#tt-no', 'a320'); q.fill('#tt-iade', A.tr(5)); q.fill('#tt-neden', 'Denetim'); self.cek(q, 'talep'); self.dugme(q, 'Talebi gönder'); self.bekle(q, 'TL-001', '#view')
        for kim in ('ay', 'tem'): r = self.ac(kim, '/arsiv#talep'); self.bekle(r, 'TL-001', '#view'); self.dugme(r, re.compile('^Onayla')); r.wait_for_timeout(300)
        self.assertEqual(self.oku()['talep'][0]['on'], 2); self.git(p, 'durum'); p.sunucu.durum = 503; self.git(p, 'talep'); p.reload(); self.bekle(p, 'Arşiv kayıtları alınamadı', '#bos'); self.cek(p, 'hata'); p.sunucu.durum = 200; self.dugme(p, 'Yeniden dene', '#bos'); self.bekle(p, 'TL-001', '#view')
        self.dugme(p, re.compile('^Teslim et')); self.bekle(p, 'Arşivden Belge Talep Tutanağı', '#ovl'); self.assertTrue(self.oku()['talep'][0]['teslim']); self.cek(p, 'tutanak'); p.keyboard.press('Escape'); p.locator('#ovl .modal').wait_for(state='detached')
        self.dugme(p, 'İade al'); self.cek(p, 'iade'); self.dugme(p, 'İadeyi kaydet', '[role=dialog]'); p.locator('[role=dialog]').wait_for(state='detached'); self.assertEqual(self.oku()['talep'][0]['iade'], A.g()); self.saglam(p)
        # KAR-062: ortak zil; bildirime basınca talep aynı sayfada açılır
        from aidexa_people.arsiv.aidexa import Bildirimler
        z = self.ac('tem', zil=Bildirimler(self.s)); z.locator('.sh-actions .zl-say').wait_for(); self.assertEqual(z.locator('#zil,.sh-actions .bell').count(), 0); z.locator('.sh-actions .zl').click(); self.cek(z, 'zil')
        z.locator('.zl-pen .zl-ana', has_text='TL-001').first.click(); self.bekle(z, 'Talep', '#ekran-adi'); self.bekle(z, 'TL-001', '#view'); self.assertEqual(z.evaluate('S.selT'), 'TL-001'); self.saglam(z)
        # sorgulama ve konum
        self.git(p, 'sorgu'); p.fill('#sq', 'A0320'); self.dugme(p, 'Konumu bul'); self.bekle(p, 'P-0001', '#view'); self.cek(p, 'sorgu'); self.assertIn('R-01', p.inner_text('#view')); self.saglam(p)

    def test_excel_ile_aktarma(self):
        p = self.ac('ay', '/arsiv#entegre'); self.dugme(p, "Excel'den aktar")
        with p.expect_download() as d: self.dugme(p, 'Şablonu indir')
        sablon = Path(d.value.path()).read_bytes(); self.assertEqual(d.value.suggested_filename, 'arsiv-aktarim-sablonu.xlsx'); sec = lambda ad, b: p.set_input_files('input[type=file]', {'name': ad, 'mimeType': 'application/octet-stream', 'buffer': b})
        self.dugme(p, 'Örnek listeyle dene'); self.bekle(p, 'hiçbiri kaydedilmez', '#x-sonuc'); self.bekle(p, '1 hatalı', '#x-sonuc'); self.assertEqual(p.locator('#x-sonuc button').all_inner_texts(), ['Örneği kapat']); self.cek(p, 'excel-ornek'); self.dugme(p, 'Örneği kapat'); self.assertEqual(len(self.oku()['gelen']), 0)  # KAR-058
        sec('bos.xlsx', b'bozuk'); self.bekle(p, 'başlıkları şablonla aynı değil', '#toast')
        sec('sablon.xlsx', sablon); self.bekle(p, '1 uygun', '#x-sonuc'); satir = lambda *v: ';'.join(v); B = 'Deneme Temsilciliği'; L = ['Belge türü;Birim;Seri ön eki;İlk numara;Son numara;Kullanım tarihi;Açıklama', satir('Gider Makbuzu', B, 'K', '1', '500', A.tr(), ''), satir('Gider Makbuzu', B, 'K', '400', '900', A.tr(), ''), satir('Yok', B, 'M', '1', '2', A.tr(), KOTU)]
        sec('liste.csv', '\n'.join(L).encode()); self.bekle(p, '1 uygun', '#x-sonuc'); self.bekle(p, '2 hatalı', '#x-sonuc'); self.bekle(p, 'Numara aralığı dosyada', '#x-sonuc'); self.cek(p, 'excel'); self.dugme(p, 'Uygun 1 satırı aktar'); self.bekle(p, 'K0001 – K0500', '#view'); self.assertEqual(len(self.oku()['gelen']), 1)
        with p.expect_download() as d: self.dugme(p, 'Excel')
        with zipfile.ZipFile(d.value.path()) as z: self.assertIn('Gider Makbuzu', ''.join(z.read(n).decode() for n in z.namelist() if n.endswith('.xml')))
        self.saglam(p)

    def test_butun_ekranlar_roller_ve_telefon(self):
        self.arsivle(); self.aktar(on_ek='B')
        for kim, w in (('ben', 1440), ('sor', 1440), ('den', 1024), ('ay', 390)):
            p = self.ac(kim, w=w)
            for e in p.evaluate(EKRAN):
                self.git(p, e); t = p.inner_text('#view'); self.assertEqual([x for x in ('undefined', 'NaN', '[object', 'null') if x in t], [], (kim, e)); self.assertLessEqual(p.evaluate('document.documentElement.scrollWidth-innerWidth'), 0, (kim, e))
                self.assertEqual(p.evaluate(SIMGE_DISI), [], (kim, e))
                if kim == 'ay': self.cek(p, 'tel-' + e)
            self.saglam(p)
            if kim == 'den': self.git(p, 'paket'); self.assertEqual(p.locator('#view .btn.p:enabled').count(), 0)
            p.context.close()
        p = self.ac('bos'); self.bekle(p, 'Arşiv rolün henüz verilmedi', '#bos'); self.cek(p, 'rolsuz')

    def test_ayarlar_rol_ve_tasarim(self):
        p = self.ac('ben', '/arsiv#t-kul'); p.click('#view .tbar .ara-b'); p.fill('#view .tbar .ara input', 'bos'); p.press('#view .tbar .ara input', 'Enter')
        p.get_by_role('row').filter(has_text='bos Deneme').get_by_role('button').last.click(); self.cek(p, 'rol'); self.alan(p, 'r', 'Birim Sorumlusu'); self.dugme(p, 'Kaydet', '[role=dialog]'); p.locator('[role=dialog]').wait_for(state='detached'); self.assertEqual(self.oku('bos')['ben']['rol'], 'birimsor')
        p.get_by_role('row').filter(has_text='bos Deneme').get_by_role('button').last.click(); self.alan(p, 'r', 'Temsilci'); self.dugme(p, 'Kaydet', '[role=dialog]'); self.bekle(p, 'zaten tem Deneme', '#ovl'); self.cek(p, 'rol-dolu'); self.dugme(p, 'Vazgeç', '[role=dialog]'); p.wait_for_timeout(200); self.cek(p, 'rol-kapandi'); self.assertEqual(self.oku('bos')['ben']['rol'], 'birimsor')
        # koçansız ve sayfa düzeni
        self.git(p, 't-etiket'); self.dugme(p, 'Koli etiketi'); e = p.locator('.lab.des .le').first; k = e.bounding_box(); p.mouse.move(k['x'] + 5, k['y'] + 5); p.mouse.down(); p.mouse.move(k['x'] + 45, k['y'] + 25, steps=4); p.mouse.up(); self.dugme(p, 'Tasarımı kaydet'); p.wait_for_timeout(300); self.assertIn('koli', self.oku()['etiket'])
        self.git(p, 't-form'); self.dugme(p, 'Kaydet'); p.wait_for_timeout(300); self.assertEqual(self.oku()['formSurum'][0]['no'], 1); self.dugme(p, 'Önizle'); self.cek(p, 'form'); p.emulate_media(media='print'); self.assertTrue(p.locator('#ovl .fpage').first.is_visible()); self.assertFalse(p.locator('#menu').is_visible()); p.emulate_media(media='screen'); p.keyboard.press('Escape')
        self.git(p, 't-yetki'); self.dugme(p, 'Düzenle'); self.cek(p, 'yetki'); self.saglam(p)

    def test_yanit_gelmezse_ikinci_kayit_acilmaz(self):
        p = self.ac('ay', '/arsiv#olustur'); p.select_option('#k-tur', label='Gider Makbuzu'); p.sunucu.kopar = 1; self.dugme(p, 'Koli tanımla'); self.bekle(p, 'K-001', '#view'); self.assertEqual(len(self.oku()['koli']), 1)
        p.sunucu.kopar = 2; self.git(p, 'olustur'); self.dugme(p, 'Koli tanımla'); self.bekle(p, 'Bağlantı kurulamadı', '#toast'); self.assertEqual(len(self.oku()['koli']), 2); self.saglam(p)

    def alan(self, p, k, v):
        e = p.locator('#dlg-' + k); (e.select_option if e.evaluate('e=>e.tagName') == 'SELECT' else e.fill)(**({'label': v} if e.evaluate('e=>e.tagName') == 'SELECT' else {'value': v}))


if __name__ == '__main__': unittest.main()
