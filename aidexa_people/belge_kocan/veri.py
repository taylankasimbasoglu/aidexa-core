"""EXA-114: Belge Koçan kayıtları ve İnsan Kaynakları okumaları; bütün SQL buradadır. Tablo ve sütun adları yalnız KOLON listesinden gelir."""
from ..arsiv.veri import Depo as ArsivDepo, jsonb
from ..domain import today
from ..personnel import WORKING
from . import kurallar as K

S = 'aidexa_people.bky_'
KILIT = 8216152  # bütün yazmalar sıraya girer: numara ve seri çakışması denetimi aynı anda gelen iki istekte de doğru kalır
KOLON = {t: tuple(k.split()) for t, k in {
    'tur': 'id ad ad_anahtar sahip bicim nusha adet aktif iade', 'depo': 'id ad ad_anahtar birim sorumlu sorumlu2 aktif', 'rol': 'id kisi rol birim updated_by',
    'giris': 'id no depo karar_no karar_tarih devir tarih kim kisi iptal iptal_kim',
    'talep': 'id no tarih isteyen alan veren gerekce durum adimlar sebep kim kisi at son_at', 'talep_kalem': 'id talep tur miktar onay', 'transfer': 'id no tur talep sebep depo alan alan_depo alan_kisi durum kismi adimlar eksik red tarih gonderim teslim tutanak kim kisi at son_at',
    'iade': 'id no birim depo alan durum kismi adimlar eksik red tarih gonderim teslim tutanak kim kisi at son_at', 'sirtlik': 'id birim ad ad_anahtar kisa', 'klasor': 'id sirtlik no tur', 'klasor_aralik': 'id klasor seri ilk son hane', 'form': 'id form surum tasarim kim kisi at'}.items()}
JSON = ('adimlar', 'tasarim')
KOCAN = 'tur,seri,ilk,son,hane,giris,depo,durum,kalan,zimmet_birim,zimmet_kisi,zimmet_tarih'


