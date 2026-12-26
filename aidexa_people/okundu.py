"""EXA-121: Talimat ve kurum belgelerinin hedef kitlesi, personelin "Okudum, anladım" onayı ve onay hatırlatması (migrations/073).

Hedef kitle DokumanYonetimi ekranındaki hesapla aynıdır: birim altındaki birimleri de kapsar, lokasyon kişinin biriminin en yakın üst
lokasyonudur. Personel yalnız kendisine yönelen, yayında olan belgeyi görür ve açar; her açış dokuman_erisim'e yazılır.
Onay dosyaya (sürüme) verilir ve geri alınmaz. "Yeni sürümde yeniden" kapalıysa eski sürüme verilen onay sayılır.
"""
from datetime import date, timedelta
from .bildirim_metni import metin
from .db import uuid
from .domain import Conflict, Invalid, Missing, shape, today
from .hassas import Kapali
from .hr_records import GRUP_TUR
from .ik_rapor import bildir
from .personnel import WORKING

YER = ('GENEL_MUDURLUK', 'SUBE', 'TEMSILCILIK')


class Kadro:
    """Etkin personel ve hedef kitle hesabı."""
    def __init__(self, c):
        self.c = c
        self.kisi = {r['subject']: r['unit_id'] for r in c.execute("SELECT p.subject,p.unit_id FROM aidexa_people.person p WHERE p.account_type='staff' AND " + WORKING + ' LIMIT 5000', (today(),)).fetchall()}
        U = c.execute('SELECT u.id,u.parent_id,t.code FROM aidexa_people.units u LEFT JOIN aidexa_people.unit_types t ON t.id=u.unit_type_id LIMIT 5000').fetchall()
        ust = {r['id']: r['parent_id'] for r in U}; tip = {r['id']: r['code'] for r in U}; self.gm = next((r['id'] for r in U if r['code'] == YER[0]), None); self.zincir, self.lok = {}, {}
        for u in ust:
            z, x = [], u
            while x and x not in z and len(z) < 50: z.append(x); x = ust.get(x)
            self.zincir[u] = {str(k) for k in z}; self.lok[u] = str(next((k for k in z if tip.get(k) in YER), self.gm))

    def hedef(self, h):
        if h['tum']: return set(self.kisi)
        b, l, k = set(h['birimler']), set(h['loks']), set(h['kisiler'])
        u = {r['person_subject'] for r in self.c.execute('SELECT person_subject FROM aidexa_people.person_titles WHERE title_id=ANY(%s::uuid[])', (h['unvanlar'],)).fetchall()} if h['unvanlar'] else set()
        return {s for s, birim in self.kisi.items() if s in k or s in u or birim and (b & self.zincir[birim] or self.lok[birim] in l)}

    def gruplar(self, ids):
        """Belge hedef kitlesi (hedef kitle grubu kimlikleri); None: tüm personel."""
        if ids is None: return set(self.kisi)
        h = dict(tum=False, birimler=[], unvanlar=[], loks=[], kisiler=[]); yetki = []
        for r in self.c.execute("SELECT data FROM aidexa_people.hr_record WHERE kind='dgrup' AND id=ANY(%s::uuid[])", (list(ids),)).fetchall():
            g = r['data']; (yetki if g['tur'] == GRUP_TUR[2] else h['loks' if g['tur'] == GRUP_TUR[0] else 'birimler' if g['tur'] == GRUP_TUR[1] else 'kisiler']).extend(g['uye'])
        o = self.hedef(h); t = today()
        if yetki: o |= {r['subject'] for r in self.c.execute('SELECT DISTINCT subject FROM aidexa_people.duty_assignment WHERE duty_code=ANY(%s) AND ended_at IS NULL AND starts<=%s AND (ends IS NULL OR ends>=%s)', (yetki, t, t)).fetchall()} & set(self.kisi)
        return o


