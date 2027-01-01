"""Personal inbox; materialized on authenticated snapshot, not a delivery worker."""
import hashlib
import json
import re
from .domain import Invalid, Missing, shape, today


def notification_key(row):
    if row.get("id") is not None:
        return hashlib.sha256(("calendar-entry:" + str(row["id"])).encode()).hexdigest()
    return hashlib.sha256(json.dumps([row['kind'],row['title'],row['starts'].isoformat(),row['ends'].isoformat()],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()


class CalendarNotifications:
    def __init__(self,store): self.store=store

    def sync(self,sub,rows,with_count=False):
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True)
            if callable(rows):
                c.execute('SELECT pg_advisory_xact_lock_shared(8216005)')
                rows=rows()
            self.reconcile_full(c,sub)
            self.insert_rows(c,sub,rows)
            history=self._history(c,sub)
            if with_count:
                return history,self._count(c,sub)
            return history

    def religious_keys(self,c,sub):
        from .calendar_service import CalendarService
        now=today()
        calendar=CalendarService(self.store).snapshot(now,sub=sub,c=c)
        return now,{notification_key(r) for r in calendar.get("holidays",[]) if r["kind"]=="religious_holiday"}

    def reconcile_full(self,c,sub):
        now,valid=self.religious_keys(c,sub)
        self.reconcile(c,sub,valid,now)

    def insert_rows(self,c,sub,rows):
        # Caller must hold the active staff row lock in this transaction.
        for row in rows:
            c.execute('INSERT INTO aidexa_people.calendar_notification(subject,notification_key,title,kind,starts) VALUES(%s,%s,%s,%s,%s) ON CONFLICT(subject,notification_key) DO NOTHING',(sub,row['key'],row['title'],row['kind'],row['starts']))

    def reconcile(self,c,sub,valid=None,now=None):
        # Include historical entries: access to targeted content follows current membership.
        c.execute('SELECT pg_advisory_xact_lock_shared(8216005)')
        entries=c.execute("""SELECT e.*, (e.active AND ((e.audience_subject IS NULL AND e.audience_unit IS NULL AND cardinality(e.audience_subjects)=0 AND cardinality(e.audience_units)=0) OR EXISTS (SELECT 1 FROM aidexa_people.person p WHERE p.subject=%s AND p.active AND p.account_type='staff' AND (p.subject=e.audience_subject OR p.unit_id=e.audience_unit OR p.subject=ANY(e.audience_subjects) OR p.unit_id=ANY(e.audience_units) OR (e.include_descendants AND EXISTS (WITH RECURSIVE ancestors AS (SELECT id,parent_id FROM aidexa_people.units WHERE id=p.unit_id AND active UNION SELECT u.id,u.parent_id FROM aidexa_people.units u JOIN ancestors a ON u.id=a.parent_id WHERE u.active) SELECT 1 FROM ancestors WHERE id=ANY(e.audience_units))))))) AS permitted FROM aidexa_people.calendar_entry e""",(sub,)).fetchall()
        groups={}
        now=now or today()
        for row in entries:
            legacy=notification_key({k:v for k,v in row.items() if k!='id'})
            groups.setdefault(legacy,[]).append(row)
            if not row['permitted']:
                c.execute('DELETE FROM aidexa_people.calendar_notification WHERE subject=%s AND notification_key=%s',(sub,notification_key(row)))
        for legacy,rows in groups.items():
            if valid is not None and legacy in valid:
                # A generated official notification must not be renamed to a suppressed manual ID.
                continue
            if len(rows)==1 and rows[0]['permitted']:
                key=notification_key(rows[0])
                # Merge read history if both versions exist; then rename remaining legacy row.
                c.execute('UPDATE aidexa_people.calendar_notification n SET read_at=COALESCE(n.read_at,o.read_at),created_at=LEAST(n.created_at,o.created_at) FROM aidexa_people.calendar_notification o WHERE n.subject=%s AND o.subject=n.subject AND n.notification_key=%s AND o.notification_key=%s',(sub,key,legacy))
                c.execute('DELETE FROM aidexa_people.calendar_notification o WHERE o.subject=%s AND o.notification_key=%s AND EXISTS (SELECT 1 FROM aidexa_people.calendar_notification n WHERE n.subject=o.subject AND n.notification_key=%s)',(sub,legacy,key))
                c.execute('UPDATE aidexa_people.calendar_notification SET notification_key=%s WHERE subject=%s AND notification_key=%s',(key,sub,legacy))
            elif any(not row['permitted'] for row in rows):
                c.execute('DELETE FROM aidexa_people.calendar_notification WHERE subject=%s AND notification_key=%s',(sub,legacy))

        if valid is not None:
            self.reconcile_religious(c,sub,now,valid)

    @staticmethod
    def reconcile_religious(c,sub,now,valid):
        # Limit cleanup to the snapshot horizon; historical notices remain intact.
        from datetime import date
        c.execute("DELETE FROM aidexa_people.calendar_notification WHERE subject=%s AND kind='religious_holiday' AND starts BETWEEN %s AND %s AND NOT (notification_key=ANY(%s::text[]))", (sub,now,date(now.year+1,12,31),sorted(valid)))

    def _history(self,c,sub):
        return c.execute('SELECT notification_key AS key,title,kind,starts,created_at,read_at FROM aidexa_people.calendar_notification WHERE subject=%s ORDER BY created_at DESC,notification_key LIMIT 200',(sub,)).fetchall()

    def mark_read(self,sub,d):
        shape(d,('key',))
        key=d['key']
        if not isinstance(key,str) or not re.fullmatch('[0-9a-f]{64}',key): raise Invalid('Geçersiz bildirim')
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True)
            self.reconcile(c,sub)
            row=c.execute('UPDATE aidexa_people.calendar_notification SET read_at=COALESCE(read_at,now()) WHERE subject=%s AND notification_key=%s RETURNING read_at',(sub,key)).fetchone()
            if not row: raise Missing('Bildirim bulunamadı')
            return row

    def mark_unread(self,sub,key):
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True)
            self.reconcile(c,sub)
            if not c.execute('UPDATE aidexa_people.calendar_notification SET read_at=NULL WHERE subject=%s AND notification_key=%s',(sub,key)).rowcount: raise Missing('Bildirim bulunamadı')

    def _count(self,c,sub):
        return c.execute('SELECT count(*) AS total FROM aidexa_people.calendar_notification WHERE subject=%s AND read_at IS NULL',(sub,)).fetchone()['total']

    def unread_count(self,sub):
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True)
            self.reconcile(c,sub)
            return self._count(c,sub)

    def page(self,sub,status='all',offset=0,limit=50):
        if status not in ('all','unread','read') or type(offset) is not int or not 0<=offset<=100000 or type(limit) is not int or not 1<=limit<=100:
            raise Invalid('Geçersiz bildirim filtresi veya sayfa')
        condition={'all':'','unread':' AND read_at IS NULL','read':' AND read_at IS NOT NULL'}[status]
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True)
            self.reconcile(c,sub)
            rows=c.execute('SELECT notification_key AS key,title,kind,starts,created_at,read_at FROM aidexa_people.calendar_notification WHERE subject=%s'+condition+' ORDER BY created_at DESC,notification_key LIMIT %s OFFSET %s',(sub,limit+1,offset)).fetchall()
            return dict(rows=rows[:limit],nextOffset=offset+limit if len(rows)>limit else None)

    def mark_all_read(self,sub,d):
        shape(d,())
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True)
            self.reconcile(c,sub)
            result=c.execute('UPDATE aidexa_people.calendar_notification SET read_at=now() WHERE subject=%s AND read_at IS NULL',(sub,))
            return dict(updated=result.rowcount)
