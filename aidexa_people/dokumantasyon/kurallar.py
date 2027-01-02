"""EXA-16: veritabanı bilmeyen kurallar: birimin yöneticisi, genel müdür, vekil ve talebin onay sırası."""
from ..personnel import unit_chain

DUZEY = {'oku': 'Salt okunur', 'tam': 'Tam yetkili'}
TUR = ('Dolap', 'Oda')
SIRA = ('birim', 'gm', 'dy')  # DOC-K38: birim yöneticisi, genel müdür, sonra doküman yöneticisi açar
ILK_KLASOR = 'Genel'


def anahtar(ad):
    """Aynı ad denetimi: büyük ve küçük harf, baştaki ve aradaki fazla boşluk ayrı sayılmaz; I ve İ Türkçe küçültülür."""
    return ' '.join(ad.replace('I', 'ı').replace('İ', 'i').lower().split())


class Kurum:
    """İnsan Kaynakları'nın bugünkü hâli. birimler: {id: satır}, kisiler: {kişi: satır} (yalnız çalışan personel), amir: {kişi: amiri}."""
    def __init__(self, birimler, kisiler, amir, izin, doky=None):
        self.birimler, self.kisiler, self.amir, self.izin = birimler, kisiler, amir, izin
        self.doky = doky if doky in kisiler else None
        self._kapsar = {i: next((u['id'] for u in unit_chain(i, birimler) if u['manager_subject'] in kisiler), None) for i in birimler}
        self.gm = self._genel_mudur()
        # DOC-K22, K25: dolaba yalnız yönetici girer. Yönetici: bir birimin başı ya da en az bir çalışanın amiri.
        self.yoneticiler = ({u['manager_subject'] for u in birimler.values() if u['active']} | set(amir.values()) | {self.doky, self.gm}) & set(kisiler)

    def _genel_mudur(self):
        """Genel Müdürlük biriminin başı; o boşsa unvanı Genel Müdür olan tek kişi."""
        for tur in ('GENEL_MUDURLUK', 'GENEL_MERKEZ'):
            L = {u['manager_subject'] for u in self.birimler.values() if u['active'] and u['tur'] == tur and u['manager_subject'] in self.kisiler}
            if len(L) == 1: return L.pop()
        L = [k for k, p in self.kisiler.items() if p['unvan'] == 'Genel Müdür']
        return L[0] if len(L) == 1 else None

    def yoneten(self, birim):
        """Birimin yöneticisi; kendi yöneticisi yoksa bağlı olduğu en yakın birimin yöneticisi."""
        u = self._kapsar.get(birim); return self.birimler[u]['manager_subject'] if u else None

    def yonettigi(self, kisi): return [i for i, u in self.birimler.items() if u['active'] and self.yoneten(i) == kisi]

    def personeli(self, birim):
        """Talep rolü verilebilecek kişiler (DOC-K36): birimin yöneticisine bağlı çalışanlar; yönetici ve doküman yöneticisi dışında."""
        y, u = self.yoneten(birim), self._kapsar.get(birim)
        alt = lambda p: any(x['id'] == birim for x in unit_chain(p['birim'], self.birimler)) and self._kapsar.get(p['birim']) == u
        return [k for k, p in self.kisiler.items() if u and k not in (y, self.doky) and alt(p)]

    def vekili(self, kisi):
        v = (self.izin.get(kisi) or {}).get('vekil'); return v if v in self.kisiler and v != kisi else None

    def yerine(self, kisi): return next((x for x in (self.amir.get(kisi), self.doky) if x and x != kisi), None)

    def onaylayan(self, adim, birim, isteyen):
        """Adımın asıl sahibi. Kimse kendi talebini onaylamaz: adım amirine, o yoksa doküman yöneticisine geçer (DOC-K18)."""
        k = self.yoneten(birim) if adim == 'birim' else self.gm if adim == 'gm' else self.doky
        return self.yerine(k) if k and k == isteyen and adim != 'dy' else k

    def onaylar_mi(self, adim, birim, isteyen, ben):
        """Asıl kişi her zaman, vekili yalnız asıl izindeyken onaylar; vekil kendi talebini onaylayamaz (DOC-K40)."""
        a = self.onaylayan(adim, birim, isteyen)
        return a is not None and ben != isteyen and (ben == a or self.vekili(a) == ben)

    def sonraki(self, adim, birim, isteyen, onaylayanlar):
        """Onaydan sonraki adım. Genel müdür aynı talebi birim yöneticisi olarak onayladıysa ikinci kez sorulmaz."""
        if adim == 'birim' and self.onaylayan('gm', birim, isteyen) not in onaylayanlar: return 'gm'
        return 'dy'
