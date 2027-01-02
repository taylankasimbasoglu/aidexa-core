"""EXA-16, 2. aşama: doküman, sürüm, kilit ve onay (DOC-K08, K09, K11, K17…K19, K23…K26, K31, K33, K34, K38, K40).

Görme ve işlem yetkisi yalnız Belgeler sınıfındadır; ekran, sunucunun verdiği 'eylem' listesini çizer. Dosya ve sürüm silinmez.
"""
import re

from ..db import uuid
from ..domain import Conflict, Forbidden, Invalid, Missing
from . import kurallar as K
from .alan import adi, evet, gecerlilik, iso, metin, sayi

ESKIDI = 'Kayıt bu sırada değişti. Güncel hâli getirildi.'
YAYIN = re.compile(r'R\d+ yayınlandı')  # yayının iz kaydı; kullanıcının yazdığı metin buna uymaz
AYAR = {'dosya_mb': 50, 'onay_hatirlat': True}  # DOC-K28
HASSAS_TUR = 'Hassas doküman PDF, JPG veya PNG olmalı. Öteki dosya türleri indirilmeden açılamaz, hassas dokümanın indirilmesi kapalıdır.'


class Belgeler:
    """Oturumdaki kişinin dokümanlardaki yeri."""
    def __init__(self, o):
        self.o, self.k, self.ben = o, o.k, o.sub
        self.L = {i: d for i, d in o.v.dokumanlar().items() if d['dolap'] in o.dolaplar and d['klasor'] in o.klasorler and d['tip'] in o.butun_tipler}  # okuma sürerken eklenen kayıt bir sonraki okumada görünür
        self.eski = o.v.ayrilan({d['sorumlu'] for d in self.L.values()} - set(o.k.kisiler))

    def duzey(self, d, kisi=None): return None if kisi is None and not self.o.kalite else self.o.duzey(d['dolap'], kisi)
    def tamlar(self, dolap): return [k for k in self.o.yetkiler.get(dolap, {}) if self.o.duzey(dolap, k) == 'tam']
    def sorumlu(self, d):
        """(sorumlu, yerine kişi seçilecek eski sorumlunun adı). Sorumlu ayrıldıysa ya da dolapta artık tam yetkili değilse sorumluluk yöneticisine, o yoksa dolabın biriminin yöneticisine geçer (DOC-K19, K34)."""
        s, k = d['sorumlu'], self.k
        if s in k.kisiler:
            if self.o.duzey(d['dolap'], s) == 'tam': return s, ''
            return k.amir.get(s) or k.yoneten(self.o.dolaplar[d['dolap']]['birim']) or k.doky, k.kisiler[s]['ad']
        e = self.eski.get(s) or {}
        return (e['amir'] if e.get('amir') in self.k.kisiler else self.k.yoneten(e.get('unit_id')) or self.k.yoneten(self.o.dolaplar[d['dolap']]['birim']) or k.doky), e.get('ad') or 'Ayrılan personel'
    def onay(self, d):
        c = d['c']; return self.k.onay_adimi(c['onaylar'], c['onay_tur'], c['kisi'], self.ben, c['yukleyen']) if c and c['durum'] == 'onay' else None
    def onay_sahibi(self, c, i): return self.k.sahibi(c['onaylar'][i], c['kisi'], c['yukleyen'])
    def yayincilar(self, d): return self.k.yayincilar(d['c']['kisi'], self.tamlar(d['dolap']), d['c']['yukleyen'])
    def yayin(self, d):
        """Yayın adımında kimin adına yayınlar; yetkisi yoksa None. Hazırlayan kendi dokümanını yayınlayamaz."""
        c = d['c']
        if not c or c['durum'] != 'yayin' or self.ben in (c['kisi'], c['yukleyen']): return None
        Y = self.yayincilar(d); return self.ben if self.ben in Y else next((a for a in Y if self.k.vekili(a) == self.ben), None)
    def sirada(self, d): return self.onay(d) is not None or self.yayin(d) is not None
    def devralan(self, d): s, e = self.sorumlu(d); return bool(e) and s == self.ben
    def okur(self, d): z = self.duzey(d); return bool(z) and (not d['ozel'] or self.ben in d['ozel']) and (d['y'] is not None or z == 'tam')
    def gorur(self, d): return self.okur(d) or self.sirada(d) or self.devralan(d)
    def duzer(self, d): return self.duzey(d) == 'tam' and self.okur(d)
    def calismayi_gorur(self, d): return self.duzer(d) or self.sirada(d)
    def birim_yoneticisi(self, d): return self.k.yoneten(self.o.dolaplar[d['dolap']]['birim']) == self.ben
    def taranmis(self, d): return K.UZANTI[(d['c'] or d['y'])['uzanti']][0] == 'tarama'
    def eksik(self, d): return self.taranmis(d) and not d['arsiv_no']  # DOC-K23, K24
    def kilit_acar(self, d):
        """Başkasının kilidini açma ve başkasında bekleyen taslağı düzeltmeye açma (DOC-K33)."""
        c = d['c']; return bool(c) and (c['durum'] == 'calisma' or c['durum'] == 'taslak' and not c['serbest']) and c['kisi'] != self.ben and (self.duzer(d) and not self.o.red or self.birim_yoneticisi(d))
    def alir(self, d):
        """Düzeltmeye alma: yayındaki doküman, kendi taslağı, kilidi açılmış taslak ya da yetkisi kalmamış kişinin taslağı."""
        c = d['c']; return self.duzer(d) and not self.o.red and (not c or c['durum'] == 'taslak' and (c['kisi'] == self.ben or c['serbest'] or c['kisi'] not in self.tamlar(d['dolap'])))
    def eylem(self, d):
        c, y, e = d['c'], d['y'], []; yaz = self.duzer(d) and not self.o.red; benim = bool(c) and c['kisi'] == self.ben and yaz
        if self.onay(d) is not None: e += ['onayla', 'geri']
        if self.yayin(d) is not None: e += ['yayinla', 'geri']
        if benim and c['durum'] == 'calisma': e.append('ver')
        if yaz and self.eksik(d): e.append('arsivno')
        if benim and c['durum'] == 'taslak' and not self.eksik(d): e.append('gonder')
        if self.alir(d): e.append('al')
        if self.kilit_acar(d): e.append('kilit')
        if yaz: e.append('yetki')
        if yaz and d['arsiv_no'] and self.taranmis(d): e.append('arsivduzelt')
        if yaz or self.devralan(d): e.append('sorumlu')
        return e

    def durum(self, d): return d['c']['durum'] if d['c'] and (self.calismayi_gorur(d) or not d['y']) else 'yayinda'
    def ad(self, kisi): return self.k.kisiler[kisi]['ad'] if kisi in self.k.kisiler else None
    def ozet(self, d):
        o, c, y = self.o, d['c'] if self.calismayi_gorur(d) else None, d['y']; s, e = self.sorumlu(d); dolap = o.dolaplar[d['dolap']]; g = y or d['c']
        return {'id': d['id'], 'no': d['no'], 'ad': d['ad'], 'tip': o.butun_tipler[d['tip']]['ad'], 'tur': K.UZANTI[g['uzanti']][0], 'dolap': d['dolap'], 'dolapAd': dolap['ad'], 'klasor': d['klasor'], 'klasorAd': o.klasorler[d['klasor']]['ad'], 'durum': self.durum(d),
                'yayin': {'no': y['no'], 'tarih': iso(y['yayin_tarih'])} if y else None, 'gecer': iso(d['gecer'] if y else g['gecer']), 'sorumlu': self.ad(s) or '', 'ayrilan': e if e and s == self.ben else '', 'calisan': c['kisi_ad'] if c else '',
                'hassas': d['hassas'], 'ozel': bool(d['ozel']), 'eksik': self.duzer(d) and self.eksik(d), 'sira': self.sirada(d), 'elimde': bool(c) and c['kisi'] == self.ben, 'surum': d['surum'], 'eylem': self.eylem(d)}
    def kilitli(self, birim):
        """Birim yöneticisinin açabileceği kilitler; sahibi izindeyse bekleyen taslak da."""
        bekler = lambda c: c['durum'] == 'calisma' or c['durum'] == 'taslak' and not c['serbest'] and bool((self.k.izin.get(c['kisi']) or {}).get('izinli'))
        return [{'id': d['id'], 'no': d['no'], 'ad': d['ad'], 'kisi': d['c']['kisi_ad'], 'tarih': iso(d['c']['tarih']), 'surum': d['surum'], 'taslak': d['c']['durum'] == 'taslak'} for d in self.L.values() if d['c'] and bekler(d['c']) and d['c']['kisi'] != self.ben and self.o.dolaplar[d['dolap']]['birim'] == birim]

    def surum_gorur(self, d, s): return self.duzer(d) if s['durum'] == 'birakildi' else self.calismayi_gorur(d) if s['durum'] in K.ACIK else self.gorur(d)
    def indirir(self, d, s): return not d['hassas'] or s['durum'] == 'calisma' and s['kisi'] == self.ben  # kilidi olan kişi düzeltmek için dosyayı alır
    def ayrinti(self, d):
        """Doküman sayfası."""
        o, k = self.o, self.k; c = d['c'] if self.calismayi_gorur(d) else None; t = o.butun_tipler[d['tip']]; s, _ = self.sorumlu(d); dolap = o.dolaplar[d['dolap']]
        sv = lambda x: {'id': x['id'], 'no': x['no'], 'durum': x['durum'], 'tarih': iso(x['yayin_tarih'] or x['tarih']), 'kisi': x['yayinlayan_ad'] or x['kisi_ad'], 'aciklama': x['aciklama'], 'tur': K.UZANTI[x['uzanti']][0], 'acilir': x['uzanti'] in K.GORUNUR, 'iner': self.indirir(d, x)}
        V = [x for x in o.v.surumler(d['id']) if self.surum_gorur(d, x)]; H = o.v.hareketler(d['id']); duzer = self.duzer(d); kisiler = o.yetkiler.get(d['dolap'], {})
        out = {**self.ozet(d), 'oda': o.odalar[dolap['oda']]['ad'], 'dolapAcik': bool(self.duzey(d)), 'firma': d['firma'], 'arsivNo': d['arsiv_no'] or '', 'tarama': self.taranmis(d), 'yonetici': self.ad(k.yerine(s)) if s else None,
               'surumler': [sv(x) for x in V], 'hareket': [{'at': x['at'], 'islem': x['islem'], 'kim': x['kim']} for x in H if duzer or YAYIN.fullmatch(x['islem'])],
               'gorenler': [{'ad': self.ad(x), 'duzey': o.duzey(d['dolap'], x)} for x in sorted(kisiler, key=lambda x: self.ad(x) or '') if o.duzey(d['dolap'], x) and (not d['ozel'] or x in d['ozel'])] if self.duzey(d) else None,
               'calis': {'id': c['id'], 'no': c['no'], 'durum': c['durum'], 'kisi': c['kisi_ad'], 'tarih': iso(c['tarih']), 'geri': c['geri'], 'gecer': iso(c['gecer']), 'serbest': c['serbest']} if c else None,
               'onay': {'kalite': t['kalite'], 'tur': (c and c['onay_tur']) or t['onay_tur'], 'gun': t['onay_gun'], 'tanim': [self.ad(x) or 'Ayrılan personel' for x in t['onaylayanlar'] if not (t['kalite'] and x == k.gm)], 'gm': self.ad(k.gm), 'adimlar': [self._adim(x, c) for x in c['onaylar']] if c else [],
                        'yayincilar': [self.ad(x) for x in self.yayincilar(d)] if c and c['durum'] in ('onay', 'yayin') else []}}
        if duzer:
            out['tamlar'] = [{'kisi': x, 'ad': self.ad(x), 'unvan': k.kisiler[x]['unvan']} for x in self.sorumlu_adaylari(d)]; out['sorumluKisi'] = '' if self.devralan(d) else s
            out['daralt'] = [{'kisi': x, 'ad': self.ad(x), 'secili': not d['ozel'] or x in d['ozel']} for x in sorted(kisiler, key=lambda x: self.ad(x) or '') if o.duzey(d['dolap'], x)]
        elif self.devralan(d): out['tamlar'] = [{'kisi': x, 'ad': self.ad(x), 'unvan': k.kisiler[x]['unvan']} for x in self.sorumlu_adaylari(d)]; out['sorumluKisi'] = ''
        return out
    def sorumlu_adaylari(self, d):
        """Dokümanı görebilen tam yetkililer; sorumluluğu devralan yönetici kişiye özel dokümanda dolabın her tam yetkilisini seçebilir, yoksa doküman sahipsiz kalır."""
        return [x for x in self.tamlar(d['dolap']) if not d['ozel'] or x in d['ozel'] or self.devralan(d)]
    def _adim(self, x, c):
        if x.get('yapan'): return {'asil': x['asil_ad'], 'unvan': x['unvan'], 'yapan': x['yapan_ad'], 'vekil': x['asil'] != x['yapan'], 'tarih': x['tarih'], 'sira': None}
        H = (c['kisi'], c['yukleyen']); a = self.k.sahibi(x, *H); i = self.k.izin.get(a) or {}; v = a and self.k.vekili(a)
        return {'asil': self.ad(a) or x['asil_ad'], 'unvan': x['unvan'], 'yapan': '', 'vekil': False, 'tarih': '', 'sira': {'izinli': bool(i.get('izinli')), 'vekil': self.ad(v) if v and v not in H else None}}


