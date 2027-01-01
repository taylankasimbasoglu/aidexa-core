"""EXA-132 (A-43): Tebliğ hazırlama ve onay (İK › Dijital Talimatlar; migrations/093).

Tebliğ bir kez yayımlanan, muhatap listesi yayın anında dondurulan bildirimdir; sürekli talimatlar dokuman.py ve okundu.py'de kalır.
Yetki düzeni etkinken 'işlem yapar' hazırlama, 'onaylar' onay yetkisidir; hazırlayanın kapsamı kime gönderebileceğini de belirler. Aynı yetkiler
ekranın ayarlarında unvana da verilir (teblig_duzen.py). Düzen etkin değilken İK rolü ve portal yöneticisi iki yetkiyi de kullanır. Birim amiri yalnız kendi birimlerine gideni onaylar; yöneticinin kendi personeline
hazırladığını yalnız onay yetkilisi onaylar. Kimse kendi tebliğini onaylayamaz. Onaydan sonra içerik, yayından sonra liste değişmez: düzeltme yeni sürümdür.
"""
import re
from .bildirim_metni import metin as bildirim
from .db import uuid
from .domain import Conflict, Forbidden, Invalid, Missing, boolean, day, shape, subject, text, today, version
from .ik_rapor import IK_LISTE, bildir
from .okundu import Kadro
from .teblig_duzen import NUMARASIZ, duzen, numara, onaylayan_unvanlilar, rev_yaz, seriler, tasarim, unvan_yetkileri, unvanlar
from .teblig_okuma import _satirlar, ayar, belge_bilgisi, belge_denetle, durumlar, ek_denetle, ek_dondur, ek_yaz, ekler, sinav_oku, sinav_tam
from .titles import tr_sort_key

EKRAN = 'ik/dijital-talimatlar'
KUTUPHANE = 'ik/dokuman-yonetimi'  # kütüphaneyi bu ekranı gören de kendi kapsamında görür
ONCELIK = ('Normal', 'Önemli', 'Acil')
ACIK = ('taslak', 'duzeltme')  # hazırlayanın değiştirebildiği durumlar
LISTELER = ('birimler', 'unvanlar', 'loks', 'gruplar', 'kisiler', 'haric')
ALAN = ('konu', 'tur', 'oncelik', 'metin', 'imza', 'yururluk', 'son', 'yayinGunu', 'hedef', 'sinav', 'ekler', 'belge', 'degisiklik')
BOSLUK = re.compile(r'\[[^\[\]\n]+\]')
S = 'aidexa_people.'
AD = "btrim(concat({0}.first_name,' ',{0}.last_name))"


def uzun(v, zorunlu=False, en_cok=20000):
    """Çok satırlı metin: satır sonu ve sekme dışında denetim karakteri kabul edilmez."""
    if not isinstance(v, str): raise Invalid('Geçersiz metin')
    v = v.replace('\r\n', '\n').replace('\r', '\n').strip()
    if len(v) > en_cok: raise Invalid('Metin en çok %d karakter olabilir' % en_cok)
    if any((ord(x) < 32 and x not in '\n\t') or ord(x) == 127 for x in v): raise Invalid('Metinde geçersiz karakter var')
    if zorunlu and not v: raise Invalid('Metni yazın')
    return v


def gerekce_oku(v):
    v = uzun(v, en_cok=1000)
    if len(v) < 5: raise Invalid('Gerekçeyi yazın (en az 5 karakter)')
    return v


def hedef_oku(h):
    shape(h, ('tum',) + LISTELER); o = {'tum': boolean(h['tum'])}
    for k in LISTELER:
        L = h[k]
        if not isinstance(L, list) or len(L) > 5000: raise Invalid('Muhatap seçimi geçersiz')
        o[k] = list(dict.fromkeys(subject(x) if k in ('kisiler', 'haric') else str(uuid(x)) for x in L))
    if o['tum']: o.update(dict.fromkeys(('birimler', 'unvanlar', 'loks', 'gruplar', 'kisiler'), []))
    return o


class Yetkili:
    """Kişinin tebliğdeki yetkisi. hazirla, onay: birim kümeleri, None bütün kurum; onay satırında vekil olunan kişi de durur. gorur: görebildiği personel, None hepsi."""
    def __init__(self, sub, hazirlar=True, hazirla=None, onay=((None, None),), gorur=None, acar=True): self.sub, self.hazirlar, self.hazirla, self.onay, self.gorur, self.acar = sub, hazirlar, hazirla, onay, gorur, acar

    def kurum_onayi(self, haric=''): return any(b is None and v != haric for b, v in self.onay)

    def yetki_verir(self): return any(b is None and v is None for b, v in self.onay)  # vekâleten gelen onay yetkisi başkasına yetki vermeye yetmez


