"""HR-reviewed annual leave; no unverified statutory entitlement or work calendar assumptions."""
from datetime import timedelta
from .domain import *
from .db import uuid

ACTIVE=('pending','approved')

def request_values(d):
    shape(d,('version','start','end','days'))
    v=version(d['version']); a,b=day(d['start']),day(d['end']); n=amount(d['days'])
    if a<today() or b<a or (b-a).days>365 or n<=0 or n>(b-a).days+1: raise Invalid('İzin tarihleri veya gün sayısı geçersiz')
    # Staff requests use half-day increments; HR charges and balances retain decimal precision.
    if n % Decimal('0.5') != 0: raise Invalid('Talep edilen gün sayısı 0,5 gün ve katları olmalıdır')
    return v,a,b,n

def decision_values(d):
    shape(d,('version','action'),('charged',))
    v=version(d['version']); act=d['action']
    if not isinstance(act,str) or act not in ('approve','reject','cancel','complete'): raise Invalid('Geçersiz işlem')
    if act=='approve':
        if 'charged' not in d: raise Invalid('İK tarafından doğrulanan gün sayısı gerekli')
        n=amount(d['charged'])
        if n<=0: raise Invalid('Gün sayısı pozitif olmalı')
    else:
        if 'charged' in d: raise Invalid('Gün sayısı yalnızca onay sırasında girilir')
        n=None
    return v,act,n

def transition(status, action, owner=False):
    if owner:
        if (status,action)==('pending','cancel'): return 'cancelled'
        raise Forbidden('Personel yalnızca bekleyen talebi iptal edebilir')
    result={('pending','approve'):'approved',('pending','reject'):'rejected',('approved','cancel'):'cancelled',('approved','complete'):'completed'}.get((status,action))
    if not result: raise Conflict('Bu durumdan istenen işlem yapılamaz')
    return result

def available(balance,reserved):
    return balance['carry']+balance['earned']-balance['used']-balance['pending']-reserved

class LeaveWorkflow:
    def __init__(self,store): self.store=store
    def list(self,sub=None):
        with self.store.tx() as c:
            if sub is not None:
                self.store.lock(c,sub,staff=True)
                return c.execute('SELECT * FROM aidexa_people.leave_request WHERE subject=%s ORDER BY created_at DESC LIMIT 500',(sub,)).fetchall()
            return c.execute('SELECT r.*,p.first_name,p.last_name FROM aidexa_people.leave_request r JOIN aidexa_people.person p USING(subject) ORDER BY (r.status=\'pending\') DESC,r.created_at DESC LIMIT 1000').fetchall()
    def reserved(self,c,sub):
        return c.execute("SELECT COALESCE(SUM(charged),0) AS n FROM aidexa_people.leave_request WHERE subject=%s AND status='approved'",(sub,)).fetchone()['n']
    def create(self,sub,ident,d):
        ident=uuid(ident); v,a,b,n=request_values(d)
        with self.store.tx() as c:
            self.store.lock(c,sub,v,staff=True)
            if not c.execute('SELECT 1 FROM aidexa_people.leave_balance WHERE subject=%s',(sub,)).fetchone(): raise Conflict('Önce doğrulanmış izin bakiyesi gerekli')
            if c.execute("SELECT 1 FROM aidexa_people.leave_request WHERE subject=%s AND status IN ('pending','approved','completed') AND starts<=%s AND ends>=%s LIMIT 1",(sub,b,a)).fetchone(): raise Conflict('Çakışan izin talebi mevcut')
            r=c.execute("INSERT INTO aidexa_people.leave_request(id,subject,starts,ends,requested,status) VALUES(%s,%s,%s,%s,%s,'pending') RETURNING id,version",(ident,sub,a,b,n)).fetchone()
            self.store.audit(c,sub,sub,'leave.request');self.store.bump(c,sub);return r
    def decide(self,actor,sub,ident,d,owner=False):
        ident=uuid(ident);v,act,n=decision_values(d)
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True)
            r=c.execute('SELECT * FROM aidexa_people.leave_request WHERE id=%s AND subject=%s FOR UPDATE',(ident,sub)).fetchone()
            if not r: raise Missing('İzin talebi bulunamadı')
            if r['version']!=v: raise Conflict('Talep güncellendi')
            status=transition(r['status'],act,owner)
            if act=='approve':
                if r['starts']<today(): raise Conflict('Geçmiş başlangıç tarihli talep onaylanamaz')
                if n>(r['ends']-r['starts']).days+1: raise Invalid('Onaylanan gün tarih aralığını aşamaz')
                balance=c.execute('SELECT * FROM aidexa_people.leave_balance WHERE subject=%s FOR UPDATE',(sub,)).fetchone()
                if not balance or n>available(balance,self.reserved(c,sub)): raise Conflict('Kullanılabilir izin bakiyesi yetersiz')
            if act=='complete':
                if r['ends']>=today(): raise Conflict('İzin bitiş gününden sonra tamamlanabilir')
                balance=c.execute('SELECT * FROM aidexa_people.leave_balance WHERE subject=%s FOR UPDATE',(sub,)).fetchone()
                if not balance or r['charged']>balance['carry']+balance['earned']-balance['used']: raise Conflict('İzin bakiyesi yetersiz')
                c.execute('UPDATE aidexa_people.leave_balance SET used=used+%s,as_of=%s WHERE subject=%s',(r['charged'],today(),sub))
            out=c.execute('UPDATE aidexa_people.leave_request SET status=%s,charged=COALESCE(%s,charged),version=version+1,updated_at=clock_timestamp() WHERE id=%s RETURNING id,status,version',(status,n,ident)).fetchone()
            self.store.audit(c,actor,sub,'leave.'+act);self.store.bump(c,sub);return out
