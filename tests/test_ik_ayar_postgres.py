"""EXA-121: Sistem Ayarları tanımlarının sunucuya etkisi, denetim listesi ve vekaletle devredilen görev yetkisi (072); gerçek PostgreSQL."""
import unittest
from datetime import timedelta
from uuid import uuid4
from aidexa_people import bildirim_metni, denetim, ik_ayar
from aidexa_people.delegations import Delegations
from aidexa_people.document_requests import DocumentRequests
from aidexa_people.domain import Conflict, Forbidden, Invalid, today
from aidexa_people.support import Support
from aidexa_people.yetki import Yetki
import test_para_postgres as T
import test_ik_rapor_postgres as R
gun = R.gun


class IkAyarPostgres(T.ParaTaban):
    sil, put = R.IkRaporPostgres.sil, R.IkRaporPostgres.put

    def setUp(self):
        super().setUp(); self.K = R.HrDefinitions(self.s); self.sil(); self.addCleanup(self.sil)

    def test_bildirim_metni_ve_kurali(self):
        with self.s.tx() as c: self.assertEqual(bildirim_metni.metin(c, 'leave_deputy', kisi='A B', tarih='1 Oca'), 'Vekâlet · A B izinde, vekili sizsiniz · 1 Oca')
        i = self.put('notice_template', dict(event='leave_deputy', title='{kisi} yerine vekilsiniz', reason='Metin kısaltıldı'))
        with self.s.tx() as c: self.assertEqual(bildirim_metni.metin(c, 'leave_deputy', kisi='{tarih}', tarih='X'), '{tarih} yerine vekilsiniz')  # değer içindeki süslü ayraç yeniden yorumlanmaz
        with self.assertRaisesRegex(Conflict, 'zorunlu'): self.put('notice_template', dict(event='leave_deputy', title='{kisi} yerine vekilsiniz', reason='Kapatma denemesi'), i, 1, False)
        for t in ('{tc} yazılmaz', 'yarım {kisi', 'abc'):
            with self.assertRaises(Invalid): self.put('notice_template', dict(event='leave_deputy', title=t, reason='Hatalı metin'), i, 1)
        self.put('notice_template', dict(event='hr_report', title='Rapor: {rapor}', reason='Kapatıldı'), active=False)
        with self.s.tx() as c: self.assertIsNone(bildirim_metni.metin(c, 'hr_report', rapor='X'))

    def test_talep_turu_kapaninca_yeni_talep_acilmaz(self):
        D = DocumentRequests(self.s); v = lambda k: dict(kind=k, period=None, institution=None, reason='Deneme amaçlı belge talebi')
        D.create(self.u, uuid4(), v('sgk')); i = self.put('request_type', dict(group='belge', code='sgk', reason='Geçici olarak kapalı'), active=False); o = self.kisi('Öteki')
        with self.assertRaisesRegex(Invalid, 'kapalı'): D.create(o, uuid4(), v('sgk'))
        D.create(o, uuid4(), v('employment')); self.assertEqual(len(D.mine(self.u)['items']), 1)
        self.put('request_type', dict(group='belge', code='sgk', reason='Yeniden açıldı'), i, 1); D.create(o, uuid4(), v('sgk'))
        for k in ('hr', 'it', 'administration'): self.put('request_type', dict(group='destek', code=k, reason='Kapatıldı')  , active=False)
        with self.assertRaisesRegex(Conflict, 'En az bir'): self.put('request_type', dict(group='destek', code='other', reason='Kapatıldı'), active=False)
        with self.assertRaisesRegex(Invalid, 'kapalı'): Support(self.s).create(self.u, str(uuid4()), dict(category='it', priority='normal', title='Deneme', description='Deneme kaydı'))

    def test_onay_akisi_yeni_talepte_gecerli_suren_talep_eski_akisla_biter(self):
        self.Y = today().year; v = dict(ad='Eğitim', tur='Eğitim', baz='sabit', yillik=100_000, kisi=0, dagit='esit', w=None, aktif=True, **{'not': ''})
        a = self.bu('kalem-yaz', yil=self.Y, version=None, id=None, veri=v)['id']; self.bu('onayla', yil=self.Y, version=1)
        rev = lambda n, yeni, akis: self.bu('rev-ekle', yil=self.Y, kalem=a, eski=n, yeni=yeni, gerekce='Ek kontenjan için bütçe artışı gerekiyor', akis=akis)
        rev(100_000, 105_000, 0); L = self.U.liste(self.ik); self.assertEqual((L['esik'], L['akislar'][0]), (10, list(T.AKIS[0][1])))
        self.put('approval_flow', dict(code='butce', steps=['Genel Müdür'], limit=None, reason='Tek onaya indi')); i = self.put('approval_flow', dict(code='butce_yuksek', steps=['İK Müdürü', 'Genel Müdür'], limit=20, reason='Eşik yükseldi'))
        self.assertEqual(self.bu('rev-onay', kim=self.ik2, yil=self.Y, sira=1, version=1)['sonraki'], T.AKIS[0][1][1]); self.bu('rev-onay', kim=self.ik2, yil=self.Y, sira=1, version=2)
        rev(105_000, 121_000, 0); self.assertIsNone(self.bu('rev-onay', kim=self.ik2, yil=self.Y, sira=2, version=1)['sonraki']); self.assertEqual(self.U.liste(self.ik)['revizyonlar'][0]['adimlar'], ['Genel Müdür'])
        with self.assertRaisesRegex(Invalid, '%20'): rev(121_000, 200_000, 0)
        with self.assertRaises(Conflict): self.put('approval_flow', dict(code='butce_yuksek', steps=['İK Müdürü'], limit=20, reason='Kapatma denemesi'), i, 1, False)
        for k in (dict(steps=[]), dict(steps=['A B', 'a b']), dict(limit=None)):
            with self.assertRaises(Invalid): self.put('approval_flow', dict(dict(code='butce_yuksek', steps=['İK Müdürü'], limit=20, reason='Hatalı akış'), **k), i, 1)

    def test_surum_gecmisi_okundu_ve_denetim(self):
        i = self.put('quiet_hours', dict(on=True, start='22:00', end='07:00')); self.put('quiet_hours', dict(on=False, start='22:00', end='07:00'), i, 1)
        L = ik_ayar.gecmis(self.s, 'quiet_hours')['items']; self.assertEqual([(x['action'], (x['old'] or {}).get('on'), x['new']['on'], x['by']) for x in L[:2]], [('update', True, False, 'İpek Deneme'), ('add', None, True, 'İpek Deneme')])
        with self.assertRaises(Invalid): ik_ayar.gecmis(self.s, 'report_template')
        self.sql('DELETE FROM aidexa_people.hr_definition_seen'); self.assertEqual(ik_ayar.okundu(self.s, self.ik)['seen'], 0); self.assertEqual(ik_ayar.okundu(self.s, self.ik, {'logId': L[0]['id']})['seen'], L[0]['id'])
        self.assertEqual(ik_ayar.okundu(self.s, self.ik, {'logId': L[1]['id']})['seen'], L[0]['id'])  # geriye gitmez
        with self.assertRaises(Invalid): ik_ayar.okundu(self.s, self.ik, {'logId': 2 ** 50})
        D = denetim.liste(self.s, modul='tanim'); self.assertEqual({x['module'] for x in D['items']}, {'tanim'}); x = D['items'][0]; self.assertEqual((x['action'], x['object'], x['by'], x['target']), ('update', 'quiet_hours', 'İpek Deneme', None))
        self.assertTrue(all(y['at'] < x['at'] for y in denetim.liste(self.s, once=x['at'])['items'])); self.assertEqual(denetim.liste(self.s, bas=gun(1))['items'], [])
        self.borc(); self.B.liste(self.ik); H = denetim.liste(self.s, ara='İPEK')['items']; self.assertLessEqual({'tanim', 'borc', 'hassas'}, {y['module'] for y in H}); self.assertTrue(all('İpek' in y['by'] + (y['target'] or '') for y in H))
        self.assertEqual(next(y for y in H if y['module'] == 'borc')['target'], 'Umut Deneme'); self.assertFalse(any('12.000' in y['action'] for y in H))
        for k in (dict(modul='yok'), dict(once='x'), dict(once='2026-01-01'), dict(bas='dün'), dict(ara='a' * 81)):
            with self.assertRaises(Invalid): denetim.liste(self.s, **k)
        for m in denetim.MODUL: denetim.liste(self.s, modul=m)

    # ---- vekaletle devredilen yetki
    def ac(self, eden, vekil, a=0, b=5, kim='portal', own=True): i = str(uuid4()); Delegations(self.s).create(kim, i, dict(principal=eden, deputy=vekil, reason='assignment', starts=gun(a), ends=gun(b)), own=own); return i
    def sec(self, i, items=('gorev/ik',), surum=None): return Yetki(self.s).vekalet_ver('portal', 'manual', i, {'items': list(items), 'version': surum})
    def devret(self, eden, vekil, a=0, b=5): i = self.ac(eden, vekil, a, b); self.sec(i); return i
    def y(self, kim, sub):
        with self.s.tx() as c: return self.h.yetkiler(c, kim, sub)
    def kaps(self, kim):
        with self.s.tx() as c: return self.h.kapsam(c, kim)

    def test_varsayilan_vekalet_yetki_vermez(self):
        v = self.kisi('Vekil'); self.sql("UPDATE aidexa_people.duty SET delegable=true WHERE code='ik'")
        i = str(uuid4()); Delegations(self.s).create('portal', i, dict(principal=self.ik, deputy=v, reason='other', starts=gun(0), ends=gun(3))); self.assertFalse(any(self.y(v, self.u).values())); self.assertFalse(self.kaps(v)['gor'])
        self.assertEqual(next(x for x in Delegations(self.s).listing()['items'] if x['id'] == i)['permissions'], None)
        with self.assertRaises(Invalid): Delegations(self.s).create('portal', str(uuid4()), dict(principal=self.ik, deputy=v, reason='other', starts=gun(5), ends=gun(6), duties=['ik']))  # A-270: İK ekranı yetki seçemez
        self.sec(i, ()); self.assertFalse(self.y(v, self.u)['gor']); L = Delegations(self.s, Yetki(self.s).adlar())
        self.assertEqual(next(x for x in L.listing()['items'] if x['id'] == i)['permissions'], []); self.sec(i, surum=1); self.assertTrue(self.y(v, self.u)['yaz'])
        self.assertEqual(next(x for x in L.listing()['items'] if x['id'] == i)['permissions'], ['İK görev yetkisi'])

    def test_ik_ekraninda_onceden_secilmis_yetki_artik_gecmez(self):
        v = self.kisi('Vekil'); self.sql("UPDATE aidexa_people.duty SET delegable=true WHERE code='ik'"); i = self.ac(self.ik, v)
        self.sql("INSERT INTO aidexa_people.staff_delegation_duty(delegation_id,duty_code) VALUES(%s,'ik')", i); self.assertFalse(any(self.y(v, self.u).values())); self.assertFalse(self.kaps(v)['gor'])
        g = Yetki(self.s).vekalet('manual', i); self.assertEqual((g['decided'], [x['given'] for x in g['items']]), (False, [False]))

    def test_devredilen_yetki_sureli_sinirli_ve_yeniden_devredilemez(self):
        v, w = self.kisi('Vekil'), self.kisi('Vekilin vekili')
        self.sql("UPDATE aidexa_people.duty SET delegable=false WHERE code='ik'")
        i = self.ac(self.ik, v)
        with self.assertRaises(Conflict): self.sec(i)  # tanımda 'devredilebilir' kapalı
        self.assertEqual(Yetki(self.s).vekalet('manual', i)['lockedDuties'], [self.sql("SELECT name FROM aidexa_people.duty WHERE code='ik'")[0][0]])
        self.sql("UPDATE aidexa_people.duty SET delegable=true,health=true WHERE code='ik'")
        j = self.ac(self.u, self.kisi('Başka vekil'))
        with self.assertRaises(Conflict): self.sec(j)  # vekil edende olmayan yetki
        self.assertEqual(Yetki(self.s).vekalet('manual', i)['lockedDuties'], []); self.sec(i); y = self.y(v, self.u); self.assertEqual(y, dict(gor=True, yaz=True, sil=False, saglik=False, saglik_yaz=False, saglik_sil=False)); self.assertTrue(self.y(self.ik, self.u)['saglik'])
        self.assertFalse(self.y(v, v)['yaz']); self.assertFalse(any(self.y(v, self.ik).values()))  # kendi kaydı ve yetkisini kullandığı kişinin kaydı
        K = self.kaps(v); self.assertIs(K['onay'], True); self.assertEqual(K['sil'], set()); self.borc(kim=v, tur='fazla', belge='', tutar=500_000, taksit=2)
        with self.assertRaises(Forbidden): self.borc(kim=v, subject=self.ik)
        with self.assertRaises(Forbidden): self.borc(kim=v, subject=v)
        i2 = self.ac(v, w, a=6, b=8)
        with self.assertRaises(Conflict): self.sec(i2)  # devralınan yetki yeniden devredilemez
        self.sql("UPDATE aidexa_people.duty_assignment SET ended_by='t',ended_at=clock_timestamp() WHERE subject=%s", self.ik); self.assertFalse(any(self.y(v, self.u).values()))  # asıl atama bitti
        self.sql('UPDATE aidexa_people.duty_assignment SET ended_by=NULL,ended_at=NULL WHERE subject=%s', self.ik); self.assertTrue(self.y(v, self.u)['gor'])
        Delegations(self.s).cancel('portal', i, dict(version=1, reason='Erken bitti')); self.assertFalse(any(self.y(v, self.u).values()))
        self.devret(self.ik, v, a=2, b=4); self.assertFalse(self.y(v, self.u)['gor'])  # başlamamış vekalet
        self.sql("UPDATE aidexa_people.staff_delegation SET starts=%s,ends=%s WHERE deputy=%s AND status='active'", today() - timedelta(days=5), today() - timedelta(days=1), v); self.assertFalse(self.y(v, self.u)['gor'])

    def test_birim_kapsami_ve_yetki_yukselmesi(self):
        b, v, o = self.kisi('Birimci'), self.kisi('Vekil'), self.kisi('Öteki', 1); self.yetki(b, birim=self.units[1]['id']); self.sql("UPDATE aidexa_people.duty SET delegable=true WHERE code='ik'")
        self.devret(b, v); self.assertTrue(self.y(v, o)['gor']); self.assertFalse(self.y(v, self.u)['gor']); self.assertEqual(self.kaps(v)['gor'], {self.units[1]['id']})
        with self.assertRaises(Forbidden): self.ac(self.ik2, self.ik, kim=self.ik, own=False)  # kendisine
        i = self.ac(self.ik2, self.kisi('Aday'), kim=self.ik, own=False); self.assertTrue(denetim.liste(self.s, modul='vekalet')['items'])
        for kotu in ('gorev/portal_admin', 'gorev/isg', 'hassas/saglik'):
            with self.assertRaises(Conflict): self.sec(i, [kotu])


if __name__ == '__main__': unittest.main()
