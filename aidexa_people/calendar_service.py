"""Calendar: fixed statutory dates generated per year; variable dates require verified records."""
from datetime import date,timedelta
from .domain import today,day,text,boolean,shape,version,Invalid,Conflict,subject
from .db import uuid
from .calendar_special import upcoming
from .calendar_verified import validate_bundle,merge_holidays,bundle_rows
from .calendar_notifications import notification_key

DAVETLI='Görevler etkinliği'  # EXA-109: kişinin Görevler'den davetle açtığı etkinliğin kaynağı; yalnız düzenleyen ve davetliler görür (gorevler/veri.py ile aynı)

def revoke(c, rows):
    for key in {key for r in rows for key in (notification_key(r), notification_key({k:v for k,v in r.items() if k != "id"}))}:
        c.execute("DELETE FROM aidexa_people.calendar_notification WHERE notification_key=%s", (key,))


def fixed(year):
    return [dict(title=t,starts=date(year,m,d),ends=date(year,m,d),half_day=h,kind='statutory',source='2429 sayılı Kanun') for m,d,t,h in [(1,1,'Yılbaşı',False),(4,23,'Ulusal Egemenlik ve Çocuk Bayramı',False),(5,1,'Emek ve Dayanışma Günü',False),(5,19,'Atatürk’ü Anma, Gençlik ve Spor Bayramı',False),(7,15,'Demokrasi ve Millî Birlik Günü',False),(8,30,'Zafer Bayramı',False),(10,28,'Cumhuriyet Bayramı başlangıcı (13.00)',True),(10,29,'Cumhuriyet Bayramı',False)]]

def multi_targets(d):
    def parse(key, convert):
        values=d.get(key, [])
        if not isinstance(values,list) or len(values)>200: raise Invalid('Geçersiz hedef listesi')
        return list(dict.fromkeys(convert(v) for v in values))
    people=parse('audience_subjects',subject); units=parse('audience_units',uuid)
    descendants=boolean(d.get('include_descendants',False))
    if (people or units) and (d.get('audience_subject') is not None or d.get('audience_unit') is not None): raise Invalid('Tekil ve çoklu hedef birlikte kullanılamaz')
    if d['kind']=='religious_holiday' and (people or units or descendants): raise Invalid('Bayramlar genel kapsamlıdır')
    if descendants and not units: raise Invalid('Alt birim seçimi için birim gerekli')
    return people,units,descendants


def validate(d):
    shape(d,('kind','title','starts','ends','half_day','source','active','version'),('audience_subject','audience_unit','audience_subjects','audience_units','include_descendants','start_time','end_time','place'))
    if d['kind'] not in ('religious_holiday','event','institutional'):raise Invalid('Geçersiz takvim türü')
    a,b=day(d['starts']),day(d['ends']); h=boolean(d['half_day']); active=boolean(d['active'])
    if not date(2000,1,1)<=a<=b<=date(2100,12,31) or (b-a).days>31 or (h and a!=b):raise Invalid('Geçersiz tarih aralığı')
    target=d.get('audience_subject'); unit=d.get('audience_unit')
    if target is not None: target=subject(target)
    if unit is not None: unit=uuid(unit)
    if (target is not None and unit is not None) or (d['kind']=='religious_holiday' and (target is not None or unit is not None)): raise Invalid('Geçersiz hedef kitle')
    multi_targets(d)
    return (d['kind'],text(d['title'],180),a,b,h,text(d['source'],500),active,target,unit)

def hours(d):
    """Etkinliğin saati ve yeri; gönderilmezse mevcut kayıt değişmez (None)."""
    if not {'start_time','end_time','place'}&set(d): return None
    from datetime import time
    out=[]
    for k in ('start_time','end_time'):
        v=d.get(k)
        if v is None: out.append(None);continue
        try: out.append(time.fromisoformat(v) if isinstance(v,str) and len(v)==5 else 1/0)
        except (ValueError,ZeroDivisionError): raise Invalid('Saat geçersiz') from None
    if (out[0] is None)!=(out[1] is None) or (out[0] and (d['starts']!=d['ends'] or out[1]<=out[0])): raise Invalid('Bitiş saati başlangıçtan sonra olmalı; saat yalnız tek günlük etkinlikte yazılır')
    return out[0],out[1],text(d.get('place') or '',160,False)

