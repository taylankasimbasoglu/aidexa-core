"""EXA-150 Numara serileri, belge tasarımı, hazır belge, unvana göre yetki ve kütüphane: gerçek PostgreSQL. Kişiler ve metinler uydurmadır."""
import base64, importlib.util, os, threading, unittest
from uuid import uuid4

if importlib.util.find_spec('psycopg'):
    import psycopg
    import hassas_ornek as O
    import test_teblig_okuma_postgres as T
    from aidexa_people import teblig_duzen
    from aidexa_people.domain import Conflict, Forbidden, Invalid, Missing, today
    from aidexa_people.teblig_duzen import TebligDuzen, numara, talimat_numarasi
    from aidexa_people.titles import title_key
    from aidexa_people.dokuman import Dokumanlar
    from aidexa_people.teblig_kaynak import TebligKaynak
    from aidexa_people.teblig_kutuphane import TebligKutuphane


@unittest.skipUnless(os.getenv('AIDEXA_PEOPLE_TEST_DSN') and os.getenv('AIDEXA_PEOPLE_TEST_ONLY') == 'YES', 'Dedicated PostgreSQL test database not configured')
class TebligKutuphanePostgres(unittest.TestCase):
    if importlib.util.find_spec('psycopg'):
        for _a in dir(T.TebligOkumaPostgres):
            if not _a.startswith(('_', 'test')) and _a not in dir(unittest.TestCase): locals()[_a] = getattr(T.TebligOkumaPostgres, _a)
        setUpClass, tearDownClass = classmethod(T.TebligOkumaPostgres.setUpClass.__func__), classmethod(T.TebligOkumaPostgres.tearDownClass.__func__)

    DUZEN = ('teblig_duzen', 'teblig_seri', 'teblig_sayac', 'teblig_tur')

    def setUp(self):
        T.TebligOkumaPostgres.setUp(self); self.dz, self.ku = TebligDuzen(self.s, self.t), TebligKutuphane(self.s, self.t, self.o)
        with self.kok() as c: self.eski = {q: c.execute('SELECT to_jsonb(x) FROM aidexa_people.%s x' % q).fetchall() for q in self.DUZEN}; self.unvanlar = []

    def tearDown(self):
        with self.kok() as c:
            c.execute('SET LOCAL session_replication_role=replica'); L = list(self.k.values())
            c.execute('DELETE FROM aidexa_people.person_titles WHERE title_id=ANY(%s)', (self.unvanlar,)); c.execute('DELETE FROM aidexa_people.teblig_yetki WHERE title_id=ANY(%s)', (self.unvanlar,)); c.execute('DELETE FROM aidexa_people.titles WHERE id=ANY(%s)', (self.unvanlar,))
            c.execute('DELETE FROM aidexa_people.talimat_no WHERE created_by=ANY(%s)', (L,)); c.execute("DELETE FROM aidexa_people.hr_record WHERE kind='dtalimat' AND updated_by=ANY(%s)", (L,)); c.execute('DELETE FROM aidexa_people.teblig_logo WHERE created_by=ANY(%s)', (L,))
            for q in self.DUZEN:
                c.execute('DELETE FROM aidexa_people.' + q)
                for r, in self.eski[q]: c.execute('INSERT INTO aidexa_people.{0} SELECT * FROM jsonb_populate_record(NULL::aidexa_people.{0},%s)'.format(q), (psycopg.types.json.Jsonb(r),))
        T.TebligOkumaPostgres.tearDown(self)

    def unvan(self, *kisiler, ad='Deneme Müdürü'):
        i = str(uuid4()); self.unvanlar.append(i)
        with self.kok() as c:
            c.execute('INSERT INTO aidexa_people.titles(id,name,name_key,group_id) VALUES(%s,%s,%s,(SELECT id FROM aidexa_people.title_groups ORDER BY sort_order LIMIT 1))', (i, self.x + ' ' + ad, title_key(self.x + ' ' + ad)))
            for k in kisiler: c.execute('INSERT INTO aidexa_people.person_titles(person_subject,title_id) VALUES(%s,%s)', (self.k[k], i))
        return i

    def yetki(self, i, h=True, o=False, kapsam='kurum', kim='yet', surum=None): return self.dz.yetki(self.k[kim], i, dict(hazirlar=h, onaylar=o, kapsam=kapsam, version=surum))
    def seri(self, kod='TBL'): return next(s for s in self.t.listele(self.k['haz'])['seriler'] if s['kod'] == kod)
    def seri_yaz(self, hangi='TBL', kim='haz', **k): s = self.seri(hangi); return self.dz.seri(self.k[kim], s['id'], {**{a: s[a] for a in ('ad', 'kod', 'basamak', 'yil', 'version')}, 'sonraki': s['sonraki'], **k})

    def duzen_yaz(self, kim='haz', **k):
        d = self.t.listele(self.k['haz'])['duzen']; return self.dz.duzenle(self.k[kim], {**d, 'logo': True, 'logoYeni': None, **k})

    # ---- numara
    def test_baslangic_numarasi_ve_altina_inilmemesi(self):
        self.seri_yaz(sonraki=500); self.assertEqual(self.seri()['ornek'], 'DFD-TBL-%d-0500' % today().year); i = self.yayinda(); self.assertEqual(self.al(i)['no'], 'DFD-TBL-%d-0500' % today().year)
        with self.assertRaisesRegex(Invalid, 'En az 501'): self.seri_yaz(sonraki=500)
        self.seri_yaz(sonraki=700); self.seri_yaz(sonraki=501)  # verilmemiş numaraya geri dönülebilir
        self.yap('yet', i, 'cek', 'Yanlış belge yayımlandı')
        with self.assertRaises(Invalid): self.seri_yaz(sonraki=500)  # geri çekilen belgenin numarası boşa çıkmaz
        self.assertTrue(self.al(self.yayinda())['no'].endswith('-0501'))
        for yanlis in (dict(sonraki=0), dict(sonraki='5'), dict(basamak=9), dict(yil='x'), dict(kod='A'), dict(kod='TLM'), dict(ad=' ')):
            with self.subTest(yanlis), self.assertRaises((Invalid, Conflict)): self.seri_yaz(**yanlis)
        with self.assertRaises(Forbidden): self.seri_yaz(kim='md', sonraki=900)

    def test_yazim_degisince_kullanilmis_numara_tekrar_verilmez(self):
        a = self.al(self.yayinda())['no']; y = str(uuid4()); self.dz.seri(self.k['haz'], y, dict(ad='Karar', kod='KRR', sonraki=1, basamak=4, yil='bas', version=None))
        s = self.seri(); self.dz.seri(self.k['haz'], s['id'], dict(ad=s['ad'], kod='ESK', sonraki=s['sonraki'], basamak=4, yil='bas', version=s['version'])); n = int(a[-4:])
        self.dz.seri(self.k['haz'], y, dict(ad='Karar', kod='TBL', sonraki=n, basamak=4, yil='bas', version=1))
        with self.s.tx() as c: self.assertEqual(numara(c, y), a[:-4] + '%04d' % (n + 1))  # TBL kodu başka seriye geçse de verilmiş numara atlanır
        self.dz.seri(self.k['haz'], y, dict(ad='Karar', kod='KRR', sonraki=n + 2, basamak=5, yil='yok', version=2)); self.duzen_yaz(ayrac='/', kisaltma='dfd')
        with self.s.tx() as c: self.assertEqual(numara(c, y), 'DFD/KRR/%05d' % (n + 2))
        self.assertEqual(self.sql('SELECT no FROM aidexa_people.teblig WHERE no=%s', a), [(a,)])

    def test_ayni_anda_iki_onay_iki_numara(self):
        L = [self.onayda() for _ in range(4)]; hata = []

        def onayla(i):
            try: self.karar('yet', i)
            except Exception as e: hata.append(e)
        T_ = [threading.Thread(target=onayla, args=(i,)) for i in L]; [t.start() for t in T_]; [t.join() for t in T_]
        self.assertEqual((hata, len({self.al(i)['no'] for i in L})), ([], 4))

    def test_tur_serisi_ve_surum_numarasi(self):
        i = self.yayinda(tur='İdari Talimat') if self.sql("SELECT 1 FROM aidexa_people.teblig_tur WHERE ad='İdari Talimat'") else self.yayinda(tur=self.sql("SELECT ad FROM aidexa_people.teblig_tur WHERE ad LIKE '%%Talimat%%' LIMIT 1")[0][0]); a = self.al(i); self.assertIn('-TLM-', a['no']); self.assertEqual((a['rev'], a['tasarim']['baslik']), ('R0', 'Talimat'))
        j = str(uuid4()); self.t.yeni_surum(self.k['haz'], j, dict(kaynak=i, version=self.s_no(i))); v = self.veri(self.h(kisiler=['d1']))
        self.t.kaydet(self.k['haz'], j, dict(version=1, veri=v))
        with self.assertRaisesRegex(Invalid, 'neyin değiştiğini'): self.yap('haz', j, 'gonder')
        self.t.kaydet(self.k['haz'], j, dict(version=2, veri=dict(v, degisiklik='Çıkış saati 18.00 oldu'))); self.yap('haz', j, 'gonder'); self.karar('yet', j); b = self.al(j)
        self.assertEqual((b['no'], b['rev'], b['degisiklik']), (a['no'], 'R1', 'Çıkış saati 18.00 oldu')); self.assertEqual(b['ilkYayin'], a['yayinAt'])

    def test_surekli_talimatlara_numara(self):
        L = [str(uuid4()) for _ in range(3)]
        with self.kok() as c:
            for n, i in enumerate(L): c.execute("INSERT INTO aidexa_people.hr_record(id,kind,data,updated_by) VALUES(%s,'dtalimat',%s,%s)", (i, psycopg.types.json.Jsonb(dict(ad='Talimat %d' % n, yayin='2026-0%d-01' % (3 - n))), self.k['haz']))
        self.seri_yaz('TLM', sonraki=40); n = self.t.listele(self.k['haz'])['numarasiz']; self.assertGreaterEqual(n, 3)
        with self.assertRaises(Forbidden): self.dz.talimatlar(self.k['md'], {})
        self.assertEqual(self.dz.talimatlar(self.k['haz'], {}), {'verilen': n}); self.assertEqual(self.dz.talimatlar(self.k['haz'], {}), {'verilen': 0})
        N = dict(self.sql('SELECT talimat::text,no FROM aidexa_people.talimat_no WHERE talimat=ANY(%s::uuid[])', L)); self.assertEqual(sorted(L, key=N.get), L[::-1])  # eski yayın önce
        with self.s.tx() as c: self.assertEqual(talimat_numarasi(c, self.k['haz'], L[0]), N[L[0]])
        with self.assertRaises(psycopg.Error), self.kok() as c: c.execute('DELETE FROM aidexa_people.talimat_no WHERE talimat=%s', (L[0],))

    # ---- tasarım
    def test_yayimlanan_belgenin_gorunumu_degismez(self):
        self.duzen_yaz(logoYeni=base64.b64encode(O.png()).decode(), renk='#b10e1c'); i = self.yayinda(); a = self.al(i)['tasarim']; self.assertTrue(a['logo']); self.assertEqual(self.dz.logo(a['logo'])[1:], ('image/png', O.png()))
        t = self.taslak(); self.duzen_yaz(logo=False, renk='#0e6b2f', kurum='Yeni ad', rev='Rev.', alanlar=['sayfa', 'yayin'], alt=''); self.assertEqual(self.al(i)['tasarim'], a); self.assertEqual(self.al(i)['rev'], 'R0'); z = self.al(t, 'haz')
        self.assertEqual((z['tasarim']['renk'], z['tasarim']['logo'], z['tasarim']['alanlar'], z['rev']), ('#0e6b2f', None, ['yayin', 'sayfa'], 'Rev.00')); self.assertTrue(self.dz.logo(a['logo']))
        with self.assertRaises(psycopg.Error), self.kok() as c: c.execute("UPDATE aidexa_people.teblig SET tasarim='{}' WHERE id=%s", (i,))
        with self.assertRaises(Conflict): self.duzen_yaz(version=1)
        for y in (dict(renk='#ffffff'), dict(alanlar=['x']), dict(kurum=' '), dict(ayrac='*'), dict(logoYeni=base64.b64encode(O.pdf()).decode())):
            with self.subTest(y), self.assertRaises(Invalid): self.duzen_yaz(**y)
        with self.assertRaises(Forbidden): self.duzen_yaz(kim='md')

    # ---- hazır belge
    def test_hazir_belge(self):
        b = self.yukle('haz', O.pdf(), 'Depo Talimatı.pdf')
        with self.assertRaises(Invalid): self.taslak('md', self.h(kisiler=['s1']), belge=b)  # başkasının dosyası
        with self.assertRaises(Invalid): self.taslak(belge=b, ekler=[dict(dosya=b, tip='bilgi', kime=None)])
        with self.assertRaisesRegex(Invalid, 'hazır belge'): self.yap('haz', self.taslak(metin=''), 'gonder')
        i = self.onayda(metin='', belge=b, imza=False); self.assertEqual(self.al(i)['belge']['dosya'], b); self.assertEqual(b''.join(self.o.yonetim_dosyasi(self.t, self.k['yet'], i, b)[3]), O.pdf()); self.karar('yet', i)
        B = self.o.oku(self.k['d1'], i)['belgeler']; self.assertEqual([(x['belge'], x['tip'], x['bicim']) for x in B], [(b, 'ana', 'application/pdf')]); self.assertEqual(self.o.dosyam(self.k['d1'], i, b)[1], 'application/pdf')
        with self.assertRaises(Missing): self.o.dosyam(self.k['r1'], i, b)
        with self.assertRaisesRegex(Conflict, 'Önce belgeyi açın'): self.oku(i, 'd1', b)
        self.ac(i, 'd1', b); self.gecir(i, 'd1'); self.assertTrue(self.oku(i, 'd1', b)['onay'])
        j = str(uuid4()); self.t.yeni_surum(self.k['haz'], j, dict(kaynak=i, version=self.s_no(i))); self.assertEqual(self.al(j, 'haz')['belge']['dosya'], b)
        with self.kok() as c: c.execute("UPDATE aidexa_people.teblig_dosya SET created_at=now()-interval '9 days' WHERE id=%s", (b,))
        self.o.zamanla(); self.assertTrue(self.o.dosyam(self.k['d1'], i, b))  # kullanılmayan yükleme temizliği ana belgeyi silmez

    # ---- kütüphanedeki dokümana bağlama (DOC-K07)
    def test_kutuphanedeki_dokumana_baglanir(self):
        d = Dokumanlar(self.s, self.o.h); kay = TebligKaynak(self.s, self.t, self.o, d); ik = self.k['amir']; H = dict(tum=False, birimler=[], unvanlar=[], loks=[], kisiler=[self.k['d1']]); ad = lambda k: {x['ad'].split(' ')[0]: x for x in kay.listele(self.k[k])['items'] if self.x in x['ad']}
        with self.kok() as c:
            c.execute("INSERT INTO aidexa_people.duty(code,name,health,active,can_edit,can_delete) VALUES('ik','İK',false,true,true,true) ON CONFLICT(code) DO UPDATE SET active=true,can_edit=true")
            c.execute("INSERT INTO aidexa_people.duty_assignment(id,subject,duty_code,starts,reason,assigned_by) VALUES(%s,%s,'ik',%s,'Deneme','test')", (uuid4(), ik, today()))
        kat, kl, tal, d1, d2, d3 = (str(uuid4()) for _ in range(6)); V = dict(ad='Forklift ' + self.x, tur='genel', ozet='Özet', surum='1.0', dosya=d1, yayin=today().isoformat(), hedef=H, onay=True, sure=7, yeniden=False, on=True); eski, yeni = O.pdf(), O.pdf() + b'\n%%EOF\n'
        try:
            d.yapi(ik, dict(changes=[dict(kind='dkategori', id=kat, version=None, subject=None, sort=0, data=dict(ad='K' + self.x, acik='a', ic='file', okundu=True, on=True)), dict(kind='dklasor', id=kl, version=None, subject=None, sort=0, data=dict(kat=kat, ad='F' + self.x, erisim=None, okundu='devral', aciklama='', on=True))], topic='Yapı', summary='Deneme'), False)
            d.talimat(ik, d1, dict(id=tal, version=None, data=V, note='', ad='t.pdf', icerik=O.b64(eski))); d.yukle(ik, d3, dict(klasor=kl, surum='1.0', kitle=None, okundu=False, sablon=None, ad='Yönetmelik %s.pdf' % self.x, icerik=O.b64(eski)))
            L = ad('haz'); self.assertEqual(set(L), {'Forklift'}); self.assertEqual((L['Forklift']['id'], L['Forklift']['surum'], bool(L['Forklift']['no'])), (d1, '1.0', True))  # kurum belgesi yalnız belge yetkisiyle
            self.assertEqual(ad('md'), {})  # talimat kendisine ya da personeline yönelmiyor
            with self.assertRaises(Forbidden): kay.listele(self.k['r1'])
            with self.assertRaises(Invalid): kay.bagla(self.k['haz'], str(uuid4()), dict(kaynak=d3))
            with self.kok() as c: c.execute("INSERT INTO aidexa_people.duty_assignment(id,subject,duty_code,starts,reason,assigned_by) VALUES(%s,%s,'ik',%s,'Deneme','test')", (uuid4(), self.k['haz'], today()))
            self.assertEqual(ad('haz')['Yönetmelik']['id'], d3)
            b = str(uuid4()); r = kay.bagla(self.k['haz'], b, dict(kaynak=d1)); self.assertEqual((r['dosya'], r['ad'], r['kaynak']), (b, V['ad'], dict(no=L['Forklift']['no'], surum='1.0')))
            self.assertEqual(self.sql('SELECT count(*) FROM aidexa_people.teblig_dosya_parca WHERE dosya=%s', b), [(0,)])  # içerik kopyalanmaz
            self.assertEqual(b''.join(kay.dosya(self.k['haz'], b)[3]), eski)
            with self.assertRaises(Forbidden): kay.dosya(self.k['r1'], b)
            with self.assertRaises(Missing): kay.dosya(self.k['md'], b)
            i = self.onayda(metin='', belge=b, imza=False); self.karar('yet', i); self.ac(i, 'd1', b); self.assertEqual(b''.join(self.o.dosyam(self.k['d1'], i, b)[3]), eski)
            t = self.taslak(metin='', belge=b)
            d.talimat(ik, d2, dict(id=tal, version=1, data=dict(V, surum='2.0'), note='Hız sınırı', ad='t.pdf', icerik=O.b64(yeni)))
            self.assertEqual(b''.join(self.o.dosyam(self.k['d1'], i, b)[3]), eski); self.assertEqual(self.ku.ac(self.k['yet'], i)['belge']['kaynak']['surum'], '1.0'); self.assertEqual(b''.join(self.ku.dosya(self.k['yet'], i, b)[3]), eski)  # yayımlanan tebliğ bağlandığı sürümde kalır
            with self.assertRaisesRegex(Invalid, 'yeni sürümü'): self.yap('haz', t, 'gonder')
            with self.assertRaises(Invalid): kay.bagla(self.k['haz'], str(uuid4()), dict(kaynak=d1))
            self.assertEqual(ad('haz')['Forklift']['id'], d2)
        finally:
            with self.kok() as c:
                c.execute('SET LOCAL session_replication_role=replica'); c.execute('DELETE FROM aidexa_people.dokuman_erisim WHERE dosya=ANY(%s::uuid[])', ([d1, d2, d3],)); c.execute('DELETE FROM aidexa_people.dokuman_dosya WHERE id=ANY(%s::uuid[])', ([d1, d2, d3],)); c.execute('DELETE FROM aidexa_people.hr_record WHERE id=ANY(%s::uuid[])', ([kat, kl, tal],))

    # ---- unvana göre yetki
    def test_yetki_unvandaki_kisiyle_gecer(self):
        u = self.unvan('d1'); self.assertFalse(self.cag('d1', 'GET', '/admin/hr/notices')[0] == 200); self.yetki(u); i = self.taslak('d1', self.h(birimler=['sube'])); self.assertEqual(self.cag('d1', 'GET', '/admin/hr/notices')[0], 200)
        s = next(x for x in self.t.listele(self.k['yet'])['unvanlar'] if x['id'] == u); self.assertEqual((len(s['kisiler']), s['hazirlar'], s['onaylar'], s['version']), (1, True, False, 1))
        with self.kok() as c: c.execute('UPDATE aidexa_people.person_titles SET person_subject=%s WHERE title_id=%s', (self.k['r1'], u))
        with self.assertRaises(Forbidden): self.taslak('d1')
        self.assertEqual(self.cag('d1', 'GET', '/admin/hr/notices')[0], 403); self.taslak('r1')
        with self.kok() as c: c.execute('UPDATE aidexa_people.person SET active=false WHERE subject=%s', (self.k['r1'],))
        with self.assertRaises(Forbidden): self.taslak('r1')  # ayrılanda yetki kalmaz
        self.assertEqual(next(x for x in self.t.listele(self.k['yet'])['unvanlar'] if x['id'] == u)['kisiler'], []); self.assertTrue(self.al(i))

    def test_unvan_kapsami_ve_onay(self):
        u = self.unvan('s1'); self.yetki(u, kapsam='kendi_birim'); self.taslak('s1', self.h(kisiler=['s2']))
        with self.assertRaises(Forbidden): self.taslak('s1', self.h(kisiler=['d1']))
        i = self.onayda()
        with self.assertRaises((Forbidden, Missing)): self.karar('s1', i)
        o = self.unvan('r1', ad='Onay Sorumlusu'); self.yetki(o, False, True); self.assertIn('iptal', self.al(i, 'r1')['eylem']); self.assertEqual(self.karar('r1', i)['durum'], 'yayinda'); self.assertIn('hatirlat', self.al(i, 'r1')['eylem'])
        with self.assertRaises(Forbidden): self.taslak('r1')
        self.yetki(o, True, True, surum=1); j = self.onayda(kim='r1')
        with self.assertRaises(Forbidden): self.karar('r1', j)  # kendi tebliği

    def test_yetkiyi_kim_verir(self):
        u = self.unvan('d1'); p = self.unvan('d1', ad='Depo Personeli')
        for kim in ('haz', 'md', 'd1'):
            with self.subTest(kim), self.assertRaises(Forbidden): self.yetki(u, kim=kim)
        self.assertIsNone(self.t.listele(self.k['haz'])['unvanlar']); A = {x['id'] for x in self.t.listele(self.k['yet'])['unvanlar']}; self.assertIn(u, A); self.assertNotIn(p, A)
        with self.assertRaises(Invalid): self.yetki(p)
        with self.assertRaises(Missing): self.yetki(str(uuid4()))
        self.yetki(u)
        for n in (None, 7):
            with self.subTest(n), self.assertRaises(Conflict): self.yetki(u, surum=n)
        self.assertEqual(self.yetki(u, False, False, surum=1)['version'], 2); self.assertEqual(teblig_duzen._personeli('DEPO PERSONELİ'), True)

    # ---- kütüphane
    def test_kutuphane_surum_surum(self):
        i = self.yayinda(); self.onayda(); e = self.yukle('haz', O.png(), 'Plan.png'); j = str(uuid4()); self.t.yeni_surum(self.k['haz'], j, dict(kaynak=i, version=self.s_no(i)))
        self.t.kaydet(self.k['haz'], j, dict(version=1, veri=self.veri(self.h(kisiler=['d1']), metin='Yeni metin', ekler=[dict(dosya=e, tip='bilgi', kime=None)], degisiklik='Metin yenilendi'))); self.yap('haz', j, 'gonder'); self.karar('yet', j); no = self.al(i)['no']
        L = [g for g in self.ku.listele(self.k['yet'])['items'] if self.x in g['konu']]; self.assertEqual([(g['no'], [(s['id'], s['rev'], s['durum']) for s in g['surumler']]) for g in L], [(no, [(j, 'R1', 'yayinda'), (i, 'R0', 'yenilendi')])])
        a = self.ku.ac(self.k['yet'], i); self.assertEqual((a['metin'][:7], a['no']), ('Birinci', no)); self.ku.ac(self.k['yet'], j, 'yazdir'); self.assertEqual(b''.join(self.ku.dosya(self.k['yet'], j, e)[3]), O.png())
        self.assertEqual([x['islem'] for x in self.ku.ac(self.k['yet'], j)['erisim']], ['ac', 'dosya', 'yazdir'])
        self.yap('yet', j, 'cek', 'Yanlış metin yayımlandı'); self.assertEqual(self.ku.ac(self.k['yet'], j)['durum'], 'geri_cekildi')
        with self.assertRaises(Missing): self.ku.dosya(self.k['yet'], i, e)
        with self.assertRaises(Invalid): self.ku.ac(self.k['yet'], i, 'sil')
        with self.assertRaises(psycopg.Error), self.kok() as c: c.execute('DELETE FROM aidexa_people.teblig_erisim WHERE teblig=%s', (i,))

    def test_kutuphanede_yalniz_yetkili_oldugu(self):
        i = self.yayinda(self.h(kisiler=['d1'])); t = self.taslak(); u = '/admin/hr/notice-archive'
        for x in (i, t, str(uuid4())):
            with self.subTest(x), self.assertRaises(Missing): self.ku.ac(self.k['md'], x)
        self.assertFalse([g for g in self.ku.listele(self.k['md'])['items'] if self.x in g['konu']]); self.assertEqual(self.sql('SELECT count(*) FROM aidexa_people.teblig_erisim WHERE teblig=%s', i), [(0,)])
        self.assertEqual(self.cag('d1', 'GET', u)[0], 403); self.assertEqual(self.cag('amir', 'GET', u + '/' + i)[0], 200); self.assertEqual(self.cag('amir', 'GET', u + '/' + i)[1]['erisim'], [])  # açma kayıtlarını yalnız bütün kurumu gören görür
        for y in ('DELETE', 'PUT'): self.assertIn(self.cag('haz', y, u + '/' + i, {})[0], (403, 404, 405))

    def test_uclar(self):
        s = self.seri(); g = {a: s[a] for a in ('ad', 'kod', 'basamak', 'yil', 'version')}; self.assertEqual(self.cag('haz', 'PUT', '/admin/hr/notice-series/' + s['id'], dict(g, sonraki=s['sonraki'] + 5))[0], 200); self.assertEqual(self.cag('amir', 'PUT', '/admin/hr/notice-series/' + s['id'], dict(g, sonraki=900))[0], 403)
        d = self.t.listele(self.k['haz'])['duzen']; self.assertEqual(self.cag('haz', 'PUT', '/admin/hr/notice-design', {**d, 'logo': True, 'logoYeni': base64.b64encode(O.png()).decode()})[0], 200); lg = self.t.listele(self.k['haz'])['duzen']['logo']
        r = self.istemci('s2').open(self.e.P + '/me/notice-logo/' + lg); self.assertEqual((r.status_code, r.mimetype), (200, 'image/png'))
        self.assertEqual(self.cag('haz', 'PUT', '/admin/hr/notice-numbers', {})[0], 200); u = self.unvan('d1'); v = dict(hazirlar=True, onaylar=False, kapsam='kurum', version=None)
        self.assertEqual([self.cag(k, 'PUT', '/admin/hr/notice-authority/' + u, v)[0] for k in ('haz', 'yet')], [403, 200])


if __name__ == '__main__': unittest.main()
