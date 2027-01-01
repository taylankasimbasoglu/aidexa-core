"""GRV-K25–K28: ana sayfadaki gruplu bildirimler ve "Görevlere ekle" (gerçek PostgreSQL)."""
import os, re, unittest
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4
import psycopg
import test_gorevler_postgres as T
from aidexa_people.bildirim_merkezi import DENEME, Merkez, bitis, gorev_metni
from aidexa_people.calendar_notifications import CalendarNotifications
from aidexa_people.calendar_reminders import reminders
from aidexa_people.calendar_service import CalendarService
from aidexa_people.domain import TZ, Conflict, Invalid, Missing, today
from aidexa_people.gorevler.aidexa import HazirDegil
from aidexa_people.hassas import Kapali
from aidexa_people.social import Social


class Metinler(unittest.TestCase):
    def test_her_olayin_ana_sayfa_metni_var(self):
        """Görevler ekranındaki bütün olayların ana sayfada da kendi metni olmalı."""
        js = (Path(__file__).resolve().parents[1] / 'aidexa_people/gorevler/ekran/onay.js').read_text(encoding='utf-8'); js = js[js.index('function davetMetin'):js.index('export async function okundu')]
        olay = set(re.findall(r'(?<![\w.$])([a-z]+(?:_[a-z]+)*): `', js)); self.assertGreater(len(olay), 24)
        for o in olay | {'oto_new', 'oto_blocked', 'oto_done'}:
            s = gorev_metni({'olay': o, 'kim': 'Ren Sato', 'gorev': 'x', 'tur': 'davet' if o.startswith('davet') else 'onay', 'baslik': 'Arşiv', 'gun': today(), 'saat': '10:00'}); self.assertNotIn('değişiklik var', s, o); self.assertIn('Arşiv', s)
        gizli = lambda o: gorev_metni({'olay': o, 'kim': 'Ren', 'gorev': None, 'tur': 'atama', 'baslik': '', 'gun': today()})
        self.assertEqual((gizli('atandi'), gizli('sira_sizde')), ('Ren size görme yetkiniz olmayan bir görevi verdi', 'Görme yetkiniz olmayan bir görevde aşama sırası sizde')); self.assertTrue(gizli('yaklasan').startswith('Görme yetkiniz olmayan bir görevin son tarihi'))
        self.assertNotIn('Gizli', gorev_metni({'olay': 'atandi', 'kim': 'Ren', 'gorev': None, 'tur': 'atama', 'baslik': '', 'gun': None}))


