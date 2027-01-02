"""EXA-16: Dokümantasyon Yönetimi işlemleri, 1. aşama. Ekrandan tek istek biçimi gelir: {islem, tur, …}; her işlem kendi yetkisini burada denetler.

Kütüphane Kalite yetkisi (access-quality-management) ister (DOC-K22). Talep açmak, talebi onaylamak ve kendi biriminin dolap yetkilerini belirlemek kişiye
verilmiş görevlerdir; Kalite yetkisi olmayan kişi bunları Benim Sayfam'dan yapar (DOC-K32). Bütün yazmalar tek kilitle sıraya girer.
"""
from ..db import uuid
from ..domain import Conflict, Forbidden, Invalid, Missing, today
from ..isg_yonetim import yetki
from . import kurallar as K
from .veri import Depo

UYGULAMA = 'quality-management'  # sayfayı açan yetkiyle aynıdır
SAYFA = '/kalite/dokumanlar'
KISISEL = '/benim-sayfam?ekran=dokumanlar'
ESKIDI = 'Kayıt bu sırada değişti. Güncel hâli getirildi.'
YOK = 'Bu işlem için yetkiniz yok'


# ---- istek alanları
def metin(d, ad, en_az, sinir, mesaj):
    v = d.get(ad, '')
    if not isinstance(v, str) or any(ord(c) < 32 and c not in '\n\t' or 127 <= ord(c) < 160 or 0xD800 <= ord(c) < 0xE000 for c in v): raise Invalid('Yazı alanında geçersiz karakter var')
    v = v.strip()
    if len(v) > sinir: raise Invalid(f'Yazı en çok {sinir} karakter olabilir')
    if len(v) < en_az: raise Invalid(mesaj)
    return v


def adi(d, en_az, mesaj): return ' '.join(metin(d, 'ad', en_az, 120, mesaj).split())


def sayi(d, ad):
    v = d.get(ad)
    if type(v) is not int or not 0 < v < 2 ** 53: raise Invalid('Seçim geçersiz')
    return v


def iso(t): return t.isoformat() if t else None


