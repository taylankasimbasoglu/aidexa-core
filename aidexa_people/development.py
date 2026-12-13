"""HR-verified development records. No certificate binaries or invented assessments."""
from datetime import date
from .domain import Invalid, Conflict, Missing, Forbidden, shape, text, day, today, boolean, version
from .db import uuid

LINKS={'learning':('training','training_id','trainingId'),'skill':('competency','competency_id','competencyId')}
KINDS={'learning':('learning_record',('title','provider','status','started','completed','minutes','certificate_ref','expires','evidence','active'),'started'), 'skill':('skill_record',('title','level','target','assessed','evidence','active'),'assessed')}

def integer(v,lo,hi):
    if type(v) is not int or not lo<=v<=hi: raise Invalid('Sayısal alan geçersiz')
    return v

def bounded_day(v):
    d=day(v)
    if not date(1900,1,1)<=d<=date(2200,12,31): raise Invalid('Tarih aralık dışında')
    return d

def values(kind,d,now=None):
    if kind not in KINDS: raise Invalid('Kayıt türü geçersiz')
    now=now or today(); shape(d,(*KINDS[kind][1],'version'),(LINKS[kind][2],))
    ver=None if d['version'] is None else version(d['version'])
    title=text(d['title'],180); active=boolean(d['active'])
    if kind=='skill':
        assessed=bounded_day(d['assessed'])
        if assessed>now: raise Invalid('Değerlendirme tarihi gelecekte olamaz')
        return (title,integer(d['level'],1,5),integer(d['target'],1,5),assessed,text(d['evidence'],300),active),ver
    status=d['status']
    if status not in ('planned','ongoing','completed','cancelled'): raise Invalid('Eğitim durumu geçersiz')
    started=bounded_day(d['started']); completed=None if d['completed'] is None else bounded_day(d['completed']); expires=None if d['expires'] is None else bounded_day(d['expires'])
    minutes=integer(d['minutes'],0,60000); cert=text(d['certificate_ref'],180,False); evidence=text(d['evidence'],300,False)
    if status in ('ongoing','completed') and started>now: raise Invalid('Başlangıç tarihi gelecekte olamaz')
    if status=='completed':
        if completed is None or not started<=completed<=now or not evidence: raise Invalid('Tamamlama tarihi ve doğrulama kaynağı gerekli')
    elif completed is not None or minutes or cert or expires is not None: raise Invalid('Tamamlanmamış eğitimde kazanım veya sertifika olamaz')
    if expires is not None and (not cert or expires<completed): raise Invalid('Sertifika geçerlilik tarihi geçersiz')
    return (title,text(d['provider'],180),status,started,completed,minutes,cert,expires,evidence,active),ver

def descriptor(kind):
    if kind not in KINDS: raise Invalid('Kayıt türü geçersiz')
    return KINDS[kind]

class Development:
    def __init__(self,store): self.store=store
    def list(self,sub,kind,admin=False,page=1):
        table,fields,order=descriptor(kind); page=integer(page,1,10000); link=LINKS[kind][1]
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True)
            where='subject=%s'+('' if admin else ' AND active')
            rows=c.execute(f'SELECT id,{",".join(fields)},{link},version FROM aidexa_people.{table} WHERE {where} ORDER BY {order} DESC,id LIMIT 51 OFFSET %s',(sub,(page-1)*50)).fetchall()
            return {'items':rows[:50],'page':page,'hasMore':len(rows)>50}
    def put(self,actor,sub,kind,ident,d):
        table,fields,_=descriptor(kind); ident=uuid(ident); vals,ver=values(kind,d); ckind,link,idkey=LINKS[kind]
        from .catalog import Catalog
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True)
            old=c.execute(f'SELECT subject,version,{link} AS link FROM aidexa_people.{table} WHERE id=%s FOR UPDATE',(ident,)).fetchone()
            # A-30: ad katalogdan gelir (kimlik verilmediyse eski istemci: basliga gore eslestirilir/Aktarılan grubunda olusturulur); title sutunu katalog adiyla tutulur.
            item,name=Catalog(self.store,ckind).link(c,actor,d.get(idkey),vals[0],old['link'] if old else None)
            vals=(name,*vals[1:])
            if old:
                if old['subject']!=sub: raise Missing('Kayıt bulunamadı')
                if old['version']!=ver: raise Conflict('Kayıt değişti; yeniden yükleyin')
                assignments=','.join(k+'=%s' for k in (*fields,link))
                r=c.execute(f'UPDATE aidexa_people.{table} SET {assignments},version=version+1,updated_at=clock_timestamp() WHERE id=%s AND subject=%s RETURNING id,version',(*vals,item,ident,sub)).fetchone()
            else:
                if ver is not None: raise Conflict('Kayıt bulunamadı; yeniden yükleyin')
                marks=','.join(['%s']*(len(fields)+3))
                r=c.execute(f'INSERT INTO aidexa_people.{table}(id,subject,{",".join(fields)},{link}) VALUES({marks}) RETURNING id,version',(ident,sub,*vals,item)).fetchone()
            self.store.audit(c,actor,sub,'development.'+kind+'.upsert');self.store.bump(c,sub)
            return r
    def snapshot(self,sub):
        with self.store.tx() as c:
            p=c.execute('SELECT account_type,active FROM aidexa_people.person WHERE subject=%s FOR SHARE',(sub,)).fetchone()
            if not p or p['account_type']!='staff' or not p['active']: return None
            a=c.execute("SELECT count(*) FILTER(WHERE status='completed') AS completed, count(*) FILTER(WHERE status IN ('planned','ongoing')) AS pending, COALESCE(sum(minutes) FILTER(WHERE status='completed'),0) AS minutes, count(*) FILTER(WHERE status='completed' AND certificate_ref<>'' AND (expires IS NULL OR expires>=%s)) AS certificates, count(*) FILTER(WHERE status='completed' AND certificate_ref<>'' AND expires<%s) AS expired FROM aidexa_people.learning_record WHERE subject=%s AND active",(today(),today(),sub)).fetchone()
            b=c.execute('SELECT count(*) AS assessed,count(*) FILTER(WHERE level>=target) AS target_met FROM aidexa_people.skill_record WHERE subject=%s AND active',(sub,)).fetchone()
            return {**a,**b}