@unittest.skipUnless(T.DSN and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class Bildirimler(unittest.TestCase):
    sql, birim, ayar, kisi, ver, yap, surum = (T.GorevlerPostgres.__dict__[k] for k in ('sql', 'birim', 'ayar', 'kisi', 'ver', 'yap', 'surum'))

    def setUp(self):
        T.GorevlerPostgres.setUp(self); self.yonetim = []; self.m = self.merkez(self.h)
    def merkez(self, h): return Merkez(self.s, CalendarService(self.s), CalendarNotifications(self.s), reminders, Social(self.s), SimpleNamespace(bildirimler=lambda c, a: self.yonetim), h)
    def grup(self, sub, g, m=None, **k): return next(x for x in (m or self.m).liste(sub, **k)['gruplar'] if x['id'] == g)
    def etkinlik(self, sub, ad):
        i = str(uuid4()); self.sql("INSERT INTO aidexa_people.calendar_entry(id,title,kind,starts,ends,source,active,created_by,audience_subject) VALUES(%s,%s,'event',%s,%s,'Test',true,%s,%s)", (i, ad, today() + timedelta(days=1), today() + timedelta(days=1), sub, sub)); return i
    def ekle(self, sub, g, s, **k): return self.m.goreve_ekle(sub, False, {'grup': g, 'anahtar': s['anahtar'], 'baslik': 'Tatbikata hazırlan', 'son': self.son, 'oncelik': 'urgent', **k})

    def test_gruplar_ve_okundu(self):
        a, b = self.kisi(), self.kisi(ad='Ren'); i = self.ver(a, b); self.etkinlik(b, 'Yangın tatbikatı')
        r = self.m.liste(b); self.assertEqual([g['id'] for g in r['gruplar']], ['gorevler', 'takvim', 'sosyal']); self.assertTrue(r['gorevlereEkle']); self.assertEqual(r['acikGorev'], 1)
        g, t = self.grup(b, 'gorevler'), self.grup(b, 'takvim'); s = g['satirlar'][0]; self.assertEqual((g['okunmamis'], len(g['satirlar'])), (1, 1)); self.assertIn('size “Arşiv listesini hazırla” görevini verdi', s['metin']); self.assertEqual((s['gorev'], s['adres']), ('gorevim', '/benim-sayfam?ekran=gorevler#gorev-' + i)); self.assertNotIn('gorev_no', s)
        k = next(x for x in t['satirlar'] if x['baslik'] == 'Yangın tatbikatı'); self.assertEqual((k['gorev'], k['son']), ('yok', today() + timedelta(days=1))); self.assertEqual(r['okunmamis'], sum(x['okunmamis'] for x in r['gruplar']))
        self.m.okundu(b, False, {'grup': 'takvim', 'anahtar': k['anahtar']}); self.assertTrue(next(x for x in self.grup(b, 'takvim')['satirlar'] if x['anahtar'] == k['anahtar'])['okundu']); self.assertEqual(self.grup(b, 'gorevler')['okunmamis'], 1)
        self.m.okundu(b, False, {'grup': 'gorevler', 'anahtar': None}); self.m.okundu(b, False, {'grup': 'takvim', 'anahtar': None}); self.assertEqual(self.grup(b, 'gorevler')['okunmamis'] + self.grup(b, 'takvim')['okunmamis'], 0); self.assertEqual(self.h.bildirimler(b)['okunmamis'], 0)
        for d in ({'grup': 'x', 'anahtar': None}, {'grup': 'takvim', 'anahtar': 5}, {'grup': 'takvim'}):
            with self.assertRaises(Invalid): self.m.okundu(b, False, d)
        with self.assertRaises(Missing): self.m.okundu(a, False, {'grup': 'takvim', 'anahtar': k['anahtar']})  # başkasının bildirimi

    def test_sosyal_bildirim_okunur(self):
        a = self.kisi(); self.sql("INSERT INTO aidexa_people.recognition(id,subject,title,message,given_on) VALUES(%s,%s,'Özel başlık','Teşekkürler',current_date)", (str(uuid4()), a))
        g = self.grup(a, 'sosyal'); s = next(x for x in g['satirlar'] if x['anahtar'].startswith('recognition:')); self.assertFalse(s['okundu']); self.assertNotIn('Özel başlık', str(s))
        self.m.okundu(a, False, {'grup': 'sosyal', 'anahtar': s['anahtar']}); self.assertTrue(next(x for x in self.grup(a, 'sosyal')['satirlar'] if x['anahtar'] == s['anahtar'])['okundu'])
        self.ekle(a, 'sosyal', s); self.assertEqual(next(x for x in self.grup(a, 'sosyal')['satirlar'] if x['anahtar'] == s['anahtar'])['gorev'], 'eklendi')

    def test_goreve_ekle(self):
        a, komsu = self.kisi(), self.kisi(ad='Can'); self.etkinlik(a, 'Yangın tatbikatı'); bul = lambda: next(x for x in self.grup(a, 'takvim')['satirlar'] if x['baslik'] == 'Yangın tatbikatı'); s = bul()
        with self.assertRaises(Invalid): self.ekle(a, 'takvim', s, baslik=' ')
        with self.assertRaises(Invalid): self.ekle(a, 'takvim', s, oncelik='x')
        with self.assertRaises(Missing): self.ekle(komsu, 'takvim', s)
        self.assertFalse(bul()['okundu']); r = self.ekle(a, 'takvim', s); g = self.h.tek(a, r['id']); self.assertEqual((g['baslik'], g['oncelik'], g['gorunurluk'], g['benim'], str(g['son'])[:10]), ('Tatbikata hazırlan', 'urgent', 'ozel', True, self.son)); self.assertIn('Yangın tatbikatı', g['aciklama'])
        self.assertNotIn(r['id'], {str(x['id']) for x in self.h.liste(komsu)['items']})  # aynı birimdeki göremez
        self.assertEqual((bul()['gorev'], bul()['okundu']), ('eklendi', True))
        with self.assertRaises(Conflict): self.ekle(a, 'takvim', s)
        for _ in range(DENEME - 1):  # çöpe taşınınca yeniden eklenebilir
            self.yap(a, r['id'], 'cop'); self.assertEqual(bul()['gorev'], 'yok'); r = self.ekle(a, 'takvim', s)
        self.yap(a, r['id'], 'cop')
        with self.assertRaises(Conflict): self.ekle(a, 'takvim', s)
        self.yap(a, r['id'], 'geri_al'); self.assertEqual(bul()['gorev'], 'eklendi')

    def test_ayni_anda_iki_kez_eklenemez(self):
        """İlk istek, ikincinin denetimleri arasında bitse de tek görev açılır."""
        a = self.kisi(); self.etkinlik(a, 'Yangın tatbikatı'); s = next(x for x in self.grup(a, 'takvim')['satirlar'] if x['baslik'] == 'Yangın tatbikatı'); asil, ilk = self.m._durumlar, []
        def araya(sub, out):
            asil(sub, out); self.m._durumlar = asil
            if not ilk: ilk.append(self.ekle(a, 'takvim', s)['id'])
        self.m._durumlar = araya
        with self.assertRaises((Conflict, psycopg.errors.UniqueViolation)): self.ekle(a, 'takvim', s)
        self.assertEqual((len(ilk), len(self.h.liste(a)['items'])), (1, 1))

    def test_okundu_yazilamazsa_gorev_yine_acilir(self):
        a = self.kisi(); self.etkinlik(a, 'Yangın tatbikatı'); s = next(x for x in self.grup(a, 'takvim')['satirlar'] if x['baslik'] == 'Yangın tatbikatı')
        def olmaz(*_): raise Missing('yok')
        self.m._okundu = olmaz; r = self.ekle(a, 'takvim', s); x = next(x for g in r['gruplar'] for x in g['satirlar'] if x['anahtar'] == s['anahtar']); self.assertEqual((x['gorev'], x['okundu']), ('eklendi', False))

    def test_eski_okunmamis_listeden_dusmez(self):
        a, b = self.kisi(), self.kisi(ad='Ren'); i = self.ver(a, b); self.sql("UPDATE aidexa_people.gorev_bildirim SET created_at=created_at-interval '1 day' WHERE kime=%s", (b,))
        self.sql("INSERT INTO aidexa_people.gorev_bildirim(id,kime,gorev,tur,olay,kim,okundu_at) SELECT gen_random_uuid(),%s,%s,'atama','izleyen_eklendi',%s,clock_timestamp() FROM generate_series(1,120)", (b, i, a))
        g = self.grup(b, 'gorevler'); self.assertEqual((g['okunmamis'], sum(not x['okundu'] for x in g['satirlar'])), (1, 1)); l = [x['at'] for x in self.h.bildirimler(b)['items']]; self.assertEqual(l, sorted(l, reverse=True))

    def test_verdigim_gorevden_takip(self):
        a, b = self.kisi(), self.kisi(ad='Ren'); i = self.ver(a, b); self.yap(b, i, 'durum', durum='done'); s = self.grup(a, 'gorevler')['satirlar'][0]; self.assertEqual(s['gorev'], 'yok'); self.ekle(a, 'gorevler', s); self.assertEqual(self.grup(a, 'gorevler')['satirlar'][0]['gorev'], 'eklendi')

    def test_gorevler_kapaliyken(self):
        class Kurulmamis:
            def bildirimler(self, sub): raise HazirDegil('yok')
        a, b = self.kisi(), self.kisi(ad='Ren'); self.ver(a, b)
        for m in (self.merkez(None), self.merkez(Kurulmamis())):
            r = m.liste(b); self.assertFalse(r['gorevlereEkle']); s = self.grup(b, 'gorevler', m)['satirlar'][0]; self.assertEqual(s['metin'], 'Size yeni bir görev verildi'); self.assertNotIn('gorev', s)
            with self.assertRaises(Kapali): m.goreve_ekle(b, False, {'grup': 'gorevler', 'anahtar': s['anahtar'], 'baslik': 'x', 'son': self.son, 'oncelik': 'normal'})
        m.okundu(b, False, {'grup': 'gorevler', 'anahtar': None}); self.assertEqual(self.grup(b, 'gorevler', m)['okunmamis'], 0)

    def test_yonetici(self):
        self.yonetim = [{'id': 7, 'kind': 'hassas.yedek_yok', 'message': 'Yedek alınmadı', 'created_at': self.sql('SELECT now()')[0][0]}]
        yabanci = 'test-' + uuid4().hex; self.assertEqual(self.m.liste(yabanci)['gruplar'], []); r = self.m.liste(yabanci, True); self.assertEqual(([g['id'] for g in r['gruplar']], r['okunmamis'], r['acikGorev']), (['yonetim'], 1, None))  # personel kaydı olmayan yönetici
        a = self.kisi(); self.assertEqual(self.m.liste(a, True)['gruplar'][-1]['id'], 'yonetim'); self.assertNotIn('yonetim', [g['id'] for g in self.m.liste(a)['gruplar']])
        with self.assertRaises(Invalid): self.m.okundu(a, True, {'grup': 'yonetim', 'anahtar': '7'})
        self.assertEqual(self.ekle_yonetici(a)['gruplar'][-1]['satirlar'][0]['gorev'], 'eklendi')
    def ekle_yonetici(self, a): return self.m.goreve_ekle(a, True, {'grup': 'yonetim', 'anahtar': '7', 'baslik': 'Yedek al', 'son': self.son, 'oncelik': 'critical'})

    # KAR-062: ortak zil
    def test_acil_ve_modul(self):
        a, b = self.kisi(), self.kisi(ad='Ren'); self.ver(a, b); self.ayar_kabul = self.grup(b, 'gorevler')['satirlar'][0]; self.assertEqual(self.ayar_kabul['modul'], 'Görevler')
        self.sql("INSERT INTO aidexa_people.calendar_notification(subject,notification_key,title,kind,starts) VALUES(%s,%s,'Tebliğ onayınızı bekliyor','notice_approval',current_date),(%s,%s,'İSG uyarısı','isg',current_date)", (b, 'a' * 64, b, 'b' * 64))
        t = {s['anahtar']: s for s in self.grup(b, 'takvim')['satirlar']}; self.assertEqual([(t[k * 64]['acil'], t[k * 64]['modul']) for k in 'ab'], [(True, 'İnsan Kaynakları'), (False, 'İş Sağlığı ve Güvenliği')])
        r = self.m.ayar_yaz(b, False, {'kapali': ['takvim']}); g = next(x for x in r['gruplar'] if x['id'] == 'takvim'); self.assertEqual(([s['anahtar'] for s in g['satirlar']], g['okunmamis'], r['ayar']['kapali']), (['a' * 64], 1, ['takvim']))  # onay bekleyen iş kapatılamaz
        self.assertEqual(self.m.ayar_yaz(b, False, {'kapali': []})['ayar']['kapali'], [])

    def test_okunmadi_yap(self):
        a = self.kisi(); self.etkinlik(a, 'Yangın tatbikatı'); self.sql("INSERT INTO aidexa_people.recognition(id,subject,title,message,given_on) VALUES(%s,%s,'Başlık','Teşekkürler',current_date)", (str(uuid4()), a)); b = self.kisi(ad='Ren'); self.ver(b, a)
        for g in ('gorevler', 'takvim', 'sosyal'):
            s = self.grup(a, g)['satirlar'][0]; n = self.grup(a, g)['okunmamis']; d = {'grup': g, 'anahtar': s['anahtar']}
            self.m.okundu(a, False, d); self.assertEqual(self.grup(a, g)['okunmamis'], n - 1, g); self.m.okundu(a, False, {**d, 'okundu': False}); self.assertEqual(self.grup(a, g)['okunmamis'], n, g)
        with self.assertRaises(Invalid): self.m.okundu(a, False, {'grup': 'takvim', 'anahtar': None, 'okundu': False})
        self.assertEqual(self.m.okundu(a, False, {'grup': None, 'anahtar': None})['okunmamis'], 0)

    def test_sonra_hatirlat(self):
        a, b = self.kisi(), self.kisi(ad='Ren'); self.etkinlik(a, 'Yangın tatbikatı'); self.m.liste(a); self.sql("UPDATE aidexa_people.calendar_notification SET created_at=created_at-interval '1 day' WHERE subject=%s", (a,)); bul = lambda: next((x for x in self.grup(a, 'takvim')['satirlar'] if x['baslik'] == 'Yangın tatbikatı'), None); s = bul(); n = self.grup(a, 'takvim')['okunmamis']; d = {'grup': 'takvim', 'anahtar': s['anahtar']}
        self.m.ertele(a, False, {**d, 'sure': 'saat'}); self.assertIsNone(bul()); self.assertEqual(self.grup(a, 'takvim')['okunmamis'], n - 1)
        self.m.okundu(a, False, {'grup': 'takvim', 'anahtar': None})  # tümünü okundu say, erteleneni yok etmez
        self.m.ertele(a, False, {**d, 'sure': None}); self.assertFalse(bul()['okundu'])
        self.m.ertele(a, False, {**d, 'sure': 'yarin'}); self.sql("UPDATE aidexa_people.bildirim_ertele SET bitis=now()-interval '1 minute' WHERE subject=%s", (a,)); self.assertGreater(bul()['zaman'], s['zaman'])
        self.m.okundu(a, False, d)
        with self.assertRaises(Conflict): self.m.ertele(a, False, {**d, 'sure': 'saat'})
        with self.assertRaises(Invalid): self.m.ertele(a, False, {**d, 'sure': 'x'})
        with self.assertRaises(Missing): self.m.ertele(b, False, {**d, 'sure': 'saat'})  # başkasının bildirimi

    def test_sustur_ve_ayar(self):
        a, b = self.kisi(), self.kisi(ad='Ren'); self.assertEqual(self.m.ayar(a), {'sus': None, 'susTur': None, 'kapali': [], 'kart': True})
        r = self.m.ayar_yaz(a, False, {'sus': 'bugun', 'kart': False})['ayar']; self.assertEqual((r['susTur'], r['kart'], r['sus'].astimezone(TZ).date()), ('bugun', False, today() + timedelta(days=1))); self.assertEqual(self.m.ayar(b)['sus'], None)
        self.sql("UPDATE aidexa_people.bildirim_ayar SET sus=now()-interval '1 second' WHERE subject=%s", (a,)); self.assertEqual(self.m.ayar(a)['susTur'], None); self.assertEqual(self.m.ayar_yaz(a, False, {'sus': None})['ayar']['kart'], False)
        for d in ({}, {'sus': 'x'}, {'kapali': ['yonetim']}, {'kapali': ['yok']}, {'kapali': 'takvim'}, {'kart': 1}, {'baska': 1}):
            with self.assertRaises(Invalid): self.m.ayar_yaz(a, False, d)
        t = datetime(2027, 1, 31, 23, 30, tzinfo=TZ); self.assertEqual([bitis(k, t).strftime('%d.%m %H.%M') for k in ('saat', 'bugun', 'yarin')], ['01.02 00.30', '01.02 00.00', '01.02 08.00'])

    def test_ik_onayi_bekleyenler(self):
        a = self.kisi(); m = self.merkez(self.h); m.ik = True; bul = lambda: {s['anahtar'].split(':')[0]: s for s in self.grup(a, 'yonetim', m, yonetici=True)['satirlar']}; say = lambda s: int(s['metin'].split()[0]) if s else 0
        once = bul(); i, k = str(uuid4()), str(uuid4()); self.sql("INSERT INTO aidexa_people.family_request(id,subject,family_id,action,name,kind,month,day) VALUES(%s,%s,%s,'add','Gizli Ad','child',1,2)", (i, a, str(uuid4()))); self.sql("INSERT INTO aidexa_people.document_request(id,subject,kind,reason) VALUES(%s,%s,'employment','x')", (k, a))
        x = bul(); self.assertEqual((say(x['ik-aile']), say(x['ik-belge'])), (say(once.get('ik-aile')) + 1, say(once.get('ik-belge')) + 1)); self.assertEqual((x['ik-aile']['anahtar'], x['ik-aile']['acil'], x['ik-aile']['adres']), ('ik-aile:' + i, True, '/insan-kaynaklari/bildirimler')); self.assertNotIn('Gizli', str(x))
        self.assertNotIn('yonetim', [g['id'] for g in m.liste(a)['gruplar']])  # yönetici olmayan görmez
        self.sql("UPDATE aidexa_people.family_request SET status='approved' WHERE id=%s", (i,)); self.assertEqual(say(bul().get('ik-aile')), say(once.get('ik-aile')))

    def test_modul_kaynagi(self):
        class Kaynak:
            grup, ad, okunan = 'arsiv', 'Arşiv Yönetimi', []
            def liste(self, sub): return {'okunmamis': 1, 'satirlar': [{'anahtar': 'k1', 'metin': 'Koli teslimi onayınızı bekliyor', 'zaman': datetime.now(TZ), 'okundu': False, 'acil': True}]}
            def okundu(self, *a): self.okunan.append(a)
        a = self.kisi(); k = Kaynak(); m = Merkez(self.s, CalendarService(self.s), CalendarNotifications(self.s), reminders, Social(self.s), SimpleNamespace(bildirimler=lambda c, x: []), self.h, [k])
        g = self.grup(a, 'arsiv', m); self.assertEqual((g['ad'], g['okunmamis'], g['satirlar'][0]['modul'], g['satirlar'][0]['acil'], g['satirlar'][0]['gorev']), ('Arşiv Yönetimi', 1, 'Arşiv Yönetimi', True, 'yok'))
        m.okundu(a, False, {'grup': 'arsiv', 'anahtar': 'k1', 'okundu': False}); m.okundu(a, False, {'grup': None, 'anahtar': None}); self.assertEqual(k.okunan, [(a, 'k1', False), (a, None, True)])


if __name__ == '__main__': unittest.main()
