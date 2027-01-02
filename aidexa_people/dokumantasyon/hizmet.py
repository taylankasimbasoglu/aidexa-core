"""EXA-16: Dokümantasyon Yönetimi işlemleri: oda, dolap, yetki ve talep; doküman işlemleri belge.py'dedir. Ekrandan tek istek biçimi gelir: {islem, tur, …}; her işlem kendi yetkisini burada denetler.

Kütüphane Kalite yetkisi (access-quality-management) ister (DOC-K22). Talep açmak, talebi onaylamak ve kendi biriminin dolap yetkilerini belirlemek kişiye
verilmiş görevlerdir; Kalite yetkisi olmayan kişi bunları Benim Sayfam'dan yapar (DOC-K32). Bütün yazmalar tek kilitle sıraya girer.
"""
from functools import cached_property

from ..db import uuid
from ..domain import Conflict, Forbidden, Invalid, Missing, today
from ..isg_yonetim import yetki
from . import kurallar as K, tarama
from .alan import adi, iso, metin, sayi
from .belge import AYAR, BELGE_ISLEM, ESKIDI, BelgeIslem, Belgeler
from .dosya import Dosyalar
from .veri import Depo

UYGULAMA = 'quality-management'  # sayfayı açan yetkiyle aynıdır
SAYFA = '/kalite/dokumanlar'
KISISEL = '/benim-sayfam?ekran=dokumanlar'
YOK = 'Bu işlem için yetkiniz yok'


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
        self.butun_tipler = {t['id']: t for t in self.v.tipler()}; self.tipler = {i: t for i, t in self.butun_tipler.items() if t['aktif']}; self.odalar = {x['id']: x for x in self.v.odalar()}; self.dolaplar = {x['id']: x for x in self.v.dolaplar() if x['oda'] in self.odalar}
        self.yetkiler, self.talepciler = self.v.yetkiler(), self.v.talepciler(); self.klasorler = {x['id']: x for x in self.v.klasorler()}; self.ayar = {**AYAR, **{a: d for a, d in self.v.ayarlar().items() if a in AYAR}}
    @cached_property
    def belgeler(self): return Belgeler(self)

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
        """vekile: talebi açan ya da dokümanı hazırlayan kişiler; verilirse izindeki onaylayanın vekiline de haber gider, vekil kendi talebi için haber almaz."""
        if kisi and kisi != self.sub: self.v.bildir(kisi, anahtar, baslik, mesaj, ekran, acil)
        v = kisi and vekile and self.k.vekili(kisi)
        if v and v not in (self.sub, *vekile): self.v.bildir(v, anahtar, baslik, f"{mesaj} ({self.k.kisiler[kisi]['ad']} vekili)", ekran, acil)
    def talep_haberi(self, no, t, durum):
        """Sıradaki kişiye onay isteği, talebi açana ilerleme haberi."""
        a = self.k.onaylayan(durum, t['birim'], t['kisi'])
        self.bildir(a, f'talep:{no}:{durum}', t['ad'], f"{t['tur']} talebi " + ('açılmayı bekliyor' if durum == 'dy' else 'onayınızı bekliyor'), 'talep', True, vekile=None if durum == 'dy' else (t['kisi'],))
        if durum != 'birim': self.bildir(t['kisi'], f'talep:{no}:{durum}:acan', t['ad'], 'Talebiniz onaylandı, ' + ('genel müdüre' if durum == 'gm' else 'doküman yöneticisine') + ' geçti', 'taleplerim')
        return a


