"""EXA-16: Dokümantasyon Yönetimi'nin kayıtları ve İnsan Kaynakları okumaları; bütün SQL buradadır."""
from ..domain import today
from ..izinli import izinler
from ..personnel import WORKING, managers
from .kurallar import Kurum

S = 'aidexa_people.dokumantasyon_'
SURUM = 'SELECT s.id,s.dokuman,s.no,s.durum,s.dosya,s.kisi,s.kisi_ad,s.tarih,s.aciklama,s.gecer,s.geri,s.serbest,s.onaylar,s.onay_tur,s.deneme,s.adim_tarih,s.yayin_tarih,s.yayinlayan_ad,f.uzanti,f.kisi AS yukleyen FROM ' + S + 'surum s JOIN ' + S + 'dosya f ON f.id=s.dosya '
KILIT = 8216016  # bütün yazmalar sıraya girer: aynı ad ve onay adımı denetimi aynı anda gelen iki istekte de doğru kalır


def jsonb(v):
    from psycopg.types.json import Jsonb
    return Jsonb(v)


class Depo:
    def __init__(self, c): self.c = c
    def kilit(self): self.c.execute('SELECT pg_advisory_xact_lock(%s)', (KILIT,))
    def hepsi(self, q, *a): return self.c.execute(q, a).fetchall()
    def bir(self, q, *a): return self.c.execute(q, a).fetchone()

    # ---- İnsan Kaynakları (yalnız okuma)
    def kurum(self):
        g = today()
        birimler = {r['id']: r for r in self.hepsi('SELECT u.id,u.name,u.parent_id,u.manager_subject,u.functional_unit_id,u.active,t.code AS tur FROM aidexa_people.units u LEFT JOIN aidexa_people.unit_types t ON t.id=u.unit_type_id ORDER BY u.name,u.id')}
        L = self.hepsi("SELECT p.subject,concat_ws(' ',p.first_name,p.last_name) AS ad,p.title,p.unit_id FROM aidexa_people.person p WHERE p.account_type='staff' AND " + WORKING + ' ORDER BY 2,1', g)
        elle = {r['subject']: r for r in self.hepsi('SELECT subject,manager_subject,starts FROM aidexa_people.person_manager')}
        amir = {k: v['manager'] for k, v in managers([{'subject': r['subject'], 'unit_id': r['unit_id'], 'active': True} for r in L], birimler, elle, g).items() if v['manager']}
        izin = {}
        for r in izinler(self.c, g, g):
            x = izin.setdefault(r['subject'], {'bitis': r['ends'], 'vekil': None, 'izinli': True}); x['bitis'] = max(x['bitis'], r['ends']); x['vekil'] = x['vekil'] or r['vekil']
        for r in self.hepsi("SELECT principal,deputy,ends FROM aidexa_people.staff_delegation WHERE status='active' AND starts<=%s AND ends>=%s ORDER BY starts,deputy", g, g):
            x = izin.setdefault(r['principal'], {'bitis': r['ends'], 'vekil': None, 'izinli': False}); x['vekil'] = x['vekil'] or r['deputy']
        y = self.bir('SELECT deger FROM ' + S + "ayar WHERE anahtar='yonetici'")
        return Kurum(birimler, {r['subject']: {'ad': r['ad'], 'unvan': r['title'] or '', 'birim': r['unit_id']} for r in L}, amir, izin, y and y['deger'])

    # ---- tanımlar
    def tipler(self): return self.hepsi('SELECT id,ad,kod,kalite,simge,onay_tur,onaylayanlar,onay_gun,surum,aktif FROM ' + S + 'tip ORDER BY sira,id')
    def odalar(self): return self.hepsi('SELECT id,ad,aciklama FROM ' + S + 'oda ORDER BY ad_anahtar')
    def dolaplar(self): return self.hepsi('SELECT id,oda,birim,ad,tipler,surum FROM ' + S + 'dolap ORDER BY ad_anahtar,id')
    def klasorler(self): return self.hepsi('SELECT id,dolap,ad FROM ' + S + 'klasor ORDER BY ad_anahtar,id')
    def yetkiler(self):
        out = {}
        for r in self.hepsi('SELECT dolap,kisi,duzey FROM ' + S + 'yetki'): out.setdefault(r['dolap'], {})[r['kisi']] = r['duzey']
        return out
    def talepciler(self): return {r['birim']: r['kisi'] for r in self.hepsi('SELECT birim,kisi FROM ' + S + 'talepci')}
    def talepler(self): return self.hepsi('SELECT id,birim,kisi,kisi_ad,tur,ad,neden,durum,onaylar,ret_neden,ret_ad,tarih FROM ' + S + 'talep ORDER BY id DESC LIMIT 2000')

    def oda_var(self, a): return bool(self.bir('SELECT 1 AS v FROM ' + S + 'oda WHERE ad_anahtar=%s', a))
    def oda_ekle(self, ad, a, aciklama): return self.bir('INSERT INTO ' + S + 'oda(ad,ad_anahtar,aciklama) VALUES(%s,%s,%s) RETURNING id', ad, a, aciklama)['id']
    def dolap_var(self, birim, a, haric=None): return bool(self.bir('SELECT 1 AS v FROM ' + S + 'dolap WHERE birim=%s AND ad_anahtar=%s AND id IS DISTINCT FROM %s', birim, a, haric))
    def dolap_ekle(self, oda, birim, ad, a, tipler): return self.bir('INSERT INTO ' + S + 'dolap(oda,birim,ad,ad_anahtar,tipler) VALUES(%s,%s,%s,%s,%s) RETURNING id', oda, birim, ad, a, tipler)['id']
    def dolap_degis(self, no, oda, ad, a, tipler): self.c.execute('UPDATE ' + S + 'dolap SET oda=%s,ad=%s,ad_anahtar=%s,tipler=%s,surum=surum+1 WHERE id=%s', (oda, ad, a, tipler, no))
    def klasor_ekle(self, dolap, ad, a): return self.bir('INSERT INTO ' + S + 'klasor(dolap,ad,ad_anahtar) VALUES(%s,%s,%s) ON CONFLICT(dolap,ad_anahtar) DO NOTHING RETURNING id', dolap, ad, a)
    def yetki_yaz(self, dolap, yeni):
        self.c.execute('DELETE FROM ' + S + 'yetki WHERE dolap=%s', (dolap,))
        for k, d in yeni.items(): self.c.execute('INSERT INTO ' + S + 'yetki(dolap,kisi,duzey) VALUES(%s,%s,%s)', (dolap, k, d))
        self.c.execute('UPDATE ' + S + 'dolap SET surum=surum+1 WHERE id=%s', (dolap,))
    def talepci_yaz(self, birim, kisi, veren):
        if kisi: self.c.execute('INSERT INTO ' + S + 'talepci(birim,kisi,veren) VALUES(%s,%s,%s) ON CONFLICT(birim) DO UPDATE SET kisi=excluded.kisi,veren=excluded.veren,at=clock_timestamp()', (birim, kisi, veren))
        else: self.c.execute('DELETE FROM ' + S + 'talepci WHERE birim=%s', (birim,))
    def ayar_yaz(self, ad, deger, kisi):
        self.c.execute('INSERT INTO ' + S + 'ayar(anahtar,deger,updated_by) VALUES(%s,%s,%s) ON CONFLICT(anahtar) DO UPDATE SET deger=excluded.deger,updated_by=excluded.updated_by,updated_at=clock_timestamp()', (ad, jsonb(deger), kisi))

    # ---- talep
    def talep_ekle(self, birim, kisi, ad_soyad, tur, ad, neden):
        return self.bir('INSERT INTO ' + S + 'talep(birim,kisi,kisi_ad,tur,ad,neden,tarih) VALUES(%s,%s,%s,%s,%s,%s,%s) RETURNING id', birim, kisi, ad_soyad[:200], tur, ad, neden, today())['id']
    def talep_ilerlet(self, no, durum, onaylar): self.c.execute('UPDATE ' + S + 'talep SET durum=%s,onaylar=%s WHERE id=%s', (durum, jsonb(onaylar), no))
    def talep_reddet(self, no, neden, kim): self.c.execute('UPDATE ' + S + "talep SET durum='ret',ret_neden=%s,ret_ad=%s WHERE id=%s", (neden, kim[:400], no))

    def gorevli(self, kisi):
        """Kişi bir birimin yöneticisi ya da bugün izindeki veya görevini devretmiş bir yöneticinin vekili mi? Her sayfada sorulduğu için kurumun tamamı okunmaz."""
        g = today()
        return bool(self.bir("""SELECT 1 AS v FROM aidexa_people.units u WHERE u.active AND u.manager_subject IS NOT NULL AND (u.manager_subject=%s
            OR EXISTS(SELECT 1 FROM aidexa_people.leave_request l WHERE l.subject=u.manager_subject AND l.deputy=%s AND l.status IN ('approved','completed') AND l.starts<=%s AND l.ends>=%s)
            OR EXISTS(SELECT 1 FROM aidexa_people.staff_delegation d WHERE d.principal=u.manager_subject AND d.deputy=%s AND d.status='active' AND d.starts<=%s AND d.ends>=%s)) LIMIT 1""", kisi, kisi, g, g, kisi, g, g))
    def talep_acik(self): return self.hepsi('SELECT id,birim,kisi,tur,ad,durum FROM ' + S + "talep WHERE durum IN ('birim','gm')")

    # ---- doküman ve sürüm
    def ayarlar(self): return {r['anahtar']: r['deger'] for r in self.hepsi('SELECT anahtar,deger FROM ' + S + 'ayar')}
    def tip_var(self, a): return bool(self.bir('SELECT 1 AS v FROM ' + S + 'tip WHERE ad_anahtar=%s', a))
    def tip_kod_var(self, kod, haric=None): return bool(self.bir('SELECT 1 AS v FROM ' + S + 'tip WHERE kod=%s AND id IS DISTINCT FROM %s', kod, haric))
    def tip_ekle(self, ad, a, x): return self.bir('INSERT INTO ' + S + "tip(ad,ad_anahtar,kod,kalite,simge,onay_tur,onaylayanlar,onay_gun,sira) SELECT %s,%s,%s,%s,%s,%s,%s,%s,coalesce(max(sira),0)+10 FROM " + S + 'tip RETURNING id', ad, a, x['kod'], x['kalite'], 'dokuman-kalite' if x['kalite'] else 'dokuman-sablon', x['onay_tur'], x['onaylayanlar'], x['onay_gun'])['id']
    def dokumanlar(self):
        """Bütün dokümanlar; y: yayındaki sürüm, c: hazırlanan sürüm (yoksa None)."""
        D = {r['id']: {**r, 'y': None, 'c': None} for r in self.hepsi('SELECT id,no,ad,tip,dolap,klasor,sorumlu,firma,gecer,hassas,ozel,arsiv_no,surum FROM ' + S + 'dokuman ORDER BY id')}
        for r in self.hepsi(SURUM + "WHERE s.durum IN ('yayinda','calisma','taslak','onay','yayin')"):
            if r['dokuman'] in D: D[r['dokuman']]['y' if r['durum'] == 'yayinda' else 'c'] = r
        return D
    def surumler(self, dokuman): return self.hepsi(SURUM + 'WHERE s.dokuman=%s ORDER BY s.id DESC', dokuman)
    def surum(self, no): return self.bir(SURUM + 'WHERE s.id=%s', no)
    def sira_no(self, kod):
        """Kodun sıradaki numarası. Doküman satırı silinmediği için numara ikinci kez verilmez (DOC-K26)."""
        return self.bir('SELECT coalesce(max(substr(no,%s)::bigint),0)+1 AS n FROM ' + S + 'dokuman WHERE left(no,%s)=%s', len(kod) + 2, len(kod) + 1, kod + '-')['n']
    def _ekle(self, tablo, x): return self.bir('INSERT INTO ' + S + tablo + '(' + ','.join(x) + ') VALUES(' + ','.join(['%s'] * len(x)) + ') RETURNING id', *x.values())['id']  # alan adları yalnız koddan gelir
    def _yaz(self, tablo, no, x, ek=''): self.c.execute('UPDATE ' + S + tablo + ' SET ' + ','.join(a + '=%s' for a in x) + ek + ' WHERE id=%s', (*x.values(), no))
    def dokuman_ekle(self, **x): return self._ekle('dokuman', x)
    def dokuman_yaz(self, no, **x):
        if x: self._yaz('dokuman', no, x, ',surum=surum+1')
        else: self.c.execute('UPDATE ' + S + 'dokuman SET surum=surum+1 WHERE id=%s', (no,))
    def surum_ekle(self, **x): return self._ekle('surum', {**x, 'tarih': today()})
    def surum_yaz(self, no, **x): self._yaz('surum', no, {**x, 'onaylar': jsonb(x['onaylar'])} if 'onaylar' in x else x)
    def tip_yaz(self, no, **x): self._yaz('tip', no, x, ',surum=surum+1')
    def arsiv_no_var(self, n, haric): return bool(self.bir('SELECT 1 AS v FROM ' + S + 'dokuman WHERE upper(arsiv_no)=upper(%s) AND id IS DISTINCT FROM %s', n, haric))
    def dosya(self, ident, kisi):
        """Yükleyenin, taramadan geçmiş ve henüz bir sürüme bağlanmamış dosyası."""
        return self.bir('SELECT id,ad,uzanti FROM ' + S + "dosya d WHERE id=%s AND kisi=%s AND durum='temiz' AND NOT EXISTS(SELECT 1 FROM " + S + 'surum s WHERE s.dosya=d.id) FOR UPDATE', ident, kisi)
    def dosya_bilgi(self, ident): return self.bir('SELECT id,uzanti,boyut,parca FROM ' + S + 'dosya WHERE id=%s', ident)
    def hareketler(self, no, n=300): return self.hepsi('SELECT at,islem,kim FROM ' + S + "hareket WHERE konu='dokuman' AND kayit=%s ORDER BY id DESC LIMIT %s", str(no), n)
    def son_hareketler(self, duzer, okur):
        """Salt okunur yetkili yalnız yayınları görür; yayınlanmamış çalışmanın hareketi ona gösterilmez."""
        f = lambda L: [str(x) for x in L]
        return self.hepsi('SELECT at,kayit,islem,kim FROM ' + S + "hareket WHERE konu='dokuman' AND (kayit=ANY(%s) AND islem !~ '^R[0-9]+ görüntülendi$' OR kayit=ANY(%s) AND islem ~ '^R[0-9]+ yayınlandı$') ORDER BY id DESC LIMIT 7", f(duzer), f(okur))
    def ayrilan(self, kisiler):
        """Artık çalışmayan kişilerin adı ve eski yöneticisi: {kişi: (ad, elle seçilen amir, birim)} (DOC-K19)."""
        return {r['subject']: r for r in self.hepsi("SELECT p.subject,concat_ws(' ',p.first_name,p.last_name) AS ad,p.unit_id,m.manager_subject AS amir FROM aidexa_people.person p LEFT JOIN aidexa_people.person_manager m ON m.subject=p.subject WHERE p.subject=ANY(%s)", list(kisiler))} if kisiler else {}
    def sahipsiz(self, kisi):
        """Sorumlusu ayrılmış doküman var mı ve kişi bunu devralacak biri olabilir mi?"""
        return bool(self.bir('SELECT 1 AS v FROM ' + S + 'dokuman d WHERE NOT EXISTS(SELECT 1 FROM aidexa_people.person p WHERE p.subject=d.sorumlu AND ' + WORKING + ') LIMIT 1', today())
                    and (self.gorevli(kisi) or self.bir('SELECT 1 AS v FROM aidexa_people.person_manager WHERE manager_subject=%s LIMIT 1', kisi)))
    def onay_gorevlisi(self, kisi):
        """Kişi, açık bir doküman onayının sahibi, böyle birinin vekili, birim yöneticisi ya da doküman yöneticisi olabilir mi? Zil her açılışta sorduğu için kurumun tamamı okunmaz."""
        if not self.bir('SELECT 1 AS v FROM ' + S + "surum WHERE durum IN ('onay','yayin') LIMIT 1"): return False
        g = today()
        return bool(self.gorevli(kisi) or self.bir('SELECT 1 AS v FROM ' + S + "ayar WHERE anahtar='yonetici' AND deger=to_jsonb(%s::text)", kisi) or self.bir('SELECT 1 AS v FROM ' + S + "surum WHERE durum='onay' AND onaylar @> jsonb_build_array(jsonb_build_object('asil',%s::text)) LIMIT 1", kisi)
                    or self.bir("SELECT 1 AS v FROM aidexa_people.leave_request WHERE deputy=%s AND status IN ('approved','completed') AND starts<=%s AND ends>=%s LIMIT 1", kisi, g, g) or self.bir("SELECT 1 AS v FROM aidexa_people.staff_delegation WHERE deputy=%s AND status='active' AND starts<=%s AND ends>=%s LIMIT 1", kisi, g, g)
                    or self.bir('SELECT 1 AS v FROM ' + S + "yetki WHERE kisi=%s AND duzey='tam' LIMIT 1", kisi) or self.bir('SELECT 1 AS v FROM aidexa_people.person_manager WHERE manager_subject=%s LIMIT 1', kisi) or self.bir("SELECT 1 AS v FROM aidexa_people.person WHERE subject=%s AND title='Genel Müdür'", kisi))

    # ---- iz, bildirim, aynı isteğin ikinci gelişi
    def hareket(self, konu, kayit, islem, kim, kisi): self.c.execute('INSERT INTO ' + S + 'hareket(konu,kayit,islem,kim,kisi) VALUES(%s,%s,%s,%s,%s)', (konu, str(kayit), islem[:2000], kim[:400], kisi))
    def bildir(self, kisi, anahtar, baslik, metin, ekran, acil=False):
        self.c.execute('INSERT INTO ' + S + 'bildirim(kisi,anahtar,baslik,metin,ekran,acil) SELECT %s,%s,%s,%s,%s,%s WHERE EXISTS(SELECT 1 FROM aidexa_people.person WHERE subject=%s) ON CONFLICT(kisi,anahtar) DO NOTHING', (kisi, anahtar[:160], baslik[:200], metin[:1000], ekran, acil, kisi))
    def once(self, ident, kisi): return self.bir('SELECT ad,sonuc FROM ' + S + 'islem WHERE id=%s AND kisi=%s', ident, kisi)
    def bitti(self, ident, kisi, ad, sonuc): self.c.execute('INSERT INTO ' + S + 'islem(id,kisi,ad,sonuc) VALUES(%s,%s,%s,%s)', (ident, kisi, ad, jsonb(sonuc)))
