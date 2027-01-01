"""EXA-150 (DOC-K07): Tebliğin Doküman Yönetimi'ndeki onaylı dokümana bağlanması (migrations/097).

Doküman kopyalanmaz: teblig_dosya satırı yalnız dokuman_dosya kaydını gösterir. O kayıt değişmez ve silinmez, bu yüzden tebliğ bağlandığı günkü sürümü
gösterir; doküman sonra yenilense de yayımlanan tebliğ aynı kalır. Kurum belgelerini yalnız belge yetkisi olan seçer. Yayındaki talimatlardan kişi,
kendisine ya da hazırlama kapsamındaki personele yönelenleri seçebilir.
"""
from .db import uuid
from .domain import Conflict, Invalid, Missing, shape
from .hassas import Kapali
from .hr_records import kucuk, surum_sirasi
from .okundu import Kadro
from .teblig_okuma import belge_bilgisi

S = 'aidexa_people.'


class TebligKaynak:
    def __init__(self, store, teblig, okuma, dokumanlar): self.store, self.t, self.o, self.d = store, teblig, okuma, dokumanlar

    def _secenekler(self, c, y):
        o = []; N = {str(r['talimat']): r['no'] for r in c.execute('SELECT talimat,no FROM ' + S + 'talimat_no').fetchall()}; K = Kadro(c); alan = None if y.hazirla is None else {str(x) for x in y.hazirla}
        for r in c.execute('SELECT h.id,h.data,d.id AS dosya,d.surum,d.bicim,d.boyut FROM ' + S + 'hr_record h JOIN ' + S + "dokuman_dosya d ON d.id=(h.data->>'dosya')::uuid WHERE h.kind='dtalimat' AND (h.data->>'on')::boolean ORDER BY h.sort,h.id").fetchall():
            if alan is not None:
                H = K.hedef(r['data']['hedef'])
                if y.sub not in H and not any(K.kisi[s] and str(K.kisi[s]) in alan for s in H): continue
            o.append({'id': str(r['dosya']), 'cesit': 'talimat', 'ad': r['data']['ad'], 'no': N.get(str(r['id']), ''), 'surum': r['surum'], 'yer': 'Talimat ve kurallar', 'bicim': r['bicim'], 'boyut': r['boyut']})
        if not self.d.h.gorur(c, y.sub, None, kurum=True): return o
        F = {str(r['id']): r['data']['ad'] for r in c.execute('SELECT id,data FROM ' + S + "hr_record WHERE kind='dklasor' AND (data->>'on')::boolean").fetchall()}; son = {}
        for r in c.execute('SELECT id,hedef,subject,surum,bicim,boyut,bilgi_anahtar_no,bilgi FROM ' + S + "dokuman_dosya WHERE yer='klasor' ORDER BY created_at,id").fetchall():
            if str(r['hedef']) not in F: continue
            ad = self.d._bilgi(r)['dosya']; k = (r['hedef'], kucuk(ad))
            if k not in son or surum_sirasi(r['surum']) >= surum_sirasi(son[k]['surum']): son[k] = {'id': str(r['id']), 'cesit': 'belge', 'ad': ad.rsplit('.', 1)[0], 'no': '', 'surum': r['surum'], 'yer': F[str(r['hedef'])], 'bicim': r['bicim'], 'boyut': r['boyut']}
        return o + sorted(son.values(), key=lambda x: (kucuk(x['yer']), kucuk(x['ad'])))

    def listele(self, actor, yonetici=False):
        """Bağlanabilecek dokümanların güncel sürümleri."""
        with self.store.tx() as c:
            y = self.t._hazirlayan(c, actor, yonetici)
            return {'items': self._secenekler(c, y)}

    def bagla(self, actor, ident, d, yonetici=False):
        """ident: tebliğin göstereceği dosya kaydının kimliği. Tebliğe kaydedilmezse iki gün sonra kendiliğinden silinir."""
        shape(d, ('kaynak',)); ident, k = uuid(ident), str(uuid(d['kaynak']))
        with self.store.tx() as c:
            y = self.t._hazirlayan(c, actor, yonetici); x = next((x for x in self._secenekler(c, y) if x['id'] == k), None)
            if not x: raise Invalid('Doküman bulunamadı ya da yeni sürümü yayımlandı; listeden yeniden seçin')
            if c.execute('INSERT INTO ' + S + "teblig_dosya(id,tur,ad,bicim,boyut,parca,hazir,kaynak,created_by) VALUES(%s,'ek',%s,%s,%s,1,true,%s,%s) ON CONFLICT DO NOTHING RETURNING id", (ident, x['ad'][:120].strip(), x['bicim'], x['boyut'], k, actor)).fetchone() is None: raise Conflict('Bu kayıt zaten mevcut')
            self.store.audit(c, actor, k, 'teblig.dokuman_bagla')
            return belge_bilgisi(c, ident)

    def dosya(self, actor, ident, yonetici=False):
        """Henüz tebliğe kaydedilmemiş bağlantının ön izlemesi; yalnız bağlayan açar."""
        with self.store.tx() as c:
            self.t._hazirlayan(c, actor, yonetici); r = self.o._dosya(c, uuid(ident))
            if not r['kaynak'] or r['created_by'] != actor: raise Missing('Belge bulunamadı')
            c.execute('INSERT INTO ' + S + "dokuman_erisim(dosya,actor,islem) VALUES(%s,%s,'goruntule')", (r['kaynak'], actor))
        return self.o._akis(r)


def kaynak_guncel(c, belge):
    """Onaya giderken ve onaylanırken: bağlanan talimat yürürlükte ve bu sürüm hâlâ en yenisi mi?"""
    r = c.execute('SELECT d.id,d.yer,h.data FROM ' + S + 'teblig_dosya t JOIN ' + S + 'dokuman_dosya d ON d.id=t.kaynak LEFT JOIN ' + S + 'hr_record h ON h.id=d.hedef WHERE t.id=%s', (belge,)).fetchone() if belge else None
    if r and r['yer'] == 'talimat' and not (r['data'] and r['data']['on'] and r['data']['dosya'] == str(r['id'])): raise Invalid('Bağlanan talimatın yeni sürümü yayımlanmış ya da talimat yayından kalkmış. Dokümanı yeniden seçin.')


def kaynak_akis(okuma, r):
    """Bağlanan dokümanın içeriği; tek parçadır."""
    with okuma.store.tx() as c: d = c.execute('SELECT id,anahtar_no,veri FROM ' + S + 'dokuman_dosya WHERE id=%s', (r['kaynak'],)).fetchone()
    if d['anahtar_no'] not in {no for no, _ in okuma.h.kasa.anahtarlar()}: raise Kapali('Dosya açılamadı: şifreleme anahtarı sunucuda eksik')
    return iter([okuma.h.kasa.ac(d['anahtar_no'], d['veri'], 'dokuman_dosya', 'veri:' + str(d['id']), 'kurum')])
