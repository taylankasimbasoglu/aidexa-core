"""EXA-121: İşe Alım. Pozisyon talebi, aday hattı, işe başlatma öncesi kontrol listesi ve bu ekranın tanımları.

Aday için yalnız ekrandaki gerekli alanlar tutulur; kimlik no, sağlık ve ücret bilgisi tutulmaz. Özgeçmiş dosyası şifreli
durur (personel_ek.py), aday silinince silinir. Aday adı
denetim kaydına ve "Son değişiklikler" kaydına yazılmaz: aday silinince adı hiçbir yerde kalmaz. Hesap açılmaz, dışarıya
ileti gönderilmez.
"""
import re
from datetime import timedelta
from .db import uuid
from .domain import *
from .ik_erisim import KENDI_TALEBI


KINDS=('stage','reason','source','template','task')
STAGE_TYPES=('normal','interview','offer')  # 'hired' tek ve sabittir, eklenemez
OWNERS=('İnsan Kaynakları','İSG Sorumlusu','Birim Yöneticisi','Eğitim ve Yetkinlik Yöneticisi','Denetmen','Belge Koçan ve Arşiv','Zimmet Sorumlusu','Bilgi Teknolojileri')
DEF_FIELDS='id,kind,name,stage_type,body,owner,due_days,mentor,link,link_label,active,version'
MAIL=re.compile(r'[^\s@]+@[^\s@]+\.[^\s@]+'); PHONE=re.compile(r'[0-9 +()\-]{10,18}')
STEPS=3
USED={'stage':('candidate','stage_id'),'reason':('candidate','reject_reason'),'source':('candidate','source_id'),'template':('position_request','template_id')}


def lower(v): return v.replace('I','ı').replace('İ','i').lower()

def long_text(v,limit,label):
    if not isinstance(v,str): raise Invalid('Geçersiz metin')
    v='\n'.join(text(x,limit,False) for x in v.replace('\r\n','\n').split('\n')).strip()
    if len(v)>limit: raise Invalid(f'{label} en çok {limit} karakter olabilir')
    return v

def whole(v,low,high,message):
    if type(v) is not int or not low<=v<=high: raise Invalid(message)
    return v

def ident_or_none(v): return uuid(v) if v is not None else None


def definition_values(d):
    shape(d,('kind','name','version'),('stageType','body','owner','dueDays'))
    kind=d['kind']
    if not isinstance(kind,str) or kind not in KINDS: raise Invalid('Geçersiz tanım türü')
    if not isinstance(d['name'],str) or not d['name'].strip(): raise Invalid('Ad boş olamaz.')
    o={'kind':kind,'name':text(d['name'],120),'stage_type':None,'body':'','owner':'','due_days':None,'version':version(d['version']) if d['version'] is not None else None}
    need={'stage':{'stageType'},'template':{'body'},'task':{'owner','dueDays'}}.get(kind,set())
    if set(d)-{'kind','name','version'}!=need: raise Invalid('Geçersiz alanlar')
    if kind=='stage':
        if d['stageType'] not in STAGE_TYPES+('hired',): raise Invalid('Aşama türü seçin.')
        o['stage_type']=d['stageType']
    if kind=='template':
        o['body']=long_text(d['body'],2000,'Şablon metni')
        if len(o['body'])<20: raise Invalid('Şablon metni en az 20 karakter olmalıdır.')
    if kind=='task':
        if d['owner'] not in OWNERS: raise Invalid('Sorumlu görevi seçin.')
        o['owner']=d['owner'];o['due_days']=whole(d['dueDays'],0,365,'Süre 0 ile 365 arasında tam sayı (gün) olmalıdır.')
    return o


def position_values(d):
    shape(d,('unitId','titleId','quantity','owner','templateId','advert','reason','submit','version'))
    o={'unit_id':uuid(d['unitId']),'title_id':uuid(d['titleId']),'quantity':whole(d['quantity'],1,20,'Adet 1 ile 20 arasında olmalıdır.'),
       'owner':subject(d['owner']) if d['owner'] is not None else None,'template_id':ident_or_none(d['templateId']),
       'advert':long_text(d['advert'],4000,'İlan metni'),'reason':long_text(d['reason'],1000,'Gerekçe')}
    submit=boolean(d['submit'])
    if submit:
        if o['owner'] is None: raise Invalid('Talep sahibi seçin.')
        if len(o['advert'])<20: raise Invalid('İlan metni en az 20 karakter olmalıdır (şablon seçebilirsiniz).')
    return o,submit,version(d['version']) if d['version'] is not None else None