class CalendarService:
    def __init__(self,store):self.store=store
    def snapshot(self,now=None,sub=None,c=None):
        from contextlib import nullcontext
        now=now or today(); end=date(now.year+1,12,31)
        with (nullcontext(c) if c is not None else self.store.tx()) as c:
            rows=c.execute('SELECT * FROM aidexa_people.calendar_entry WHERE active AND ends >= %s AND starts <= %s AND ( (audience_subject IS NULL AND audience_unit IS NULL AND cardinality(audience_subjects)=0 AND cardinality(audience_units)=0) OR EXISTS (SELECT 1 FROM aidexa_people.person p WHERE p.subject=%s AND p.active AND p.account_type=\'staff\' AND (p.subject=audience_subject OR p.unit_id=audience_unit OR p.subject=ANY(audience_subjects) OR p.unit_id=ANY(audience_units) OR (include_descendants AND EXISTS (WITH RECURSIVE ancestors AS (SELECT id,parent_id FROM aidexa_people.units WHERE id=p.unit_id AND active UNION SELECT u.id,u.parent_id FROM aidexa_people.units u JOIN ancestors a ON u.id=a.parent_id WHERE u.active) SELECT 1 FROM ancestors WHERE id=ANY(audience_units)))))) ORDER BY starts,id',(now,end,sub)).fetchall()
            rows=[{k:v for k,v in r.items() if k not in ('audience_subject','audience_unit','audience_subjects','audience_units','include_descendants','created_by')} for r in rows]
            bundles=c.execute('SELECT year,source,ramadan,sacrifice FROM aidexa_people.calendar_review WHERE withdrawn_at IS NULL AND year BETWEEN %s AND %s',(now.year-1,now.year+2)).fetchall()
            published=c.execute("SELECT year,source,ramadan,sacrifice FROM aidexa_people.calendar_source_candidate WHERE published_at IS NOT NULL AND unpublished_at IS NULL AND year BETWEEN %s AND %s",(now.year-1,now.year+2)).fetchall()
            from .calendar_verified import reconcile_bundles,coverage_missing
            bundles,source_conflicts=reconcile_bundles(bundles,published)
            attestations=c.execute("SELECT year,fingerprint FROM aidexa_people.calendar_coverage WHERE year BETWEEN %s AND %s",(now.year-1,now.year+2)).fetchall()
        holidays=[x for y in (now.year,now.year+1) for x in fixed(y) if x['ends']>=now]
        variable,years,conflicts=merge_holidays(now,[r for r in rows if r['kind']=='religious_holiday'],bundles,end)
        holidays.extend(variable)
        missing=coverage_missing({now.year,now.year+1},bundles,attestations)
        return {'holidays':sorted(holidays,key=lambda x:x['starts']),'events':sorted([r for r in rows if r['kind']!='religious_holiday']+upcoming(now),key=lambda r:r['starts']),'variableDatesVerified':not missing and not conflicts and not source_conflicts,'reviewedYears':sorted(years),'notice':('Resmî kapsam teyidi bekleyen takvim yılları: '+', '.join(map(str,missing)) if missing else '')+(' Çakışan manuel dinî kayıtlar yönetici incelemesi bekliyor; takvimde gösterilmiyor.' if conflicts else '')+(' Çakışan yayımlanmış kaynak paketleri yönetici kontrolü bekliyor.' if source_conflicts else '')}
    def audience_count(self,d):
        p=validate(d); targets=multi_targets(d)
        with self.store.tx() as c:
            row=c.execute("""WITH candidate AS (SELECT %s::text AS audience_subject, %s::uuid AS audience_unit, %s::text[] AS audience_subjects, %s::uuid[] AS audience_units, %s::boolean AS include_descendants) SELECT count(*) AS total FROM aidexa_people.person recipient CROSS JOIN candidate WHERE recipient.active AND recipient.account_type='staff' AND ( (audience_subject IS NULL AND audience_unit IS NULL AND cardinality(audience_subjects)=0 AND cardinality(audience_units)=0) OR EXISTS (SELECT 1 FROM aidexa_people.person p WHERE p.subject=recipient.subject AND p.active AND p.account_type='staff' AND (p.subject=audience_subject OR p.unit_id=audience_unit OR p.subject=ANY(audience_subjects) OR p.unit_id=ANY(audience_units) OR (include_descendants AND EXISTS (WITH RECURSIVE ancestors AS (SELECT id,parent_id FROM aidexa_people.units WHERE id=p.unit_id AND active UNION SELECT u.id,u.parent_id FROM aidexa_people.units u JOIN ancestors a ON u.id=a.parent_id WHERE u.active) SELECT 1 FROM ancestors WHERE id=ANY(audience_units))))))""",(p[-2],p[-1],*targets)).fetchone()
        return {'total':row['total']}
    def list(self):
        """Yönetim listesi. Kişilerin Görevler'den gönderdiği davetli etkinlikler (EXA-109) yalnız katılımcılarınındır, burada görünmez."""
        with self.store.tx() as c:return c.execute('SELECT * FROM aidexa_people.calendar_entry WHERE created_by IS NULL OR source<>%s ORDER BY starts,id LIMIT 5000',(DAVETLI,)).fetchall()
    def put(self,actor,ident,d):
        p=validate(d); targets=multi_targets(d); saat=hours(d); ident=uuid(ident)
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216005)')
            old=c.execute('SELECT * FROM aidexa_people.calendar_entry WHERE id=%s FOR UPDATE',(ident,)).fetchone()
            if (old and old['version']!=version(d['version'])) or (not old and d['version'] is not None):raise Conflict('Kayıt değişti')
            if p[-2] is not None and not c.execute("SELECT 1 FROM aidexa_people.person WHERE subject=%s AND active AND account_type='staff'",(p[-2],)).fetchone(): raise Invalid('Aktif personel bulunamadı')
            if p[-1] is not None and not c.execute('SELECT 1 FROM aidexa_people.units WHERE id=%s AND active',(p[-1],)).fetchone(): raise Invalid('Aktif birim bulunamadı')
            for person in targets[0]:
                if not c.execute("SELECT 1 FROM aidexa_people.person WHERE subject=%s AND active AND account_type='staff'",(person,)).fetchone(): raise Invalid('Aktif personel bulunamadı')
            for unit in targets[1]:
                if not c.execute('SELECT 1 FROM aidexa_people.units WHERE id=%s AND active',(unit,)).fetchone(): raise Invalid('Aktif birim bulunamadı')
            c.execute('INSERT INTO aidexa_people.calendar_entry(id,kind,title,starts,ends,half_day,source,active,audience_subject,audience_unit) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(id) DO UPDATE SET kind=EXCLUDED.kind,title=EXCLUDED.title,starts=EXCLUDED.starts,ends=EXCLUDED.ends,half_day=EXCLUDED.half_day,source=EXCLUDED.source,active=EXCLUDED.active,audience_subject=EXCLUDED.audience_subject,audience_unit=EXCLUDED.audience_unit,version=aidexa_people.calendar_entry.version+1',(ident,*p))
            c.execute('UPDATE aidexa_people.calendar_entry SET audience_subjects=%s,audience_units=%s,include_descendants=%s WHERE id=%s',(*targets,ident))
            if saat is not None: c.execute('UPDATE aidexa_people.calendar_entry SET start_time=%s,end_time=%s,place=%s WHERE id=%s',(*saat,ident))
            if old and (any(old.get(k,default)!=v for k,default,v in zip(('audience_subjects','audience_units','include_descendants'),([],[],False),targets)) or any(old[k]!=v for k,v in zip(('kind','title','starts','ends','half_day','source','active','audience_subject','audience_unit'),p))):
                # Cosmetic edits preserve read state; schedule or audience changes revoke.
                stable_fields=('kind','starts','ends','half_day','active','audience_subject','audience_unit')
                new_values=dict(zip(('kind','title','starts','ends','half_day','source','active','audience_subject','audience_unit'),p))
                same_scope=all(old.get(k,default)==v for k,default,v in zip(('audience_subjects','audience_units','include_descendants'),([],[],False),targets))
                if same_scope and all(old[k]==new_values[k] for k in stable_fields):
                    c.execute('UPDATE aidexa_people.calendar_notification SET title=%s WHERE notification_key=%s',(p[1],notification_key(old)))
                    # Legacy content-derived identity must not survive a title change.
                    legacy=notification_key({k:v for k,v in old.items() if k!='id'})
                    if legacy!=notification_key(old):
                        c.execute('DELETE FROM aidexa_people.calendar_notification WHERE notification_key=%s',(legacy,))
                else:
                    revoke(c,[old])
            self.store.audit(c,actor,str(ident),'calendar.upsert')
        return {'ok':True}

    def reviews(self):
        with self.store.tx() as c:return c.execute('SELECT year,source,ramadan,sacrifice,reviewed_at,version,withdrawn_at,withdrawal_reason FROM aidexa_people.calendar_review ORDER BY year DESC').fetchall()
    def review(self,actor,year,d):
        source,a,b=validate_bundle(year,d)
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216005)')
            old=c.execute('SELECT * FROM aidexa_people.calendar_review WHERE year=%s FOR UPDATE',(year,)).fetchone()
            if (old and old['version']!=d['version']) or (not old and d['version'] is not None):raise Conflict('Takvim paketi değişti')
            c.execute('INSERT INTO aidexa_people.calendar_review(year,source,ramadan,sacrifice,reviewed_by) VALUES(%s,%s,%s,%s,%s) ON CONFLICT(year) DO UPDATE SET source=EXCLUDED.source,ramadan=EXCLUDED.ramadan,sacrifice=EXCLUDED.sacrifice,reviewed_by=EXCLUDED.reviewed_by,reviewed_at=now(),withdrawn_at=NULL,withdrawn_by=NULL,withdrawal_reason=NULL,version=aidexa_people.calendar_review.version+1',(year,source,a,b,actor))
            if old and old.get('ramadan') and old.get('sacrifice'):
                revoke(c,bundle_rows(old))
            manual=c.execute("SELECT * FROM aidexa_people.calendar_entry WHERE kind='religious_holiday' AND starts >= %s AND ends <= %s",(date(year,1,1),date(year,12,31))).fetchall()
            revoke(c,manual)
            self._history(c,year,actor,'review',None)
            self.store.audit(c,actor,str(year),'calendar.review')
        return {'ok':True}

    def withdraw(self,actor,year,d):
        shape(d,('version','reason'))
        v=version(d['version']); reason=text(d['reason'],500)
        if type(year) is not int or not 2000<=year<=2100: raise Invalid('Geçersiz yıl')
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216005)')
            old=c.execute('SELECT * FROM aidexa_people.calendar_review WHERE year=%s FOR UPDATE',(year,)).fetchone()
            if not old or old['version']!=v or old['withdrawn_at'] is not None: raise Conflict('Takvim paketi değişti veya geri çekildi')
            c.execute('UPDATE aidexa_people.calendar_review SET withdrawn_at=now(),withdrawn_by=%s,withdrawal_reason=%s,version=version+1 WHERE year=%s',(actor,reason,year))
            if old.get('ramadan') and old.get('sacrifice'):
                revoke(c,bundle_rows(old))
            self._history(c,year,actor,'withdraw',reason)
            self.store.audit(c,actor,str(year),'calendar.withdraw')
        return {'ok':True}

    def _history(self,c,year,actor,action,reason):
        c.execute('INSERT INTO aidexa_people.calendar_review_history(year,version,action,actor,reason,source,ramadan,sacrifice) SELECT year,version,%s,%s,%s,source,ramadan,sacrifice FROM aidexa_people.calendar_review WHERE year=%s',(action,actor,reason,year))

    def history(self,year):
        if type(year) is not int or not 2000<=year<=2100: raise Invalid('Geçersiz yıl')
        with self.store.tx() as c:
            return c.execute('SELECT * FROM aidexa_people.calendar_review_history WHERE year=%s ORDER BY version DESC LIMIT 500',(year,)).fetchall()