class Oturum:
    """Tek isteğin okuduğu kayıtlar ve kişinin modüldeki yeri."""
    def __init__(self, c, sub, roller, k):
        self.v, self.sub, self.bugun = Depo(c), sub, today()
        try: _, self.red, _, _ = yetki(roller, k, UYGULAMA); self.kalite = True
        except Forbidden: self.red, self.kalite = YOK, False
        self.k = self.v.kurum(); self.ben = self.k.kisiler.get(sub)
        self.ad = self.ben['ad'] if self.ben else 'Portal yöneticisi'
        self.admin = self.kalite and 'portal-admin' in roller
        self.dy = self.kalite and (self.admin or sub == self.k.doky)
        self.yonetici = sub in self.k.yoneticiler
        self.tipler = {t['id']: t for t in self.v.tipler()}; self.odalar = {x['id']: x for x in self.v.odalar()}; self.dolaplar = {x['id']: x for x in self.v.dolaplar()}
        self.yetkiler, self.talepciler = self.v.yetkiler(), self.v.talepciler()

    # ---- yetki
    def duzey(self, dolap, kisi=None):
        """Dolaptaki geçerli yetki. Yöneticiliği biten kişinin eski yetkisi işlemez (DOC-K22)."""
        kisi = kisi or self.sub
        return self.yetkiler.get(dolap, {}).get(kisi) if kisi in self.k.yoneticiler else None
    def birimlerim(self): return self.k.yonettigi(self.sub)
    def talep_birimim(self): return [b for b, k in self.talepciler.items() if k == self.sub and self.k.birimler[b]['active'] and self.sub in self.k.personeli(b)]
    def yazar(self):
        if self.red: raise Forbidden(self.red)
    def doky_ister(self):
        if not self.dy: raise Forbidden('Bu işlemi yalnız doküman yöneticisi yapar')
        self.yazar()
    def dolap(self, no):
        x = self.dolaplar.get(no)
        if not x: raise Missing('Dolap bulunamadı')
        return x
    def onaylarim(self, t): return t['durum'] in ('birim', 'gm') and self.k.onaylar_mi(t['durum'], t['birim'], t['kisi'], self.sub) or t['durum'] == 'dy' and self.dy and not self.red and t['kisi'] != self.sub  # kimse kendi talebini sonuçlandırmaz
    def gorur(self, t):
        """Talebi açan, birimin yöneticisi, sırası gelen ya da onay vermiş kişi, genel müdür (kendi adımından sonra) ve doküman yöneticisi görür."""
        k = self.k; temsil = lambda a: a is not None and self.sub in (a, k.vekili(a))
        return (t['kisi'] == self.sub or self.onaylarim(t) or temsil(k.yoneten(t['birim'])) or any(self.sub in (o['asil'], o['yapan']) for o in t['onaylar'])
                or t['durum'] != 'birim' and temsil(k.gm) or t['durum'] not in ('birim', 'gm') and self.dy)

    # ---- yazma yardımcıları
    def iz(self, konu, kayit, islem): self.v.hareket(konu, kayit, islem, self.ad, self.sub)
    def bildir(self, kisi, anahtar, baslik, mesaj, ekran, acil=False, vekile=None):
        """vekile: talebi açan kişi; verilirse izindeki onaylayanın vekiline de haber gider, vekil kendi talebi için haber almaz."""
        if kisi and kisi != self.sub: self.v.bildir(kisi, anahtar, baslik, mesaj, ekran, acil)
        v = kisi and vekile and self.k.vekili(kisi)
        if v and v not in (self.sub, vekile): self.v.bildir(v, anahtar, baslik, f"{mesaj} ({self.k.kisiler[kisi]['ad']} vekili)", ekran, acil)
    def talep_haberi(self, no, t, durum):
        """Sıradaki kişiye onay isteği, talebi açana ilerleme haberi."""
        a = self.k.onaylayan(durum, t['birim'], t['kisi'])
        self.bildir(a, f'talep:{no}:{durum}', t['ad'], f"{t['tur']} talebi " + ('açılmayı bekliyor' if durum == 'dy' else 'onayınızı bekliyor'), 'talep', True, vekile=None if durum == 'dy' else t['kisi'])
        if durum != 'birim': self.bildir(t['kisi'], f'talep:{no}:{durum}:acan', t['ad'], 'Talebiniz onaylandı, ' + ('genel müdüre' if durum == 'gm' else 'doküman yöneticisine') + ' geçti', 'taleplerim')
        return a


