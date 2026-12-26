"""EXA-121: Giriş-Çıkış talebinin ve elle kaydın isteğe bağlı destekleyici belgesi (migrations/073).

Belge hassas.py kasasıyla şifrelenir; ekleyen ve açan kişinin etkin İK görev yetkisi olmalıdır, açılan her belge kayda geçer.
Bir talebe bir belge eklenir; belge değişmez ve silinmez. Talebin kendisi belge olmadan da geçerlidir.
"""
from .db import uuid
from .domain import Conflict, Missing, shape
from .hassas import YETKI_YOK, Forbidden, Kapali, belge_adi, belge_coz

TABLO = {'corrections': 'attendance_correction', 'overtime': 'overtime_request', 'entries': 'attendance_entry'}


class GirisCikisBelge:
    def __init__(self, store, hassas): self.store, self.h = store, hassas

    def ozet(self, actor):
        """Listeye eklenir: talep -> belge adı; belge eklenemiyorsa nedeni."""
        with self.store.tx() as c:
            y = self.h.yetkiler(c, actor, None)
            if not y['gor']: return {'files': {}, 'filesClosed': YETKI_YOK}
            try:
                self.h.kasa.anahtarlar(); L = c.execute('SELECT id,talep,subject,anahtar_no,ad FROM aidexa_people.giris_cikis_belge ORDER BY created_at DESC LIMIT 2000').fetchall(); gor = {s: self.h.yetkiler(c, actor, s)['gor'] for s in {r['subject'] for r in L}}
                return {'files': {str(r['talep']): {'id': str(r['id']), 'name': self._ac(r, 'ad').decode()} for r in L if gor[r['subject']]}, 'filesClosed': '' if y['yaz'] else 'Görev yetkiniz belge eklemeye izin vermiyor'}
            except Kapali as e: return {'files': {}, 'filesClosed': str(e)}

    def _ac(self, r, alan): return self.h.kasa.ac(r['anahtar_no'], r[alan], 'giris_cikis_belge', alan + ':' + str(r['id']), r['subject'])

    def ekle(self, actor, tur, talep, ident, d):
        shape(d, ('ad', 'icerik')); ident, talep = uuid(ident), uuid(talep)
        if tur not in TABLO: raise Missing('Kayıt bulunamadı')
        bicim, veri = belge_coz(d['icerik']); ad = belge_adi(d['ad'], bicim); kisi = 'actor' if tur == 'entries' else 'created_by'
        with self.store.tx() as c:
            r = c.execute(f'SELECT subject,{kisi} AS acan FROM aidexa_people.{TABLO[tur]} WHERE id=%s FOR SHARE', (talep,)).fetchone()
            if not r: raise Missing('Kayıt bulunamadı')
            if r['acan'] != actor: raise Forbidden('Belgeyi yalnız talebi açan kişi ekleyebilir')
            self.h.erisim(c, actor, r['subject'], islem='yaz'); s = lambda alan, v: self.h.sifrele(c, 'giris_cikis_belge', alan + ':' + str(ident), r['subject'], v)
            (no, paket), (no2, adp) = s('veri', veri), s('ad', ad.encode())
            if no != no2: raise Kapali('Hassas bilgiler kapalı: anahtar dosyası işlem sırasında değişti')
            if not c.execute('INSERT INTO aidexa_people.giris_cikis_belge(id,tur,talep,subject,bicim,boyut,anahtar_no,ad,veri,created_by) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING id',
                             (ident, tur, talep, r['subject'], bicim, len(veri), no, adp, paket, actor)).fetchone(): raise Conflict('Bu kayda zaten belge eklenmiş')
            self.store.audit(c, actor, r['subject'], 'attendance.belge:' + tur)
        return {'id': str(ident)}

    def ac(self, actor, ident):
        with self.store.tx() as c:
            r = c.execute('SELECT id,subject,bicim,anahtar_no,ad,veri FROM aidexa_people.giris_cikis_belge WHERE id=%s', (uuid(ident),)).fetchone()
            if not self.h.yetkiler(c, actor, None)['gor']: raise Forbidden(YETKI_YOK)
            if not r: raise Missing('Belge bulunamadı')
            self.h.erisim(c, actor, r['subject']); ad, veri = self._ac(r, 'ad').decode(), self._ac(r, 'veri'); self.h.goruntulendi(c, actor, r['subject'], 'belge:giris_cikis', r['id'])
        return ad, r['bicim'], veri
