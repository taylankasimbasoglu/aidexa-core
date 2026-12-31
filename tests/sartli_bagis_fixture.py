"""EXA-137 testleri: gerçek kurallar, bellekteki kayıtlar. PostgreSQL yolu tests/test_sartli_bagis_postgres.py içindedir. Adlar uydurmadır."""
import base64, copy, gzip, json, uuid
from contextlib import contextmanager
from aidexa_people import sartli_bagis as sb

ROL = {'portal-access', 'access-restricted-donation'}
def kimlik(): return str(uuid.uuid4())
def paket(satir): return base64.b64encode(gzip.compress(json.dumps(satir).encode())).decode()


class Bellek(sb.Depo):
    def __init__(self): self.t, self.iz, self.kilitli = {x: {} for x in sb.SIRA}, [], 0
    def kilit(self): self.kilitli += 1
    def liste(self, tablo, **esit): return [dict(r) for r in self.t[tablo].values() if all(r[k] in v if isinstance(v, list) else r[k] == v for k, v in esit.items())]
    def ekle(self, tablo, L, kim):
        for r in L: assert r['id'] not in self.t[tablo]; self.t[tablo][r['id']] = {k: r[k] for k in sb.KOLON[tablo]}
    def degis(self, tablo, L, kim):
        for r in L: assert r['id'] in self.t[tablo]; self.t[tablo][r['id']] = {k: r[k] for k in sb.KOLON[tablo]}
    def sil(self, tablo, idler):
        for i in idler: del self.t[tablo][i]
    def iz_yaz(self, islem, konu, L, kim): self.iz += [(islem, kim, konu, t, json.loads(json.dumps(sb.duz(e))), json.loads(json.dumps(sb.duz(y)))) for t, e, y in L]
    def iz_oku(self, islem, kim): return [(t, sb.turlu(e), sb.turlu(y)) for i, k, _, t, e, y in self.iz if (i, k) == (islem, kim)]
    def sonraki(self, islem, kim, bagislar):
        son = max(n for n, x in enumerate(self.iz) if x[:2] == (islem, kim))
        return [(t, sb.turlu(e), sb.turlu(y)) for _, _, _, t, e, y in self.iz[son + 1:] if any(sb.uuid(r['id' if t == 'bagis' else 'bagis_id']) in bagislar for r in (e, y) if r and t != 'sart')]


class Servis(sb.SartliBagis):
    """Hata olursa bütün işlem geri döner (veritabanındaki gibi)."""
    def __init__(self): super().__init__(None); self.b = Bellek(); self.kim = 'ben'

    @contextmanager
    def depo(self):
        once = copy.deepcopy((self.b.t, self.b.iz))
        try: yield self.b
        except BaseException: self.b.t, self.b.iz = once; raise

    def yap(self, ne, *a, **d): return getattr(self, ne)(self.kim, ROL, None, *a, {'islem': kimlik(), **d})
    def sart(self, ad, aktif=True, i=None, version=None): i = i or kimlik(); self.yap('sart_yaz', i, ad=ad, aktif=aktif, version=version); return i
    def bagis(self, i=None, **d): i = i or kimlik(); return i, self.yap('bagis_yaz', i, **{'version': None, 'tur': 'nakit', 'tarih': '2026-12-01', 'no': 'ÖRN-001', 'bId': 'B-0001', 'bAd': 'Örnek Bağışçı 1', 'adet': None, 'tutar': 10000, **d})['islem']
    def cikis(self, i=None, **d): i = i or kimlik(); return i, self.yap('cikis_yaz', i, **{'version': None, 'tarih': '2026-12-05', 'aId': 'A-0001', 'aAd': 'Örnek Aile 1', 'miktar': 4000, 'makbuz': 'GM-ÖRN-01', **d})['islem']


def ornek():
    s = Servis(); g, k, e = s.sart('Gıda'), s.sart('Kış yardımı'), s.sart('Eğitim')
    n, _ = s.bagis(sart=k); c, _ = s.bagis(sart=g, no='ÖRN-002', tarih='2026-12-02', tur='kart', adet=10, tutar=2500, bId='B-0002', bAd='Örnek Bağışçı 2'); d, _ = s.bagis(sart=e, no='ÖRN-003', tarih='2026-12-03', tutar=1500.5)
    s.cikis(amac=k, bagis=n); s.cikis(amac=g, bagis=c, miktar=10, makbuz='GM-ÖRN-02', aId='A-0002', aAd='Örnek Aile 2', tarih='2026-12-06')
    return s, dict(gida=g, kis=k, egitim=e, nakit=n, kart=c, bos=d)
