"""EXA-121 (iş 85): İK hatırlatmaları, okundu işareti, kişiye özel portal bildirimi tercihi ve kişinin kendi hedef ilerlemesi.

Hatırlatma saklanmaz, her istekte kayıtlardan hesaplanır; yalnız okundu anahtarı ve tercih yazılır. Anahtar aşamayı da taşır: 30 gün kala
okunan hatırlatma 7 gün kala yeniden okunmamış olur. E-posta ve mobil gönderim yoktur. Onay bekleyen talepler tercihten ve sessiz saatten etkilenmez.
"""
from datetime import datetime,timedelta
from .db import uuid
from .domain import *
from .benim import chain

KINDS={'completed':None,'probation':'30-7-0','isg':'30-7-0','contract':'30-7-0'}  # tür -> varsayılan zamanlama (None: olay anında)
LEADS={'30-7-0':(30,7,0),'7-1':(7,1),'1':(1,)}
QUIET=(22,7)  # prototipteki aralık
DEFAULT={'portal':{k:True for k in KINDS},'lead':{k:v for k,v in KINDS.items() if v},'quiet':True}
OVERDUE=30  # süresi dolmuş kayıt en çok bu kadar gün daha hatırlatılır


def preference_values(d):
    shape(d,('version','portal','lead','quiet'));shape(d['portal'],tuple(KINDS));shape(d['lead'],tuple(DEFAULT['lead']))
    if any(not isinstance(v,str) or v not in LEADS for v in d['lead'].values()): raise Invalid('Zamanlama seçimi geçersiz')
    return {'portal':{k:boolean(v) for k,v in d['portal'].items()},'lead':dict(d['lead']),'quiet':boolean(d['quiet'])}

def quiet_now(s,at=None):
    h=(at or datetime.now(TZ)).hour
    return s['quiet'] and (h>=QUIET[0] or h<QUIET[1])

def stage(lead,left):
    """Kalan güne göre içinde bulunulan aşama; henüz erkense None. 0 aşaması olmayan zamanlamada bitiş gününden sonra hatırlatma kalmaz."""
    steps=LEADS[lead]
    if left<0: return 0 if 0 in steps and left>=-OVERDUE else None
    return min((x for x in steps if left<=x),default=None)

def reminders(c,s,now=None):
    now=now or today();out=[];name=lambda r:(r['first_name']+' '+r['last_name']).strip()
    if s['portal']['completed']:
        for r in c.execute("SELECT r.id,r.subject,r.starts,r.ends,t.name AS leave,p.first_name,p.last_name FROM aidexa_people.leave_request r JOIN aidexa_people.leave_type t ON t.code=r.kind JOIN aidexa_people.person p ON p.subject=r.subject WHERE r.status='approved' AND r.ends<%s ORDER BY r.ends LIMIT 500",(now,)).fetchall():
            out.append({'key':'completed:'+str(r['id']),'kind':'completed','ref':str(r['id']),'subject':r['subject'],'name':name(r),'title':r['leave'],'starts':r['starts'],'date':r['ends'],'left':(r['ends']-now).days})
    def add(kind,rows):
        for r in rows:
            left=(r['due']-now).days;k=stage(s['lead'][kind],left)
            if k is not None: out.append({'key':f"{kind}:{r['ref']}:{r['due'].isoformat()}:{k}"[:200],'kind':kind,'ref':str(r['ref']),'subject':r['subject'],'name':name(r),'title':r['title'],'date':r['due'],'left':left})
    people="FROM aidexa_people.person p JOIN aidexa_people.person_detail d ON d.subject=p.subject WHERE p.active AND p.account_type='staff' AND d.{0} BETWEEN %s AND %s ORDER BY d.{0},p.subject LIMIT 1000"
    span=(now-timedelta(days=OVERDUE),now+timedelta(days=30))
    if s['portal']['probation']: add('probation',c.execute("SELECT p.subject,md5(p.subject) AS ref,p.first_name,p.last_name,'' AS title,d.probation_end AS due "+people.format('probation_end'),span).fetchall())
    if s['portal']['contract']: add('contract',c.execute("SELECT p.subject,md5(p.subject) AS ref,p.first_name,p.last_name,'' AS title,d.contract_end AS due "+people.format('contract_end'),span).fetchall())
    if s['portal']['isg']:
        add('isg',c.execute("""SELECT * FROM (SELECT DISTINCT ON (r.subject,r.training_id) r.subject,r.id::text AS ref,p.first_name,p.last_name,t.name AS title,r.expires AS due
          FROM aidexa_people.learning_record r JOIN aidexa_people.person p ON p.subject=r.subject AND p.active AND p.account_type='staff' JOIN aidexa_people.trainings t ON t.id=r.training_id
          WHERE r.active AND r.status='completed' AND r.training_id IN (SELECT COALESCE(t2.merged_into,t2.id) FROM aidexa_people.hr_record h JOIN aidexa_people.trainings t2 ON t2.id=(h.data->>'kid')::uuid WHERE h.kind='egturu' AND (h.data->>'aktif')::boolean)
          ORDER BY r.subject,r.training_id,r.completed DESC,r.updated_at DESC,r.id) x WHERE due BETWEEN %s AND %s ORDER BY due,subject LIMIT 1000""",span).fetchall())
    return out


