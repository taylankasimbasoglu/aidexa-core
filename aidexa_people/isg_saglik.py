"""EXA-121: İSG ekranının sağlık gözetimi (muayene kaydı, rapor ve test talebi) ve İSG süre uyarıları (migrations/073).

Kayıt sağlık bilgisidir: hassas.py kasasıyla şifrelenir, sağlık yetkisi olan görev yetkisi (İSG ya da İK) ister, her listeleme kayda geçer.
Teşhis, ölçüm değeri ve rapor içeriği tutulmaz. Silme satırı kaldırmaz, işaretler. Bildirim metninde muayene türü ve sonuç yazmaz.
"""
import json
from datetime import timedelta
from .bildirim_metni import metin
from .db import uuid
from .domain import Conflict, Invalid, Missing, day, shape, subject, text, today, version
from .hassas import SAGLIK_YOK, Forbidden, Kapali
from .hr_records import Sec
from .ik_rapor import bildir

SONUC, OZEL = Sec('Uygun', 'Şartlı uygun', 'Uygun değil', 'Rapor bekleniyor'), Sec('yok', 'gebe', 'k18')
DURUM = Sec('Bekliyor', 'Teslim alındı', 'İptal')
DEGISTI = 'Kayıt başka bir oturumda değişti; güncel kaydı yeniden alın'


def muayene(d):
    shape(d, ('tip', 'taken', 'renew', 'sonuc', 'ozel')); a = day(d['taken']); b = None if d['renew'] is None else day(d['renew'])
    if a > today(): raise Invalid('Muayene tarihi bugünden sonra olamaz')
    if a.year < 1990: raise Invalid('Geçersiz tarih')
    if b and b <= a: raise Invalid('Geçerlilik bitişi muayene tarihinden sonra olmalı')
    return {'tip': str(uuid(d['tip'])), 'taken': a.isoformat(), 'renew': b and b.isoformat(), 'sonuc': SONUC(d['sonuc']), 'ozel': OZEL(d['ozel'])}


def talep(d, eski):
    shape(d, ('tsid', 'son', 'durum', 'not')); son = day(d['son'])
    if not eski and d['durum'] != 'Bekliyor': raise Invalid('Yeni talep bekliyor durumunda açılır')
    if eski and eski['durum'] != 'Bekliyor': raise Conflict('Sonuçlanan talep değişmez')
    if (not eski or eski['son'] != son.isoformat()) and not today() <= son <= today() + timedelta(days=365): raise Invalid('Son tarih bugün ile bir yıl sonrası arasında olmalı')
    return {'tsid': str(uuid(d['tsid'])), 'son': son.isoformat(), 'durum': DURUM(d['durum']), 'not': text(d['not'], 120, False), 'ist': eski['ist'] if eski else today().isoformat(), 'hat': eski['hat'] if eski else None}


