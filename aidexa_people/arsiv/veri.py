"""EXA-151: Arşiv kayıtları ve İnsan Kaynakları okumaları; bütün SQL buradadır. Tablo ve sütun adları yalnız KOLON listesinden gelir."""
from ..domain import today
from ..izinli import izinler
from ..personnel import WORKING
from . import kurallar as K

S = 'aidexa_people.arsiv_'
KILIT = 8216151  # bütün yazmalar sıraya girer: numara, kapasite ve aralık denetimi aynı anda gelen iki istekte de doğru kalır
KOLON = {t: tuple(k.split()) for t, k in {
    'tur': 'id ad ad_anahtar mudurluk nusha aciklama kaynak seri yaprak paket olcu koli klasor yil_ayri saklama aktif', 'klasor': 'id ad ad_anahtar kapasite aktif',
    'depo': 'id ad ad_anahtar kod birim aciklama', 'oda': 'id depo ad ad_anahtar kod', 'raf': 'no ad oda birim tarih iptal', 'sandik': 'no birim raf tarih iptal', 'koli': 'no birim tur durum sandik tarih iptal',
    'seri': 'id birim tur on_ek ilk son tarih yillar hazir kapandi',
    'paket': 'no birim tur kaynak on_ek ilk son ilk_tarih son_tarih adet aciklama nusha koli tarih klasor_ad kapasite acik yillar yapraklar eksik asama onaylar geri imha imha_tarih iptal',
    'imha': 'no birim asama onaylar yalniz_son tarih kim geri bitis yontem taniklar', 'imha_paket': 'imha paket yer',
    'talep': 'no birim tur belge paket nusha neden tarih iade_plan asama onaylar sahip acan_rol acan teslim iade iade_durum iade_not ret cekildi uzatma kayit',
    'sayim': 'no raf birim tarih kim beklenen eksik fazla', 'aktarim': 'id at tip birim turler adet kim', 'eski': 'id yil birim tur adet kim at'}.items()}
JSON = frozenset('iptal yillar yapraklar onaylar geri teslim ret cekildi uzatma kayit'.split())
ID = {'tur', 'klasor', 'depo', 'oda', 'seri', 'aktarim', 'eski'}  # anahtarı veritabanı verir


def jsonb(v):
    from psycopg.types.json import Jsonb
    return None if v is None else Jsonb(v)


