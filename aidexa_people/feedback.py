"""Staff feedback and aggregate-only survey responses. No promise of network-level anonymity."""
import json
from uuid import uuid4
from .domain import Invalid, Conflict, Missing, shape, text, boolean, version, day, today
from .db import uuid
from .support import choice
from .benim import topic
CATEGORIES=('suggestion','expectation','complaint','other')
STATES=('new','reviewing','action','closed')
TRANSITIONS={'new':('reviewing',),'reviewing':('action','closed'),'action':('reviewing','closed'),'closed':()}
MIN_PARTICIPANTS=5

def paragraph(v,limit=2000):
    if not isinstance(v,str):raise Invalid('Geçersiz metin')
    v=v.replace('\r\n','\n').replace('\r','\n').strip()
    if not v or len(v)>limit or any(ord(c)<32 and c not in '\n\t' for c in v):raise Invalid('Geçersiz metin uzunluğu veya karakter')
    return v

def feedback_values(d):
    shape(d,('category','title','message','anonymous'),('topicId',))
    return choice(d['category'],CATEGORIES),text(d['title'],180),paragraph(d['message']),boolean(d['anonymous'])

def feedback_change(d,state):
    shape(d,('status','version','note'))
    target=choice(d['status'],STATES); ver=version(d['version']);note=paragraph(d['note'])
    if target not in TRANSITIONS[state]:raise Conflict('Geçersiz durum geçişi')
    return target,ver,note

def survey_values(d):
    shape(d,('title','questions','startsOn','endsOn'))
    title=text(d['title'],180); q=d['questions']; start,end=day(d['startsOn']),day(d['endsOn'])
    if not isinstance(q,list) or not 1<=len(q)<=10:raise Invalid('1–10 soru gerekli')
    q=[text(x,300) for x in q]
    if len(set(x.casefold() for x in q))!=len(q):raise Invalid('Mükerrer soru')
    if end<start or (end-start).days>366:raise Invalid('Geçersiz anket süresi')
    return title,q,start,end

def ratings(d,n):
    shape(d,('ratings',)); r=d['ratings']
    if not isinstance(r,list) or len(r)!=n or any(type(x) is not int or not 1<=x<=5 for x in r):raise Invalid('Her soru için 1–5 arası puan gerekli')
    return r

def survey_transition(d,state,ends,now=None):
    shape(d,('action','version'));act=choice(d['action'],('publish','close'));ver=version(d['version']);now=now or today()
    if act=='publish' and state=='draft' and ends>=now:return 'published',ver
    if act=='close' and state=='published':return 'closed',ver
    raise Conflict('Anket durumu bu işleme uygun değil')

def aggregate(questions,rows,n):
    if n<MIN_PARTICIPANTS:return {'available':False,'minimum':MIN_PARTICIPANTS}
    bins=[[0]*5 for _ in questions]
    for r in rows:bins[r['question_no']-1][r['rating']-1]=r['total']
    if any(sum(b)!=n for b in bins):raise Conflict('Anket toplamları tutarsız')
    return {'available':True,'count':n,'questions':[{'text':q,'distribution':b,'average':round(sum((i+1)*v for i,v in enumerate(b))/n,2)} for q,b in zip(questions,bins)]}