def candidate_values(d):
    shape(d,('name','email','phone','sourceId','positionId','education','experience','years','version'))
    name=re.sub(r'\s+',' ',text(d['name'],120))
    if len(name.split(' '))<2 or len(name)<5: raise Invalid('Ad ve soyad girin (en az iki sözcük).')
    email=text(d['email'],160)
    if not MAIL.fullmatch(email): raise Invalid('Geçerli bir e-posta girin.')
    phone=text(d['phone'],18)
    if not PHONE.fullmatch(phone): raise Invalid('Telefon 10-18 karakter, yalnız rakam, boşluk ve + ( ) - içerebilir.')
    return {'full_name':name,'email':email,'phone':phone,'source_id':uuid(d['sourceId']),'position_id':uuid(d['positionId']),'education':text(d['education'],160,False),
            'experience':text(d['experience'],200,False),'years':whole(d['years'],0,50,'Deneyim yılı 0 ile 50 arasında olmalıdır.')},version(d['version']) if d['version'] is not None else None


CANDIDATE_ACTIONS={'next':(),'back':(),'reject':('reasonId','note'),'restore':(),'score':('score',),'start':('startDate',),'mentor':('mentor',),'task':('taskId','done'),'note':('noteId','text')}
def candidate_action(d,now=None):
    act=d.get('action') if isinstance(d,dict) else None
    if not isinstance(act,str) or act not in CANDIDATE_ACTIONS: raise Invalid('Geçersiz işlem')
    shape(d,('version','action')+CANDIDATE_ACTIONS[act]);v=version(d['version']);a={};now=now or today()
    if act=='reject': a={'reason':uuid(d['reasonId']) if d['reasonId'] else None,'note':long_text(d['note'],500,'Not')}
    if act=='reject' and a['reason'] is None: raise Invalid('Reddetme nedeni seçin.')
    if act=='score': a={'score':whole(d['score'],0,100,'Puan 0 ile 100 arasında tam sayı olmalı.')}
    if act=='start':
        a={'start':day(d['startDate'])}
        if not now-timedelta(days=30)<=a['start']<=now+timedelta(days=365): raise Invalid('İşe başlama tarihi son 30 gün ile önümüzdeki bir yıl arasında olmalı.')
    if act=='mentor': a={'mentor':subject(d['mentor']) if d['mentor'] is not None else None}
    if act=='task': a={'task':uuid(d['taskId']),'done':boolean(d['done'])}
    if act=='note':
        a={'id':uuid(d['noteId']),'text':long_text(d['text'],1000,'Not')}
        if not a['text']: raise Invalid('Önce not yazın')
    return act,v,a


POSITION_ACTIONS={'approve':('pending',),'reject':('pending',),'cancel':('pending',),'close':('open',)}
def position_action(d):
    shape(d,('version','action','note'));v=version(d['version'])
    if not isinstance(d['action'],str) or d['action'] not in POSITION_ACTIONS: raise Invalid('Geçersiz işlem')
    note=long_text(d['note'],500,'Red gerekçesi') if d['note'] is not None else ''
    if d['action']=='reject' and len(note)<5: raise Invalid('Red gerekçesi en az 5 karakter olmalıdır.')
    if d['action']!='reject' and note: raise Invalid('Gerekçe yalnız reddederken yazılır')
    return d['action'],v,note


