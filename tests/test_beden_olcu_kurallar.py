"""EXA-118: Beden Ölçü kuralları, ekran dosyaları, açma ayarı ve adresler (veritabanı gerekmez)."""
import io, json, re, unittest, zipfile
from datetime import timedelta
from pathlib import Path
from xml.etree import ElementTree
from aidexa_people.beden_olcu import aidexa, excel, kurallar as K, pdf, rapor, sayfa
from aidexa_people.domain import Invalid, today
from test_short_paths import probe

KOK = Path(__file__).resolve().parents[1]; ADRES = '/giyim-yardimi/beden-olcu'
UYE = {'ad': 'Aoi Sato', 'cins': 'FEMALE', 'yil': '1985', 'ust': 'M', 'alt': 'SIZE_38', 'ayak': 'SHOE_38', 'ic': '', 'montFarkli': False, 'mont': '', 'bakim': 'SPECIAL_CARE_NONE', 'bezKul': '', 'hBez': '', 'bBez': '', 'ozel': [], 'not': ''}


class Kurallar(unittest.TestCase):
    def test_telefon(self):
        for v in ('5550000042', '0555 000 00 42', '+90 555 000 00 42', '0090-555-000-00-42', '0555 000 00 42 / 0555 000 00 43'): self.assertEqual(K.telefon(v), '0555 000 00 42', v)
        for v in ('', '0246 000 00 00', '555 000', None): self.assertRaises(Invalid, K.telefon, v)

    def test_durum_uygunlugu(self):
        bos, dolu = {'durum': 'Beklemede', 'kisi': 0}, {'durum': 'Form Alındı', 'kisi': 2}
        self.assertTrue(K.durum_uygun(dolu, 'Hazırlandı')); self.assertFalse(K.durum_uygun(bos, 'Hazırlandı')); self.assertTrue(K.durum_uygun(bos, 'Mesaj Gönderildi')); self.assertFalse(K.durum_uygun({**dolu, 'durum': 'İptal'}, 'Hazırlandı'))

    def test_kisi_dogrulama(self):
        b = {k: {x['k'] for x in l} for k, l in K.beden_varsayilan().items()}; self.assertEqual(K.uye(UYE, False, b)['ust'], 'M')
        for degisen in ({'ust': 'AGE_5'}, {'yil': '1850'}, {'yil': str(today().year + 1)}, {'cins': 'X'}, {'ozel': ['YOK']}, {'fazla': 1}): self.assertRaises(Invalid, K.uye, {**UYE, **degisen}, False, b)
        self.assertRaises(Invalid, K.uye, UYE, True, b)  # iç giyim soruluyorsa zorunlu
        self.assertEqual([K.grup(y, c) for y, c in ((2, 'MALE'), (12, 'MALE'), (17, 'MALE'), (18, 'FEMALE'), (60, 'MALE'))], ['Bebek', 'Çocuk', 'Genç', 'Yetişkin kadın', 'Yaşlı erkek'])

    def test_metin_ve_teslim_gunu(self):
        self.assertRaises(Invalid, K.mesaj_metni, 'mesaj', 'Bağlantısız metin'); self.assertRaisesRegex(Invalid, 'Nedenini', K.neden, ' ', 1); g = (today() + timedelta(days=2)).isoformat()
        self.assertEqual(K.teslim(g, '10:00', '16:00')['bas'], '10:00')
        for x in ((g, '16:00', '10:00'), ((today() - timedelta(days=1)).isoformat(), '10:00', '16:00'), (g, '', '16:00')): self.assertRaises(Invalid, K.teslim, *x)

    def test_harita_baglantisi(self):
        n = lambda h: K.nokta({'tr': 'Lale', 'ar': '', 'fa': '', 'so': '', 'il': '', 'ilce': '', 'adres': '', 'harita': h, 'sira': '1'})
        for h in ('', 'https://maps.app.goo.gl/x', 'https://www.google.com/maps/place/x', 'https://google.com.tr/maps?q=1', 'https://maps.google.de/?q=1'): self.assertEqual(n(h)['harita'], h)
        for h in ('https://google.ornek.com/maps', 'https://maps.google.ornek.com/', 'http://www.google.com/maps', 'https://ornek.com/https://www.google.com/maps'): self.assertRaises(Invalid, n, h)

    def test_excel_formulu_metin_kalir(self):
        with zipfile.ZipFile(io.BytesIO(excel.xlsx([('Sayfa', ['Ad', 'Adet'], [['=1+1', 3], ['<b>&\x01', 4]])]))) as z: x = z.read('xl/worksheets/sheet1.xml').decode()
        self.assertNotIn('<f>', x); self.assertEqual([c.findtext('.//{*}t') or c.findtext('{*}v') for c in ElementTree.fromstring(x).iterfind('.//{*}c')], ['Ad', 'Adet', '=1+1', '3', '<b>&', '4'])

    def test_aile_sablonu(self):
        """Şablonda metin biçimi vardır (baştaki sıfır silinmez); aile satırı yalnız ikinci sayfadaki örnektedir."""
        with zipfile.ZipFile(io.BytesIO(sayfa.icerik('aile-listesi-sablonu.xlsx'))) as z: a, b, st = (z.read('xl/' + x).decode() for x in ('worksheets/sheet1.xml', 'worksheets/sheet2.xml', 'styles.xml'))
        self.assertEqual((a.count('<row '), b.count('<row '), a.count('style="2"')), (1, 2, 7)); self.assertIn('numFmtId="49"', st); self.assertNotIn('style="2"', zipfile.ZipFile(io.BytesIO(excel.xlsx([('S', ['Ad'], [])]))).read('xl/worksheets/sheet1.xml').decode())

    def test_pdf_bez_talebi(self):
        u = lambda **x: {**UYE, 'cev': '', **x}; a = {'no': '1', 'ad': 'Aoi Sato', 'il': 'Isparta', 'ilce': 'Merkez'}; sayfa_say = lambda l: len(re.findall(rb'/Type /Page\b', pdf.rapor_pdf(l, 'Lale (1)', '01.01.2026 10:00', False, 2026)))
        l = [{**a, 'uyeler': [u(), u(hBez='L'), u(yil='2025', bBez='BABY_DIAPER_5')]}, {**a, 'no': '2', 'uyeler': [u(hBez='S'), u(yil='2025', bBez='BABY_DIAPER_4'), u(yil='2025', bBez='UNKNOWN')]}]
        s, t = rapor.bez_talepleri(l); self.assertEqual([(x['no'], k) for x, _, k in s], [('1', 'bBez'), ('2', 'bBez'), ('2', 'bBez'), ('1', 'hBez'), ('2', 'hBez')])
        self.assertEqual(t, ['Bebek bezi toplamı: 3 kişi (4 numara: 1 kişi, 5 numara: 1 kişi, Bilinmiyor: 1 kişi)', 'Hasta bezi toplamı: 2 kişi (S: 1 kişi, L: 1 kişi)'])
        self.assertEqual(rapor.bez(l[0]['uyeler'][1]), [('hBez', 'Hasta bezi: L')]); self.assertNotIn('bezi', pdf._notu(l[0]['uyeler'][1])); self.assertEqual(rapor.bez_talepleri([{**a, 'uyeler': [u()]}]), ([], []))
        tek, uzun = [{**a, 'uyeler': [u()]}], [{**a, 'uyeler': [u(hBez='M')] * 15}] * 6; self.assertEqual(sayfa_say(tek), 1); self.assertGreater(sayfa_say(uzun), sayfa_say([{**a, 'uyeler': [u()] * 15}] * 6) + 2)


