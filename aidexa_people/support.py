"""Private staff support queue. Unit routing is metadata; access remains admin-only until RBAC integration."""
from uuid import uuid4
from .domain import Invalid, Conflict, Missing, Forbidden, shape, text, version
from .db import uuid
from .ik_ayar import acik_mi
from .benim import topic
CATEGORIES=('hr','it','administration','other')
PRIORITIES=('normal','high','urgent')
STATES=('open','in_progress','waiting','resolved','closed','cancelled')
ACTIVE=STATES[:3]
OWNER={'comment':ACTIVE,'cancel':('open',),'close':('resolved',),'reopen':('resolved',)}
ADMIN={'comment':ACTIVE,'route':ACTIVE,'start':('open','waiting'),'wait':('in_progress',),'resolve':('in_progress','waiting')}
TARGET={'start':'in_progress','wait':'waiting','resolve':'resolved','close':'closed','reopen':'open','cancel':'cancelled'}

def choice(v,allowed):
    if not isinstance(v,str) or v not in allowed: raise Invalid('Geçersiz seçim')
    return v

def new_values(d):
    shape(d,('category','priority','title','description'),('topicId',))
    return choice(d['category'],CATEGORIES),choice(d['priority'],PRIORITIES),text(d['title'],180),text(d['description'],2000)

def command(d,state,admin):
    shape(d,('action','version','message'),('category','unitId','priority'))
    act=choice(d['action'],tuple(ADMIN if admin else OWNER)); ver=version(d['version']); msg=text(d['message'],2000,act in ('comment','resolve','wait','reopen'))
    if state not in (ADMIN if admin else OWNER)[act]: raise Conflict('Bu durumda işlem yapılamaz')
    if act=='route':
        if not {'category','unitId','priority'}<=d.keys(): raise Invalid('Yönlendirme bilgisi gerekli')
        routing=(choice(d['category'],CATEGORIES),uuid(d['unitId']) if d['unitId'] is not None else None,choice(d['priority'],PRIORITIES))
    else:
        if set(d)&{'category','unitId','priority'}: raise Invalid('Yönlendirme alanları yalnız yönlendirmede kullanılabilir')
        routing=None
    return act,ver,msg,('in_progress' if act=='comment' and not admin and state=='waiting' else TARGET.get(act,state)),routing

