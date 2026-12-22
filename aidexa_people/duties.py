"""A-84 / A-103: gorev yetkisi tanimlari, kisiye atama ve denetim kaydi.

Bu surum tanim ve atama kaydini tutar; ekran erisimi portal-admin + taze MFA olarak kalir (A-84 acik sorulari cevaplaninca baglanir).
Saglik verisi erisimi yalniz 'ik' ve 'isg' yetkilerindedir; panelden degistirilemez (veritabani kisiti da vardir).
"""
import re
from .domain import Invalid, Conflict, Missing, boolean, day, shape, subject, text, today, version
from .db import uuid
from .personnel import WORKING

FLAGS = {'canView': 'can_view', 'canEdit': 'can_edit', 'canApprove': 'can_approve', 'canClose': 'can_close', 'canDelete': 'can_delete', 'delegable': 'delegable', 'active': 'active'}
AUDIT_PAGE = 50


class Duties:
    def __init__(self, store): self.store = store

    def listing(self):
        with self.store.tx() as c:
            now = today()
            duties = c.execute('SELECT d.*,(SELECT count(*) FROM aidexa_people.duty_assignment a WHERE a.duty_code=d.code AND a.ended_at IS NULL AND a.starts<=%s AND (a.ends IS NULL OR a.ends>=%s)) AS people FROM aidexa_people.duty d ORDER BY d.core DESC,d.name LIMIT 200', (now, now)).fetchall()
            rows = c.execute('SELECT a.id,a.subject,a.duty_code,a.unit_id,a.starts,a.ends,a.reason,a.ended_at,a.version,a.created_at,p.first_name,p.last_name,p.title,u.name AS unit FROM aidexa_people.duty_assignment a JOIN aidexa_people.person p ON p.subject=a.subject LEFT JOIN aidexa_people.units u ON u.id=a.unit_id ORDER BY a.ended_at IS NOT NULL,a.created_at DESC LIMIT 1000').fetchall()
        for r in rows: r['status'] = 'bitti' if r['ended_at'] or (r['ends'] and r['ends'] < now) else 'planli' if r['starts'] > now else 'etkin'
        return {'duties': duties, 'assignments': rows}

    def put(self, actor, code, d):
        shape(d, ('name', 'description', 'scope', 'version') + tuple(FLAGS))
        if not isinstance(code, str) or not re.fullmatch(r'[a-z][a-z0-9_]{1,39}', code): raise Invalid('Geçersiz yetki kodu')
        name = text(d['name'], 120); desc = text(d['description'], 300, False); flags = [boolean(d[k]) for k in FLAGS]
        if d['scope'] not in ('kurum', 'birim'): raise Invalid('Kapsam seçin')
        if not d['canView']: raise Invalid('Görme eylemi kapatılamaz')
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216042)')
            old = c.execute('SELECT core,scope,version FROM aidexa_people.duty WHERE code=%s FOR UPDATE', (code,)).fetchone()
            if (old is None) != (d['version'] is None) or (old and old['version'] != version(d['version'])): raise Conflict('Yetki tanımı değişti')
            if old:
                if old['core'] and not d['active']: raise Invalid('Çekirdek yetki pasife alınamaz')
                busy = c.execute('SELECT 1 FROM aidexa_people.duty_assignment WHERE duty_code=%s AND ended_at IS NULL LIMIT 1', (code,)).fetchone()
                if busy and (old['scope'] != d['scope'] or not d['active']): raise Conflict('Atanmış yetkinin kapsamı değişmez ve pasife alınmaz; önce atamaları bitirin')
                c.execute('UPDATE aidexa_people.duty SET name=%s,description=%s,scope=%s,' + ','.join(v + '=%s' for v in FLAGS.values()) + ',version=version+1,updated_at=clock_timestamp() WHERE code=%s', (name, desc, d['scope'], *flags, code))
            else: c.execute('INSERT INTO aidexa_people.duty(name,description,scope,' + ','.join(FLAGS.values()) + ',code) VALUES(%s,%s,%s,' + ','.join(['%s'] * len(FLAGS)) + ',%s)', (name, desc, d['scope'], *flags, code))
            self.store.audit(c, actor, code, 'duty.upsert'); return {'code': code}

    def assign(self, actor, ident, d):
        shape(d, ('subject', 'dutyCode', 'unitId', 'starts', 'ends', 'reason')); ident = uuid(ident); sub = subject(d['subject'])
        starts = day(d['starts']); ends = day(d['ends']) if d['ends'] not in (None, '') else None; reason = text(d['reason'], 300)
        unit = uuid(d['unitId']) if d['unitId'] is not None else None
        if ends and (ends < starts or ends < today()): raise Invalid('Bitiş tarihi geçersiz')
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216042)')
            duty = c.execute('SELECT scope,active FROM aidexa_people.duty WHERE code=%s', (text(d['dutyCode'], 40),)).fetchone()
            if not duty or not duty['active']: raise Invalid('Aktif bir yetki seçin')
            if not c.execute("SELECT 1 FROM aidexa_people.person p WHERE p.subject=%s AND p.account_type='staff' AND " + WORKING, (sub, today())).fetchone(): raise Invalid('Aktif bir personel seçin')
            if (duty['scope'] == 'birim') != (unit is not None): raise Invalid('Bu yetki için birim seçin' if duty['scope'] == 'birim' else 'Bu yetki kurum geneline atanır')
            if unit and not c.execute('SELECT 1 FROM aidexa_people.units WHERE id=%s AND active', (unit,)).fetchone(): raise Invalid('Aktif birim seçin')
            # Suresi dolmus acik kayit yeni atamayi engellemez; kapanisi da gecmiste kalir.
            c.execute('UPDATE aidexa_people.duty_assignment SET ended_by=%s,ended_at=clock_timestamp(),version=version+1 WHERE subject=%s AND duty_code=%s AND unit_id IS NOT DISTINCT FROM %s AND ended_at IS NULL AND ends<%s', (actor, sub, d['dutyCode'], unit, today()))
            c.execute('INSERT INTO aidexa_people.duty_assignment(id,subject,duty_code,unit_id,starts,ends,reason,assigned_by) VALUES(%s,%s,%s,%s,%s,%s,%s,%s)', (ident, sub, d['dutyCode'], unit, starts, ends, reason, actor))
            self.store.audit(c, actor, sub, 'duty.assign:' + d['dutyCode']); return {'id': ident}

    def end(self, actor, ident, d):
        shape(d, ('version',)); ident = uuid(ident)
        with self.store.tx() as c:
            r = c.execute('SELECT subject,duty_code,version,ended_at FROM aidexa_people.duty_assignment WHERE id=%s FOR UPDATE', (ident,)).fetchone()
            if not r: raise Missing('Atama bulunamadı')
            if r['ended_at'] or r['version'] != version(d['version']): raise Conflict('Atama değişti')
            c.execute('UPDATE aidexa_people.duty_assignment SET ended_by=%s,ended_at=clock_timestamp(),version=version+1 WHERE id=%s', (actor, ident))
            self.store.audit(c, actor, r['subject'], 'duty.end:' + r['duty_code']); return {'ended': True}

    def audit_page(self, offset):
        if type(offset) is not int or not 0 <= offset <= 100000: raise Invalid('Geçersiz sayfa')
        with self.store.tx() as c:
            rows = c.execute('SELECT a.id,a.action,a.target,a.created_at,p.first_name AS actor_first,p.last_name AS actor_last,t.first_name AS target_first,t.last_name AS target_last FROM aidexa_people.audit a LEFT JOIN aidexa_people.person p ON p.subject=a.actor LEFT JOIN aidexa_people.person t ON t.subject=a.target ORDER BY a.id DESC LIMIT %s OFFSET %s', (AUDIT_PAGE + 1, offset)).fetchall()
        return {'items': rows[:AUDIT_PAGE], 'more': len(rows) > AUDIT_PAGE, 'offset': offset}