class Depo:
    def __init__(self, c): self.c = c
    def kilit(self): self.c.execute('SELECT pg_advisory_xact_lock(%s)', (KILIT,))
    def hepsi(self, q, *a): return self.c.execute(q, a).fetchall()
    def bir(self, q, *a): return self.c.execute(q, a).fetchone()

    def liste(self, tablo, kosul='', *a, sira=None):
        return self.hepsi('SELECT ' + ','.join(KOLON[tablo]) + ' FROM ' + S + tablo + (' WHERE ' + kosul if kosul else '') + ' ORDER BY ' + (sira or KOLON[tablo][0]), *a)

    def ekle(self, tablo, **r):
        k = [x for x in KOLON[tablo] if x in r]
        x = self.bir('INSERT INTO ' + S + tablo + '(' + ','.join(k) + ') VALUES(' + ','.join(['%s'] * len(k)) + ') RETURNING ' + ('id' if tablo in ID else '1 AS id'), *(jsonb(r[i]) if i in JSON else r[i] for i in k))
        return x['id']

    def degis(self, tablo, anahtar, **r):
        k = [x for x in KOLON[tablo] if x in r]
        self.c.execute('UPDATE ' + S + tablo + ' SET ' + ','.join(x + '=%s' for x in k) + ' WHERE ' + ('id' if tablo in ID else 'no') + '=%s', (*(jsonb(r[i]) if i in JSON else r[i] for i in k), anahtar))

    # ---- ayarlar
    def ayarlar(self): return {r['anahtar']: r['deger'] for r in self.hepsi('SELECT anahtar,deger FROM ' + S + 'ayar')}
    def ayar_yaz(self, ad, deger, kisi):
        self.c.execute('INSERT INTO ' + S + 'ayar(anahtar,deger,updated_by) VALUES(%s,%s,%s) ON CONFLICT(anahtar) DO UPDATE SET deger=excluded.deger,updated_by=excluded.updated_by,updated_at=clock_timestamp()', (ad, jsonb(deger), kisi))

    # ---- iz, bildirim, aynı isteğin ikinci gelişi
    def hareket(self, tur, kayit, islem, birim, kim, kisi):
        self.c.execute('INSERT INTO ' + S + 'hareket(tur,kayit,islem,birim,kim,kisi) VALUES(%s,%s,%s,%s,%s,%s)', (tur, kayit, islem[:1500], birim, kim, kisi))

    def bildir(self, kisiler, anahtar, baslik, metin, ekran, kayit):
        with self.c.cursor() as u:
            u.executemany('INSERT INTO ' + S + 'bildirim(kisi,anahtar,baslik,metin,ekran,kayit) VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT(kisi,anahtar) DO NOTHING', [(x, anahtar[:160], baslik[:200], metin[:1000], ekran, kayit) for x in kisiler])

    def once(self, ident, kisi): return self.bir('SELECT ad,sonuc FROM ' + S + 'islem WHERE id=%s AND kisi=%s', ident, kisi)
    def bitti(self, ident, kisi, ad, sonuc): self.c.execute('INSERT INTO ' + S + 'islem(id,kisi,ad,sonuc) VALUES(%s,%s,%s,%s)', (ident, kisi, ad, jsonb(sonuc)))

    # ---- numara
    def son_no(self, tablo, kosul=''):
        """Verilmiş en büyük numara; iptal edilen ve imha edilen kayıtlar da sayılır, numara yeniden kullanılmaz."""
        return self.bir("SELECT COALESCE(max(substring(no from '([0-9]{1,15})$')::bigint),0) AS n FROM " + S + tablo + (' WHERE ' + kosul if kosul else ''))['n']
    def no_var(self, no): return any(self.bir('SELECT 1 AS v FROM ' + S + t + ' WHERE upper(no)=upper(%s)', no) for t in ('paket', 'koli', 'sandik', 'raf'))

    def cakis(self, on_ek, tur, ilk, son):
        """Aralıkla kesişen ilk kayıt. Aynı aralığın asıl ve suret paketi tek kayıt sayılır; ön eki olmayan numaralar yalnız kendi türünde karşılaştırılır."""
        k = 'on_ek=%s AND ilk<=%s AND son>=%s' + ('' if on_ek else ' AND tur=%s'); a = (on_ek, son, ilk, *(() if on_ek else (tur,)))
        return self.bir('SELECT no,on_ek,ilk,son FROM ' + S + 'paket WHERE iptal IS NULL AND ' + k + " UNION ALL SELECT '',on_ek,ilk,son FROM " + S + 'seri WHERE NOT kapandi AND ' + k + ' ORDER BY ilk LIMIT 1', *a, *a)

    # ---- İnsan Kaynakları (yalnız okuma)
    def birimler(self):
        """Arşiv birimleri: temsilcilikler, şubeler ve tek bir genel merkez; yanında bütün birim ağacının arşiv birimi karşılığı."""
        L = self.hepsi('SELECT u.id,u.code,u.name,u.parent_id,u.active,t.code AS tur FROM aidexa_people.units u LEFT JOIN aidexa_people.unit_types t ON t.id=u.unit_type_id ORDER BY u.name,u.id')
        acik = [r for r in L if r['active']]
        mrk = next((r for t in ('GENEL_MERKEZ', 'GENEL_MUDURLUK') for r in acik if r['tur'] == t), None) or next((r for r in acik if r['parent_id'] is None and r['tur'] not in ('SUBE', 'TEMSILCILIK')), None)
        out, gorulen = {}, set()
        for r in acik:
            tip = K.MERKEZ if mrk and r['id'] == mrk['id'] else {'SUBE': K.SUBE, 'TEMSILCILIK': K.TEMSILCILIK}.get(r['tur'])
            if not tip: continue
            ad = K.MERKEZ if tip == K.MERKEZ else r['name']
            if K.sade(ad) in gorulen: ad += ' (' + r['code'] + ')'
            gorulen.add(K.sade(ad)); out[r['id']] = {'id': r['id'], 'ad': ad, 'tip': tip, 'kod': 'GM' if tip == K.MERKEZ else r['code']}
        ust, yer = {r['id']: r['parent_id'] for r in L}, {}
        for r in L:
            x, adim = r['id'], 0
            while x and x not in out and adim < 50: x = ust.get(x); adim += 1
            yer[r['id']] = x if x in out else mrk and mrk['id']
        return out, yer, mrk and mrk['id']

    def kisiler(self, birim_of):
        """Çalışanlar ve arşivdeki rolleri. Kişinin yetki birimi ayrıca seçilmemişse bağlı olduğu birimdir."""
        g = today(); izin = {r['subject']: r for r in izinler(self.c, g, g)}
        L = self.hepsi("SELECT p.subject,concat_ws(' ',p.first_name,p.last_name) AS ad,p.title,p.unit_id,r.rol,r.birim FROM aidexa_people.person p LEFT JOIN " + S + 'rol r ON r.kisi=p.subject WHERE p.account_type=\'staff\' AND ' + WORKING + ' ORDER BY 2,1', g)
        return {r['subject']: {'kisi': r['subject'], 'ad': r['ad'], 'unvan': r['title'] or '', 'ik': birim_of.get(r['unit_id']), 'birim': r['birim'] or birim_of.get(r['unit_id']), 'rol': r['rol'], 'izin': izin.get(r['subject'])} for r in L}

    def vekiller(self):
        """Bugün geçerli ve önümüzdeki vekâletler: asıl kişi → vekil. Vekil İnsan Kaynakları'nda atanır (A-102)."""
        g = today()
        return self.hepsi("""SELECT principal AS asil,deputy AS vekil,starts,ends,reason AS neden FROM aidexa_people.staff_delegation WHERE status='active' AND ends>=%s
          UNION SELECT subject,deputy,starts,ends,'İzin' FROM aidexa_people.leave_request WHERE status IN ('approved','completed') AND deputy IS NOT NULL AND ends>=%s ORDER BY 3,1,2""", g, g)

    def rol_yaz(self, kisi, rol, birim, kim):
        self.c.execute('INSERT INTO ' + S + 'rol(kisi,rol,birim,updated_by) VALUES(%s,%s,%s,%s) ON CONFLICT(kisi) DO UPDATE SET rol=excluded.rol,birim=excluded.birim,updated_by=excluded.updated_by,updated_at=clock_timestamp()', (kisi, rol, birim, kim))

    # ---- hareket kaydı
    def hareketler(self, birim=None, kayit=None, ara='', bas=None, bit=None, sinir=500):
        k, a = ['true'], []
        for kosul, v in (('birim=ANY(%s)', birim), ('kayit=%s', kayit), ("at>=(%s::date)::timestamp AT TIME ZONE 'Europe/Istanbul'", bas), ("at<(%s::date+1)::timestamp AT TIME ZONE 'Europe/Istanbul'", bit)):
            if v is not None: k.append(kosul); a.append(v)
        if ara: k.append("strpos(lower(concat_ws(' ',tur,kayit,islem,kim)),lower(%s))>0"); a.append(ara)
        return self.hepsi('SELECT at,tur,kayit,islem,birim,kim FROM ' + S + 'hareket WHERE ' + ' AND '.join(k) + ' ORDER BY id DESC LIMIT %s', *a, sinir)