class Depo:
    def __init__(self, c): self.c = c
    def kilit(self): self.c.execute('SELECT pg_advisory_xact_lock(%s)', (KILIT,))
    def hepsi(self, q, *a): return self.c.execute(q, a).fetchall()
    def bir(self, q, *a): return self.c.execute(q, a).fetchone()
    def liste(self, tablo): return self.hepsi('SELECT ' + ','.join(KOLON[tablo]) + ' FROM ' + S + tablo + ' ORDER BY id')
    def ekle(self, tablo, **r):
        k = [x for x in KOLON[tablo] if x in r]
        return self.bir('INSERT INTO ' + S + tablo + '(' + ','.join(k) + ') VALUES(' + ','.join(['%s'] * len(k)) + ') RETURNING id', *(jsonb(r[x]) if x in JSON else r[x] for x in k))['id']
    def degis(self, tablo, ident, **r):
        k = [x for x in KOLON[tablo] if x in r]; self.c.execute('UPDATE ' + S + tablo + ' SET ' + ','.join(x + '=%s' for x in k) + ' WHERE id=%s', (*(jsonb(r[x]) if x in JSON else r[x] for x in k), ident))

    # ---- ayar, iz, bildirim, aynı isteğin ikinci gelişi
    def ayarlar(self): return {r['anahtar']: r['deger'] for r in self.hepsi('SELECT anahtar,deger FROM ' + S + 'ayar')}
    def ayar_yaz(self, ad, deger, kisi): self.c.execute('INSERT INTO ' + S + 'ayar(anahtar,deger,updated_by) VALUES(%s,%s,%s) ON CONFLICT(anahtar) DO UPDATE SET deger=excluded.deger,updated_by=excluded.updated_by,updated_at=clock_timestamp()', (ad, jsonb(deger), kisi))
    def hareket(self, tur, kayit, islem, birim, kim, kisi): self.c.execute('INSERT INTO ' + S + 'hareket(tur,kayit,islem,birim,kim,kisi) VALUES(%s,%s,%s,%s,%s,%s)', (tur, str(kayit)[:60], islem[:1500], birim, kim[:300], kisi))
    def bildir(self, kisiler, anahtar, baslik, metin, ekran):
        with self.c.cursor() as u: u.executemany('INSERT INTO ' + S + 'bildirim(kisi,anahtar,baslik,metin,ekran) VALUES(%s,%s,%s,%s,%s) ON CONFLICT(kisi,anahtar) DO NOTHING', [(x, anahtar[:160], baslik[:200], metin[:1000], ekran) for x in kisiler])
    def once(self, ident, kisi): return self.bir('SELECT ad,sonuc FROM ' + S + 'islem WHERE id=%s AND kisi=%s', ident, kisi)
    def bitti(self, ident, kisi, ad, sonuc): self.c.execute('INSERT INTO ' + S + 'islem(id,kisi,ad,sonuc) VALUES(%s,%s,%s,%s)', (ident, kisi, ad, jsonb(sonuc)))

    # ---- numara
    def sayac(self, yil): return {r['kod']: r['son'] for r in self.hepsi('SELECT kod,son FROM ' + S + 'sayac WHERE yil=%s', yil)}
    def sayac_yaz(self, kod, yil, son): self.c.execute('INSERT INTO ' + S + 'sayac(kod,yil,son) VALUES(%s,%s,%s) ON CONFLICT(kod,yil) DO UPDATE SET son=excluded.son', (kod, yil, son))
    def sira(self, kod, yil): return self.bir('INSERT INTO ' + S + 'sayac AS s(kod,yil,son) VALUES(%s,%s,1) ON CONFLICT(kod,yil) DO UPDATE SET son=s.son+1 RETURNING son', kod, yil)['son']

    # ---- belge türünü kullanan birimler
    def kullanan(self):
        out = {}
        for r in self.hepsi('SELECT tur,birim FROM ' + S + 'tur_birim'): out.setdefault(r['tur'], []).append(r['birim'])
        return out
    def kullanan_yaz(self, tur, birimler):
        self.c.execute('DELETE FROM ' + S + 'tur_birim WHERE tur=%s AND NOT birim=ANY(%s)', (tur, birimler))
        for b in birimler: self.c.execute('INSERT INTO ' + S + 'tur_birim(tur,birim) VALUES(%s,%s) ON CONFLICT DO NOTHING', (tur, b))
    def rol_sil(self, ident): self.c.execute('DELETE FROM ' + S + 'rol WHERE id=%s', (ident,))

    # ---- koçan
    def cakis(self, tur, seri, ilk, son): return self.bir('SELECT seri,ilk,son,hane FROM ' + S + 'kocan WHERE tur=%s AND seri=%s AND ilk<=%s AND son>=%s ORDER BY ilk LIMIT 1', tur, seri, son, ilk)
    def kocan_ekle(self, L):
        with self.c.cursor() as u: u.executemany('INSERT INTO ' + S + 'kocan(' + KOCAN + ') VALUES(' + ','.join(['%s'] * 12) + ')', L)
    def kocanlar(self, kosul, *a):
        return self.hepsi("SELECT k.id,k.yolda,k.iade,k.dip,k.zincir,k.tur,k.seri,k.ilk,k.son,k.hane,k.giris,k.depo,k.durum,k.kalan,k.zimmet_birim,k.zimmet_kisi,k.zimmet_tarih,g.tarih,g.no,nullif(concat_ws(' ',p.first_name,p.last_name),'') AS zimmet_ad,d.birim AS depo_birim"
                          ' FROM ' + S + 'kocan k JOIN ' + S + 'giris g ON g.id=k.giris JOIN ' + S + 'depo d ON d.id=k.depo LEFT JOIN aidexa_people.person p ON p.subject=k.zimmet_kisi WHERE ' + kosul + ' ORDER BY k.giris DESC,k.tur,k.seri,k.ilk', *a)
    def turde_kocan(self, tur): return bool(self.bir('SELECT 1 AS v FROM ' + S + 'kocan WHERE tur=%s LIMIT 1', tur))
    def depoda_kocan(self, depo): return bool(self.bir('SELECT 1 AS v FROM ' + S + "kocan WHERE depo=%s AND durum='Stokta' LIMIT 1", depo))

    # ---- talep, transfer, iade
    def satirlar(self, tablo, kosul='true', *a): return self.hepsi('SELECT ' + ','.join(KOLON[tablo]) + ' FROM ' + S + tablo + ' WHERE ' + kosul + ' ORDER BY id', *a)
    def sil(self, tablo, ident): self.c.execute('DELETE FROM ' + S + tablo + ' WHERE id=%s', (ident,))
    def sevk_ekle(self, tr, L):
        with self.c.cursor() as u: u.executemany('INSERT INTO ' + S + 'transfer_kocan(transfer,kocan) VALUES(%s,%s)', [(tr, x) for x in L])
        self.c.execute('UPDATE ' + S + 'kocan SET yolda=%s WHERE id=ANY(%s)', (tr, L))
    def sevk(self, L):
        out = {}
        for r in self.hepsi('SELECT x.transfer,x.geldi,k.id,k.tur,k.seri,k.ilk,k.son,k.hane FROM ' + S + 'transfer_kocan x JOIN ' + S + 'kocan k ON k.id=x.kocan WHERE x.transfer=ANY(%s) ORDER BY k.tur,k.seri,k.ilk', L): out.setdefault(r['transfer'], []).append(r)
        return out
    def sevk_say(self, tr, gelen): self.c.execute('UPDATE ' + S + 'transfer_kocan SET geldi=kocan=ANY(%s) WHERE transfer=%s', (gelen, tr))
    def gonderilen(self, L):
        """Talep ve türe göre yola çıkmış ya da teslim alınmış koçan sayısı; eksik gelen sayılmaz."""
        return {(r['talep'], r['tur']): r['n'] for r in self.hepsi('SELECT t.talep,k.tur,count(*) AS n FROM ' + S + 'transfer t JOIN ' + S + 'transfer_kocan x ON x.transfer=t.id JOIN ' + S + "kocan k ON k.id=x.kocan WHERE t.talep=ANY(%s) AND t.durum NOT IN ('red','iptal') AND x.geldi IS NOT false GROUP BY 1,2", L)}
    def kocan_sec(self, L): return {r['id']: r for r in self.hepsi('SELECT id,tur,seri,ilk,son,hane,depo,durum,kalan,zimmet_birim,zimmet_kisi,zimmet_tarih,zincir,yolda,iade,dip FROM ' + S + 'kocan WHERE id=ANY(%s)', L)}
    def depo_say(self, depo): return {r['tur']: r['n'] for r in self.hepsi('SELECT tur,count(*) AS n FROM ' + S + "kocan WHERE depo=%s AND durum='Stokta' AND yolda IS NULL GROUP BY 1", depo)}
    def iade_kalem(self, L):
        out = {}
        for r in self.hepsi('SELECT x.id,x.iade,x.tur AS cesit,x.geldi,x.kullanim,k.id AS kocan,k.tur,k.seri,k.ilk,k.son,k.hane,u.no,u.tur AS kayit,u.tarih,u.birim FROM ' + S + 'iade_kalem x JOIN ' + S + 'kocan k ON k.id=x.kocan LEFT JOIN ' + S + 'kullanim u ON u.id=x.kullanim WHERE x.iade=ANY(%s) ORDER BY x.tur DESC,k.tur,k.seri,k.ilk,u.no', L): out.setdefault(r['iade'], []).append(r)
        return out

    # ---- kullanım
    YAPRAK = 'SELECT u.id,u.kocan,u.no,u.tur AS kayit,u.etiket,u.tarih,u.aciklama,u.kaynak,u.yazim,u.birim,u.zimmet,u.onay,u.adimlar,u.red,u.depo,u.iade,u.dogru_at,u.kim,u.kisi,u.at,u.onay_at,k.tur,k.seri,k.ilk,k.son,k.hane,k.depo AS kocan_depo,k.zincir,k.zimmet_birim,k.zimmet_kisi,nullif(concat_ws(\' \',p.first_name,p.last_name),\'\') AS zimmet_ad FROM ' + S + 'kullanim u JOIN ' + S + 'kocan k ON k.id=u.kocan JOIN ' + S + 'depo d ON d.id=k.depo LEFT JOIN aidexa_people.person p ON p.subject=u.zimmet WHERE '
    def yapraklar(self, kosul, *a): return self.hepsi(self.YAPRAK + kosul + ' ORDER BY u.tarih DESC,u.id DESC LIMIT 100001', *a)
    def dolu(self, kocan): return {r['no'] for r in self.hepsi('SELECT no FROM ' + S + "kullanim WHERE kocan=%s AND onay<>'red'", kocan)}
    def yaprak_ekle(self, L):
        with self.c.cursor() as u: u.executemany('INSERT INTO ' + S + 'kullanim(kocan,no,tur,etiket,tarih,aciklama,kaynak,yazim,birim,zimmet,adimlar,kim,kisi) VALUES(' + ','.join(['%s'] * 13) + ')', [(*x[:10], jsonb(x[10]), *x[11:]) for x in L])
    def yaprak_onay(self, L):
        with self.c.cursor() as u: u.executemany('UPDATE ' + S + "kullanim SET adimlar=%s,onay=%s,red=%s,onay_at=CASE WHEN %s='onay' THEN clock_timestamp() END WHERE id=%s", [(jsonb(a), o, r, o, i) for i, a, o, r in L])
    def sayilar(self, kosul, *a): return {r['kocan']: (r['ku'], r['ip'], r['za'], r['be']) for r in self.hepsi("SELECT u.kocan,count(*) FILTER(WHERE u.onay='onay' AND u.tur='Kullanım') AS ku,count(*) FILTER(WHERE u.onay='onay' AND u.tur='İptal') AS ip,count(*) FILTER(WHERE u.onay='onay' AND u.tur='Zayi') AS za,count(*) FILTER(WHERE u.onay='bekle') AS be FROM " + S + 'kullanim u JOIN ' + S + 'kocan k ON k.id=u.kocan JOIN ' + S + 'depo d ON d.id=k.depo WHERE ' + kosul + ' GROUP BY 1', *a)}

    # ---- İnsan Kaynakları (yalnız okuma)
    def birimler(self):
        """Bütün birimler; her birinin yapısı (Genel Merkez, şube, temsilcilik) ve o yapının kendisi olan birim."""
        ust_birim, yer, merkez = ArsivDepo.birimler(self); tip = {'Şube': 'sube', 'Temsilcilik': 'tem'}
        L = self.hepsi('SELECT id,code,name,parent_id,active FROM aidexa_people.units ORDER BY name,id'); ad = {r['id']: r['name'] for r in L}; out = {}
        for r in L:
            y = yer.get(r['id'])
            out[r['id']] = {'id': r['id'], 'ad': r['name'], 'kod': r['code'], 'ust': r['parent_id'], 'ust_ad': ad.get(r['parent_id'], ''), 'aktif': r['active'], 'yapi': tip.get(ust_birim[y]['tip'], 'gm') if y else 'gm', 'yer': y}
        return out, merkez

    def kisiler(self):
        """Çalışanlar: ad, unvan, birim, sicil numarası."""
        return {r['subject']: r for r in self.hepsi("SELECT p.subject,concat_ws(' ',p.first_name,p.last_name) AS ad,p.title AS unvan,p.unit_id AS birim,p.registry_no AS sicil FROM aidexa_people.person p WHERE p.account_type='staff' AND " + WORKING + ' ORDER BY 2,1', today())}
    def adi(self, sub): r = self.bir("SELECT concat_ws(' ',first_name,last_name) AS ad FROM aidexa_people.person WHERE subject=%s", sub); return r and r['ad']