class Recruitment:
    def __init__(self,store): self.store=store
    # Tanım ve aşama sırası bütün aday hattını etkiler; yazmalar tek sıraya alınır.
    def _serial(self,c): c.execute('SELECT pg_advisory_xact_lock(8216051)')
    def _log(self,c,actor,action,obj,detail=''):
        self.store.audit(c,actor,str(obj),'recruitment.'+action)
        c.execute('INSERT INTO aidexa_people.recruitment_log(actor,action,object,detail) VALUES(%s,%s,%s,%s)',(actor,action,obj,detail[:200]))
    def _definition(self,c,ident,kind,active=False):
        r=c.execute('SELECT * FROM aidexa_people.recruitment_definition WHERE id=%s AND kind=%s',(ident,kind)).fetchone()
        if not r or (active and not r['active']): raise Invalid({'reason':'Reddetme nedeni seçin.','source':'Kaynak seçin.','template':'Seçilen şablon bulunamadı'}.get(kind,'Seçilen tanım bulunamadı'))
        return r
    def _row(self,c,table,ident,v,missing):
        r=c.execute(f'SELECT * FROM aidexa_people.{table} WHERE id=%s FOR UPDATE',(ident,)).fetchone()
        if not r: raise Missing(missing)
        if r['version']!=v: raise Conflict('Kayıt siz açtıktan sonra değişti. Liste yenilendi, tekrar deneyin.')
        return r

    def snapshot(self):
        with self.store.tx() as c:
            defs=c.execute(f'SELECT {DEF_FIELDS} FROM aidexa_people.recruitment_definition ORDER BY kind,sort_order,name').fetchall()
            pos=c.execute("SELECT p.*,coalesce(t.name,p.title_name) AS title,o.first_name,o.last_name,o.title AS owner_title FROM aidexa_people.position_request p LEFT JOIN aidexa_people.titles t ON t.id=p.title_id LEFT JOIN aidexa_people.person o ON o.subject=p.owner ORDER BY p.year,p.serial LIMIT 2000").fetchall()
            appr=c.execute('SELECT position_id,step,decision,decided_at FROM aidexa_people.position_approval ORDER BY step').fetchall()
            cand=c.execute('SELECT * FROM aidexa_people.candidate ORDER BY created_at,id LIMIT 5000').fetchall()
            notes=c.execute('SELECT n.id,n.candidate_id,n.body,n.created_at,p.first_name,p.last_name,p.title FROM aidexa_people.candidate_note n LEFT JOIN aidexa_people.person p ON p.subject=n.author ORDER BY n.created_at,n.id').fetchall()
            done=c.execute('SELECT candidate_id,task_id FROM aidexa_people.candidate_task').fetchall()
            cv={r['candidate_id']:{'bicim':r['bicim'],'boyut':r['boyut']} for r in c.execute('SELECT candidate_id,bicim,boyut FROM aidexa_people.candidate_cv').fetchall()}
            log=c.execute('SELECT l.action,l.detail,l.created_at,p.first_name,p.last_name,a.full_name,q.year,q.serial,coalesce(t.name,q.title_name) AS title FROM (SELECT * FROM aidexa_people.recruitment_log ORDER BY created_at DESC LIMIT 40) l LEFT JOIN aidexa_people.person p ON p.subject=l.actor LEFT JOIN aidexa_people.candidate a ON a.id=l.object LEFT JOIN aidexa_people.position_request q ON q.id=l.object LEFT JOIN aidexa_people.titles t ON t.id=q.title_id ORDER BY l.created_at DESC').fetchall()
        who=lambda r:' '.join(filter(None,(r['first_name'],r['last_name'])))
        P=[{**{k:r[k] for k in ('id','unit_id','title_id','title','quantity','owner','template_id','advert','reason','status','step','reject_note','opened_on','version')},'no':number(r),'owner_name':who(r),'owner_title':r['owner_title'] or '',
            'approvals':[{k:a[k] for k in ('step','decision','decided_at')} for a in appr if a['position_id']==r['id']]} for r in pos]
        C=[{**{k:r[k] for k in ('id','position_id','full_name','email','phone','source_id','education','experience','years','stage_id','score','reject_reason','reject_note','start_date','mentor','version')},
            'notes':[{'id':n['id'],'text':n['body'],'by':' · '.join(filter(None,(who(n),n['title']))),'at':n['created_at']} for n in notes if n['candidate_id']==r['id']],
            'done':[x['task_id'] for x in done if x['candidate_id']==r['id']],'cv':cv.get(r['id'])} for r in cand]
        return {'today':today(),'definitions':defs,'positions':P,'candidates':C,
                'log':[{'action':r['action'],'detail':r['detail'],'at':r['created_at'],'by':who(r),'candidate':r['full_name'],'position':(number(r)+' · '+r['title']) if r['year'] else None} for r in log]}

    # ---- tanımlar
    def put_definition(self,actor,ident,d):
        ident=uuid(ident);o=definition_values(d)
        with self.store.tx() as c:
            self._serial(c);k=o['kind']
            old=self._row(c,'recruitment_definition',ident,o['version'],'Tanım bulunamadı') if o['version'] is not None else None
            if old and old['kind']!=k: raise Invalid('Tanım türü değiştirilemez')
            if k=='stage' and (o['stage_type']=='hired')!=bool(old and old['stage_type']=='hired'): raise Invalid('Son aşama sabittir; türü değiştirilemez.')
            rows=c.execute('SELECT id,name,sort_order,stage_type FROM aidexa_people.recruitment_definition WHERE kind=%s ORDER BY sort_order,name',(k,)).fetchall()
            if any(r['id']!=ident and lower(r['name'])==lower(o['name']) for r in rows): raise Conflict(f"Bu ad zaten tanımlı: \"{o['name']}\".")
            if old:
                r=c.execute('UPDATE aidexa_people.recruitment_definition SET name=%s,stage_type=%s,body=%s,owner=%s,due_days=%s,version=version+1,updated_at=clock_timestamp() WHERE id=%s RETURNING version',(o['name'],o['stage_type'],o['body'],o['owner'],o['due_days'],ident)).fetchone()
            else:
                if len(rows)>=100: raise Conflict('Bu listeye daha fazla kayıt eklenemez')
                order=max([r['sort_order'] for r in rows],default=0)+10
                if k=='stage':  # yeni aşama sabit son aşamadan önce gelir
                    last=next(r for r in rows if r['stage_type']=='hired');order=last['sort_order']
                    c.execute('UPDATE aidexa_people.recruitment_definition SET sort_order=sort_order+10 WHERE id=%s',(last['id'],))
                r=c.execute('INSERT INTO aidexa_people.recruitment_definition(id,kind,name,stage_type,body,owner,due_days,sort_order) VALUES(%s,%s,%s,%s,%s,%s,%s,%s) RETURNING version',(ident,k,o['name'],o['stage_type'],o['body'],o['owner'],o['due_days'],order)).fetchone()
            self._log(c,actor,k+('.update' if old else '.create'),ident,o['name']);return {'id':str(ident),'version':r['version']}
    def act_definition(self,actor,ident,d):
        shape(d,('version','action'));v=version(d['version']);ident=uuid(ident);act=d['action']
        if act not in ('up','down','activate','deactivate'): raise Invalid('Geçersiz işlem')
        with self.store.tx() as c:
            self._serial(c);r=self._row(c,'recruitment_definition',ident,v,'Tanım bulunamadı');k=r['kind']
            if act in ('up','down'):
                if k not in ('stage','task') or r['stage_type']=='hired': raise Invalid('Bu kaydın sırası değiştirilemez')
                L=[x for x in c.execute('SELECT id,stage_type FROM aidexa_people.recruitment_definition WHERE kind=%s ORDER BY sort_order,name FOR UPDATE',(k,)).fetchall()]
                i=next(n for n,x in enumerate(L) if x['id']==ident);j=i+(-1 if act=='up' else 1)
                if not 0<=j<len(L) or L[j]['stage_type']=='hired': raise Conflict('Kayıt zaten listenin ucunda')
                L[i],L[j]=L[j],L[i]
                for n,x in enumerate(L): c.execute('UPDATE aidexa_people.recruitment_definition SET sort_order=%s WHERE id=%s',((n+1)*10,x['id']))
            else:
                if k=='stage': raise Invalid('Aşama pasife alınamaz')
                if r['active']==(act=='activate'): raise Conflict('Kayıt zaten bu durumda')
                if act=='deactivate' and k in ('reason','source') and c.execute('SELECT count(*) AS n FROM aidexa_people.recruitment_definition WHERE kind=%s AND active',(k,)).fetchone()['n']<=1: raise Conflict('Pasife alınamaz: en az bir etkin kayıt kalmalıdır.')
                c.execute('UPDATE aidexa_people.recruitment_definition SET active=%s WHERE id=%s',(act=='activate',ident))
            c.execute('UPDATE aidexa_people.recruitment_definition SET version=version+1,updated_at=clock_timestamp() WHERE id=%s',(ident,))
            self._log(c,actor,k+'.'+act,ident,r['name']);return {'id':str(ident),'version':v+1}
    def delete_definition(self,actor,ident,d):
        shape(d,('version',));v=version(d['version']);ident=uuid(ident)
        with self.store.tx() as c:
            self._serial(c);r=self._row(c,'recruitment_definition',ident,v,'Tanım bulunamadı');k=r['kind']
            if r['stage_type']=='hired': raise Invalid('Son aşama sabittir; silinemez.')
            if k in USED:
                t,f=USED[k];n=c.execute(f'SELECT count(*) AS n FROM aidexa_people.{t} WHERE {f}=%s',(ident,)).fetchone()['n']
                if n: raise Conflict(f"Silinemez: \"{r['name']}\" {n} kayıtta kullanılıyor.")
            if k in ('reason','source') and r['active'] and c.execute('SELECT count(*) AS n FROM aidexa_people.recruitment_definition WHERE kind=%s AND active',(k,)).fetchone()['n']<=1: raise Conflict('Silinemez: en az bir etkin kayıt kalmalıdır.')
            c.execute('DELETE FROM aidexa_people.recruitment_definition WHERE id=%s',(ident,))
            self._log(c,actor,k+'.delete',ident,r['name']);return {'id':str(ident),'deleted':True}

    # ---- pozisyon talepleri
    def put_position(self,actor,ident,d):
        ident=uuid(ident);o,submit,v=position_values(d)
        with self.store.tx() as c:
            self._serial(c)  # yıllık sıra numarası boşluksuz verilir
            if not c.execute('SELECT 1 FROM aidexa_people.units WHERE id=%s AND active',(o['unit_id'],)).fetchone(): raise Invalid('Birim seçin.')
            t=c.execute('SELECT name FROM aidexa_people.titles WHERE id=%s AND active AND merged_into IS NULL',(o['title_id'],)).fetchone()
            if not t: raise Invalid('Unvan seçin.')
            if o['owner'] and not c.execute("SELECT 1 FROM aidexa_people.person WHERE subject=%s AND active AND account_type='staff'",(o['owner'],)).fetchone(): raise Invalid('Talep sahibi seçin.')
            old=self._row(c,'position_request',ident,v,'Talep bulunamadı') if v is not None else None
            if old and old['status']!='draft': raise Conflict('Yalnız taslak talep düzenlenebilir')
            if o['template_id'] and not (old and old['template_id']==o['template_id']): self._definition(c,o['template_id'],'template',True)
            vals=(o['unit_id'],o['title_id'],t['name'],o['quantity'],o['owner'],o['template_id'],o['advert'],o['reason'],'pending' if submit else 'draft')
            if old: c.execute('UPDATE aidexa_people.position_request SET unit_id=%s,title_id=%s,title_name=%s,quantity=%s,owner=%s,template_id=%s,advert=%s,reason=%s,status=%s,version=version+1,updated_at=clock_timestamp() WHERE id=%s',(*vals,ident))
            else:
                y=today().year;n=c.execute('SELECT coalesce(max(serial),0)+1 AS n FROM aidexa_people.position_request WHERE year=%s',(y,)).fetchone()['n']
                c.execute('INSERT INTO aidexa_people.position_request(unit_id,title_id,title_name,quantity,owner,template_id,advert,reason,status,id,year,serial,created_by) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',(*vals,ident,y,n,actor))
            r=c.execute('SELECT year,serial,version FROM aidexa_people.position_request WHERE id=%s',(ident,)).fetchone()
            self._log(c,actor,'position.submit' if submit else 'position.draft',ident);return {'id':str(ident),'no':number(r),'version':r['version']}
    def act_position(self,actor,ident,d,own=True):
        # own=False: İK yöneticisi, talep sahibi olduğu talebi onaylayamaz ve reddedemez.
        act,v,note=position_action(d);ident=uuid(ident)
        with self.store.tx() as c:
            r=self._row(c,'position_request',ident,v,'Talep bulunamadı')
            if r['status'] not in POSITION_ACTIONS[act]: raise Conflict('Talebin durumu değişti')
            if act in ('approve','reject') and not own and r['owner']==actor: raise Forbidden(KENDI_TALEBI)
            status={'cancel':'cancelled','close':'closed','reject':'rejected'}.get(act);step=r['step'];opened=r['opened_on']
            if act=='close':
                n=c.execute('SELECT count(*) AS n FROM aidexa_people.candidate WHERE position_id=%s AND reject_reason IS NULL AND start_date IS NULL',(ident,)).fetchone()['n']
                if n: raise Conflict(f'Bu pozisyonda {n} aktif aday var. Önce adayları reddedin veya işe başlatın.')
            if act in ('approve','reject'): c.execute('INSERT INTO aidexa_people.position_approval(position_id,step,decision,decided_by) VALUES(%s,%s,%s,%s)',(ident,step,'approved' if act=='approve' else 'rejected',actor))
            if act=='approve':
                step+=1;status='open' if step==STEPS else 'pending'
                if status=='open': opened=today()
            c.execute('UPDATE aidexa_people.position_request SET status=%s,step=%s,reject_note=%s,opened_on=%s,version=version+1,updated_at=clock_timestamp() WHERE id=%s',(status,step,note,opened,ident))
            self._log(c,actor,'position.'+act,ident,str(r['step']) if act in ('approve','reject') else '');return {'id':str(ident),'status':status,'step':step,'version':v+1}
    def delete_position(self,actor,ident,d):
        shape(d,('version',));ident=uuid(ident)
        with self.store.tx() as c:
            r=self._row(c,'position_request',ident,version(d['version']),'Talep bulunamadı')
            if r['status']!='draft': raise Conflict('Yalnız taslak silinebilir')
            c.execute('DELETE FROM aidexa_people.position_request WHERE id=%s',(ident,));self._log(c,actor,'position.delete',ident,number(r));return {'id':str(ident),'deleted':True}

    # ---- adaylar
    def put_candidate(self,actor,ident,d):
        ident=uuid(ident);o,v=candidate_values(d)
        with self.store.tx() as c:
            self._serial(c)  # aynı anda gelen iki kayıt aynı adayı iki kez açamaz
            old=self._row(c,'candidate',ident,v,'Aday bulunamadı') if v is not None else None
            p=c.execute('SELECT status FROM aidexa_people.position_request WHERE id=%s FOR SHARE',(o['position_id'],)).fetchone()
            if not p or (p['status']!='open' and not (old and old['position_id']==o['position_id'])): raise Invalid('Başvurulan pozisyonu seçin.')
            self._definition(c,o['source_id'],'source',not (old and old['source_id']==o['source_id']))
            if any(lower(r['full_name'])==lower(o['full_name']) for r in c.execute('SELECT full_name FROM aidexa_people.candidate WHERE position_id=%s AND id<>%s AND reject_reason IS NULL',(o['position_id'],ident)).fetchall()): raise Conflict('Bu aday bu pozisyon için zaten kayıtlı.')
            cols=tuple(o);vals=tuple(o[k] for k in cols)
            if old: r=c.execute('UPDATE aidexa_people.candidate SET '+','.join(k+'=%s' for k in cols)+',version=version+1,updated_at=clock_timestamp() WHERE id=%s RETURNING version',(*vals,ident)).fetchone()
            else:
                first=c.execute("SELECT id FROM aidexa_people.recruitment_definition WHERE kind='stage' ORDER BY sort_order,name LIMIT 1").fetchone()['id']
                r=c.execute('INSERT INTO aidexa_people.candidate('+','.join(cols)+',id,stage_id) VALUES('+','.join(['%s']*(len(cols)+2))+') RETURNING version',(*vals,ident,first)).fetchone()
            self._log(c,actor,'candidate.update' if old else 'candidate.create',ident);return {'id':str(ident),'version':r['version']}
    def act_candidate(self,actor,ident,d):
        act,v,a=candidate_action(d);ident=uuid(ident)
        with self.store.tx() as c:
            r=self._row(c,'candidate',ident,v,'Aday bulunamadı');detail='';up={}
            L=c.execute("SELECT id,name,stage_type FROM aidexa_people.recruitment_definition WHERE kind='stage' ORDER BY sort_order,name").fetchall()
            i=next(n for n,x in enumerate(L) if x['id']==r['stage_id']);hired=L[i]['stage_type']=='hired'
            if r['reject_reason'] and act!='restore': raise Conflict('Aday reddedilmiş; önce reddi geri alın')
            if act in ('next','back'):
                j=i+(1 if act=='next' else -1)
                if r['start_date'] or not 0<=j<len(L): raise Conflict('Aday bu yönde taşınamaz')
                up={'stage_id':L[j]['id']};detail=L[j]['name']
            elif act=='reject':
                if hired: raise Conflict('Son aşamadaki aday reddedilemez')
                q=self._definition(c,a['reason'],'reason',True);up={'reject_reason':a['reason'],'reject_note':a['note']};detail=q['name']
            elif act=='restore':
                if not r['reject_reason']: raise Conflict('Aday reddedilmemiş')
                up={'reject_reason':None,'reject_note':''}
            elif act=='score': up={'score':a['score']};detail=str(a['score'])
            elif act=='start':
                if not hired or r['start_date']: raise Conflict('Bu aday için işe başlatma açılamaz')
                up={'start_date':a['start']};detail=a['start'].isoformat()
            elif act in ('mentor','task'):
                if not r['start_date']: raise Conflict('Önce işe başlama tarihini kaydedin')
                if act=='mentor':
                    if a['mentor'] and not c.execute("SELECT 1 FROM aidexa_people.person WHERE subject=%s AND active AND account_type='staff'",(a['mentor'],)).fetchone(): raise Missing('Seçilen personel bulunamadı')
                    up={'mentor':a['mentor']};marks=[(t['id'],a['mentor'] is not None) for t in c.execute("SELECT id FROM aidexa_people.recruitment_definition WHERE kind='task' AND mentor").fetchall()]
                else: marks=[(self._definition(c,a['task'],'task')['id'],a['done'])]
                for t,on in marks:
                    if on: c.execute('INSERT INTO aidexa_people.candidate_task(candidate_id,task_id,done_by) VALUES(%s,%s,%s) ON CONFLICT DO NOTHING',(ident,t,actor))
                    else: c.execute('DELETE FROM aidexa_people.candidate_task WHERE candidate_id=%s AND task_id=%s',(ident,t))
            elif act=='note':
                if c.execute('SELECT count(*) AS n FROM aidexa_people.candidate_note WHERE candidate_id=%s',(ident,)).fetchone()['n']>=200: raise Conflict('Bu adaya daha fazla not eklenemez')
                c.execute('INSERT INTO aidexa_people.candidate_note(id,candidate_id,author,body) VALUES(%s,%s,%s,%s)',(a['id'],ident,actor,a['text']))
            c.execute('UPDATE aidexa_people.candidate SET '+''.join(k+'=%s,' for k in up)+'version=version+1,updated_at=clock_timestamp() WHERE id=%s',(*up.values(),ident))
            self._log(c,actor,'candidate.'+act,ident,detail);return {'id':str(ident),'version':v+1}
    def delete_candidate(self,actor,ident,d):
        """Aday kaydı, notları ve kontrol listesiyle birlikte gerçekten silinir; geride adı kalmaz."""
        shape(d,('version',));ident=uuid(ident)
        with self.store.tx() as c:
            self._row(c,'candidate',ident,version(d['version']),'Aday bulunamadı')
            c.execute('DELETE FROM aidexa_people.candidate WHERE id=%s',(ident,));self._log(c,actor,'candidate.delete',ident);return {'id':str(ident),'deleted':True}


def number(r): return f"PT-{r['year']}-{r['serial']:03d}"
