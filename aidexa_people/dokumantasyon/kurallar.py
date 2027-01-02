"""EXA-16: veritabanı bilmeyen kurallar: birimin yöneticisi, genel müdür, vekil, talebin ve dokümanın onay sırası, dosya türleri."""
from ..personnel import unit_chain

DUZEY = {'oku': 'Salt okunur', 'tam': 'Tam yetkili'}
TUR = ('Dolap', 'Oda')
SIRA = ('birim', 'gm', 'dy')  # DOC-K38: birim yöneticisi, genel müdür, sonra doküman yöneticisi açar
ILK_KLASOR = 'Genel'
ONAY_TUR = ('Sıralı', 'Aynı anda', 'Karışık')
ACIK = ('calisma', 'taslak', 'onay', 'yayin')  # hazırlanan sürümün durumları
# uzantı: (ekrandaki tür, MIME). Yalnız GORUNUR olanlar tarayıcıda açılır, ötekiler indirilir
UZANTI = {'doc': ('word', 'application/msword'), 'docx': ('word', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'), 'xls': ('excel', 'application/vnd.ms-excel'),
          'xlsx': ('excel', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'), 'ppt': ('sunum', 'application/vnd.ms-powerpoint'), 'pptx': ('sunum', 'application/vnd.openxmlformats-officedocument.presentationml.presentation'),
          'pdf': ('pdf', 'application/pdf'), 'jpg': ('tarama', 'image/jpeg'), 'jpeg': ('tarama', 'image/jpeg'), 'png': ('tarama', 'image/png'), 'tif': ('tarama', 'image/tiff'), 'tiff': ('tarama', 'image/tiff'),
          'dwg': ('cizim', 'application/acad'), 'dxf': ('cizim', 'application/dxf')}
GORUNUR = frozenset(('pdf', 'jpg', 'jpeg', 'png'))
_IMZA = {'doc': (b'\xd0\xcf\x11\xe0',), 'docx': (b'PK\x03\x04',), 'pdf': (b'%PDF-',), 'jpg': (b'\xff\xd8\xff',), 'png': (b'\x89PNG\r\n\x1a\n',), 'tif': (b'II*\0', b'MM\0*'), 'dwg': (b'AC10',)}
_AYNI = {'xls': 'doc', 'ppt': 'doc', 'xlsx': 'docx', 'pptx': 'docx', 'jpeg': 'jpg', 'tiff': 'tif'}


def icerik_uyar(uzanti, bas):
    """Dosyanın başı uzantısıyla uyuşuyor mu? Adı değiştirilmiş dosya kabul edilmez."""
    if uzanti == 'dxf': return bas.startswith(b'AutoCAD Binary DXF') or b'\0' not in bas[:4096] and bas.lstrip(b'\xef\xbb\xbf \t\r\n').split(b'\n', 1)[0].strip() in (b'0', b'999')
    return bas.startswith(_IMZA[_AYNI.get(uzanti, uzanti)])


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

    def yerine(self, kisi, haz=()):
        """Kişinin yerine geçen: amiri, o yoksa doküman yöneticisi. haz: dokümanı hazırlayanlar; verilirse onlara geçmez, kimse kalmazsa genel müdüre gider."""
        return next((x for x in (self.amir.get(kisi), self.doky, self.gm if haz else None) if x and x != kisi and x not in haz), None)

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

    # ---- doküman onayı (DOC-K11, K18, K31, K38, K40). haz: taslağı hazırlayan; yukleyen: dosyayı başkası yüklediyse o kişi. İkisi de kendi işini onaylayamaz, yayınlayamaz
    @staticmethod
    def _haz(*x): return frozenset(x) - {None}
    def onay_listesi(self, tanim, kalite, haz, yukleyen=None):
        """Onaya gönderilince kimlerin onaylayacağı: [(kişi, son onay mı)]. Hazırlayanın adımı amirine, o yoksa doküman yöneticisine geçer; kalite dokümanında son onay genel müdürdedir."""
        H = self._haz(haz, yukleyen); L = list(dict.fromkeys(self.yerine(x, H) if x in H else x for x in tanim))
        if not kalite: return [(x, False) for x in L]
        g = self.yerine(self.gm, H) if self.gm in H else self.gm
        return [(x, False) for x in L if x != g] + [(g, True)]

    def sahibi(self, o, haz, yukleyen=None):
        """Onay adımının bugünkü sahibi. Son onay, o gün genel müdür kimse onundur. Onaylayan kurumdan ayrıldıysa adım doküman yöneticisine, o da hazırlayansa genel müdüre geçer."""
        H = self._haz(haz, yukleyen)
        if o.get('son') and self.gm: return self.yerine(self.gm, H) if self.gm in H else self.gm
        return o['asil'] if o['asil'] in self.kisiler else next((x for x in (self.doky, self.gm) if x and x not in H), None)

    @staticmethod
    def siradakiler(onaylar, tur):
        """Şu an onay bekleyen adımların yerleri. Son onay öteki onaylar bitince gelir. Karışık: önce ilk kişi, sonra kalanlar aynı anda."""
        bek = [i for i, o in enumerate(onaylar) if not o.get('yapan')]; B = [i for i in bek if not onaylar[i].get('son')] or bek
        return B if tur == 'Aynı anda' or tur == 'Karışık' and bek and bek[0] > 0 else B[:1]

    def onay_adimi(self, onaylar, tur, haz, ben, yukleyen=None):
        """Bu kişinin verebileceği onayın yeri ya da None. Kendi adımı vekâletten önce gelir; hazırlayan hiçbir adımı onaylayamaz."""
        if ben in (haz, yukleyen): return None
        L = [(i, self.sahibi(onaylar[i], haz, yukleyen)) for i in self.siradakiler(onaylar, tur)]
        return next((i for i, a in L if a == ben), next((i for i, a in L if a and self.vekili(a) == ben), None))

    def yayincilar(self, haz, tamlar, yukleyen=None):
        """Yayın adımının sahipleri: dolabın tam yetkilileri; hazırlayan da onlardansa amiri, o yoksa doküman yöneticisi (DOC-K17, K31)."""
        H = self._haz(haz, yukleyen)
        if tamlar and not H & set(tamlar): return list(tamlar)
        y = self.yerine(haz, H); return [y] if y else []
