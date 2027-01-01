"""EXA-150 (A-43): Doküman Yönetimi › Kütüphane. Yayımlanan her tebliğ kendiliğinden, sürüm sürüm burada durur.

Ayrı kopya tutulmaz: kaynak tebliğin kendisidir, onaydan sonra veritabanı değiştirmez ve sildirmez. Bu yüzden elle ekleme ve silme yoktur; geri çekilen
ve eskiyen sürüm açılabilir kalır. Kişi yalnız yetkili olduğu tebliği görür. Her açma, yazdırma ve indirme kaydedilir.
"""
from .domain import Invalid, Missing
from .okundu import Kadro
from .teblig_okuma import durumlar

S = 'aidexa_people.'


class TebligKutuphane:
    def __init__(self, store, teblig, okuma): self.store, self.t, self.o = store, teblig, okuma

    def listele(self, actor, yonetici=False):
        """Numara başına bir satır; sürümler yeniden eskiye."""
        with self.store.tx() as c:
            y = self.t._yetkili(c, actor, yonetici, kutuphane=True); K = Kadro(c); T = c.execute(self.t.SEC + 'WHERE t.yayin_at IS NOT NULL ORDER BY t.no,t.revizyon DESC LIMIT 5000').fetchall()
            M = self.t._muhataplar(c, K, T); T = [t for t in T if self.t._gorunur(y, t, M[t['id']])]; D = durumlar(c, T); ad = self.t.seri_adlari(c); o = {}
            for t in T:
                g = o.setdefault(t['no'], {'no': t['no'], 'konu': t['konu'], 'tur': t['tur'], 'seri': (t['tasarim'] or {}).get('baslik') or ad[t['tur']], 'surumler': []})
                g['surumler'].append({'id': str(t['id']), 'revizyon': t['revizyon'], 'rev': self.t.rev(c, t), 'yayinAt': t['yayin_at'], 'hazirlayanAd': t['hazirlayan_ad'] or 'Personel kaydı yok', 'onaylayanAd': t['onaylayan_ad'] or '', 'degisiklik': t['degisiklik'], 'durum': t['durum'], 'kisi': len(M[t['id']]), 'biten': sum(1 for k in D[t['id']].values() if k['bitti'])})
        return {'items': sorted(o.values(), key=lambda g: g['surumler'][0]['yayinAt'], reverse=True)}

    def _al(self, c, actor, ident, yonetici):
        y = self.t._yetkili(c, actor, yonetici, kutuphane=True); t = self.t._al(c, ident); M = self.t._muhataplar(c, Kadro(c), [t])[t['id']]
        if not t['yayin_at'] or not self.t._gorunur(y, t, M): raise Missing('Belge bulunamadı')
        return y, t

    def _kaydet(self, c, t, actor, islem, dosya=None): c.execute('INSERT INTO ' + S + 'teblig_erisim(teblig,dosya,actor,islem) VALUES(%s,%s,%s,%s)', (t['id'], dosya, actor, islem))

    def ac(self, actor, ident, islem='ac', yonetici=False):
        """Önce kayıt, sonra içerik. Açma kayıtlarını bütün kurumu gören kişi görür."""
        if islem not in ('ac', 'yazdir'): raise Invalid('Geçersiz işlem')
        with self.store.tx() as c:
            y, t = self._al(c, actor, ident, yonetici); self._kaydet(c, t, actor, islem)
            L = c.execute('SELECT e.islem,e.at,btrim(concat(p.first_name,' "' '" ',p.last_name)) AS ad FROM ' + S + 'teblig_erisim e LEFT JOIN ' + S + 'person p ON p.subject=e.actor WHERE e.teblig=%s ORDER BY e.id DESC LIMIT 50', (t['id'],)).fetchall() if y.gorur is None else []
            return {**self.t.belge_gorunumu(c, t), 'id': str(t['id']), 'durum': t['durum'], 'erisim': [dict(r, ad=r['ad'] or 'Portal yöneticisi') for r in L]}

    def dosya(self, actor, ident, dosya, yonetici=False):
        """Ana belge ya da ek; kişiye ait imzalı belge buradan açılmaz."""
        with self.store.tx() as c:
            y, t = self._al(c, actor, ident, yonetici); g = self.t.belge_gorunumu(c, t)
            if str(dosya) not in {e['dosya'] for e in g['ekler']} | ({g['belge']['dosya']} if g['belge'] else set()): raise Missing('Belge bulunamadı')
            r = self.o._dosya(c, dosya); self._kaydet(c, t, actor, 'dosya', r['id'])
        return self.o._akis(r)
