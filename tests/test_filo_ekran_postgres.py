"""EXA-144: Araç ve Filo ekranları; gerçek PostgreSQL, gerçek uçlar ve gerçek tarayıcı. Bütün kayıtlar uydurmadır."""
import io, json, os, re, sys, unittest, zipfile
from pathlib import Path
from urllib.parse import urlsplit
from xml.sax.saxutils import escape
from playwright.sync_api import sync_playwright, expect
from marka_fixture import sun
from test_filo_postgres import HAZIR, SURUCU, FiloPostgres as Taban, g

PORTAL = Path(__file__).resolve().parents[1] / 'portal'; sys.path.insert(0, str(PORTAL))
import filo as sayfa  # noqa: E402
import page_paths  # noqa: E402
RESIM = os.getenv('FILO_RESIM')  # yalnız elle bakmak için: ekran görüntülerinin klasörü
CSP = "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; font-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'; object-src 'none'"
TUR = {'svg': 'image/svg+xml', 'js': 'text/javascript', 'css': 'text/css', 'png': 'image/png', 'webmanifest': 'application/manifest+json'}
PNG = (PORTAL / 'marka/logo.png').read_bytes()
AN = os.urandom(3).hex()  # aynı veritabanında yinelenen koşuda ad çakışmasın
tr = lambda i: '.'.join(reversed(i.split('-')))


def doldur(sablon, satirlar):
    """İndirilen şablonun ilk sayfasına satır yazar: metin satır içi metin, sayı sayı hücresi olur."""
    z = zipfile.ZipFile(sablon); o = io.BytesIO(); y = zipfile.ZipFile(o, 'w', zipfile.ZIP_DEFLATED)
    h = lambda x, r, c: '' if x is None else f'<c r="{chr(65 + c)}{r}"><v>{x}</v></c>' if isinstance(x, (int, float)) else f'<c r="{chr(65 + c)}{r}" t="inlineStr"><is><t>{escape(x)}</t></is></c>'
    for n in z.namelist():
        b = z.read(n).decode()
        if n.endswith('sheet1.xml'): b = b.replace('</sheetData>', ''.join(f'<row r="{i}">' + ''.join(h(x, i, c) for c, x in enumerate(s)) + '</row>' for i, s in enumerate(satirlar, 2)) + '</sheetData>')
        y.writestr(n, b)
    y.close(); return o.getvalue()


