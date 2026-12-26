"""Staff social feed; private by default, explicit owner confirmation and HR approval."""
from datetime import timedelta
from .domain import *
from .db import uuid
from . import benim,tasks
from .ik_ayar import acik_mi

CATEGORIES={'birthday':'Doğum günü','marriage':'Evlilik / nişan','graduation':'Mezuniyet','school':'Okula başlangıç','military':'Askerlik','return':'Askerlik dönüşü','support':'Geçmiş olsun','condolence':'Başsağlığı','other':'Diğer yaşam haberi'}
REACTIONS={'congrats':'Tebrik ederim','support':'Geçmiş olsun','condolence':'Başınız sağ olsun'}

def reaction_for(category):
    return {'support':'support','condolence':'condolence'}.get(category,'congrats')

def news_fields(d,now=None):
    shape(d,('category','title','message','audience','starts','ends','consent'),('event',))
    if not isinstance(d['category'],str) or d['category'] not in CATEGORIES or d['audience'] not in ('all','unit'): raise Invalid('Kategori veya hedef kitle geçersiz')
    a,b=day(d['starts']),day(d['ends']); now=now or today()
    if a<now or a>now+timedelta(days=90) or not a<=b<=a+timedelta(days=30): raise Invalid('Yayın aralığı geçersiz (en fazla 31 takvim günü)')
    event=day(d['event']) if d.get('event') else None
    if event and abs((event-now).days)>366: raise Invalid('Olay tarihi bugünden en çok bir yıl uzak olabilir')
    return d['category'],text(d['title'],160),text(d['message'],1200),d['audience'],a,b,boolean(d['consent']),event

def transition(status,action,owner):
    actions={('consent','confirm',True):'pending',('consent','withdraw',True):'withdrawn',('pending','withdraw',True):'withdrawn',('published','withdraw',True):'withdrawn',('pending','publish',False):'published',('pending','reject',False):'rejected',('consent','withdraw',False):'withdrawn',('pending','withdraw',False):'withdrawn',('published','withdraw',False):'withdrawn'}
    if not isinstance(action,str) or (status,action,owner) not in actions: raise Conflict('Bu durumda işlem yapılamaz')
    return actions[status,action,owner]

def upcoming(rows,now=None):
    now=now or today(); result=[]
    for r in rows:
        if r['kind']=='service' and (not r['start_date'] or r['start_date']>=now): continue
        n=next_day(r['month'],r['day'],now)
        if r['kind']=='service' and n.year<=r['start_date'].year: n=occurrence(r['start_date'].year+1,r['month'],r['day'])
        delta=(n-now).days
        if 0<=delta<=30: result.append({'name':r['first_name']+' '+r['last_name'],'kind':r['kind'],'date':n.isoformat(),'remainingDays':delta})
    return sorted(result,key=lambda x:(x['remainingDays'],x['name'],x['kind']))