class Dokumantasyon(BelgeIslem):
    def __init__(self, store, hassas=None): self.store, self.dosyalar = store, Dosyalar(store, hassas)

    def oku(self, sub, roller, k, acik=None):
        """acik: ayrıntısı da istenen doküman."""
        with self.store.tx() as c: return self._durum(Oturum(c, sub, roller, k), acik)

    # ---- dosya
    def dosya_baslat(self, sub, roller, k, d):
        with self.store.tx() as c:
            o = Oturum(c, sub, roller, k); o.yazar(); mb = o.ayar['dosya_mb']
            if not any(o.duzey(x) == 'tam' for x in o.dolaplar): raise Forbidden('Dosyayı yalnız bir dolabın tam yetkilisi yükler')
        return self.dosyalar.baslat(sub, d, mb)
    def dosya_ac(self, sub, roller, k, no, islem, ekrandan=True):
        """Sürümün dosyası. ekrandan: isteği modülün ekranı yaptı; adres çubuğundan açılan hassas dosya bilgisayara ineceği için verilmez. Açma ve indirme hareketlere yazılır; yazılamazsa dosya verilmez."""
        if islem not in ('gor', 'indir'): raise Invalid('İstek geçersiz')
        with self.store.tx() as c:
            o = Oturum(c, sub, roller, k); b = o.belgeler; s = o.v.surum(no); x = s and b.L.get(s['dokuman'])
            if not x or not b.gorur(x) or not b.surum_gorur(x, s): raise Missing('Doküman bulunamadı')
            if (islem == 'indir' or not ekrandan) and not b.indirir(x, s): raise Forbidden('Hassas doküman indirilemez.')
            if islem == 'gor' and s['uzanti'] not in K.GORUNUR: raise Invalid('Bu dosya türü tarayıcıda açılmaz. Dosyayı indirin.')
            o.iz('dokuman', x['id'], f"R{s['no']} " + ('görüntülendi' if islem == 'gor' else 'indirildi')); r = o.v.dosya_bilgi(s['dosya'])
        return self.dosyalar.akis(r, f"{x['no']} R{s['no']} {x['ad']}".translate({ord(c): '-' for c in '/\\:*?"<>|'}))

    def _durum(self, o, acik=None):
        """Kişinin görebildiği kayıtlar. Yetkisi olmayan dolabın adı ve sayısı hiçbir listede yer almaz."""
        k, B = o.k, o.k.birimler; birim = lambda i: B[i]['name']; kisi = lambda s: k.kisiler[s]['ad'] if s in k.kisiler else None
        b = o.belgeler; D_ = [d for d in b.L.values() if b.gorur(d)]; K_ = {}
        for x in o.klasorler.values(): K_.setdefault(x['dolap'], []).append({'id': x['id'], 'ad': x['ad']})
        kart = lambda s: {'kisi': s, **{a: k.kisiler[s][a] for a in ('ad', 'unvan')}}
        sirali = lambda L: sorted(map(kart, L), key=lambda x: (x['ad'], x['kisi']))
        dolap = lambda d: {'id': d['id'], 'ad': d['ad'], 'oda': d['oda'], 'birim': birim(d['birim']), 'klasorler': K_.get(d['id'], []), 'tipler': [o.tipler[t]['ad'] for t in d['tipler'] if t in o.tipler]}
        birimlerim = o.birimlerim()
        benim = [{**dolap(d), 'duzey': o.duzey(d['id']), 'yetkilerim': d['birim'] in birimlerim, 'tipSec': [[t, o.tipler[t]['ad']] for t in d['tipler'] if t in o.tipler], 'tamlar': [[x, kisi(x)] for x in b.tamlar(d['id'])] if o.duzey(d['id']) == 'tam' else []} for d in o.dolaplar.values() if o.duzey(d['id'])] if o.kalite else []
        odalar, talepci = {d['oda'] for d in benim}, o.talep_birimim()
        tt = [t for t in o.v.talepler() if o.gorur(t)]; bekleyen = [t['id'] for t in tt if o.onaylarim(t)]
        out = {'bugun': iso(o.bugun), 'ben': {'ad': o.ad, 'unvan': o.ben['unvan'] if o.ben else ''}, 'kalite': o.kalite, 'salt': o.red if o.kalite else '', 'dy': o.dy, 'yonetici': o.yonetici,
               'odalar': [{'id': x['id'], 'ad': x['ad'], 'aciklama': x['aciklama']} for x in o.odalar.values() if x['id'] in odalar or o.dy], 'dolaplar': benim,
               'talepci': [{'id': str(b), 'ad': birim(b)} for b in talepci], 'bekleyen': bekleyen, 'talepler': [self._talep(o, t, birim, kisi) for t in tt],
               # Onay verebilenler: birim yöneticisi, genel müdür, doküman yöneticisi ve izindeki onaylayanın vekili
               'talepGorur': bool(o.dy or birimlerim or o.sub == k.gm or bekleyen or any(k.vekili(a) == o.sub for a in {k.gm, *(k.yoneten(b) for b in B)} - {None})),
               'vekil': [{'ad': kisi(a), 'bitis': iso(x['bitis']), 'izinli': x['izinli']} for a, x in k.izin.items() if k.vekili(a) == o.sub and a in k.yoneticiler],
               'yetki': None, 'yapi': None, 'benKisi': o.sub, 'dokumanlar': [b.ozet(d) for d in D_], 'dosyaMb': o.ayar['dosya_mb'], 'yukleme': bool(tarama.adres()), 'dokuman': b.ayrinti(b.L[acik]) if acik in b.L and b.gorur(b.L[acik]) else None,
               'sonHareket': [{'at': x['at'], 'dokuman': int(x['kayit']), 'islem': x['islem'], 'kim': x['kim']} for x in o.v.son_hareketler([d['id'] for d in D_ if b.duzer(d)], [d['id'] for d in D_ if b.okur(d) and not b.duzer(d)])] if o.kalite else []}
        if birimlerim:
            Y = sirali(k.yoneticiler); L = []
            for u in birimlerim:
                D = [d for d in o.dolaplar.values() if d['birim'] == u]; aday = k.personeli(u)
                if not D and not aday: continue
                t = o.talepciler.get(u); L.append({'id': str(u), 'ad': birim(u), 'kilitli': b.kilitli(u), 'talepci': t if t in aday else '', 'adaylar': sirali(aday),
                                                   'dolaplar': [{'id': d['id'], 'ad': d['ad'], 'surum': d['surum'], 'yetkili': [{**kart(s), 'duzey': z} for s, z in sorted(o.yetkiler.get(d['id'], {}).items(), key=lambda x: kisi(x[0]) or '') if o.duzey(d['id'], s)]} for d in D]})
            out['yetki'] = {'birimler': L, 'yoneticiler': Y}
        if o.dy:
            sahip = {k.gm, k.doky, *(k.yoneten(d['birim']) for d in o.dolaplar.values()), *(k.yoneten(b) for b in o.talepciler), *(s for y in o.yetkiler.values() for s, z in y.items() if z == 'tam'), *(x for t in o.tipler.values() for x in t['onaylayanlar'])}
            out['yapi'] = {'dolaplar': [{**dolap(d), 'birimId': str(d['birim']), 'surum': d['surum'], 'tipId': d['tipler'], 'yoneten': kisi(k.yoneten(d['birim']))} for d in o.dolaplar.values()],
                           'birimler': [{'id': str(i), 'ad': u['name'], 'yoneten': kisi(k.yoneten(i))} for i, u in B.items() if u['active']], 'tipler': [{**{a: t[a] for a in ('id', 'ad', 'kod', 'kalite', 'simge', 'onay_tur', 'onay_gun', 'surum')}, 'onaylayanlar': [{'kisi': x, 'ad': kisi(x) or 'Ayrılan personel'} for x in t['onaylayanlar']]} for t in o.tipler.values()], 'yoneticiler': sirali(k.yoneticiler), 'ayar': o.ayar,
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
                sonuc = eski['sonuc']
            else: o = Oturum(c, sub, roller, k); sonuc = yap(self, o, d); o.v.bitti(ident, sub, tur, sonuc)
            sonuc = sonuc if isinstance(sonuc, dict) else {'mesaj': sonuc}; acik = sonuc.get('dokuman') or d.get('acik')
            return {**sonuc, 'durum': self._durum(Oturum(c, sub, roller, k), acik if type(acik) is int else None)}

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
        t = next((e['tip'] for e in o.belgeler.L.values() if e['dolap'] == x['id'] and e['tip'] not in T), None)
        if t: raise Invalid(f"Dolapta \"{o.butun_tipler[t]['ad']}\" tipinde doküman var, tip kaldırılamaz.")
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
        giden = {s for s, z in eski.items() if z == 'tam' and s in o.k.yoneticiler and y.get(s) != 'tam'}
        for e in o.belgeler.L.values():
            s = next((s for s in (e['sorumlu'], e['c'] and not e['c']['serbest'] and e['c']['kisi']) if s in giden), None) if e['dolap'] == x['id'] else None
            if s: raise Invalid(f"{ad(s)}, \"{e['ad']}\" dokümanından sorumlu veya üzerinde çalışıyor. Önce onu devredin.")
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
         'talepci': Dokumantasyon.talepci, 'talep_ac': Dokumantasyon.talep_ac, 'talep_onay': Dokumantasyon.talep_onay, 'talep_ret': Dokumantasyon.talep_ret, **BELGE_ISLEM}