class Dokumantasyon:
    def __init__(self, store): self.store = store

    def oku(self, sub, roller, k):
        with self.store.tx() as c: return self._durum(Oturum(c, sub, roller, k))

    def _durum(self, o):
        """Kişinin görebildiği kayıtlar. Yetkisi olmayan dolabın adı ve sayısı hiçbir listede yer almaz."""
        k, B = o.k, o.k.birimler; birim = lambda i: B[i]['name']; kisi = lambda s: k.kisiler[s]['ad'] if s in k.kisiler else None
        K_ = {}
        for x in o.v.klasorler(): K_.setdefault(x['dolap'], []).append({'id': x['id'], 'ad': x['ad']})
        kart = lambda s: {'kisi': s, **{a: k.kisiler[s][a] for a in ('ad', 'unvan')}}
        sirali = lambda L: sorted(map(kart, L), key=lambda x: (x['ad'], x['kisi']))
        dolap = lambda d: {'id': d['id'], 'ad': d['ad'], 'oda': d['oda'], 'birim': birim(d['birim']), 'klasorler': K_.get(d['id'], []), 'tipler': [o.tipler[t]['ad'] for t in d['tipler'] if t in o.tipler]}
        birimlerim = o.birimlerim()
        benim = [{**dolap(d), 'duzey': o.duzey(d['id']), 'yetkilerim': d['birim'] in birimlerim} for d in o.dolaplar.values() if o.duzey(d['id'])] if o.kalite else []
        odalar, talepci = {d['oda'] for d in benim}, o.talep_birimim()
        tt = [t for t in o.v.talepler() if o.gorur(t)]; bekleyen = [t['id'] for t in tt if o.onaylarim(t)]
        out = {'bugun': iso(o.bugun), 'ben': {'ad': o.ad, 'unvan': o.ben['unvan'] if o.ben else ''}, 'kalite': o.kalite, 'salt': o.red if o.kalite else '', 'dy': o.dy, 'yonetici': o.yonetici,
               'odalar': [{'id': x['id'], 'ad': x['ad'], 'aciklama': x['aciklama']} for x in o.odalar.values() if x['id'] in odalar or o.dy], 'dolaplar': benim,
               'talepci': [{'id': str(b), 'ad': birim(b)} for b in talepci], 'bekleyen': bekleyen, 'talepler': [self._talep(o, t, birim, kisi) for t in tt],
               # Onay verebilenler: birim yöneticisi, genel müdür, doküman yöneticisi ve izindeki onaylayanın vekili
               'talepGorur': bool(o.dy or birimlerim or o.sub == k.gm or bekleyen or any(k.vekili(a) == o.sub for a in {k.gm, *(k.yoneten(b) for b in B)} - {None})),
               'vekil': [{'ad': kisi(a), 'bitis': iso(x['bitis']), 'izinli': x['izinli']} for a, x in k.izin.items() if k.vekili(a) == o.sub and a in k.yoneticiler],
               'yetki': None, 'yapi': None}
        if birimlerim:
            Y = sirali(k.yoneticiler); L = []
            for b in birimlerim:
                D = [d for d in o.dolaplar.values() if d['birim'] == b]; aday = k.personeli(b)
                if not D and not aday: continue
                t = o.talepciler.get(b); L.append({'id': str(b), 'ad': birim(b), 'talepci': t if t in aday else '', 'adaylar': sirali(aday),
                                                   'dolaplar': [{'id': d['id'], 'ad': d['ad'], 'surum': d['surum'], 'yetkili': [{**kart(s), 'duzey': z} for s, z in sorted(o.yetkiler.get(d['id'], {}).items(), key=lambda x: kisi(x[0]) or '') if o.duzey(d['id'], s)]} for d in D]})
            out['yetki'] = {'birimler': L, 'yoneticiler': Y}
        if o.dy:
            sahip = {k.gm, k.doky, *(k.yoneten(d['birim']) for d in o.dolaplar.values()), *(k.yoneten(b) for b in o.talepciler), *(s for y in o.yetkiler.values() for s, z in y.items() if z == 'tam')}
            out['yapi'] = {'dolaplar': [{**dolap(d), 'birimId': str(d['birim']), 'surum': d['surum'], 'tipId': d['tipler'], 'yoneten': kisi(k.yoneten(d['birim']))} for d in o.dolaplar.values()],
                           'birimler': [{'id': str(i), 'ad': u['name'], 'yoneten': kisi(k.yoneten(i))} for i, u in B.items() if u['active']], 'tipler': [{'id': t['id'], 'ad': t['ad']} for t in o.tipler.values()],
                           'doky': k.doky or '', 'gm': kisi(k.gm), 'dokyAday': sirali(k.kisiler) if o.admin else None,
                           'izinde': [{**kart(s), 'bitis': iso(k.izin[s]['bitis']), 'vekil': kart(k.vekili(s)) if k.vekili(s) else None} for s in sorted(sahip & set(k.izin) & set(k.kisiler), key=kisi) if k.izin[s]['izinli']]}
        return out

    @staticmethod
    def _talep(o, t, birim, kisi):
        a = o.k.onaylayan(t['durum'], t['birim'], t['kisi']) if t['durum'] in K.SIRA else None; x = o.k.izin.get(a) or {}; v = a and o.k.vekili(a)
        sira = None if t['durum'] not in ('birim', 'gm') else {'ad': kisi(a), 'izinli': bool(x.get('izinli')), 'vekil': kisi(v) if v and v != t['kisi'] else None}
        return {'id': t['id'], 'tur': t['tur'], 'ad': t['ad'], 'neden': t['neden'], 'birim': birim(t['birim']), 'birimId': str(t['birim']), 'kisi': t['kisi_ad'], 'benim': t['kisi'] == o.sub, 'tarih': iso(t['tarih']), 'durum': t['durum'],
                'onaylar': [{'asil': y['asil_ad'], 'unvan': y['unvan'], 'yapan': y['yapan_ad'], 'vekil': y['asil'] != y['yapan'], 'tarih': y['tarih']} for y in t['onaylar']], 'sira': sira, 'ret': t['ret_neden'], 'reddeden': t['ret_ad']}

    def islem(self, sub, roller, k, d):
        if not isinstance(d, dict): raise Invalid('İstek geçersiz')
        ident, tur = uuid(d.get('islem')), d.get('tur'); yap = ISLEM.get(tur) if isinstance(tur, str) else None
        if not yap: raise Invalid('İşlem geçersiz')
        with self.store.tx() as c:
            Depo(c).kilit(); eski = Depo(c).once(ident, sub)
            if eski:
                if eski['ad'] != tur: raise Conflict('Bu işlem kimliği başka bir işlemde kullanılmış')
                mesaj = eski['sonuc']
            else: o = Oturum(c, sub, roller, k); mesaj = yap(self, o, d); o.v.bitti(ident, sub, tur, mesaj)
            return {'mesaj': mesaj, 'durum': self._durum(Oturum(c, sub, roller, k))}

    # ---- doküman yöneticisi: oda ve dolap (DOC-K16, K25)
    def _talepten(self, o, d, tur):
        """Oda ya da dolap bir talep için açılıyorsa talep, sırası bu adımda olmalıdır."""
        if d.get('talep') is None: return None
        no = sayi(d, 'talep'); t = next((x for x in o.v.talepler() if x['id'] == no), None)
        if not t or t['tur'] != tur: raise Missing('Talep bulunamadı')
        if t['durum'] != 'dy': raise Conflict(ESKIDI)
        if not o.onaylarim(t): raise Forbidden('Kendi talebinizi siz sonuçlandıramazsınız')
        return t
    def _talep_acildi(self, o, t):
        if t: o.v.talep_ilerlet(t['id'], 'acildi', t['onaylar']); o.iz('talep', t['id'], t['tur'] + ' açıldı'); o.bildir(t['kisi'], f"talep:{t['id']}:acildi", t['ad'], t['tur'] + ' açıldı', 'taleplerim')

    def oda(self, o, d):
        o.doky_ister(); t = self._talepten(o, d, 'Oda'); ad = adi(d, 3, 'Oda adı en az 3 karakter olmalı.'); a = metin(d, 'aciklama', 0, 300, '')
        if o.v.oda_var(K.anahtar(ad)): raise Conflict('Bu adda bir oda var.')
        no = o.v.oda_ekle(ad, K.anahtar(ad), a); o.iz('oda', no, 'Oda eklendi: ' + ad); self._talep_acildi(o, t); return 'Oda eklendi.'

    def _dolap_alan(self, o, d):
        ad = adi(d, 3, 'Dolap adı en az 3 karakter olmalı.'); oda = sayi(d, 'oda'); T = d.get('tipler')
        if oda not in o.odalar: raise Missing('Oda bulunamadı')
        if not isinstance(T, list) or not T: raise Invalid('En az bir doküman tipi seçin.')
        if any(type(x) is not int or x not in o.tipler for x in T) or len(set(T)) != len(T): raise Invalid('Doküman tipi geçersiz')
        return ad, oda, sorted(T)
    def dolap_ekle(self, o, d):
        o.doky_ister(); t = self._talepten(o, d, 'Dolap'); ad, oda, T = self._dolap_alan(o, d); b = uuid(d.get('birim'))
        if b not in o.k.birimler or not o.k.birimler[b]['active']: raise Missing('Birim bulunamadı')
        if t and t['birim'] != b: raise Invalid('Dolap, talebi açan birim için açılır.')
        y = o.k.yoneten(b)
        if not y: raise Invalid("Bu birimin yöneticisi İnsan Kaynakları'nda tanımlı değil. Dolabın yetkilerini belirleyecek kişi yok.")
        if o.v.dolap_var(b, K.anahtar(ad)): raise Conflict('Bu birimde aynı adda bir dolap var.')
        no = o.v.dolap_ekle(oda, b, ad, K.anahtar(ad), T); o.v.klasor_ekle(no, K.ILK_KLASOR, K.anahtar(K.ILK_KLASOR)); o.iz('dolap', no, f"Dolap açıldı: {ad}, {o.k.birimler[b]['name']}")
        o.bildir(y, f'dolap:{no}', ad, 'Yeni dolap açıldı, yetkileri belirleyin', 'yetki'); self._talep_acildi(o, t); return f"Dolap açıldı. Yetkileri {o.k.kisiler[y]['ad']} belirleyecek."
    def dolap_degis(self, o, d):
        o.doky_ister(); x = o.dolap(sayi(d, 'dolap')); ad, oda, T = self._dolap_alan(o, d)
        if x['surum'] != d.get('surum'): raise Conflict(ESKIDI)
        if o.v.dolap_var(x['birim'], K.anahtar(ad), x['id']): raise Conflict('Bu birimde aynı adda bir dolap var.')
        o.v.dolap_degis(x['id'], oda, ad, K.anahtar(ad), T); o.iz('dolap', x['id'], f"Dolap düzenlendi: {x['ad']}, yeni adı {ad}; oda {o.odalar[oda]['ad']}; tipler " + ', '.join(o.tipler[t]['ad'] for t in T)); return 'Dolap kaydedildi.'

    def doky(self, o, d):
        """Doküman yöneticisini portal yöneticisi seçer."""
        if not o.admin: raise Forbidden('Doküman yöneticisini portal yöneticisi seçer')
        s = d.get('kisi')
        if not isinstance(s, str) or s not in o.k.kisiler: raise Missing('Kişi bulunamadı')
        o.v.ayar_yaz('yonetici', s, o.sub); ad = o.k.kisiler[s]['ad']; o.iz('ayar', 'yonetici', 'Doküman yöneticisi: ' + ad)
        if s != o.k.doky: o.bildir(s, f"doky:{d['islem']}", 'Dokümantasyon Yönetimi', 'Doküman yöneticisi oldunuz', 'genel')
        return 'Doküman yöneticisi kaydedildi: ' + ad

    # ---- dolabın tam yetkilisi
    def klasor(self, o, d):
        o.yazar(); x = o.dolap(sayi(d, 'dolap')); z = o.duzey(x['id'])
        if not z: raise Missing('Dolap bulunamadı')  # yetkisi olmayana dolabın varlığı söylenmez
        if z != 'tam': raise Forbidden('Klasörü yalnız dolabın tam yetkilisi açar')
        ad = adi(d, 2, 'Klasör adı en az 2 karakter olmalı.')
        if not o.v.klasor_ekle(x['id'], ad, K.anahtar(ad)): raise Conflict('Bu dolapta aynı adda klasör var.')
        o.iz('dolap', x['id'], 'Klasör eklendi: ' + ad); return 'Klasör eklendi.'

    # ---- birimin yöneticisi: dolap yetkisi ve talep rolü (DOC-K22, K25, K36)
    def _benim_birimim(self, o, b, mesaj):
        if b not in o.k.birimler or o.k.yoneten(b) != o.sub: raise Forbidden(mesaj)
    def yetki(self, o, d):
        x = o.dolap(sayi(d, 'dolap'))
        if o.k.yoneten(x['birim']) != o.sub and not o.dy and not (o.kalite and o.duzey(x['id'])): raise Missing('Dolap bulunamadı')  # yetkisi olmayana dolabın varlığı söylenmez
        self._benim_birimim(o, x['birim'], 'Dolabın yetkilerini yalnız birimin yöneticisi belirler'); y = d.get('yetkiler')
        if not isinstance(y, dict) or not all(isinstance(z, str) and z in K.DUZEY for z in y.values()): raise Invalid('Seçim geçersiz')
        if set(y) - o.k.yoneticiler: raise Invalid('Yetki yalnız yöneticilere verilir.')
        if 'tam' not in y.values(): raise Invalid('Dolapta en az bir tam yetkili olmalı.')
        if x['surum'] != d.get('surum'): raise Conflict(ESKIDI)
        eski = o.yetkiler.get(x['id'], {}); ad = lambda s: o.k.kisiler[s]['ad'] if s in o.k.kisiler else 'Ayrılan personel'
        L = [f"{ad(s)}: {K.DUZEY.get(eski.get(s), 'Yok')}, yeni {K.DUZEY.get(y.get(s), 'Yok')}" for s in sorted({*eski, *y}) if eski.get(s) != y.get(s)]
        if L: o.v.yetki_yaz(x['id'], y); o.iz('dolap', x['id'], 'Yetkiler değişti. ' + '; '.join(L))
        for s in y:
            if s not in eski: o.bildir(s, f"yetki:{x['id']}:{d['islem']}", x['ad'], 'Dolap size açıldı: ' + K.DUZEY[y[s]].lower(), 'kutuphane')
        return 'Yetkiler kaydedildi.'
    def talepci(self, o, d):
        b = uuid(d.get('birim')); self._benim_birimim(o, b, 'Talep rolünü yalnız birimin yöneticisi verir'); s = d.get('kisi')
        if s is not None and s not in o.k.personeli(b): raise Invalid('Talep rolü yalnız biriminizdeki bir personele verilir.')
        if o.talepciler.get(b) != s:
            o.v.talepci_yaz(b, s, o.sub); ad = o.k.birimler[b]['name']; o.iz('birim', b, f'Talep rolü: ' + (o.k.kisiler[s]['ad'] if s else 'kaldırıldı'))
            if s: o.bildir(s, f"talepci:{d['islem']}", ad, 'Talep rolü size verildi', 'taleplerim')
        return 'Talep rolü verildi: ' + o.k.kisiler[s]['ad'] if s else 'Talep rolü kaldırıldı.'

    # ---- talep (DOC-K32, K38, K40)
    def talep_ac(self, o, d):
        b = uuid(d.get('birim'))
        if b not in o.talep_birimim(): raise Forbidden('Bu birimde talep rolünüz yok')
        if d.get('talep_tur') not in K.TUR: raise Invalid('Seçim geçersiz')
        ad, n = adi(d, 3, 'Ad en az 3 karakter olmalı.'), metin(d, 'neden', 5, 1000, 'Gerekçeyi en az 5 karakterle yazın.'); t = {'birim': b, 'kisi': o.sub, 'tur': d['talep_tur'], 'ad': ad}
        no = o.v.talep_ekle(b, o.sub, o.ad, t['tur'], ad, n); o.iz('talep', no, f"{t['tur']} talebi açıldı: {ad}"); a = o.talep_haberi(no, t, 'birim'); return 'Talep gönderildi: ' + o.k.kisiler[a]['ad']
    def _siradaki(self, o, d):
        no = sayi(d, 'talep'); t = next((x for x in o.v.talepler() if x['id'] == no and o.gorur(x)), None)
        if not t: raise Missing('Talep bulunamadı')
        if t['durum'] != d.get('durum'): raise Conflict(ESKIDI)
        if not o.onaylarim(t): raise Forbidden('Bu talep sizin onayınızda değil')
        return t
    def talep_onay(self, o, d):
        t = self._siradaki(o, d)
        if t['durum'] == 'dy': raise Invalid('Talep bu adımda açılır ya da reddedilir.')
        a = o.k.onaylayan(t['durum'], t['birim'], t['kisi']); p = o.k.kisiler[a]
        L = t['onaylar'] + [{'asil': a, 'asil_ad': p['ad'], 'unvan': p['unvan'], 'yapan': o.sub, 'yapan_ad': o.ad, 'tarih': iso(o.bugun)}]; s = o.k.sonraki(t['durum'], t['birim'], t['kisi'], {x['asil'] for x in L})
        o.v.talep_ilerlet(t['id'], s, L); o.iz('talep', t['id'], 'Onaylandı' + ('' if a == o.sub else f" ({p['unvan'] or 'Onaylayan'} vekili, asıl: {p['ad']})")); o.talep_haberi(t['id'], t, s)
        return 'Onaylandı. ' + ('Genel müdürün onayına geçti.' if s == 'gm' else 'Doküman yöneticisine geçti.')
    def talep_ret(self, o, d):
        t = self._siradaki(o, d); n = metin(d, 'neden', 5, 1000, 'Gerekçeyi en az 5 karakterle yazın.'); o.v.talep_reddet(t['id'], n, o.ad); o.iz('talep', t['id'], 'Reddedildi: ' + n)
        o.bildir(t['kisi'], f"talep:{t['id']}:ret", t['ad'], 'Talebiniz reddedildi: ' + n, 'taleplerim'); return 'Talep reddedildi.'


ISLEM = {'oda': Dokumantasyon.oda, 'dolap_ekle': Dokumantasyon.dolap_ekle, 'dolap_degis': Dokumantasyon.dolap_degis, 'doky': Dokumantasyon.doky, 'klasor': Dokumantasyon.klasor, 'yetki': Dokumantasyon.yetki,
         'talepci': Dokumantasyon.talepci, 'talep_ac': Dokumantasyon.talep_ac, 'talep_onay': Dokumantasyon.talep_onay, 'talep_ret': Dokumantasyon.talep_ret}