class Teblig:
    def __init__(self, store): self.store = store

    # ---------- yetki
    def _yetkili(self, c, sub, yonetici=False, roller=None, kutuphane=False):
        from .yetki import Yetki
        from .yetki_kapi import Kapi
        if yonetici or not Kapi.etkin_mi(c): return Yetkili(sub)
        y = Yetki(self.store); hazir, onay, gorur, acar = [], [], [], False
        try: L = y.etkin(c, sub, roller)
        except Missing: L = []
        for k, r in L:
            n = 1 if r['all'] else r['screens'].get(EKRAN, 0)
            if kutuphane and not n: n = min(1, r['screens'].get(KUTUPHANE, 0))
            if not n: continue
            gorur.append(y.kisiler(c, k, r)); acar = acar or not r['all']
            if n >= 2: hazir.append(y.birimler(c, k, r))
            if n >= 3: onay.append((y.birimler(c, k, r), k['_kisi'] if k['kind'] == 'vekalet' else None))
        for k, r in unvan_yetkileri(c, sub):
            B = y.birimler(c, k, r); gorur.append(y.kisiler(c, k, r)); acar = True
            if r['hazirlar']: hazir.append(B)
            if r['onaylar']: onay.append((B, None))
        topla = lambda M: None if any(x is None for x in M) else frozenset().union(*M)  # noqa: E731
        return Yetkili(sub, any(x is None or x for x in hazir), topla(hazir), tuple(onay), topla(gorur), acar)

    @staticmethod
    def _yonettigi(c, sub): return {str(r['id']) for r in c.execute('SELECT id FROM ' + S + 'units WHERE manager_subject=%s', (sub,)).fetchall()}

    @staticmethod
    def _kapsar(K, birimler, kisiler, haric):
        """Kişilerin (yönetici dışında) tamamı bu birimlerde ya da altında mı?"""
        L = [s for s in kisiler if s != haric]
        return bool(birimler and L) and all(K.kisi.get(s) and birimler & K.zincir[K.kisi[s]] for s in L)

    def _engel(self, c, K, y, t, kisiler):
        """Boş metin: kişi bu tebliği onaylayabilir."""
        if t['hazirlayan'] == y.sub: return 'Bu tebliği siz hazırladınız. Kendi tebliğinizi onaylayamazsınız.'
        if y.kurum_onayi(t['hazirlayan']): return ''
        B = [b for b, v in y.onay if v != t['hazirlayan'] and b]
        if B and kisiler and all(K.kisi.get(s) in frozenset().union(*B) for s in kisiler): return ''
        benim = self._yonettigi(c, y.sub)
        if not benim or not y.acar: return 'Bu tebliği onaylama yetkiniz yok.'
        if t['alan'] is not None or self._kapsar(K, self._yonettigi(c, t['hazirlayan']), kisiler, t['hazirlayan']): return 'Yöneticinin kendi personeline hazırladığı tebliği onay yetkilisi onaylar.'
        return '' if self._kapsar(K, benim, kisiler, y.sub) else 'Bu tebliğ yönettiğiniz birimin dışına da gidiyor. Onay yetkilisi onaylar.'

    def _onay_alani(self, c, K, y, t, kisiler):
        """İleri tarihli yayında liste o gün yeniden hesaplanır. Onaylayanın yetkisi bütün kurum değilse liste onun biriminin dışına taşmaz: birimler burada sabitlenir."""
        if y.kurum_onayi(t['hazirlayan']): return t['alan']
        B = {str(x) for b, v in y.onay if v != t['hazirlayan'] and b for x in b}; benim = self._yonettigi(c, y.sub)
        if not (kisiler and all(str(K.kisi.get(s)) in B for s in kisiler)): B = {str(u) for u, z in K.zincir.items() if u and benim & z}
        if y.sub in kisiler and str(K.kisi.get(y.sub)) not in B: raise Conflict('İleri tarihli bu tebliğ size de gidiyor, siz ise onayladığınız birimin dışındasınız. Onay yetkilisi onaylar.')
        return sorted(B if t['alan'] is None else B & {str(x) for x in t['alan']})

    def _yol(self, c, K, y, kisiler):
        """Hazırlayana gösterilen onay yolu."""
        if not kisiler: return 'Muhatap seçince burada kimin onaylayacağı görünür.'
        if y.hazirla is not None or self._kapsar(K, self._yonettigi(c, y.sub), kisiler, y.sub): return 'Kendi personelinize gidiyor. Onay yetkilisi onaylar.'
        ortak = set.intersection(*(K.zincir[K.kisi[s]] if K.kisi[s] else set() for s in kisiler))
        r = c.execute('SELECT u.name,' + AD.format('p') + ' AS ad FROM ' + S + 'units u JOIN ' + S + 'person p ON p.subject=u.manager_subject WHERE u.id=ANY(%s::uuid[]) AND p.subject<>%s ORDER BY u.name', (list(ortak), y.sub)).fetchall()
        ad = sorted({x['ad'] for x in r}, key=tr_sort_key)
        return (' veya '.join(ad[:3]) + ' ya da onay yetkilisi onaylar.') if ad else 'Birden çok birime gidiyor. Onay yetkilisinin tek onayı yeter.'

    # ---------- muhatap
    @staticmethod
    def _coz(K, h, alan):
        """Seçimlerin birleşimi; çıkarılan kişiler ve hazırlayanın kapsamı dışındakiler düşer."""
        o = K.hedef(h)
        if h['gruplar'] and not h['tum']: o |= K.gruplar(h['gruplar'])
        if alan is not None: A = {str(x) for x in alan}; o = {s for s in o if K.kisi[s] and str(K.kisi[s]) in A}
        return o - set(h['haric'])

    def _denetle(self, c, K, h, y):
        """Seçilen kayıtlar var mı ve hazırlayanın kapsamında mı?"""
        for k, q, ad in (('birimler', 'units WHERE active AND ', 'birim'), ('loks', 'units WHERE active AND ', 'şube veya temsilcilik'), ('unvanlar', 'titles WHERE active AND ', 'unvan'), ('gruplar', "hr_record WHERE kind='dgrup' AND ", 'grup')):
            if h[k] and c.execute('SELECT count(*) AS n FROM ' + S + q + 'id=ANY(%s::uuid[])', (h[k],)).fetchone()['n'] != len(h[k]): raise Invalid('Seçilen %s bulunamadı; seçimi yenileyin' % ad)
        if y.hazirla is None: return
        A = {str(x) for x in y.hazirla}
        if set(h['birimler']) - A or any(not (K.kisi.get(s) and str(K.kisi[s]) in A) for s in h['kisiler'] if s in K.kisi): raise Forbidden('Yalnız kendi personelinize gönderebilirsiniz.')
        if any(K.lok.get(u) == l for l in h['loks'] for u in K.lok if str(u) not in A): raise Forbidden('Yalnız kendi personelinize gönderebilirsiniz.')

    @staticmethod
    def _kisiler(c, L):
        return c.execute('SELECT p.subject,' + AD.format('p') + ' AS ad,p.title AS unvan,p.unit_id AS birim_id,u.name AS birim FROM ' + S + 'person p LEFT JOIN ' + S + 'units u ON u.id=p.unit_id WHERE p.subject=ANY(%s)', (sorted(L),)).fetchall()

    @staticmethod
    def _adlar(c, H):
        """Hedef kayıtlarının adları; listede 'Kime' sütunu bunlarla yazılır."""
        ad = {}; topla = lambda *k: list({x for h in H for a in k for x in h[a]})  # noqa: E731
        for q, L in (('SELECT id::text AS i,name AS ad FROM ' + S + 'units WHERE id=ANY(%s::uuid[])', topla('birimler', 'loks')), ("SELECT id::text AS i,name||' unvanı' AS ad FROM " + S + 'titles WHERE id=ANY(%s::uuid[])', topla('unvanlar')),
                     ("SELECT id::text AS i,(data->>'ad')||' grubu' AS ad FROM " + S + 'hr_record WHERE id=ANY(%s::uuid[])', topla('gruplar')), ('SELECT subject AS i,' + AD.format('p') + ' AS ad FROM ' + S + 'person p WHERE subject=ANY(%s)', topla('kisiler'))):
            if L: ad.update((r['i'], r['ad']) for r in c.execute(q, (L,)).fetchall())
        return ad

    # ---------- numara yazımı ve belgenin görünümü
    @staticmethod
    def rev(c, t):
        """Onaylanan sürümün revizyonu onaydaki yazımla, taslağınki bugünkü ayarla yazılır."""
        return rev_yaz((t['tasarim'] or {}).get('rev') or duzen(c)['rev'], t['revizyon'])

    @staticmethod
    def seri_adlari(c): return {r['ad']: r['seri'] for r in c.execute('SELECT t.ad,s.ad AS seri FROM ' + S + 'teblig_tur t JOIN ' + S + 'teblig_seri s ON s.id=t.seri').fetchall()}

    def belge_gorunumu(self, c, t):
        """Ön izleme, kütüphane ve çıktı aynı bilgiyi kullanır."""
        ilk = c.execute('SELECT min(yayin_at) AS at FROM ' + S + 'teblig WHERE no=%s', (t['no'],)).fetchone()['at'] if t['no'] else None
        return {'no': t['no'], 'revizyon': t['revizyon'], 'rev': self.rev(c, t), 'konu': t['konu'], 'tur': t['tur'], 'metin': t['metin'], 'imza': t['imza'], 'yururluk': t['yururluk'], 'son': t['son_tarih'], 'yayinGunu': t['yayin_gunu'], 'yayinAt': t['yayin_at'], 'ilkYayin': ilk, 'degisiklik': t['degisiklik'], 'hazirlayanAd': t['hazirlayan_ad'] or 'Personel kaydı yok', 'onaylayanAd': t['onaylayan_ad'] or '',
                'kime': self._satir(t, self._adlar(c, [t['hedef']]))['kime'], 'tasarim': t['tasarim'] or tasarim(duzen(c), self.seri_adlari(c)[t['tur']]), 'belge': belge_bilgisi(c, t['belge']), 'ekler': ekler(c, [t['id']])[t['id']]}

    # ---------- okuma
    def _satir(self, t, ad):
        h = t['hedef']; kime = ['Tüm personel' if t['alan'] is None else 'Kendi birimlerindeki tüm personel'] if h['tum'] else [ad.get(x, 'Silinmiş kayıt') for k in LISTELER[:-1] for x in h[k]]
        return {**{k: t[k] for k in ('no', 'revizyon', 'durum', 'konu', 'tur', 'oncelik', 'imza', 'yururluk', 'hazirlayan', 'version', 'gerekce')}, 'id': str(t['id']), 'onceki': str(t['onceki']) if t['onceki'] else None, 'son': t['son_tarih'], 'yayinGunu': t['yayin_gunu'],
                'yayinAt': t['yayin_at'], 'onayAt': t['onay_at'], 'guncel': t['updated_at'], 'kime': kime, 'hazirlayanAd': t['hazirlayan_ad'] or 'Personel kaydı yok', 'onaylayanAd': t['onaylayan_ad'] or ''}

    SEC = 'SELECT t.*,' + AD.format('h') + ' AS hazirlayan_ad,' + AD.format('o') + ' AS onaylayan_ad FROM ' + S + 'teblig t LEFT JOIN ' + S + 'person h ON h.subject=t.hazirlayan LEFT JOIN ' + S + 'person o ON o.subject=t.onaylayan '

    @staticmethod
    def _gorunur(y, t, kisiler):
        """Kapsamı sınırlı kişi kendi hazırladığını ve onaya sunulmuş olanlardan kendi personeline gideni görür."""
        return y.gorur is None or t['hazirlayan'] == y.sub or (t['durum'] not in ACIK + ('iptal',) and bool(kisiler & y.gorur))

    def _muhataplar(self, c, K, T):
        """Tebliğ kimliği -> kişiler: yayımlanmışsa dondurulan liste, değilse bugünkü hesap."""
        o = {t['id']: set() for t in T}
        for r in c.execute('SELECT teblig,subject FROM ' + S + 'teblig_muhatap WHERE teblig=ANY(%s)', ([t['id'] for t in T if t['yayin_at']],)).fetchall(): o[r['teblig']].add(r['subject'])
        for t in T:
            if not t['yayin_at']: o[t['id']] = self._coz(K, t['hedef'], t['alan'])
        return o

    def listele(self, actor, yonetici=False):
        from .yetki_kapi import Kapi
        with self.store.tx() as c:
            y, K = self._yetkili(c, actor, yonetici), Kadro(c)
            T = c.execute(self.SEC + 'ORDER BY t.updated_at DESC,t.id LIMIT 2000').fetchall(); M = self._muhataplar(c, K, T); T = [t for t in T if self._gorunur(y, t, M[t['id']])]; ad = self._adlar(c, [t['hedef'] for t in T]); a = ayar(c); D = durumlar(c, [t for t in T if t['yayin_at']], a)
            say = lambda t, k: sum(1 for x in D.get(t['id'], {}).values() if x[k])  # noqa: E731
            items = [{**self._satir(t, ad), 'kisi': len(M[t['id']]), 'biten': say(t, 'bitti'), 'geciken': say(t, 'gecikti'), 'engel': self._engel(c, K, y, t, M[t['id']]) if t['durum'] == 'onayda' else None} for t in T]
            tur = [dict(r, seri=str(r['seri'])) for r in c.execute('SELECT ad,imza,seri,version FROM ' + S + 'teblig_tur ORDER BY sira').fetchall()]; z = duzen(c)
            for x, t in zip(items, T): x['rev'] = rev_yaz((t['tasarim'] or {}).get('rev') or z['rev'], t['revizyon'])
            kurum = y.hazirlar and y.hazirla is None; tanim = {'duzen': {**{a: z[a] for a in ('kisaltma', 'ayrac', 'renk', 'alanlar', 'kurum', 'version')}, 'rev': z['rev'], 'talimatSeri': str(z['talimat_seri']), 'logoYer': z['logo_yer'], 'logo': str(z['logo']) if z['logo'] else None, 'alt': z['alt_bilgi']}, 'seriler': seriler(c, z), 'unvanlar': unvanlar(c) if y.yetki_verir() else None, 'unvanEtkin': Kapi.etkin_mi(c), 'numarasiz': c.execute('SELECT count(*) AS n FROM (' + NUMARASIZ + ') x').fetchone()['n'] if kurum else 0}
            hazir = c.execute('SELECT id,cesit,kod,alan,ad,tur,metin,aktif,version,created_by FROM ' + S + 'teblig_hazir ORDER BY cesit,kod NULLS LAST,ad LIMIT 3000').fetchall()
            grup = c.execute("SELECT id,data->>'ad' AS ad FROM " + S + "hr_record WHERE kind='dgrup' AND (data->>'on')::boolean ORDER BY data->>'ad' LIMIT 1000").fetchall()
            yer = [{'id': str(r['id']), 'ad': r['name']} for r in c.execute('SELECT u.id,u.name FROM ' + S + 'units u JOIN ' + S + "unit_types x ON x.id=u.unit_type_id WHERE u.active AND x.code IN ('GENEL_MUDURLUK','SUBE','TEMSILCILIK') ORDER BY u.name").fetchall()]
            A = None if y.hazirla is None else {str(x) for x in y.hazirla}
            if A is not None: yer = [r for r in yer if r['id'] in A and not any(K.lok[u] == r['id'] for u in K.lok if str(u) not in A)]
        return {**tanim, 'today': today(), 'hazirlar': y.hazirlar, 'kurum': y.hazirlar and y.hazirla is None, 'birimler': sorted(A) if A is not None else None, 'items': items, 'ayar': a, 'turler': tur, 'gruplar': [dict(r, id=str(r['id'])) for r in grup], 'yerler': yer,
                'hazir': [dict({k: r[k] for k in ('cesit', 'kod', 'alan', 'ad', 'tur', 'metin', 'aktif', 'version')}, id=str(r['id']), yaz=self._hazir_yazar(y, r)) for r in hazir if r['aktif'] or self._hazir_yazar(y, r)]}

    @staticmethod
    def _hazir_yazar(y, r): return y.hazirlar and (y.hazirla is None or r['cesit'] == 'sablon' and r['created_by'] == y.sub)

    def _al(self, c, ident, kilit=False):
        ident = uuid(ident)
        if kilit: c.execute('SELECT 1 FROM ' + S + 'teblig WHERE id=%s FOR UPDATE', (ident,))
        t = c.execute(self.SEC + 'WHERE t.id=%s', (ident,)).fetchone()
        if not t: raise Missing('Tebliğ bulunamadı')
        return t

    def detay(self, actor, ident, yonetici=False):
        with self.store.tx() as c:
            y, K, t = self._yetkili(c, actor, yonetici), Kadro(c), self._al(c, ident); M = self._muhataplar(c, K, [t])[t['id']]
            if not self._gorunur(y, t, M): raise Missing('Tebliğ bulunamadı')
            L = c.execute('SELECT subject,ad,unvan,birim FROM ' + S + 'teblig_muhatap WHERE teblig=%s', (t['id'],)).fetchall() if t['yayin_at'] else self._kisiler(c, M)
            g = [r for r in L if y.gorur is None or t['hazirlayan'] == actor or r['subject'] in y.gorur]; g.sort(key=lambda r: tr_sort_key(r['ad']))
            olay = c.execute('SELECT e.olay,e.aciklama,e.at,' + AD.format('p') + ' AS ad FROM ' + S + 'teblig_olay e LEFT JOIN ' + S + 'person p ON p.subject=e.actor WHERE e.teblig=%s ORDER BY e.id DESC LIMIT 500', (t['id'],)).fetchall()
            surum = c.execute('SELECT id,revizyon,durum,tasarim FROM ' + S + "teblig WHERE durum<>'iptal' AND (onceki=%s OR id=%s) ORDER BY revizyon", (t['id'], t['onceki'])).fetchall()
            engel = self._engel(c, K, y, t, M); eylem = self._eylemler(c, y, t, engel); D = durumlar(c, [t])[t['id']] if t['yayin_at'] else {}; gor = {r['subject'] for r in g}
            Q = c.execute('SELECT q.id,q.subject,q.soru,q.at,q.yanit,q.yanit_at,m.ad FROM ' + S + 'teblig_soru q JOIN ' + S + 'teblig_muhatap m ON m.teblig=q.teblig AND m.subject=q.subject WHERE q.teblig=%s ORDER BY q.at', (t['id'],)).fetchall()
            return {**self._satir(t, self._adlar(c, [t['hedef']])), **{k: v for k, v in self.belge_gorunumu(c, t).items() if k in ('rev', 'ilkYayin', 'degisiklik', 'tasarim', 'belge')}, 'metin': t['metin'], 'hedef': t['hedef'], 'kisi': len(M), 'kisiler': [{'subject': r['subject'], 'ad': r['ad'], 'unvan': r['unvan'] or '', 'birim': r['birim'] or '', **D.get(r['subject'], {})} for r in g], 'biten': sum(1 for k in D.values() if k['bitti']),
                    'sinav': t['sinav'], 'ekler': ekler(c, [t['id']])[t['id']], 'sorular': [dict(q, id=str(q['id'])) for q in Q if q['subject'] in gor],
                    'olaylar': [dict(r, ad=r['ad'] or 'AIDEXA') for r in olay], 'surumler': [{'id': str(r['id']), 'revizyon': r['revizyon'], 'rev': self.rev(c, r), 'durum': r['durum']} for r in surum], 'engel': engel if t['durum'] == 'onayda' else None, 'eylem': eylem}

    def _eylemler(self, c, y, t, engel):
        benim, d, o = t['hazirlayan'] == y.sub and y.hazirlar, t['durum'], []
        if benim and d in ACIK: o += ['duzenle', 'gonder']
        if benim and d == 'onayda': o.append('geri_al')
        if d in ACIK + ('onayda',) and (benim or y.kurum_onayi()): o.append('iptal')
        if d == 'onayda' and not engel: o.append('karar')
        if d in ('planli', 'yayinda') and (benim or not engel and y.onay): o.append('cek')
        if d == 'yayinda' and (benim or y.hazirlar and y.hazirla is None or y.kurum_onayi()): o += ['hatirlat', 'yanitla']
        if d == 'yayinda' and y.hazirlar and (benim or y.hazirla is None) and not c.execute('SELECT 1 FROM ' + S + "teblig WHERE onceki=%s AND durum NOT IN ('iptal','geri_cekildi')", (t['id'],)).fetchone(): o.append('yeni_surum')
        return o

    def onizle(self, actor, d, yonetici=False):
        """Formdaki seçimin bugünkü karşılığı ve onay yolu; kayıt yazmaz."""
        shape(d, ('hedef',)); h = hedef_oku(d['hedef'])
        with self.store.tx() as c:
            y, K = self._hazirlayan(c, actor, yonetici), Kadro(c); self._denetle(c, K, h, y); tam = self._coz(K, dict(h, haric=[]), y.hazirla); M = tam - set(h['haric'])
            L = self._kisiler(c, tam); L.sort(key=lambda r: tr_sort_key(r['ad']))
            return {'sayi': len(M), 'yol': self._yol(c, K, y, M), 'kisiler': [{'subject': r['subject'], 'ad': r['ad'], 'unvan': r['unvan'] or '', 'birim': r['birim'] or '', 'haric': r['subject'] not in M} for r in L]}

    # ---------- yazma
    def _hazirlayan(self, c, actor, yonetici):
        y = self._yetkili(c, actor, yonetici)
        if not y.hazirlar: raise Forbidden('Tebliğ hazırlama yetkiniz yok.')
        return y

    def _olay(self, c, t, actor, olay, aciklama=''):
        c.execute('INSERT INTO ' + S + 'teblig_olay(teblig,actor,olay,aciklama) VALUES(%s,%s,%s,%s)', (t['id'], actor, olay, aciklama))
        if actor: self.store.audit(c, actor, str(t['id']), 'teblig.' + olay)

    @staticmethod
    def _surum(t, v):
        if t['version'] != version(v): raise Conflict('Tebliğ siz açtıktan sonra değişti. Güncel hâlini yeniden açın.')

    @staticmethod
    def _oku(c, d):
        shape(d, ALAN)
        if d['oncelik'] not in ONCELIK: raise Invalid('Önceliği seçin')
        konu, tur = text(d['konu'], 200, False), text(d['tur'], 80)
        if not konu: raise Invalid('Konuyu yazın')
        if not c.execute('SELECT 1 FROM ' + S + 'teblig_tur WHERE ad=%s', (tur,)).fetchone(): raise Invalid('Tebliğ türünü seçin')
        g = [day(d[k]) if d[k] is not None else None for k in ('yururluk', 'son', 'yayinGunu')]
        return dict(konu=konu, tur=tur, oncelik=d['oncelik'], metin=uzun(d['metin']), imza=boolean(d['imza']), yururluk=g[0], son_tarih=g[1], yayin_gunu=g[2], hedef=hedef_oku(d['hedef']), sinav=sinav_oku(d['sinav']), belge=uuid(d['belge']) if d['belge'] is not None else None, degisiklik=uzun(d['degisiklik'], en_cok=500))

    def kaydet(self, actor, ident, d, yonetici=False):
        """Taslağı oluşturur ya da değiştirir. Onaya gönderilmiş tebliğ önce geri alınır."""
        from psycopg.types.json import Jsonb
        shape(d, ('version', 'veri')); ident = uuid(ident)
        with self.store.tx() as c:
            y = self._hazirlayan(c, actor, yonetici); v = self._oku(c, d['veri']); self._denetle(c, Kadro(c), v['hedef'], y); v['hedef'] = Jsonb(v['hedef']); v['sinav'] = Jsonb(v['sinav']); v['alan'] = sorted(y.hazirla) if y.hazirla is not None else None
            if d['version'] is None:
                if c.execute('SELECT 1 FROM ' + S + 'teblig WHERE id=%s', (ident,)).fetchone(): raise Conflict('Bu tebliğ zaten kayıtlı')
                belge_denetle(c, actor, ident, v['belge'], d['veri']['ekler'])  # kayıttan önce: satır yazılınca dosya zaten bağlı görünür
                c.execute('INSERT INTO ' + S + 'teblig(id,hazirlayan,%s) VALUES(%%s,%%s,%s)' % (','.join(v), ','.join(['%s'] * len(v))), (ident, actor, *v.values())); ek_yaz(c, actor, ident, d['veri']['ekler']); self._olay(c, {'id': ident}, actor, 'olusturuldu'); n = 1
            else:
                t = self._al(c, ident, True); self._surum(t, d['version'])
                if t['hazirlayan'] != actor: raise Forbidden('Taslağı yalnız hazırlayan değiştirir.')
                if t['durum'] not in ACIK: raise Conflict('Onaya gönderilmiş tebliğ değiştirilemez; önce geri alın')
                belge_denetle(c, actor, ident, v['belge'], d['veri']['ekler'], t['onceki'])
                n = c.execute('UPDATE ' + S + 'teblig SET ' + ','.join(k + '=%s' for k in v) + ',version=version+1,updated_at=clock_timestamp() WHERE id=%s RETURNING version', (*v.values(), ident)).fetchone()['version']; ek_yaz(c, actor, ident, d['veri']['ekler'], t['onceki']); self._olay(c, t, actor, 'kaydedildi')
        return {'id': str(ident), 'version': n}

    def yeni_surum(self, actor, ident, d, yonetici=False):
        """Yayındaki tebliğin yerine geçecek taslak. Numara aynı kalır, sürüm artar; yenisi yayımlanana kadar eskisi yürürlüktedir."""
        from psycopg.types.json import Jsonb
        shape(d, ('kaynak', 'version')); ident = uuid(ident)
        with self.store.tx() as c:
            y = self._hazirlayan(c, actor, yonetici); t = self._al(c, d['kaynak'], True); self._surum(t, d['version'])
            if 'yeni_surum' not in self._eylemler(c, y, t, 'x'): raise Conflict('Bu tebliğ için yeni sürüm açılamaz')
            r = c.execute('SELECT max(revizyon) AS n FROM ' + S + "teblig WHERE no=%s AND durum<>'iptal'", (t['no'],)).fetchone()['n'] + 1
            c.execute('INSERT INTO ' + S + 'teblig(id,no,revizyon,onceki,konu,tur,oncelik,metin,imza,hedef,sinav,belge,alan,hazirlayan) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                      (ident, t['no'], r, t['id'], t['konu'], t['tur'], t['oncelik'], t['metin'], t['imza'], Jsonb(t['hedef']), Jsonb(t['sinav']), t['belge'], sorted(y.hazirla) if y.hazirla is not None else None, actor))
            c.execute('INSERT INTO ' + S + 'teblig_ek(teblig,dosya,sira,tip,kime) SELECT %s,dosya,sira,tip,kime FROM ' + S + 'teblig_ek WHERE teblig=%s', (ident, t['id']))
            self._olay(c, {'id': ident}, actor, 'surum_acildi', rev_yaz(duzen(c)['rev'], r))
        return {'id': str(ident), 'version': 1}

    @staticmethod
    def _gonderilir(c, K, t, M):
        """Onaya gönderirken ve onaylarken aranan şartlar."""
        from .teblig_kaynak import kaynak_guncel
        if not t['metin'] and not t['belge']: raise Invalid('Metni yazın, hazır belgeyi yükleyin ya da kütüphaneden doküman seçin')
        kaynak_guncel(c, t['belge'])
        if t['revizyon'] and len(t['degisiklik']) < 5: raise Invalid('Bu sürümde neyin değiştiğini yazın (en az 5 karakter)')
        if BOSLUK.search(t['metin']): raise Invalid('Metinde köşeli parantezli boş yerler kaldı. Doldurup yeniden gönderin.')
        if not M: raise Invalid('Seçimde çalışan personel yok. En az bir kişi seçin.')
        if not t['yururluk'] or not t['son_tarih']: raise Invalid('Yürürlük ve son onay tarihini seçin')
        if t['son_tarih'] < max(today(), t['yayin_gunu'] or today()): raise Invalid('Son onay tarihi yayın gününden önce olamaz')
        sinav_tam(t['sinav']); ek_denetle(c, K, t['id'], M)

    def islem(self, actor, ident, d, yonetici=False):
        """Hazırlayanın adımları: onaya gönderme, onaydan geri alma, iptal; yayındakini geri çekme."""
        shape(d, ('version', 'islem', 'gerekce')); i = d['islem']
        if i not in ('gonder', 'geri_al', 'iptal', 'cek'): raise Invalid('Geçersiz işlem')
        with self.store.tx() as c:
            y, K, t = self._yetkili(c, actor, yonetici), Kadro(c), self._al(c, ident, True); self._surum(t, d['version']); M = self._muhataplar(c, K, [t])[t['id']]
            if not self._gorunur(y, t, M): raise Missing('Tebliğ bulunamadı')
            if i not in self._eylemler(c, y, t, self._engel(c, K, y, t, M)): raise Conflict('Tebliğ bu işlem için uygun durumda değil ya da yetkiniz yok')
            g = gerekce_oku(d['gerekce']) if i == 'cek' or i == 'iptal' and t['durum'] != 'taslak' else ''
            alan = t['alan']
            if i == 'gonder':
                self._denetle(c, K, t['hedef'], y); alan = sorted(y.hazirla) if y.hazirla is not None else None; M = self._coz(K, t['hedef'], alan); self._gonderilir(c, K, t, M)
                if t['yayin_gunu'] and t['yayin_gunu'] < today(): raise Invalid('Yayın günü bugünden önce olamaz')
            yeni = {'gonder': 'onayda', 'geri_al': 'taslak', 'iptal': 'iptal', 'cek': 'geri_cekildi'}[i]
            n = c.execute('UPDATE ' + S + 'teblig SET durum=%s,gerekce=%s,alan=%s,version=version+1,updated_at=clock_timestamp() WHERE id=%s RETURNING version', (yeni, g, alan, t['id'])).fetchone()['version']; self._olay(c, t, actor, i, g)
            if i == 'gonder': self._onaya_duyur(c, K, dict(t, alan=alan), M, n)
            if i in ('cek', 'iptal') and actor != t['hazirlayan']: self._sonuc(c, t, 'geri çekildi' if i == 'cek' else 'iptal edildi', n)
        return {'id': str(t['id']), 'version': n, 'durum': yeni}

    def karar(self, actor, ident, d, yonetici=False):
        """Onay ya da gerekçeli düzeltme isteği. Onay numarayı verir; yayın günü ileri değilse tebliğ aynı işlemde yayımlanır."""
        from psycopg.types.json import Jsonb
        shape(d, ('version', 'karar', 'gerekce'))
        if d['karar'] not in ('onayla', 'duzelt'): raise Invalid('Geçersiz karar')
        with self.store.tx() as c:
            y, K, t = self._yetkili(c, actor, yonetici), Kadro(c), self._al(c, ident, True); M = self._muhataplar(c, K, [t])[t['id']]
            if not self._gorunur(y, t, M): raise Missing('Tebliğ bulunamadı')
            self._surum(t, d['version'])
            if t['durum'] != 'onayda': raise Conflict('Bu tebliğ onay beklemiyor')
            engel = self._engel(c, K, y, t, M)
            if engel: raise Forbidden(engel)
            if d['karar'] == 'duzelt':
                g = gerekce_oku(d['gerekce']); n = c.execute('UPDATE ' + S + "teblig SET durum='duzeltme',gerekce=%s,version=version+1,updated_at=clock_timestamp() WHERE id=%s RETURNING version", (g, t['id'])).fetchone()['version']
                self._olay(c, t, actor, 'duzelt', g); self._sonuc(c, t, 'düzeltme istendi', n); return {'id': str(t['id']), 'version': n, 'durum': 'duzeltme'}
            self._gonderilir(c, K, t, M); planli = bool(t['yayin_gunu'] and t['yayin_gunu'] > today()); tur = c.execute('SELECT s.id,s.ad FROM ' + S + 'teblig_tur t JOIN ' + S + 'teblig_seri s ON s.id=t.seri WHERE t.ad=%s', (t['tur'],)).fetchone(); no = t['no'] or numara(c, tur['id']); z = tasarim(duzen(c), tur['ad'])
            c.execute('UPDATE ' + S + "teblig SET durum='planli',no=%s,tasarim=%s,alan=%s::uuid[],onaylayan=%s,onay_at=clock_timestamp(),gerekce='',version=version+1,updated_at=clock_timestamp() WHERE id=%s", (no, Jsonb(z), self._onay_alani(c, K, y, t, M) if planli else t['alan'], actor, t['id'])); self._olay(c, t, actor, 'onayla', no + (' / ' + rev_yaz(z['rev'], t['revizyon']) if t['revizyon'] else ''))
            if not planli: self._yayimla(c, K, t, M)
            self._sonuc(c, t, 'onaylandı, ' + ('yayın günü ' + t['yayin_gunu'].strftime('%d.%m.%Y') if planli else 'yayında'), 'onay')
            return {'id': str(t['id']), 'version': t['version'] + (1 if planli else 2), 'durum': 'planli' if planli else 'yayinda', 'no': no}

    def _yayimla(self, c, K, t, M):
        """Muhatap listesini dondurur ve yayına alır; yeni sürümse eskisi kayıtta kalır, yerine yenisi geçer."""
        for r in self._kisiler(c, M): c.execute('INSERT INTO ' + S + 'teblig_muhatap(teblig,subject,ad,unvan,birim_id,birim) VALUES(%s,%s,%s,%s,%s,%s)', (t['id'], r['subject'], r['ad'], r['unvan'] or '', r['birim_id'], r['birim'] or ''))
        ek_dondur(c, K, t['id'], M)
        c.execute('UPDATE ' + S + "teblig SET durum='yayinda',yayin_at=clock_timestamp(),version=version+1,updated_at=clock_timestamp() WHERE id=%s", (t['id'],)); self._olay(c, t, None, 'yayimlandi', '%d kişi' % len(M))
        bildir(c, M, 'teblig:%s:yayin' % t['id'], bildirim(c, 'notice_new', konu=t['konu'], tarih=t['son_tarih'].strftime('%d.%m.%Y')), today())
        if t['onceki'] and c.execute('UPDATE ' + S + "teblig SET durum='yenilendi',version=version+1,updated_at=clock_timestamp() WHERE id=%s AND durum='yayinda' RETURNING id", (t['onceki'],)).fetchone(): self._olay(c, {'id': t['onceki']}, None, 'yenilendi', self.rev(c, self._al(c, t['id'])))

    def gunu_gelen(self):
        """Zamanlayıcı: yayın günü gelen onaylı tebliğler. Liste o gün dondurulur; birindeki hata diğerlerini durdurmaz."""
        out = {'published': 0, 'noticeFailed': 0}
        with self.store.tx() as c: ids = [r['id'] for r in c.execute('SELECT id FROM ' + S + "teblig WHERE durum='planli' AND yayin_gunu<=%s ORDER BY yayin_gunu,onay_at LIMIT 500", (today(),)).fetchall()]
        for i in ids:
            try:
                with self.store.tx() as c:
                    t = self._al(c, i, True)
                    if t['durum'] != 'planli': continue
                    K = Kadro(c); M = self._coz(K, t['hedef'], t['alan'])
                    if M: self._yayimla(c, K, t, M); self._sonuc(c, t, 'yayında', 'yayin'); out['published'] += 1
                    elif not c.execute('SELECT 1 FROM ' + S + "teblig_olay WHERE teblig=%s AND olay='muhatap_yok'", (i,)).fetchone(): self._olay(c, t, None, 'muhatap_yok'); self._sonuc(c, t, 'yayımlanamadı, seçimde çalışan personel yok', 'bos')
            except Exception: out['noticeFailed'] += 1
        return out

    # ---------- takip
    def hatirlat(self, actor, ident, d, yonetici=False):
        """Tamamlamayanlara bir günde en çok bir hatırlatma; izinli kişiye gitmez."""
        shape(d, ())
        with self.store.tx() as c:
            y, K, t = self._yetkili(c, actor, yonetici), Kadro(c), self._al(c, ident, True); M = self._muhataplar(c, K, [t])[t['id']]
            if not self._gorunur(y, t, M): raise Missing('Tebliğ bulunamadı')
            if 'hatirlat' not in self._eylemler(c, y, t, 'x'): raise Conflict('Bu tebliğ için hatırlatma gönderilemez')
            if bildirim(c, 'notice_reminder', konu='', tarih='') is None: raise Conflict('Tebliğ hatırlatması Sistem Ayarları › Bildirim Kuralları’nda kapalı')
            n = 0; B = {s: k for s, k in durumlar(c, [t])[t['id']].items() if not k['bitti']}
            for s, k in B.items():
                if not k['izinli']: n += bildir(c, {s}, 'teblig:%s:elle:%s' % (t['id'], today()), bildirim(c, 'notice_reminder', konu=t['konu'], tarih=k['son'].strftime('%d.%m.%Y')), today())
            if n: self._olay(c, t, actor, 'hatirlatildi', '%d kişi' % n)
        return {'sent': n, 'waiting': len(B)}

    def yanitla(self, actor, ident, soru, d, yonetici=False):
        shape(d, ('yanit',)); soru = uuid(soru); m = _satirlar(d['yanit'], 2000, 'Yanıtı yazın')
        with self.store.tx() as c:
            y, K, t = self._yetkili(c, actor, yonetici), Kadro(c), self._al(c, ident, True); M = self._muhataplar(c, K, [t])[t['id']]
            if not self._gorunur(y, t, M): raise Missing('Tebliğ bulunamadı')
            if 'yanitla' not in self._eylemler(c, y, t, 'x'): raise Conflict('Bu tebliğin soruları yanıtlanamaz')
            r = c.execute('UPDATE ' + S + 'teblig_soru SET yanit=%s,yanitlayan=%s,yanit_at=clock_timestamp() WHERE id=%s AND teblig=%s AND yanit IS NULL RETURNING subject', (m, actor, soru, t['id'])).fetchone()
            if not r: raise Conflict('Soru bulunamadı ya da yanıtlanmış')
            self._olay(c, t, actor, 'yanitlandi'); bildir(c, {r['subject']}, 'teblig:yanit:%s' % soru, bildirim(c, 'notice_answer', konu=t['konu']), today())
        return {'id': str(soru)}

    def kurum_ayari(self, actor, yonetici=False):
        """Okuma süresi, dosya sınırı ve gecikme ayarını bütün kurum için hazırlama yetkisi olan değiştirir."""
        with self.store.tx() as c:
            if self._hazirlayan(c, actor, yonetici).hazirla is not None: raise Forbidden('Bu ayarı bütün kurum için yetkili kişi değiştirir.')

    def yukleyebilir(self, actor, yonetici=False):
        with self.store.tx() as c: self._hazirlayan(c, actor, yonetici)

    # ---------- bildirim (portal gelen kutusu)
    def _onaya_duyur(self, c, K, t, M, n):
        """Tebliği onaylayabilecek kişiler: onay yetkisi verilenler ve muhatapların ortak birim amirleri. Düzen etkin değilken İK listesi."""
        from .yetki import Yetki
        from .yetki_kapi import Kapi
        g = today()
        if Kapi.etkin_mi(c):
            R = Yetki(self.store)._roller(c); kod = [k for k, r in R.items() if r['active'] and r['screens'].get(EKRAN, 0) >= 3]
            A = {r['subject'] for r in c.execute('SELECT pt.person_subject AS subject FROM ' + S + 'person_titles pt JOIN ' + S + 'title_duty x ON x.title_id=pt.title_id WHERE x.duty_code=ANY(%s) UNION SELECT subject FROM ' + S + 'duty_assignment WHERE duty_code=ANY(%s) AND ended_at IS NULL AND starts<=%s AND (ends IS NULL OR ends>=%s)', (kod, kod, g, g)).fetchall()}
            A |= onaylayan_unvanlilar(c); ortak = set.intersection(*(K.zincir[K.kisi[s]] if K.kisi[s] else set() for s in M)); A |= {r['manager_subject'] for r in c.execute('SELECT manager_subject FROM ' + S + 'units WHERE id=ANY(%s::uuid[]) AND manager_subject IS NOT NULL', (list(ortak),)).fetchall()}
            A = {s for s in A if s in K.kisi and (y := self._yetkili(c, s, roller=R)).acar and not self._engel(c, K, y, t, M)}
        else: A = {r['subject'] for r in c.execute(IK_LISTE, (g, g, g)).fetchall()}
        bildir(c, A - {t['hazirlayan']}, 'teblig:%s:onay:%s' % (t['id'], n), bildirim(c, 'notice_approval', konu=t['konu'], kisi=t['hazirlayan_ad'] or ''), g)

    @staticmethod
    def _sonuc(c, t, durum, ek): bildir(c, {t['hazirlayan']}, 'teblig:%s:sonuc:%s' % (t['id'], ek), bildirim(c, 'notice_result', konu=t['konu'], durum=durum), today())

    # ---------- ayarlar: tür, konu kütüphanesi, şablon
    def tur(self, actor, d, yonetici=False):
        """Türün hazır gelen ıslak imza seçimi ve numara serisi; açık tebliğlerin imza seçimini ve verilmiş numarayı değiştirmez."""
        shape(d, ('ad', 'imza', 'seri', 'version')); ad, imza, seri = text(d['ad'], 80), boolean(d['imza']), uuid(d['seri'])
        with self.store.tx() as c:
            if self._hazirlayan(c, actor, yonetici).hazirla is not None: raise Forbidden('Bu ayarı bütün kurum için yetkili kişi değiştirir.')
            if not c.execute('SELECT 1 FROM ' + S + 'teblig_seri WHERE id=%s', (seri,)).fetchone(): raise Invalid('Numara serisini seçin')
            r = c.execute('UPDATE ' + S + 'teblig_tur SET imza=%s,seri=%s,version=version+1,updated_by=%s,updated_at=clock_timestamp() WHERE ad=%s AND version=%s RETURNING version', (imza, seri, actor, ad, version(d['version']))).fetchone()
            if not r: raise Conflict('Tür ayarı değişti. Güncel bilgiyi yeniden alın.')
            self.store.audit(c, actor, 'teblig_tur', ('teblig.tur:' + ad)[:64])
        return {'version': r['version']}

    def hazir(self, actor, ident, d, yonetici=False):
        """Konu kütüphanesi ve şablon kaydı. Kayıt silinmez, listeden kaldırılır."""
        shape(d, ('cesit', 'ad', 'tur', 'metin', 'aktif', 'version')); ident = uuid(ident); ad, tur, m, aktif = text(d['ad'], 200), text(d['tur'], 80), uzun(d['metin'], True), boolean(d['aktif'])
        if d['cesit'] not in ('konu', 'sablon'): raise Invalid('Geçersiz kayıt türü')
        with self.store.tx() as c:
            y = self._hazirlayan(c, actor, yonetici)
            if not c.execute('SELECT 1 FROM ' + S + 'teblig_tur WHERE ad=%s', (tur,)).fetchone(): raise Invalid('Tebliğ türünü seçin')
            r = c.execute('SELECT * FROM ' + S + 'teblig_hazir WHERE id=%s FOR UPDATE', (ident,)).fetchone()
            if not self._hazir_yazar(y, r or {'cesit': d['cesit'], 'created_by': actor}): raise Forbidden('Bu kaydı değiştirme yetkiniz yok.')
            if (r is None) != (d['version'] is None) or r and (r['version'] != version(d['version']) or r['cesit'] != d['cesit']): raise Conflict('Kayıt değişti. Güncel bilgiyi yeniden alın.')
            if aktif and c.execute('SELECT 1 FROM ' + S + 'teblig_hazir WHERE cesit=%s AND lower(ad)=lower(%s) AND aktif AND id<>%s', (d['cesit'], ad, ident)).fetchone(): raise Conflict('Bu adla kayıt var')
            if r: c.execute('UPDATE ' + S + 'teblig_hazir SET ad=%s,tur=%s,metin=%s,aktif=%s,version=version+1,updated_by=%s,updated_at=clock_timestamp() WHERE id=%s', (ad, tur, m, aktif, actor, ident))
            else: c.execute('INSERT INTO ' + S + 'teblig_hazir(id,cesit,ad,tur,metin,aktif,created_by,updated_by) VALUES(%s,%s,%s,%s,%s,%s,%s,%s)', (ident, d['cesit'], ad, tur, m, aktif, actor, actor))
            self.store.audit(c, actor, str(ident), 'teblig.' + d['cesit'])
        return {'id': str(ident), 'version': (r['version'] if r else 0) + 1}
