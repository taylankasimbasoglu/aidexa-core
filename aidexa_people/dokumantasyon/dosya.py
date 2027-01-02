"""EXA-16: dosya yükleme ve açma. Tebliğ'deki yol: tarayıcı dosyayı parçalara böler, her parça şifreli yazılır; Nginx sınırı değişmez (DOC-K28).

Son parçadan sonra bütün dosya virüs taramasından geçer; geçmeyen dosya saklanmaz. Yüklenen dosyayı yalnız yükleyen kişi bir dokümana bağlayabilir.
"""
import base64
import binascii

from ..db import uuid
from ..domain import Conflict, Invalid, Missing, shape
from ..hassas import Kapali
from . import kurallar as K, tarama
from .veri import Depo, S

PARCA = 700 * 1024  # base64 ile 1 MB'lık istek sınırına sığar
TABLO = 'dokumantasyon_dosya'
YARIM = 20
YUKLEME = 8216017


class Dosyalar:
    def __init__(self, store, hassas): self.store, self.h = store, hassas

    def baslat(self, sub, d, sinir_mb):
        shape(d, ('id', 'ad', 'boyut')); ident, ad, n = uuid(d['id']), d['ad'], d['boyut']
        if not isinstance(ad, str) or any(ord(c) < 32 or 127 <= ord(c) < 160 or 0xD800 <= ord(c) < 0xE000 or c in '/\\' for c in ad) or '.' not in ad: raise Invalid('Dosya adı geçersiz')
        kok, uz = ad.rsplit('.', 1); kok, uz = kok.strip()[:150] or 'dosya', uz.lower()
        if uz not in K.UZANTI: raise Invalid('Bu dosya türü eklenemez.')
        if type(n) is not int or n < 1: raise Invalid('Dosya boş')
        if n > sinir_mb * 1048576: raise Invalid(f'Dosya {sinir_mb} MB sınırını aşıyor.')
        if not tarama.adres(): raise Kapali(tarama.YOK)
        parca = -(-n // PARCA)
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s,hashtext(%s))', (YUKLEME, sub))  # aynı anda gelen başlatmalar sınırı aşmasın
            # Bir günden eski, hiçbir dokümana bağlanmamış yüklemeler azar azar bırakılır; büyük dosyada tek seferde silmek süre sınırını aşar. ARRAY: IN ile planlayıcı alt sorguyu satır başına yineleyip sınırı aşabiliyor
            c.execute('DELETE FROM ' + S + "dosya WHERE id=ANY(ARRAY(SELECT d.id FROM " + S + "dosya d WHERE d.at<clock_timestamp()-interval '1 day' AND NOT EXISTS(SELECT 1 FROM " + S + 'surum s WHERE s.dosya=d.id) ORDER BY d.at LIMIT 3 FOR UPDATE SKIP LOCKED))')
            if c.execute('SELECT count(*) AS n FROM ' + S + "dosya d WHERE d.kisi=%s AND d.id<>%s AND d.at>=clock_timestamp()-interval '1 day' AND NOT EXISTS(SELECT 1 FROM " + S + 'surum s WHERE s.dosya=d.id)', (sub, ident)).fetchone()['n'] >= YARIM: raise Conflict('Yarım kalan çok sayıda yüklemeniz var. Yarın yeniden deneyin.')
            if not c.execute('INSERT INTO ' + S + 'dosya(id,ad,uzanti,boyut,parca,kisi) VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT(id) DO NOTHING RETURNING id', (ident, kok, uz, n, parca, sub)).fetchone():
                r = c.execute('SELECT kisi,boyut FROM ' + S + 'dosya WHERE id=%s', (ident,)).fetchone()
                if r['kisi'] != sub or r['boyut'] != n: raise Conflict('Bu yükleme zaten başlatıldı')
        return {'parca': parca, 'parcaBoyu': PARCA}

    def parca(self, sub, ident, sira, d):
        """Bir parçayı yazar. Yanıtı kaybolan parça yeniden gönderilebilir; son parça yeniden gelirse yalnız tarama yinelenir."""
        shape(d, ('icerik',)); ident = uuid(ident)
        if not isinstance(d['icerik'], str) or len(d['icerik']) > PARCA * 4 // 3 + 4: raise Invalid('Dosya parçası geçersiz')
        try: b = base64.b64decode(d['icerik'], validate=True)
        except (binascii.Error, ValueError): raise Invalid('Dosya okunamadı') from None
        with self.store.tx() as c:
            r = c.execute('SELECT id,ad,uzanti,boyut,parca,durum FROM ' + S + 'dosya WHERE id=%s AND kisi=%s FOR UPDATE', (ident, sub)).fetchone()
            if not r: raise Missing('Yükleme bulunamadı')
            if r['durum'] == 'temiz': return {'hazir': True}
            n = c.execute('SELECT count(*) AS n FROM ' + S + 'dosya_parca WHERE dosya=%s', (ident,)).fetchone()['n']
            if sira >= n:
                if sira != n or sira >= r['parca'] or len(b) != (PARCA if sira < r['parca'] - 1 else r['boyut'] - PARCA * (r['parca'] - 1)): raise Invalid('Dosya parçası eksik ya da sırası yanlış')
                if sira == 0 and not K.icerik_uyar(r['uzanti'], b): raise Invalid('Dosyanın içeriği uzantısıyla uyuşmuyor ya da dosya bozuk.')
                no, paket = self.h.sifrele(c, TABLO, f'veri:{ident}:{sira}', 'kurum', b)
                c.execute('INSERT INTO ' + S + 'dosya_parca(dosya,sira,anahtar_no,veri) VALUES(%s,%s,%s,%s)', (ident, sira, no, paket)); n += 1
            if n < r['parca'] or sira < r['parca'] - 1: return {'hazir': False}
        virus = tarama.tara(self._oku(r))  # işlem dışında: büyük dosyada saniyeler sürer, kayıt kilidi tutulmaz
        with self.store.tx() as c:
            if not virus: c.execute('UPDATE ' + S + "dosya SET durum='temiz',tarama_at=clock_timestamp() WHERE id=%s", (ident,)); return {'hazir': True}
            c.execute('DELETE FROM ' + S + "dosya WHERE id=%s AND durum='yukleniyor'", (ident,)); v = Depo(c); k = v.kurum(); ad = k.kisiler[sub]['ad'] if sub in k.kisiler else 'Portal yöneticisi'
            v.hareket('dosya', ident, f"Virüs bulundu, dosya kabul edilmedi: {r['ad']}.{r['uzanti']} ({virus})", ad, sub)
            if k.doky: v.bildir(k.doky, f'virus:{ident}', f"{r['ad']}.{r['uzanti']}", f'{ad} adlı kişinin yüklediği dosyada virüs bulundu, kabul edilmedi', 'genel', True)
        raise Invalid('Dosyada virüs bulundu, kabul edilmedi. Doküman yöneticisine bildirildi.')

    def _oku(self, r):
        for i in range(r['parca']):
            with self.store.tx() as c: p = c.execute('SELECT anahtar_no,veri FROM ' + S + 'dosya_parca WHERE dosya=%s AND sira=%s', (r['id'], i)).fetchone()
            if not p: raise Kapali('Dosya eksik')
            yield self.h.kasa.ac(p['anahtar_no'], p['veri'], TABLO, f"veri:{r['id']}:{i}", 'kurum')

    def akis(self, r, ad):
        """(ad, MIME, boyut, parça üreteci). Anahtar eksikse yanıt başlamadan hata döner; büyük dosya belleğe bütünüyle alınmaz."""
        with self.store.tx() as c: nolar = {x['anahtar_no'] for x in c.execute('SELECT DISTINCT anahtar_no FROM ' + S + 'dosya_parca WHERE dosya=%s', (r['id'],)).fetchall()}
        if not nolar <= {no for no, _ in self.h.kasa.anahtarlar()}: raise Kapali('Dosya açılamadı: şifreleme anahtarı sunucuda eksik')
        return f"{ad}.{r['uzanti']}", K.UZANTI[r['uzanti']][1], r['boyut'], self._oku(r)