VISIBLE="n.status='published' AND n.starts<=%s AND n.ends>=%s AND p.active AND p.account_type='staff' AND (n.audience='all' OR (n.unit_id=%s AND p.unit_id=n.unit_id))"
class Social:
    def __init__(self,store): self.store=store
    def create(self,actor,sub,ident,d,owner):
        ident=uuid(ident); category,title,message,audience,a,b,consent,event=news_fields(d)
        if owner!=consent: raise Invalid('Personel onayı gerekli; İK yalnız onay taslağı oluşturabilir')
        with self.store.tx() as c:
            p=self.store.lock(c,sub,staff=True)
            acik_mi(c,'etkinlik',category)
            if audience=='unit' and not p['unit_id']: raise Invalid('Personelin birimi tanımlanmamış')
            c.execute("INSERT INTO aidexa_people.life_news(id,subject,category,title,message,audience,unit_id,starts,ends,status,consent_at,event_date) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,CASE WHEN %s THEN now() ELSE NULL END,%s)",(ident,sub,category,title,message,audience,p['unit_id'] if audience=='unit' else None,a,b,'pending' if owner else 'consent',consent,event))
            self.store.audit(c,actor,sub,'life_news.create'); return {'id':ident,'version':1}
    def decide(self,actor,ident,d,owner):
        ident=uuid(ident);shape(d,('version','action'));v=version(d['version'])
        with self.store.tx() as c:
            # HR review only; private family_day records are not queried here.
            r=c.execute('SELECT * FROM aidexa_people.life_news WHERE id=%s'+(' AND subject=%s' if owner else '')+' FOR UPDATE',(ident,actor) if owner else (ident,)).fetchone()
            if not r: raise Missing('Haber bulunamadı')
            if r['version']!=v: raise Conflict('Kayıt değişti')
            p=self.store.lock(c,r['subject'],staff=True); status=transition(r['status'],d['action'],owner)
            if status in ('pending','published') and (r['ends']<today() or (r['audience']=='unit' and p['unit_id']!=r['unit_id'])): raise Conflict('Yayın süresi veya birim değişti; yeni taslak gerekir')
            c.execute("UPDATE aidexa_people.life_news SET status=%s,version=version+1,consent_at=CASE WHEN %s THEN now() ELSE consent_at END,approved_at=CASE WHEN %s THEN now() ELSE approved_at END WHERE id=%s",(status,status=='pending',status=='published',ident));self.store.audit(c,actor,r['subject'],'life_news.'+status);return {'version':v+1,'status':status}
    def submissions(self,sub=None):
        with self.store.tx() as c:
            if sub is not None: self.store.lock(c,sub,staff=True)
            return c.execute('SELECT n.*,p.first_name,p.last_name FROM aidexa_people.life_news n JOIN aidexa_people.person p ON p.subject=n.subject '+('WHERE n.subject=%s ' if sub is not None else '')+'ORDER BY n.created_at DESC LIMIT 200',(sub,) if sub is not None else ()).fetchall()
    def recognition(self,actor,sub,ident,d):
        ident=uuid(ident);shape(d,('title','message'),('date',));on=day(d['date']) if d.get('date') else None
        if on and on>today(): raise Invalid('Takdir tarihi gelecekte olamaz')
        title=text(d['title'],160);message=text(d['message'],1200)
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True);c.execute('INSERT INTO aidexa_people.recognition(id,subject,title,message,given_on) VALUES(%s,%s,%s,%s,%s)',(ident,sub,title,message,on));self.store.audit(c,actor,sub,'recognition.create');return {'id':ident,'version':1}
    def revoke(self,actor,ident,d):
        ident=uuid(ident);shape(d,('version',));v=version(d['version'])
        with self.store.tx() as c:
            r=c.execute('UPDATE aidexa_people.recognition SET active=false,version=version+1 WHERE id=%s AND version=%s AND active RETURNING subject',(ident,v)).fetchone()
            if not r: raise Conflict('Takdir kaydı değişti veya kaldırıldı')
            self.store.audit(c,actor,r['subject'],'recognition.revoke');return {'version':v+1}
    def recognitions(self):
        with self.store.tx() as c:return c.execute('SELECT r.*,p.first_name,p.last_name FROM aidexa_people.recognition r JOIN aidexa_people.person p ON p.subject=r.subject ORDER BY r.created_at DESC LIMIT 200').fetchall()
    def snapshot(self,sub):
        with self.store.tx() as c:
            p=c.execute('SELECT * FROM aidexa_people.person WHERE subject=%s FOR SHARE',(sub,)).fetchone()
            if not p or not p['active'] or p['account_type']!='staff':return {'dates':[],'news':[],'recognition':[],'notifications':[],'unread':0}
            now=today(); args=(now,now,p['unit_id'])
            rows=c.execute("SELECT p.first_name,p.last_name,p.start_date,'self' AS kind,f.month,f.day FROM aidexa_people.person p JOIN aidexa_people.preference pr USING(subject) JOIN aidexa_people.family_day f USING(subject) WHERE p.active AND p.account_type='staff' AND p.subject<>%s AND f.kind='self' AND f.event='birth' AND pr.settings->'shareBirthday'='true'::jsonb UNION ALL SELECT p.first_name,p.last_name,p.start_date,'service',EXTRACT(MONTH FROM p.start_date)::int,EXTRACT(DAY FROM p.start_date)::int FROM aidexa_people.person p JOIN aidexa_people.preference pr USING(subject) WHERE p.active AND p.account_type='staff' AND p.subject<>%s AND p.start_date IS NOT NULL AND pr.settings->'shareService'='true'::jsonb",(sub,sub)).fetchall()
            news=c.execute('SELECT n.id,n.category,n.title,n.message,n.starts,n.ends,n.event_date,p.first_name,p.last_name,(n.subject=%s) AS own,r.kind AS reacted FROM aidexa_people.life_news n JOIN aidexa_people.person p ON p.subject=n.subject LEFT JOIN aidexa_people.life_reaction r ON r.news_id=n.id AND r.sender=%s WHERE '+VISIBLE+' ORDER BY n.starts DESC,n.created_at DESC LIMIT 100',(sub,sub,*args)).fetchall()
            rec=c.execute('SELECT id,title,message,COALESCE(given_on::timestamptz,created_at) AS created_at FROM aidexa_people.recognition WHERE subject=%s AND active ORDER BY created_at DESC LIMIT 100',(sub,)).fetchall()
            # Notifications contain only generic notice text; personal content remains in scoped feed.
            notices=[{'key':'recognition:'+str(r['id']),'text':'Yeni kurumsal takdir kaydı','date':r['created_at']} for r in rec]
            reactions=c.execute("SELECT r.news_id,r.sender,r.kind,r.message,r.created_at,s.first_name,s.last_name FROM aidexa_people.life_reaction r JOIN aidexa_people.person s ON s.subject=r.sender JOIN aidexa_people.life_news n ON n.id=r.news_id WHERE n.subject=%s AND n.status='published' ORDER BY r.created_at DESC LIMIT 100",(sub,)).fetchall()
            import hashlib
            own_news=c.execute("SELECT id,status,version,created_at,approved_at FROM aidexa_people.life_news WHERE subject=%s AND status IN ('consent','published','rejected') ORDER BY created_at DESC LIMIT 100",(sub,)).fetchall()
            notices.extend({'key':'news:'+str(r['id'])+':'+str(r['version']),'text':{'consent':'Onayınızı bekleyen yaşam haberi','published':'Yaşam haberiniz yayımlandı','rejected':'Yaşam haberiniz yayımlanmadı'}[r['status']],'date':r['approved_at'] or r['created_at']} for r in own_news)
            notices.extend({'key':'reaction:'+hashlib.sha256((str(r['news_id'])+':'+r['sender']).encode()).hexdigest(),'text':REACTIONS[r['kind']],'date':r['created_at'],**({'body':r['message'],'sender':(r['first_name']+' '+r['last_name']).strip()} if r['message'] else {})} for r in reactions)
            notices.extend(tasks.notices(c,sub))  # EXA-109
            notices.extend(benim.announcements(c,benim.chain(c,sub),now))  # EXA-121: yayındaki, kişinin birimini hedefleyen duyurular
            read={r['item_key'] for r in c.execute('SELECT item_key FROM aidexa_people.social_read WHERE subject=%s',(sub,)).fetchall()}
            for n in notices:n['read']=n['key'] in read
            notices.sort(key=lambda n:n['date'],reverse=True)
            return {'dates':upcoming(rows,now),'news':news,'recognition':rec,'notifications':notices,'unread':sum(not n['read'] for n in notices),'openTasks':tasks.open_count(c,sub)}
    def react(self,sub,ident,d):
        ident=uuid(ident);shape(d,('kind',),('message',));kind=d['kind'];message=text(d['message'],300) if d.get('message') else None
        with self.store.tx() as c:
            p=self.store.lock(c,sub,staff=True);now=today()
            r=c.execute('SELECT n.subject,n.category FROM aidexa_people.life_news n JOIN aidexa_people.person p ON p.subject=n.subject WHERE n.id=%s AND '+VISIBLE+' FOR SHARE OF n',(ident,now,now,p['unit_id'])).fetchone()
            if not r or r['subject']==sub:raise Missing('Haber bulunamadı')
            if kind!=reaction_for(r['category']):raise Invalid('Bu haber için mesaj türü geçersiz')
            c.execute('INSERT INTO aidexa_people.life_reaction(news_id,sender,kind,message) VALUES(%s,%s,%s,%s) ON CONFLICT DO NOTHING',(ident,sub,kind,message));return {'ok':True}
    def mark_read(self,sub,d):
        shape(d,('key',));key=text(d['key'],100)
        if key not in {n['key'] for n in self.snapshot(sub)['notifications']}: raise Missing('Bildirim bulunamadı')
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True);c.execute('INSERT INTO aidexa_people.social_read(subject,item_key) VALUES(%s,%s) ON CONFLICT DO NOTHING',(sub,key));return {'ok':True}
