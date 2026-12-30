"""Beden Ölçü kayıtları; modülün bütün SQL'i burada. Her nesne tek veritabanı işlemi (c) içinde çalışır."""
import json

from psycopg.types.json import Jsonb

S = 'aidexa_people.'
YER = ('GENEL_MUDURLUK', 'SUBE', 'TEMSILCILIK')
AILE = 'id,dagitim,no,ad,tel,il,ilce,mah,nokta,yeni_adres,durum,kontrol,dil,hazir,mesaj,metin,pdf,elle,anahtar,bag_kapali,bitis,gun,acik_gun,hatirlatma,teslim_hazir,teslim_giden,kisi,form_anahtar,form,form_at,updated_at'
AILE_ALAN = frozenset(AILE.split(',')) - {'id', 'dagitim', 'updated_at'}
DAG_ALAN = frozenset('ad nokta_secen noktalar ic sure acik kapanis_at kapatan mesaj sms hatirlatma teslim_metni teslim'.split())
IS_SAKLA = 7  # gün; üretilen Excel ve PDF dosyaları bu süre sonunda boşaltılır


class Veri:
    def __init__(self, c): self.c = c
    def _hepsi(self, q, p=()): return self.c.execute(q, p).fetchall()
    def _tek(self, q, p=()): return self.c.execute(q, p).fetchone()
    def _guncelle(self, tablo, izinli, kosul, p, d, ek=''):
        if not d.keys() <= izinli: raise ValueError('Bilinmeyen alan')
        k = list(d); self.c.execute(f"UPDATE {S}{tablo} SET {','.join(x + '=%s' for x in k)}{ek} WHERE {kosul}", [Jsonb(d[x]) if isinstance(d[x], dict) else d[x] for x in k] + list(p))

    def hazir(self): return bool(self._tek("SELECT to_regclass('aidexa_people.beden_tanim') t")['t'])

    # ---------- kişi ve birim ----------
    def kisi(self, sub): return self._tek(f"SELECT subject,first_name||' '||last_name AS ad,unit_id,active,account_type FROM {S}person WHERE subject=%s", (sub,))
    def yerler(self): return self._hepsi(f"SELECT u.id,u.name FROM {S}units u JOIN {S}unit_types t ON t.id=u.unit_type_id WHERE t.code=ANY(%s) AND (u.active OR EXISTS(SELECT 1 FROM {S}beden_dagitim d WHERE d.birim=u.id)) ORDER BY u.name", (list(YER),))
    def yeri(self, birim):
        """Birimin bağlı olduğu en yakın temsilcilik, şube ya da genel müdürlük."""
        return self._tek(f"""WITH RECURSIVE z(id,parent_id,name,tip,n) AS (SELECT id,parent_id,name,unit_type_id,0 FROM {S}units WHERE id=%s
            UNION ALL SELECT u.id,u.parent_id,u.name,u.unit_type_id,z.n+1 FROM {S}units u JOIN z ON u.id=z.parent_id WHERE z.n<50)
            SELECT z.id,z.name FROM z JOIN {S}unit_types t ON t.id=z.tip WHERE t.code=ANY(%s) ORDER BY z.n LIMIT 1""", (birim, list(YER)))

    # ---------- tanımlar ----------
    def tanim(self, ad, birim=None): r = self._tek(f'SELECT veri FROM {S}beden_tanim WHERE ad=%s AND birim IS NOT DISTINCT FROM %s', (ad, birim)); return r and r['veri']
    def tanim_kilitle(self): self.c.execute('SELECT pg_advisory_xact_lock(8216090)')
    def tanim_yaz(self, ad, birim, veri, kim):
        self.c.execute(f'INSERT INTO {S}beden_tanim(ad,birim,veri,updated_by) VALUES(%s,%s,%s,%s) ON CONFLICT(ad,birim) DO UPDATE SET veri=EXCLUDED.veri,updated_by=EXCLUDED.updated_by,updated_at=clock_timestamp()', (ad, birim, Jsonb(veri), kim))
    def noktalar(self, birimler): return self._hepsi(f'SELECT * FROM {S}beden_nokta WHERE birim=ANY(%s) ORDER BY birim,no', (list(birimler),))
    def nokta(self, i): return self._tek(f'SELECT * FROM {S}beden_nokta WHERE id=%s FOR UPDATE', (i,))
    def nokta_ekle(self, birim, d):
        self.c.execute('SELECT pg_advisory_xact_lock(8216091)')
        return self._tek(f"INSERT INTO {S}beden_nokta(birim,no,tr,ar,fa,so,il,ilce,adres,harita,sira) SELECT %s,coalesce(max(no),0)+1,%s,%s,%s,%s,%s,%s,%s,%s,%s FROM {S}beden_nokta WHERE birim=%s RETURNING id",
                         (birim, *(d[k] for k in ('tr', 'ar', 'fa', 'so', 'il', 'ilce', 'adres', 'harita', 'sira')), birim))['id']
    def nokta_yaz(self, i, d): self._guncelle('beden_nokta', frozenset('tr ar fa so il ilce adres harita sira aktif'.split()), 'id=%s', (i,), d)

    # ---------- dağıtım ----------
    def dagitimlar(self, birimler):
        return self._hepsi(f"""SELECT d.*,d.kapanis_at+interval '6 months' AS silinecek_at,u.name AS birim_ad,p.first_name||' '||p.last_name AS kapatan_ad,coalesce(s.aktif,0) aktif,coalesce(s.gelen,0) gelen,coalesce(s.bekleyen,0) bekleyen,coalesce(s.kontrol,0) kontrol
            FROM {S}beden_dagitim d JOIN {S}units u ON u.id=d.birim LEFT JOIN {S}person p ON p.subject=d.kapatan
            LEFT JOIN (SELECT dagitim,count(*) aktif,count(*) FILTER(WHERE kisi>0) gelen,count(*) FILTER(WHERE NOT mesaj AND kisi=0) bekleyen,count(*) FILTER(WHERE durum='Kontrol Gerekli') kontrol FROM {S}beden_aile WHERE durum<>'İptal' GROUP BY dagitim) s ON s.dagitim=d.id
            WHERE d.birim=ANY(%s) ORDER BY d.id DESC""", (list(birimler),))
    def dagitim(self, i, kilit='SHARE'):
        """kilit SHARE: aynı dağıtımda işlemler yan yana yürür; dağıtımı kapatma (UPDATE) onları bekler."""
        return self._tek(f'SELECT d.*,(SELECT name FROM {S}units WHERE id=d.birim) AS birim_ad FROM {S}beden_dagitim d WHERE id=%s FOR {kilit}', (i,))
    def dagitim_ekle(self, d): return self._tek(f'INSERT INTO {S}beden_dagitim(birim,ad,nokta_secen,noktalar,ic,sure,mesaj,sms,hatirlatma,teslim_metni,acan) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id',
                                                [d[k] for k in ('birim', 'ad', 'nokta_secen', 'noktalar', 'ic', 'sure', 'mesaj', 'sms', 'hatirlatma', 'teslim_metni', 'acan')])['id']
    def dagitim_yaz(self, i, d): self._guncelle('beden_dagitim', DAG_ALAN, 'id=%s', (i,), d)

    def suresi_dolani_sil(self): return self._tek(f'SELECT {S}beden_sil() i')['i']  # kapanıştan 6 ay sonra; süre 091'deki işlevde

    # ---------- aile ----------
    def aileler(self, dag, sonra=None): return self._hepsi(f'SELECT {AILE} FROM {S}beden_aile WHERE dagitim=%s AND (%s::timestamptz IS NULL OR updated_at>=%s) ORDER BY id DESC', (dag, sonra, sonra))
    def form_bekleyen(self, dag, kilit):
        """Formu ailede olan var mı: hiç gelmemiş ya da düzeltmesi için yeniden açılmış."""
        return self._tek(f"SELECT EXISTS(SELECT 1 FROM {S}beden_aile WHERE dagitim=%s AND durum<>'İptal' AND (kisi=0 OR acik_gun IS NOT NULL AND durum<>ALL(%s))) v", (dag, list(kilit)))['v']
    def aile_kilitle(self, dag, ids): return self._hepsi(f'SELECT {AILE} FROM {S}beden_aile WHERE dagitim=%s AND id=ANY(%s) ORDER BY id FOR UPDATE', (dag, list(ids)))
    def aile_anahtar(self, anahtar, kilit=False): return self._tek(f'SELECT {AILE} FROM {S}beden_aile WHERE anahtar=%s' + (' FOR UPDATE' if kilit else ''), (anahtar,))
    def aile_ekle(self, dag, d, no_duz, anahtar):
        r = self._tek(f'INSERT INTO {S}beden_aile(dagitim,no,no_duz,ad,tel,il,ilce,mah,nokta,anahtar) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(dagitim,no_duz) DO NOTHING RETURNING id',
                      (dag, d['no'], no_duz, d['ad'], d['tel'], d['il'], d['ilce'], d['mah'], d.get('nokta'), anahtar))
        return r and r['id']
    def aile_yaz(self, i, d): self._guncelle('beden_aile', AILE_ALAN, 'id=%s', (i,), d, ',updated_at=clock_timestamp()' if d else 'updated_at=clock_timestamp()')

    # ---------- geçmiş ----------
    def gecmis_ekle(self, aile, metin, eski, yeni, kaynak, kim): self.c.execute(f'INSERT INTO {S}beden_gecmis(aile,metin,eski,yeni,kaynak,kim) VALUES(%s,%s,%s,%s,%s,%s)', (aile, metin[:1500], eski, yeni, kaynak, kim))
    def gecmis(self, aileler):
        out = {}
        for r in self._hepsi(f"SELECT g.aile,g.at,g.metin,g.eski,g.yeni,g.kaynak,p.first_name||' '||p.last_name AS ad FROM {S}beden_gecmis g LEFT JOIN {S}person p ON p.subject=g.kim WHERE g.aile=ANY(%s) ORDER BY g.id DESC", (list(aileler),)): out.setdefault(r['aile'], []).append(r)
        return out

    # ---------- raporlar ----------
    def raporlar(self, dag):
        return self._hepsi(f"""SELECT r.*,x.ids,x.bozuk FROM {S}beden_rapor r JOIN LATERAL (SELECT array_agg(aile ORDER BY sira) ids,coalesce(array_agg(aile ORDER BY sira) FILTER(WHERE bozuk),'{{}}') bozuk FROM {S}beden_rapor_aile WHERE rapor=r.id) x ON true
            WHERE r.dagitim=%s ORDER BY r.id DESC""", (dag,))
    def rapor(self, i): return self._tek(f'SELECT * FROM {S}beden_rapor WHERE id=%s', (i,))
    def rapor_ekle(self, dag, nokta, kim, kisi, no, veri, aileler):
        i = self._tek(f'INSERT INTO {S}beden_rapor(dagitim,nokta,kim,kisi,veri_anahtar,veri) VALUES(%s,%s,%s,%s,%s,%s) RETURNING id', (dag, nokta, kim, kisi, no, veri))['id']
        for s, a in enumerate(aileler): self.c.execute(f'INSERT INTO {S}beden_rapor_aile(rapor,aile,sira) VALUES(%s,%s,%s)', (i, a, s))
        return i
    def pdf_boz(self, aileler): self.c.execute(f'UPDATE {S}beden_rapor_aile SET bozuk=true WHERE aile=ANY(%s) AND NOT bozuk', (list(aileler),))

    # ---------- iş kuyruğu ----------
    def is_ekle(self, birim, dag, tur, ilgili, veri, kim): return self._tek(f'INSERT INTO {S}beden_is(birim,dagitim,tur,ilgili,veri,isteyen) VALUES(%s,%s,%s,%s,%s,%s) RETURNING id', (birim, dag, tur, ilgili[:200], Jsonb(veri), kim))['id']
    def isler(self, birimler): return self._hepsi(f'SELECT id,birim,dagitim,tur,ilgili,durum,deneme,sonuc,updated_at,dosya_adi,dosya IS NOT NULL AS dosya_var FROM {S}beden_is WHERE birim=ANY(%s) ORDER BY id DESC LIMIT 200', (list(birimler),))
    def is_(self, i): return self._tek(f'SELECT * FROM {S}beden_is WHERE id=%s', (i,))
    def is_al(self, i=None, azami=None):
        """Bekleyen ya da hatalı bir işi üstlenir; aynı işi iki iş parçacığı alamaz. Yarıda kalmış iş 5 dakika sonra yeniden alınır."""
        k, p = ('id=%s', [i]) if i is not None else ("true", [])
        return self._tek(f"""UPDATE {S}beden_is SET durum='Çalışıyor',deneme=deneme+1,sonuc='Çalışıyor',updated_at=clock_timestamp() WHERE id=(SELECT id FROM {S}beden_is
            WHERE {k} AND (durum IN ('Bekliyor','Hata') OR durum='Çalışıyor' AND updated_at<clock_timestamp()-interval '5 minutes') AND (%s::int IS NULL OR deneme<%s) ORDER BY updated_at LIMIT 1 FOR UPDATE SKIP LOCKED) RETURNING *""", p + [azami, azami])
    def bekleyenler(self, deneme, birimler=None):
        """Sıradaki işler; deneme hakkı bitenler (tukendi) en sonda gelir, yeni işlerin önünü kapatmaz. deneme: temsilciliğin ayarı yoksa geçerli sınır."""
        return self._hepsi(f"""SELECT i.id,i.deneme>=coalesce((t.veri->>'deneme')::int,%s) AS tukendi FROM {S}beden_is i LEFT JOIN {S}beden_tanim t ON t.ad='genel' AND t.birim=i.birim
            WHERE (i.durum IN ('Bekliyor','Hata') OR i.durum='Çalışıyor' AND i.updated_at<clock_timestamp()-interval '5 minutes') AND (%s::uuid[] IS NULL OR i.birim=ANY(%s)) ORDER BY tukendi,i.updated_at LIMIT 200""", (deneme, birimler, birimler))
    def is_bitti(self, i, durum, sonuc, ad=None, no=None, dosya=None):
        self.c.execute(f'UPDATE {S}beden_is SET durum=%s,sonuc=%s,dosya_adi=coalesce(%s,dosya_adi),dosya_anahtar=%s,dosya=%s,updated_at=clock_timestamp() WHERE id=%s', (durum, sonuc[:300], ad, no, dosya, i))
    def dosya_temizle(self): self.c.execute(f"UPDATE {S}beden_is SET dosya=NULL,dosya_anahtar=NULL WHERE dosya IS NOT NULL AND updated_at<clock_timestamp()-make_interval(days=>{IS_SAKLA})")


def coz(ham): return json.loads(bytes(ham).decode('utf-8'))
def paketle(v): return json.dumps(v, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
