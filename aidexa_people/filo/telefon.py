"""EXA-144: Telefondan görev formu. Personel bir kez ad, soyad, birim ve lokasyon yazar; filo sorumlusu İnsan Kaynakları kaydıyla eşleştirip onaylar (kullanıcı kararı, 31.12.2026).

Telefonu tanıtan anahtar rastgeledir, yalnız telefonun çerezinde durur; veritabanında özeti saklanır. Onaylı telefon yalnız görev başlatır, bitirir, yakıt fişi girer, araç arızası ve fotoğraflı kaza veya hasar bildirir:
başka kayıt görmez, başka işlem yapamaz. Sürüş yetkisi ve çalışan kaydı her istekte yeniden denetlenir (Filo.islem).
"""
import hashlib, re, secrets

from ..domain import Conflict, Forbidden, Invalid, shape, text
from . import kurallar as K
from .hizmet import KILIT
from .veri import ADLI, S, ayar, hepsi, surucu, tek, yakit_araclari, zt

CEREZ = '__Host-aidexa-telefon'
OMUR = 400 * 86400  # tarayıcıların kabul ettiği en uzun süre; her açılışta yenilenir
BEKLEYEN = 50  # aynı anda onay bekleyen en çok kayıt: adresi bilen biri listeyi dolduramasın
ISLEM = ('gorevBasla', 'gorevBitir', 'hasarYaz', 'yakit', 'arizaBildir')
BAG = re.compile(r'(?:(?:GRV|HSR|SRV)-[0-9]{4,}|YKT-[0-9]+)')  # telefondan yalnız kendi görevine, hasar ve arıza bildirimine ve yakıt fişine dosya eklenir
YOK = {'durum': 'yok'}


def ozet(anahtar): return hashlib.sha256(anahtar.encode()).hexdigest() if isinstance(anahtar, str) and re.fullmatch(r'[A-Za-z0-9_-]{43}', anahtar) else None


def cihaz(ua):
    ua = ua or ''
    return next((ad for iz, ad in (('iPhone', 'iPhone'), ('iPad', 'iPad'), ('Android', 'Android telefon'), ('Windows', 'Bilgisayar'), ('Macintosh', 'Bilgisayar')) if iz in ua), 'Tarayıcı')


