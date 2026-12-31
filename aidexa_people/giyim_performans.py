"""EXA-130 (GYP-K01…K10): Giyim Yardımı Hedef ve Performans Takip Sistemi kayıtları.

Yıl ayarı, tatil listeleri ve haftalık verilen giyim sayısı saklanır; hedef, fark ve devir ekranda hesaplanır (portal/giyim_performans/motor.js).
Kişi kaydı yoktur. Her değişiklik eski ve yeni değeriyle giyim_gecmis tablosuna, ayrıca ortak denetim kaydına yazılır.
Aynı istek ikinci kez gelirse kayıt zaten istenen değerdedir: hata verilmez, ikinci satır yazılmaz.
"""
from .db import vekaleten
from .domain import Conflict, Forbidden, Invalid, Missing, boolean, day, shape, text, version
from .isg_yonetim import yetki
from .yetki_kapi import KURUM

UYGULAMA = 'clothing-performance'  # katalogdaki uygulama; sayfayı açan yetkiyle aynıdır
ILK_YIL, SON_YIL = 2027, 2100
EN_COK_TATIL = 100
RENKLER = ('#1d63ed', '#6d28d9', '#be185d', '#b91c1c', '#c2410c', '#15803d', '#0e7490', '#475569')  # tasarım sistemi (KAR-044, KAR-054); ekranlar.js içindeki RENK ile aynı
S = 'aidexa_people.'
ALANLAR = 'yil,hedef,arefe,ramazan,kurban,resmi,kapali,version'


def tam(v, az, cok, ad):
    if type(v) is not int or not az <= v <= cok: raise Invalid('%s %d ile %d arasında tam sayı olmalı' % (ad, az, cok))
    return v


def yil_no(v): return tam(v, ILK_YIL, SON_YIL, 'Takip yılı')


def yil_gunu(v, yil):
    g = day(v)
    if g.year != yil: raise Invalid('Tarih %d yılında olmalı' % yil)
    return g


def hafta_kodu(v):
    """Haftanın o ay içindeki ilk günü: Pazartesi ya da ayın 1'i. Yalnız Pazar olan parça hafta değildir."""
    g = day(v)
    if g.weekday() != 0 and (g.day != 1 or g.weekday() == 6): raise Invalid('Geçersiz hafta')
    return g


def tatiller(L, yil, yarimli):
    if not isinstance(L, list) or len(L) > EN_COK_TATIL: raise Invalid('Geçersiz tatil listesi')
    out = []
    for x in L:
        shape(x, ('t', 'ad', 'yarim') if yarimli else ('t', 'ad'))
        out.append({'t': yil_gunu(x['t'], yil).isoformat(), 'ad': text(x['ad'], 80), **({'yarim': boolean(x['yarim'])} if yarimli else {})})
    return sorted(out, key=lambda x: x['t'])


def ayar(d, yil):
    return {'hedef': tam(d['hedef'], 1, 999, 'Günlük hedef'), 'arefe': boolean(d['arefe']), 'ramazan': yil_gunu(d['ramazan'], yil), 'kurban': yil_gunu(d['kurban'], yil)}


def renkler(d):
    for x in ('hedef', 'verilen'):
        if d[x] not in RENKLER: raise Invalid('Renk listeden seçilmeli')
    if d['hedef'] == d['verilen']: raise Invalid('Hedef ve verilen aynı renkte olamaz')
    return {'hedef': d['hedef'], 'verilen': d['verilen']}


def duz(r): return {k: v.isoformat() if hasattr(v, 'isoformat') else v for k, v in r.items()}