class IsgSaglik:
    def __init__(self, store, hassas): self.store, self.h = store, hassas

    def _ac(self, r): return json.loads(self.h.kasa.ac(r['anahtar_no'], r['veri'], 'isg_saglik', r['tur'] + ':' + str(r['id']), r['subject']))

    def _paket(self, c, tur, ident, sub, veri): return self.h.sifrele(c, 'isg_saglik', tur + ':' + str(ident), sub, json.dumps(veri, ensure_ascii=False).encode())

    def _tanim(self, c, kind, ident, eski, mesaj):
        r = c.execute('SELECT data FROM aidexa_people.hr_record WHERE id=%s AND kind=%s', (ident, kind)).fetchone()
        if not r or not r['data']['aktif'] and str(ident) != eski: raise Invalid(mesaj)
        return r['data']

    def _log(self, c, actor, sub, ozet):
        p = c.execute("SELECT concat_ws(' ',first_name,last_name) AS ad FROM aidexa_people.person WHERE subject=%s", (sub,)).fetchone()
        c.execute("INSERT INTO aidexa_people.hr_record_log(area,actor,topic,summary) VALUES('isg',%s,'sag',%s)", (actor, (ozet + ': ' + p['ad'])[:300]))

    def listele(self, actor):
        with self.store.tx() as c:
            y = self.h.yetkiler(c, actor, None); out = {'items': [], 'kapali': '', 'yaz': y['saglik_yaz'], 'sil': y['saglik_sil']}
            if not self.h.gorur(c, actor, None, 'saglik'): return dict(out, kapali=SAGLIK_YOK)
            R = c.execute('SELECT id,subject,tur,version,anahtar_no,veri FROM aidexa_people.isg_saglik WHERE silindi_at IS NULL ORDER BY created_at,id LIMIT 10000').fetchall()
            gor = {s: self.h.gorur(c, actor, s, 'saglik') for s in {r['subject'] for r in R}}
            try:
                self.h.kasa.anahtarlar()
                for r in R:
                    if gor[r['subject']]: out['items'].append({'id': str(r['id']), 'subject': r['subject'], 'tur': r['tur'], 'version': r['version'], 'data': self._ac(r)})
            except Kapali as e: return dict(out, items=[], kapali=str(e))
            for s in sorted({x['subject'] for x in out['items']}): self.h.goruntulendi(c, actor, s, 'isg_saglik')
        return out

    def yaz(self, actor, ident, d):
        """version None: yeni kayıt. Kişi ve kayıt türü sonradan değişmez."""
        shape(d, ('version', 'subject', 'tur', 'data')); ident, sub, tur = uuid(ident), subject(d['subject']), Sec('muayene', 'talep')(d['tur'])
        with self.store.tx() as c:
            self.h.erisim(c, actor, sub, True, 'yaz'); self.h._kisi(c, sub)
            r = c.execute('SELECT id,subject,tur,version,anahtar_no,veri,silindi_at FROM aidexa_people.isg_saglik WHERE id=%s FOR UPDATE', (ident,)).fetchone()
            if (d['version'] is None) != (r is None): raise Conflict(DEGISTI)
            if r and (r['version'] != version(d['version']) or r['subject'] != sub or r['tur'] != tur or r['silindi_at']): raise Conflict(DEGISTI)
            eski = self._ac(r) if r else None
            diger = [self._ac(x) for x in c.execute('SELECT id,subject,tur,anahtar_no,veri FROM aidexa_people.isg_saglik WHERE subject=%s AND tur=%s AND silindi_at IS NULL AND id<>%s', (sub, tur, ident)).fetchall()]
            if tur == 'muayene':
                v = muayene(d['data']); t = self._tanim(c, 'mturu', v['tip'], eski and eski['tip'], 'Muayene türü seçin')
                if (t['kay'] == 'tek') != (v['renew'] is None): raise Invalid('Geçerlilik bitişi gerekli' if v['renew'] is None else 'Tek seferlik muayenede geçerlilik bitişi yazılmaz')
                if any(x['tip'] == v['tip'] and x['taken'] == v['taken'] for x in diger): raise Conflict('Aynı kişi, tür ve tarih için kayıt zaten var')
            else:
                v = talep(d['data'], eski); self._tanim(c, 'testset', v['tsid'], eski and eski['tsid'], 'Etkin bir test seti seçin')
                if v['durum'] == 'Bekliyor' and any(x['tsid'] == v['tsid'] and x['durum'] == 'Bekliyor' for x in diger): raise Conflict('Bu personel için aynı test seti zaten bekliyor')
            no, paket = self._paket(c, tur, ident, sub, v); n = r['version'] + 1 if r else 1
            if r: c.execute('UPDATE aidexa_people.isg_saglik SET anahtar_no=%s,veri=%s,version=%s,updated_by=%s,updated_at=clock_timestamp() WHERE id=%s', (no, paket, n, actor, ident))
            else: c.execute('INSERT INTO aidexa_people.isg_saglik(id,subject,tur,anahtar_no,veri,created_by,updated_by) VALUES(%s,%s,%s,%s,%s,%s,%s)', (ident, sub, tur, no, paket, actor, actor))
            self.store.audit(c, actor, sub, 'isg_saglik.' + tur + ('.degisti' if r else '.eklendi')); gitti = 0
            if tur == 'muayene': self._log(c, actor, sub, 'Muayene kaydı ' + ('güncellendi' if r else 'eklendi'))
            else:
                self._log(c, actor, sub, 'Rapor/test talebi ' + ({'Bekliyor': 'güncellendi', 'Teslim alındı': 'teslim alındı', 'İptal': 'iptal edildi'}[v['durum']] if r else 'açıldı'))
                if v['durum'] != 'Teslim alındı' and (not eski or any(eski[k] != v[k] for k in ('tsid', 'son', 'durum'))): gitti = self._bildir(c, sub, ident, v, f'v{n}', 'iptal edildi' if v['durum'] == 'İptal' else 'güncellendi' if r else 'açıldı')
        return {'id': str(ident), 'version': n, 'sent': gitti}

    @staticmethod
    def _bildir(c, sub, ident, v, ek, durum): return bildir(c, {sub}, f'isg-talep:{ident}:{ek}', metin(c, 'isg_request', durum=durum, tarih=day(v['son']).strftime('%d.%m.%Y')), today())

    def sil(self, actor, ident, d):
        shape(d, ('version',)); ident = uuid(ident)
        with self.store.tx() as c:
            r = c.execute("SELECT subject,version FROM aidexa_people.isg_saglik WHERE id=%s AND tur='muayene' AND silindi_at IS NULL FOR UPDATE", (ident,)).fetchone()
            if not self.h.yetkiler(c, actor, None)['saglik']: raise Forbidden(SAGLIK_YOK)
            if not r: raise Missing('Kayıt bulunamadı')
            self.h.erisim(c, actor, r['subject'], True, 'sil')
            if r['version'] != version(d['version']): raise Conflict(DEGISTI)
            c.execute('UPDATE aidexa_people.isg_saglik SET silindi_at=clock_timestamp(),version=version+1,updated_by=%s,updated_at=clock_timestamp() WHERE id=%s', (actor, ident))
            self.store.audit(c, actor, r['subject'], 'isg_saglik.muayene.silindi'); self._log(c, actor, r['subject'], 'Muayene kaydı silindi')
        return {'silindi': True}

    def hatirlat(self, actor, ident, d):
        """Bekleyen rapor/test talebi: kişiye günde en çok bir hatırlatma."""
        shape(d, ()); ident = uuid(ident)
        with self.store.tx() as c:
            r = c.execute("SELECT id,subject,tur,anahtar_no,veri FROM aidexa_people.isg_saglik WHERE id=%s AND tur='talep' AND silindi_at IS NULL FOR UPDATE", (ident,)).fetchone()
            if not self.h.yetkiler(c, actor, None)['saglik']: raise Forbidden(SAGLIK_YOK)
            if not r: raise Missing('Kayıt bulunamadı')
            self.h.erisim(c, actor, r['subject'], True, 'yaz'); v = self._ac(r)
            if v['durum'] != 'Bekliyor': raise Conflict('Bu talep sonuçlanmış')
            n = self._bildir(c, r['subject'], ident, v, 'hat:' + today().isoformat(), 'bekliyor')
            if n: self._log(c, actor, r['subject'], 'Rapor/test talebi hatırlatıldı')
        return {'sent': n}

    def benim(self, actor):
        """Kişinin kendi rapor ve test talepleri (Benim Sayfam). Kendi kaydıdır; görüntüleme kaydı yazılmaz."""
        with self.store.tx() as c:
            R = c.execute("SELECT id,subject,tur,anahtar_no,veri FROM aidexa_people.isg_saglik WHERE subject=%s AND tur='talep' AND silindi_at IS NULL ORDER BY created_at DESC LIMIT 200", (actor,)).fetchall()
            S = {str(r['id']): r['data'] for r in c.execute("SELECT id,data FROM aidexa_people.hr_record WHERE kind='testset'").fetchall()} if R else {}
            try: L = [dict(self._ac(r), id=str(r['id'])) for r in R]
            except Kapali as e: return {'items': [], 'kapali': str(e)}
        return {'kapali': '', 'items': [{'id': x['id'], 'set': S.get(x['tsid'], {}).get('ad', ''), 'tests': S.get(x['tsid'], {}).get('testler', []), 'requested': x['ist'], 'due': x['son'], 'status': x['durum'], 'note': x['not']} for x in L]}

    def yenilemeler(self, c):
        """Süre uyarısı için: kişi ve geçerlilik bitişi; aynı türün yalnız en yeni kaydı. Zamanlayıcı okur, kimseye tür ve sonuç dönmez."""
        son = {}
        for r in c.execute("SELECT id,subject,tur,anahtar_no,veri FROM aidexa_people.isg_saglik WHERE tur='muayene' AND silindi_at IS NULL LIMIT 10000").fetchall():
            v = self._ac(r); k = (r['subject'], v['tip'])
            if k not in son or son[k][0] < v['taken']: son[k] = (v['taken'], v['renew'], r['id'])
        return [(s, i, day(b)) for (s, _), (_, b, i) in son.items() if b]