# ---- bildirim: aynı adımın haberi kişi başına bir kez yazılır
def onay_anahtari(c, i): return f"dok:{c['id']}:{c['deneme']}:{i}"
def onay_haberi(o, b, d, c, ek=''):
    """Sırası gelen onaylayanlara ve izindekinin vekiline haber."""
    for i in o.k.siradakiler(c['onaylar'], c['onay_tur']): o.bildir(b.onay_sahibi(c, i), onay_anahtari(c, i) + ek, d['ad'], 'Onayınızı bekliyor', f"dok-{d['id']}", True, vekile=(c['kisi'], c['yukleyen']))
def yayin_haberi(o, b, d, c):
    for y in b.yayincilar(d): o.bildir(y, onay_anahtari(c, 'yayin'), d['ad'], 'Yayınlamanızı bekliyor', f"dok-{d['id']}", True, vekile=(c['kisi'], c['yukleyen']))


class BelgeIslem:
    """Dokumantasyon'un doküman işlemleri. Her işlem belgeyi kilit altında yeniden okur."""
    @staticmethod
    def _belge(o, d, eylem=None, gorunmez=False):
        b = o.belgeler; x = b.L.get(sayi(d, 'dokuman'))
        if not x or not (b.gorur(x) or gorunmez and b.kilit_acar(x)): raise Missing('Doküman bulunamadı')
        if x['surum'] != d.get('surum'): raise Conflict(ESKIDI)
        if eylem and eylem not in b.eylem(x): raise Forbidden(o.red if o.red and o.kalite else 'Bu işlem şu anda size açık değil')
        return b, x
    @staticmethod
    def _dosya(o, d, hassas):
        f = o.v.dosya(uuid(d.get('dosya')), o.sub)
        if not f: raise Invalid('Yüklenen dosya bulunamadı. Dosyayı yeniden seçin.')
        if hassas and f['uzanti'] not in K.GORUNUR: raise Invalid(HASSAS_TUR)
        return f
    @staticmethod
    def _arsiv_no(o, v, haric=None):
        v = v.upper()
        if not re.fullmatch(r'(?=.*\d)[0-9A-ZÇĞİÖŞÜ]+(?:[-/.][0-9A-ZÇĞİÖŞÜ]+)*', v) or len(v) > 40: raise Invalid("Numarayı Arşiv Yönetimi'ndeki kaydında yazdığı gibi yazın.")
        if o.v.arsiv_no_var(v, haric): raise Invalid('Bu numara başka bir dokümanda kullanılmış.')
        return v

    def dok_yeni(self, o, d):
        o.yazar(); b = o.belgeler; x = o.dolap(sayi(d, 'dolap')); z = o.duzey(x['id'])
        if not z: raise Missing('Dolap bulunamadı')
        if z != 'tam': raise Forbidden('Dokümanı yalnız dolabın tam yetkilisi ekler')
        kl, tip, s, hassas, ozel = o.klasorler.get(sayi(d, 'klasor')), sayi(d, 'tip'), d.get('sorumlu'), evet(d, 'hassas'), evet(d, 'ozel')
        if not kl or kl['dolap'] != x['id']: raise Missing('Klasör bulunamadı')
        if tip not in x['tipler'] or tip not in o.tipler: raise Invalid('Bu doküman tipi dolapta kullanılamaz.')
        if s not in b.tamlar(x['id']): raise Invalid('Sorumlu, dolabın tam yetkililerinden seçilir.')
        ad, firma, g = adi(d, 3, 'Doküman adı en az 3 karakter olmalı.'), ' '.join(metin(d, 'firma', 0, 120, '').split()), gecerlilik(d, o.bugun); f = self._dosya(o, d, hassas); tarama = K.UZANTI[f['uzanti']][0] == 'tarama'
        a = metin(d, 'arsiv_no', 0, 40, '') if tarama else ''; a = self._arsiv_no(o, a) if a else None; kod = o.tipler[tip]['kod']; no = f'{kod}-{o.v.sira_no(kod):04d}'
        i = o.v.dokuman_ekle(no=no, ad=ad, tip=tip, dolap=x['id'], klasor=kl['id'], sorumlu=s, firma=firma, gecer=g, hassas=hassas, ozel=sorted({o.sub, s}) if ozel else None, arsiv_no=a)
        o.v.surum_ekle(dokuman=i, no=0, durum='taslak', dosya=f['id'], kisi=o.sub, kisi_ad=o.ad, aciklama='İlk sürüm', gecer=g); o.iz('dokuman', i, no + ' numarasıyla taslak kaydedildi')
        if s != o.sub: o.bildir(s, f'dok:{i}:sorumlu:{d["islem"]}', ad, 'Bu dokümanın sorumlusu oldunuz', f'dok-{i}')
        return {'mesaj': f'{no} taslağı kaydedildi. ' + ('Arşiv numarası yazılınca onaya gönderilebilir.' if tarama and not a else 'Hazır olunca onaya gönderin.'), 'dokuman': i}

    def dok_al(self, o, d):
        b, x = self._belge(o, d); c, y = x['c'], x['y']
        if not b.duzer(x) or o.red: raise Forbidden(o.red or 'Dokümanı yalnız dolabın tam yetkilisi düzeltir')
        if not b.alir(x): raise Conflict(f"{c['kisi_ad']} bu doküman üzerinde çalışıyor.")
        if c: o.v.surum_yaz(c['id'], durum='birakildi')  # eski taslak saklanır
        k = c or y; o.v.surum_ekle(dokuman=x['id'], no=c['no'] if c else y['no'] + 1, durum='calisma', dosya=k['dosya'], kisi=o.sub, kisi_ad=o.ad, gecer=c['gecer'] if c else x['gecer'], geri=c['geri'] if c else '')
        o.v.dokuman_yaz(x['id']); o.iz('dokuman', x['id'], 'Düzeltmeye alındı'); return 'Doküman size kilitlendi. Bitince geri verin.'

    def dok_ver(self, o, d):
        b, x = self._belge(o, d, 'ver'); c = x['c']; n, g = metin(d, 'aciklama', 5, 1000, 'Ne değiştiğini en az 5 karakterle yazın.'), gecerlilik(d, o.bugun)
        ek = {'dosya': self._dosya(o, d, x['hassas'])['id']} if d.get('dosya') else {}
        o.v.surum_yaz(c['id'], durum='taslak', aciklama=n, gecer=g, tarih=o.bugun, geri='', **ek); o.v.dokuman_yaz(x['id']); o.iz('dokuman', x['id'], f"R{c['no']} taslağı geri verildi: {n}"); return 'Taslak kaydedildi, kilit açıldı.'

    def dok_kilit(self, o, d):
        b, x = self._belge(o, d, gorunmez=True); c = x['c']
        if not b.kilit_acar(x): raise Forbidden('Kilidi dolabın başka bir tam yetkilisi veya birimin yöneticisi açar')
        if c['durum'] == 'taslak':  # taslak yerinde kalır, başka bir tam yetkili düzeltmeye alabilir
            o.v.surum_yaz(c['id'], serbest=True); o.v.dokuman_yaz(x['id']); o.iz('dokuman', x['id'], c['kisi_ad'] + ' üzerindeki taslak düzeltmeye açıldı'); o.bildir(c['kisi'], f"dok:{c['id']}:serbest", x['ad'], o.ad + ' taslağınızı başka yetkililerin düzeltmesine açtı', f"dok-{x['id']}"); return 'Taslak düzeltmeye açıldı.'
        o.v.surum_yaz(c['id'], durum='birakildi')
        if not x['y']: o.v.surum_ekle(dokuman=x['id'], no=c['no'], durum='taslak', dosya=c['dosya'], kisi=c['kisi'], kisi_ad=c['kisi_ad'], aciklama=c['aciklama'], gecer=c['gecer'], geri=c['geri'], serbest=True)
        o.v.dokuman_yaz(x['id']); o.iz('dokuman', x['id'], c['kisi_ad'] + ' üzerindeki kilit açıldı'); o.bildir(c['kisi'], f"dok:{c['id']}:kilit", x['ad'], o.ad + ' kilidi açtı, yarım çalışmanız taslaklarda', f"dok-{x['id']}"); return 'Kilit açıldı.'

    def dok_gonder(self, o, d):
        b, x = self._belge(o, d, 'gonder'); c, t, k = x['c'], o.butun_tipler[x['tip']], o.k
        if c['gecer'] and c['gecer'] <= o.bugun: raise Invalid('Taslaktaki geçerlilik tarihi geçmiş. Yeniden düzeltip yeni tarih yazın.')
        if not t['onaylayanlar']: raise Invalid(f"\"{t['ad']}\" tipinin onaylayanları tanımlı değil. Doküman yöneticisi Ayarlar ve Tanımlar'da belirler.")
        if set(t['onaylayanlar']) - set(k.kisiler): raise Invalid(f"\"{t['ad']}\" tipinin onay tanımında ayrılan personel var. Doküman yöneticisi Ayarlar ve Tanımlar'da düzeltir.")
        if t['kalite'] and not k.gm: raise Invalid("Genel müdür İnsan Kaynakları'nda tanımlı değil; kalite dokümanı onaya gönderilemez.")
        L = k.onay_listesi(t['onaylayanlar'], t['kalite'], o.sub, c['yukleyen'])
        if any(a is None for a, _ in L): raise Invalid('Sizin yerinize onaylayacak kişi yok: amiriniz ve doküman yöneticisi tanımlı değil.')
        c = {**c, 'deneme': c['deneme'] + 1, 'onay_tur': t['onay_tur'], 'onaylar': [{'asil': a, 'asil_ad': k.kisiler[a]['ad'], 'unvan': k.kisiler[a]['unvan'], 'son': s} for a, s in L]}
        o.v.surum_yaz(c['id'], durum='onay', geri='', deneme=c['deneme'], onay_tur=c['onay_tur'], onaylar=c['onaylar'], adim_tarih=o.bugun); o.v.dokuman_yaz(x['id']); o.iz('dokuman', x['id'], f"R{c['no']} onaya gönderildi"); onay_haberi(o, b, x, c)
        return 'Onaya gönderildi: ' + ', '.join(a['asil_ad'] for a in c['onaylar'])

    def dok_onayla(self, o, d):
        b, x = self._belge(o, d, 'onayla'); c = x['c']; i = b.onay(x); L = [dict(a) for a in c['onaylar']]; a = b.onay_sahibi(c, i)
        if a != L[i]['asil']: L[i].update(asil=a, asil_ad=o.k.kisiler[a]['ad'], unvan=o.k.kisiler[a]['unvan'])
        L[i].update(yapan=o.sub, yapan_ad=o.ad, tarih=iso(o.bugun)); c = {**c, 'onaylar': L}; x = {**x, 'c': c}; o.v.surum_yaz(c['id'], onaylar=L, adim_tarih=o.bugun); o.iz('dokuman', x['id'], f"R{c['no']} onaylandı" + self._vekil(o, a))
        if any(not a.get('yapan') for a in L): o.v.dokuman_yaz(x['id']); onay_haberi(o, b, x, c); return 'Onayınız kaydedildi. Sıradaki onay bekleniyor.'
        if not any(a.get('son') for a in L): return f"Onaylandı ve {self._yayina(o, x, o.ad + self._vekil(o, a))} yayınlandı."
        Y = b.yayincilar(x)
        if not Y: raise Invalid('Yayınlayacak kişi yok: hazırlayanın amiri ve doküman yöneticisi tanımlı değil.')
        o.v.surum_yaz(c['id'], durum='yayin'); o.v.dokuman_yaz(x['id']); yayin_haberi(o, b, x, c); o.bildir(c['kisi'], onay_anahtari(c, 'bitti'), x['ad'], 'Onaylandı, yayın bekliyor', f"dok-{x['id']}"); return 'Onaylandı. Yayınlayacak kişi: ' + ', '.join(b.ad(y) for y in Y)
    @staticmethod
    def _vekil(o, a): return '' if a == o.sub else f" ({o.k.kisiler[a]['unvan'] or 'Onaylayan'} vekili, asıl: {o.k.kisiler[a]['ad']})"

    def _yayina(self, o, x, kim):
        c, y = x['c'], x['y']; r = f"R{c['no']}"
        if c['gecer'] and c['gecer'] <= o.bugun: raise Invalid('Dokümanın geçerlilik tarihi geçmiş; yayınlanamaz. Yazara geri gönderin.')
        if y: o.v.surum_yaz(y['id'], durum='eski')
        o.v.surum_yaz(c['id'], durum='yayinda', yayin_tarih=o.bugun, yayinlayan_ad=kim[:400]); o.v.dokuman_yaz(x['id'], gecer=c['gecer']); o.iz('dokuman', x['id'], r + ' yayınlandı')
        for s in {c['kisi'], o.belgeler.sorumlu(x)[0]}: o.bildir(s, f"dok:{c['id']}:yayinda", x['ad'], r + ' yayınlandı', f"dok-{x['id']}")
        return r
    def dok_yayinla(self, o, d):
        b, x = self._belge(o, d, 'yayinla'); r = self._yayina(o, x, o.ad + self._vekil(o, b.yayin(x))); return f'{r} yayınlandı.' + (f" R{x['y']['no']} eski sürüm olarak saklandı." if x['y'] else '')

    def dok_geri(self, o, d):
        b, x = self._belge(o, d, 'geri'); c = x['c']; n = metin(d, 'neden', 5, 1000, 'Gerekçeyi en az 5 karakterle yazın.'); i = b.onay(x); a = b.yayin(x) if i is None else b.onay_sahibi(c, i)
        o.v.surum_yaz(c['id'], durum='taslak', geri=n, onaylar=[]); o.v.dokuman_yaz(x['id']); o.iz('dokuman', x['id'], 'Geri gönderildi: ' + n + self._vekil(o, a)); o.bildir(c['kisi'], onay_anahtari(c, 'geri'), x['ad'], 'Geri gönderildi: ' + n, f"dok-{x['id']}"); return 'Yazara geri gönderildi.'

    def dok_arsivno(self, o, d):
        b, x = self._belge(o, d); eski = x['arsiv_no']
        if not {'arsivno', 'arsivduzelt'} & set(b.eylem(x)): raise Forbidden(o.red or 'Bu işlem şu anda size açık değil')
        n = self._arsiv_no(o, metin(d, 'arsiv_no', 1, 40, 'Arşiv belge numarasını yazın.'), x['id']); o.v.dokuman_yaz(x['id'], arsiv_no=n); o.iz('dokuman', x['id'], 'Arşiv belge numarası ' + (f'düzeltildi: {eski}, yeni {n}' if eski else 'yazıldı: ' + n)); return 'Numara kaydedildi.' + ('' if eski else ' Doküman onaya gönderilebilir.')

    def dok_sorumlu(self, o, d):
        b, x = self._belge(o, d, 'sorumlu'); s = d.get('kisi')
        if s not in b.sorumlu_adaylari(x): raise Invalid('Sorumlu, dokümanı görebilen tam yetkililerden seçilir.')
        ad = b.ad(s); o.v.dokuman_yaz(x['id'], sorumlu=s, **({'ozel': sorted({*x['ozel'], s})} if x['ozel'] and s not in x['ozel'] else {})); o.iz('dokuman', x['id'], 'Sorumlu: ' + ad); o.bildir(s, f"dok:{x['id']}:sorumlu:{d['islem']}", x['ad'], 'Bu dokümanın sorumlusu oldunuz', f"dok-{x['id']}"); return 'Sorumlu kaydedildi: ' + ad

    def dok_yetki(self, o, d):
        """Yetki dokümanda daraltılır, genişletilmez (DOC-K13)."""
        b, x = self._belge(o, d, 'yetki'); S, h = d.get('kisiler'), evet(d, 'hassas'); hepsi = {k for k in o.yetkiler.get(x['dolap'], {}) if o.duzey(x['dolap'], k)}
        if not isinstance(S, list) or any(not isinstance(k, str) for k in S) or not set(S) <= hepsi: raise Invalid('Seçim geçersiz')
        if o.sub not in S: raise Invalid('Kendi erişiminizi kaldıramazsınız.')
        if x['sorumlu'] in hepsi and x['sorumlu'] not in S: raise Invalid('Sorumlunun erişimi kaldırılamaz.')
        if x['c'] and x['c']['kisi'] in hepsi and x['c']['kisi'] not in S: raise Invalid(f"{x['c']['kisi_ad']} bu doküman üzerinde çalışıyor, erişimi kaldırılamaz.")
        if h and not x['hassas'] and any(s and s['uzanti'] not in K.GORUNUR for s in (x['y'], x['c'])): raise Invalid(HASSAS_TUR)
        o.v.dokuman_yaz(x['id'], ozel=None if set(S) == hepsi else sorted(set(S)), hassas=h)
        o.iz('dokuman', x['id'], 'Yetki değiştirildi. Görebilenler: ' + ('dolabın yetkilileri' if set(S) == hepsi else ', '.join(sorted(b.ad(k) for k in set(S)))) + ('; hassas' if h else '')); return 'Yetki kaydedildi.'

    # ---- Ayarlar ve Tanımlar
    def tip(self, o, d):
        o.doky_ister(); no = d.get('tip'); t = None if no is None else o.tipler.get(sayi(d, 'tip'))
        if no is not None and not t: raise Missing('Doküman tipi bulunamadı')
        kod = metin(d, 'kod', 0, 20, '').replace('i', 'İ').upper(); L, g = d.get('onaylayanlar'), d.get('onay_gun')
        if not t:
            ad = adi(d, 3, 'Tip adı en az 3 karakter olmalı.')
            if len(ad) > 80: raise Invalid('Tip adı en çok 80 karakter olabilir')
            if o.v.tip_var(K.anahtar(ad)): raise Conflict('Bu adda bir tip var.')
        elif t['surum'] != d.get('surum'): raise Conflict(ESKIDI)
        if not re.fullmatch('[A-ZÇĞİÖŞÜ]{2,4}', kod): raise Invalid('Numara kodu 2 ile 4 harf olmalı. Örnek: PRO')
        if o.v.tip_kod_var(kod, t and t['id']): raise Conflict('Bu kod başka bir tipte kullanılıyor.')
        if d.get('onay_tur') not in K.ONAY_TUR: raise Invalid('Seçim geçersiz')
        if not isinstance(L, list) or not L: raise Invalid('En az bir onaylayan seçin.')
        if len(L) > 20 or any(not isinstance(k, str) or k not in o.k.yoneticiler for k in L) or len(set(L)) != len(L): raise Invalid('Onaylayanlar yöneticilerden seçilir; en çok 20 kişi.')
        if type(g) is not int or not 1 <= g <= 90: raise Invalid('Onay süresi 1 ile 90 gün arasında olmalı.')
        x = {'kod': kod, 'kalite': evet(d, 'kalite'), 'onay_tur': d['onay_tur'], 'onaylayanlar': L, 'onay_gun': g}
        if t: o.v.tip_yaz(t['id'], **x); i, ad = t['id'], t['ad']
        else: i = o.v.tip_ekle(ad, K.anahtar(ad), x)
        o.iz('tip', i, f"Doküman tipi kaydedildi: {ad}, {kod}; " + ('kalite; ' if x['kalite'] else '') + f"{x['onay_tur']}; {g} gün; " + ', '.join(o.k.kisiler[k]['ad'] for k in L)); return 'Doküman tipi kaydedildi.'

    def ayar(self, o, d):
        o.doky_ister(); m, h = d.get('dosya_mb'), evet(d, 'onay_hatirlat')
        if type(m) is not int or not 1 <= m <= 200: raise Invalid('Dosya sınırı 1 ile 200 MB arasında olmalı.')
        for ad, v in (('dosya_mb', m), ('onay_hatirlat', h)):
            if o.ayar[ad] != v: o.v.ayar_yaz(ad, v, o.sub); o.iz('ayar', ad, ('Dosya sınırı: %d MB' % v) if ad == 'dosya_mb' else 'Onay hatırlatması ' + ('açıldı' if v else 'kapatıldı'))
        return 'Ayarlar kaydedildi.'


BELGE_ISLEM = {'dok_yeni': BelgeIslem.dok_yeni, 'dok_al': BelgeIslem.dok_al, 'dok_ver': BelgeIslem.dok_ver, 'dok_kilit': BelgeIslem.dok_kilit, 'dok_gonder': BelgeIslem.dok_gonder, 'dok_onayla': BelgeIslem.dok_onayla, 'dok_yayinla': BelgeIslem.dok_yayinla, 'dok_geri': BelgeIslem.dok_geri,
               'dok_arsivno': BelgeIslem.dok_arsivno, 'dok_sorumlu': BelgeIslem.dok_sorumlu, 'dok_yetki': BelgeIslem.dok_yetki, 'tip': BelgeIslem.tip, 'ayar': BelgeIslem.ayar}