class GiyimPerformans:
    def __init__(self, store): self.store = store

    @staticmethod
    def _yazar(roller, k):
        _, _, _, z = yetki(roller, k, UYGULAMA)
        if z.red: raise Forbidden(z.red)
        if z.sinir is not None: raise Forbidden(KURUM)  # kayıt kişiye bağlı değildir, kapsama göre süzülemez
        if z.kaynak: vekaleten.set({'kisiler': z.vekaleten(None), 'n': 0})

    def _iz(self, c, actor, yil, konu, eski, yeni):
        from psycopg.types.json import Jsonb
        c.execute('INSERT INTO ' + S + 'giyim_gecmis(yil,konu,eski,yeni,kim) VALUES(%s,%s,%s,%s,%s)', (yil, konu, None if eski is None else Jsonb(eski), None if yeni is None else Jsonb(yeni), actor))
        self.store.audit(c, actor, 'giyim-performans:%s' % (yil or 'ayar'), 'giyim.' + konu)

    def _kilitle(self, c, yil):
        r = c.execute('SELECT ' + ALANLAR + ' FROM ' + S + 'giyim_yil WHERE yil=%s FOR UPDATE', (yil,)).fetchone()
        if not r: raise Missing('Bu takip yılı açılmamış')
        return r

    def oku(self, roller, k):
        yazar, neden, kapsam, z = yetki(roller, k, UYGULAMA)
        if kapsam is not None: raise Forbidden(KURUM)
        with self.store.tx() as c:
            Y = c.execute('SELECT ' + ALANLAR + ' FROM ' + S + 'giyim_yil ORDER BY yil').fetchall()
            H = c.execute('SELECT yil,hafta,adet FROM ' + S + 'giyim_hafta').fetchall()
            R = c.execute('SELECT hedef_renk AS hedef,verilen_renk AS verilen,version FROM ' + S + 'giyim_ayar').fetchone()
        giris = {}
        for h in H: giris.setdefault(h['yil'], {})[h['hafta'].isoformat()] = h['adet']
        return {'yaz': yazar and z.sinir is None, 'neden': neden or z.red or '', 'renk': R, 'yillar': [{**y, 'giris': giris.get(y['yil'], {})} for y in Y]}

    def yil_ac(self, actor, roller, k, yil, d):
        """Yeni takip yılı yalnız sırayla açılır; önceki yıllar değişmez ve açıkları devretmez (GYP-K08)."""
        self._yazar(roller, k); yil = yil_no(yil); shape(d, ('hedef', 'arefe', 'ramazan', 'kurban')); a = ayar(d, yil)
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216130)')
            var = c.execute('SELECT ' + ALANLAR + ' FROM ' + S + 'giyim_yil WHERE yil=%s', (yil,)).fetchone()
            if var:
                if var['version'] == 1 and all(var[x] == v for x, v in a.items()): return {'version': 1}
                raise Conflict('%d takip yılı zaten açık' % yil)
            son = c.execute('SELECT max(yil) AS y FROM ' + S + 'giyim_yil').fetchone()['y']
            if yil != (son + 1 if son else ILK_YIL): raise Invalid('Takip yılları sırayla açılır')
            c.execute('INSERT INTO ' + S + 'giyim_yil(yil,hedef,arefe,ramazan,kurban,updated_by) VALUES(%s,%s,%s,%s,%s,%s)', (yil, *(a[x] for x in ('hedef', 'arefe', 'ramazan', 'kurban')), actor))
            self._iz(c, actor, yil, 'yil_ac', None, duz(a)); return {'version': 1}

    def _degistir(self, c, actor, yil, surum, yeni, konu):
        from psycopg.types.json import Jsonb
        r = self._kilitle(c, yil); eski = {x: r[x] for x in yeni}
        if eski == yeni: return {'version': r['version']}
        if r['version'] != version(surum): raise Conflict('Bu yılın kaydı başka biri tarafından değiştirildi')
        n = c.execute('UPDATE ' + S + 'giyim_yil SET ' + ','.join(x + '=%s' for x in yeni) + ',version=version+1,updated_by=%s,updated_at=clock_timestamp() WHERE yil=%s RETURNING version',
                      (*(Jsonb(v) if isinstance(v, list) else v for v in yeni.values()), actor, yil)).fetchone()['version']
        self._iz(c, actor, yil, konu, duz(eski), duz(yeni)); return {'version': n}

    def ayar_yaz(self, actor, roller, k, yil, d):
        self._yazar(roller, k); yil = yil_no(yil); shape(d, ('version', 'hedef', 'arefe'))
        yeni = {'hedef': tam(d['hedef'], 1, 999, 'Günlük hedef'), 'arefe': boolean(d['arefe'])}
        with self.store.tx() as c: return self._degistir(c, actor, yil, d['version'], yeni, 'ayar')

    def renk_yaz(self, actor, roller, k, d):
        self._yazar(roller, k); shape(d, ('version', 'hedef', 'verilen')); yeni = renkler(d)
        with self.store.tx() as c:
            r = c.execute('SELECT hedef_renk AS hedef,verilen_renk AS verilen,version FROM ' + S + 'giyim_ayar FOR UPDATE').fetchone(); eski = {x: r[x] for x in yeni}
            if eski == yeni: return {'version': r['version']}
            if r['version'] != version(d['version']): raise Conflict('Renkler başka biri tarafından değiştirildi')
            n = c.execute('UPDATE ' + S + 'giyim_ayar SET hedef_renk=%s,verilen_renk=%s,version=version+1,updated_by=%s,updated_at=clock_timestamp() RETURNING version', (yeni['hedef'], yeni['verilen'], actor)).fetchone()['version']
            self._iz(c, actor, None, 'renk', eski, yeni); return {'version': n}

    def tatil_yaz(self, actor, roller, k, yil, d):
        """resmi null: kendiliğinden hazırlanan listeye dönülür."""
        self._yazar(roller, k); yil = yil_no(yil); shape(d, ('version', 'resmi', 'kapali'))
        yeni = {'resmi': None if d['resmi'] is None else tatiller(d['resmi'], yil, True), 'kapali': tatiller(d['kapali'], yil, False)}
        with self.store.tx() as c: return self._degistir(c, actor, yil, d['version'], yeni, 'tatil')

    def hafta_yaz(self, actor, roller, k, hafta, d):
        """eski: ekranda görünen sayı. Kayıtlı sayı ondan farklıysa üzerine yazılmaz. adet null: giriş silinir."""
        self._yazar(roller, k); h = hafta_kodu(hafta); shape(d, ('eski', 'adet')); yil = yil_no(h.year)
        eski, adet = (None if d[x] is None else tam(d[x], 0, 99999, 'Verilen giyim') for x in ('eski', 'adet'))
        with self.store.tx() as c:
            self._kilitle(c, yil)
            r = c.execute('SELECT adet FROM ' + S + 'giyim_hafta WHERE hafta=%s', (h,)).fetchone(); simdi = r['adet'] if r else None
            if simdi == adet: return {'adet': adet}
            if simdi != eski: raise Conflict('Bu haftanın sayısı başka biri tarafından değiştirildi')
            if adet is None: c.execute('DELETE FROM ' + S + 'giyim_hafta WHERE hafta=%s', (h,))
            else: c.execute('INSERT INTO ' + S + 'giyim_hafta(hafta,yil,adet,updated_by) VALUES(%s,%s,%s,%s) ON CONFLICT(hafta) DO UPDATE SET adet=EXCLUDED.adet,updated_by=EXCLUDED.updated_by,updated_at=clock_timestamp()', (h, yil, adet, actor))
            self._iz(c, actor, yil, 'hafta', {'hafta': h.isoformat(), 'adet': simdi}, {'hafta': h.isoformat(), 'adet': adet}); return {'adet': adet}