def onaylar(c, dosyalar):
    """dosya -> {kişi: onay zamanı}. dosyalar: dosya kimlikleri."""
    out = {}
    for r in c.execute('SELECT dosya,subject,at FROM aidexa_people.dokuman_onay WHERE dosya=ANY(%s)', (list(dosyalar),)).fetchall(): out.setdefault(str(r['dosya']), {})[r['subject']] = r['at']
    return out


def talimat_onay(c, tid, d):
    """Talimatın geçerli onayları: yeni sürümde yeniden istenmiyorsa bütün sürümlerin onayı sayılır."""
    ids = [r['id'] for r in c.execute("SELECT id FROM aidexa_people.dokuman_dosya WHERE yer='talimat' AND hedef=%s", (tid,)).fetchall()] if not d['yeniden'] else [uuid(d['dosya'])]
    o = {}
    for m in onaylar(c, ids).values():
        for s, at in m.items(): o[s] = min(o[s], at) if s in o else at
    return o


def duyur(c, d, kime, ek):
    """Onay bekleyenlere portal bildirimi. ek: bildirimi tekil yapan parça (yayın ya da hatırlatma günü)."""
    son = (date.fromisoformat(d['yayin']) + timedelta(days=d['sure'])).strftime('%d.%m.%Y')
    return bildir(c, kime, f"dokuman:{d['dosya']}:{ek}", metin(c, 'document', talimat=d['ad'], tarih=son), today())


