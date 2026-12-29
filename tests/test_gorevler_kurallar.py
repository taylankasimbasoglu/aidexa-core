"""EXA-109 / GRV-K01…K03: Görevler iş kuralları (veri tabanı gerekmez) ve paket sınırı (A-267)."""
import ast, unittest
from datetime import date, datetime, timedelta
from pathlib import Path
from aidexa_people.domain import TZ, Conflict, Invalid
from aidexa_people.gorevler import aidexa, kurallar as K

A = dict(ekip_amir=True, kabul=True, kritik_onay=True, tam_onay=True, son_tarih='hepsi')
BUGUN = date(2026, 12, 28); K64 = 'a' * 64
G = dict(assignee='b', atayan='a', creator='a', status='new', kabul='', amir_onay='', arsiv=False, bagli=False, amirim=False, onayim=False, rol=None, duzenle=False, onaylayan=False)


def yap(ben, ayar=A, **g): return K.yapabilir(ben, {**G, **g}, ayar)


class Kurallar(unittest.TestCase):
    def test_atama(self):
        s = lambda ayar=A, onc='normal', amir=True, b1='x', b2='y', v='a': K.atama(ayar, v, b1, 'b', b2, onc, amir)
        self.assertEqual((s()[0]['kabul'], s()[0]['amir_onay'], s()[0]['disaridan']), ('bekliyor', '', True))
        self.assertEqual(s(b2='x')[0]['kabul'], ''); self.assertEqual(s(v='b')[0]['disaridan'], False)
        self.assertEqual(s(b1=None, b2=None)[0]['kabul'], 'bekliyor')
        self.assertEqual(s(onc='critical')[0]['amir_onay'], 'bekliyor')
        r, notu = s(onc='critical', amir=False); self.assertEqual(r['amir_onay'], ''); self.assertIn('ekip amiri ve birim yöneticisi tanımlı değil', notu)
        r = s({**A, 'kabul': False}, 'critical')[0]; self.assertEqual((r['kabul'], r['amir_onay']), ('', 'bekliyor'))
        self.assertEqual(s({**A, 'kritik_onay': False}, 'critical')[0]['amir_onay'], '')

    def test_devir_tablosu(self):
        """Devir kuralları tek tabloda. a1, a2: 1. birim; b1, b2, b3: 2. birim; c1: 3. birim. M amiri b1 ve b2'nin, N amiri c1'in; b3'ün ve 1. birimin amiri yok."""
        birim = {'a1': 1, 'a2': 1, 'b1': 2, 'b2': 2, 'b3': 2, 'b4': 2, 'c1': 3, 'M': 2}; amir = {'b1': ['M'], 'b2': ['M'], 'b4': ['P'], 'c1': ['N']}
        x = lambda veren, sorumlu, kabul='', onay='', dis=None: dict(veren=veren, sorumlu=sorumlu, kabul=kabul, amir_onay=onay, disaridan=(veren is None or birim[veren] != birim[sorumlu]) if dis is None else dis)
        def dene(zincir, ben, yeni, onc='critical', ayar=A): return K.devir(ayar, onc, zincir, ben, yeni, birim, {k: amir.get(k, []) for k in (zincir[-1]['sorumlu'], yeni)})
        AB, AC = x('a1', 'b1', 'kabul', 'onay'), x('a1', 'c1', 'kabul', 'onay'); bek = x('a1', 'b1', 'bekliyor', 'bekliyor'); oz = x('a1', 'a1')
        # (zincir, devreden, yeni sorumlu, öncelik) → (veren, kabul, amir onayı, dışarıdan, kalan zincir)
        for ad, (z, ben, yeni, onc), beklenen in (
                ('birim içinde serbest', ([x('a1', 'a1')], 'a1', 'a2', 'critical'), ('a1', '', '', False, 1)),
                ('başka birime', ([oz], 'a1', 'b1', 'critical'), ('a1', 'bekliyor', 'bekliyor', True, 1)), ('başka birime, amir yok', ([oz], 'a1', 'b3', 'critical'), ('a1', 'bekliyor', '', True, 1)), ('başka birime, Normal', ([oz], 'a1', 'b1', 'normal'), ('a1', 'bekliyor', '', True, 1)),
                ('sorumlu birimi içinde devreder, bekliyor', ([bek], 'b1', 'b2', 'critical'), ('a1', 'bekliyor', 'bekliyor', True, 1)), ('… onaylı, amir ortak', ([AB], 'b1', 'b2', 'critical'), ('a1', '', 'onay', True, 1)), ('… onaylı, amir başka', ([AB], 'b1', 'b4', 'critical'), ('a1', '', 'bekliyor', True, 1)),
                ('… Normal, onay yok', ([x('a1', 'b1', 'kabul')], 'b1', 'b2', 'normal'), ('a1', '', '', True, 1)), ('amir üstlenir', ([bek], 'M', 'M', 'critical'), ('a1', 'kabul', '', True, 1)),
                ('veren kendi birimine çevirir', ([bek], 'a1', 'a2', 'critical'), ('a1', '', '', False, 1)), ('… onaylıyken', ([AB], 'a1', 'a2', 'critical'), ('a1', '', '', False, 1)), ('veren kendine alır', ([bek], 'a1', 'a1', 'critical'), ('a1', '', '', False, 0)), ('veren başka birime çevirir', ([AB], 'a1', 'c1', 'critical'), ('a1', 'bekliyor', 'bekliyor', True, 1)),
                ('sorumlu başka birime verir', ([AB], 'b1', 'c1', 'critical'), ('b1', 'bekliyor', 'bekliyor', True, 1)), ('… hemen geri alır', ([AB, x('b1', 'c1', 'bekliyor')], 'b1', 'b1', 'critical'), ('a1', 'kabul', 'onay', True, 0)), ('… onay beklerken geri alır', ([bek, x('b1', 'c1', 'bekliyor')], 'b1', 'b1', 'critical'), ('a1', 'bekliyor', 'bekliyor', True, 0)),
                ('başka birimin onayı taşınmaz', ([x('a1', 'b1', 'kabul', 'bekliyor'), AC], 'a1', 'b1', 'critical'), ('a1', 'kabul', 'bekliyor', True, 0)), ('ortak amirin onayı taşınır', ([x('a1', 'b1', 'kabul', 'bekliyor'), x('a1', 'b2', 'kabul', 'onay')], 'b2', 'b1', 'critical'), ('a1', 'kabul', 'onay', True, 0)), ('başka verenin onayı taşınmaz', ([x('a1', 'b1', 'kabul', 'bekliyor'), x('c1', 'b2', 'kabul', 'onay')], 'b2', 'b1', 'critical'), ('a1', 'kabul', 'bekliyor', True, 0)),
                ('A→B→C→B', ([AB, x('b1', 'c1', 'kabul')], 'c1', 'b1', 'normal'), ('a1', 'kabul', 'onay', True, 0)), ('A→B→C→D→B', ([x('a1', 'b1', 'kabul'), x('b1', 'c1', 'kabul'), x('c1', 'a2', 'kabul')], 'a2', 'b1', 'normal'), ('a1', 'kabul', '', True, 0)), ('A→B→C→D→C', ([AB, x('b1', 'c1', 'kabul'), x('c1', 'a2')], 'a2', 'c1', 'normal'), ('b1', 'kabul', '', True, 1)),
                ('Kritik yapılmış görev geri döner', ([x('a1', 'b1', 'kabul'), x('b1', 'c1', 'bekliyor')], 'c1', 'b1', 'critical'), ('a1', 'kabul', 'bekliyor', True, 0)), ('ilk verene döner', ([AB, x('b1', 'c1', 'kabul')], 'c1', 'a1', 'critical'), ('a1', '', '', False, 0)), ('amir vermişti, ona döner', ([AB, x('M', 'c1', 'bekliyor')], 'c1', 'M', 'critical'), ('a1', '', '', True, 1)),
                ('veren kaydı yok, birim içi', ([x(None, 'b1', 'kabul', '', True)], 'b1', 'b2', 'normal'), ('b1', '', '', False, 1)), ('veren kaydı yok, amir üstlenir', ([x(None, 'b1', 'kabul', '', True)], 'M', 'M', 'normal'), (None, '', '', True, 1)), ('birim içi görevi üçüncü kişi başka birime çevirir', ([x('a1', 'a2')], 'c1', 'b1', 'normal'), ('c1', 'bekliyor', '', True, 1))):
            with self.subTest(ad): d, kalan, _ = dene(z, ben, yeni, onc); self.assertEqual((d['atayan'], d['kabul'], d['amir_onay'], d['disaridan'], len(kalan)), beklenen)
        with self.assertRaises(Conflict): dene([bek], 'b1', 'b3')
        self.assertIn('tanımlı değil', dene([oz], 'a1', 'b3')[2]); self.assertEqual(dene([AB], 'b1', 'b4', ayar={**A, 'kritik_onay': False})[0]['amir_onay'], '')

    def test_devir_degismezleri(self):
        """Dört adıma kadar bütün devir sıraları: kimse başkasının verdiği işte kendi vereni olmaz; dışarıdan gelen Kritik iş amiri olan kişide onaysız kalmaz; aynı birim içi iş onay beklemez."""
        birim = {'a': 1, 'a2': 1, 'b': 2, 'b2': 2, 'c': 3}; amir = {'a2': ['a'], 'b': ['b2'], 'c': ['a'], 'a': [], 'b2': []}; n = 0
        def gez(z, derin):
            nonlocal n
            for yeni in birim:
                for ben in {z[-1]['sorumlu'], z[-1]['veren'], 'b2'}:
                    if yeni == z[-1]['sorumlu']: continue
                    try: d, kalan, _ = K.devir(A, 'critical', z, ben, yeni, birim, {k: amir[k] for k in (yeni, z[-1]['sorumlu'])})
                    except Conflict: continue
                    n += 1; y = {'veren': d['atayan'], 'sorumlu': yeni, **{k: d[k] for k in ('kabul', 'amir_onay', 'disaridan')}}; self.assertTrue(d['atayan'] != yeni or yeni == 'a', (z, ben, yeni, d))
                    self.assertEqual(d['disaridan'], birim[d['atayan']] != birim[yeni], (z, ben, yeni, d)); self.assertTrue(d['amir_onay'] == 'bekliyor' if d['disaridan'] and amir[yeni] else d['amir_onay'] == '', (z, ben, yeni, d))
                    self.assertTrue(d['disaridan'] or d['kabul'] == ''); self.assertEqual(len({x['sorumlu'] for x in kalan} | {yeni}), len(kalan) + 1)
                    if derin: gez([*kalan, y], derin - 1)
        gez([{'veren': 'a', 'sorumlu': 'a', 'kabul': '', 'amir_onay': '', 'disaridan': False}], 3); self.assertGreater(n, 1000)

    def test_tamamlama_onayi(self):
        self.assertTrue(K.onay_gerekir(A, 'b', 'a', 'b', ['a'])); self.assertFalse(K.onay_gerekir(A, 'a', 'a', 'b', ['a'])); self.assertFalse(K.onay_gerekir(A, 'a', 'a', 'a', ['a']))
        self.assertFalse(K.onay_gerekir({**A, 'tam_onay': False}, 'b', 'a', 'b', ['a'])); self.assertFalse(K.onay_gerekir(A, 'b', None, 'b', []))

    def test_son_tarih(self):
        d = dict(baslik='İş', kime=None); y = lambda ayar, **k: K.yeni({**d, **k}, {'m': 'M'}, BUGUN, ayar)
        with self.assertRaises(Invalid): y(A)
        v = y(A, hizli=True); self.assertEqual((v[0]['son'], v[-1]), (BUGUN, K.SON_TARIH_BUGUN))
        b = {**A, 'son_tarih': 'baskasi'}; self.assertIsNone(y(b)[0]['son'])
        with self.assertRaises(Invalid): y(b, kime=K64)
        self.assertIsNone(y({**A, 'son_tarih': 'istege'}, kime=K64)[0]['son'])

    def test_alan_denetimi(self):
        d = dict(baslik='İş', kime=None, son='2026-12-30')
        for k in (dict(son='2026-12-27'), dict(baslangic='2026-12-31'), dict(bitis='10:00'), dict(saat='10:00', bitis='10:00'), dict(saat='25:00'), dict(modul='yok'), dict(oncelik='high'), dict(gorunurluk='herkes'),
                  dict(baslik=' '), dict(baslik='x' * 161), dict(kime='a'), dict(etiketler=['x'] * 21), dict(asamalar=[{'ad': ''}]), dict(izleyenler=['z']), dict(durum='done'), dict(aciklama='a\x00')):
            with self.subTest(k), self.assertRaises(Invalid): K.yeni({**d, **k}, {'m': 'M'}, BUGUN, A)
        v = K.yeni({**d, 'etiketler': ['Aylık', 'aylık'], 'modul': 'm', 'saat': '09:00', 'bitis': '10:00', 'aciklama': 'a\r\nb'}, {'m': 'M'}, BUGUN, A)[0]
        self.assertEqual((v['etiketler'], v['aciklama']), (['Aylık'], 'a\nb'))

    def test_bicimli_not(self):
        """Not HTML değildir: yalnız izinli düğümler geçer, betik ve tehlikeli bağlantı geri çevrilir."""
        agac = ['Bir ', {'e': 'b', 'c': ['kalın']}, {'e': 'p', 'c': [{'e': 'a', 'h': 'https://ornek.test/a?b=1', 'c': ['bağ']}]}, {'e': 'ul', 'c': [{'e': 'li', 'c': ['x']}, {'e': 'li', 'c': ['<script>']}]}, {'e': 'br'}]
        self.assertEqual(K.notlar(agac), (agac, 'Bir kalın\nbağ\nx\n<script>')); self.assertEqual(K.notlar(None), (None, '')); self.assertEqual(K.notlar([{'e': 'p', 'c': [{'e': 'br'}]}]), (None, ''))
        derin = ['x']
        for _ in range(20): derin = [{'e': 'b', 'c': derin}]
        for k in ('metin', [1], [{'e': 'script', 'c': ['x']}], [{'e': 'img'}], [{'e': 'b', 'c': ['x'], 'onclick': 'x'}], [{'e': 'b', 'c': ['x'], 'h': 'https://a.test'}], [{'e': 'a', 'c': ['x']}], [{'e': 'br', 'c': []}], [{'e': ['b']}], ['a\x00'], ['x' * 1001], ['x'] * 501, derin,
                  *([{'e': 'a', 'h': h, 'c': ['x']}] for h in ('javascript:alert(1)', 'data:text/html,x', '//ornek.test', 'https://a.test/"onclick="x', 'https://a b', 5))):
            with self.subTest(k), self.assertRaises(Invalid): K.notlar(k)
        d = K.alanlar({'notlar': agac}, {}); self.assertEqual(d['aciklama'], 'Bir kalın\nbağ\nx\n<script>'); self.assertIsNone(K.alanlar({'aciklama': 'düz'}, {})['notlar'])

    def test_toplu_ve_tercih(self):
        i = '11111111-1111-4111-8111-111111111111'; self.assertEqual(K.toplu({'islem': 'durum', 'durum': 'done', 'kayitlar': [{'id': i, 'version': 2}]})[1], {'durum': 'done'})
        for d in ({'islem': 'onayla', 'kayitlar': [{'id': i, 'version': 1}]}, {'islem': 'cop', 'kayitlar': []}, {'islem': 'cop', 'kayitlar': [{'id': i, 'version': 1}] * 2}, {'islem': 'cop', 'durum': 'done', 'kayitlar': [{'id': i, 'version': 1}]}, {'islem': 'duzenle', 'alanlar': {'baslik': 'x'}, 'kayitlar': [{'id': i, 'version': 1}]}):
            with self.subTest(d), self.assertRaises(Invalid): K.toplu(d)
        d = {'gorunum': 'pano', 'grupla': 'ozel', 'ayir': {'hepsi': True}, 'sekme': {'hepsi': ''}, 'kapaliGrup': ['d:new'], 'menu': {'m-birim': False}, 'sabitListe': [dict(k='f:acil', ad='Acil İşler', fil='acil', tur='', birim='', modul='', gorunum='liste')]}; self.assertEqual(K.tercih(d), d)
        for d in ({}, {'baska': 1}, {'gorunum': 'x'}, {'son': ['x']}, {'menu': {'a': 'b'}}, {'sabitListe': [{'k': 'x'}]}, {'kapaliGrup': ['x'] * 101}, {'kapaliGrup': ['ş' * 160] * 100}):
            with self.subTest(d), self.assertRaises(Invalid): K.tercih(d)

    def test_yineleme(self):
        s = lambda kural, son, now='2026-01-01', gun=None: K.sonraki(kural, date.fromisoformat(son), date.fromisoformat(now), gun or int(son[8:])).isoformat()
        for kural, son, beklenen in (('gun', '2026-12-31', '2027-01-01'), ('hafta', '2026-12-28', '2027-01-04'), ('haftaici', '2026-12-31', '2027-01-01'), ('haftaici', '2027-01-01', '2027-01-04'), ('haftaici', '2027-01-02', '2027-01-04'), ('haftaici', '2027-01-03', '2027-01-04'),
                                     ('ay', '2027-01-31', '2027-02-28'), ('ay', '2026-12-15', '2027-01-15'), ('yil', '2028-02-29', '2029-02-28'), ('ozel:2:hafta', '2026-12-28', '2027-01-11'), ('ozel:3:ay', '2026-11-30', '2027-02-28'), ('ozel:10:gun', '2026-12-28', '2027-01-07'), ('ozel:2:yil', '2026-12-28', '2028-12-28')):
            with self.subTest(kural, son=son): self.assertEqual(s(kural, son), beklenen)
        self.assertEqual(s('ay', '2027-02-28', gun=31), '2027-03-31')  # kısa aydan sonra asıl güne döner
        self.assertEqual(s('hafta', '2026-12-01', '2026-12-28'), '2026-12-29'); self.assertEqual(s('gun', '2026-12-20', '2026-12-28'), '2026-12-28')  # geçen günler atlanır
        for y in ('', 'gun', 'ozel:99:ay'): self.assertEqual(K.alanlar({'yineleme': y}, {}), {'yineleme': y})
        for y in (None, 'saat', 'ozel', 'ozel:0:gun', 'ozel:100:gun', 'ozel:١:gun', 'ozel:2:saat', 'gun\n', ['gun']):
            with self.subTest(y), self.assertRaises(Invalid): K.alanlar({'yineleme': y}, {})

    def test_hatirlatici_renk_ve_takvim_tercihi(self):
        simdi = datetime(2026, 12, 28, 9, 0, tzinfo=TZ); self.assertIsNone(K.hatirlatici(None, simdi)); self.assertEqual(K.hatirlatici('2026-12-28T09:01', simdi).utcoffset(), timedelta(hours=3))
        for v in ('2026-12-28T09:00', '2025-01-01T10:00', '2026-12-28', '2026-13-01T10:00', 5, ''):
            with self.subTest(v), self.assertRaises(Invalid): K.hatirlatici(v, simdi)
        self.assertEqual(K.alanlar({'renk': '#bae6fd'}, {}), {'renk': '#bae6fd'})
        for v in ('red', '#000000', None):
            with self.subTest(v), self.assertRaises(Invalid): K.alanlar({'renk': v}, {})
        d = {'gorunum': 'cizelge', 'panelKart': ['stat', 'trend'], 'panelSira': list(K.PANEL), 'panelSekme': 'a/b', 'panelKapali': ['x']}; self.assertEqual(K.tercih(d), d)
        for d in ({'panelKart': ['baska']}, {'panelSira': 'stat'}, {'panelKart': ['stat'] * 14}, {'gorunum': 'gantt'}):
            with self.subTest(d), self.assertRaises(Invalid): K.tercih(d)
        d = {'takvim': 'cokhafta', 'takvimRenk': 'durum', 'altKapali': True, 'matSekme': 'a/b', 'ekipSekme': 'x', 'matSira': {'0': 'azalan'}}; self.assertEqual(K.tercih(d), d)
        for d in ({'takvim': 'x'}, {'takvimRenk': 'x'}, {'altKapali': 1}, {'matSira': {'0': 'x'}}):
            with self.subTest(d), self.assertRaises(Invalid): K.tercih(d)

    def test_hedef(self):
        self.assertEqual(K.hedef({'ad': ' Arşivi tamamla ', 'bitis': '2027-01-31', 'kim': None}), ('Arşivi tamamla', date(2027, 1, 31), None))
        for v in ({'ad': ' ', 'bitis': '2027-01-31', 'kim': None}, {'ad': 'a', 'bitis': None, 'kim': None}, {'ad': 'a', 'bitis': '31.01.2027', 'kim': None}, {'ad': 'a', 'bitis': '2027-01-31', 'kim': 'aoi'}, {'ad': 'a', 'bitis': '2027-01-31'}, {'ad': 'a' * 161, 'bitis': '2027-01-31', 'kim': None}):
            with self.subTest(v), self.assertRaises(Invalid): K.hedef(v)
        b = date(2026, 12, 28); u = b + timedelta(days=3); d = lambda *a: K.hedef_durum(a[0], b, *a[1:])
        self.assertEqual([d(u, 0, 0, False), d(u, 2, 1, True), d(b, 2, 1, False), d(b - timedelta(days=1), 2, 1, True), d(b - timedelta(days=1), 2, 2, False), d(b - timedelta(days=1), 0, 0, False)], ['yolunda', 'risk', 'yolunda', 'gecti', 'tamam', 'gecti'])

    def test_etkinlik(self):
        d = {'version': None, 'baslik': ' Saha toplantısı ', 'gun': '2027-01-05', 'saat': '09:00', 'bitis': '10:30', 'yer': 'Toplantı salonu', 'aciklama': 'Gündem:\nplan', 'davetliler': ['a' * 64, 'a' * 64]}
        self.assertEqual(K.etkinlik(d), ({'baslik': 'Saha toplantısı', 'gun': date(2027, 1, 5), 'saat': '09:00', 'bitis': '10:30', 'yer': 'Toplantı salonu', 'aciklama': 'Gündem:\nplan'}, ['a' * 64])); K.etkinlik({**d, 'saat': None, 'bitis': None})
        for k in ({'baslik': ' '}, {'gun': None}, {'bitis': None}, {'saat': None}, {'bitis': '09:00'}, {'saat': '25:00'}, {'yer': 'a' * 161}, {'aciklama': 'a' * 501}, {'davetliler': ['aoi']}, {'davetliler': ['a' * 64] * 51}, {'baska': 1}):
            with self.subTest(k), self.assertRaises(Invalid): K.etkinlik({**d, **k})
        self.assertEqual(K.bos_saatler([('08:30', '10:00'), ('12:00', '17:59')]), ['10:00', '11:00']); self.assertEqual(len(K.bos_saatler([])), 10)

    def test_odak_ve_aliskanlik(self):
        self.assertEqual(K.odak({'dk': 25, 'gorev': None}), (25, None)); b = date(2026, 12, 28); g = lambda n: b - timedelta(days=n)
        for v in ({'dk': 20, 'gorev': None}, {'dk': True, 'gorev': None}, {'dk': '25', 'gorev': None}, {'dk': 25}, {'dk': 25, 'gorev': 'x'}):
            with self.subTest(v), self.assertRaises(Invalid): K.odak(v)
        self.assertEqual(K.aliskanlik_gunu({'gun': '2026-12-22', 'yapildi': True}, b), (g(6), True))
        for v in ('2026-12-21', '2026-12-29'):
            with self.subTest(v), self.assertRaises(Invalid): K.aliskanlik_gunu({'gun': v, 'yapildi': True}, b)
        self.assertEqual([K.seri(x, b) for x in (set(), {g(1)}, {g(0), g(1), g(3)})], [0, 0, 2])

    def test_yetkiler(self):
        self.assertEqual(yap('z'), set()); self.assertNotIn('durum', yap('z', rol='salt'))
        self.assertLessEqual({'duzenle', 'ata', 'durum', 'cop'}, yap('a')); self.assertNotIn('cop', yap('b')); self.assertIn('duzenle', yap('b'))
        w = yap('b', kabul='bekliyor'); self.assertLessEqual({'kabul', 'kabul_ret'}, w); self.assertFalse({'durum', 'asama'} & w); self.assertNotIn('kabul', yap('a', kabul='bekliyor'))
        self.assertIn('amir_onay', yap('m', amirim=True, onayim=True, amir_onay='bekliyor')); self.assertEqual(yap('m', onayim=True, amir_onay='bekliyor'), {'amir_onay', 'amir_ret'}); self.assertNotIn('amir_onay', yap('b', amir_onay='bekliyor'))
        self.assertIn('onayla', yap('a', status='review', onaylayan=True)); self.assertNotIn('onayla', yap('b', status='review'))
        self.assertIn('duzenle', yap('u', rol='icerik')); self.assertNotIn('duzenle', yap('u', rol='ozel')); self.assertIn('duzenle', yap('u', rol='ozel', duzenle=True))
        self.assertEqual(yap('b', rol='salt'), {'durum', 'asama'})  # salt okunur üye kendisine verilen görevi yalnız ilerletir
        self.assertEqual(yap('b', bagli=True), {'durum', 'arsiv'}); self.assertEqual(yap('a', bagli=True), {'cop'})
        self.assertEqual(yap('a', status='cancelled'), {'geri_al'}); self.assertEqual(yap('a', status='cancelled', bagli=True), set()); self.assertEqual(yap('a', arsiv=True), {'arsivden'})

    def test_ekip(self):
        K.ekip_denetle(A, 'a', 'b', {'a': 'sahip', 'b': 'salt'})
        for u in (None, {'a': 'icerik', 'b': 'salt'}, {'a': 'sahip'}):
            with self.assertRaises(Invalid): K.ekip_denetle(A, 'a', 'b', u)
        K.ekip_denetle({**A, 'ekip_amir': False}, 'a', 'b', {'b': 'salt'})


class PaketSiniri(unittest.TestCase):
    def test_disari_yalniz_iki_dosya_baglanir(self):
        for p in Path(K.__file__).parent.glob('*.py'):
            disari = [n for n in ast.walk(ast.parse(p.read_text('utf-8'))) if isinstance(n, ast.ImportFrom) and n.level > 1 or isinstance(n, (ast.Import, ast.ImportFrom)) and 'aidexa' in ast.dump(n).replace("module='aidexa'", '')]
            if p.name not in ('temel.py', 'aidexa.py'): self.assertEqual(disari, [], p.name)
            if p.name != 'veri.py': self.assertNotIn('aidexa_people.', p.read_text('utf-8'), p.name)  # SQL yalnız veri.py'de

    def test_varsayilan_kapali(self): self.assertFalse(aidexa.acik({})); self.assertTrue(aidexa.acik({'AIDEXA_GOREVLER_YENI': '1'}))


if __name__ == '__main__': unittest.main()