class Ekran(unittest.TestCase):
    def test_dosyalar(self):
        uretilen = {'preact.js', 'sozluk.js', 'panel-sablon.js', 'form-sablon.js', 'aile-listesi-sablonu.xlsx'}
        self.assertEqual({f.name for f in sayfa.EKRAN.iterdir()}, (({*sayfa.PANEL, *sayfa.FORM} - uretilen) | {'panel.html', 'form.html', 'panel-sablon.html', 'form-sablon.html', 'ikon.json'}))
        for ad, liste in (('panel.html', sayfa.PANEL), ('form.html', sayfa.FORM)):
            h = (sayfa.EKRAN / ad).read_text('utf-8'); self.assertNotRegex(h, r'<script(?![^>]*src=)|\son\w+=|\sstyle='); self.assertLessEqual(set(re.findall(r'beden-olcu/(?:form/)?dosya/([\w.-]+)', h)), set(liste))
        for ad in {*sayfa.PANEL, *sayfa.FORM}: self.assertTrue(sayfa.icerik(ad), ad)
        self.assertNotIn('unsafe', aidexa.CSP); self.assertFalse(set(sayfa.FORM) & {'panel.js', 'panel-sablon.js', 'excel-oku.js'})

    def test_taslak_ornekleri_yok(self):
        for f in sayfa.EKRAN.glob('panel*'): self.assertNotRegex(f.read_text('utf-8'), r'ÖRN-|uydurma|Örnek Personel|Taslak ekran|Gerçek sistemde')

    def test_dort_dil_eksiksiz(self):
        for k in (json.loads((sayfa.YER / 'sozluk.json').read_text('utf-8'))['T'], json.loads((sayfa.YER / 'sozluk-ek.json').read_text('utf-8'))):
            for d in K.DILLER: self.assertEqual({a for a, v in k[d].items() if v.strip()}, set(k['tr']), d)
        for d in K.DILLER: self.assertTrue(all(len(v) <= 1500 for v in k[d].values()), d); self.assertRegex(k[d]['kv6'], '6|۶')  # panelde düzenlenebilir uzunluk; saklama süresi yazılı

    def test_beden_ve_durum_listeleri_ekranla_ayni(self):
        j = (sayfa.EKRAN / 'panel.js').read_text('utf-8'); self.assertEqual(tuple(re.findall(r"'([^']+)'", re.search(r'const DUR = \[(.*?)\]', j)[1])), K.DUR)
        self.assertEqual(set(re.findall(r"yapD?\('(\w+)'|yolla\('(\w+)'", j) and [a or b for a, b in re.findall(r"(?:yapD?|yap)\('(\w+)'|yolla\('(\w+)'", j)]) - __import__('aidexa_people.beden_olcu.hizmet', fromlist=['Hizmet']).Hizmet.ISLEMLER, set())


