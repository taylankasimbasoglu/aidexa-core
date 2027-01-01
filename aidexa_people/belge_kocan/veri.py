"""EXA-114: Belge Koçan kayıtları ve İnsan Kaynakları okumaları; bütün SQL buradadır. Tablo ve sütun adları yalnız KOLON listesinden gelir."""
from ..arsiv.veri import Depo as ArsivDepo, jsonb
from ..domain import today
from ..personnel import WORKING
from . import kurallar as K

S = 'aidexa_people.bky_'
KILIT = 8216152  # bütün yazmalar sıraya girer: numara ve seri çakışması denetimi aynı anda gelen iki istekte de doğru kalır
KOLON = {t: tuple(k.split()) for t, k in {
    'tur': 'id ad ad_anahtar sahip bicim nusha adet aktif', 'depo': 'id ad ad_anahtar birim sorumlu sorumlu2 aktif', 'rol': 'id kisi rol birim updated_by',
    'giris': 'id no depo karar_no karar_tarih devir tarih kim kisi'}.items()}
KOCAN = 'tur,seri,ilk,son,hane,giris,depo,durum,kalan,zimmet_birim,zimmet_kisi,zimmet_tarih'


class Depo:
    def __init__(self, c): self.c = c
    def kilit(self): self.c.execute('SELECT pg_advisory_xact_lock(%s)', (KILIT,))
    def hepsi(self, q, *a): return self.c.execute(q, a).fetchall()
    def bir(self, q, *a): return self.c.execute(q, a).fetchone()
    def liste(self, tablo): return self.hepsi('SELECT ' + ','.join(KOLON[tablo]) + ' FROM ' + S + tablo + ' ORDER BY id')
    def ekle(self, tablo, **r):
        k = [x for x in KOLON[tablo] if x in r]
        return self.bir('INSERT INTO ' + S + tablo + '(' + ','.join(k) + ') VALUES(' + ','.join(['%s'] * len(k)) + ') RETURNING id', *(r[x] for x in k))['id']
    def degis(self, tablo, ident, **r):
        k = [x for x in KOLON[tablo] if x in r]; self.c.execute('UPDATE ' + S + tablo + ' SET ' + ','.join(x + '=%s' for x in k) + ' WHERE id=%s', (*(r[x] for x in k), ident))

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
        return self.hepsi("SELECT k.id,k.tur,k.seri,k.ilk,k.son,k.hane,k.giris,k.depo,k.durum,k.kalan,k.zimmet_birim,k.zimmet_kisi,k.zimmet_tarih,g.tarih,g.no,nullif(concat_ws(' ',p.first_name,p.last_name),'') AS zimmet_ad,d.birim AS depo_birim"
                          ' FROM ' + S + 'kocan k JOIN ' + S + 'giris g ON g.id=k.giris JOIN ' + S + 'depo d ON d.id=k.depo LEFT JOIN aidexa_people.person p ON p.subject=k.zimmet_kisi WHERE ' + kosul + ' ORDER BY k.giris DESC,k.tur,k.seri,k.ilk', *a)
    def turde_kocan(self, tur): return bool(self.bir('SELECT 1 AS v FROM ' + S + 'kocan WHERE tur=%s LIMIT 1', tur))
    def depoda_kocan(self, depo): return bool(self.bir('SELECT 1 AS v FROM ' + S + "kocan WHERE depo=%s AND durum='Stokta' LIMIT 1", depo))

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
