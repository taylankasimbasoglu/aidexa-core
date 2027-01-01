"""EXA-150 (A-43, 01.01.2027): Benim Sayfam › Belgelerim › Onayladıklarım.

Kişinin "Okudum, anladım" dediği her talimat, kurum belgesi ve tebliğ, onayladığı sürümle listelenir. Yeni sürüm çıkınca, belge yayından kalkınca ya da
kişinin görevi değişince satır düşmez. Kişi yalnız kendi onayladığı sürümü açar; her açış dokuman_erisim'e yazılır. Tebliğ /me/notices ucundan açılır.
"""
from .db import uuid
from .domain import Invalid, Missing
from .hassas import Kapali
from .hr_records import kucuk, surum_sirasi
from .okundu import Kadro

S = 'aidexa_people.'
TEB = {'yenilendi': 'yenilendi', 'geri_cekildi': 'kalkti'}


class Onayladiklarim:
    def __init__(self, store, dokumanlar, okuma): self.store, self.dok, self.o = store, dokumanlar, okuma

    def _durum(self, c, K, actor, R):
        """Kurum belgesinin yenisi: aynı klasörde aynı adlı, daha büyük sürümlü dosya (teblig_kaynak ile aynı kural)."""
        T = {r['id']: r['data'] for r in c.execute('SELECT id,data FROM ' + S + "hr_record WHERE kind='dtalimat' AND id=ANY(%s)", ([r['hedef'] for r in R if r['yer'] == 'talimat'],)).fetchall()}
        kl = list({r['hedef'] for r in R if r['yer'] == 'klasor'}); son = {}
        acik = {r['id'] for r in c.execute('SELECT f.id FROM ' + S + 'hr_record f JOIN ' + S + "hr_record k ON k.id=(f.data->>'kat')::uuid WHERE f.kind='dklasor' AND f.id=ANY(%s) AND (f.data->>'on')::boolean AND (k.data->>'on')::boolean", (kl,)).fetchall()}
        for r in c.execute('SELECT id,hedef,subject,surum,bilgi_anahtar_no,bilgi FROM ' + S + "dokuman_dosya WHERE yer='klasor' AND hedef=ANY(%s)", (kl,)).fetchall() if kl else ():
            k = (r['hedef'], kucuk(self.dok._bilgi(r)['dosya'])); son[k] = max(son.get(k, []), surum_sirasi(r['surum']))
        for r in R:
            if r['yer'] == 'talimat':
                d = T.get(r['hedef']); r['ad'] = d['ad'] if d else self.dok._bilgi(r)['dosya'].rsplit('.', 1)[0]
                r['durum'] = 'kalkti' if not d or not d['on'] else 'yenilendi' if d['dosya'] != str(r['id']) else 'yururlukte' if actor in K.hedef(d['hedef']) else 'gorev_disi'
            else:
                ad = self.dok._bilgi(r)['dosya']; r['ad'] = ad.rsplit('.', 1)[0]
                r['durum'] = 'kalkti' if r['hedef'] not in acik else 'yenilendi' if surum_sirasi(r['surum']) < son[(r['hedef'], kucuk(ad))] else 'yururlukte' if actor in K.gruplar(r['kitle']) else 'gorev_disi'

    def listele(self, actor):
        """Yeni onay üstte. Anahtar yoksa talimat ve kurum belgeleri dönmez, tebliğler döner."""
        kapali = ''
        with self.store.tx() as c:
            R = c.execute('SELECT d.id,d.yer,d.hedef,d.subject,d.surum,d.kitle,d.bilgi_anahtar_no,d.bilgi,o.at,n.no FROM ' + S + 'dokuman_onay o JOIN ' + S + 'dokuman_dosya d ON d.id=o.dosya LEFT JOIN ' + S + "talimat_no n ON d.yer='talimat' AND n.talimat=d.hedef WHERE o.subject=%s AND d.yer IN ('talimat','klasor') LIMIT 5000", (actor,)).fetchall()
            try: self._durum(c, Kadro(c), actor, R)
            except Kapali as e: R, kapali = [], str(e)
        L = [{'id': str(r['id']), 'cesit': 'talimat' if r['yer'] == 'talimat' else 'belge', 'ad': r['ad'], 'no': r['no'] or '', 'surum': 'v' + r['surum'], 'onay': r['at'], 'durum': r['durum']} for r in R]
        L += [{'id': t['id'], 'cesit': 'teblig', 'ad': t['konu'], 'no': t['no'], 'surum': t['rev'], 'onay': t['onay'], 'durum': TEB.get(t['yayinDurumu']) or ('tamam' if t['bitti'] else 'imza')} for t in self.o.benim(actor)['items'] if t['onay']]
        return {'kapali': kapali, 'items': sorted(L, key=lambda x: x['onay'], reverse=True)}

    def dosya(self, actor, ident, islem):
        ident = uuid(ident)
        if islem not in ('goruntule', 'indir'): raise Invalid('Geçersiz işlem')
        with self.store.tx() as c:
            r = c.execute('SELECT d.id,d.subject,d.bicim,d.anahtar_no,d.veri,d.bilgi_anahtar_no,d.bilgi FROM ' + S + 'dokuman_dosya d JOIN ' + S + "dokuman_onay o ON o.dosya=d.id AND o.subject=%s WHERE d.id=%s AND d.yer IN ('talimat','klasor') AND d.subject IS NULL", (actor, ident)).fetchone()
            if not r: raise Missing('Belge bulunamadı')
            ad, veri = self.dok._bilgi(r)['dosya'], self.dok.h.kasa.ac(r['anahtar_no'], r['veri'], 'dokuman_dosya', 'veri:' + str(ident), 'kurum')
            c.execute('INSERT INTO ' + S + 'dokuman_erisim(dosya,actor,islem) VALUES(%s,%s,%s)', (ident, actor, islem))
        return ad, r['bicim'], veri
