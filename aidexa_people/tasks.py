"""EXA-109 (kullanıcı kararı 25.12.2026): Görevler. Her aktif personel kendine ve diğer aktif personele görev verebilir.

Kişi kimliği tarayıcıya verilmez; kişi seçimi özet anahtarla yapılır. Bildirim genel metindir, görev içeriği taşımaz.
"""
import hashlib
from .db import gecmis_kimligi,uuid
from .domain import *

PRIORITY=('normal','high','urgent')
# işlem: (yapabilen, geçerli durumlar, yeni durum)
# blocked (Takılı) ve review (Onay bekliyor) yeni Görevler'den kalabilir; yeni ekran kapatılınca görev burada kilitli kalmasın.
OPEN=('new','doing','blocked','review')
ACTIONS={'start':('assignee',('new','blocked','review'),'doing'),'finish':('assignee',OPEN,'done'),'reopen':('assignee',('done',),'doing'),'cancel':('creator',OPEN,'cancelled')}
OPEN_LIMIT=200  # bir kişinin verdiği açık görev sayısı


def key(sub): return hashlib.sha256(('task:'+sub).encode()).hexdigest()


def lines(v):
    """Açıklama birden çok satır olabilir; satır sonu dışındaki denetim karakterleri kabul edilmez."""
    if not isinstance(v,str): raise Invalid('Geçersiz metin')
    v='\n'.join(text(x,1000,False) for x in v.replace('\r\n','\n').split('\n')).strip()
    if len(v)>1000: raise Invalid('Açıklama en çok 1000 karakter olabilir')
    return v


def new_values(d,now=None):
    shape(d,('to','title','description','due','priority'));now=now or today()
    if d['to'] is not None and (not isinstance(d['to'],str) or len(d['to'])!=64): raise Invalid('Görevin verileceği kişiyi seçin')
    if not isinstance(d['title'],str) or not d['title'].strip(): raise Invalid('Görev başlığını yazın')
    if d['priority'] not in PRIORITY: raise Invalid('Önceliği seçin')
    due=day(d['due']) if d['due'] is not None else None
    if due and due<now: raise Invalid('Son tarih geçmişte olamaz')
    return d['to'],text(d['title'],160),lines(d['description']),due,d['priority']


def notices(c,sub):
    """Bildirim listesine eklenecek genel metinler: bana verilen açık görevler ve verdiğim tamamlanan görevler."""
    rows=c.execute("SELECT id,assignee,status,version,created_at,updated_at FROM aidexa_people.staff_task WHERE creator IS DISTINCT FROM assignee AND ((assignee=%s AND status=ANY(%s)) OR (creator=%s AND status='done')) ORDER BY updated_at DESC LIMIT 100",(sub,list(OPEN),sub)).fetchall()
    return [{'key':f"task:{r['id']}:new",'text':'Size yeni bir görev verildi','date':r['created_at']} if r['assignee']==sub else
            {'key':f"task:{r['id']}:done:{r['version']}",'text':'Verdiğiniz bir görev tamamlandı','date':r['updated_at']} for r in rows]


def open_count(c,sub):
    return c.execute("SELECT count(*) AS n FROM aidexa_people.staff_task WHERE assignee=%s AND status=ANY(%s)",(sub,list(OPEN))).fetchone()['n']


class Tasks:
    def __init__(self,store): self.store=store
    def people(self,sub):
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True)
            rows=c.execute("SELECT p.subject,p.first_name,p.last_name,u.name AS unit FROM aidexa_people.person p LEFT JOIN aidexa_people.units u ON u.id=p.unit_id WHERE p.active AND p.account_type='staff' AND p.subject<>%s ORDER BY p.first_name,p.last_name LIMIT 5000",(sub,)).fetchall()
        return {'items':[{'key':key(r['subject']),'name':r['first_name']+' '+r['last_name'],'unit':r['unit'] or ''} for r in rows]}
    def listing(self,sub):
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True)
            q="SELECT t.id,t.title,t.description,t.due,t.priority,t.status,t.note,t.version,t.created_at,t.updated_at,(t.creator=t.assignee) AS own,p.first_name,p.last_name FROM aidexa_people.staff_task t LEFT JOIN aidexa_people.person p ON p.subject={other} WHERE t.{me}=%s AND t.status<>'cancelled'{extra} ORDER BY (t.status='done'),CASE WHEN t.status<>'done' THEN t.due END NULLS LAST,t.updated_at DESC LIMIT 300"
            mine=c.execute(q.format(other='t.creator',me='assignee',extra=''),(sub,)).fetchall()
            given=c.execute(q.format(other='t.assignee',me='creator',extra=' AND t.assignee<>t.creator'),(sub,)).fetchall()
        now=today()
        def out(r): return {'id':str(r['id']),'title':r['title'],'description':r['description'],'due':r['due'],'daysLeft':(r['due']-now).days if r['due'] else None,'priority':r['priority'],'status':r['status'],'note':r['note'],'version':r['version'],'created':r['created_at'],'own':bool(r['own']),'person':' '.join(filter(None,(r['first_name'],r['last_name'])))}
        return {'mine':[out(r) for r in mine],'given':[out(r) for r in given]}
    def create(self,sub,ident,d):
        ident=uuid(ident);to,title,description,due,priority=new_values(d)
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True);target=sub
            if to is not None:
                target=next((r['subject'] for r in c.execute("SELECT subject FROM aidexa_people.person WHERE active AND account_type='staff'").fetchall() if key(r['subject'])==to),None)
                if target is None: raise Missing('Seçilen personel bulunamadı')
            if c.execute("SELECT count(*) AS n FROM aidexa_people.staff_task WHERE creator=%s AND status=ANY(%s)",(sub,list(OPEN))).fetchone()['n']>=OPEN_LIMIT: raise Conflict('Çok sayıda açık göreviniz var; önce birkaçını tamamlayın')
            c.execute('INSERT INTO aidexa_people.staff_task(id,assignee,creator,title,description,due,priority) VALUES(%s,%s,%s,%s,%s,%s,%s)',(ident,target,sub,title,description,due,priority))
            self.store.audit(c,sub,target,'task.create');return {'id':str(ident),'version':1}
    def act(self,sub,ident,d):
        shape(d,('version','action','note'));v=version(d['version']);ident=uuid(ident)
        if not isinstance(d['action'],str) or d['action'] not in ACTIONS: raise Invalid('Geçersiz işlem')
        who,allowed,status=ACTIONS[d['action']]
        if d['note'] is not None and d['action']!='finish': raise Invalid('Not yalnız görevi tamamlarken yazılır')
        note=text(d['note'],500) if d['note'] else ''
        from .onboarding import task_changed,task_plan  # EXA-121: işe başlatma adımına bağlı görev
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True);link=task_plan(c,ident)
            r=c.execute(f'SELECT assignee,status,version FROM aidexa_people.staff_task WHERE id=%s AND {who}=%s FOR UPDATE',(ident,sub)).fetchone()
            if not r: raise Missing('Görev bulunamadı')
            if r['version']!=v or r['status'] not in allowed: raise Conflict('Görev güncellendi. Liste yenilendi, tekrar deneyin.')
            gecmis_kimligi(c,sub)
            c.execute('UPDATE aidexa_people.staff_task SET status=%s,note=%s,version=version+1,updated_at=clock_timestamp() WHERE id=%s',(status,note,ident))
            task_changed(c,self.store,sub,link,status)
            self.store.audit(c,sub,r['assignee'],'task.'+d['action']);return {'id':str(ident),'status':status,'version':v+1}
