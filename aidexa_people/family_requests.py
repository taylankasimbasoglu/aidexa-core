"""EXA-101 (kullanıcı kararı 24.12.2026): personelin aile bilgisi değişikliği İK onayından geçer.

Personel ekler, değiştirir ya da siler: kayıt değişmez, bekleyen talep oluşur. İK onaylarsa kayda işlenir, reddederse
kayıt aynen kalır. İK'nın kendi girdiği kayıtları (source='hr', A-60) personel talep yoluyla da değiştiremez.
Aynı kayıt için tek bekleyen talep olur; yeni değişiklik bekleyen talebin yerine geçer.
"""
from .db import uuid
from .domain import *
from .ik_erisim import KENDI_TALEBI

ALAN='id,family_id,action,name,kind,event,year,month,day,status,note,version,created_at,decided_at'
TABLO='aidexa_people.family_request'


def disa(r):
    return dict(r,id=str(r['id']),family_id=str(r['family_id']),kindName=family_label(r['kind'],r['event']),created_at=r['created_at'].isoformat(),
                decided_at=r['decided_at'].isoformat() if r['decided_at'] else None)


class FamilyRequests:
    def __init__(self,store): self.store=store
    def _own(self,c,sub,ident):
        """Mevcut kayıt: başkasınınsa yokmuş gibi davranılır; İK kaydıysa değiştirilemez."""
        r=c.execute('SELECT subject,name,kind,event,year,month,day,source FROM aidexa_people.family_day WHERE id=%s',(ident,)).fetchone()
        if r and r['subject']!=sub: raise Missing('Özel gün bulunamadı')
        if r and r['source']=='hr': raise Forbidden('İK kaydı personel tarafından değiştirilemez')
        return r
    def _put(self,c,sub,ident,action,vals):
        old=c.execute(f"SELECT id,subject FROM {TABLO} WHERE family_id=%s AND status='pending' FOR UPDATE",(ident,)).fetchone()
        if old and old['subject']!=sub: raise Missing('Özel gün bulunamadı')
        if old:
            c.execute(f'UPDATE {TABLO} SET action=%s,name=%s,kind=%s,event=%s,year=%s,month=%s,day=%s,version=version+1,created_at=clock_timestamp() WHERE id=%s',(action,*vals,old['id']));rid=old['id']
        else:
            from uuid import uuid4
            rid=uuid4();c.execute(f'INSERT INTO {TABLO}(id,subject,family_id,action,name,kind,event,year,month,day) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',(rid,sub,ident,action,*vals))
        self.store.audit(c,sub,sub,'family.request_'+action)
        return {'id':str(ident),'requestId':str(rid),'status':'pending','version':self.store.bump(c,sub)}
    def propose(self,sub,ident,d):
        shape(d,('version','record'));vals=family(d['record']);ident=uuid(ident)
        with self.store.tx() as c:
            self.store.lock(c,sub,d['version'],staff=True)
            return self._put(c,sub,ident,'update' if self._own(c,sub,ident) else 'add',vals)
    def propose_delete(self,sub,ident,d):
        shape(d,('version',));ident=uuid(ident)
        with self.store.tx() as c:
            self.store.lock(c,sub,d['version'],staff=True);r=self._own(c,sub,ident)
            if not r: raise Missing('Özel gün bulunamadı')
            return self._put(c,sub,ident,'delete',(r['name'],r['kind'],r['event'],r['year'],r['month'],r['day']))
    def withdraw(self,sub,rid,d):
        shape(d,('version',));rid=uuid(rid)
        with self.store.tx() as c:
            self.store.lock(c,sub,d['version'],staff=True)
            if not c.execute(f"UPDATE {TABLO} SET status='withdrawn',version=version+1,decided_at=clock_timestamp() WHERE id=%s AND subject=%s AND status='pending' RETURNING id",(rid,sub)).fetchone(): raise Missing('Bekleyen talep bulunamadı')
            self.store.audit(c,sub,sub,'family.request_withdraw');return {'version':self.store.bump(c,sub)}
    def mine(self,sub):
        """Bekleyenler ve son 30 günde sonuçlananlar; geri çekilenler gösterilmez."""
        with self.store.tx() as c:
            rows=c.execute(f"SELECT {ALAN} FROM {TABLO} WHERE subject=%s AND (status='pending' OR (status IN ('approved','rejected') AND decided_at>clock_timestamp()-interval '30 days')) ORDER BY created_at DESC LIMIT 50",(sub,)).fetchall()
        return [disa(r) for r in rows]
    def pending(self):
        alan=','.join('r.'+x for x in ALAN.split(','))
        with self.store.tx() as c:
            rows=c.execute(f"SELECT {alan},r.subject,p.first_name,p.last_name,p.registry_no,f.name AS old_name,f.kind AS old_kind,f.event AS old_event,f.year AS old_year,f.month AS old_month,f.day AS old_day FROM {TABLO} r JOIN aidexa_people.person p ON p.subject=r.subject LEFT JOIN aidexa_people.family_day f ON f.id=r.family_id WHERE r.status='pending' AND p.active ORDER BY r.created_at LIMIT 500").fetchall()
        return {'items':[disa(r) for r in rows]}
    def decide(self,actor,rid,d,own=True):
        # own=False: İK yöneticisi kendi talebini sonuçlandıramaz (EXA-121).
        shape(d,('version','action','note'));v=version(d['version']);rid=uuid(rid);note=text(d['note'],300) if d['note'] else ''
        if d['action'] not in ('approve','reject'): raise Invalid('Geçersiz işlem')
        with self.store.tx() as c:
            # Kilit sırası personel yollarıyla aynıdır: önce kişi, sonra talep.
            r=c.execute(f'SELECT subject FROM {TABLO} WHERE id=%s',(rid,)).fetchone()
            if not r: raise Missing('Talep bulunamadı')
            sub=r['subject']
            if not own and sub==actor: raise Forbidden(KENDI_TALEBI)
            self.store.lock(c,sub)
            r=c.execute(f'SELECT * FROM {TABLO} WHERE id=%s FOR UPDATE',(rid,)).fetchone()
            if r['status']!='pending' or r['version']!=v: raise Conflict('Talep güncellendi')
            if d['action']=='approve':
                if self._own_hr(c,r['family_id']): raise Conflict('Bu kayıt artık İK kaydı; talep yalnız reddedilebilir')
                if r['action']=='delete': c.execute('DELETE FROM aidexa_people.family_day WHERE id=%s AND subject=%s',(r['family_id'],sub))
                elif not c.execute("INSERT INTO aidexa_people.family_day(id,subject,name,kind,event,year,month,day,source) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,'self') ON CONFLICT(id) DO UPDATE SET name=EXCLUDED.name,kind=EXCLUDED.kind,event=EXCLUDED.event,year=EXCLUDED.year,month=EXCLUDED.month,day=EXCLUDED.day WHERE aidexa_people.family_day.subject=EXCLUDED.subject RETURNING id",(r['family_id'],sub,r['name'],r['kind'],r['event'],r['year'],r['month'],r['day'])).fetchone(): raise Conflict('Kayıt başka bir personele ait')
            status='approved' if d['action']=='approve' else 'rejected'
            c.execute(f'UPDATE {TABLO} SET status=%s,note=%s,version=version+1,decided_at=clock_timestamp(),decided_by=%s WHERE id=%s',(status,note,actor,rid))
            self.store.audit(c,actor,sub,'family.request_'+d['action']);self.store.bump(c,sub);return {'id':str(rid),'status':status}
    def _own_hr(self,c,ident):
        return c.execute("SELECT 1 FROM aidexa_people.family_day WHERE id=%s AND source='hr'",(ident,)).fetchone()
