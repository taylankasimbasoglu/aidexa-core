"""EXA-121 · Giriş-Çıkış için sentetik sunucu.

Gövdeler sunucunun gerçek doğrulayıcısından geçer; gün birleştirme, düzeltme ve fazla süre hesabı da sunucunun kendi
işlevleridir (attendance.merged, corrected, extra). Saat sabittir: 16 Aralık 2026 Çarşamba 14:20. Kişiler uydurmadır.
"""
from datetime import date, datetime, time, timedelta

import ik_gercek_fixture as gf
from ik_ise_fixture import AN, IseApi

from aidexa_people import attendance as at, hassas
from aidexa_people.calendar_service import fixed

SIMDI = datetime(2026, 12, 16, 14, 20, tzinfo=at.TZ)
SAAT = "Date.prototype.toLocaleTimeString = () => '14:20';"


class GirisCikisApi(IseApi):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.simdi = SIMDI
        self.gunler, self.elle, self.duzeltme, self.mesai, self.gc_kayit = {}, [], [], [], []
        self.gc_belge, self.gc_belge_kapali = {}, ''  # talep -> belge adı
        self.gc_izin = []  # (kişi, ilk gün, son gün, tür)

    def gun(self, sub, d, gir=None, cik=None, night=False, source='manual'):
        s = lambda t: time.fromisoformat(t) if isinstance(t, str) else t  # noqa: E731
        self.gunler[sub, d] = {'in': s(gir), 'out': s(cik), 'night': night, 'source': source, 'version': self.gunler.get((sub, d), {'version': 0})['version'] + 1}
        return self

    def _tatil(self, d):
        return any(h['starts'] <= d <= h['ends'] and not h['half_day'] for h in fixed(d.year))

    def _gunler(self, a, b, sub=None):
        return {'days': [dict(subject=s, day=d, **at.packed(r), version=r['version']) for (s, d), r in sorted(self.gunler.items()) if a <= d <= b and sub in (None, s)],
                'leaves': [dict(subject=s, starts=x, ends=y, kind=k) for s, x, y, k in self.gc_izin if sub in (None, s)],
                'holidays': [a + timedelta(days=n) for n in range((b - a).days + 8) if self._tatil(a + timedelta(days=n))]}

    def _fazla(self, o):
        return at.extra(self.gunler.get((o['subject'], o['day'])), o['shift_start'], o['shift_end'], at.day_off(o['day'], o['week_days'], self._tatil(o['day'])))

    def oku(self, yol):
        now = self.simdi.date()
        if yol == '/admin/attendance':
            ilk = min(now.replace(day=1), now - timedelta(days=now.weekday() + 7))

            def mesai(o):
                r, x = self.gunler.get((o['subject'], o['day'])), self._fazla(o)
                return dict({k: o[k] for k in ('id', 'subject', 'day', 'minutes', 'reason', 'status', 'step', 'version', 'created_by')}, name=self.ad(o['subject']), by=self.ad(o['created_by']),
                            **{'in': at.hm(r['in']) if r else None, 'out': at.hm(r['out']) if r else None}, extra=x, match=x is not None and x >= o['minutes'] - at.TOLERANCE)
            return dict(self._gunler(ilk, now), files={k: {'id': k, 'name': v} for k, v in self.gc_belge.items()}, filesClosed=self.gc_belge_kapali, **{'today': now, 'from': ilk, 'people': [p['subject'] for p in self.kisiler if p['active']]}, entries=self.elle,
                        corrections=[dict(o, name=self.ad(o['subject']), by=self.ad(o['by'])) for o in self.duzeltme], overtime=[mesai(o) for o in self.mesai],
                        log=[dict(action=a, day=d, detail=x, at=AN, name=self.ad(s), by=self.ad(self.kendi)) for a, s, d, x in reversed(self.gc_kayit)][:8])
        if yol.startswith('/admin/attendance/'):
            sub, ilk = yol.split('/')[3], date.fromisoformat(yol.split('/')[5])
            assert ilk.weekday() == 0
            return self._gunler(ilk, ilk + timedelta(days=6), sub)
        return super().oku(yol)

    def yaz(self, yontem, yol, d):
        b = yol.split('/')
        if b[2] != 'attendance':
            return super().yaz(yontem, yol, d)
        if len(b) == 7 and b[5] == 'file':  # şifreleme ve yetki PostgreSQL testinde
            assert hassas.belge_coz(d['icerik'])[0] == 'application/pdf' and any(o['id'] == b[4] for o in self.duzeltme + self.mesai + self.elle)
            self.gc_belge[b[4]] = d['ad']
            return 200, {'id': b[6]}
        A, tur, ident, once = at.Attendance(gf.DogrulayanStore()), b[3], b[4], at.clock
        at.clock = lambda: self.simdi
        try:
            fn = {('PUT', 'entries'): A.put_entry, ('PATCH', 'entries'): A.undo_entry, ('PUT', 'corrections'): A.put_correction, ('PATCH', 'corrections'): A.act_correction,
                  ('PUT', 'overtime'): A.put_overtime, ('PATCH', 'overtime'): A.act_overtime}[yontem, tur]
            gf.dogrula(fn, self.kendi, ident, d)
            kod, j = getattr(self, '_' + tur)(yontem, ident, d)
        finally:
            at.clock = once
        return kod, j

    def _entries(self, yontem, ident, d):
        if yontem == 'PATCH':
            e = next(x for x in self.elle if x['id'] == ident)
            if at.packed(self.gunler.get((e['subject'], e['day']))) != e['_yeni']:
                return 409, {'error': 'Bu günün kaydı sonradan yeniden değişti; önce sonraki değişikliği geri alın.'}
            if e['old']:
                self.gun(e['subject'], e['day'], e['old']['in'], e['old']['out'], e['old']['night'], e['old']['source'])
            else:
                del self.gunler[e['subject'], e['day']]
            e['undone'] = True
            self.gc_kayit.append(('entry.undo', e['subject'], e['day'], ''))
            return 200, {'id': ident}
        o = at.entry_values(d, self.simdi)
        if o['subject'] == self.kendi:
            return 403, {'error': at.KENDI_KAYDI}
        r = self.gunler.get((o['subject'], o['day']))
        if (r['version'] if r else None) != o['version']:
            return 409, {'error': at.CHANGED}
        y = at.merged(r, o)
        self.gun(o['subject'], o['day'], y['in'], y['out'], y['night'])
        self.elle.insert(0, {'id': ident, 'subject': o['subject'], 'name': self.ad(o['subject']), 'day': o['day'], 'in': at.hm(o['in']), 'out': at.hm(o['out']), 'old': at.packed(r), '_yeni': at.packed(y),
                             'reason': o['reason'], 'by': self.ad(self.kendi), 'at': AN, 'undone': False})
        self.gc_kayit.append(('entry.add', o['subject'], o['day'], ' / '.join(filter(None, ('giriş ' + at.hm(o['in']) if o['in'] else '', 'çıkış ' + at.hm(o['out']) if o['out'] else '')))))
        return 200, {'id': ident}

    def _corrections(self, yontem, ident, d):
        if yontem == 'PUT':
            o = at.correction_values(d, self.simdi)
            r = self.gunler.get((o['subject'], o['day']))
            at.corrected(r, o['kind'], o['time'])
            if o['kind'] not in at.IN_KINDS and not (r and r['in']):
                return 409, {'error': 'Bu gün için giriş kaydı yok; önce giriş saatini düzeltin.'}
            self.duzeltme.insert(0, dict(id=ident, subject=o['subject'], day=o['day'], kind=o['kind'], reason=o['reason'], time=at.hm(o['time']), old=at.hm(r['in' if o['kind'] in at.IN_KINDS else 'out']) if r else None, status='pending', step=1, version=1, by=self.kendi))
            self.gc_kayit.append(('correction.open', o['subject'], o['day'], at.hm(o['time'])))
            return 200, {'id': ident, 'version': 1}
        o = next(x for x in self.duzeltme if x['id'] == ident)
        if o['version'] != d['version']:
            return 409, {'error': at.CHANGED}
        if d['action'] == 'approve' and o['step'] == 2:
            y = at.corrected(self.gunler.get((o['subject'], o['day'])), o['kind'], time.fromisoformat(o['time']))
            self.gun(o['subject'], o['day'], y['in'], y['out'], y['night'], 'correction')
        islem = self._karar(o, d['action'])
        self.gc_kayit.append(('correction.' + {'approve': 'apply'}.get(islem, islem), o['subject'], o['day'], o['time']))
        return 200, {'id': ident, 'version': o['version']}

    def _overtime(self, yontem, ident, d):
        if yontem == 'PUT':
            o = at.overtime_values(d, self.simdi)
            self.mesai.insert(0, dict(o, id=ident, status='pending', step=1, version=1, created_by=self.kendi))
            self.gc_kayit.append(('overtime.open', o['subject'], o['day'], str(o['minutes'])))
            return 200, {'id': ident, 'version': 1}
        o = next(x for x in self.mesai if x['id'] == ident)
        if o['version'] != d['version']:
            return 409, {'error': at.CHANGED}
        if d['action'] != 'withdraw' and o['subject'] == self.kendi:
            return 403, {'error': at.KENDI_TALEBI}
        if d['action'] == 'approve' and (self._fazla(o) or 0) < o['minutes'] - at.TOLERANCE:
            return 409, {'error': 'Giriş-çıkış kaydı talep edilen süreyi karşılamıyor. Önce düzeltme talebi açın.'}
        self.gc_kayit.append(('overtime.' + self._karar(o, d['action']), o['subject'], o['day'], str(o['minutes'])))
        return 200, {'id': ident, 'version': o['version']}

    @staticmethod
    def _karar(o, action):
        o['version'] += 1
        if action == 'approve' and o['step'] == 1:
            o['step'] = 2
            return 'manager'
        o['status'] = {'approve': 'approved', 'reject': 'rejected', 'withdraw': 'withdrawn'}[action]
        return action