@unittest.skipUnless(HAZIR, 'Dedicated PostgreSQL test database not configured')
class FiloEkran(unittest.TestCase):
    for _a in ('kok', 'rol', 'al', 'setUp', 'tearDown', 'temizle', 'istemci', 'is_', 'oku', 'bir', 'arac', 'zimmet', 'demirbas', 'panel', 'ARAC', 'telefon_istemcisi', 'tel', 'KAYIT'): locals()[_a] = getattr(Taban, _a, None)
    del _a

    @classmethod
    def setUpClass(cls):
        cls.w = sync_playwright().start(); cls.addClassCleanup(cls.w.stop)
        cls.tar = cls.w.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH', '/usr/bin/chromium'), args=['--no-sandbox', '--no-proxy-server', '--disable-dev-shm-usage']); cls.addClassCleanup(cls.tar.close)

    def sayfa(self, istemci=None, en=1366, boy=900, adres='/filo'):
        c = self.tar.new_context(viewport={'width': en, 'height': boy}, locale='tr-TR', timezone_id='Europe/Istanbul', accept_downloads=True); self.addCleanup(c.close)
        p = c.new_page(); p.set_default_timeout(6000); hatalar = []; istemci = istemci or self.filo; p.ag = True
        p.on('pageerror', lambda e: hatalar.append(str(e))); p.on('console', lambda m: hatalar.append(m.text) if m.type == 'error' and 'status of' not in m.text and 'ERR_' not in m.text else None)
        K = self.e.H['Origin']
        def sunucu(r):
            q = r.request; u = urlsplit(q.url)
            if q.url.startswith(('blob:', 'data:')): return r.continue_()
            if not q.url.startswith(K): hatalar.append('dış adres ' + q.url); return r.abort()
            if u.path == '/filo': return r.fulfill(status=200, content_type='text/html; charset=utf-8', headers={'Content-Security-Policy': page_paths.own_csp(u.path, CSP)}, body=sayfa.TELEFON if getattr(istemci, 'basla', None) else sayfa.SAYFA)
            if u.path.startswith(sayfa.VARLIK): ad = u.path[len(sayfa.VARLIK):]; self.assertIsNotNone(sayfa.klasor(ad), ad); return r.fulfill(status=200, content_type=TUR[ad.rsplit('.', 1)[1]], body=(sayfa.klasor(ad) / ad).read_bytes())
            if u.path == '/portal-v127/context': return r.fulfill(json={'csrf': self.e.H['X-CSRF-Token']})
            if not u.path.endswith('/me/bildirimler') and sun(r): return  # ortak zil gerçek sunucudan okur
            if u.path.startswith('/portal-v127/'): return r.fulfill(status=404, body='')
            if not p.ag: return r.abort()
            b = {k: v for k, v in q.headers.items() if k in ('content-type', 'x-csrf-token')}
            if q.method != 'GET': b['Origin'] = K
            if 'user-agent' in q.headers: b['User-Agent'] = q.headers['user-agent']
            y = istemci.open(u.path + ('?' + u.query if u.query else ''), method=q.method, headers=b, data=q.post_data_buffer)
            r.fulfill(status=y.status_code, headers={k: v for k, v in y.headers.items() if k.lower() not in ('content-length', 'set-cookie')}, body=y.data)
        c.route('**/*', sunucu); self.addCleanup(lambda: self.assertEqual(hatalar, [])); p.goto(K + adres); expect(p.locator('#ana')).to_have_attribute('aria-busy', 'false'); return p

    def test_design_system(self):
        """KAR-042, KAR-055, KAR-056, KAR-057: ortak pencere şeridi, tarih kutusu ve kütüphane simgeleri."""
        self.arac(); p = self.sayfa(); n = p.locator('#menu a[href="#tanimlar"] use'); self.assertEqual(n.get_attribute('href'), '#i-ayar'); self.cek(p, 'ds-genel')
        kok = PORTAL.parent / 'shared/design-system/icons/src'; ic = {re.sub(r'\s+', ' ', re.sub(r'(?s).*?<svg[^>]*>|</svg>.*', '', x.read_text())).strip() for x in kok.glob('*/*.svg')}
        temel = (PORTAL / 'filo/temel.js').read_text(encoding='utf-8'); b = re.findall(r"(\w+):'(<[^']+)'", temel[temel.index('const IK='):temel.index("document.getElementById('ik')")])
        self.assertGreater(len(b), 25); self.assertEqual({k for k, x in b if x not in ic}, set()); self.assertIn(dict(b)['ayar'], (kok / 'ui/gear.svg').read_text())
        self.git(p, 'gider'); self.ac(p, 'yeniGider'); q = p.locator('#pen')
        for ad in ('Sola yasla', 'Sağa yasla', 'Küçült', 'Büyüt', 'Kapat'): expect(q.get_by_role('button', name=ad, exact=True)).to_have_count(1)
        expect(q.locator('.db')).not_to_be_visible(); t = q.locator('[name=tarih]'); self.assertRegex(t.evaluate('e=>e.selectionStart===undefined?"":Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,"value").get.call(e)'), r'^\d\d\.\d\d\.\d{4}$')
        t.press('ArrowDown'); tk = p.locator('.tarih-pencere'); expect(tk).to_be_visible(); self.cek(p, 'ds-takvim'); k = tk.bounding_box(); self.assertTrue(k['x'] >= 0 and k['y'] >= 0 and k['x'] + k['width'] <= 1366 and k['y'] + k['height'] <= 900, k)
        tk.get_by_role('button', name='Bugüne git').click(); p.keyboard.press('Escape'); expect(tk).to_have_count(0); expect(q).to_be_visible()
        q.locator('[name=tutar]').fill('12'); q.get_by_role('button', name='Sola yasla', exact=True).click(); self.cek(p, 'ds-sola'); p.locator('#ana [data-a=yeniGider]').click(); expect(q).to_contain_text('Arkadaki sayfada işlem yaparsanız'); expect(q.locator('[name=tutar]')).to_have_value('12'); q.get_by_role('button', name='Yazmaya devam et').click()
        q.locator('.da [data-p=kapat]').click(); expect(q).to_contain_text('Yazdıklarınız kaydedilmedi'); self.cek(p, 'ds-soru'); q.get_by_role('button', name='Kaydetmeden kapat').click(); expect(q).not_to_be_visible()
        # Küçültülmüş pencere yeni işlemde yeniden açılır; okunamayan tarih kaydedilmez, noktalı yazılan tarih kaydedilir.
        self.ac(p, 'yeniGider'); q.get_by_role('button', name='Küçült', exact=True).click(); expect(q.locator('.dg')).not_to_be_visible(); self.ac(p, 'yeniGider'); expect(q.locator('[name=tutar]')).to_be_visible()
        q.locator('.da [data-p=kapat]').click(); self.git(p, 'araclar'); self.ac(p, 'yeniArac'); t = q.locator('[name=muayene]')
        for ad, x in (('plaka', '99 NKT 05'), ('ad', 'Noktalı Tarih'), ('yil', '2024'), ('km', '100')): q.locator(f'[name={ad}]').fill(x)
        t.click(position={'x': 12, 'y': 10}); p.keyboard.type('05.03.27'); q.locator('.da [type=submit]').click(); expect(p.locator('#ht')).to_contain_text('Tarih gün.ay.yıl olmalı'); expect(q).to_be_visible()
        t.click(position={'x': 12, 'y': 10}); p.keyboard.press('Control+A'); p.keyboard.type('05.03.2027'); q.locator('.da [type=submit]').click(); expect(q).not_to_be_visible()
        self.git(p, 'takvim'); expect(p.locator('tr', has_text='99 NKT 05').filter(has_text='05.03.2027')).to_have_count(1)
        p.set_viewport_size({'width': 390, 'height': 800}); k = p.locator('#av').bounding_box(); self.assertLessEqual(k['x'] + k['width'], 390)

    def git(self, p, h): p.evaluate('h=>{location.hash=h}', h); p.wait_for_timeout(60)
    def cek(self, p, ad):
        if RESIM: p.wait_for_timeout(150); p.screenshot(path=f'{RESIM}/{ad}.png', full_page=True)
    def kaydet(self, p, ileti=None):
        p.locator('#pen .da [type=submit]').click()
        try: expect(p.locator('#pen')).not_to_be_visible()
        except AssertionError: raise AssertionError('Pencere kapanmadı: ' + p.locator('#ht').inner_text())
        if ileti: expect(p.locator('#bil')).to_contain_text(ileti)
    def ac(self, p, a, i=0): p.locator(f'#ana [data-a={a}]').nth(i).click(); expect(p.locator('#pen')).to_be_visible()

    def yaz(self, p, **k):
        for a, v in k.items():
            y = p.locator(f'#pen [name={a}]').first
            y.select_option(v) if y.evaluate('e=>e.tagName') == 'SELECT' else y.fill(str(v))

    def test_simgeler_svg(self):
        """Modülün her simgesi SVG'dir: çizgi takımı, renkli takım ve sekme simgesi. Ana ekrana eklenen simgeyi iPhone yalnız PNG kabul eder."""
        ic = PORTAL / 'filo'; self.assertIn('viewBox="0 0 64 64"', (ic / 'simge.svg').read_text(encoding='utf-8'))
        for d in ('sayfa.html', 'telefon.html'): self.assertIn('<link rel="icon" type="image/svg+xml" href="/portal-v127/filo/simge.svg">', (ic / d).read_text(encoding='utf-8'))
        v = self.arac(); p = self.sayfa(); expect(p.locator('.ax-gosterge-simge svg[viewBox="0 0 64 64"]')).to_have_count(4)
        # Sekme simgesi kütüphanedeki araç simgesidir; Filo'nun on simgesi de kütüphaneden gelir (FLO-K27).
        kut = PORTAL.parent / 'shared/design-system/icons/src/renkli'; self.assertEqual((ic / 'simge.svg').read_bytes(), (kut / 'filo-arac.svg').read_bytes()); ad = sorted(x.stem for x in kut.glob('filo-*.svg')); self.assertEqual(len(ad), 10)
        self.assertTrue(all(p.evaluate('L => L.map(a => rk(a).startsWith("<svg viewBox"))', ad + ['arsiv-takvim', 'arsiv-belge'])))
        p.evaluate("""v=>{const g=(t,n)=>({id:n,v,tur:t,tarih:BUGUN,tutar:n,not:''});S.g=[g('Vergi',900)];S.lh=[{v,tarih:BUGUN,ac:'Takıldı'}]}""", v)
        self.git(p, 'gecmis'); n = p.locator('.gec>li').count(); self.assertGreaterEqual(n, 2); expect(p.locator('.gt svg[viewBox="0 0 64 64"]')).to_have_count(n); self.assertNotIn('undefined', p.locator('#ana').inner_html()); self.cek(p, 'gecmis-simge')
        p.set_viewport_size({'width': 390, 'height': 844}); self.assertLessEqual(p.evaluate('document.documentElement.scrollWidth'), 390)

    def test_grafikler(self):
        """KAR-061: gösterge kartı, çubuk ve halka katalogdaki biçimdedir; renk sırası sabit, yediden sonrası ve "Diğer" gridir, toplamlar kayıtla aynıdır."""
        blok = lambda y: (m := y.read_text(encoding='utf-8'))[m.index('/* canlı grafik baş */'):m.index('/* canlı grafik son */')]
        self.assertEqual(blok(PORTAL.parent / 'aidexa_people/static/bilesenler.css'), blok(PORTAL / 'filo/ekran.css'))
        v = self.arac(); p = self.sayfa(); bos = p.locator('#ana .ax-halka'); expect(bos).to_have_count(0); expect(p.locator('#ana')).to_contain_text('Bu dönemde gider yok.')
        k = p.locator('.ax-gosterge'); expect(k).to_have_count(4); self.assertEqual([x.get_attribute('href') for x in k.all()], ['#araclar', '#gorev', '#bakim', '#takvim']); expect(k.first).to_contain_text('Aktif araç'); expect(k.first.locator('b')).to_have_text('1')
        p.evaluate("""v=>{const g=(t,n)=>({id:n,v,tur:t,tarih:BUGUN,tutar:n,not:''});S.g=[g('A',900),g('B',800),g('C',700),g('D',600),g('E',500),g('F',400),g('G',300),g('H',200),g('Diğer',100),{...g('A',5000),tarih:(+BUGUN.slice(0,4)-3)+'-01-05'}];ciz()}""", v)
        c = p.locator('.ax-cubuklar li'); expect(c).to_have_count(6); expect(c.last).to_contain_text('4.500 TL'); self.assertEqual(c.last.locator('rect').nth(1).get_attribute('fill'), 'url(#ax-yesil)'); self.assertEqual(c.last.locator('rect').nth(1).get_attribute('width'), '100%')
        h = p.locator('.ax-halka'); self.assertEqual(h.locator('circle').evaluate_all('l=>l.map(x=>x.getAttribute("stroke"))'), ['#1d63ed', '#f59e0b', '#10b981', '#8b5cf6', '#f4511e', '#0ea5e9', '#ec4899', '#64748b'])
        self.assertEqual(h.locator('ul li').first.inner_text().split(), ['A', '900', 'TL,', '%20']); self.assertEqual(h.locator('ul li').last.inner_text().split(), ['Diğer', '300', 'TL,', '%6,7']); expect(h.locator('text')).to_have_text('4.500'); self.cek(p, 'grafik-genel')
        self.git(p, 'rapor'); expect(p.locator('.ax-cubuklar li')).to_have_count(1); expect(p.locator('.ax-halka')).to_have_count(1); self.cek(p, 'grafik-rapor')
        # Yıllık kontrol: 2027'nin kaydı 2028'de "Geçen yıl" olur; bu yıl geçen yılın aynı dönemiyle karşılaştırılır.
        p.evaluate("""v=>{const g=(t,n,d)=>({id:n,v,tur:t,tarih:d,tutar:n,not:''});BUGUN='2028-03-15';S.g=[g('A',100,'2027-01-10'),g('B',300,'2027-03-20'),g('A',150,'2028-02-01'),g('A',50,'2025-12-31')];ciz()}""", v)
        kt = lambda ad: p.locator('#ana .sz button', has_text=ad).click(); self.assertEqual([' '.join(x.split()) for x in p.locator('#ana .sz button').all_inner_texts()], ['Bu ay', 'Son 3 ay', 'Son 12 ay', 'Bu yıl 2028', 'Geçen yıl 2027', '2025'])
        kt('Bu yıl'); expect(p.locator('#ana')).to_contain_text('2028 toplamı: 150,00 TL. 2027 yılının aynı döneminde: 100,00 TL. Fark: 50,00 TL fazla, %50.'); t = p.locator('#ana table').first.locator('tbody tr'); expect(t).to_have_count(12); self.assertEqual(t.nth(2).locator('td').all_inner_texts(), ['Mart', '300,00 TL', '0,00 TL', '-300,00 TL']); self.assertEqual(t.nth(3).locator('td').nth(2).inner_text(), '')
        kt('Geçen yıl'); expect(p.locator('#ana .bas').first).to_contain_text('400,00 TL'); expect(p.locator('#ana')).to_contain_text('2027 toplamı: 400,00 TL. 2026 yılının tamamında: gider kaydı yok.'); self.assertEqual(p.evaluate('rapV().map(x=>x.ad)')[:3], ['Araca göre gider', 'Türe göre gider', 'Yıllık karşılaştırma']); self.cek(p, 'yil-rapor')
        # Seçili yılın son kaydı iptal edilirse yıl 0 TL ile kalır, başka dönemin tutarı görünmez; kuruşlu eşit tutarda fark yoktur.
        kt('2025'); p.evaluate("()=>{S.g=S.g.filter(x=>x.tarih>'2026');ciz()}"); expect(p.locator('#ana .bas').first).to_contain_text('2025 toplamı: 0,00 TL'); expect(p.locator('#ana .sz button', has_text='2025')).to_have_attribute('aria-pressed', 'true')
        p.evaluate("""v=>{const g=(n,d)=>({id:n,v,tur:'A',tarih:d,tutar:n,not:''});S.g=[g(100.1,'2028-01-10'),g(200.2,'2028-01-11'),g(300.3,'2027-01-10'),g(300,'2027-03-20')];ciz()}""", v); kt('Bu yıl'); expect(p.locator('#ana')).to_contain_text('300,30 TL. Fark yok.')
        self.git(p, 'genel'); kt('Geçen yıl'); c = p.locator('.ax-cubuklar li'); expect(c).to_have_count(12); expect(c.nth(2)).to_contain_text('300 TL'); expect(p.locator('#ana')).to_contain_text('2027 yılının gideri'); self.cek(p, 'yil-genel')
        p.set_viewport_size({'width': 390, 'height': 844}); self.git(p, 'genel'); self.assertLessEqual(p.evaluate('document.documentElement.scrollWidth'), 390); self.cek(p, 'grafik-390')

    def test_excel_sablon_ve_aktarim(self):
        p = self.sayfa(); self.git(p, 'araclar'); self.ac(p, 'aktar'); expect(p.locator('#pen')).to_contain_text('Şablonu indir'); self.cek(p, 'aktar-0')
        # KAR-058: düzen katalogdaki ax-aktar; sütunlar şablonla aynı, örnek liste kayıt yazmaz, liste kutusu şablonu değiştirir.
        q = p.locator('#pen'); kat = (PORTAL.parent / 'aidexa_people/static/bilesenler.css').read_text(encoding='utf-8'); self.assertIn(kat[kat.index('/* excel aktar baş */'):kat.index('/* excel aktar son */')], (PORTAL / 'filo/ekran.css').read_text(encoding='utf-8'))
        self.assertEqual([x.strip() for x in q.locator('.ax-aktar-dugmeler>*').all_inner_texts()], ['Şablonu indir', 'Doldurulan şablonu seç', 'Örnek listeyle dene']); sut = q.locator('.ax-aktar-tablo th').all_inner_texts(); expect(q.locator('.ax-aktar-tablo td')).to_have_count(len(sut))
        q.get_by_role('button', name='Örnek listeyle dene').click(); expect(p.locator('#aks')).to_contain_text('kayıt yazılmaz'); q.locator('.da [type=submit]').click(); expect(p.locator('#ht')).to_contain_text('Önce dosyayı seçin'); self.cek(p, 'aktar-ornek')
        q.get_by_role('button', name='Servis firmaları').click(); self.assertEqual(q.locator('.ax-aktar-tablo th').all_inner_texts(), ['Firma adı *', 'Telefon', 'Yaptığı iş']); expect(q.locator('[aria-pressed=true]')).to_have_text('Servis firmaları'); q.get_by_role('button', name='Araçlar').click()
        with p.expect_download() as i: p.locator('#pen [data-a=aktSablon]').click()
        self.assertEqual(i.value.suggested_filename, 'arac-sablonu.xlsx'); s = i.value.path(); z = zipfile.ZipFile(s); x = z.read('xl/worksheets/sheet1.xml').decode(); self.assertEqual([a for a in sut if a not in x], [])
        for a in ('Plaka *', 'Marka ve model *', 'Trafik sigortası son tarihi', 'type="list"', 'Listeler!$A$2:$A$'): self.assertIn(a, x)
        self.assertIn('state="hidden"', z.read('xl/workbook.xml').decode()); self.assertIn('Otomobil', z.read('xl/worksheets/sheet3.xml').decode()); self.assertIn('Nasıl yazılır', z.read('xl/worksheets/sheet2.xml').decode())
        satir = lambda pl, tip='Otomobil', yil=2020, mu=46400: [pl, 'Deneme <Araç>', tip, yil, 'Dizel', 85000, None, None, None, None, None, None, None, mu]
        sec = lambda b, ad='dolu.xlsx': p.locator('#akf').set_input_files({'name': ad, 'mimeType': 'application/octet-stream', 'buffer': b})
        sec(b'PK\x03\x04bozuk'); expect(p.locator('#ht')).to_contain_text('okunamadı'); sec('Plaka;Ad\n1;2'.encode(), 'liste.csv'); expect(p.locator('#ht')).to_contain_text('şablon')
        baska = doldur(s, [satir('99 EXC 001')]); y = io.BytesIO(); a, b = zipfile.ZipFile(io.BytesIO(baska)), zipfile.ZipFile(y, 'w')
        for n in a.namelist(): b.writestr(n, a.read(n).replace(b'Plaka *', b'Arac no'))
        b.close(); sec(y.getvalue()); expect(p.locator('#ht')).to_contain_text('şu sütun bulunamadı: Plaka')
        sec(doldur(s, [])); expect(p.locator('#ht')).to_contain_text('altında kayıt yok')
        # Örnek açılınca seçili dosya bırakılır; yanıtı geç gelen dosya başka listede veya sonraki dosyanın yerine görünmez.
        k = p.locator('#aks'); ak = p.locator('#pen .da [type=submit]'); sec(doldur(s, [satir('99 EXC 009')]), 'bir.xlsx'); expect(k).to_contain_text('1 satır aktarılmaya hazır'); p.get_by_role('button', name='Örnek listeyle dene').click(); ak.click(); expect(p.locator('#ht')).to_contain_text('Önce dosyayı seçin'); self.assertEqual(self.oku()['v'], [])
        bek = []; p.route('**/filo/aktar', lambda y: bek.append(y)); sec(doldur(s, [satir('99 EXC 009')]), 'gec.xlsx'); p.wait_for_timeout(400); sec(doldur(s, [satir('99 EXC 008')]), 'son.xlsx'); p.wait_for_timeout(400); self.assertEqual(len(bek), 2); bek[1].fallback(); expect(k).to_contain_text('son.xlsx'); bek[0].fallback(); p.wait_for_timeout(400); expect(k).to_contain_text('son.xlsx')
        sec(doldur(s, [satir('99 EXC 009')]), 'gec.xlsx'); p.wait_for_timeout(400); p.locator('#pen').get_by_role('button', name='Servis firmaları').click(); bek[2].fallback(); p.wait_for_timeout(400); expect(k).to_have_text(''); p.unroute('**/filo/aktar'); p.locator('#pen').get_by_role('button', name='Araçlar').click()
        sec(doldur(s, [satir('99 EXC 001'), satir('99 EXC 002', tip='Uçak'), satir('99 EXC 003', mu='05.03.2027'), satir('99exc001')])); k = p.locator('#aks'); expect(k).to_contain_text('2 satır aktarılmaya hazır'); expect(k.locator('tbody tr')).to_have_count(2); self.assertEqual(k.locator('tbody td:first-child').all_inner_texts(), ['3', '5']); self.cek(p, 'aktar-1'); self.assertEqual(self.oku()['v'], [])
        p.locator('#pen .da [type=submit]').click(); expect(k).to_contain_text('2 satır aktarıldı'); self.cek(p, 'aktar-2'); p.locator('#pen .da [data-p=kapat]').click(); expect(p.locator('#pen')).not_to_be_visible(); expect(p.locator('#ana')).to_contain_text('99 EXC 003'); o = self.oku(); self.assertEqual(sorted(v['plaka'] for v in o['v']), ['99 EXC 001', '99 EXC 003']); self.assertEqual({b['bitis'] for b in o['b']}, {'2027-01-13', '2027-03-05'})
        # Kayıt sürerken başka pencere açılırsa o pencereye dokunulmaz.
        p.evaluate('A.aktar({t:"arac"})'); sec(doldur(s, [satir('99 EXC 007'), satir('99 EXC 006', tip='Uçak')]), 'kismi.xlsx'); expect(k).to_contain_text('hazır'); bek.clear(); p.route('**/filo/aktar', lambda y: bek.append(y)); ak.click(); p.wait_for_timeout(300); expect(p.locator('.ax-aktar-liste button').first).to_be_disabled(); p.evaluate('P.close()'); p.evaluate('A.yeniArac({})'); bek[0].fallback(); expect(p.locator('#bil')).to_contain_text('1 kayıt aktarıldı. 1 satır aktarılmadı.'); expect(p.locator('#pb')).to_have_text('Yeni araç'); expect(p.locator('#ht')).to_have_text('')
        # İleti açık pencerenin üstünde okunur; kapanan pencerenin sonucu ve hatası da iletiyle gelir, yeni pencereye yazılmaz.
        self.assertTrue(p.evaluate("document.querySelector('#bil').matches(':popover-open')")); self.cek(p, 'aktar-ileti'); p.evaluate('P.close()')
        p.unroute('**/filo/aktar'); p.evaluate('A.aktar({t:"arac"})'); sec(doldur(s, [satir('99 EXC 005'), satir('99 EXC 006', tip='Uçak')]), 'kapali.xlsx'); expect(k).to_contain_text('hazır'); bek.clear(); p.route('**/filo/aktar', lambda y: bek.append(y)); ak.click(); p.wait_for_timeout(300); p.evaluate('P.close()'); bek[0].fallback(); expect(p.locator('#bil')).to_contain_text('1 kayıt aktarıldı. 1 satır aktarılmadı.')
        p.unroute('**/filo/aktar'); p.evaluate('A.aktar({t:"arac"})'); sec(doldur(s, [satir('99 EXC 004')]), 'kopuk.xlsx'); expect(k).to_contain_text('hazır'); bek.clear(); p.route('**/filo/aktar', lambda y: bek.append(y)); ak.click(); p.wait_for_timeout(300); p.evaluate('P.close()'); p.evaluate('A.yeniArac({})'); bek[0].abort(); expect(p.locator('#bil')).to_have_text('Önceki kayıt tamamlanmadı. Bağlantı kurulamadı; listeyi denetleyip yeniden deneyin.'); expect(p.locator('#ht')).to_have_text(''); p.unroute('**/filo/aktar'); p.evaluate('P.close()')
        # Olağan kayıt sürerken başka pencere açılırsa başarı iletisi yine görünür, yeni pencere açık kalır.
        p.evaluate("pencere('Bir','<p>x</p>','Kaydet',()=>new Promise(r=>window.bitir=r))"); p.locator('#pen .da [type=submit]').click(); p.evaluate('P.close()'); p.evaluate('A.yeniArac({})'); p.evaluate("bitir('Gider kaydedildi.')"); expect(p.locator('#bil')).to_have_text('Gider kaydedildi.'); expect(p.locator('#pb')).to_have_text('Yeni araç'); p.evaluate('P.close()')
        for ekran, ad, satirlar, ileti in (('takvim', 'tarih-sablonu', [['99 EXC 001', 'Kasko', '05.03.2027', 'P-1', 'Şirket', None]], '1 kayıt'), ('yakit', 'yakit-sablonu', [['99 EXC 001', '05.03.2026', 80000, 'Dizel', 42.5, '2.150,75', None, 'İst'], ['99 EXC 001', 46100, 81000, 'AdBlue', 40, 2000, 'Hayır', None]], '2 kayıt'), ('gider', 'gider-sablonu', [['99 EXC 003', self.oku()['tn']['gider'][0]['ad'], '05.03.2026', 99.9, None]], '1 kayıt'), ('firmalar', 'servis-firmasi-sablonu', [['Deneme Servis', '0212 000 00 00', 'Bakım']], '1 kayıt')):
            self.git(p, ekran); self.ac(p, 'aktar')
            with p.expect_download() as i: p.locator('#pen [data-a=aktSablon]').click()
            self.assertEqual(i.value.suggested_filename, ad + '.xlsx'); sec(doldur(i.value.path(), satirlar)); expect(p.locator('#aks')).to_contain_text('hazır'); self.assertEqual(p.locator('#aks tbody tr').count(), 0, p.locator('#aks').inner_text()); self.kaydet(p, ileti + ' aktarıldı')
        o = self.oku(); self.assertEqual(sorted((y['lt'], y['tutar'], y['dolu']) for y in o['y']), [(40.0, 2000.0, False), (42.5, 2150.75, True)]); self.assertEqual((o['f'][0]['ad'], [v['km'] for v in o['v'] if v['plaka'] == '99 EXC 001']), ('Deneme Servis', [85000]))

    def test_kullanim_kilavuzu(self):
        p = self.sayfa(adres='/filo#kilavuz'); a = p.locator('#ana .klv'); self.assertEqual(a.evaluate_all('L => L.map(x => x.id.slice(4))'), [x['adres'].split('kilavuz-')[1] for x in sayfa.KILAVUZ['bolumler']]); self.assertEqual(a.locator('summary').all_inner_texts(), [x['ad'] for x in sayfa.KILAVUZ['bolumler']])
        self.git(p, 'kilavuz-sss'); expect(p.locator('#klv-sss')).to_have_attribute('open', ''); expect(p.locator('#klv-sss')).to_contain_text('Telefon kaybolursa'); self.assertNotIn('**', p.locator('#ana').inner_text()); self.cek(p, 'kilavuz')

    def test_menu_dugmeleri(self):
        p = self.sayfa(); y = p.locator('#menu .ysk'); n = p.locator('#menu .sh-mi').count(); self.assertGreaterEqual(n, 6); self.assertEqual(y.count(), n); expect(p.locator('#menu .sh-mi.sel')).to_have_text('Genel bakış')
        with p.context.expect_page() as b: p.get_by_role('link', name='Yakıt yeni sekmede aç').click()
        s = b.value; expect(s.locator('#menu .sh-mi.sel')).to_have_text('Yakıt'); self.assertTrue(s.url.endswith('/filo#yakit')); s.close(); expect(p.locator('#menu .sh-mi.sel')).to_have_text('Genel bakış')
        en = lambda: p.locator('.yan').evaluate('e => e.getBoundingClientRect().width'); d = p.locator('#menu-dar'); ilk = en(); p.locator('.yan').hover(); expect(d).to_have_css('opacity', '1'); self.cek(p, 'menu-acik')
        d.click(); expect(d).to_have_attribute('aria-label', 'Menüyü aç'); p.wait_for_timeout(300); self.assertEqual((ilk, en()), (248, 68)); expect(y.first).to_be_hidden(); self.cek(p, 'menu-dar')
        p.reload(); expect(p.locator('#menu .sh-mi.sel')).to_be_visible(); expect(p.locator('.yan')).to_have_css('width', '68px'); p.locator('#menu .sh-mi').nth(1).click(); expect(p.locator('#menu .sh-mi.sel')).to_have_text('Araç kayıtları'); d.click(); expect(d).to_have_attribute('aria-label', 'Menüyü daralt')
        p.set_viewport_size({'width': 390, 'height': 800}); expect(d).to_be_hidden(); expect(y.first).to_be_hidden(); expect(p.locator('#menu .sh-mi').first).to_be_visible()

    def test_filo_sorumlusu_akisi(self):
        p = self.sayfa(); self.git(p, 'araclar'); self.ac(p, 'yeniArac'); self.yaz(p, plaka='99 TST 001', ad='<b>Deneme</b>', yil='20', km='1000', bakim=g(1)); p.locator('#pen .da [type=submit]').click(); expect(p.locator('#ht')).to_contain_text('dört rakam'); self.yaz(p, yil='2020')
        p.ag = False; p.locator('#pen .da [type=submit]').click(); expect(p.locator('#ht')).to_contain_text('Bağlantı kurulamadı'); p.ag = True; self.kaydet(p); v = self.bir('v'); self.assertEqual(v['ad'], '<b>Deneme</b>')
        self.git(p, f'arac-{v["id"]}'); expect(p.locator('#ana')).to_contain_text('<b>Deneme</b>'); self.ac(p, 'yeniArac'); self.yaz(p, ad='Deneme Araç', muayene=g(-3)) if p.locator('#pen [name=muayene]').count() else self.yaz(p, ad='Deneme Araç'); self.kaydet(p)
        self.git(p, 'firmalar'); self.ac(p, 'yeniFirma'); self.yaz(p, ad='Deneme Servis'); self.kaydet(p)
        self.git(p, 'takvim'); self.ac(p, 'takipEkle'); self.yaz(p, tur='Kasko', bitis=g(20), pol='P-1', sir='Şirket'); self.kaydet(p); self.ac(p, 'sorAta'); self.yaz(p, k=self.k['yan'], **{'not': 'Randevu alın'}); self.kaydet(p); self.assertTrue(any(b['sor'] and b['sor']['ks'] == self.k['yan'] for b in self.oku()['b']))
        for i in range(p.locator('#ana [data-a=belge]').count()): self.ac(p, 'belge', 0); [self.yaz(p, **{a: x}) for a, x in (('pol', 'P-2'), ('sir', 'Yeni')) if p.locator(f'#pen [name={a}]').count()]; self.kaydet(p)
        # KAR-062: modülün kendi zili yoktur; ortak zil adın solundadır, Filo bildirimini gösterir ve ilgili ekranı açar
        with self.s.tx() as c: c.execute("INSERT INTO aidexa_people.filo_bildirim(kisi,anahtar,metin,adres,tarih) VALUES(%s,'t0-2026-01-01-x2026-01-02','Geciken iş','/filo#takvim',%s),(%s,'deneme','Deneme aracının muayene zamanı yaklaşıyor.','/filo#takvim',%s)", (self.k['ben'], g(-20), self.k['ben'], g(20)))
        p.evaluate("dispatchEvent(new Event('aidexa:bildirim-yenile'))"); z = p.locator('.sh-actions .zl'); expect(z).to_have_count(1); expect(z).to_have_class(re.compile('var')); self.assertLess(z.bounding_box()['x'], p.locator('#av').bounding_box()['x'])
        self.git(p, 'genel'); z.click(); s = p.locator('.zl-pen .zl-sat', has_text='Deneme aracının'); expect(s).to_be_visible(); self.cek(p, 'zil'); self.assertEqual(p.evaluate("()=>{const c=(e,k)=>getComputedStyle(e)[k],z=document.querySelector('.sh-actions .zl'),b=z.cloneNode();b.className='zl bos';z.after(b);const r=[new Set([...document.querySelectorAll('.zl-pen .zl-sat')].map(e=>c(e,'padding'))).size,document.querySelectorAll('.zl-sat.gec').length,c(b,'padding')==c(z,'padding')];b.remove();return r}"), [1, 1, True])  # modülün stilleri ortak zili bozmaz
        s.locator('.zl-ana').click(); p.wait_for_url('**/filo#takvim'); expect(p.locator('.zl-pen')).to_have_count(0)
        self.git(p, 'teslim'); self.ac(p, 'teslimEt'); self.yaz(p, k=self.k['ast'], km='1100'); self.cek(p, 'zimmet-pencere'); p.locator('#pen [name=foto]').set_input_files({'name': 'a.png', 'mimeType': 'image/png', 'buffer': PNG}); self.kaydet(p); o = self.oku(); self.assertEqual((o['t'][0]['ks'], o['dosya'][0]['tur']), (self.k['ast'], 'Zimmet fotoğrafı')); self.git(p, f'arac-{v["id"]}'); p.get_by_role('button', name='Belge ve fotoğraf').click() if p.get_by_role('button', name='Belge ve fotoğraf').count() else p.locator('#ana .sek >> text=Belge ve fotoğraf').click(); expect(p.locator('#ana .dl img')).to_be_visible(); self.assertGreater(p.locator('#ana .dl img').evaluate('i=>i.decode().then(()=>i.naturalWidth)'), 50)
        self.git(p, 'zimmet-' + str(o['t'][0]['no'])); self.cek(p, 'zimmet')
        self.git(p, 'bakim'); self.ac(p, 'yeniServis'); p.locator('#pen [name=neden]').first.check(); self.yaz(p, sikayet='Ses var'); self.kaydet(p); n = self.oku()['s'][0]['no']; self.git(p, 'servis-' + n); expect(p.locator('#ana [data-a=onayla]')).to_be_visible()
        self.git(p, 'hatirlatma'); self.ac(p, 'hatAyar'); [p.locator(f'#pen [data-s=kisi][data-n={a}]').click() for a in ('fs', 'oy')]; [p.locator(f'#pen select[name={a}]').select_option(self.k['ben']) for a in ('fs', 'oy')]; self.kaydet(p); self.assertEqual([x['id'] for x in self.oku()['ht']['onaycilar']], [self.k['ben']])
        self.git(p, 'servis-' + n); p.locator('#ana [data-a=onayla]').click(); expect(p.locator('#ana [data-a=gonder]')).to_be_visible(); self.ac(p, 'gonder'); self.yaz(p, km='1200', anahtar='1'); self.kaydet(p); self.ac(p, 'teslimAl'); self.yaz(p, km='1210', pad='Balata', pal='2', ptt='1.500,50', iscilik='500', kdv='400', fatura='F-1', ftar=g()); p.locator('#pen [name=iac]').first.fill('Balata değişti'); [x.check() for x in p.locator('#pen [name=kontrol]').all()]; self.cek(p, 'teslim-al'); self.kaydet(p); s = self.oku()['s'][0]; self.assertEqual((s['parca'][0]['tutar'], s['iscilik'], s['ckm']), (1500.5, 500, 1210)); self.cek(p, 'servis')
        self.ac(p, 'fatD'); self.yaz(p, iscilik='600', n='Yanlış yazıldı'); self.kaydet(p); self.assertEqual(self.oku()['s'][0]['iscilik'], 600)
        self.git(p, 'yakit'); self.ac(p, 'yeniYakit'); self.yaz(p, km='1300', cins='AdBlue', lt='40', tutar='2.000'); self.kaydet(p); self.ac(p, 'kayitIptal'); self.yaz(p, n='Yanlış araç'); self.kaydet(p); self.assertEqual(self.oku()['y'], [])
        self.git(p, 'cezalar'); self.ac(p, 'cezaYaz'); self.yaz(p, no='C-1', tarih=g(), saat='00:00', ihlal='Hız', tutar='900'); self.kaydet(p, 'ast'); p.locator('#ana [data-a=cezaOde]').click(); expect(p.locator('#ana [data-a=cezaOde]')).to_have_count(0)
        self.git(p, 'lastikler'); self.ac(p, 'lasYaz'); self.yaz(p, marka='Marka'); p.locator('#pen [name=lno]').first.fill('205/55 R16 91V'); p.keyboard.press('Tab'); expect(p.locator('#pen [name=lno]').nth(3)).to_have_value('205/55 R16 91V'); p.locator('#pen [name=lsem]').first.select_option('Yok'); self.kaydet(p); self.assertEqual(len(self.oku()['l'][0]['t']), 4)
        self.git(p, 'tanimlar'); self.ac(p, 'tanYaz'); self.yaz(p, ad='Uçan araç ' + AN); self.kaydet(p); self.git(p, 'malzeme'); self.ac(p, 'malYaz'); self.yaz(p, ad='Takoz ' + AN, adet='2'); self.kaydet(p); self.assertTrue(any(m['ad'] == 'Takoz ' + AN for m in self.oku()['m']))
        self.git(p, 'rapor')
        with p.expect_download() as i: p.locator('#ana button', has_text='Excel').first.click()
        self.assertTrue(i.value.suggested_filename.endswith('.xlsx'))
        with p.expect_download() as i: p.locator('#ana button', has_text='PDF').first.click()
        self.assertTrue(Path(i.value.path()).read_bytes().startswith(b'%PDF'))

    def test_surucu_telefonda_gorev(self):
        v = self.arac(); w = self.arac('99 TST 002'); p = self.sayfa(self.sur, 390, 844, f'/filo?telefon={w}'); self.assertEqual(p.evaluate('location.pathname+location.search+location.hash'), f'/filo#telefon-{w}'); expect(p.locator('#gb [name=v]')).to_have_value(str(w)); expect(p.locator('[data-a=aktar]')).to_have_count(0)
        p.locator('#gb .d.ana').click(); expect(p.locator('#gh')).to_contain_text('boş bırakılamaz'); p.locator('#gb [name=amac]').select_option('Yardım dağıtımı'); p.locator('#gb [name=km]').fill('1005'); oz = p.locator('#gb details[data-oto]'); oz.locator('summary').click(); tg = p.locator('#gb [name=t]'); ilk = tg.input_value(); tg.fill('31.02.2026'); oz.locator('summary').click(); p.locator('#gb .d.ana').click(); expect(p.locator('#gh')).to_contain_text('Tarih gün.ay.yıl olmalı'); expect(tg).to_be_visible(); tg.fill(ilk); oz.locator('summary').click(); p.locator('#gb .d.ana').click(); expect(p.locator('#gb .d.ana')).to_contain_text('bitir'); self.cek(p, 'gorev-ac'); d = self.oku()['d'][0]; self.assertEqual(d['bt'], g()); expect(p.locator('#gb [data-oto]')).to_contain_text('otomatik'); expect(p.locator('#gb [name=amac]')).to_have_value('Yardım dağıtımı'); self.assertEqual((d['v'], d['ks'], d['bk'] if 'bk' in d else 1005), (w, self.k['ast'], 1005))
        self.is_('gorevBasla', 409, v=w, km=1005, tarih=g(), saat='00:00', amac=self.oku()['tn'].get('amac', [{'ad': 'Diğer'}])[-1]['ad'])
        p.locator('#gb [name=km]').fill('1050'); p.locator('#gb .d.ana').click(); expect(p.locator('#gb .d.ana')).to_contain_text('başla'); self.assertEqual(self.bir('v', id=w)['km'], 1050)
        self.assertLessEqual(p.evaluate('document.documentElement.scrollWidth'), 390); self.git(p, 'tanimlar'); expect(p.locator('#ana [data-a=tanYaz]')).to_have_count(0); self.assertNotEqual(v, w)

    def test_telefon_kaydi_ve_rapor(self):
        v = self.arac(); c = self.telefon_istemcisi(); t = self.sayfa(c, 390, 844, f'/filo?telefon={v}'); kaydet = lambda: t.locator('#f .d.ana').click(); yaz = lambda **k: [t.locator(f'#f [name={a}]').fill(x) for a, x in k.items()]
        kaydet(); expect(t.locator('#ht')).to_contain_text('Ad boş bırakılamaz'); self.cek(t, 'telefon-kayit'); yaz(ad='ast', soyad='Deneme', birim='<b>Lojistik</b>', lokasyon='Merkez')
        with self.kok() as d: d.execute('UPDATE aidexa_people.filo_ayar SET sorumlular=ARRAY[%s]', (self.k['ben'],))
        kaydet(); expect(t.locator('#ic')).to_contain_text('onayı bekleniyor'); self.cek(t, 'telefon-bekliyor')
        p = self.sayfa(); expect(p.locator('#ana')).to_contain_text('Servis onaylayan henüz seçilmedi'); z = p.locator('.sh-actions .zl'); expect(z).to_have_class(re.compile('var')); z.click(); expect(p.locator('.zl-pen h3.acil + .zl-sat')).to_contain_text('Onayınız bekleniyor'); z.click(); self.git(p, 'telefonlar'); expect(p.locator('#ana')).to_contain_text('<b>Lojistik</b>'); self.cek(p, 'telefonlar'); self.ac(p, 'telOnay'); expect(p.locator('#pen [name=k]')).to_have_value(self.k['ast']); self.kaydet(p, 'artık telefonundan'); expect(p.locator('#ana')).to_contain_text('Onaylı')
        # Tek form (FLO-K31): işler işaretlenir, tek düğme hepsini kaydeder. Bina Tesis bölümü görünür, basılamaz.
        foto = lambda b, n='k.png': t.locator(f'#f [data-ft={b}]').last.set_input_files({'name': n, 'mimeType': 'image/png', 'buffer': PNG}); sec = lambda b: t.locator(f'#f [data-b={b}]').click()
        t.locator('#yenile').click(); expect(t.locator('#f [name=v]')).to_have_value(str(v)); expect(t.locator('#kaydet')).to_have_text('Göreve başla'); self.cek(t, 'telefon-basla'); self.assertTrue(t.locator('.pas input').is_disabled()); t.locator('.pas').click(); expect(t.locator('#kaydet')).to_have_text('Göreve başla'); expect(t.locator('.pas')).to_contain_text('Henüz kullanıma açılmadı')
        sec('km'); expect(t.locator('#kaydet')).to_be_disabled(); sec('aa'); t.locator('#f [name=yer]').select_option('Fren/lastik'); yaz(ac='Fren sesi var'); kaydet(); expect(t.locator('#ht')).to_contain_text('üzerinizde görünmüyor')
        sec('km'); expect(t.locator('#kaydet')).to_have_text('2 işi kaydet'); kaydet(); expect(t.locator('#ht')).to_have_text('Yapılacak iş boş bırakılamaz.'); t.locator('#f [name=amac]').select_option('Yardım dağıtımı'); yaz(km='1005'); foto('aa'); foto('aa'); expect(t.locator('#on-aa img')).to_have_count(2); t.locator('#on-aa button').first.click(); expect(t.locator('#on-aa img')).to_have_count(1)
        t.locator('[data-ek=kaza]').click(); t.locator('[data-ek=""]').click(); expect(t.locator('#f [name=ac]')).to_have_value('Fren sesi var'); expect(t.locator('#on-aa img')).to_have_count(1); self.cek(t, 'telefon-ariza'); kaydet(); expect(t.locator('#sn li')).to_have_count(2); expect(t.locator('#sn')).to_contain_text('SRV-0001'); self.cek(t, 'telefon-sonuc')
        t.locator('#yeni').click(); expect(t.locator('#ic')).to_contain_text('görevdesiniz'); self.cek(t, 'telefon-bitir'); kaydet(); expect(t.locator('#ht')).to_contain_text('Görev bitmediyse')
        # Biri kaydedilemezse kaydedilen formdan çıkar, kalan yazılanlarla ve fotoğrafıyla durur.
        sec('yk'); t.locator('#f [name=cins]').select_option('AdBlue'); yaz(lt='12,5', ykm='1.020', tutar='600', km='1010'); foto('yk', 'fis.png'); self.cek(t, 'telefon-yakit'); kaydet(); expect(t.locator('#ht')).to_contain_text('Görevi bitir kaydedilemedi: Kilometre 1.020'); self.cek(t, 'telefon-yarim'); expect(t.locator('#f [data-b=yk]')).not_to_be_checked(); expect(t.locator('#f [name=km]')).to_have_value('1010'); y = self.oku()['y'][0]; self.assertEqual((y['cins'], y['lt'], y['km']), ('AdBlue', 12.5, 1020))
        t.locator('[data-ek=kaza]').click(); yaz(yer='Kavşak', ac='Tampon çizildi'); t.locator('#f [name=foto]').set_input_files({'name': 'k.png', 'mimeType': 'image/png', 'buffer': PNG}); self.cek(t, 'telefon-kaza'); expect(t.locator('#ht')).to_have_text(''); kaydet(); expect(t.locator('#bil')).to_contain_text('HSR-'); self.assertEqual(sorted(f['tur'] for f in self.oku()['dosya']), ['Hasar fotoğrafı', 'Servis fotoğrafı', 'Yakıt fişi'])
        yaz(km='1050'); kaydet(); expect(t.locator('#sn')).to_contain_text('Görev bitti'); self.assertEqual((len(self.oku()['y']), self.bir('v', id=v)['km'], self.bir('d')['bkm']), (1, 1050, 1005)); self.assertLessEqual(t.evaluate('document.documentElement.scrollWidth'), 390)
        # Göreve başlandıktan sonra gelen hata: form görev hâline döner, yakıt bölümü doldurulduğu gibi kalır.
        t.locator('#yeni').click(); t.locator('#f [name=amac]').select_option('Diğer'); sec('yk'); t.locator('#f [name=cins]').select_option('Dizel'); yaz(lt='40', tutar='2000', ykm='1.040'); kaydet(); expect(t.locator('#ht')).to_contain_text('Yakıt alımı kaydedilemedi'); expect(t.locator('#ic')).to_contain_text('görevdesiniz'); expect(t.locator('#f [name=lt]')).to_have_value('40'); expect(t.locator('#f [data-b=km]')).not_to_be_checked(); yaz(ykm='1060'); kaydet(); expect(t.locator('#sn li')).to_have_count(1); self.assertEqual(len(self.oku()['y']), 2)
        t.locator('#yeni').click(); yaz(km='1060'); kaydet(); expect(t.locator('#sn')).to_contain_text('Görev bitti')
        ik = (PORTAL / 'filo/telefon.js').read_text(encoding='utf-8'); ik = re.findall(r"(\w+):'(<[^']+)'", ik[ik.index('const IK='):ik.index('let FT=')]); kut = {re.sub(r'\s+', ' ', re.sub(r'(?s).*?<svg[^>]*>|</svg>.*', '', x.read_text())).strip() for x in (PORTAL.parent / 'shared/design-system/icons/src/ik').glob('*.svg')}; self.assertEqual((len(ik), {k for k, x in ik if x not in kut}), (9, set()))
        p.reload(); expect(p.locator('#ana')).to_have_attribute('aria-busy', 'false'); self.is_('firmaEkle', ad='Deneme Servis', tel='', **{'is': ''}); p.reload(); self.git(p, 'servis-SRV-0001'); expect(p.locator('#ana')).to_contain_text('Henüz seçilmedi'); self.cek(p, 'servis-firmasiz'); self.ac(p, 'firmaSec'); self.kaydet(p, 'servis firması seçildi'); expect(p.locator('#ana [data-a=firmaSec]')).to_have_count(0)
        self.git(p, 'yakit'); expect(p.locator('#ana [data-a=dosBak]')).to_have_text('Fişi gör'); self.git(p, 'gorevrapor'); expect(p.locator('#ana .oz')).to_contain_text('55 km'); p.locator('[data-a=rpG]', has_text='Araca').click(); expect(p.locator('#ana')).to_contain_text('Kullanan personel'); self.cek(p, 'gorev-raporu')
        for a, uz in (('gorevX', '.xlsx'), ('gorevP', '.pdf')):
            with p.expect_download() as i: p.locator(f'#ana [data-a={a}]').click()
            self.assertTrue(i.value.suggested_filename.endswith(uz))
        p.locator('#ana [data-rp=b]').fill(g(-3)); p.locator('#ana [data-rp=s]').fill(g(-2)); expect(p.locator('#ana')).to_contain_text('Bu seçimde görev formu yok')
        self.git(p, f'arac-{v}'); p.locator('#ana a', has_text='İşlem geçmişi').first.click(); expect(p.locator('#ana .gec img')).to_have_count(2); self.ac(p, 'islemYaz'); self.yaz(p, b='<i>Kilit</i> ayarlandı'); p.locator('#pen [name=foto]').set_input_files({'name': 'b.png', 'mimeType': 'image/png', 'buffer': PNG}); self.kaydet(p, 'İşlem kaydedildi'); expect(p.locator('#ana .gec')).to_contain_text('<i>Kilit</i>'); expect(p.locator('#ana .gec img')).to_have_count(3); self.cek(p, 'islem-gecmisi')
        p.locator('#ana .gec img').first.click(); expect(p.locator('#pen .bak')).to_be_visible(); self.assertGreater(p.locator('#pen .bak').evaluate('i=>i.decode().then(()=>i.naturalWidth)'), 50); p.locator('#pen [data-p=kapat]').first.click()
        with p.expect_download() as i: p.locator('#ana [data-a=gecPdf]').click()
        self.git(p, 'telefonlar'); self.ac(p, 'telKapat'); self.kaydet(p, 'kapatıldı'); t.reload(); expect(t.locator('#f [name=soyad]')).to_be_visible()

    def test_zimmet_iade_demirbas(self):
        v = self.arac(); w = self.arac('99 TST 002'); self.demirbas(); p = self.sayfa(); self.git(p, 'demirbas'); self.ac(p, 'zimmetle'); self.yaz(p, no=self.dem['d'], v=str(v)); self.kaydet(p); self.assertEqual(self.bir('z', id=self.dem['d'])['v'], v); self.ac(p, 'zAktar'); self.yaz(p, v=str(w)); self.kaydet(p); self.zimmet(w); p.reload(); expect(p.locator('#ana')).to_have_attribute('aria-busy', 'false')
        self.git(p, 'teslim'); expect(p.locator('#ana')).to_contain_text('ast'); z = self.oku()['t'][0]; self.git(p, 'zimmet-' + str(z['no'])); self.ac(p, 'geriAl'); self.yaz(p, km='1200'); self.cek(p, 'iade'); self.kaydet(p); self.assertTrue(self.oku()['t'][0]['iade'])
        self.git(p, 'demirbas'); self.ac(p, 'zIade'); self.kaydet(p); self.assertFalse(any(x['v'] for x in self.oku()['z'])); self.git(p, f'arac-{v}'); self.ac(p, 'karekod'); self.cek(p, 'karekod')


if __name__ == '__main__': unittest.main()
