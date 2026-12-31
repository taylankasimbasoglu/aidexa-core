"""İş kuyruğu: iş eklenince hemen başlar, dakikada bir bekleyen ve hatalı işler yeniden denenir. Kayıtlar PostgreSQL'dedir; ek hizmet ya da port yoktur (A-267).

Portal yeniden başlarsa yarıda kalan iş ilk kontrolde sürer. Aynı işi iki iş parçacığı alamaz (SKIP LOCKED)."""
import logging
import queue
import threading
import time

from . import kurallar as K
from .aile import degistir, form_oku
from .excel import xlsx
from .rapor import gelen_formlar, toplam_listesi
from .temel import simdi
from .veri import Veri

ARALIK = 60
kayit = logging.getLogger('aidexa.beden_olcu')


class Kuyruk:
    def __init__(self, kapi, rapor_verisi, aralik=ARALIK): self.kapi, self.rapor_verisi, self.aralik, self.sira, self.kilit, self.parca = kapi, rapor_verisi, aralik, queue.SimpleQueue(), threading.Lock(), None

    def baslat(self, ids):
        for i in ids: self.sira.put(i)
        self.uyan()
    def uyan(self):
        with self.kilit:
            if self.parca is None or not self.parca.is_alive(): self.parca = threading.Thread(target=self._dongu, name='beden-olcu-kuyruk', daemon=True); self.parca.start()

    def _dongu(self):
        son = time.monotonic() - self.aralik
        while True:
            kalan = son + self.aralik - time.monotonic()
            try:
                if kalan <= 0: son = time.monotonic(); self.kontrol()
                else: self.calis(self.sira.get(timeout=kalan))
            except queue.Empty: pass
            except Exception as e: kayit.warning('Beden Ölçü kuyruğu bekliyor: %s', type(e).__name__)  # ayrıntı yazılmaz: iletide kişi bilgisi olabilir

    def kontrol(self):
        """Dakikalık kontrol. Çok denenmiş iş, personel yeniden başlatana kadar bekler."""
        with self.kapi.islem() as c:
            v = Veri(c); v.dosya_temizle(); l = [j['id'] for j in v.bekleyenler(K.genel_varsayilan()['deneme']) if not j['tukendi']]
        for i in l: self.calis(i)
        self.temizle()

    def temizle(self):
        """Kapanıştan 6 ay sonra aile bilgilerini siler (KVKK). Her dağıtım ayrı işlemde silinir ve işlem kaydına yazılır."""
        while True:
            with self.kapi.islem() as c:
                i = Veri(c).suresi_dolani_sil()
                if i is None: return
                self.kapi.iz(c, 'sistem', 'beden:%d' % i, 'sure_doldu_sil')

    def calis(self, i):
        with self.kapi.islem() as c: j = Veri(c).is_al(i)
        if not j: return
        try:
            with self.kapi.islem() as c:
                v = Veri(c); sonuc, ad, dosya = getattr(self, '_' + j['tur'])(c, v, j); no = None
                if dosya is not None: no, dosya = self.kapi.sifrele(c, 'beden_is', 'dosya', str(j['id']), dosya)
                v.is_bitti(j['id'], 'Tamamlandı', sonuc, ad, no, dosya)
        except Exception as e:
            kayit.warning('Beden Ölçü işi tamamlanamadı: %s %s', j['tur'], type(e).__name__)
            with self.kapi.islem() as c: Veri(c).is_bitti(j['id'], 'Hata', str(e) if isinstance(e, self.kapi.Kapali) else 'Tamamlanamadı, sonraki kontrolde yeniden denenecek')

    def _formlular(self, v, dag): return [(a, form_oku(self.kapi, a)) for a in reversed(v.aileler(dag)) if a['kisi']]
    def _noktalar(self, v, d): return {n['id']: '%d · %s' % (n['no'], n['tr']) for n in sorted(v.noktalar([d['birim']]), key=lambda n: (n['sira'], n['no']))}

    def _liste(self, c, v, j):
        v.dagitim(j['dagitim']); a = (v.aile_kilitle(j['dagitim'], [j['veri']['aile']]) or [None])[0]
        if a and a['durum'] == 'Form Alındı': degistir(v, a, {'durum': 'Form Dolduruldu'}, 'Beden listesine eklendi', 'sistem')
        return '%d kişi eklendi' % (a['kisi'] if a else 0), None, None
    def _yeniden(self, c, v, j):
        v.dagitim(j['dagitim']); l = [a for a in v.aileler(j['dagitim']) if a['kisi'] and a['durum'] != 'İptal' and (j['veri']['kapsam'] == 'hepsi' or a['durum'] in K.DUR[4:7])]; n = 0
        for a in v.aile_kilitle(j['dagitim'], [a['id'] for a in l]):
            n += len(form_oku(self.kapi, a)['uyeler'])
            if a['durum'] == 'Form Alındı': degistir(v, a, {'durum': 'Form Dolduruldu'}, 'Beden listesine eklendi', 'sistem')
        return '%d form, %d kişi satırı yeniden kuruldu' % (len(l), n), None, None
    def _pdf(self, c, v, j):
        from .hizmet import rapor_adi
        from .pdf import rapor_pdf
        from .temel import z
        r = v.rapor(j['veri']['rapor']); x = self.rapor_verisi(r); return '%d ailelik PDF hazır' % len(x['aileler']), rapor_adi(x['nokta'], r['at'], 'pdf'), rapor_pdf(x['aileler'], x['nokta'], z(r['at']), x['ic'], r['at'].year)
    def _excel(self, c, v, j):
        from .hizmet import rapor_adi
        d = v.dagitim(j['dagitim']); n = j['veri'].get('nokta'); l = [(a, f) for a, f in self._formlular(v, d['id']) if a['durum'] != 'İptal' and n in (None, a['nokta'])]
        bas, sat = gelen_formlar(l, self._noktalar(v, d), d['ic'], simdi().year); return '%d ailelik dosya hazır' % len(l), rapor_adi(j['ilgili'], simdi(), 'xlsx'), xlsx([('Gelen Formlar', bas, sat)])
    def _toplam(self, c, v, j):
        from .hizmet import rapor_adi
        d = v.dagitim(j['dagitim']); bas, sat = toplam_listesi(self._formlular(v, d['id']), self._noktalar(v, d), v.tanim('beden') or K.beden_varsayilan(), j['veri']['cins'], j['veri']['durum'])
        return 'Dosya hazır', rapor_adi(d['ad'], simdi(), 'xlsx', 'BedenToplam'), xlsx([('Beden Toplam Listesi', bas, sat)])