class Reminders:
    def __init__(self,store): self.store=store
    def _own(self,c,sub):
        r=c.execute('SELECT settings,version FROM aidexa_people.notification_preference WHERE subject=%s',(sub,)).fetchone()
        s=r['settings'] if r else {}
        return {'portal':{**DEFAULT['portal'],**s.get('portal',{})},'lead':{**DEFAULT['lead'],**s.get('lead',{})},'quiet':s.get('quiet',True)},r['version'] if r else None
    def listing(self,sub):
        with self.store.tx() as c:
            s,v=self._own(c,sub);items=reminders(c,s)
            read={r['item_key'] for r in c.execute('SELECT item_key FROM aidexa_people.reminder_read WHERE subject=%s',(sub,)).fetchall()}
            linked=c.execute("SELECT 1 FROM aidexa_people.person WHERE subject=%s AND active",(sub,)).fetchone() is not None
        for i in items: i['read']=i['key'] in read
        return {'items':items,'unread':sum(not i['read'] for i in items),'quietNow':quiet_now(s),'preferences':dict(s,version=v),'defaults':DEFAULT,'linked':linked}
    def mark(self,sub,d):
        shape(d,('keys','read'));keys=d['keys'];on=boolean(d['read'])
        if not isinstance(keys,list) or not 1<=len(keys)<=2000: raise Invalid('Hatırlatma seçimi geçersiz')
        keys=list(dict.fromkeys(text(k,200) for k in keys))
        with self.store.tx() as c:
            self.store.lock(c,sub)
            if on:
                known={i['key'] for i in reminders(c,self._own(c,sub)[0])}
                if set(keys)-known: raise Missing('Hatırlatma bulunamadı; listeyi yenileyin')
                for k in keys: c.execute('INSERT INTO aidexa_people.reminder_read(subject,item_key) VALUES(%s,%s) ON CONFLICT DO NOTHING',(sub,k))
            else: c.execute('DELETE FROM aidexa_people.reminder_read WHERE subject=%s AND item_key=ANY(%s)',(sub,keys))
        return {'ok':True}
    def put_preferences(self,sub,d):
        from psycopg.types.json import Jsonb
        s=preference_values(d)
        with self.store.tx() as c:
            self.store.lock(c,sub);_,v=self._own(c,sub)
            if v!=(version(d['version']) if d['version'] is not None else None): raise Conflict('Tercihler başka bir oturumda değişti. Güncel bilgiyi yeniden alın')
            r=c.execute('INSERT INTO aidexa_people.notification_preference(subject,settings) VALUES(%s,%s) ON CONFLICT(subject) DO UPDATE SET settings=EXCLUDED.settings,version=aidexa_people.notification_preference.version+1,updated_at=clock_timestamp() RETURNING version',(sub,Jsonb(s))).fetchone()
            self.store.audit(c,sub,sub,'notification.preference')
        return {'version':r['version']}


class Goals:
    def __init__(self,store): self.store=store
    def _mine(self,c,sub):
        """Performans ekranındaki hedeflerden kişiyi kapsayanlar: herkese, birim zincirine ya da zincirdeki lokasyona verilenler."""
        units=chain(c,sub);rows=c.execute("SELECT h.id,h.data,k.data AS cat FROM aidexa_people.hr_record h JOIN aidexa_people.hr_record k ON k.kind='hkategori' AND k.id=(h.data->>'kat')::uuid WHERE h.kind='hedef' ORDER BY h.created_at,h.id").fetchall()
        return [r for r in rows if r['cat']['aktif'] and (r['cat']['tur']=='all' or r['data']['birim'] in units)]
    def mine(self,sub):
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True);own={r['goal']:r for r in c.execute('SELECT DISTINCT ON (goal) goal,id,progress,note,created_at FROM aidexa_people.goal_progress WHERE subject=%s ORDER BY goal,id DESC',(sub,)).fetchall()}
            t=c.execute("SELECT data FROM aidexa_people.hr_record WHERE kind='donem' ORDER BY (data->>'durum'='Açık') DESC,data->>'bas' DESC LIMIT 1").fetchone();out=[]
            for r in self._mine(c,sub):
                d,p=r['data'],own.get(r['id'])
                out.append({'id':str(r['id']),'name':d['ad'],'detail':d['acik'],'type':d['tip'],'weight':d['ag'],'actual':d['gercek'],'progress':p['progress'] if p else d['il'],'note':p['note'] if p else '','updatedAt':p['created_at'] if p else None,'version':p['id'] if p else None})
        return {'items':out,'period':t['data']['ad'] if t else None}
    def update(self,sub,ident,d):
        """Ortak hedef kaydı değişmez; kişinin bildirimi ayrı satır olarak eklenir, öncekiler durur."""
        shape(d,('version','progress','note'));ident=uuid(ident);n=d['progress'];note=text(d['note'],300)
        if type(n) is not int or not 0<=n<=100: raise Invalid('İlerleme 0 ile 100 arasında tam sayı olmalı')
        if len(note)<10: raise Invalid('En az 10 karakterlik not yazın')
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True)
            if not any(r['id']==ident for r in self._mine(c,sub)): raise Missing('Hedef bulunamadı')
            old=c.execute('SELECT MAX(id) AS id FROM aidexa_people.goal_progress WHERE subject=%s AND goal=%s',(sub,ident)).fetchone()['id']
            if old!=(version(d['version']) if d['version'] is not None else None): raise Conflict('Hedef ilerlemesi değişti. Güncel bilgiyi yeniden alın')
            r=c.execute('INSERT INTO aidexa_people.goal_progress(subject,goal,progress,note) VALUES(%s,%s,%s,%s) RETURNING id',(sub,ident,n,note)).fetchone();self.store.audit(c,sub,sub,'goal.progress')
        return {'version':r['id']}
