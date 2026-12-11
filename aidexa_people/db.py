"""PostgreSQL repository. SQL parameters only; one transaction per operation."""
from contextlib import contextmanager
from uuid import UUID, uuid4
from .domain import *


def uuid(v):
    try: return UUID(str(v))
    except (ValueError,TypeError): raise Invalid('Geçersiz kayıt kimliği') from None

class Store:
    def __init__(self,dsn): self.dsn=dsn
    @contextmanager
    def tx(self):
        import psycopg
        from psycopg.rows import dict_row
        with psycopg.connect(self.dsn,connect_timeout=5,row_factory=dict_row) as c:
            c.execute("SET LOCAL statement_timeout = '5000ms'")
            c.execute("SET LOCAL lock_timeout = '3000ms'")
            yield c
    def audit(self,c,actor,target,action):
        c.execute('INSERT INTO aidexa_people.audit(actor,target,action) VALUES(%s,%s,%s)',(actor,target,action))
    def lock(self,c,sub,ver=None,staff=False):
        p=c.execute('SELECT * FROM aidexa_people.person WHERE subject=%s FOR UPDATE',(sub,)).fetchone()
        if not p: raise Missing('Personel kaydı bulunamadı')
        if not p['active'] or (staff and p['account_type']!='staff'): raise Forbidden('Bu işlem için personel kaydı gerekli')
        if ver is not None and p['version']!=version(ver): raise Conflict('Kayıt değişti. Güncel bilgiyi yeniden alın.')
        return p
    def bump(self,c,sub):
        return c.execute('UPDATE aidexa_people.person SET version=version+1,updated_at=clock_timestamp() WHERE subject=%s RETURNING version',(sub,)).fetchone()['version']
    def snapshot(self,sub):
        with self.tx() as c:
            # Snapshot consistent across reads; subject writer holds same row lock.
            p=c.execute('SELECT p.*,u.name AS unit FROM aidexa_people.person p LEFT JOIN aidexa_people.units u ON u.id=p.unit_id WHERE p.subject=%s FOR SHARE OF p',(sub,)).fetchone()
            rev=c.execute('SELECT revision FROM aidexa_people.org_revision WHERE id=1').fetchone()['revision']
            if not p: return {'status':'unlinked','profile':None,'family':[],'leave':None,'tenure':None,'prefs':{},'revision':None,'orgRevision':rev}
            if not p['active']: raise Forbidden('Personel kaydı pasif')
            pref=c.execute('SELECT settings FROM aidexa_people.preference WHERE subject=%s',(sub,)).fetchone()
            f=[]; l=None; t=None
            if p['account_type']=='staff':
                for r in c.execute('SELECT id,name,kind,month,day FROM aidexa_people.family_day WHERE subject=%s ORDER BY month,day,id',(sub,)).fetchall():
                    n=next_day(r['month'],r['day']); f.append(dict(r,id=str(r['id']),kind=KINDS[r['kind']],kindCode=r['kind'],nextDate=n.isoformat(),remainingDays=(n-today()).days))
                l=c.execute('SELECT carry,earned,used,pending,as_of,reference FROM aidexa_people.leave_balance WHERE subject=%s',(sub,)).fetchone()
                if l:
                    sums=c.execute("SELECT COALESCE(SUM(charged) FILTER(WHERE status='approved'),0) AS reserved, COALESCE(SUM(requested) FILTER(WHERE status='pending'),0) AS requested FROM aidexa_people.leave_request WHERE subject=%s",(sub,)).fetchone()
                    l={**{k:float(l[k]) for k in ('carry','earned','used','pending')},'balance':float(l['carry']+l['earned']-l['used']),'asOf':l['as_of'].isoformat(),'source':'HR_verified','reserved':float(sums['reserved']),'workflowPending':float(sums['requested']),'available':float(l['carry']+l['earned']-l['used']-l['pending']-sums['reserved'])}
                t=tenure(p['start_date'])
            return {'status':'linked','profile':{'first':p['first_name'],'last':p['last_name'],'title':p['title'],'unit':p['unit'] or '', 'start':p['start_date'].isoformat() if p['start_date'] else None,'type':p['account_type']},'family':f,'leave':l,'tenure':t,'prefs':pref['settings'] if pref else {},'revision':p['version'],'orgRevision':rev}
    def list_people(self):
        with self.tx() as c:
            return c.execute('SELECT p.subject,p.first_name,p.last_name,p.title,p.unit_id,p.start_date,p.account_type,p.active,p.version,u.name AS unit FROM aidexa_people.person p LEFT JOIN aidexa_people.units u ON u.id=p.unit_id ORDER BY p.last_name,p.first_name,p.subject LIMIT 5000').fetchall()
    def list_units(self):
        with self.tx() as c: return c.execute('SELECT * FROM aidexa_people.units ORDER BY name,id LIMIT 5000').fetchall()
    def put_person(self,actor,sub,d):
        shape(d,('first','last','title','unitId','start','type','active','version'))
        first,last=text(d['first']),text(d['last']); title=text(d['title'],200,False); active=boolean(d['active']); typ=d['type']
        if typ not in ('staff','review'): raise Invalid('Geçersiz hesap türü')
        unit=uuid(d['unitId']) if d['unitId'] is not None else None; start=day(d['start']) if d['start'] is not None else None
        if start and not date(1900,1,1)<=start<=today(): raise Invalid('İşe giriş tarihi gelecekte olamaz')
        if typ=='review' and (start or unit or title): raise Invalid('İnceleme hesabına personel bilgisi eklenemez')
        with self.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216001)')
            old=c.execute('SELECT account_type,version FROM aidexa_people.person WHERE subject=%s FOR UPDATE',(sub,)).fetchone()
            if unit and not c.execute('SELECT 1 FROM aidexa_people.units WHERE id=%s AND active',(unit,)).fetchone(): raise Invalid('Aktif birim seçin')
            if old:
                if old['version']!=version(d['version']): raise Conflict('Kayıt değişti')
                if old['account_type']!=typ: raise Conflict('Hesap türü dönüşümü ayrı onaylı süreç gerektirir')
                r=c.execute('UPDATE aidexa_people.person SET first_name=%s,last_name=%s,title=%s,unit_id=%s,start_date=%s,active=%s,version=version+1,updated_at=clock_timestamp() WHERE subject=%s RETURNING version',(first,last,title,unit,start,active,sub)).fetchone()
            else:
                if d['version'] is not None: raise Conflict('Kayıt mevcut değil')
                r=c.execute('INSERT INTO aidexa_people.person(subject,first_name,last_name,title,unit_id,start_date,account_type,active) VALUES(%s,%s,%s,%s,%s,%s,%s,%s) RETURNING version',(sub,first,last,title,unit,start,typ,active)).fetchone()
            self.audit(c,actor,sub,'person.upsert'); return r
    def put_unit(self,actor,ident,d):
        shape(d,('code','name','parentId','active','version'))
        code=text(d['code'],40); name=text(d['name'],200); active=boolean(d['active']); parent=uuid(d['parentId']) if d['parentId'] is not None else None
        ident=uuid(ident)
        with self.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216001)')
            old=c.execute('SELECT version FROM aidexa_people.units WHERE id=%s',(ident,)).fetchone()
            if parent:
                if parent==ident: raise Invalid('Birim kendisine bağlanamaz')
                if not c.execute('SELECT 1 FROM aidexa_people.units WHERE id=%s AND active',(parent,)).fetchone(): raise Invalid('Aktif üst birim seçin')
                cycle=c.execute('WITH RECURSIVE chain(id,parent_id) AS (SELECT id,parent_id FROM aidexa_people.units WHERE id=%s UNION SELECT u.id,u.parent_id FROM aidexa_people.units u JOIN chain x ON u.id=x.parent_id) SELECT 1 FROM chain WHERE id=%s',(parent,ident)).fetchone()
                if cycle: raise Invalid('Organizasyon döngüsü oluşturulamaz')
            if not active and (c.execute('SELECT 1 FROM aidexa_people.units WHERE parent_id=%s AND active LIMIT 1',(ident,)).fetchone() or c.execute('SELECT 1 FROM aidexa_people.person WHERE unit_id=%s AND active LIMIT 1',(ident,)).fetchone()): raise Conflict('Aktif alt birim/personel mevcut')
            if old:
                if old['version']!=version(d['version']): raise Conflict('Birim değişti')
                r=c.execute('UPDATE aidexa_people.units SET code=%s,name=%s,parent_id=%s,active=%s,version=version+1 WHERE id=%s RETURNING id,version',(code,name,parent,active,ident)).fetchone()
            else:
                if d['version'] is not None: raise Conflict('Birim mevcut değil')
                r=c.execute('INSERT INTO aidexa_people.units(id,code,name,parent_id,active) VALUES(%s,%s,%s,%s,%s) RETURNING id,version',(ident,code,name,parent,active)).fetchone()
            c.execute('UPDATE aidexa_people.org_revision SET revision=revision+1 WHERE id=1');self.audit(c,actor,str(ident),'unit.upsert');return r
    def put_family(self,sub,ident,d):
        shape(d,('version','record')); vals=family(d['record']); ident=uuid(ident)
        with self.tx() as c:
            self.lock(c,sub,d['version'],staff=True)
            r=c.execute('INSERT INTO aidexa_people.family_day(id,subject,name,kind,month,day) VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT(id) DO UPDATE SET name=EXCLUDED.name,kind=EXCLUDED.kind,month=EXCLUDED.month,day=EXCLUDED.day WHERE aidexa_people.family_day.subject=EXCLUDED.subject RETURNING id',(ident,sub,*vals)).fetchone()
            if not r: raise Missing('Özel gün bulunamadı')
            self.audit(c,sub,sub,'family.upsert');return {'id':str(ident),'version':self.bump(c,sub)}
    def delete_family(self,sub,ident,d):
        shape(d,('version',)); ident=uuid(ident)
        with self.tx() as c:
            self.lock(c,sub,d['version'],staff=True)
            if not c.execute('DELETE FROM aidexa_people.family_day WHERE subject=%s AND id=%s RETURNING id',(sub,ident)).fetchone(): raise Missing('Özel gün bulunamadı')
            self.audit(c,sub,sub,'family.delete');return {'version':self.bump(c,sub)}
    def put_prefs(self,sub,d):
        from psycopg.types.json import Jsonb
        shape(d,('version','settings')); settings=prefs(d['settings'])
        with self.tx() as c:
            self.lock(c,sub,d['version']); c.execute('INSERT INTO aidexa_people.preference(subject,settings) VALUES(%s,%s) ON CONFLICT(subject) DO UPDATE SET settings=aidexa_people.preference.settings || EXCLUDED.settings',(sub,Jsonb(settings)));return {'version':self.bump(c,sub)}
    def put_leave(self,actor,sub,d):
        shape(d,('version','carry','earned','used','pending','asOf','reference')); a=[amount(d[k]) for k in ('carry','earned','used','pending')]; asof=day(d['asOf']); ref=text(d['reference'],200)
        if a[2]+a[3]>a[0]+a[1] or asof>today(): raise Invalid('İzin bakiyesi veya tarih geçersiz')
        with self.tx() as c:
            self.lock(c,sub,d['version'],staff=True)
            reserved=c.execute("SELECT COALESCE(SUM(charged),0) AS n FROM aidexa_people.leave_request WHERE subject=%s AND status='approved'",(sub,)).fetchone()['n']
            if a[2]+a[3]+reserved>a[0]+a[1]: raise Conflict('Onaylanmış izinler için ayrılan bakiye korunmalı')
            c.execute('INSERT INTO aidexa_people.leave_balance(subject,carry,earned,used,pending,as_of,reference) VALUES(%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(subject) DO UPDATE SET carry=EXCLUDED.carry,earned=EXCLUDED.earned,used=EXCLUDED.used,pending=EXCLUDED.pending,as_of=EXCLUDED.as_of,reference=EXCLUDED.reference',(sub,*a,asof,ref)); self.audit(c,actor,sub,'leave.snapshot');return {'version':self.bump(c,sub)}

    def read_leave(self,sub):
        with self.tx() as c:
            p=self.lock(c,sub,staff=True)
            return {'version':p['version'],'leave':c.execute('SELECT * FROM aidexa_people.leave_balance WHERE subject=%s',(sub,)).fetchone()}
