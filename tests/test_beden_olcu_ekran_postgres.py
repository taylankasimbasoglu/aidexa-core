"""EXA-118: Beden Ölçü ekranları; gerçek PostgreSQL, gerçek sunucu kodu ve gerçek tarayıcı. Bütün aileler uydurmadır."""
import os
from datetime import timedelta
from unittest import mock
from pathlib import Path
from urllib.parse import unquote, urlsplit
from playwright.sync_api import sync_playwright, expect
from aidexa_people.beden_olcu.excel import xlsx
from aidexa_people.domain import today
from marka_fixture import sun
from test_beden_olcu_postgres import ORIGIN, Ortak, fert

SAYFA = ORIGIN + '/giyim-yardimi/beden-olcu'; RESIM = os.getenv('BEDEN_RESIM')  # yalnız elle bakmak için: ekran görüntülerinin klasörü


class BedenOlcuEkran(Ortak):
    @classmethod
    def setUpClass(cls):
        super().setUpClass(); cls.w = sync_playwright().start(); cls.addClassCleanup(cls.w.stop)
        cls.b = cls.w.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH', '/usr/bin/chromium'), args=['--no-sandbox', '--no-proxy-server', '--disable-dev-shm-usage']); cls.addClassCleanup(cls.b.close)

    def sayfa(self, kim=None, en=1366, boy=900, dil='tr-TR'):
        c = self.b.new_context(viewport={'width': en, 'height': boy}, locale=dil, timezone_id='Europe/Istanbul', accept_downloads=True); self.addCleanup(c.close)
        p = c.new_page(); p.set_default_timeout(6000); hatalar, istemci, disari = [], self.istemci(kim) if kim else self.app.test_client(), []
        p.on('pageerror', lambda e: hatalar.append(str(e))); p.on('console', lambda m: hatalar.append(m.text) if m.type == 'error' and 'status of' not in m.text else None)
        def sunucu(route):
            q = route.request; u = urlsplit(q.url)
            if q.url.startswith('blob:') or q.url.startswith('data:'): return route.continue_()
            if not q.url.startswith(ORIGIN): disari.append(q.url); return route.fulfill(status=200, content_type='text/html', body='<p>dış</p>')
            if sun(route): return
            b = {k: v for k, v in q.headers.items() if k in ('content-type', 'x-csrf-token')}
            if q.method == 'POST': b.update({'Origin': ORIGIN})
            r = istemci.open(u.path + ('?' + u.query if u.query else ''), method=q.method, headers=b, data=q.post_data_buffer); self.isle()
            route.fulfill(status=r.status_code, headers={k: v for k, v in r.headers.items() if k.lower() not in ('content-length', 'set-cookie')}, body=r.data)
        c.route('**/*', sunucu); p.disari = disari; self.addCleanup(lambda: self.assertEqual(hatalar, [])); return p
    def cek(self, p, ad):
        if RESIM: p.screenshot(path=f'{RESIM}/{ad}.png', full_page=True)

    def doldur(self, p, ad, yil='1990', cocuk=False, bilinmez=False):
        """Bir kişinin adımını doldurur."""
        k = p.locator('.af')
        if ad: k.locator('input[id*=ad]').first.fill(ad)
        k.locator('select[id*=cins]').select_option('FEMALE'); k.locator('input[id*=yil]').fill(yil)
        for a, v in (('ust', 'AGE_5' if cocuk else 'M'), ('alt', 'AGE_5' if cocuk else 'SIZE_38'), ('ayak', 'UNKNOWN' if bilinmez else 'SHOE_28' if cocuk else 'SHOE_38')): k.locator(f'select[id*={a}]').first.select_option(v)

    def test_aile_formu(self):
        n = self.nokta('Çınar Sosyal Tesisi', so='Xarunta Çınar'); d = self.dagitim(); a = self.aile(d); self.yap('mesaj_hazirla', dag=d, ids=[a['id']]); self.yap('mesaj_gonderildi', dag=d, id=a['id'], kanal='', tip='')
        p = self.sayfa(en=390, boy=844); p.goto(SAYFA + '/form#' + a['tk']); k = p.locator('.af'); k.get_by_role('button').first.wait_for(); self.cek(p, 'form-0')
        expect(k.locator('details')).to_have_count(0); self.addCleanup(self.sql, 'DELETE FROM aidexa_people.beden_tanim'); self.yap('genel_yaz', birim=self.t1, veri={**self.oku()['G'][self.t1], 'kvkk': 'yayinda'}); p.reload(); kv = k.locator('details').first; kv.wait_for(); expect(kv.locator('p').first).to_be_hidden(); kv.locator('summary').click(); expect(kv).to_contain_text('fener@denizfeneri.org.tr'); expect(kv.locator('p').last).to_be_visible(); self.assertEqual(kv.locator('p').count(), 7); self.assertLessEqual(p.evaluate('document.documentElement.scrollWidth'), 391); self.cek(p, 'form-kvkk')
        for dil, yon in (('العربية', 'rtl'), ('فارسی', 'rtl'), ('Soomaali', 'ltr'), ('Türkçe', 'ltr')): k.get_by_role('button', name=dil).click(); expect(p.locator(f'.af[dir={yon}], .af [dir={yon}]').first).to_be_visible(); self.cek(p, 'form-dil-' + yon + dil[:2])
        ileri = lambda: k.locator('button').last.click()
        ileri(); p.locator('select[id*=sayi]').wait_for(); self.assertIn('0555 ••• •• 42', k.inner_text()); self.assertNotIn(a['tel'], p.content()); ileri(); self.cek(p, 'form-1-eksik')
        p.locator('select[id*=sayi]').select_option('2'); p.get_by_text('Çınar Sosyal Tesisi').click(); ileri(); self.doldur(p, None); self.cek(p, 'form-2'); ileri()
        self.doldur(p, 'Ren Sato', str(today().year - 5), cocuk=True); p.evaluate("dispatchEvent(new Event('pagehide'))"); self.cek(p, 'form-3')
        p.reload(); expect(p.locator('input[id*=yil]')).to_have_value(str(today().year - 5))  # yarım kalan form aynı telefonda sürer
        ileri(); self.cek(p, 'form-4'); p.locator('input[type=checkbox]').last.check(); ileri(); expect(k).to_contain_text('BDN-'); self.cek(p, 'form-5')
        x = self.tek(d, a['id']); self.assertEqual((x['durum'], x['nokta'], [u['ad'] for u in x['uyeler']]), ('Form Dolduruldu', n, ['Aoi Sato', 'Ren Sato'])); self.assertEqual(p.evaluate('localStorage.length'), 0)
        p.reload(); p.locator('.af').wait_for(); expect(p.locator('input[id*=yil]')).to_have_count(0); self.cek(p, 'form-kapali'); p.goto('about:blank'); p.goto(SAYFA + '/form#yok'); p.locator('.af').wait_for(); expect(p.locator('.af select')).to_have_count(0); self.cek(p, 'form-gecersiz')
        self.assertEqual(p.disari, [])

    def test_acik_riza_kutusu(self):
        self.addCleanup(self.sql, 'DELETE FROM aidexa_people.beden_tanim'); self.yap('genel_yaz', birim=self.t1, veri={**self.oku()['G'][self.t1], 'riza': 'yayinda'}); d = self.dagitim('personel')
        for sil in (False, True):
            a = self.aile(d); p = self.sayfa(en=390, boy=844); p.goto(SAYFA + '/form#' + a['tk']); k = p.locator('.af'); k.get_by_role('button').first.wait_for(); ileri = lambda: k.locator('button').last.click(); kutu = k.locator('.af-rz')
            ileri(); p.locator('select[id*=sayi]').select_option('1'); ileri(); self.doldur(p, None); k.locator('select[id*=bakim]').select_option('DISABLED'); k.locator('select[id*=bezKul]').select_option('YES'); k.locator('select[id*=hBez]').select_option('M'); ileri()
            expect(kutu).to_contain_text('açık rıza veriyorum'); p.locator('input[type=checkbox]').last.check(); ileri(); expect(kutu).to_contain_text('rıza kutusunu işaretleyiniz'); self.assertEqual(self.tek(d, a['id'])['uyeler'], []); self.cek(p, 'form-riza')
            if sil: kutu.get_by_role('button', name='Bu bilgileri sil').click(); expect(kutu).to_have_count(0); expect(k).to_contain_text('bilgileri silindi')
            else: kutu.locator('input').check()
            ileri(); expect(k).to_contain_text('BDN-'); x = self.tek(d, a['id']); self.assertEqual((x['uyeler'][0]['bakim'], x['uyeler'][0]['hBez'], bool(x['riza'])), ('SPECIAL_CARE_NONE', '', False) if sil else ('DISABLED', 'M', True))

    def excel(self, *satirlar):
        b = xlsx([('Liste', ['Dosya No', 'Ad Soyad', 'Telefon', 'İl', 'İlçe', 'Mahalle', 'Teslim Noktası'], satirlar)])
        return {'name': 'liste.xlsx', 'mimeType': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'buffer': b}

    def test_personel_paneli(self):
        p = self.sayfa(self.per); p.goto(SAYFA); dg = lambda ad, k=p, **x: k.get_by_role('button', name=ad, **({'exact': True} | x)); pen = p.get_by_role('dialog'); sekme = lambda ad: p.get_by_role('tab', name=ad).click(); haber = lambda m: expect(p.locator('.bp > [role=status]')).to_contain_text(m)
        menu = lambda ad: p.locator('#menu-ic').get_by_role('link', name=ad).click()
        dg('Yeni dağıtım').wait_for(); self.cek(p, 'p-liste-bos'); self.assertIn('Aoi Sato', p.inner_text('#kisi')); self.assertNotIn('Ege Bölge', p.content())
        # Tanımlar: nokta ekleme
        menu('Ayarlar ve Tanımlar')
        for ad, sira in (('Lale Kapalı Pazarı', '1'), ('Çınar Sosyal Tesisi', '2')):
            dg('Yeni teslimat noktası').click(); pen.get_by_label('Türkçe ad *').fill(ad); pen.get_by_label('Google Haritalar bağlantısı').fill('https://ornek.test/x'); dg('Noktayı kaydet').click(); expect(pen.get_by_role('alert')).to_be_visible()
            pen.get_by_label('Google Haritalar bağlantısı').fill('https://maps.app.goo.gl/ornek'); pen.get_by_label('Formdaki sırası *').fill(sira); dg('Noktayı kaydet').click(); expect(pen).to_have_count(0)
        expect(p.locator('tbody tr')).to_have_count(self.sql('SELECT count(*) FROM aidexa_people.beden_nokta WHERE birim=%s', (self.t1,))[0][0]); self.cek(p, 'p-noktalar')
        for ad in ('Beden Tablosu', 'Dil Sözlüğü', 'Genel Ayarlar', 'Kullanım Kılavuzu'): sekme(ad); self.cek(p, 'p-tanim-' + ad[:5])
        sekme('Genel Ayarlar'); p.get_by_label('İletişim telefonu').fill('0555 000 00 99'); expect(p.locator('#gnKvkk')).to_have_value('kapali'); p.select_option('#gnKvkk', label='Yayınlansın'); expect(p.locator('#gnRiza')).to_have_value('kapali'); dg('Genel ayarları kaydet').click(); haber('Genel ayarlar kaydedildi'); self.assertEqual(self.oku()['G'][self.t1]['kvkk'], 'yayinda')
        sekme('Beden Tablosu'); p.get_by_role('switch').first.click(); expect(p.get_by_role('switch').first).to_have_attribute('aria-checked', 'false'); p.get_by_role('switch').first.click(); expect(p.get_by_role('switch').first).to_have_attribute('aria-checked', 'true')
        # Dağıtım ve Excel
        menu('Dağıtımlar'); dg('Yeni dağıtım').click(); pen.get_by_label('Dağıtımın adı *').fill('Burdur kış dağıtımı'); pen.get_by_text('Personel belirlesin').click(); self.cek(p, 'p-yeni'); dg('Dağıtımı oluştur').click(); dg("Excel'den aktar").wait_for()
        dg("Excel'den aktar").click(); self.cek(p, 'p-excel-1')
        # KAR-058: sütun tablosu şablonla aynı; örnek liste kayıt eklemez; indirilen boş şablon kayıt oluşturmaz
        self.assertEqual(pen.locator('.ax-aktar th').all_inner_texts(), ['Dosya No', 'Ad Soyad', 'Telefon', 'İl', 'İlçe', 'Mahalle', 'Teslim Noktası']); self.assertEqual(pen.locator('.ax-aktar-dugmeler > *').evaluate_all('l => l.map(e => e.innerText.trim())'), ['Şablonu indir', 'Doldurulan şablonu seç', 'Örnek listeyle dene'])
        self.assertEqual(pen.locator('.ax-aktar-dugmeler > *').evaluate_all('l => l.map(e => e.offsetHeight)'), [44, 44, 44])
        dg('Örnek listeyle dene').click(); expect(pen).to_contain_text('Bu bir örnektir. Hiçbir aile eklenmez.'); expect(pen).to_contain_text('3 satır okundu'); expect(pen).to_contain_text('Cep telefonu hatalı'); expect(pen.get_by_role('button', name='aileyi ekle')).to_have_count(0); self.cek(p, 'p-excel-ornek'); dg('Geri dön').click()
        with p.expect_download() as i: dg('Şablonu indir').click()
        self.assertEqual(i.value.suggested_filename, 'aile-listesi-sablonu.xlsx'); p.set_input_files('#xlDosya', i.value.path()); expect(pen.get_by_role('alert')).to_contain_text('aile satırı yok'); self.cek(p, 'p-excel-bos')
        p.set_input_files('#xlDosya', self.excel(['A-1', 'Aoi Sato', '5550000040', 'Burdur', 'Merkez', 'Örnek Mah.', 'Çınar Sosyal Tesisi'], ['A-2', 'Ren Tanaka', '0555 000 00 41', 'Burdur', 'Merkez', 'Deneme Mah.', ''], ['A-3', '', '0555 000 00 43', '', '', '', '']))
        expect(pen).to_contain_text('3 satır okundu'); self.cek(p, 'p-excel-2'); dg('2 aileyi ekle').click(); haber('2 aile eklendi, 1 satır alınmadı'); expect(p.locator('tbody tr')).to_have_count(2)
        d = self.sql('SELECT max(id) FROM aidexa_people.beden_dagitim')[0][0]; A = {a['no']: a for a in self.oku(d)['A']}; self.assertTrue(A['A-1']['nokta'])
        dg("Excel'den aktar").click(); p.set_input_files('#xlDosya', self.excel(['A-2', 'Ren Tanaka', '0555 000 00 49', 'Burdur', 'Merkez', 'Deneme Mah.', 'Lale Kapalı Pazarı'])); pen.get_by_label('Kayıtlı aile için işlem').select_option('guncelle'); dg('1 kaydı güncelle').click(); haber('1 kayıt güncellendi')
        # Mesaj: hazırlama, WhatsApp'ta açma, gönderildi işareti
        sekme('Mesaj Hazırlama'); dg('2 mesajı hazırla').click(); expect(p.locator('.ana')).to_contain_text('2 mesaj hazırlandı'); self.cek(p, 'p-hazirla')
        sekme('Mesaj Listesi'); self.cek(p, 'p-mesajlar'); dg('Gönderilmeyenleri sırayla gönder', exact=False).click(); self.cek(p, 'p-wa')
        for _ in range(2):
            with p.expect_popup() as y: dg("WhatsApp'ta aç").click()
            y.value.close(); dg('Mesajı gönderdim').click()
        expect(pen).to_have_count(0); self.assertEqual({a['durum'] for a in self.oku(d)['A']}, {'Mesaj Gönderildi'}); u = sorted(unquote(x) for x in p.disari); self.assertTrue(u[0].startswith('https://wa.me/905550000040?text=')); self.assertIn(SAYFA + '/form#' + A['A-1']['tk'], u[0])
        # Aile formu göndermiş olsun; ekran kendiliğinden yenilenir
        self.gonder(A['A-1'], fert(yil=1985, **{'not': 'Koyu renk'}), dil='ar');
        sekme('Hatırlatma'); self.cek(p, 'p-hatirlat'); sekme('Manuel Giriş'); p.select_option('#elleAile', label='A-2 · Ren Tanaka'); dg('Formu doldur').click(); k = pen.locator('.af'); ileri = lambda: k.locator("button").last.click()
        p.locator('.af').get_by_role('button').last.wait_for(); self.cek(p, 'p-elle-0'); 
        if not k.locator('select[id*=sayi]').count(): ileri()
        k.locator('select[id*=sayi]').select_option('1'); ileri(); self.doldur(p, None, bilinmez=True); self.cek(p, 'p-elle-1'); ileri(); p.locator('.af input[type=checkbox]').last.check(); ileri(); expect(k).to_contain_text('BDN-'); self.cek(p, 'p-elle-2')
        x = self.tek(d, A['A-2']['id']); self.assertEqual((x['durum'], x['elle']), ('Kontrol Gerekli', True)); dg('Kapat', pen).first.click()
        # Ayrıntı: kontrol, çeviri, düzeltme
        sekme('Aileler'); p.get_by_role('button', name='Ren Tanaka').click(); self.cek(p, 'p-detay'); dg('Kontrol ettim', pen, exact=False).click(); expect(pen).to_contain_text('Form Dolduruldu')
        dg('Ölçüleri düzelt', pen, exact=False).click(); ileri(); p.locator('.af select[id*=ayak]').select_option('SHOE_39'); ileri(); p.locator('.af textarea, .af input[id*=neden]').last.fill('Telefonla soruldu'); ileri(); expect(k).to_contain_text('BDN-'); self.assertEqual(self.tek(d, A['A-2']['id'])['uyeler'][0]['ayak'], 'SHOE_39'); dg('Kapat', pen).first.click()
        p.get_by_role('button', name='Aoi Sato').click(); dg('Türkçe çevirisini yaz', pen).click(); pen.locator('textarea').fill('Koyu renk istiyor'); dg('Çeviriyi kaydet').click(); expect(pen).to_contain_text('Türkçesi: Koyu renk istiyor')
        dg('Formu aile gibi aç', pen, exact=False).click(); expect(pen.locator('.af')).to_be_visible(); dg('Kapat', pen).first.click()
        for ad in ('Form Takip Özeti', 'Gelen Formlar', 'Beden Toplam Listesi', 'Form Yanıt Süreleri', 'Durum Yönetimi', 'Durum Geçmişi', 'Form Güncelleme', 'Ayarlar'): sekme(ad); self.cek(p, 'p-s-' + ad.replace(' ', '')[:12])
        # Rapor: önizleme, PDF, indirme
        sekme('Raporlar'); dg('Önizle').first.click(); expect(pen.locator('.pf')).to_have_count(1); self.cek(p, 'p-pdf-on'); dg('Kapat', pen).last.click(); dg('PDF hazırla').first.click(); haber('için PDF hazırlandı'); self.cek(p, 'p-raporlar')
        with p.expect_download() as i: dg('İndir').first.click()
        self.assertRegex(i.value.suggested_filename, r'^GiyimRaporu_.*\.pdf$'); self.assertEqual(Path(i.value.path()).read_bytes()[:5], b'%PDF-')
        dg('Excel').first.click(); haber('Excel hazırlanıyor')
        # Teslim günü
        sekme('Durum Yönetimi'); p.select_option('#dyYeni', 'Hazırlandı'); dg('Durumu uygula').click(); haber('durumu "Hazırlandı" oldu'); sekme('Teslim Günü'); kart = p.locator('.tn', has_text='Çınar').first; kart.locator('input[type=date]').fill((today() + timedelta(days=3)).isoformat())
        for i_, v in ((0, '10:00'), (1, '16:00')): kart.locator('input[type=time]').nth(i_).fill(v)
        dg('1 mesajı hazırla', kart).click(); haber('için 1 mesaj hazırlandı'); expect(dg('SMS', kart)).to_be_enabled(); self.cek(p, 'p-teslim')
        # Kuyruk ve kapatma
        menu('İş kuyruğu'); self.cek(p, 'p-kuyruk')
        with p.expect_download() as i: p.locator('tr', has_text='Excel raporu').get_by_role('button', name='İndir').first.click()
        self.assertTrue(i.value.suggested_filename.endswith('.xlsx'))
        menu('Dağıtımlar'); self.cek(p, 'p-liste'); dg('Dağıtımı aç').first.click(); dg('Dağıtımı kapat').click(); dg('Dağıtımı kapat', pen).click(); dg('Yeniden aç').wait_for(); expect(p.get_by_role('tab', name='Ayarlar')).to_have_count(0); self.cek(p, 'p-kapali'); dg('Yeniden aç').click(); expect(p.get_by_role('tab', name='Ayarlar')).to_be_visible()

    def test_yonetici_ve_salt_okunur(self):
        d1 = self.dagitim(); self.dagitim(birim=self.t2, kim=self.per2); p = self.sayfa(self.yon); p.goto(SAYFA); p.get_by_role('button', name='Yeni dağıtım').wait_for(); self.assertIn('Ege Bölge Temsilciliği', p.inner_text('#kok')); self.assertIn('Yönetici', p.inner_text('#kisi'))
        p.locator('#menu-ic').get_by_role('link', name='Tanımlar').click(); p.select_option('#tnBirim', self.t2); expect(p.get_by_role('button', name='Yeni teslimat noktası')).to_be_visible(); self.cek(p, 'y-tanim')
        self.aile(d1)
        class Yetki:
            def __init__(self, a): pass
            def uygulamalar(self): return {'clothing-size-request': {'x': 1}}
        with mock.patch.dict(self.app.extensions, {'aidexa_yetki_v1': Yetki}):
            q = self.sayfa(self.per, 390, 844); q.goto(SAYFA); q.get_by_role('button', name='Dağıtımı aç').first.click(); q.get_by_role('tab', name='Aileler').click(); expect(q.get_by_role('button', name='Excel yükle')).to_have_count(0); self.assertIn('Salt okunur', q.inner_text('#kisi')); self.cek(q, 'salt-tel')
            self.assertLessEqual(q.evaluate('document.documentElement.scrollWidth'), 391)
