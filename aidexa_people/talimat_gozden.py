"""EXA-150 (A-43, 01.01.2027): Sürekli talimatların gözden geçirme tarihi (migrations/097).

Sonraki tarih, güncel sürümün yayın günü ile son gözden geçirmeden geç olanına aralık eklenerek bulunur; saklanmaz. Aralık kurum ayarındadır, talimata
özel değiştirilebilir ya da kapatılabilir. "Değişiklik yok" kaydı personelden yeniden onay istemez; yeni sürüm yayımlanınca tarih kendiliğinden yenilenir.
Tebliğde gözden geçirme yoktur: tebliğ tamamlanınca kapanır.
"""
from .bildirim_metni import metin
from .db import uuid
from .domain import Conflict, Invalid, Missing, shape, text, today
from .ik_rapor import IK_LISTE, bildir

S = 'aidexa_people.'
ONCE = 30  # gün
SEC = ("SELECT x.*,(x.bas+make_interval(months=>x.ay))::date AS sonraki FROM (SELECT r.id,r.data->>'ad' AS ad,r.data->>'dosya' AS dosya,a.ay AS ozel,NULLIF(COALESCE(a.ay,(SELECT gozden_ay FROM " + S + "teblig_ayar)),0) AS ay,"
       "GREATEST((r.data->>'yayin')::date,(SELECT max(g.gun) FROM " + S + 'talimat_gozden g WHERE g.talimat=r.id)) AS bas FROM ' + S + 'hr_record r LEFT JOIN ' + S + "talimat_aralik a ON a.talimat=r.id WHERE r.kind='dtalimat' AND (r.data->>'on')::boolean) x")


def durum(c):
    """Doküman Yönetimi listesi: yayındaki talimat -> sonraki tarih, kalan gün, aralık ve son kontroller."""
    t, K = today(), {}
    for r in c.execute('SELECT g.talimat,g.gun,g.aciklama,btrim(concat(p.first_name,' "' '" ',p.last_name)) AS ad FROM ' + S + 'talimat_gozden g LEFT JOIN ' + S + 'person p ON p.subject=g.actor ORDER BY g.id DESC LIMIT 5000').fetchall():
        L = K.setdefault(r['talimat'], [])
        if len(L) < 10: L.append({'gun': r['gun'], 'ad': r['ad'] or 'Personel kaydı yok', 'not': r['aciklama']})
    return {str(r['id']): {'sonraki': r['sonraki'], 'kalan': (r['sonraki'] - t).days if r['sonraki'] else None, 'ozel': r['ozel'], 'kontroller': K.get(r['id'], [])} for r in c.execute(SEC).fetchall()}


class TalimatGozden:
    def __init__(self, store, dokumanlar=None): self.store, self.dok = store, dokumanlar

    def _al(self, c, actor, tid):
        self.dok._kurum(c, actor, True); r = c.execute('SELECT data FROM ' + S + "hr_record WHERE id=%s AND kind='dtalimat' FOR SHARE", (tid,)).fetchone()
        if not r: raise Missing('Talimat bulunamadı')
        if not r['data']['on']: raise Conflict('Talimat yayından kaldırılmış; önce yayına alın')
        return r['data']

    def tamam(self, actor, tid, d):
        """dosya: gözden geçirilen sürüm. Bu arada yeni sürüm yayımlandıysa kayıt yapılmaz."""
        shape(d, ('dosya', 'not')); tid, dosya, n = uuid(tid), uuid(d['dosya']), text(d['not'], 300, False)
        with self.store.tx() as c:
            t = self._al(c, actor, tid)
            if t['dosya'] != str(dosya): raise Conflict('Talimatın yeni sürümü yayımlanmış. Güncel bilgiyi yeniden alın.')
            if not c.execute('INSERT INTO ' + S + 'talimat_gozden(talimat,dosya,actor,aciklama,gun) VALUES(%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING id', (tid, dosya, actor, n, today())).fetchone(): raise Conflict('Bu talimat bugün zaten gözden geçirildi')
            self.store.audit(c, actor, str(tid), 'talimat.gozden'); self.dok._gunluk(c, actor, f"Talimat gözden geçirildi, değişiklik yok: {t['ad']} v{t['surum']}")
            return durum(c)[str(tid)]

    def aralik(self, actor, tid, d):
        """ay: null kurum ayarı, 0 gözden geçirilmesin."""
        shape(d, ('ay',)); tid, ay = uuid(tid), d['ay']
        if ay is not None and (type(ay) is not int or not 0 <= ay <= 120): raise Invalid('Aralık 1 ile 120 ay arasında olmalı')
        with self.store.tx() as c:
            t = self._al(c, actor, tid)
            c.execute('INSERT INTO ' + S + 'talimat_aralik(talimat,ay,updated_by) VALUES(%s,%s,%s) ON CONFLICT(talimat) DO UPDATE SET ay=EXCLUDED.ay,updated_by=EXCLUDED.updated_by,updated_at=clock_timestamp()', (tid, ay, actor))
            self.store.audit(c, actor, str(tid), 'talimat.aralik'); self.dok._gunluk(c, actor, f"Gözden geçirme aralığı: {t['ad']} · " + ('kurum ayarı' if ay is None else f'{ay} ayda bir' if ay else 'kapalı'))
            return durum(c)[str(tid)]

    def zamanla(self):
        """Günlük: 30 gün kala ve günü gelince, güncel sürümü yayımlayana ve İK'ya birer bildirim."""
        t, n = today(), 0
        with self.store.tx() as c:
            L = [r for r in c.execute(SEC + ' ORDER BY sonraki,id').fetchall() if r['sonraki'] and (r['sonraki'] - t).days <= ONCE]
            if not L: return {'reviewDue': 0}
            ik = {r['subject'] for r in c.execute(IK_LISTE, (t, t, t)).fetchall()}
            for r in L:
                gecti = r['sonraki'] <= t
                if not gecti and (r['sonraki'] - r['bas']).days <= ONCE + 1: continue  # aralık bir ay: yalnız günü gelince
                y = c.execute('SELECT created_by FROM ' + S + 'dokuman_dosya WHERE id=%s', (r['dosya'],)).fetchone()
                n += bildir(c, ik | ({y['created_by']} if y else set()), 'talimat:%s:goz:%s:%d' % (r['id'], r['sonraki'], 0 if gecti else ONCE), metin(c, 'instruction_review', talimat=r['ad'], tarih=r['sonraki'].strftime('%d.%m.%Y')), t)
        return {'reviewDue': n}