class Adres(unittest.TestCase):
    def test_acma_ayari(self):
        self.assertFalse(aidexa.acik({})); self.assertFalse(aidexa.acik({'AIDEXA_BEDEN_OLCU_ACIK': '0'})); yol = [ADRES, ADRES + '/form', ADRES + '/form/dosya/form.js', ADRES + '/form/dosya/panel.js', '/giyim-yardimi/beden-olculeri', '/panel/people-v1/beden-olcu']
        r = probe(yol)['r']; self.assertEqual([r[y][0] for y in yol[:4]], [404] * 4); self.assertNotEqual(r[yol[4]][1], ADRES); self.assertEqual(r[yol[5]][0], 404)
        r = probe(yol, AIDEXA_BEDEN_OLCU_ACIK='1')['r']; self.assertEqual([r[y][0] for y in yol], [302, 200, 200, 404, 301, 401], r); self.assertTrue(r[yol[4]][1].endswith(ADRES)); self.assertLessEqual({"default-src 'none'", "script-src 'self'", "style-src 'self'", "connect-src 'self'", "frame-ancestors 'none'", "base-uri 'none'"}, set(r[yol[1]][4].split('; '))); self.assertNotIn('unsafe', r[yol[1]][4])

    def test_nginx_eki(self):
        c = (KOK / 'deploy/nginx/aidexa-portal-beden-olcu.conf').read_text('utf-8'); d = re.compile(re.search(r'location ~ "(.+)" \{', c)[1])
        for y in ('', '/form', '/form/ac', '/form/gonder', *('/form/dosya/' + a for a in sayfa.FORM)): self.assertRegex(ADRES + y, d)
        for y in ('leri', '/', '/form/', '/form/dosya/../x.js', '/form/yok', '/form/dosya/a.py'): self.assertNotRegex(ADRES + y, d)
        self.assertEqual(c.split('{', 1)[1], (KOK / 'deploy/nginx/aidexa-portal-isg.conf').read_text('utf-8').split('{', 1)[1])