class Support:
    def __init__(self,store):self.store=store
    def _event(self,c,ident,actor,admin,act,msg,state):
        c.execute('INSERT INTO aidexa_people.support_event(id,ticket_id,actor,actor_role,action,message,status) VALUES(%s,%s,%s,%s,%s,%s,%s)',(uuid4(),ident,actor,'admin' if admin else 'owner',act,msg,state))
    def create(self,sub,ident,d):
        ident=uuid(ident); vals=new_values(d)
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True)
            acik_mi(c,'destek',vals[0])
            name,unit=topic(c,'support',d['topicId']) if d.get('topicId') else (None,None)  # konunun birimi talebi yönlendirir
            r=c.execute('INSERT INTO aidexa_people.support_ticket(id,subject,category,priority,title,description,topic,unit_id) VALUES(%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id,version,status',(ident,sub,*vals,name,unit)).fetchone()
            self._event(c,ident,sub,False,'created','','open');self.store.audit(c,sub,sub,'support.create');self.store.bump(c,sub);return r
    def list(self,actor,admin=False,page=1,status='',category=''):
        if type(page) is not int or not 1<=page<=10000: raise Invalid('Geçersiz sayfa')
        conditions=[];args=[]
        if not admin: conditions.append('t.subject=%s');args.append(actor)
        if status: conditions.append('t.status=%s');args.append(choice(status,STATES))
        if category: conditions.append('t.category=%s');args.append(choice(category,CATEGORIES))
        where=' WHERE '+' AND '.join(conditions) if conditions else ''
        fields='t.id,t.category,t.priority,t.title,t.status,t.version,t.created_at,t.updated_at,t.resolved_at,t.unit_id,u.name AS unit,t.topic'
        if admin: fields+=',t.description,t.subject,p.first_name,p.last_name'
        with self.store.tx() as c:
            if not admin:self.store.lock(c,actor,staff=True)
            rows=c.execute('SELECT '+fields+' FROM aidexa_people.support_ticket t JOIN aidexa_people.person p ON p.subject=t.subject LEFT JOIN aidexa_people.units u ON u.id=t.unit_id'+where+' ORDER BY t.updated_at DESC,t.id LIMIT 51 OFFSET %s',(*args,(page-1)*50)).fetchall()
            return {'items':rows[:50],'page':page,'hasMore':len(rows)>50}
    def detail(self,actor,ident,admin=False):
        ident=uuid(ident)
        with self.store.tx() as c:
            if not admin:self.store.lock(c,actor,staff=True)
            r=c.execute('SELECT t.*,u.name AS unit FROM aidexa_people.support_ticket t LEFT JOIN aidexa_people.units u ON u.id=t.unit_id WHERE t.id=%s'+('' if admin else ' AND t.subject=%s'),(ident,) if admin else (ident,actor)).fetchone()
            if not r:raise Missing('Talep bulunamadı')
            # Owner sees role, not the internal identity of support staff.
            fields='action,message,status,actor_role,created_at'+(',actor' if admin else '')
            r['history']=c.execute('SELECT '+fields+' FROM aidexa_people.support_event WHERE ticket_id=%s ORDER BY created_at,id',(ident,)).fetchall()
            if not admin:r.pop('subject',None)
            return r
    def change(self,actor,ident,d,admin=False):
        ident=uuid(ident)
        with self.store.tx() as c:
            # Lock person before ticket, consistently with create and list.
            owner=c.execute('SELECT subject FROM aidexa_people.support_ticket WHERE id=%s'+('' if admin else ' AND subject=%s'),(ident,) if admin else (ident,actor)).fetchone()
            if not owner:raise Missing('Talep bulunamadı')
            sub=owner['subject'];self.store.lock(c,sub,staff=True)
            old=c.execute('SELECT * FROM aidexa_people.support_ticket WHERE id=%s FOR UPDATE',(ident,)).fetchone()
            act,ver,msg,state,routing=command(d,old['status'],admin)
            if old['version']!=ver:raise Conflict('Talep değişti; yeniden yükleyin')
            cat,unit,priority=routing or (old['category'],old['unit_id'],old['priority'])
            if routing and unit and not c.execute('SELECT 1 FROM aidexa_people.units WHERE id=%s AND active',(unit,)).fetchone():raise Invalid('Aktif birim seçin')
            r=c.execute("UPDATE aidexa_people.support_ticket SET status=%s,category=%s,unit_id=%s,priority=%s,version=version+1,updated_at=clock_timestamp(),resolved_at=CASE WHEN %s='resolved' THEN clock_timestamp() WHEN %s='closed' THEN resolved_at ELSE NULL END WHERE id=%s RETURNING id,status,version",(state,cat,unit,priority,state,state,ident)).fetchone()
            self._event(c,ident,actor,admin,act,msg,state);self.store.audit(c,actor,sub,'support.'+act);self.store.bump(c,sub);return r
    def snapshot(self,sub):
        with self.store.tx() as c:
            p=c.execute('SELECT account_type,active FROM aidexa_people.person WHERE subject=%s FOR SHARE',(sub,)).fetchone()
            if not p or p['account_type']!='staff' or not p['active']:return None
            return c.execute("SELECT count(*) FILTER(WHERE status IN ('open','in_progress','waiting')) AS active,count(*) FILTER(WHERE status='waiting') AS waiting,count(*) FILTER(WHERE status='resolved') AS resolved FROM aidexa_people.support_ticket WHERE subject=%s",(sub,)).fetchone()