class Feedback:
    def __init__(self,store):self.store=store
    def create(self,sub,d):
        cat,title,msg,anon=feedback_values(d); ident=uuid4()
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True)
            name=topic(c,'feedback',d['topicId'])[0] if d.get('topicId') else None
            c.execute('INSERT INTO aidexa_people.staff_feedback(id,subject,category,title,message,topic) VALUES(%s,%s,%s,%s,%s,%s)',(ident,None if anon else sub,cat,title,msg,name))
            if not anon:self.store.audit(c,sub,sub,'feedback.create');self.store.bump(c,sub)
            return {'accepted':True} if anon else {'accepted':True,'id':ident}
    def list(self,sub,admin=False,page=1,status='',category=''):
        if type(page) is not int or not 1<=page<=10000:raise Invalid('Geçersiz sayfa')
        cond=[];args=[]
        if not admin:cond.append('f.subject=%s');args.append(sub)
        if status:cond.append('f.status=%s');args.append(choice(status,STATES))
        if category:cond.append('f.category=%s');args.append(choice(category,CATEGORIES))
        fields='f.id,f.category,f.title,f.message,f.status,f.action_note,f.version,f.created_on,f.topic'
        if admin:fields+=',f.subject,p.first_name,p.last_name'
        with self.store.tx() as c:
            if not admin:self.store.lock(c,sub,staff=True)
            rows=c.execute('SELECT '+fields+' FROM aidexa_people.staff_feedback f LEFT JOIN aidexa_people.person p ON p.subject=f.subject'+(' WHERE '+' AND '.join(cond) if cond else '')+' ORDER BY f.created_on DESC,f.id LIMIT 51 OFFSET %s',(*args,(page-1)*50)).fetchall()
            return {'items':rows[:50],'page':page,'hasMore':len(rows)>50}
    def change(self,actor,ident,d):
        with self.store.tx() as c:
            old=c.execute('SELECT status,version FROM aidexa_people.staff_feedback WHERE id=%s FOR UPDATE',(uuid(ident),)).fetchone()
            if not old:raise Missing('Geri bildirim bulunamadı')
            status,ver,note=feedback_change(d,old['status'])
            if old['version']!=ver:raise Conflict('Kayıt değişti')
            r=c.execute('UPDATE aidexa_people.staff_feedback SET status=%s,action_note=%s,version=version+1 WHERE id=%s RETURNING id,status,version',(status,note,uuid(ident))).fetchone()
            self.store.audit(c,actor,str(ident),'feedback.'+status);return r
    def surveys(self,sub,admin=False,page=1):
        if type(page) is not int or not 1<=page<=10000:raise Invalid('Geçersiz sayfa')
        with self.store.tx() as c:
            if not admin:self.store.lock(c,sub,staff=True)
            if admin:
                rows=c.execute('SELECT * FROM aidexa_people.staff_survey ORDER BY starts_on DESC,id LIMIT 51 OFFSET %s',((page-1)*50,)).fetchall()
            else:
                rows=c.execute("SELECT s.id,s.title,s.questions,s.starts_on,s.ends_on,EXISTS(SELECT 1 FROM aidexa_people.staff_survey_participation p WHERE p.survey_id=s.id AND p.subject=%s) AS answered FROM aidexa_people.staff_survey s WHERE s.status='published' AND %s BETWEEN s.starts_on AND s.ends_on ORDER BY s.starts_on DESC,s.id LIMIT 51 OFFSET %s",(sub,today(),(page-1)*50)).fetchall()
            return {'items':rows[:50],'page':page,'hasMore':len(rows)>50}
    def create_survey(self,actor,ident,d):
        title,q,start,end=survey_values(d);ident=uuid(ident)
        with self.store.tx() as c:
            r=c.execute('INSERT INTO aidexa_people.staff_survey(id,title,questions,starts_on,ends_on) VALUES(%s,%s,%s::jsonb,%s,%s) RETURNING id,version,status',(ident,title,json.dumps(q,ensure_ascii=False),start,end)).fetchone()
            self.store.audit(c,actor,str(ident),'survey.create');return r
    def survey_change(self,actor,ident,d):
        ident=uuid(ident)
        with self.store.tx() as c:
            s=c.execute('SELECT * FROM aidexa_people.staff_survey WHERE id=%s FOR UPDATE',(ident,)).fetchone()
            if not s:raise Missing('Anket bulunamadı')
            target,ver=survey_transition(d,s['status'],s['ends_on'])
            if ver!=s['version']:raise Conflict('Anket değişti')
            r=c.execute('UPDATE aidexa_people.staff_survey SET status=%s,version=version+1 WHERE id=%s RETURNING id,status,version',(target,ident)).fetchone()
            self.store.audit(c,actor,str(ident),'survey.'+target);return r
    def vote(self,sub,ident,d):
        ident=uuid(ident)
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True)
            s=c.execute('SELECT * FROM aidexa_people.staff_survey WHERE id=%s FOR UPDATE',(ident,)).fetchone()
            if not s:raise Missing('Anket bulunamadı')
            if s['status']!='published' or not s['starts_on']<=today()<=s['ends_on']:raise Conflict('Anket açık değil')
            r=ratings(d,len(s['questions']))
            if not c.execute('INSERT INTO aidexa_people.staff_survey_participation(survey_id,subject) VALUES(%s,%s) ON CONFLICT DO NOTHING RETURNING survey_id',(ident,sub)).fetchone():raise Conflict('Anketi daha önce yanıtladınız')
            for i,v in enumerate(r,1):
                c.execute('INSERT INTO aidexa_people.staff_survey_tally(survey_id,question_no,rating,total) VALUES(%s,%s,%s,1) ON CONFLICT(survey_id,question_no,rating) DO UPDATE SET total=aidexa_people.staff_survey_tally.total+1',(ident,i,v))
            return {'accepted':True}
    def results(self,ident):
        ident=uuid(ident)
        with self.store.tx() as c:
            s=c.execute('SELECT * FROM aidexa_people.staff_survey WHERE id=%s FOR SHARE',(ident,)).fetchone()
            if not s:raise Missing('Anket bulunamadı')
            if s['status']!='closed':return {'available':False,'reason':'Anket kapatılmalı'}
            n=c.execute('SELECT count(*) AS n FROM aidexa_people.staff_survey_participation WHERE survey_id=%s',(ident,)).fetchone()['n']
            rows=c.execute('SELECT question_no,rating,total FROM aidexa_people.staff_survey_tally WHERE survey_id=%s',(ident,)).fetchall()
            return aggregate(s['questions'],rows,n)
    def snapshot(self,sub):
        with self.store.tx() as c:
            p=c.execute('SELECT account_type,active FROM aidexa_people.person WHERE subject=%s FOR SHARE',(sub,)).fetchone()
            if not p or not p['active'] or p['account_type']!='staff':return None
            r=c.execute("SELECT count(*) FILTER(WHERE status!='closed') AS open,count(*) FILTER(WHERE status='closed') AS closed FROM aidexa_people.staff_feedback WHERE subject=%s",(sub,)).fetchone()
            r['surveys']=c.execute("SELECT count(*) AS n FROM aidexa_people.staff_survey s WHERE s.status='published' AND %s BETWEEN s.starts_on AND s.ends_on AND NOT EXISTS(SELECT 1 FROM aidexa_people.staff_survey_participation p WHERE p.survey_id=s.id AND p.subject=%s)",(today(),sub)).fetchone()['n'];return r