class Telefon:
    def __init__(self, filo): self.filo, self.store = filo, filo.store

    def _kayit(self, c, anahtar, kilit=''):
        o = ozet(anahtar); return tek(c, f'SELECT * FROM {S}filo_telefon WHERE anahtar=%s {kilit}', o) if o else None

    def oku(self, anahtar):
        with self.store.tx() as c:
            t = self._kayit(c, anahtar)
            if not t or t['durum'] == 'Kapalı': return YOK
            if t['durum'] == 'Bekliyor': return {'durum': 'bekliyor', 'ad': t['ad'] + ' ' + t['soyad']}
            if not surucu(c, t['kisi']): return {'durum': 'yetkisiz', 'ad': t['ad'] + ' ' + t['soyad']}
            c.execute(f'UPDATE {S}filo_telefon SET son=clock_timestamp() WHERE id=%s', (t['id'],)); kisi = t['kisi']
            g = tek(c, f'SELECT g.*,a.plaka FROM {S}filo_gorev g JOIN {S}filo_arac a ON a.id=g.arac WHERE g.kisi=%s AND g.bit IS NULL AND NOT g.iptal', kisi); z = tek(c, f'SELECT arac FROM {S}filo_zimmet WHERE kisi=%s AND iade IS NULL ORDER BY id DESC LIMIT 1', kisi); bas = zt(g['bas']) if g else None
            return {'durum': 'onayli', 'ad': tek(c, f'SELECT {ADLI} AS ad FROM {S}person p WHERE p.subject=%s', kisi)['ad'], 'simdi': '%s %s' % zt(K.simdi()), 'zimmet': z['arac'] if z else None,
                    'cinsler': [r['ad'] for r in hepsi(c, f"SELECT ad FROM {S}filo_tanim WHERE liste='cins' AND aktif ORDER BY id")],
                    'arizalar': [r['ad'] for r in hepsi(c, f"SELECT ad FROM {S}filo_tanim WHERE liste='neden' AND aktif ORDER BY id") if r['ad'] not in K.ARIZA_DEGIL],
                    'yakitAraclar': [dict(id=a['id'], plaka=a['plaka'], ad=a['ad'], yakit=a['yakit']) for a in hepsi(c, f'SELECT id,plaka,ad,yakit FROM {S}filo_arac WHERE aktif AND id=ANY(%s) ORDER BY plaka', yakit_araclari(c, kisi))],
                    'fotograf': not self.filo.dosya.kapali(), 'hasarlar': [r['ad'] for r in hepsi(c, f"SELECT ad FROM {S}filo_tanim WHERE liste='hasar' AND aktif ORDER BY id")], 'tutanaklar': list(K.TUTANAK),
                    'gorev': dict(id=g['id'], v=g['arac'], plaka=g['plaka'], bt=bas[0], bs=bas[1], km=g['bkm'], amac=g['amac']) if g else None,
                    'araclar': [dict(id=a['id'], plaka=a['plaka'], ad=a['ad'], km=a['km']) for a in hepsi(c, f"""SELECT a.id,a.plaka,a.ad,a.km FROM {S}filo_arac a WHERE a.aktif AND NOT EXISTS(SELECT 1 FROM {S}filo_gorev g WHERE g.arac=a.id AND g.bit IS NULL AND NOT g.iptal)
                        AND NOT EXISTS(SELECT 1 FROM {S}filo_servis s WHERE s.arac=a.id AND s.durum='Serviste') ORDER BY a.plaka""")],
                    'isler': [r['ad'] for r in hepsi(c, f"SELECT ad FROM {S}filo_tanim WHERE liste='gorev' AND aktif ORDER BY id")]}

    def kaydol(self, anahtar, ua, d):
        """Yeni kayıt ya da bekleyen kaydın düzeltilmesi. (anahtar, yanıt)"""
        shape(d, ('ad', 'soyad', 'birim', 'lokasyon')); v = [' '.join(text(d[k], n).split()) for k, n in (('ad', 80), ('soyad', 80), ('birim', 120), ('lokasyon', 120))]
        if not all(v): raise Invalid('Ad, soyad, birim ve lokasyon boş bırakılamaz')
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)', (KILIT,)); t = self._kayit(c, anahtar, 'FOR UPDATE')
            if t and t['durum'] == 'Onaylı': raise Conflict('Bu telefon zaten kayıtlı')
            if t and t['durum'] == 'Bekliyor': c.execute(f'UPDATE {S}filo_telefon SET ad=%s,soyad=%s,birim=%s,lokasyon=%s,version=version+1,updated_at=clock_timestamp() WHERE id=%s', (*v, t['id'])); return anahtar, {'durum': 'bekliyor', 'ad': v[0] + ' ' + v[1]}
            if tek(c, f"SELECT count(*) AS n FROM {S}filo_telefon WHERE durum='Bekliyor'")['n'] >= BEKLEYEN: raise Conflict('Onay bekleyen çok sayıda kayıt var. Filo sorumlusuna haber verin, sonra yeniden deneyin')
            yeni = secrets.token_urlsafe(32); i = tek(c, f'INSERT INTO {S}filo_telefon(anahtar,ad,soyad,birim,lokasyon,cihaz) VALUES(%s,%s,%s,%s,%s,%s) RETURNING id', ozet(yeni), *v, cihaz(ua))['id']
            self.filo._bildir(c, ayar(c)['sorumlular'], 'tel%d' % i, f'{v[0]} {v[1]} telefonunu araç görev formu için kaydetti. Onayınız bekleniyor.', '/filo#telefonlar')
            return yeni, {'durum': 'bekliyor', 'ad': v[0] + ' ' + v[1]}

    def islem(self, anahtar, d):
        if not isinstance(d, dict) or d.get('islem') not in ISLEM: raise Invalid('Geçersiz işlem')
        y = self.filo.islem(self._kisi(anahtar), frozenset(), None, d); return {'ileti': y['ileti'], 'dosya': y['dosya']}

    def dosya(self, anahtar, d):
        shape(d, ('id', 'v', 'bag', 'tur', 'ad', 'icerik'))
        if not isinstance(d['bag'], str) or not BAG.fullmatch(d['bag']) or d['tur'] not in ('Görev fotoğrafı', 'Hasar fotoğrafı', 'Yakıt fişi', 'Servis fotoğrafı'): raise Invalid('Geçersiz dosya yeri')
        return self.filo.dosya_ekle(self._kisi(anahtar), frozenset(), None, d['id'], {k: v for k, v in d.items() if k != 'id'})

    def _kisi(self, anahtar):
        with self.store.tx() as c: t = self._kayit(c, anahtar)
        if not t or t['durum'] != 'Onaylı': raise Forbidden('Bu telefon onaylı değil. Sayfayı yenileyin')
        return t['kisi']
