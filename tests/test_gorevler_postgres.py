"""EXA-109 / GRV-K01…K20: yeni Görevler; gerçek PostgreSQL (CI, tek kullanımlık veritabanı)."""
import json, os, shutil, tempfile, unittest
from datetime import timedelta
from pathlib import Path
from unittest import mock
from uuid import UUID, uuid4
import psycopg
import hassas_ornek as O
from aidexa_people.calendar_service import CalendarService
from aidexa_people.db import Store
from aidexa_people.domain import Conflict, Forbidden, Invalid, Missing, today
from aidexa_people.gorevler.aidexa import HazirDegil, hizmet
from aidexa_people.gorevler.veri import anahtar
from aidexa_people.hassas import Hassas, Kapali, Kasa
from aidexa_people.sayfam import OwnPage
from aidexa_people.tasks import Tasks

DSN = os.getenv('AIDEXA_PEOPLE_TEST_DSN')
VARSAYILAN = dict(ekip_amir=True, kabul=True, kritik_onay=True, tam_onay=True, son_tarih='hepsi', gorunurluk_kapsam='birim', bitti_oto=True, kapali_bildirim=[])


@unittest.skipUnless(DSN and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class GorevlerPostgres(unittest.TestCase):
    def setUp(self):
        self.s = Store(DSN); self.h = hizmet(self.s, [{'id': 'arsiv-yonetimi', 'title': 'Arşiv Yönetimi'}]); self.son = (today() + timedelta(days=3)).isoformat()
        self.b1, self.b2 = self.birim('Kabul Birimi'), self.birim('Arşiv Birimi'); self.ayar(); self.addCleanup(self.ayar)
    def sql(self, q, p=()):
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c:
            r = c.execute(q, p); return r.fetchall() if r.description else None
    def birim(self, ad):
        i = str(uuid4()); self.sql("INSERT INTO aidexa_people.units(id,code,name) VALUES(%s,%s,%s)", (i, 'T' + i[:8].upper(), ad)); return i
    def ayar(self, **k): self.h.ayar_yaz('test-admin', {'version': self.h.tanimlar()['ayar']['version'], **VARSAYILAN, **k})
    def kisi(self, birim=None, ad='Aoi'):
        sub = 'test-' + uuid4().hex
        self.s.put_person('test-admin', sub, dict(first=ad, last='Sato', title='', unitId=birim or self.b1, start='2020-01-01', type='staff', active=True, version=None)); return sub
    def ekip(self, uyeler, i=None, version=None, aktif=True):
        i = i or str(uuid4()); self.h.ekip_yaz('test-admin', i, dict(version=version, ad='Arşiv Ekibi', birim=None, aktif=aktif, uyeler=[{'kim': anahtar(k), 'rol': r} for k, r in uyeler.items()])); return i
    def ver(self, ben, kime=None, **k):
        i = str(uuid4()); self.h.olustur(ben, i, {'baslik': 'Arşiv listesini hazırla', 'kime': kime and anahtar(kime), 'son': self.son, **k}); return i
    def yap(self, ben, i, islem, **k): return self.h.islem(ben, i, {'version': self.surum(i), 'islem': islem, **k})
    def surum(self, i): return self.sql('SELECT version FROM aidexa_people.staff_task WHERE id=%s', (i,))[0][0]
    def durum(self, i): return self.sql('SELECT status,assignee,kabul,amir_onay,atayan,donus FROM aidexa_people.staff_task WHERE id=%s', (i,))[0]
    def gorur(self, ben, i, gorunum='acik'): return i in {str(x['id']) for x in self.h.liste(ben, gorunum)['items']}
    def olaylar(self, ben): return [x['olay'] for x in self.h.bildirimler(ben)['items']]

    def izin(self, sub, bas=0, son=0, vekil=None, durum='approved'):
        self.sql("INSERT INTO aidexa_people.leave_request(id,subject,kind,starts,ends,requested,charged,status,deputy) VALUES(%s,%s,'annual',%s,%s,1,%s,%s,%s)", (str(uuid4()), sub, today() + timedelta(days=bas), today() + timedelta(days=son), 1 if durum in ('approved', 'completed') else None, durum, vekil))

    def test_bugun_izinli_ve_vekil(self):
        """A-284: yalnız bugün izinli olduğu ve vekili görünür; izin türü, nedeni ve tarihleri dönmez."""
        a, b, c, d, e, f, m = (self.kisi() for _ in range(7)); al = lambda: {k['key']: k for k in self.h.secenekler(a)['kisiler']}
        self.izin(b, -1, 2, m); self.izin(c); self.izin(d, 1, 3, m); self.izin(e, durum='pending'); self.izin(f, -5, -1, m); k = al()
        self.assertEqual(k[anahtar(b)]['izinli'], {'vekil': anahtar(m)}); self.assertEqual(k[anahtar(c)]['izinli'], {'vekil': None})
        for x in (a, d, e, f, m): self.assertNotIn('izinli', k[anahtar(x)])
        self.assertEqual(set(k[anahtar(b)]), {'key', 'ad', 'unvan', 'birim', 'birim_ad', 'izinli'})
        vekalet = lambda durum: self.sql("INSERT INTO aidexa_people.staff_delegation(id,principal,deputy,reason,starts,ends,status,created_by) VALUES(%s,%s,%s,'other',%s,%s,%s,%s)", (str(uuid4()), c, m, today(), today(), durum, a))
        vekalet('active'); self.assertEqual(al()[anahtar(c)]['izinli'], {'vekil': anahtar(m)})  # izinde seçilmemişse yürürlükteki vekâlet
        self.sql('UPDATE aidexa_people.person SET active=false WHERE subject=%s', (m,)); k = al()
        self.assertEqual((k[anahtar(b)]['izinli'], anahtar(m) in k), ({'vekil': None}, False))  # ayrılan kişi vekil gösterilmez

    def test_studyo_kisi_listesi(self):
        """A-285: stüdyoya yalnız ad, unvan, birim ve bugün izinli gider; giriş kimliği ve izin ayrıntısı gitmez."""
        import importlib.util
        yol = Path(__file__).resolve().parents[1] / 'portal' / 'people_mount.py'; spec = importlib.util.spec_from_file_location('people_mount_a285', yol); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        liste = m.make_kisi_listesi(self.s); a, b, v = self.kisi(), self.kisi(self.b2, 'Ren'), self.kisi(ad='Yui'); self.izin(b, vekil=v)
        r = liste(a); k = {x['key']: x for x in r['kisiler']}; self.assertEqual(r['ben'], anahtar(a))
        self.assertEqual(k[anahtar(b)], {'key': anahtar(b), 'ad': 'Ren Sato', 'unvan': '', 'birim': 'Arşiv Birimi', 'izinli': {'vekil': anahtar(v)}}); self.assertNotIn('izinli', k[anahtar(a)])
        self.assertFalse([s for s in (a, b, v) if s in json.dumps(r)])
        self.sql('UPDATE aidexa_people.person SET active=false WHERE subject=ANY(%s)', ([a, v],)); r = liste(a); k = {x['key']: x for x in r['kisiler']}
        self.assertEqual((r['ben'], anahtar(a) in k, k[anahtar(b)]['izinli']), (None, False, {'vekil': None})); self.assertIsNone(liste('kartsiz')['ben'])

    def test_ayni_birim_ve_tamamlama_onayi(self):
        a, b = self.kisi(), self.kisi(ad='Ren'); i = self.ver(a, b, oncelik='critical'); self.assertEqual(self.durum(i)[2:4], ('', ''))
        self.assertEqual(self.yap(b, i, 'durum', durum='doing')['durum'], 'doing'); self.assertEqual(self.yap(b, i, 'durum', durum='done', **{'not': 'Bitti'})['durum'], 'review')
        self.assertEqual(self.olaylar(a), ['tamamlama_onayi_bekliyor'])
        for k in ('onayla', 'geri_gonder'):
            with self.assertRaises(Forbidden): self.yap(b, i, k, **({'gerekce': 'x'} if k == 'geri_gonder' else {}))
        with self.assertRaises(Invalid): self.yap(a, i, 'geri_gonder', gerekce=' ')
        r = self.yap(a, i, 'geri_gonder', gerekce='Ek liste eksik'); self.assertEqual((r['durum'], r['donus']['gerekce'], r['donus']['kim']['ad']), ('doing', 'Ek liste eksik', 'Aoi Sato'))
        self.yap(b, i, 'durum', durum='done'); r = self.yap(a, i, 'onayla'); self.assertEqual((r['durum'], r['donus'], r['not']), ('done', None, 'Bitti')); self.assertTrue(r['tamamlanma'])
        self.assertTrue(self.gorur(b, i, 'biten')); self.assertFalse(self.gorur(b, i))
        i = self.ver(a, b); self.assertEqual(self.yap(a, i, 'durum', durum='done')['durum'], 'done')  # veren kendisi tamamlarsa kapanır
        i = self.ver(a); self.assertEqual(self.yap(a, i, 'durum', durum='done')['durum'], 'done')

    def test_baska_birim_kabul_ve_geri_cevirme(self):
        a, b = self.kisi(), self.kisi(self.b2, 'Ren'); i = self.ver(a, b); self.assertEqual(self.durum(i)[2:4], ('bekliyor', '')); self.assertEqual(self.olaylar(b), ['kabul_bekliyor'])
        for k in ('doing', 'done'):
            with self.assertRaises(Conflict): self.yap(b, i, 'durum', durum=k)
        with self.assertRaises(Forbidden): self.yap(a, i, 'kabul')
        self.yap(b, i, 'kabul'); self.assertEqual(self.olaylar(a), ['kabul_edildi']); self.yap(b, i, 'durum', durum='doing')
        i = self.ver(a, b)
        with self.assertRaises(Invalid): self.yap(b, i, 'kabul_ret', gerekce='')
        self.yap(b, i, 'kabul_ret', gerekce='Bu iş bizim birimin değil'); self.assertEqual(self.durum(i), ('new', a, '', '', a, 'kabul'))
        g = self.h.gecmis(a, i)['items'][0]; self.assertEqual((g['olay'], g['kim'], g['aciklama']), ('kabul_ret', 'Ren Sato', 'Bu iş bizim birimin değil')); self.assertEqual(g['degisen']['assignee'], ['Ren Sato', 'Aoi Sato'])

    def test_kritik_amir_onayi(self):
        a, b, m, yabanci = self.kisi(), self.kisi(self.b2, 'Ren'), self.kisi(self.b2, 'Yui'), self.kisi(); self.ekip({m: 'sahip', b: 'icerik'})
        i = self.ver(a, b, oncelik='critical', gorunurluk='ozel'); self.assertEqual(self.durum(i)[2:4], ('bekliyor', 'bekliyor')); self.assertTrue(self.gorur(m, i)); self.assertIn('amir_onayi_bekliyor', self.olaylar(m))
        self.yap(b, i, 'kabul')
        with self.assertRaises(Conflict): self.yap(b, i, 'durum', durum='doing')
        with self.assertRaises(Forbidden): self.yap(b, i, 'amir_onay')
        with self.assertRaises(Missing): self.h.islem(yabanci, i, {'version': 2, 'islem': 'amir_onay'})
        self.yap(m, i, 'amir_onay'); self.assertFalse(self.gorur(m, i)); self.yap(b, i, 'durum', durum='doing')  # özel görev, onay bitince amire de kapanır
        i = self.ver(a, b, oncelik='critical'); self.yap(m, i, 'amir_ret', gerekce='Öncelik uygun değil'); self.assertEqual(self.durum(i), ('new', a, '', '', a, 'amir'))
        # Normal verip sonra Kritik yapmak onayı atlatmaz.
        i = self.ver(a, b); self.yap(b, i, 'kabul'); self.yap(a, i, 'duzenle', alanlar={'oncelik': 'critical'}); self.assertEqual(self.durum(i)[3], 'bekliyor')
        # Amir ayrılırsa görev kilitli kalmaz.
        self.sql('UPDATE aidexa_people.person SET active=false WHERE subject=%s', (m,)); self.assertEqual(self.yap(b, i, 'durum', durum='doing')['durum'], 'doing')

    def test_tarihe_bagli_bildirimler(self):
        """1 gün kaldı sorumluya, süresi geçti ve Takılı sorumluya ve verene gider; geçerliliği bitince listeden düşer, okundu bilgisi kalır."""
        a, b = self.kisi(), self.kisi(ad='Ren'); i = self.ver(a, b, son=(today() + timedelta(days=1)).isoformat()); tur = lambda k: sorted(x['tur'] for x in self.h.bildirimler(k)['items'])
        self.assertEqual((tur(b), tur(a)), (['atama', 'yaklasan'], [])); self.assertEqual(self.h.liste(b)['okunmamis'], 2); self.assertEqual(tur(b), ['atama', 'yaklasan'])  # ikinci okumada yinelenmez
        self.sql('UPDATE aidexa_people.staff_task SET due=%s WHERE id=%s', (today() - timedelta(days=2), i)); self.assertEqual((tur(b), tur(a)), (['atama', 'gecikme'], ['gecikme']))
        x = self.h.bildirimler(a)['items'][0]; self.assertEqual(self.h.okundu(a, {'idler': [str(x['id'])]})['okunmamis'], 0); self.assertTrue(self.h.bildirimler(a)['items'][0]['okundu'])
        self.assertEqual(self.h.okundu(a, {'idler': [str(x['id'])], 'okundu': False})['okunmamis'], 1); self.h.okundu(b, {'idler': [str(x['id'])]}); self.assertEqual(self.h.bildirimler(a)['okunmamis'], 1)
        with self.assertRaises(Invalid): self.h.okundu(a, {'idler': None, 'okundu': False})
        self.yap(b, i, 'durum', durum='blocked'); self.assertEqual((tur(a), tur(b)), (['gecikme', 'takili'], ['atama', 'gecikme'])); self.ayar(kapali_bildirim=['gecikme']); self.assertEqual(tur(a), ['takili']); self.ayar()
        self.yap(a, i, 'durum', durum='done'); self.assertEqual((tur(a), 'gecikme' in tur(b)), ([], False))

    def test_panoda_ve_donus_kapatma(self):
        a, b, c = self.kisi(), self.kisi(self.b2, 'Ren'), self.kisi(self.b1, 'Mei'); i = self.ver(a, b, birim=self.b1, panoda=True); self.yap(b, i, 'kabul_ret', gerekce='Yetişmez')
        with self.assertRaises(Forbidden): self.yap(c, i, 'donus_kapat')
        g = self.yap(a, i, 'donus_kapat'); self.assertEqual((g['donus'], g['panoda']), (None, True)); self.assertNotIn('donus_kapat', g['yapabilir']); self.assertIn('kabul_ret', [x['olay'] for x in self.h.gecmis(a, i)['items']])
        self.assertFalse(self.yap(a, i, 'duzenle', alanlar={'panoda': False})['panoda']); self.assertIn('tur', self.h.secenekler(a)['birimler'][0])

    def test_yeniden_atama(self):
        a, b, d = self.kisi(), self.kisi(ad='Ren'), self.kisi(self.b2, 'Yui'); i = self.ver(a, b); self.yap(b, i, 'ata', kime=anahtar(d)); self.assertEqual(self.durum(i), ('new', d, 'bekliyor', '', b, ''))
        self.yap(d, i, 'kabul_ret', gerekce='Uygun değil'); self.assertEqual(self.durum(i)[1], b)
        with self.assertRaises(Missing): self.yap(b, i, 'ata', kime='0' * 64)
        i = self.ver(a, b, gorunurluk='ozel'); self.yap(a, i, 'ata', kime=anahtar(a)); self.assertFalse(self.gorur(b, i))

    def test_kural_ayarlari(self):
        a, b = self.kisi(), self.kisi(self.b2); self.ayar(kabul=False, tam_onay=False, son_tarih='istege'); i = self.ver(a, b, son=None); self.assertEqual(self.durum(i)[2], ''); self.assertEqual(self.yap(b, i, 'durum', durum='done')['durum'], 'done')
        self.ayar()
        with self.assertRaises(Invalid): self.ver(a, b, son=None)
        i = self.ver(a, son=None, hizli=True); r = self.h.tek(a, i); self.assertEqual((r['son'], r['kalan']), (today(), 0)); self.assertIn('Son tarih zorunlu', self.h.gecmis(a, i)['items'][0]['aciklama'])
        with self.assertRaises(Invalid): self.yap(a, i, 'duzenle', alanlar={'son': None})
        with self.assertRaises(Conflict): self.h.ayar_yaz('test-admin', {'version': 1, **VARSAYILAN})

    def test_gorunurluk(self):
        a, b, komsu, uzak, iz = self.kisi(), self.kisi(), self.kisi(), self.kisi(self.b2), self.kisi(self.b2)
        acik, ozel = self.ver(a, b, izleyenler=[anahtar(iz)]), self.ver(a, b, gorunurluk='ozel', izleyenler=[anahtar(iz)])
        self.assertEqual([(self.gorur(k, acik), self.gorur(k, ozel)) for k in (a, b, komsu, uzak, iz)], [(True, True), (True, True), (True, False), (False, False), (True, True)])
        for k in (komsu, uzak):
            with self.assertRaises(Missing): self.h.tek(k, ozel)
            with self.assertRaises(Missing): self.h.gecmis(k, ozel)
            with self.assertRaises(Missing): self.h.kisisel(k, ozel, {'sabit': True})
        self.assertEqual(self.h.tek(komsu, acik)['yapabilir'], []); self.assertEqual(self.h.tek(iz, ozel)['yapabilir'], [])
        with self.assertRaises(Forbidden): self.yap(komsu, acik, 'duzenle', alanlar={'baslik': 'x'})
        self.ayar(gorunurluk_kapsam='kurum'); self.assertEqual((self.gorur(uzak, acik), self.gorur(uzak, ozel)), (True, False))
        # Bağlı görev ve bildirim, görme yetkisi olmayana başlık vermez.
        gizli = self.ver(a, gorunurluk='ozel'); j = self.ver(a, b, once=gizli); self.assertIsNone(self.h.tek(b, j)['once']['id'])
        with self.assertRaises(Invalid): self.ver(b, once=gizli)
        self.assertNotIn(b, json.dumps(self.h.liste(a), default=str) + json.dumps(self.h.secenekler(a), default=str) + json.dumps(self.h.gecmis(a, acik), default=str) + json.dumps(self.h.bildirimler(b), default=str))

    def test_ekip_kurallari(self):
        m, uye, salt, dis = self.kisi(), self.kisi(ad='Ren'), self.kisi(), self.kisi(); e = self.ekip({m: 'sahip', uye: 'icerik', salt: 'salt'})
        i = self.ver(m, uye, ekip=e)
        for ben, kime in ((uye, salt), (m, dis)):
            with self.assertRaises(Invalid): self.ver(ben, kime, ekip=e)
        with self.assertRaises(Forbidden): self.yap(salt, i, 'duzenle', alanlar={'baslik': 'x'})
        j = self.ver(m, salt, ekip=e); self.yap(salt, j, 'durum', durum='doing')
        with self.assertRaises(Forbidden): self.yap(salt, j, 'duzenle', alanlar={'baslik': 'x'})
        with self.assertRaises(Conflict): self.ekip({m: 'sahip'}, e, 9)
        self.ekip({m: 'sahip'}, e, 1, aktif=False)
        with self.assertRaises(Invalid): self.ver(m, uye, ekip=e)

    def test_asamalar(self):
        a, b, d = self.kisi(), self.kisi(ad='Ren'), self.kisi(self.b2, 'Yui'); i = self.ver(a, b, gorunurluk='ozel', asamalar=[{'ad': 'Listele'}, {'ad': 'Denetle', 'kim': anahtar(d)}])
        s = self.h.tek(b, i)['asamalar']; self.assertTrue(self.h.tek(b, i)['sira_bende']); self.assertTrue(self.gorur(d, i))
        with self.assertRaises(Forbidden): self.yap(d, i, 'asama', asama=str(s[0]['id']), bitti=True)
        self.yap(b, i, 'asama', asama=str(s[0]['id']), bitti=True); self.assertEqual(self.olaylar(d), ['sira_sizde']); self.assertTrue(self.h.tek(d, i)['sira_bende'])
        self.yap(d, i, 'asama', asama=str(s[1]['id']), bitti=True); self.assertIn('asamalar_bitti', self.olaylar(b))
        r = self.yap(b, i, 'asamalar', asamalar=[{'id': str(s[0]['id']), 'ad': 'Listele ve say'}, {'ad': 'Gönder'}]); self.assertEqual([(x['ad'], x['bitti']) for x in r['asamalar']], [('Listele ve say', True), ('Gönder', False)])
        self.assertLessEqual({'asama_bitti', 'asamalar'}, {x['olay'] for x in self.h.gecmis(a, i)['items']})

    def test_surum_cop_arsiv(self):
        a, b = self.kisi(), self.kisi(); i = self.ver(a, b); self.h.islem(a, i, {'version': 1, 'islem': 'acil', 'acil': True})
        with self.assertRaises(Conflict): self.h.islem(b, i, {'version': 1, 'islem': 'durum', 'durum': 'doing'})
        self.yap(b, i, 'durum', durum='blocked')
        with self.assertRaises(Forbidden): self.yap(b, i, 'cop')
        self.yap(a, i, 'cop'); self.assertTrue(self.gorur(a, i, 'cop')); self.assertFalse(self.gorur(a, i))
        with self.assertRaises(Conflict): self.yap(b, i, 'durum', durum='doing')
        self.assertEqual(self.yap(a, i, 'geri_al')['durum'], 'blocked'); self.yap(a, i, 'arsiv'); self.assertTrue(self.gorur(a, i, 'arsiv')); self.assertFalse(self.gorur(a, i)); self.yap(a, i, 'arsivden'); self.assertTrue(self.gorur(a, i))

    def test_kisisel_duzen_ve_bitti_grubu(self):
        a, b = self.kisi(), self.kisi(); i = self.ver(a, b); g, bitti = str(uuid4()), str(uuid4())
        for k, ad, z in ((g, 'Bu ay', False), (bitti, 'Bitti', True)): self.h.grup_yaz(b, k, dict(ad=ad, renk='#1d63ed', sira=1, bitti=z))
        self.h.kisisel(b, i, {'sabit': True, 'bugun': True, 'plan': 'hafta', 'grup': g}); self.assertEqual(self.h.tek(b, i)['kisisel'], {'sabit': True, 'bugun': True, 'plan': 'hafta', 'grup': UUID(g), 'hatirlatici': None})
        self.assertEqual(self.h.tek(a, i)['kisisel'], {'sabit': False, 'bugun': False, 'plan': '', 'grup': None, 'hatirlatici': None}); self.assertEqual(self.surum(i), 1)
        for f in (lambda: self.h.kisisel(a, i, {'grup': g}), lambda: self.h.grup_sil(a, g), lambda: self.h.grup_yaz(a, g, dict(ad='x', renk='#1d63ed', sira=1, bitti=False))):
            with self.assertRaises(Missing): f()
        self.yap(a, i, 'durum', durum='done'); self.assertEqual(str(self.h.tek(b, i)['kisisel']['grup']), bitti); self.yap(b, i, 'durum', durum='doing'); self.assertEqual(str(self.h.tek(b, i)['kisisel']['grup']), g)
        self.h.grup_sil(b, g); self.assertIsNone(self.h.tek(b, i)['kisisel']['grup'])

    def kasa(self):
        d = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, d, True)  # kullanılan anahtarın kimliği veritabanında kalır; test bitince silinir
        for q in ('DELETE FROM aidexa_people.hassas_anahtar', 'DELETE FROM aidexa_people.gorev_dosya'): self.addCleanup(self.sql, q)
        return Hassas(self.s, Kasa(O.anahtar_yaz(Path(d) / 'anahtar', O.anahtar())))

    def test_ilk_acilis_gruplari_ve_tercih(self):
        """İlk açılışta Yapılacaklar ve Bitti kurulur; görünüm seçimleri hesapta durur ve yalnız sahibine döner."""
        a, b = self.kisi(), self.kisi(); i, j = self.ver(a), self.ver(a); self.yap(a, j, 'durum', durum='done'); s = self.h.secenekler(a); self.assertEqual([(g['ad'], g['bitti']) for g in s['gruplar']], [('Yapılacaklar', False), ('Bitti', True)]); self.assertEqual(s['tercih'], {})
        yap, bit = (g['id'] for g in s['gruplar']); grup = lambda x, ben=a: self.h.tek(ben, x)['kisisel']['grup']; self.assertEqual((grup(i), grup(j)), (yap, bit)); self.assertEqual(grup(self.ver(b, a)), yap); self.yap(a, j, 'durum', durum='new'); self.yap(a, i, 'durum', durum='done'); self.assertEqual(grup(i), bit)
        self.h.tercih_yaz(a, {'gorunum': 'pano', 'son': [i]}); self.h.tercih_yaz(a, {'grupla': 'ozel'}); self.assertEqual(self.h.secenekler(a)['tercih'], {'gorunum': 'pano', 'son': [i], 'grupla': 'ozel'}); self.assertEqual(self.h.secenekler(b)['tercih'], {})
        for g in (yap, bit): self.h.grup_sil(a, str(g))
        self.assertEqual(self.h.secenekler(a)['gruplar'], [])  # silinen gruplar yeniden kurulmaz
        with self.assertRaises(Forbidden): self.h.tercih_yaz('yok-' + uuid4().hex, {'gorunum': 'pano'})
        self.sql('DELETE FROM aidexa_people.person WHERE subject=%s', (a,)); self.assertEqual(self.sql('SELECT 1 FROM aidexa_people.gorev_tercih WHERE kisi=%s', (a,)), [])

    def test_toplu_islem(self):
        """Kurala takılan görev ötekileri durdurmaz ve değişmez."""
        a, b, m = self.kisi(), self.kisi(), self.kisi(self.b2); i, j, k = self.ver(a), self.ver(b, a), self.ver(m, a); kay = lambda *l: [{'id': x, 'version': self.surum(x)} for x in l]
        r = self.h.toplu(a, {'islem': 'durum', 'durum': 'done', 'kayitlar': kay(i, j, k)}); self.assertEqual([(x['id'], x['durum']) for x in r['items']], [(UUID(i), 'done'), (UUID(j), 'review')]); self.assertEqual([str(x['id']) for x in r['kalan']], [k]); self.assertIn('kabul', r['kalan'][0]['neden'].lower()); self.assertEqual(self.durum(k)[0], 'new')
        r = self.h.toplu(b, {'islem': 'cop', 'kayitlar': kay(i, j)}); self.assertEqual([str(x['id']) for x in r['items']], [j]); self.assertEqual(self.durum(i)[0], 'done')
        i, j = self.ver(a), self.ver(a); r = self.h.toplu(a, {'islem': 'duzenle', 'alanlar': {'oncelik': 'low'}, 'kayitlar': [{'id': i, 'version': 9}, *kay(j)]}); self.assertEqual((len(r['items']), len(r['kalan'])), (1, 1)); self.assertEqual(self.h.tek(a, i)['oncelik'], 'normal')
        g = self.h.secenekler(a)['gruplar'][1]['id']; self.assertEqual(self.h.toplu(a, {'islem': 'grup', 'grup': str(g), 'kayitlar': kay(i, j)})['kalan'], []); self.assertEqual(self.h.tek(a, i)['kisisel']['grup'], g)

    def test_bicimli_not(self):
        a, b = self.kisi(), self.kisi(); i = self.ver(a, b); l = [{'e': 'b', 'c': ['Gizli kalın']}, ' yazı']; r = self.yap(b, i, 'duzenle', alanlar={'notlar': l}); self.assertEqual((r['notlar'], r['aciklama']), (l, 'Gizli kalın yazı'))
        self.assertNotIn('Gizli', json.dumps(self.h.gecmis(a, i), default=str)); self.assertNotIn('Gizli', str(self.sql('SELECT degisen,aciklama FROM aidexa_people.gorev_gecmis WHERE gorev=%s', (i,))))
        r = self.yap(b, i, 'duzenle', alanlar={'aciklama': 'Düz'}); self.assertEqual((r['notlar'], r['aciklama']), (None, 'Düz'))

    def test_dosyalar(self):
        """Dosya şifreli durur; görevi gören indirir, düzenleyebilen ekler; kaldırılan silinmez, geçmişe yazılır."""
        a, b, yabanci = self.kisi(), self.kisi(), self.kisi(self.b2); h = hizmet(self.s, hassas=self.kasa()); i = self.ver(a, b, gorunurluk='ozel'); d, u = str(uuid4()), str(uuid4()); pdf = {'ad': '../../Tutanak.exe', 'icerik': O.b64(O.pdf())}
        h.dosya_ekle(b, i, d, pdf); h.dosya_ekle(b, i, u, {'baglanti': 'https://ornek.test/dosya'}); l = h.dosyalar(a, i); self.assertEqual((l['kapali'], [(str(x['id']), x['bicim'], x['ekleyen']) for x in l['items']]), ('', [(d, 'application/pdf', 'Aoi Sato'), (u, None, 'Aoi Sato')])); self.assertEqual(l['items'][0]['ad'], 'Tutanak.pdf')
        self.assertEqual(h.dosya_indir(a, i, d), ('Tutanak.pdf', 'application/pdf', O.pdf())); (veri, ad), = self.sql('SELECT veri,ad FROM aidexa_people.gorev_dosya WHERE id=%s', (d,)); self.assertNotIn(b'%PDF', bytes(veri)); self.assertNotIn(b'Tutanak', bytes(ad))
        for f in (lambda: h.dosyalar(yabanci, i), lambda: h.dosya_indir(yabanci, i, d), lambda: h.dosya_ekle(yabanci, i, str(uuid4()), pdf), lambda: h.dosya_kaldir(yabanci, i, d), lambda: h.dosya_indir(a, self.ver(a), d), lambda: h.dosya_indir(a, i, u)):
            with self.assertRaises(Missing): f()
        for k in ({'ad': 'x.html', 'icerik': O.b64(b'<html><script>')}, {'baglanti': 'javascript:alert(1)'}, {'ad': 'x.pdf', 'icerik': O.b64(b'%PDF-1.4' + b'0' * 716800)}, {**pdf, 'baglanti': 'https://a.test'}, {}):
            with self.subTest(list(k)), self.assertRaises(Invalid): h.dosya_ekle(b, i, str(uuid4()), k)
        with self.assertRaises(Conflict): h.dosya_ekle(b, i, d, pdf)
        e = self.ekip({a: 'sahip', b: 'salt'}); j = self.ver(a, b, ekip=e)
        with self.assertRaises(Forbidden): h.dosya_ekle(b, j, str(uuid4()), pdf)
        h.dosya_kaldir(b, i, d); self.assertEqual([str(x['id']) for x in h.dosyalar(a, i)['items']], [u]); self.assertEqual(self.sql('SELECT kaldiran FROM aidexa_people.gorev_dosya WHERE id=%s', (d,)), [(b,)])
        with self.assertRaises(Missing): h.dosya_indir(a, i, d)
        self.assertEqual([x['olay'] for x in h.gecmis(a, i)['items'] if x['olay'].startswith('dosya')], ['dosya_kaldirildi', 'dosya_eklendi', 'dosya_eklendi'])
        with self.assertRaises(psycopg.Error), psycopg.connect(DSN) as c: c.execute('DELETE FROM aidexa_people.gorev_dosya')
        k = hizmet(self.s, hassas=Hassas(self.s, Kasa(''))); self.assertIn('kapalı', k.dosyalar(a, i)['kapali']); k.dosya_ekle(a, i, str(uuid4()), {'baglanti': 'mailto:aoi@ornek.test'})
        with self.assertRaises(Kapali): k.dosya_ekle(a, i, str(uuid4()), pdf)

    def test_ayrilan_sorumlunun_yinelenen_gorevi(self):
        ayril = lambda k: self.sql('UPDATE aidexa_people.person SET active=false WHERE subject=%s', (k,)); kopya = lambda i: self.sql('SELECT count(*) FROM aidexa_people.staff_task WHERE tekrar_kaynagi=%s', (i,))[0][0]
        a, b, m = self.kisi(), self.kisi(ad='Ren'), self.kisi(ad='Yui'); self.ekip({m: 'sahip', b: 'icerik'}); i, j = self.ver(a, b, yineleme='hafta'), self.ver(a, b, yineleme='gun'); ayril(b)
        self.assertNotIn('tekrar', self.yap(a, i, 'durum', durum='done')); self.assertEqual((kopya(i), self.olaylar(a)), (0, ['tekrar_acilamadi']))  # veren kendisi tamamlasa da haberi alır
        g = self.h.gecmis(a, i)['items'][0]; self.assertEqual((g['olay'], g['kim']), ('tekrar_acilamadi', 'AIDEXA')); b1 = self.h.bildirimler(a)['items'][0]; self.assertEqual((str(b1['gorev']), b1['tur'], b1['okundu']), (i, 'onay', False))
        self.yap(a, i, 'durum', durum='doing'); self.yap(a, i, 'durum', durum='done'); self.assertEqual(self.olaylar(a), ['tekrar_acilamadi'])  # yeniden açıp kapatınca ikinci kez bildirilmez
        ayril(a); self.assertEqual(self.olaylar(m), []); self.yap(m, j, 'durum', durum='done'); self.assertEqual((kopya(j), self.olaylar(m)), (0, ['tekrar_acilamadi']))  # veren de ayrıldıysa ekip amirine

    def test_panel_sayilari_yalniz_gorunen_gorevlerden(self):
        a, b, m, dis = self.kisi(), self.kisi(ad='Ren'), self.kisi(self.b2, 'Yui'), self.kisi(self.b2, 'Haruto'); A = 'arsiv-yonetimi'
        self.ver(a, birim=self.b1, modul=A, oncelik='urgent'); i = self.ver(a, birim=self.b1, modul=A); self.sql('UPDATE aidexa_people.staff_task SET due=%s WHERE id=%s', ((today() - timedelta(days=2)).isoformat(), i)); self.yap(b, self.ver(b, birim=self.b1), 'durum', durum='done')
        self.ver(a, birim=self.b1, gorunurluk='ozel', acil=True)  # yalnız a görür
        for _ in range(3): self.ver(m, birim=self.b2, modul=A, oncelik='critical')  # başka birimin görevleri
        self.yap(m, self.ver(m, birim=self.b2, modul=A), 'durum', durum='done'); x = self.ver(m, birim=self.b2, modul=A, izleyenler=[anahtar(a)]); self.yap(a, self.ver(a, birim=self.b1), 'cop'); self.yap(b, self.ver(b, birim=self.b1), 'arsiv')
        ozet = lambda k: {(str(r['birim']), r['modul']): (r['acik'], r['acil'], r['gecikmis'], r['tamam']) for r in self.h.ozet(k)['items']}
        self.assertEqual(ozet(a), {(self.b1, A): (2, 1, 1, 0), (self.b1, ''): (1, 1, 0, 1), (self.b2, A): (1, 0, 0, 0)}); self.assertEqual(ozet(b), {(self.b1, A): (2, 1, 1, 0), (self.b1, ''): (0, 0, 0, 1)})
        self.assertEqual(ozet(dis), {(self.b2, A): (4, 3, 0, 1)}); self.assertEqual(ozet(self.kisi(self.birim('Boş Birim'))), {})
        for k in (a, b, m, dis):  # sayılar, aynı kişinin listelerinde gördüğü kayıtlarla birebir aynıdır
            say = {}
            for t in self.h.liste(k)['items'] + self.h.liste(k, 'biten')['items']:
                s = say.setdefault((str(t['birim']), t['modul']), [0, 0, 0, 0]); acik = t['durum'] != 'done'; s[0] += acik; s[1] += acik and (t['acil'] or t['oncelik'] in ('high', 'urgent', 'critical')); s[2] += acik and bool(t['son']) and t['son'] < today(); s[3] += not acik
            self.assertEqual({n: tuple(v) for n, v in say.items()}, ozet(k))
        self.assertTrue(self.gorur(a, x)); self.assertFalse(self.gorur(b, x))
        with self.assertRaises(Forbidden): self.h.ozet('yok-' + uuid4().hex)

    def test_ekip_gorevleri_ve_is_yuku(self):
        """Ekip ekranı yalnız üyeye açılır; sayılar görebildiği görevlerden gelir, iş yükünün tamamı yalnız amire gider."""
        a, b, d, yabanci = self.kisi(), self.kisi(ad='Ren'), self.kisi(self.b2, 'Yui'), self.kisi(ad='Mei'); e = self.ekip({a: 'sahip', b: 'icerik', d: 'salt'}); self.ekip({a: 'sahip', d: 'icerik'}, aktif=False)
        self.ver(a, b, ekip=e); i = self.ver(a, b, ekip=e); self.yap(b, i, 'durum', durum='doing'); self.sql('UPDATE aidexa_people.staff_task SET due=%s WHERE id=%s', (today() - timedelta(days=2), i))
        i = self.ver(a, b, ekip=e); self.yap(a, i, 'durum', durum='done'); i = self.ver(b, gorunurluk='ozel'); self.ver(d, gorunurluk='ozel'); self.ver(b, son=(today() + timedelta(days=90)).isoformat()); self.yap(a, self.ver(a, b, ekip=e), 'cop')
        def bak(ben):
            r = self.h.ekip_gorevleri(ben); self.assertEqual([x['id'] for x in r['ekipler']], [UUID(e)]); return r, {u['ad'].split()[0]: u for u in r['ekipler'][0]['uyeler']}
        r, u = bak(a); self.assertTrue(r['ekipler'][0]['amir']); self.assertEqual(list(u), ['Aoi', 'Ren', 'Yui']); self.assertEqual(r['bas'], today().replace(day=1)); self.assertEqual(u['Yui']['sayi']['acik'], 0)  # özel görev amire sayılmaz
        self.assertEqual(u['Ren']['sayi'], dict(acik=3, baslamadi=2, suruyor=1, tamam=1, gecikmis=1)); y = u['Ren']['yuk']; self.assertEqual((y['biten'], y['gecikmis'], y['zamaninda']), (1, 1, 1)); self.assertEqual(y['atanan'], y['biten'] + y['donem_acik'])
        r, u = bak(b); self.assertFalse(r['ekipler'][0]['amir']); self.assertEqual(u['Ren']['sayi']['acik'], 4); self.assertEqual({k: x['yuk'] is None for k, x in u.items()}, {'Aoi': True, 'Ren': False, 'Yui': True}); self.assertEqual(r['ben'], u['Ren']['sayi'])
        self.assertEqual(self.h.ekip_gorevleri(yabanci)['ekipler'], [])

    def test_hedefler(self):
        """Hedef ilerlemesi yalnız görülebilen görevlerden hesaplanır; hedefi ilgisi olmayan görmez, silinince görevler kalır."""
        a, b, d, yabanci = self.kisi(), self.kisi(ad='Ren'), self.kisi(self.b2, 'Yui'), self.kisi(self.birim('Depo Birimi'), 'Mei'); self.ekip({a: 'sahip', b: 'icerik'}); h, bitis = str(uuid4()), (today() + timedelta(days=20)).isoformat(); al = lambda k: {str(x['id']): x for x in self.h.hedefler(k)['items']}
        with self.assertRaises(Forbidden): self.h.hedef_ekle(a, h, {'ad': 'Arşivi tamamla', 'bitis': bitis, 'kim': anahtar(d)})  # ekip dışından sahip olmaz
        with self.assertRaises(Invalid): self.h.hedef_ekle(a, h, {'ad': 'Arşivi tamamla', 'bitis': (today() - timedelta(days=1)).isoformat(), 'kim': None})
        self.h.hedef_ekle(a, h, {'ad': 'Arşivi tamamla', 'bitis': bitis, 'kim': anahtar(b)})
        with self.assertRaises(Conflict): self.h.hedef_ekle(a, h, {'ad': 'Yine', 'bitis': bitis, 'kim': None})
        self.assertEqual((al(b)[h]['durum'], al(b)[h]['toplam'], al(b)[h]['sahip']['ad']), ('yolunda', 0, 'Ren Sato')); self.assertEqual((al(d), al(yabanci)), ({}, {}))
        i, j = self.ver(a, d, izleyenler=[anahtar(b)]), self.ver(b, gorunurluk='ozel')
        with self.assertRaises(Invalid): self.yap(b, j, 'duzenle', alanlar={'hedef': str(uuid4())})
        self.assertEqual(self.yap(a, i, 'duzenle', alanlar={'hedef': h})['hedef'], {'id': UUID(h), 'ad': 'Arşivi tamamla'}); self.yap(b, j, 'duzenle', alanlar={'hedef': h}); self.yap(b, j, 'durum', durum='done')
        self.assertEqual([(al(k)[h]['biten'], al(k)[h]['toplam']) for k in (b, a, d)], [(1, 2), (0, 1), (0, 1)])  # özel görev amire ve kabul edene sayılmaz
        g = self.h.gecmis(a, i)['items'][0]; self.assertEqual(g['degisen']['hedef'], [None, 'Arşivi tamamla'])
        self.sql('UPDATE aidexa_people.staff_task SET due=%s WHERE id=%s', (today() - timedelta(days=1), i)); self.assertEqual(al(a)[h]['durum'], 'risk'); self.assertFalse(al(d)[h]['silebilir'])
        with self.assertRaises(Forbidden): self.h.hedef_sil(d, h)
        with self.assertRaises(Missing): self.h.hedef_sil(yabanci, h)
        self.h.hedef_sil(a, h); self.assertEqual((al(a), al(b)), ({}, {})); self.assertIsNone(self.h.tek(a, i)['hedef']); self.assertEqual(self.h.secenekler(a)['hedefler'], []); self.assertEqual(self.sql('SELECT count(*) FROM aidexa_people.gorev_hedef WHERE id=%s', (h,))[0][0], 1)

    def etkinlik(self, ben, davet=(), i=None, version=None, **k):
        i = i or str(uuid4()); return self.h.etkinlik_yaz(ben, i, {'version': version, 'baslik': 'Saha toplantısı', 'gun': self.son, 'saat': '09:00', 'bitis': '10:00', 'yer': 'Toplantı salonu', 'aciklama': '', 'davetliler': [anahtar(x) for x in davet], **k})
    def takvim(self, ben): return {str(x['id']) for x in CalendarService(self.s).snapshot(sub=ben)['events'] if x.get('id')}

    def test_etkinlik_ve_davet(self):
        """Etkinlik Benim Sayfam takviminin kaydıdır; yalnız düzenleyen ve davetliler görür, yanıt takvime yansır, haber yalnız AIDEXA bildirimidir."""
        a, b, d, yabanci = self.kisi(), self.kisi(self.b2, 'Ren'), self.kisi(ad='Yui'), self.kisi(ad='Mei'); e = self.etkinlik(a, [b, d, a]); i = str(e['id']); al = lambda k: {str(x['id']): x for x in self.h.etkinlikler(k)['items']}
        self.assertEqual(([(x['ad'], x['yanit']) for x in e['davetliler']], e['benim'], e['yanitim'], e['saat']), ([('Ren Sato', 'bekliyor'), ('Yui Sato', 'bekliyor')], True, None, '09:00')); self.assertEqual((al(b)[i]['benim'], al(b)[i]['yanitim'], al(yabanci)), (False, 'bekliyor', {}))
        self.assertEqual([i in self.takvim(k) for k in (a, b, d, yabanci)], [True, True, True, False]); self.assertNotIn(UUID(i), {x['id'] for x in CalendarService(self.s).list()}); self.assertEqual(OwnPage(self.s).mine(a)['events']['own'], [])
        x = self.h.bildirimler(b)['items'][0]; self.assertEqual((x['olay'], x['baslik'], str(x['etkinlik']), x['kim'], x['saat'], x['gorev']), ('davet', 'Saha toplantısı', i, 'Aoi Sato', '09:00', None)); self.assertEqual((self.olaylar(a), self.olaylar(yabanci)), ([], []))
        self.assertEqual(self.h.etkinlik_yanit(b, i, {'yanit': 'ret'})['yanitim'], 'ret'); self.h.etkinlik_yanit(d, i, {'yanit': 'kabul'}); self.assertEqual([i in self.takvim(k) for k in (b, d)], [False, True]); self.assertEqual({x['ad']: x['yanit'] for x in al(a)[i]['davetliler']}, {'Ren Sato': 'ret', 'Yui Sato': 'kabul'}); self.assertEqual(self.olaylar(a), [])
        for f in (lambda: self.h.etkinlik_yanit(yabanci, i, {'yanit': 'kabul'}), lambda: self.h.etkinlik_sil(yabanci, i, {'version': 1}), lambda: self.etkinlik(yabanci, [], i, 1)):
            with self.assertRaises(Missing): f()
        for f in (lambda: self.h.etkinlik_yanit(a, i, {'yanit': 'kabul'}), lambda: self.h.etkinlik_sil(d, i, {'version': 1}), lambda: self.etkinlik(d, [], i, 1)):
            with self.assertRaises(Forbidden): f()
        with self.assertRaises(Conflict): self.etkinlik(yabanci, [], i)
        with self.assertRaises(Conflict): self.etkinlik(a, [b], i, 7)
        with self.assertRaises(Invalid): self.etkinlik(a, gun=(today() - timedelta(days=1)).isoformat())
        with self.assertRaises(Missing): self.h.etkinlik_yaz(a, str(uuid4()), {'version': None, 'baslik': 'x', 'gun': self.son, 'saat': None, 'bitis': None, 'yer': '', 'aciklama': '', 'davetliler': ['f' * 64]})
        # Saat değişince yanıtlar yeniden istenir; çıkarılan kişi artık görmez, haberi kalır
        r = self.etkinlik(a, [b, yabanci], i, 1, saat='14:00', bitis='15:00'); self.assertEqual({x['ad']: x['yanit'] for x in r['davetliler']}, {'Ren Sato': 'bekliyor', 'Mei Sato': 'bekliyor'}); self.assertEqual((al(d), i in self.takvim(b), i in self.takvim(d)), ({}, True, False))
        self.assertEqual((self.olaylar(b), self.olaylar(d), self.olaylar(yabanci)), (['davet_zaman', 'davet'], ['davet_cikarildi'], ['davet'])); self.assertIsNone(self.h.bildirimler(d)['items'][0]['etkinlik'])
        self.h.etkinlik_yanit(b, i, {'yanit': 'belki'}); r = self.etkinlik(a, [b, yabanci], i, 2, saat='14:00', bitis='15:00', baslik='Yeni ad'); self.assertIn('belki', {x['yanit'] for x in r['davetliler']})  # yalnız ad değişti
        self.h.etkinlik_sil(a, i, {'version': 3}); self.assertEqual((al(a), al(b), i in self.takvim(b)), ({}, {}, False)); self.assertEqual(self.olaylar(b), ['davet_iptal']); self.assertEqual(self.sql('SELECT active FROM aidexa_people.calendar_entry WHERE id=%s', (i,)), [(False,)])
        self.ayar(kapali_bildirim=['davet']); self.etkinlik(a, [b]); self.assertEqual(self.olaylar(b), [])

    def test_gecmis_etkinlik_ve_birim_etkinligi(self):
        a, b = self.kisi(), self.kisi(ad='Ren'); i = str(self.etkinlik(a, [b])['id']); self.sql('UPDATE aidexa_people.calendar_entry SET starts=%s,ends=%s WHERE id=%s', (today() - timedelta(days=1), today() - timedelta(days=1), i))
        with self.assertRaises(Conflict): self.h.etkinlik_yanit(b, i, {'yanit': 'kabul'})
        with self.assertRaises(Conflict): self.etkinlik(a, [b], i, 1)
        self.h.etkinlik_sil(a, i, {'version': 1}); j = str(uuid4()); self.sql("INSERT INTO aidexa_people.calendar_entry(id,kind,title,starts,ends,active,source,created_by,audience_units) VALUES(%s,'event','Birim günü',%s,%s,true,'Birim etkinliği',%s,%s::uuid[])", (j, self.son, self.son, a, [self.b1]))
        self.assertEqual(self.h.etkinlikler(a)['items'], [])  # birim etkinliği kendi ekranından yönetilir
        with self.assertRaises(Missing): self.h.etkinlik_sil(a, j, {'version': 1})
        self.assertIn(UUID(j), {x['id'] for x in CalendarService(self.s).list()}); self.assertEqual([x['id'] for x in OwnPage(self.s).mine(a)['events']['own']], [j]); self.sql('DELETE FROM aidexa_people.calendar_entry WHERE id=%s', (j,))

    def test_bugunku_takvim_kayitlari_kaybolmaz(self):
        """Amirin Benim Sayfam'dan açtığı etkinlik, yönetici onu sonradan seçilen kişilere açsa da iki listede kalır; ayrım yalnız Görevler'in davetli etkinliğine uygulanır ve 084 kurulu değilken de çalışır."""
        from contextlib import contextmanager
        from psycopg.rows import dict_row
        from aidexa_people import calendar_service
        from aidexa_people.gorevler import veri
        self.assertEqual(calendar_service.DAVETLI, veri.DAVETLI); a, b = self.kisi(), self.kisi(ad='Ren'); j, davetli = str(uuid4()), str(self.etkinlik(a, [b])['id'])
        self.sql("INSERT INTO aidexa_people.calendar_entry(id,kind,title,starts,ends,active,source,created_by,audience_units) VALUES(%s,'event','Birim günü',%s,%s,true,'Birim etkinliği',%s,%s::uuid[])", (j, self.son, self.son, a, [self.b1])); self.addCleanup(self.sql, 'DELETE FROM aidexa_people.calendar_entry WHERE id=%s', (j,))
        CalendarService(self.s).put('test-admin', j, dict(kind='event', title='Birim günü', starts=self.son, ends=self.son, half_day=False, source='Birim etkinliği', active=True, version=1, audience_subjects=[a, b]))
        self.assertEqual(self.sql('SELECT created_by,audience_subjects FROM aidexa_people.calendar_entry WHERE id=%s', (j,)), [(a, [a, b])])
        def denetle(s): self.assertEqual({str(x['id']) for x in CalendarService(s).list()} & {j, davetli}, {j}); self.assertEqual([x['id'] for x in OwnPage(s).mine(a)['events']['own']], [j])
        denetle(self.s); self.assertEqual({str(x['id']) for x in self.h.etkinlikler(a)['items']}, {davetli})
        for f in (lambda: self.h.etkinlik_sil(a, j, {'version': 2}), lambda: self.etkinlik(a, [], j, 2)):
            with self.assertRaises(Missing): f()
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN'], row_factory=dict_row) as c:  # 084 geri alınmış gibi; işlem sonunda bırakılır
            c.execute('DROP TABLE aidexa_people.gorev_davet CASCADE')
            @contextmanager
            def tx(): yield c
            s = Store(DSN); s.tx = tx; denetle(s); c.rollback()

    def rapor(self, ben, **k): return self.h.rapor(ben, (today() - timedelta(days=20)).isoformat(), (today() + timedelta(days=10)).isoformat(), **k)

    def test_rapor(self):
        """Rapor yalnız görülebilen görevleri sayar; kişi satırları amire ekibi, ötekilere yalnız kendisi; süreler geçmişten gelir."""
        amir, b, d, yabanci = self.kisi(), self.kisi(ad='Ren'), self.kisi(self.b2, 'Yui'), self.kisi(self.b2, 'Mei'); self.ekip({amir: 'sahip', b: 'icerik'})
        i, gizli, uzak = self.ver(amir, b, birim=self.b1, modul='arsiv-yonetimi'), self.ver(b, gorunurluk='ozel', birim=self.b1), self.ver(d, birim=self.b2, modul='arsiv-yonetimi'); self.yap(b, i, 'durum', durum='done'); k = self.ver(amir, d, birim=self.b2, kaynak=self.b1)
        r = self.rapor(amir); say = lambda r: (r['olcum']['acilan'], r['olcum']['tamam']); self.assertEqual((say(r), say(self.rapor(b)), say(self.rapor(d)), say(self.rapor(yabanci))), ((2, 0), (2, 0), (2, 0), (2, 0)))
        kim = {str(x['id']) for x in r['gorevler']}; self.assertEqual(kim, {i, k}); self.assertNotIn(gizli, json.dumps(r, default=str)); self.assertNotIn(uzak, json.dumps(r, default=str)); self.assertIn(uzak, {str(x['id']) for x in self.rapor(yabanci)['gorevler']})
        self.assertEqual([(x['adim'], x['kimde'], x['veren']) for x in r['bekleyen']], [('kabul', 'Yui Sato', 'Aoi Sato'), ('tamamlama', 'Aoi Sato', 'Aoi Sato')] if r['bekleyen'][0]['adim'] == 'kabul' else [('tamamlama', 'Aoi Sato', 'Aoi Sato'), ('kabul', 'Yui Sato', 'Aoi Sato')])
        self.yap(amir, i, 'onayla'); r = self.rapor(amir); self.assertEqual((r['olcum']['tamam'], r['olcum']['zamaninda'], r['olcum']['sure']), (1, 100, 0)); self.assertEqual([(x['adim'], x['sayi']) for x in r['onaylar']], [('tamamlama', 1)]); self.assertEqual(r['kaynaklar'], [{'kaynak': UUID(self.b1), 'acik': 1, 'toplam': 1}])
        # Bitiş, satırdaki damgadan değil değiştirilemeyen geçmişten okunur
        self.sql("UPDATE aidexa_people.staff_task SET tamamlandi_at='2020-01-01' WHERE id=%s", (i,)); self.assertEqual(self.rapor(amir)['olcum']['tamam'], 1)
        self.assertEqual(([x['kim']['ad'] for x in r['yuk']], r['amir'], [x['kim']['ad'] for x in self.rapor(b)['yuk']], self.rapor(b)['amir']), (['Aoi Sato', 'Ren Sato'], True, ['Ren Sato'], False)); self.assertEqual(r['yuk'][1]['biten'], 1)
        self.assertEqual((say(self.rapor(amir, kisi=anahtar(b))), say(self.rapor(amir, kutu=f'{self.b1}/arsiv-yonetimi'))), ((1, 1), (1, 1)))
        for ben, hedef in ((b, amir), (amir, d), (yabanci, b)):
            with self.assertRaises(Forbidden): self.rapor(ben, kisi=anahtar(hedef))
        for kotu in ({'kisi': 'x'}, {'kutu': 'x/y'}):
            with self.assertRaises(Invalid): self.rapor(amir, **kotu)
        for x in (amir, b, d): self.assertNotIn(x, json.dumps(r, default=str))  # kişi kimliği tarayıcıya verilmez
        # Kişisel kayıtlar rapora girmez; çöpteki görev sayılmaz
        self.h.odak_ekle(b, str(uuid4()), {'dk': 25, 'gorev': None}); self.h.aliskanlik_ekle(b, str(uuid4()), {'ad': 'Gizli alışkanlık'}); y = json.dumps(self.rapor(amir), default=str); self.assertNotIn('Gizli', y); self.assertNotIn('odak', y)
        self.yap(amir, k, 'cop'); self.assertEqual(self.rapor(amir)['olcum']['acilan'], 1)

    def test_ortak_bos_saat(self):
        """Ortak boş saat: etkinlikler ve isteyenin görebildiği saatli görevler sayılır; neden ve kim dönmez."""
        a, b, d = self.kisi(), self.kisi(ad='Ren'), self.kisi(self.b2, 'Yui'); e = self.etkinlik(b, [d], saat='09:00', bitis='10:30'); self.ver(b, saat='13:00'); self.ver(d, saat='15:00', bitis='16:00', gorunurluk='ozel')
        sor = lambda ben, *k, haric=None: self.h.bos_saatler(ben, {'gun': self.son, 'kim': [anahtar(x) for x in k], 'haric': haric}); r = sor(a, b, d); self.assertEqual(r, {'saatler': ['08:00', '11:00', '12:00', '14:00', '15:00', '16:00', '17:00']})  # gizli görev saati açığa çıkmaz
        self.assertEqual(len(sor(a)['saatler']), 10); self.assertIn('09:00', sor(b, haric=str(e['id']))['saatler']); self.h.etkinlik_yanit(d, str(e['id']), {'yanit': 'ret'}); self.assertIn('09:00', sor(a, d)['saatler'])

    def test_odak_ve_aliskanlik_yalniz_sahibine(self):
        """Amir, yönetici ve ekip arkadaşı görmez ve değiştiremez; geçmişe, işlem kaydına, bildirime ve ekip sayılarına düşmez."""
        a, b = self.kisi(), self.kisi(ad='Ren'); self.ekip({a: 'sahip', b: 'icerik'}); i = self.ver(a, b); o, al, gs = str(uuid4()), str(uuid4()), str(uuid4()); say = lambda t: self.sql('SELECT count(*) FROM aidexa_people.' + t)[0][0]
        once = say('gorev_gecmis'), say('audit'), say('gorev_bildirim'), say('gorev_tanim_gecmis'); b0 = self.surum(i)
        self.h.odak_ekle(b, o, {'dk': 45, 'gorev': i}); self.h.aliskanlik_ekle(b, al, {'ad': 'Gizli alışkanlık'}); self.h.geri_sayim_ekle(b, gs, {'ad': 'Gizli gün', 'tarih': self.son})
        for n in (0, 1, 3): self.h.aliskanlik_gun(b, al, {'gun': (today() - timedelta(days=n)).isoformat(), 'yapildi': True})
        self.assertEqual((say('gorev_gecmis'), say('audit'), say('gorev_bildirim'), say('gorev_tanim_gecmis')), once); self.assertEqual(self.surum(i), b0)
        r = self.h.odak(b); self.assertEqual((r['bugun'], r['toplam'], r['kayit'][0]['baslik'], r['aliskanlik'][0]['seri'], len(r['aliskanlik'][0]['gunler']), r['geri'][0]['ad']), (1, 45, 'Arşiv listesini hazırla', 2, 3, 'Gizli gün'))
        self.assertEqual(self.h.odak(a), {'bugun': 0, 'toplam': 0, 'kayit': [], 'aliskanlik': [], 'geri': []})
        yanit = json.dumps([self.h.liste(a), self.h.tek(a, i), self.h.gecmis(a, i), self.h.ekip_gorevleri(a), self.h.hedefler(a), self.h.bildirimler(a), self.h.secenekler(a), self.h.tanimlar(), self.h.ozet(a), self.h.etkinlikler(a)], default=str, ensure_ascii=False)
        for x in ('Gizli', o, al, gs, '"dk"'): self.assertNotIn(x, yanit)
        for f in (lambda: self.h.aliskanlik_gun(a, al, {'gun': today().isoformat(), 'yapildi': False}), lambda: self.h.aliskanlik_sil(a, al), lambda: self.h.geri_sayim_sil(a, gs)):
            with self.assertRaises(Missing): f()
        for f in (lambda: self.h.odak_ekle(a, o, {'dk': 25, 'gorev': None}), lambda: self.h.aliskanlik_ekle(a, al, {'ad': 'x'}), lambda: self.h.geri_sayim_ekle(a, gs, {'ad': 'x', 'tarih': self.son})):
            with self.assertRaises(Conflict): f()
        with self.assertRaises(Invalid): self.h.odak_ekle(b, str(uuid4()), {'dk': 25, 'gorev': self.ver(a, gorunurluk='ozel')})
        self.yap(a, i, 'duzenle', alanlar={'gorunurluk': 'ozel'}); self.yap(a, i, 'ata', kime=anahtar(a)); self.assertEqual((self.h.odak(b)['kayit'][0]['gorev'], self.h.odak(b)['kayit'][0]['baslik']), (None, ''))  # görevi artık görmüyor
        self.h.aliskanlik_gun(b, al, {'gun': today().isoformat(), 'yapildi': False}); self.assertEqual(self.h.odak(b)['aliskanlik'][0]['seri'], 0); self.h.aliskanlik_sil(b, al); self.h.geri_sayim_sil(b, gs); r = self.h.odak(b); self.assertEqual((r['aliskanlik'], r['geri'], r['toplam']), ([], [], 45))
        self.assertEqual(self.sql('SELECT count(*) FROM aidexa_people.gorev_aliskanlik_gun WHERE aliskanlik=%s', (al,)), [(0,)])

    def kural(self, kuran, dogru, **k):
        i = str(uuid4()); self.h.otomasyon_ekle(kuran, i, {'tur': 'akis', 'ad': 'Deneme akışı', 'tetik': 'durum', 'durum': 'blocked', 'kosul': None, 'deger': None, 'yanlis': None, **k, 'dogru': dogru}); self.addCleanup(self.kural_sil, i); return i
    def kural_sil(self, i): self.sql('UPDATE aidexa_people.gorev_otomasyon SET aktif=false,silindi_at=now() WHERE id=%s', (i,))
    def otolar(self, ben, i): return [x['aciklama'] for x in self.h.gecmis(ben, i)['items'] if x['olay'] == 'otomasyon']

    def test_otomasyon_islemleri(self):
        """Ekrandan yapılan durum değişikliği kuralı çalıştırır; sonuç yanıtta, geçmişte ve bildirimde görünür."""
        a, b, iz = self.kisi(), self.kisi(ad='Ren'), self.kisi(self.b2, 'Mei')
        for x in ('kritik', 'acil', 'bugun', 'bildir', 'izleyen', 'takip'): self.kural(a, x)
        i = self.ver(a, b, izleyenler=[anahtar(iz)], gorunurluk='ozel', birim=self.b1); self.yap(b, i, 'durum', durum='doing'); self.assertEqual(self.otolar(a, i), [])
        r = self.yap(a, i, 'durum', durum='blocked'); self.assertEqual((r['durum'], r['oncelik'], r['acil'], r['version']), ('blocked', 'critical', True, self.surum(i))); self.assertTrue(self.h.tek(b, i)['kisisel']['bugun'])
        self.assertEqual(self.otolar(a, i)[::-1], ['Akış «Deneme akışı»: ' + x for x in ('öncelik Kritik yapıldı', "Acil İşler'e eklendi", 'sorumlunun Bugün listesine eklendi', 'Ren Sato bilgilendirildi', 'izleyenler bilgilendirildi (1 kişi)', 'takip görevi oluşturuldu')])
        self.assertEqual({x['kim'] for x in self.h.gecmis(a, i)['items'] if x['olay'] == 'otomasyon'}, {'AIDEXA'}); self.assertIn('oto_blocked', self.olaylar(b)); self.assertIn('oto_blocked', self.olaylar(iz)); self.assertNotIn('oto_blocked', self.olaylar(a))
        t = [g for g in self.h.liste(a)['items'] if g['baslik'].startswith('Takip: ')]; self.assertEqual([(g['sorumlu']['ad'], g['veren']['key'], g['son'], g['gorunurluk'], g['oncelik']) for g in t], [('Ren Sato', anahtar(a), today() + timedelta(days=1), 'ozel', 'normal')])

    def test_otomasyon_kosul_ve_olusturma(self):
        a, b, d = self.kisi(), self.kisi(ad='Ren'), self.kisi(ad='Yui'); self.kural(a, 'acil', tetik='olustur', durum=None, kosul='sorumlu', deger=anahtar(b), yanlis='kritik'); self.kural(a, 'acil', kosul='oncelik', deger='urgent')
        g = self.h.tek(a, self.ver(a, b)); self.assertEqual((g['acil'], g['oncelik'], g['version']), (True, 'normal', 2)); i = str(uuid4()); self.assertEqual(self.h.olustur(a, i, {'baslik': 'x', 'kime': anahtar(d), 'son': self.son})['version'], 2)
        g = self.h.tek(a, i); self.assertEqual((g['acil'], g['oncelik']), (False, 'critical')); self.assertFalse(self.yap(d, i, 'durum', durum='blocked')['acil'])
        i = self.ver(a, d, oncelik='urgent'); self.sql("UPDATE aidexa_people.staff_task SET priority='high' WHERE id=%s", (i,)); self.assertTrue(self.yap(d, i, 'durum', durum='blocked')['acil'])
        self.assertEqual({o['deger'] for o in self.h.tanimlar()['otomasyon'] if o['kosul'] == 'sorumlu'}, {anahtar(b)}); self.assertNotIn(b, json.dumps(self.h.tanimlar(), default=str))

    def test_otomasyon_kuranin_yetkisini_asmaz(self):
        """Kuran görevi göremiyorsa hiçbir işlem, yalnız görüyorsa değiştiren işlem yapılmaz; Kritik onayı kuralla da atlanamaz; ayrılanın kuralı çalışmaz."""
        a, b, komsu, uzak = self.kisi(), self.kisi(ad='Ren'), self.kisi(ad='Yui'), self.kisi(self.b2, 'Mei')
        for k in (komsu, uzak):
            for x in ('kritik', 'acil', 'bugun', 'takip', 'bildir'): self.kural(k, x)
        i = self.ver(a, b); r = self.yap(a, i, 'durum', durum='blocked'); self.assertEqual((r['oncelik'], r['acil'], self.h.tek(b, i)['kisisel']['bugun']), ('normal', False, False)); self.assertEqual(self.otolar(a, i), ['Akış «Deneme akışı»: Ren Sato bilgilendirildi'])  # yalnız görebilen komşunun haberi
        i = self.ver(a, b, gorunurluk='ozel'); self.yap(a, i, 'durum', durum='blocked'); self.assertEqual(self.otolar(a, i), []); self.assertFalse([g for g in self.h.liste(a)['items'] if g['baslik'].startswith('Takip: ')])
        amir, dis = self.kisi(self.b2, 'Haruto'), self.kisi(self.b2, 'Sora'); self.ekip({amir: 'sahip', dis: 'icerik'}); self.kural(a, 'kritik'); i = self.ver(a, dis); self.yap(dis, i, 'kabul'); r = self.yap(dis, i, 'durum', durum='blocked')
        self.assertEqual((r['oncelik'], r['amir_onay']), ('critical', 'bekliyor')); self.assertIn('amir_onayi_bekliyor', self.olaylar(amir))
        self.sql('UPDATE aidexa_people.person SET active=false WHERE subject=%s', (a,)); i = self.ver(b); self.assertEqual(self.yap(b, i, 'durum', durum='blocked')['oncelik'], 'normal')
        with self.assertRaises(Forbidden): self.kural('test-kaydi-yok', 'acil')

    def test_otomasyon_dongusuz(self):
        """Kuralın değişikliği başka kuralı çalıştırmaz; bir kural bir görevden bir takip açar; bir işlemde çalışan kural sayısı sınırlıdır."""
        a = self.kisi(); self.kural(a, 'takip'); self.kural(a, 'takip', tetik='olustur', durum=None); say = lambda: len([g for g in self.h.liste(a)['items'] if g['baslik'].startswith('Takip: ')])
        i = self.ver(a); self.assertEqual(say(), 1); self.yap(a, i, 'durum', durum='blocked'); self.assertEqual(say(), 2); self.yap(a, i, 'durum', durum='doing'); self.yap(a, i, 'durum', durum='blocked'); self.assertEqual(say(), 2)
        t = next(g for g in self.h.liste(a)['items'] if g['baslik'].startswith('Takip: ')); self.yap(a, str(t['id']), 'durum', durum='blocked'); self.assertEqual(say(), 2)
        b = self.kisi(ad='Ren'); [self.kural(a, 'bildir', durum='doing') for _ in range(23)]; i = self.ver(a, b); self.yap(a, i, 'durum', durum='doing'); self.assertEqual(self.olaylar(b).count('oto_doing'), 20)
        self.ayar(kapali_bildirim=['otomasyon']); i = self.ver(a, b); self.yap(a, i, 'durum', durum='doing'); self.assertEqual((self.olaylar(b).count('oto_doing'), [x for x in self.otolar(a, i) if 'bilgilendirildi' in x]), (0, [])); self.ayar()

    def test_otomasyon_ac_kapat_sil(self):
        a, yon = self.kisi(), self.kisi(ad='Yui'); i = str(uuid4()); x = {'tur': 'kural', 'ad': '', 'tetik': 'durum', 'durum': 'blocked', 'kosul': None, 'deger': None, 'dogru': 'acil', 'yanlis': None}; self.h.otomasyon_ekle(a, i, x); self.addCleanup(self.kural_sil, i)
        with self.assertRaises(Conflict): self.h.otomasyon_ekle(a, str(uuid4()), x)
        for y in ({'dogru': 'takip'}, {'tetik': 'olustur'}, {'durum': 'cancelled'}, {'tur': 'akis'}, {'tur': 'akis', 'ad': 'Akış', 'kosul': 'oncelik'}, {'tur': 'akis', 'ad': 'Akış', 'dogru': 'eposta'}, {'tur': 'akis', 'ad': 'Akış', 'dogru': 'webhook'}):
            with self.assertRaises(Invalid, msg=y): self.h.otomasyon_ekle(a, str(uuid4()), {**x, **y})
        self.h.otomasyon_ac(yon, i, {'version': 1, 'aktif': False}); g = self.ver(a); self.assertFalse(self.yap(a, g, 'durum', durum='blocked')['acil'])
        with self.assertRaises(Conflict): self.h.otomasyon_ac(yon, i, {'version': 1, 'aktif': True})
        self.h.otomasyon_ac(yon, i, {'version': 2, 'aktif': True}); self.assertEqual(self.sql('SELECT kuran FROM aidexa_people.gorev_otomasyon WHERE id=%s', (i,)), [(a,)]); g = self.ver(yon); self.assertFalse(self.yap(yon, g, 'durum', durum='blocked')['acil'])  # açan değil, kuran sayılır
        self.h.otomasyon_sil(yon, i, {'version': 3}); g = self.ver(a); self.assertFalse(self.yap(a, g, 'durum', durum='blocked')['acil']); self.assertNotIn(i, {str(o['id']) for o in self.h.tanimlar()['otomasyon']})
        self.assertEqual(self.sql("SELECT count(*) FROM aidexa_people.gorev_tanim_gecmis WHERE konu='otomasyon' AND kayit=%s", (i,)), [(4,)])

    def test_sablon_ve_renkler(self):
        a, b = self.kisi(), self.kisi(ad='Ren'); i = str(uuid4()); d = {'version': None, 'ad': 'Eğitim', 'adimlar': [{'ad': 'Hazırla', 'kim': anahtar(b)}, {'ad': 'Yayınla', 'kim': None}]}; self.h.sablon_yaz('test-admin', i, d)
        al = lambda: next((s for s in self.h.secenekler(a)['sablonlar'] if str(s['id']) == i), None); self.assertEqual((al()['ad'], al()['adimlar']), ('Eğitim', [{'ad': 'Hazırla', 'kim': anahtar(b)}, {'ad': 'Yayınla', 'kim': None}])); self.assertNotIn(b, json.dumps(self.h.secenekler(a), default=str))
        for y, h in (({'ad': ' '}, Invalid), ({'adimlar': []}, Invalid), ({'version': 7}, Conflict)):
            with self.assertRaises(h): self.h.sablon_yaz('test-admin', i, {**d, 'version': 1, **y})
        self.sql('UPDATE aidexa_people.person SET active=false WHERE subject=%s', (b,)); self.assertIsNone(al()['adimlar'][0]['kim']); self.h.sablon_sil('test-admin', i, {'version': 1}); self.assertIsNone(al())
        yuzde = ['#4caf50', '#26c6da', '#7e57c2', '#ef5b3a', '#f2b33d']; r = self.h.tanimlar()['ayar']; self.addCleanup(lambda: self.h.renk_yaz('test-admin', {'version': self.h.tanimlar()['ayar']['version'], 'moduller': {}, 'yuzde': yuzde}))
        self.h.renk_yaz('test-admin', {'version': r['version'], 'moduller': {'arsiv-yonetimi': '#AABBCC'}, 'yuzde': ['#111111', *yuzde[1:]]}); self.assertEqual(self.h.secenekler(a)['renkler'], {'moduller': {'arsiv-yonetimi': '#aabbcc'}, 'yuzde': ['#111111', *yuzde[1:]]})
        self.ayar(); self.assertEqual(self.h.tanimlar()['ayar']['modul_renk'], {'arsiv-yonetimi': '#aabbcc'})  # kural kaydı rengi silmez
        v = self.h.tanimlar()['ayar']['version']
        for y, h in (({'moduller': {'yok': '#aabbcc'}}, Invalid), ({'moduller': {'arsiv-yonetimi': 'kirmizi'}}, Invalid), ({'yuzde': yuzde[:4]}, Invalid), ({'version': 1}, Conflict)):
            with self.assertRaises(h): self.h.renk_yaz('test-admin', {'version': v, 'moduller': {}, 'yuzde': yuzde, **y})

    def test_veritabani_hazir_degil(self):
        """Ayar açık, 086 uygulanmamış: yalnız Görevler "hazır değil" der; eski görev ucu ve portal çalışır."""
        a = self.kisi(); ad = 'takvim_rengi'; self.sql(f'ALTER TABLE aidexa_people.staff_task RENAME COLUMN {ad} TO {ad}_yok'); h = hizmet(self.s)
        try:
            for f in (lambda: h.secenekler(a), lambda: h.liste(a), lambda: h.ozet(a), lambda: h.bildirimler(a)):
                with self.assertRaises(HazirDegil) as e: f()
                self.assertEqual(e.exception.code, 'hazir_degil')
            self.assertTrue(Tasks(self.s).listing(a)); self.assertEqual(self.s.snapshot(a)['status'], 'linked')
        finally: self.sql(f'ALTER TABLE aidexa_people.staff_task RENAME COLUMN {ad}_yok TO {ad}')
        self.assertEqual(h.liste(a)['items'], [])  # değişiklik uygulanınca yeniden başlatma gerekmez

    def test_yineleme(self):
        """Tamamlanınca sıradaki kopya bir kez açılır; onay gerekiyorsa onaydan sonra. Kopyada aşamalar işaretsizdir, hatırlatıcı ve tamamlama notu yoktur."""
        g = lambda n: (today() + timedelta(days=n)).isoformat(); a, b, z = self.kisi(), self.kisi(ad='Ren'), self.kisi(ad='Yui'); self.h = hizmet(self.s, [], self.kasa())
        i = self.ver(a, b, baslangic=g(1), saat='09:00', bitis='10:00', yineleme='ozel:2:hafta', renk='#bae6fd', oncelik='urgent', acil=True, izleyenler=[anahtar(z)], asamalar=[{'ad': 'Say', 'kim': anahtar(z)}, {'ad': 'Yaz'}]); d, bag = str(uuid4()), str(uuid4())
        self.h.dosya_ekle(b, i, d, {'ad': 'Liste.pdf', 'icerik': O.b64(O.pdf())}); self.h.dosya_ekle(b, i, bag, {'baglanti': 'https://ornek.test/a'}); self.h.kisisel(b, i, {'hatirlatici': g(2) + 'T08:30'}); self.yap(z, i, 'asama', asama=str(self.h.tek(b, i)['asamalar'][0]['id']), bitti=True)
        r = self.yap(b, i, 'durum', durum='done', **{'not': 'Bitti'}); self.assertEqual(r['durum'], 'review'); self.assertNotIn('tekrar', r)
        t = self.yap(a, i, 'onayla')['tekrar']; self.assertEqual((str(t['son']), str(t['baslangic']), t['saat'], t['bitis'], t['durum'], t['yineleme'], t['renk'], t['oncelik'], t['acil'], t['not']), (g(17), g(15), '09:00', '10:00', 'new', 'ozel:2:hafta', '#bae6fd', 'urgent', True, ''))
        self.assertEqual((t['veren']['key'], t['sorumlu']['key'], [(x['ad'], x['bitti']) for x in t['asamalar']], t['asamalar'][0]['sorumlu']['key'], [x['key'] for x in t['izleyenler']]), (anahtar(a), anahtar(b), [('Say', False), ('Yaz', False)], anahtar(z), [anahtar(z)])); self.assertIsNone(self.h.tek(b, t['id'])['kisisel']['hatirlatici'])
        l = self.h.dosyalar(b, str(t['id']))['items']; self.assertEqual(sorted(x['ad'] for x in l), ['Liste.pdf', 'https://ornek.test/a']); self.assertEqual(self.h.dosya_indir(b, str(t['id']), str(next(x['id'] for x in l if not x['baglanti'])))[2], O.pdf()); self.assertEqual(len(self.h.dosyalar(b, i)['items']), 2)
        self.yap(a, i, 'durum', durum='new'); self.assertNotIn('tekrar', self.yap(a, i, 'durum', durum='done')); self.assertEqual(self.sql('SELECT count(*) FROM aidexa_people.staff_task WHERE tekrar_kaynagi=%s', (i,))[0][0], 1)  # yeniden tamamlanınca ikinci kopya açılmaz
        self.assertEqual(self.h.gecmis(a, str(t['id']))['items'][-1]['aciklama'], 'Yinelenen görevin sıradaki kopyası'); n = self.surum(str(t['id'])); self.assertEqual(self.h.toplu(a, {'islem': 'durum', 'durum': 'done', 'kayitlar': [{'id': str(t['id']), 'version': n}]})['items'][0]['tekrar']['son'].isoformat(), g(31))
        i = self.ver(a, yineleme='gun'); self.sql('UPDATE aidexa_people.staff_task SET due=%s WHERE id=%s', (g(-4), i)); self.assertEqual(str(self.yap(a, i, 'durum', durum='done')['tekrar']['son']), g(0))  # geciken görevin kopyası geçmişte açılmaz
        i = self.ver(a, yineleme='ay'); self.sql("UPDATE aidexa_people.staff_task SET due='2090-01-31' WHERE id=%s", (i,)); t = self.yap(a, i, 'durum', durum='done')['tekrar']; self.assertEqual(str(t['son']), '2090-02-28'); self.assertEqual(str(self.yap(a, str(t['id']), 'durum', durum='done')['tekrar']['son']), '2090-03-31')
        i = self.ver(a, yineleme='hafta'); self.yap(a, i, 'cop'); self.yap(a, i, 'geri_al'); self.yap(a, i, 'duzenle', alanlar={'yineleme': ''}); self.assertNotIn('tekrar', self.yap(a, i, 'durum', durum='done'))

    def test_hatirlatici(self):
        """Yalnız kuran kişiye, zamanı gelince bir kez; bitmiş görevde ve kapatılmış türde çıkmaz."""
        a, b = self.kisi(), self.kisi(ad='Ren'); i = self.ver(a, b); self.h.okundu(b, {'idler': None}); zaman = self.son + 'T08:30'; self.h.kisisel(b, i, {'hatirlatici': zaman}); self.assertEqual((self.h.tek(b, i)['kisisel']['hatirlatici'], self.h.tek(a, i)['kisisel']['hatirlatici']), (zaman, None)); self.assertNotIn('hatirlatici', self.olaylar(b))
        with self.assertRaises(Invalid): self.h.kisisel(b, i, {'hatirlatici': '2020-01-01T10:00'})
        gecir = lambda dk: self.sql("UPDATE aidexa_people.gorev_kisisel SET hatirlatici=now()-%s*interval '1 minute' WHERE gorev=%s AND kisi=%s", (dk, i, b))
        gecir(5); self.assertEqual(self.h.liste(b)['okunmamis'], 1); self.assertEqual(self.olaylar(b).count('hatirlatici'), 1); self.assertEqual(self.olaylar(b).count('hatirlatici'), 1); self.assertNotIn('hatirlatici', self.olaylar(a))
        gecir(2); self.assertEqual(self.olaylar(b).count('hatirlatici'), 2); self.ayar(kapali_bildirim=['hatirlatici']); self.assertNotIn('hatirlatici', self.olaylar(b)); self.ayar()
        self.h.kisisel(b, i, {'hatirlatici': None}); self.assertIsNone(self.h.tek(b, i)['kisisel']['hatirlatici']); gecir(1); self.yap(a, i, 'durum', durum='done'); self.assertEqual(self.olaylar(b).count('hatirlatici'), 2)

    def test_gecmis_silinmez(self):
        a, b = self.kisi(), self.kisi(); i = self.ver(a, b); self.yap(b, i, 'duzenle', alanlar={'aciklama': 'Gizli metin'})
        self.assertNotIn('Gizli metin', json.dumps(self.h.gecmis(a, i), default=str))
        for dsn in (DSN, os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']):
            for tablo in ('gorev_gecmis', 'gorev_tanim_gecmis'):
                for q in ("UPDATE aidexa_people.{} SET kim='x'", 'DELETE FROM aidexa_people.{}', 'TRUNCATE aidexa_people.{}'):
                    with self.subTest(q=q, tablo=tablo), self.assertRaises(psycopg.Error), psycopg.connect(dsn) as c: c.execute(q.format(tablo))
        self.sql('DELETE FROM aidexa_people.person WHERE subject=%s', (b,)); self.assertEqual(self.sql('SELECT olay FROM aidexa_people.gorev_gecmis WHERE gorev=%s ORDER BY id', (i,)), [('olusturuldu',), ('duzenle',), ('kayit_silindi',)])

    def test_eski_ekran_gecmise_yazar(self):
        a, b = self.kisi(), self.kisi(); i = str(uuid4()); t = Tasks(self.s); t.create(a, i, dict(to=anahtar(b), title='Eski', description='', due=None, priority='high')); t.act(b, i, dict(version=1, action='finish', note='Tamam'))
        self.assertEqual(self.sql('SELECT kim,olay FROM aidexa_people.gorev_gecmis WHERE gorev=%s ORDER BY id', (i,)), [(a, 'olusturuldu'), (b, 'durum')])
        r = self.h.tek(b, i); self.assertEqual((r['oncelik'], r['durum'], str(r['birim']), r['gorunurluk'], r['veren']['key']), ('high', 'done', self.b1, 'ozel', anahtar(a))); self.assertFalse(self.gorur(self.kisi(), i, 'biten'))

    def test_ise_baslatma_gorevi(self):
        a, b, yeni = self.kisi(), self.kisi(), self.kisi(); i = str(uuid4()); plan = [dict(id='s1')]
        self.sql("INSERT INTO aidexa_people.onboarding_plan(subject,start_date,hazard,created_by,steps) VALUES(%s,'2026-12-01','low',%s,%s)", (yeni, a, json.dumps(plan)))
        self.sql("INSERT INTO aidexa_people.staff_task(id,assignee,creator,title,priority) VALUES(%s,%s,%s,'Zimmet hazırla','high')", (i, b, a)); self.sql("INSERT INTO aidexa_people.onboarding_task(task_id,plan,step_id,recipient,session) VALUES(%s,%s,'s1',%s,false)", (i, yeni, b))
        with mock.patch('aidexa_people.gorevler.aidexa.task_changed') as degisti: r = self.yap(b, i, 'durum', durum='done')
        self.assertEqual((r['durum'], r['ise_baslatma'], r['yapabilir']), ('done', True, ['arsiv', 'durum'])); self.assertEqual((degisti.call_args[0][2], degisti.call_args[0][3]['plan'], degisti.call_args[0][4]), (b, yeni, 'done'))
        for k, d in (('ata', {'kime': anahtar(a)}), ('duzenle', {'alanlar': {'baslik': 'x'}})):
            with self.assertRaises(Forbidden): self.yap(b, i, k, **d)
        with self.assertRaises(Invalid): self.yap(b, i, 'durum', durum='blocked')
        self.yap(b, i, 'arsiv'); self.sql("UPDATE aidexa_people.staff_task SET status='new' WHERE id=%s", (i,)); self.assertTrue(self.gorur(b, i))  # plan yeniden gönderirse görev arşivde kalmaz

    # Bağımsız inceleme bulguları (28.12.2026)
    def bitir(self, ben, i): return self.yap(ben, i, 'durum', durum='done')['durum']
    def ortam(self, sub, deger='1', roller=('portal-access',)):
        """Gerçek adresler: oturumdaki kişinin istekleri."""
        import time
        from flask import Flask
        from aidexa_people.api import register
        app = Flask('t'); app.secret_key = 'x' * 32
        with mock.patch.dict(os.environ, {'AIDEXA_GOREVLER_YENI': deger}): register(app, self.s, lambda: list(roller), lambda: dict(active=True, sub=sub, acr='2', auth_time=time.time()), lambda s: True, '2', public_origin='https://portal.test', catalog=[])
        c = app.test_client(); b = {'Origin': 'https://portal.test', 'X-CSRF-Token': 'c' * 32}
        with c.session_transaction() as s: s.update(sub=sub, access_token='t', csrf='c' * 32)
        def iste(yontem, yol, govde=None): r = c.open('/panel/people-v1' + yol, method=yontem, headers=b, **({} if govde is None else {'json': govde})); return r.status_code, r.get_json()
        return iste

    def test_eski_uclar_yeni_kurallardan_gecer(self):
        """Bayrak açıkken eski yazma uçları da kabul, amir ve tamamlama onayını bekler; kapalıyken bugünkü gibidir."""
        a, b, m = self.kisi(), self.kisi(self.b2, 'Ren'), self.kisi(self.b2, 'Yui'); self.ekip({m: 'sahip', b: 'icerik'}); A, B = self.ortam(a), self.ortam(b); i = str(uuid4())
        yeni = lambda **k: dict(dict(to=anahtar(b), title='Eski uçtan', description='bir\niki', due=self.son, priority='high'), **k); act = lambda s, i, ad, notu=None: s('PATCH', '/me/tasks/' + i, dict(version=self.surum(i), action=ad, note=notu))
        d, r = A('PUT', '/me/tasks/' + i, yeni()); self.assertEqual((d, r['id'], r['version']), (200, i, self.surum(i))); self.assertEqual(self.durum(i)[2], 'bekliyor'); self.assertEqual(self.olaylar(b), ['kabul_bekliyor'])
        self.assertEqual((self.h.tek(b, i)['gorunurluk'], self.h.tek(b, i)['aciklama']), ('ozel', 'bir\niki'))
        for k in ('start', 'finish'): d, r = act(B, i, k); self.assertEqual((d, 'Kabul' in r['error']), (409, True))
        self.yap(a, i, 'duzenle', alanlar={'oncelik': 'critical'}); self.yap(b, i, 'kabul'); self.assertEqual(act(B, i, 'finish')[0], 409); self.yap(m, i, 'amir_onay')
        self.assertEqual(act(B, i, 'start')[1]['status'], 'doing'); d, r = act(B, i, 'finish', 'Tamam'); self.assertEqual((d, r), (200, {'id': i, 'status': 'review', 'version': self.surum(i)})); self.assertEqual(self.durum(i)[0], 'review')
        self.assertEqual({x['status'] for x in B('GET', '/me/tasks')[1]['mine']}, {'review'}); self.yap(a, i, 'onayla'); self.assertEqual(act(B, i, 'reopen')[1]['status'], 'doing'); self.assertEqual(act(B, i, 'cancel')[0], 403); self.assertEqual(act(A, i, 'cancel')[1]['status'], 'cancelled')
        self.assertEqual(B('PATCH', '/me/tasks/' + i, dict(version=1, action='x', note=None))[0], 400); self.assertEqual(self.ortam(self.kisi())('PATCH', '/me/tasks/' + i, dict(version=1, action='start', note=None))[0], 404)
        self.assertEqual(A('PUT', '/me/tasks/' + str(uuid4()), yeni(due=None))[0], 400)  # kurum kuralı: son tarih zorunlu
        j = str(uuid4()); self.assertEqual(A('PUT', '/me/tasks/' + j, yeni(to=None))[0], 200); self.assertEqual(act(A, j, 'finish')[1]['status'], 'done')
        k = str(uuid4()); E, F = self.ortam(a, ''), self.ortam(b, ''); self.assertEqual(E('PUT', '/me/tasks/' + k, yeni(due=None))[1], {'id': k, 'version': 1}); self.assertEqual(act(F, k, 'finish')[1]['status'], 'done'); self.assertEqual(self.durum(k)[2], '')

    def test_eski_uctan_ise_baslatma(self):
        a, b, yeni = self.kisi(), self.kisi(self.b2), self.kisi(); i = str(uuid4()); self.sql("INSERT INTO aidexa_people.onboarding_plan(subject,start_date,hazard,created_by,steps) VALUES(%s,'2026-12-01','low',%s,'[{\"id\":\"s1\"}]')", (yeni, a))
        self.sql("INSERT INTO aidexa_people.staff_task(id,assignee,creator,title,priority) VALUES(%s,%s,%s,'Zimmet hazırla','high')", (i, b, a)); self.sql("INSERT INTO aidexa_people.onboarding_task(task_id,plan,step_id,recipient,session) VALUES(%s,%s,'s1',%s,false)", (i, yeni, b))
        with mock.patch('aidexa_people.gorevler.aidexa.task_changed') as degisti: d, r = self.ortam(b)('PATCH', '/me/tasks/' + i, dict(version=1, action='finish', note=None))
        self.assertEqual((d, r['status'], degisti.call_args[0][4]), (200, 'done', 'done'))

    def test_ayni_birimde_devir_onaylari_silmez(self):
        a, b, d, m, e = self.kisi(), self.kisi(self.b2, 'Ren'), self.kisi(self.b2, 'Yui'), self.kisi(self.b2, 'Mei'), self.kisi(self.b2, 'Sora'); self.ekip({m: 'sahip', b: 'icerik', d: 'icerik'})
        i = self.ver(a, b, oncelik='critical'); self.yap(b, i, 'ata', kime=anahtar(d)); self.assertEqual(self.durum(i)[1:5], (d, 'bekliyor', 'bekliyor', a)); self.assertTrue(self.h.tek(d, i)['disaridan'])
        self.assertIn('kabul_bekliyor', self.olaylar(d)); self.assertEqual(self.olaylar(m).count('amir_onayi_bekliyor'), 2)
        with self.assertRaises(Conflict): self.bitir(d, i)
        self.yap(d, i, 'kabul')
        with self.assertRaises(Conflict): self.yap(d, i, 'ata', kime=anahtar(e))  # amiri olmayana verilerek amir onayı atlanamaz
        self.yap(m, i, 'amir_onay'); self.yap(d, i, 'ata', kime=anahtar(b)); self.assertEqual(self.durum(i)[3:5], ('onay', a)); self.assertTrue(self.h.tek(b, i)['disaridan'])
        # Kabul edilmiş Normal görev birim içinde el değiştirince de dışarıdan gelmiş sayılır: sonradan Kritik yapılırsa amir onayı istenir.
        i = self.ver(a, b); self.yap(b, i, 'kabul'); self.yap(b, i, 'ata', kime=anahtar(d)); self.assertEqual(self.durum(i)[2], ''); self.yap(a, i, 'duzenle', alanlar={'oncelik': 'critical'}); self.assertEqual(self.durum(i)[3], 'bekliyor')

    def test_zincirde_kimse_kendi_isini_onaylamaz(self):
        """A→B→C→B, A→B→C→D→B ve geri çevirme: görev önceki kişiye dönünce önceki veren geri gelir."""
        b3 = self.birim('Yayın Birimi'); a, b, c, d = self.kisi(), self.kisi(self.b2, 'Ren'), self.kisi(b3, 'Yui'), self.kisi(self.birim('Bilgi Birimi'), 'Mei'); kur = lambda: (i := self.ver(a, b), self.yap(b, i, 'kabul'))[0]; ata = lambda ben, i, k: self.yap(ben, i, 'ata', kime=anahtar(k))
        def bitmez(i, onaylayan=a): self.assertEqual(self.durum(i)[1:5:3], (b, onaylayan)); self.assertEqual(self.bitir(b, i), 'review'); self.assertNotIn('onayla', self.h.tek(b, i)['yapabilir']); self.assertEqual(self.yap(onaylayan, i, 'onayla')['durum'], 'done')
        i = kur(); ata(b, i, c); self.assertEqual(self.durum(i)[4], b); ata(b, i, b); bitmez(i)                      # verip hemen kendine alır
        i = kur(); ata(b, i, c); self.yap(c, i, 'kabul_ret', gerekce='Bizim değil'); bitmez(i)                        # geri çevrilir
        i = kur(); ata(b, i, c); self.yap(c, i, 'kabul'); ata(c, i, b); bitmez(i)                                      # A→B→C→B
        i = kur(); ata(b, i, c); ata(c, i, d); self.assertEqual(self.durum(i)[4], c); ata(d, i, b); bitmez(i)          # A→B→C→D→B
        i = kur(); ata(b, i, c); ata(c, i, d); self.yap(d, i, 'kabul_ret', gerekce='x'); self.assertEqual(self.durum(i)[1:5:3], (c, b)); self.yap(c, i, 'ata', kime=anahtar(b)); bitmez(i)
        i = kur(); [(ata(b, i, c), ata(b, i, b)) for _ in range(3)]; bitmez(i); self.assertEqual(self.sql('SELECT count(*) FROM aidexa_people.gorev_onceki_veren WHERE gorev=%s', (i,)), [(0,)])
        i = kur(); ata(b, i, c); ata(c, i, a); self.assertEqual(self.durum(i)[1:5], (a, '', '', a)); self.assertEqual(self.bitir(a, i), 'done')  # kendi görevi kendine döndü
        # Aracı veren, işi alan kişi bitirmeden görevi kendisi kapatamaz; alan bitirince onaylar.
        i = kur(); ata(b, i, c); self.yap(c, i, 'kabul')
        with self.assertRaises(Conflict): self.bitir(b, i)
        self.assertEqual(self.bitir(c, i), 'review'); self.assertEqual(self.yap(b, i, 'onayla')['durum'], 'done')
        # Ekip amiri başkasının görevini kendi adına verip geri alınca da asıl veren onaylar.
        m = self.kisi(self.b2, 'Sora'); self.ekip({m: 'sahip', b: 'icerik'}); i = kur(); ata(m, i, c); self.assertEqual(self.durum(i)[4], m); self.yap(c, i, 'kabul_ret', gerekce='x'); self.assertEqual(self.durum(i)[1:5:3], (m, a)); self.assertEqual(self.bitir(m, i), 'review')
        # Yinelenen görevin kopyası zinciri taşır.
        i = self.ver(a, b, yineleme='gun'); self.yap(b, i, 'kabul'); ata(b, i, c); self.yap(c, i, 'kabul'); self.bitir(c, i); j = str(self.yap(b, i, 'onayla')['tekrar']['id']); ata(b, j, b); bitmez(j)

    def test_zincirde_kritik_onay_kaybolmaz(self):
        a, b, c, m = self.kisi(), self.kisi(self.b2, 'Ren'), self.kisi(self.birim('Yayın Birimi'), 'Yui'), self.kisi(self.b2, 'Mei'); self.ekip({m: 'sahip', b: 'icerik'}); i = self.ver(a, b, oncelik='critical'); self.yap(b, i, 'kabul')
        self.yap(b, i, 'ata', kime=anahtar(c)); self.yap(b, i, 'ata', kime=anahtar(b)); self.assertEqual(self.durum(i)[1:5], (b, 'kabul', 'bekliyor', a)); self.assertTrue(self.h.tek(b, i)['disaridan'])
        with self.assertRaises(Conflict): self.bitir(b, i)

    def test_karsilikli_islemde_kilitlenme_yok(self):
        """İki kişi aynı anda birbirine iş yazar: biri ötekinin personel satırını beklemez."""
        a, b = self.kisi(), self.kisi(ad='Ren'); k = self.h.kapi
        with self.s.tx() as c1, self.s.tx() as c2:
            for c in (c1, c2): c.execute("SET LOCAL lock_timeout='800ms'")
            k.kisiyi_kilitle(c1, a); k.kisiyi_kilitle(c2, b); q = "INSERT INTO aidexa_people.staff_task(id,assignee,creator,title) VALUES(%s,%s,%s,'x')"; c1.execute(q, (uuid4(), b, a)); c2.execute(q, (uuid4(), a, b)); c1.rollback(); c2.rollback()
        with self.s.tx() as c1, self.assertRaises(psycopg.errors.LockNotAvailable), self.s.tx() as c2: k.kisiyi_kilitle(c1, a); c2.execute("SET LOCAL lock_timeout='300ms'"); k.kisiyi_kilitle(c2, a)  # aynı kişinin iki isteği sırada kalır
        for f, sub in ((Missing, 'test-yok'), (Forbidden, self.kisi())):
            if f is Forbidden: self.sql('UPDATE aidexa_people.person SET active=false WHERE subject=%s', (sub,))
            with self.assertRaises(f), self.s.tx() as c: k.kisiyi_kilitle(c, sub)

    def test_toplu_islemde_veritabani_hatasi_tek_gorevde_kalir(self):
        a = self.kisi(); l = [self.ver(a) for _ in range(3)]; asil = self.h.islem
        def islem(ben, i, d):
            if str(i) == l[1]: raise psycopg.errors.DeadlockDetected('deadlock detected')
            return asil(ben, i, d)
        with mock.patch.object(self.h, 'islem', islem): r = self.h.toplu(a, {'islem': 'durum', 'durum': 'doing', 'kayitlar': [{'id': i, 'version': self.surum(i)} for i in l]})
        self.assertEqual(([str(x['id']) for x in r['items']], [str(x['id']) for x in r['kalan']]), ([l[0], l[2]], [l[1]])); self.assertNotIn('deadlock', r['kalan'][0]['neden'])

    def test_bayrak_kapatilinca_gorev_kilitlenmez(self):
        a, b = self.kisi(), self.kisi(ad='Ren'); t = Tasks(self.s); act = lambda k, i, ad: t.act(k, i, dict(version=self.surum(i), action=ad, note=None))['status']; i, j, k, n = (self.ver(a, b, oncelik=x) for x in ('critical', 'low', 'normal', 'normal'))
        for x in (i, k): self.bitir(b, x)
        for x in (j, n): self.yap(b, x, 'durum', durum='blocked')
        self.assertEqual({(x['status'], x['priority']) for x in t.listing(b)['mine']}, {('review', 'critical'), ('blocked', 'low'), ('review', 'normal'), ('blocked', 'normal')})
        with self.s.tx() as c: from aidexa_people import tasks as T; self.assertEqual((T.open_count(c, b), len(T.notices(c, b))), (4, 4))
        self.assertEqual((act(b, i, 'finish'), act(b, j, 'start'), act(b, j, 'finish'), act(b, k, 'start'), act(a, n, 'cancel')), ('done', 'doing', 'done', 'doing', 'cancelled'))

    def test_cikarilan_davetli_sonraki_bilgiyi_gormez(self):
        a, b, d = self.kisi(), self.kisi(ad='Ren'), self.kisi(ad='Yui'); i = str(self.etkinlik(a, [b, d])['id']); self.etkinlik(a, [d], i, 1, baslik='Gizli yeni ad', saat='15:00', bitis='16:00'); bak = lambda k, olay: next((x['baslik'], x['gun'].isoformat(), x['saat']) for x in self.h.bildirimler(k)['items'] if x['olay'] == olay)
        self.assertEqual(bak(b, 'davet_cikarildi'), ('Saha toplantısı', self.son, '09:00')); self.etkinlik(a, [d], i, 2, baslik='Üçüncü ad', saat='17:00', bitis='18:00', gun=(today() + timedelta(days=9)).isoformat()); self.assertEqual(bak(b, 'davet_cikarildi'), ('Saha toplantısı', self.son, '09:00'))
        self.assertNotIn('ncü ad', json.dumps(self.h.bildirimler(b), default=str)); self.assertEqual(bak(d, 'davet')[0], 'Üçüncü ad'); self.h.etkinlik_sil(a, i, {'version': 3}); self.assertEqual(bak(d, 'davet_iptal')[0], 'Üçüncü ad')

    def test_gecmiste_gorulemeyen_hedef_adi_yok(self):
        a, b, m = self.kisi(), self.kisi(ad='Ren'), self.kisi(); self.ekip({m: 'sahip', a: 'icerik'}); h, h2 = str(uuid4()), str(uuid4()); [self.h.hedef_ekle(a, x, {'ad': ad, 'bitis': self.son, 'kim': None}) for x, ad in ((h, 'Gizli hedef'), (h2, 'Açık hedef'))]
        i = self.ver(a, b); [self.yap(a, i, 'duzenle', alanlar={'hedef': x}) for x in (h, h2)]; al = lambda k: [x['degisen']['hedef'] for x in self.h.gecmis(k, i)['items'] if 'hedef' in x['degisen']]
        self.assertEqual(al(a), [['Gizli hedef', 'Açık hedef'], [None, 'Gizli hedef']]); r = al(b); self.assertNotIn('Gizli hedef', json.dumps(r)); self.assertEqual((r[0][1], r[1]), ('Açık hedef', [None, 'Görme yetkiniz olmayan bir hedef']))
        self.h.hedef_sil(a, h); self.assertEqual(al(m if self.gorur(m, i) else a)[1], [None, 'Gizli hedef'])

    def test_bitmisken_kritik_yapilan_gorev(self):
        a, b, m = self.kisi(), self.kisi(self.b2, 'Ren'), self.kisi(self.b2, 'Yui'); self.ekip({m: 'sahip', b: 'icerik'}); i = self.ver(a, b); self.yap(b, i, 'kabul'); self.bitir(b, i); self.yap(a, i, 'onayla'); self.yap(a, i, 'duzenle', alanlar={'oncelik': 'critical'}); self.assertEqual(self.durum(i)[3], '')
        self.yap(b, i, 'durum', durum='doing'); self.assertEqual(self.durum(i)[3], 'bekliyor'); self.assertIn('amir_onayi_bekliyor', self.olaylar(m))
        with self.assertRaises(Conflict): self.bitir(b, i)
        self.yap(m, i, 'amir_onay'); self.bitir(b, i); self.yap(a, i, 'onayla'); self.yap(b, i, 'durum', durum='doing'); self.assertEqual(self.durum(i)[3], 'onay')  # verilmiş onay yeniden istenmez
        i = self.ver(a, b); self.yap(b, i, 'kabul'); self.bitir(b, i); self.yap(a, i, 'duzenle', alanlar={'oncelik': 'critical'}); self.yap(a, i, 'geri_gonder', gerekce='Eksik'); self.assertEqual(self.durum(i)[3], 'bekliyor')

    def test_bos_saat_takvimin_kitlesini_kullanir(self):
        """Herkese ve üst birime (alt birimlerle) açılan etkinlik de dolu sayılır; ölçüt takvimin kendisiyle aynıdır."""
        ust = self.birim('Üst Birim'); alt = str(uuid4()); self.sql('INSERT INTO aidexa_people.units(id,code,name,parent_id) VALUES(%s,%s,%s,%s)', (alt, 'T' + alt[:8].upper(), 'Alt Birim', ust)); a, b = self.kisi(), self.kisi(alt, 'Ren'); s = CalendarService(self.s); gun = (today() + timedelta(days=40)).isoformat()
        def ekle(saat, **k):
            i = str(uuid4()); self.addCleanup(self.sql, 'DELETE FROM aidexa_people.calendar_entry WHERE id=%s', (i,)); s.put('test-admin', i, dict(dict(kind='event', title='Gizli ad', starts=gun, ends=gun, half_day=False, source='x', active=True, version=None, start_time=saat + ':00', end_time=saat + ':30'), **k)); return i
        l = {ekle('08'): 8, ekle('09', audience_units=[ust], include_descendants=True): 9, ekle('10', audience_units=[ust]): 10, ekle('11', audience_unit=alt): 11, ekle('12', audience_subject=b): 12, ekle('13', audience_subjects=[b]): 13}
        sor = lambda ben, *k, haric=None: self.h.bos_saatler(ben, {'gun': gun, 'kim': [anahtar(x) for x in k], 'haric': haric})
        for kim in (a, b): gorunen = self.takvim(kim); self.assertEqual(sor(kim), {'saatler': [f'{n:02d}:00' for n in range(8, 18) if n not in {l[i] for i in gorunen if i in l}]})
        r = sor(a, b); self.assertEqual(r, {'saatler': ['10:00', '14:00', '15:00', '16:00', '17:00']}); e = self.etkinlik(b, [], gun=gun, saat='14:00', bitis='15:00')
        self.assertNotIn('14:00', sor(a, b, haric=str(e['id']))['saatler']); self.assertIn('14:00', sor(b, haric=str(e['id']))['saatler'])  # başkasının etkinliği hariç tutularak yoklanamaz

    def test_dosya_toplam_siniri(self):
        from aidexa_people.gorevler import kurallar as K
        a = self.kisi(); i = self.ver(a); toplam = getattr(K, 'DOSYA_TOPLAM', 60)
        self.sql("INSERT INTO aidexa_people.gorev_dosya(id,gorev,baglanti,ekleyen,kaldirildi_at) SELECT gen_random_uuid(),%s,'https://ornek.test/'||n,%s,now() FROM generate_series(1,%s) n", (i, a, toplam - 1)); ekle = lambda: self.h.dosya_ekle(a, i, str(uuid4()), {'baglanti': 'https://ornek.test'}); ekle()
        with self.assertRaises(Conflict) as e: ekle()
        self.assertIn('kaldırılan', str(e.exception)); self.assertEqual(self.sql('SELECT count(*) FROM aidexa_people.gorev_dosya WHERE gorev=%s', (i,)), [(toplam,)])

    def test_ozel_donemin_gecmisi_calismaya_acilinca_gizli_kalir(self):
        a, b, iz, komsu = self.kisi(), self.kisi(ad='Ren'), self.kisi(ad='Izuna'), self.kisi(ad='Mei'); i = self.ver(a, b, gorunurluk='ozel', baslik='Gizli ilk ad'); self.yap(a, i, 'izleyenler', izleyenler=[anahtar(iz)]); self.yap(a, i, 'duzenle', alanlar={'baslik': 'Gizli ikinci ad'}); self.yap(a, i, 'izleyenler', izleyenler=[])
        self.yap(a, i, 'duzenle', alanlar={'gorunurluk': 'calisma', 'baslik': 'Açık ad'}); self.yap(a, i, 'duzenle', alanlar={'baslik': 'Açık yeni ad'}); r = self.h.gecmis(komsu, i)['items']; self.assertNotRegex(json.dumps(r, default=str, ensure_ascii=False), 'Gizli|Izuna'); self.assertEqual([x['degisen'] for x in r], [{'title': ['Açık ad', 'Açık yeni ad']}, {'gorunurluk': ['ozel', 'calisma']}])
        for k in (a, b): self.assertEqual(len(self.h.gecmis(k, i)['items']), 6); self.assertIn('Gizli ilk ad', json.dumps(self.h.gecmis(k, i), default=str, ensure_ascii=False))
        j = self.ver(a, b); self.assertEqual(len(self.h.gecmis(komsu, j)['items']), 1)

    def test_vekil_gorevlerde_ek_yetki_almaz(self):
        """Vekâlet Görevler'de hiçbir görünürlük ya da onay hakkı vermez; vekil yalnız kendi görevlerini görür."""
        from aidexa_people.delegations import Delegations
        a, asil, vekil, dis = self.kisi(self.b1), self.kisi(self.b2, 'Ren'), self.kisi(self.birim('Yayın Birimi'), 'Yui'), self.kisi(self.b2, 'Mei'); self.ekip({asil: 'sahip', dis: 'icerik'}); once = self.ver(a, asil); kritik = self.ver(a, dis, oncelik='critical'); biten = self.ver(asil, dis); self.bitir(dis, biten)
        Delegations(self.s).create('test-admin', str(uuid4()), dict(principal=asil, deputy=vekil, reason='other', starts=today().isoformat(), ends=self.son)); V = self.ortam(vekil); self.assertEqual(V('GET', '/gorevler')[1]['items'], []); self.assertEqual(V('GET', '/me/tasks')[1], {'mine': [], 'given': []})
        for i, ek in ((once, {'islem': 'kabul'}), (kritik, {'islem': 'amir_onay'}), (biten, {'islem': 'onayla'})):
            self.assertEqual(V('PATCH', '/gorevler/kayit/' + i, {'version': self.surum(i), **ek})[0], 404); self.assertEqual(V('GET', f'/gorevler/kayit/{i}/gecmis')[0], 404)
        self.assertEqual(V('GET', '/gorevler/ekip')[1]['ekipler'], []); self.assertEqual(self.h.bildirimler(vekil)['items'], [])

    # İkinci bağımsız inceleme bulguları (29.12.2026)
    def test_baska_birimin_amir_onayi_tasinmaz(self):
        """A→Ren (Kritik), sonra başka birimden Dan'a; Dan'ın amiri onaylar, görev Ren'e döner: Ren'in amiri yine onaylamalıdır."""
        b3 = self.birim('Yayın Birimi'); a, ren, dan, m2, m3 = self.kisi(), self.kisi(self.b2, 'Ren'), self.kisi(b3, 'Dan'), self.kisi(self.b2, 'Yui'), self.kisi(b3, 'Mei'); self.ekip({m2: 'sahip', ren: 'icerik'}); self.ekip({m3: 'sahip', dan: 'icerik'})
        i = self.ver(a, ren, oncelik='critical'); self.yap(ren, i, 'kabul'); self.yap(a, i, 'ata', kime=anahtar(dan)); self.yap(dan, i, 'kabul'); self.yap(m3, i, 'amir_onay'); self.yap(a, i, 'ata', kime=anahtar(ren)); self.assertEqual(self.durum(i)[1:5], (ren, 'kabul', 'bekliyor', a))
        with self.assertRaises(Conflict): self.bitir(ren, i)
        self.yap(m2, i, 'amir_onay'); self.assertEqual(self.bitir(ren, i), 'review')

    def test_veren_kendi_birimine_cevirince_onay_istenmez(self):
        a, komsu, ren = self.kisi(), self.kisi(ad='Dan'), self.kisi(self.b2, 'Ren'); m1, m2 = self.kisi(ad='Yui'), self.kisi(self.b2, 'Mei'); self.ekip({m1: 'sahip', komsu: 'icerik'}); self.ekip({m2: 'sahip', ren: 'icerik'})
        for onayli in (False, True):
            i = self.ver(a, ren, oncelik='critical')
            if onayli: self.yap(ren, i, 'kabul'); self.yap(m2, i, 'amir_onay')
            self.yap(a, i, 'ata', kime=anahtar(komsu)); self.assertEqual(self.durum(i)[1:5], (komsu, '', '', a)); self.assertFalse(self.h.tek(komsu, i)['disaridan']); self.assertEqual(self.yap(komsu, i, 'durum', durum='doing')['durum'], 'doing')

    def test_geri_cevrilen_kritik_gorev_amir_onayi_ister(self):
        """Normal görev Can'dayken Kritik yapılıp geri çevrilirse Ren'in amiri onaylar; ilk verene dönerse onay istenmez."""
        a, ren, can, m = self.kisi(), self.kisi(self.b2, 'Ren'), self.kisi(self.birim('Yayın Birimi'), 'Can'), self.kisi(self.b2, 'Yui'); self.ekip({m: 'sahip', ren: 'icerik'}); i = self.ver(a, ren); self.yap(ren, i, 'kabul'); self.yap(ren, i, 'ata', kime=anahtar(can)); self.yap(ren, i, 'duzenle', alanlar={'oncelik': 'critical'})
        self.yap(can, i, 'kabul_ret', gerekce='Bizim değil'); self.assertEqual(self.durum(i)[1:5], (ren, 'kabul', 'bekliyor', a)); self.assertIn('amir_onayi_bekliyor', self.olaylar(m))
        self.yap(m, i, 'amir_ret', gerekce='Uygun değil'); self.assertEqual(self.durum(i)[1:5], (a, '', '', a))

    def test_devredilen_gorev_kapaninca_ilk_verene_haber_gider(self):
        """GRV-K21, GRV-K22: Ren'in onayı yeter; ilk verene onay sorulmaz, yalnız kapandığı bildirilir."""
        a, ren, can = self.kisi(), self.kisi(self.b2, 'Ren'), self.kisi(self.birim('Yayın Birimi'), 'Can')
        def devret():
            i = self.ver(a, ren); self.yap(ren, i, 'kabul'); self.yap(ren, i, 'ata', kime=anahtar(can)); self.yap(can, i, 'kabul'); return i
        i = devret(); self.assertEqual(self.yap(can, i, 'durum', durum='done')['durum'], 'review'); self.assertNotIn('verdigin_kapandi', self.olaylar(a))
        with self.assertRaises(Forbidden): self.yap(a, i, 'onayla')
        self.yap(ren, i, 'geri_gonder', gerekce='Eksik'); self.assertNotIn('verdigin_kapandi', self.olaylar(a)); self.yap(can, i, 'durum', durum='done')
        self.assertEqual(self.yap(ren, i, 'onayla')['durum'], 'done'); x = [b for b in self.h.bildirimler(a)['items'] if b['olay'] == 'verdigin_kapandi']
        self.assertEqual([(str(b['gorev']), b['baslik'], b['tur']) for b in x], [(i, 'Arşiv listesini hazırla', 'onay')]); self.assertNotIn('verdigin_kapandi', self.olaylar(ren) + self.olaylar(can))
        i = self.ver(a, ren); self.yap(ren, i, 'kabul'); self.yap(ren, i, 'durum', durum='done'); self.yap(a, i, 'onayla'); self.assertEqual(self.olaylar(a).count('verdigin_kapandi'), 1)  # kendi onayladığında ayrıca haber gitmez
        self.ayar(tam_onay=False); i = devret(); self.assertEqual(self.yap(can, i, 'durum', durum='done')['durum'], 'done'); self.assertEqual(self.olaylar(a).count('verdigin_kapandi'), 2); self.assertIn('tamamlandi', self.olaylar(ren))

    def yonetici(self, birim, kim): self.sql('UPDATE aidexa_people.units SET manager_subject=%s WHERE id=%s', (kim, birim))

    def test_ekip_amiri_yoksa_birim_yoneticisi_onaylar(self):
        """GRV-K23: ekip kurulmamış birimde Kritik görevi birim yöneticisi onaylar; yalnız bu onayı verir."""
        a, ren, y, komsu = self.kisi(), self.kisi(self.b2, 'Ren'), self.kisi(self.birim('Üst Birim'), 'Yui'), self.kisi(self.b2, 'Can'); self.yonetici(self.b2, y)
        for gor in ('calisma', 'ozel'):
            i = self.ver(a, ren, oncelik='critical', gorunurluk=gor); self.assertEqual(self.durum(i)[2:4], ('bekliyor', 'bekliyor')); self.yap(ren, i, 'kabul')
            with self.assertRaises(Conflict): self.yap(ren, i, 'durum', durum='doing')
            self.assertEqual(self.olaylar(y)[0], 'amir_onayi_bekliyor'); g = self.h.tek(y, i); self.assertEqual((set(g['yapabilir']), g['amirim']), ({'amir_onay', 'amir_ret'}, False))
            with self.assertRaises(Forbidden): self.yap(y, i, 'ata', kime=anahtar(komsu))
            with self.assertRaises((Forbidden, Missing)): self.yap(komsu, i, 'amir_onay')
            self.yap(y, i, 'amir_onay'); self.assertFalse(self.gorur(y, i)); self.assertEqual(self.yap(ren, i, 'durum', durum='doing')['durum'], 'doing')
        i = self.ver(a, ren, oncelik='critical'); self.yap(y, i, 'amir_ret', gerekce='Uygun değil'); self.assertEqual(self.durum(i)[1:4], (a, '', ''))
        i = self.ver(a, ren); self.yap(ren, i, 'kabul'); self.yap(a, i, 'duzenle', alanlar={'oncelik': 'critical'}); self.assertEqual(self.durum(i)[3], 'bekliyor'); self.assertIn('amir_onay', self.h.tek(y, i)['yapabilir'])  # sonradan yükseltilen
        m = self.kisi(self.b2, 'Mei'); self.ekip({m: 'sahip', ren: 'icerik'}); self.assertFalse(self.gorur(y, i)); self.assertIn('amir_onay', self.h.tek(m, i)['yapabilir'])  # ekip amiri varsa onay onundur

    def test_birim_yoneticisi_yoksa_kabul_yeter(self):
        a, ren = self.kisi(), self.kisi(self.b2, 'Ren'); bak = lambda: self.durum(self.ver(a, ren, oncelik='critical'))[2:4]
        self.assertEqual(bak(), ('bekliyor', '')); self.yonetici(self.b2, ren); self.assertEqual(bak(), ('bekliyor', ''))  # yöneticinin kendisi alırsa
        y = self.kisi(ad='Yui'); self.yonetici(self.b2, y); i = self.ver(a, ren, oncelik='critical'); self.yap(ren, i, 'kabul')
        self.sql('UPDATE aidexa_people.person SET active=false WHERE subject=%s', (y,)); self.assertEqual(bak(), ('bekliyor', '')); self.assertEqual(self.yap(ren, i, 'durum', durum='doing')['durum'], 'doing')  # yönetici ayrılırsa görev kilitli kalmaz

    def test_onaysiz_ilerleyen_gorev_yeniden_onaya_dusmez(self):
        """Onaylayacak kimse yokken başlayan ya da biten görev, sonradan atanan yöneticinin ve ekip amirinin onayına dönmez."""
        a, ren, y = self.kisi(), self.kisi(self.b2, 'Ren'), self.kisi(ad='Yui')
        for son in ('doing', 'done'):
            self.yonetici(self.b2, y); i = self.ver(a, ren, oncelik='critical', gorunurluk='ozel'); self.yap(ren, i, 'kabul'); self.yonetici(self.b2, None)
            self.yap(ren, i, 'durum', durum=son); self.assertEqual(self.durum(i)[3], ''); self.yonetici(self.b2, y); self.assertFalse(self.gorur(y, i, 'biten' if son == 'done' else 'acik'))
            with self.assertRaises(Missing): self.h.tek(y, i)
            if son == 'doing': self.assertIn(self.yap(ren, i, 'durum', durum='done')['durum'], ('review', 'done'))
        i = self.ver(a, ren, oncelik='critical', gorunurluk='ozel'); self.yap(ren, i, 'kabul'); self.assertTrue(self.gorur(y, i)); self.yap(a, i, 'cop')
        with self.assertRaises(Missing): self.h.tek(y, i)

    def test_onay_baskasina_gecince_haber_gider(self):
        a, ren, y, m = self.kisi(), self.kisi(self.b2, 'Ren'), self.kisi(ad='Yui'), self.kisi(self.b2, 'Mei'); self.yonetici(self.b2, y); e = self.ekip({m: 'sahip', ren: 'icerik'})
        self.ver(a, ren, oncelik='critical'); self.assertEqual((self.olaylar(m), self.olaylar(y)), (['amir_onayi_bekliyor'], []))
        self.ekip({m: 'sahip', ren: 'icerik'}, i=e, version=1); self.assertEqual(self.olaylar(m), ['amir_onayi_bekliyor'])  # değişmediyse yinelenmez
        self.ekip({m: 'sahip', ren: 'icerik'}, i=e, version=2, aktif=False); self.assertEqual(self.olaylar(y), ['amir_onayi_bekliyor'])

    def plan_gorevi(self, a, b, durum='new'):
        i, yeni = str(uuid4()), self.kisi(); self.sql("INSERT INTO aidexa_people.onboarding_plan(subject,start_date,hazard,created_by,steps) VALUES(%s,'2026-12-01','low',%s,'[{\"id\":\"s1\"}]')", (yeni, a))
        self.sql("INSERT INTO aidexa_people.staff_task(id,assignee,creator,title,priority,status) VALUES(%s,%s,%s,'Zimmet hazırla','high',%s)", (i, b, a, durum)); self.sql("INSERT INTO aidexa_people.onboarding_task(task_id,plan,step_id,recipient,session) VALUES(%s,%s,'s1',%s,false)", (i, yeni, b)); return i, yeni

    def test_plandan_acilan_gorev_arsivde_kalmaz(self):
        from aidexa_people.onboarding import _Out
        a, b = self.kisi(), self.kisi(); i, yeni = self.plan_gorevi(a, b, 'done'); self.yap(b, i, 'arsiv'); self.assertFalse(self.gorur(b, i))
        with self.s.tx() as c: _Out(c, self.s, yeni, a).state({'id': 's1'}, b, False, False)
        self.assertEqual(self.durum(i)[0], 'doing'); self.assertTrue(self.gorur(b, i))
        j = self.ver(b); self.yap(b, j, 'arsiv'); self.yap(b, j, 'arsivden'); self.yap(b, j, 'durum', durum='done'); self.yap(b, j, 'arsiv'); self.assertTrue(self.gorur(b, j, 'arsiv'))  # arşivlenen görev arşivde durur

    def test_silinen_planin_gorevi_copten_donmez(self):
        from aidexa_people.onboarding import Onboarding
        a, b = self.kisi(), self.kisi(); i, yeni = self.plan_gorevi(a, b); biten, yeni2 = self.plan_gorevi(a, b, 'done')
        for y in (yeni, yeni2): Onboarding(self.s).delete(a, y, {'version': 1})
        self.assertEqual(self.durum(i)[0], 'cancelled')
        for k in (a, b): self.assertNotIn('geri_al', self.h.tek(k, i)['yapabilir'])
        with self.assertRaises(Conflict) as e: self.yap(b, i, 'geri_al')
        self.assertIn('plan', str(e.exception)); self.assertEqual(self.durum(i)[0], 'cancelled'); self.assertEqual(self.durum(biten)[0], 'done')
        j = self.ver(b); self.yap(b, j, 'cop'); self.assertEqual(self.yap(b, j, 'geri_al')['durum'], 'new')  # öteki görevler bugünkü gibi döner

    def test_kapali_bildirim_ve_okundu(self):
        a, b = self.kisi(), self.kisi(); self.ver(a, b); self.assertEqual(self.h.bildirimler(b)['okunmamis'], 1); self.assertEqual(self.h.okundu(b, {'idler': None}), {'okunmamis': 0})
        self.ayar(kapali_bildirim=['atama']); self.ver(a, b); self.assertEqual(self.h.bildirimler(b)['okunmamis'], 0)

    def test_adresler(self):
        """Bayrak kapalıyken adres yoktur; açıkken ayarları yalnız portal yöneticisi değiştirir, yazma CSRF ister."""
        import time
        from flask import Flask
        from aidexa_people.api import register
        a = self.kisi(); roller = ['portal-access']; P = '/panel/people-v1'
        def istemci(deger):
            app = Flask('t'); app.secret_key = 'x' * 32
            with mock.patch.dict(os.environ, {'AIDEXA_GOREVLER_YENI': deger}):
                register(app, self.s, lambda: roller, lambda: dict(active=True, sub=a, acr='2', auth_time=time.time()), lambda s: True, '2', public_origin='https://portal.test', catalog=[])
            c = app.test_client()
            with c.session_transaction() as s: s.update(sub=a, access_token='t', csrf='c' * 32)
            return c
        self.assertEqual(istemci('').get(P + '/gorevler').status_code, 404); c = istemci('1'); b = {'Origin': 'https://portal.test', 'X-CSRF-Token': 'c' * 32}; i = str(uuid4())
        self.assertEqual(c.put(f'{P}/gorevler/kayit/{i}', json={'baslik': 'İş', 'kime': None, 'son': self.son, 'saat': '09:30'}).status_code, 403)
        self.assertEqual(c.put(f'{P}/gorevler/kayit/{i}', json={'baslik': 'İş', 'kime': None, 'son': self.son, 'saat': '09:30'}, headers=b).status_code, 200)
        r = c.get(P + '/gorevler').get_json()['items']; self.assertEqual([(x['id'], x['saat'], x['son']) for x in r], [(i, '09:30', self.son)])
        for y in ('', '/secenekler', '/bildirimler', '/ekip', '/hedefler', '/etkinlikler', '/odak', f'/kayit/{i}', f'/kayit/{i}/gecmis', f'/kayit/{i}/dosyalar'): self.assertEqual(c.get(P + '/gorevler' + y).status_code, 200, y)
        y = f'{P}/gorevler/kayit/{i}/dosyalar/{uuid4()}'; self.assertEqual(c.put(y, json={'ad': 'a.pdf', 'icerik': O.b64(O.pdf())}, headers=b).status_code, 503); self.assertEqual(c.put(y, json={'ad': 'a.pdf', 'icerik': 'A' * 1100000}, headers=b).status_code, 400); self.assertEqual(c.patch(P + '/gorevler/tercih', json={'gorunum': 'pano'}).status_code, 403)
        self.assertEqual(c.patch(P + '/gorevler/tercih', json={'gorunum': 'pano'}, headers=b).status_code, 200); self.assertEqual(c.get(P + '/gorevler/secenekler').get_json()['tercih'], {'gorunum': 'pano'}); s = c.get(f'{P}/gorevler/kayit/{i}').get_json()['version']
        self.assertEqual(len(c.patch(P + '/gorevler/toplu', json={'islem': 'durum', 'durum': 'doing', 'kayitlar': [{'id': i, 'version': s}]}, headers=b).get_json()['items']), 1)
        with mock.patch.object(Hassas, '__init__', lambda h, s, k=self.kasa().kasa: h.__dict__.update(store=s, kasa=k)): ck = istemci('1')
        self.assertEqual(ck.put(y, json={'ad': 'Tutanağı.pdf', 'icerik': O.b64(O.pdf())}, headers=b).status_code, 200); r = ck.get(y); self.assertEqual((r.data, r.mimetype, r.headers['Content-Security-Policy'], r.headers['X-Content-Type-Options']), (O.pdf(), 'application/pdf', "default-src 'none'; sandbox", 'nosniff')); self.assertEqual(r.headers['Content-Disposition'], "attachment; filename*=UTF-8''Tutana%C4%9F%C4%B1.pdf")
        self.assertEqual(ck.delete(y, json={}, headers=b).status_code, 200); self.assertEqual(ck.get(y).status_code, 404)
        o = str(uuid4()); self.assertEqual(c.put(f'{P}/gorevler/aliskanlik/{o}', json={'ad': 'Su iç'}).status_code, 403); self.assertEqual(c.put(f'{P}/gorevler/aliskanlik/{o}', json={'ad': 'Su iç'}, headers=b).status_code, 200); self.assertEqual(c.get(P + '/gorevler/odak').get_json()['aliskanlik'][0]['ad'], 'Su iç')
        self.assertEqual(c.patch(P + '/gorevler/bos-saat', json={'gun': self.son, 'kim': [], 'haric': None}, headers=b).status_code, 200)
        v = {'version': self.h.tanimlar()['ayar']['version'], **VARSAYILAN}
        self.assertEqual(c.put(P + '/admin/gorevler/ayarlar', json=v, headers=b).status_code, 403); self.assertEqual(c.get(P + '/admin/gorevler/tanimlar').status_code, 403); self.assertIs(c.get(P + '/gorevler/secenekler').get_json()['yonetici'], False); o = str(uuid4())
        for yontem, y in ((c.put, '/renkler'), (c.put, '/ekipler/' + o), (c.put, '/sablonlar/' + o), (c.delete, '/sablonlar/' + o), (c.put, '/otomasyon/' + o), (c.patch, '/otomasyon/' + o), (c.delete, '/otomasyon/' + o)): self.assertEqual(yontem(P + '/admin/gorevler' + y, json={}, headers=b).status_code, 403, y)
        roller.append('portal-admin'); self.assertEqual([k for k in {r.rule for r in c.application.url_map.iter_rules()} if '/admin/' in k and any(x in k for x in ('odak', 'aliskanlik', 'geri-sayim'))], []); self.assertEqual(c.put(P + '/admin/gorevler/ayarlar', json=v, headers=b).status_code, 200); self.assertEqual(c.get(P + '/admin/gorevler/tanimlar').status_code, 200); self.assertIs(c.get(P + '/gorevler/secenekler').get_json()['yonetici'], True)

    def test_migration_eski_kayitlari_tasir(self):
        """080 önceki şemadaki kayıtlara uygulanır: hiçbiri kaybolmaz, yeni alanlar dolar, geçmişe aktarılır."""
        ad = 'aidexa_t_' + uuid4().hex[:12]; metin = (Path(__file__).resolve().parents[1] / 'migrations/080_gorevler_modulu.sql').read_text('utf-8').replace('aidexa_people.', ad + '.')
        with psycopg.connect(os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']) as c:
            c.execute(f"""CREATE SCHEMA {ad}; CREATE TABLE {ad}.units(id uuid PRIMARY KEY); CREATE TABLE {ad}.person(subject varchar(128) PRIMARY KEY,unit_id uuid);
             CREATE TABLE {ad}.staff_task(id uuid PRIMARY KEY,assignee varchar(128) NOT NULL REFERENCES {ad}.person(subject) ON DELETE CASCADE,creator varchar(128) REFERENCES {ad}.person(subject) ON DELETE SET NULL,title varchar(160) NOT NULL,description varchar(1000) NOT NULL DEFAULT '',due date,
              priority text NOT NULL DEFAULT 'normal' CHECK(priority IN ('normal','high','urgent')),status text NOT NULL DEFAULT 'new' CHECK(status IN ('new','doing','done','cancelled')),note varchar(500) NOT NULL DEFAULT '',version bigint NOT NULL DEFAULT 1,created_at timestamptz NOT NULL DEFAULT now(),updated_at timestamptz NOT NULL DEFAULT now());
             INSERT INTO {ad}.units VALUES('{self.b1}'); INSERT INTO {ad}.person VALUES('a',NULL),('b','{self.b1}');
             INSERT INTO {ad}.staff_task(id,assignee,creator,title,priority,status) SELECT gen_random_uuid(),'b','a',s,p,s FROM unnest(ARRAY['new','doing','done','cancelled'],ARRAY['normal','high','urgent','normal']) x(s,p)""")
            c.execute(metin)
            r = c.execute(f'SELECT status,priority,gorunurluk,atayan,birim::text,onceki_durum,tamamlandi_at IS NOT NULL FROM {ad}.staff_task ORDER BY status').fetchall()
            self.assertEqual(r, [('cancelled', 'normal', 'ozel', 'a', self.b1, 'new', False), ('doing', 'high', 'ozel', 'a', self.b1, '', False), ('done', 'urgent', 'ozel', 'a', self.b1, '', True), ('new', 'normal', 'ozel', 'a', self.b1, '', False)])
            self.assertEqual(c.execute(f'SELECT olay,count(*) FROM {ad}.gorev_gecmis GROUP BY 1 ORDER BY 1').fetchall(), [('aktarildi', 3), ('olusturuldu', 4)]); c.rollback()


if __name__ == '__main__': unittest.main()