class Okundu:
    def __init__(self, store, dokumanlar): self.store, self.dok = store, dokumanlar

    def _benim(self, c, actor):
        """Kişiye yönelen yayındaki talimatlar ve kurum belgeleri: dosya kimliği -> satır."""
        K = Kadro(c)
        if actor not in K.kisi: return {}
        out = {}
        for r in c.execute("SELECT id,data FROM aidexa_people.hr_record WHERE kind='dtalimat' AND (data->>'on')::boolean ORDER BY sort,id LIMIT 2000").fetchall():
            d = r['data']
            if actor in K.hedef(d['hedef']): out[d['dosya']] = dict(id=d['dosya'], ad=d['ad'], ozet=d['ozet'], tur=d['tur'], surum=d['surum'], yayin=d['yayin'], kapsam='tum' if d['hedef']['tum'] else 'secili', onay=d['onay'],
                                                                     son=(date.fromisoformat(d['yayin']) + timedelta(days=d['sure'])).isoformat() if d['onay'] else None, onaylandi=talimat_onay(c, r['id'], d).get(actor) if d['onay'] else None)
        R = c.execute("SELECT d.id,d.surum,d.kitle,d.okundu,d.created_at,d.bilgi_anahtar_no,d.bilgi,d.subject,k.id AS kid,k.data->>'ad' AS kategori,f.data->>'ad' AS klasor,d.hedef FROM aidexa_people.dokuman_dosya d JOIN aidexa_people.hr_record f ON f.id=d.hedef AND f.kind='dklasor' "
                      "JOIN aidexa_people.hr_record k ON k.id=(f.data->>'kat')::uuid WHERE d.yer='klasor' AND (f.data->>'on')::boolean AND (k.data->>'on')::boolean ORDER BY d.created_at DESC,d.id LIMIT 5000").fetchall()
        O = onaylar(c, [r['id'] for r in R if r['okundu']]); grup = {}
        for r in R:
            a = None if r['kitle'] is None else tuple(sorted(r['kitle']))
            if a not in grup: grup[a] = actor in K.gruplar(a)
            if grup[a]: out[str(r['id'])] = dict(id=str(r['id']), ad=None, _r=r, tur='belge', surum=r['surum'], yayin=r['created_at'].date().isoformat(), kategori=r['kategori'], klasor=r['klasor'], onay=r['okundu'], son=None, onaylandi=O.get(str(r['id']), {}).get(actor))
        return out

    def benim(self, actor):
        """Benim Sayfam › Talimat ve belgeler. Belge adı şifrelidir; anahtar yoksa kurum belgeleri dönmez, talimatlar döner."""
        with self.store.tx() as c:
            L, kapali = list(self._benim(c, actor).values()), ''
            for x in L:
                r = x.pop('_r', None)
                if r is None or kapali: continue
                try: x['ad'] = self.dok._bilgi(r)['dosya']
                except Kapali as e: kapali = str(e)
        return {'today': today(), 'kapali': kapali, 'items': [x for x in L if x['ad']]}

    def _bul(self, c, actor, ident):
        r = self._benim(c, actor).get(str(ident))
        if not r: raise Missing('Belge bulunamadı')
        return r

    def dosya(self, actor, ident, islem):
        ident = uuid(ident)
        if islem not in ('goruntule', 'indir'): raise Invalid('Geçersiz işlem')
        with self.store.tx() as c:
            self._bul(c, actor, ident)
            r = c.execute('SELECT id,subject,bicim,anahtar_no,veri,bilgi_anahtar_no,bilgi FROM aidexa_people.dokuman_dosya WHERE id=%s', (ident,)).fetchone()
            if not r or r['subject']: raise Missing('Belge bulunamadı')
            ad, veri = self.dok._bilgi(r)['dosya'], self.dok.h.kasa.ac(r['anahtar_no'], r['veri'], 'dokuman_dosya', 'veri:' + str(ident), 'kurum')
            c.execute('INSERT INTO aidexa_people.dokuman_erisim(dosya,actor,islem) VALUES(%s,%s,%s)', (ident, actor, islem))
        return ad, r['bicim'], veri

    def onayla(self, actor, ident, d):
        shape(d, ()); ident = uuid(ident)
        with self.store.tx() as c:
            r = self._bul(c, actor, ident)
            if not r['onay']: raise Conflict('Bu belge için onay istenmiyor')
            if r['onaylandi']: raise Conflict('Bu belgeyi daha önce onayladınız')
            at = c.execute('INSERT INTO aidexa_people.dokuman_onay(dosya,subject) VALUES(%s,%s) RETURNING at', (ident, actor)).fetchone()['at']; self.store.audit(c, actor, actor, 'dokuman.onay:' + str(ident))
        return {'id': str(ident), 'at': at}

    def durum(self, c, dosyalar):
        """Doküman Yönetimi listesi: talimat kimliği ve belge kimliği -> onaylayanlar; belgede hedef kitle sayısı da döner."""
        T = {str(r['id']): talimat_onay(c, r['id'], r['data']) for r in c.execute("SELECT id,data FROM aidexa_people.hr_record WHERE kind='dtalimat' AND (data->>'onay')::boolean LIMIT 2000").fetchall()}
        B = [r for r in dosyalar if r['yer'] == 'klasor' and r['okundu']]
        if B:
            K, O, grup = Kadro(c), onaylar(c, [r['id'] for r in B]), {}
            for r in B:
                a = None if r['kitle'] is None else tuple(sorted(r['kitle']))
                if a not in grup: grup[a] = K.gruplar(a)
                r['onaylayan'], r['kisi'] = len(set(O.get(str(r['id']), {})) & grup[a]), len(grup[a])
        return T

    def hatirlat(self, actor, tid, d):
        """Onay vermeyenlere bir günde en çok bir hatırlatma."""
        shape(d, ()); tid = uuid(tid)
        with self.store.tx() as c:
            self.dok._kurum(c, actor, True); r = c.execute("SELECT data FROM aidexa_people.hr_record WHERE id=%s AND kind='dtalimat' FOR SHARE", (tid,)).fetchone()
            if not r: raise Missing('Talimat bulunamadı')
            d = r['data']
            if not d['on'] or not d['onay']: raise Conflict('Bu talimat için onay istenmiyor')
            if metin(c, 'document', talimat='', tarih='') is None: raise Conflict('Okundu onayı bildirimi Sistem Ayarları › Bildirim Kuralları’nda kapalı')
            kime = Kadro(c).hedef(d['hedef']) - set(talimat_onay(c, tid, d)); n = duyur(c, d, kime, 'hat:' + today().isoformat())
            if n: self.dok._gunluk(c, actor, f"Okundu onayı hatırlatıldı: {d['ad']} v{d['surum']} · {n} kişi")
        return {'sent': n, 'waiting': len(kime)}
