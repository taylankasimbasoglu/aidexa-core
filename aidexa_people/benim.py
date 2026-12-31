"""EXA-121 (iş 85): Benim Sayfam Yönetimi'nin kalan kayıtları: duyuru, kart metinleri, görüş konuları, destek birimleri, listeden kaldırma.

Duyuru mevcut içerik (content) kaydıdır; okundu bilgisi mevcut bildirim ucundan yürür, ikinci bir duyuru sistemi yoktur. Kart metni ve konu
page_definition'dadır, değişiklikler hr_definition_log'a yazılır. Hedef kitle bir görünüm ayarıdır, veri yetkisi değildir.
"""
from datetime import datetime,time as saat
from .db import uuid
from .domain import *
from .content import Content
from .hr_definitions import _fold,visible

TEXTS={  # grup -> {alan: varsayılan}; sayı alanları LIMIT'te
    'hiz':{'hiz':7},
    'kutlama':{'birthday':'İyi ki doğdun {ad}! Sağlık, huzur ve mutluluk dolu nice yıllara.','anniversary':'Evlilik yıl dönümünüz kutlu olsun. Birlikteliğiniz daim olsun.',
               'service':'Birlikte {yil} yılı geride bıraktık. Emekleriniz için teşekkür ederiz.','kutGun':3},
    'sayac':{'together':'Bu kadar süredir İyilik Hareketinde birlikte çalışıyoruz.','tenure':'İyilik Hareketimizde olduğunuz için teşekkür ederiz.'},
    'rutbe':dict(zip(('r0','r1','r2','r3','r4','r5','r6'),('Yeni yolculuk','İlk Yılımız','Deneyim','Kurumsal Birikim','Kurumsal Kıdem','Değerli Yolculuk','Kurumsal Emektar'))),
    'aile':{'family':'Ailenizle vakit geçirmekten geri durmayın. Aileniz, sizin gibi bizim için de önemli.'},
}
LIMIT={'hiz':(3,60),'kutGun':(0,30)}
TOPICS={'feedback':'feedback_topic','support':'support_topic'}
CHAIN='WITH RECURSIVE z AS (SELECT u.id,u.parent_id FROM aidexa_people.person p JOIN aidexa_people.units u ON u.id=p.unit_id WHERE p.subject=%s UNION SELECT u.id,u.parent_id FROM aidexa_people.units u JOIN z ON u.id=z.parent_id) SELECT id FROM z'
CHANGED='Kayıt değişti. Güncel bilgiyi yeniden alın'
LOCK=8216069


def chain(c,sub): return {str(r['id']) for r in c.execute(CHAIN,(sub,)).fetchall()}

def text_values(group,d):
    if group not in TEXTS: raise Missing('Metin bulunamadı')
    shape(d,tuple(TEXTS[group]));out={}
    for k,v in d.items():
        if k in LIMIT:
            a,b=LIMIT[k]
            if type(v) is not int or not a<=v<=b: raise Invalid(f'{a} ile {b} arasında tam sayı girin')
            out[k]=v
        else: out[k]=text(v,60 if group=='rutbe' else 300)
    return out

def topic_values(d):
    shape(d,('version','type','name','unitId','active'))
    if d['type'] not in ('feedback','support'): raise Invalid('Konu türü geçersiz')
    name=text(d['name'],80)
    if len(name)<2: raise Invalid('Konu en az 2 karakter olmalı')
    return TOPICS[d['type']],name,str(uuid(d['unitId'])) if d['unitId'] is not None else None,boolean(d['active'])

def announcement_values(d):
    shape(d,('title','body','date','ends','senderUnitId','all','unitIds'));ids=d['unitIds']
    if not isinstance(ids,list) or len(ids)>200: raise Invalid('Birim seçimi geçersiz')
    ids=sorted({str(uuid(x)) for x in ids});everyone=boolean(d['all'])
    if everyone and ids: raise Invalid('Herkes seçiliyken birim seçilmez')
    if not everyone and not ids: raise Invalid('Duyuruyu görecek birimi seçin')
    a=day(d['date']);b=day(d['ends']) if d['ends'] else None
    if b and b<a: raise Invalid('Kalkma tarihi yayın tarihinden önce olamaz')
    return {'title':text(d['title'],180),'body':text(d['body'],2000),'date':a.isoformat(),'ends':b.isoformat() if b else '','senderUnitId':str(uuid(d['senderUnitId'])),'all':everyone,'unitIds':ids}

def announcements(c,units,now=None):
    """Kişinin birim zincirine göre yayındaki duyurular; sosyal bildirim satırı biçiminde."""
    now=(now or today()).isoformat()
    rows=c.execute("SELECT n.id,n.payload,u.name AS sender FROM aidexa_people.content n LEFT JOIN aidexa_people.units u ON u.id=(n.payload->>'senderUnitId')::uuid"
                   " WHERE n.kind='announcement' AND n.active AND n.payload->>'date'<=%s AND (n.payload->>'ends'='' OR n.payload->>'ends'>=%s) ORDER BY n.payload->>'date' DESC,n.id LIMIT 200",(now,now)).fetchall()
    return [{'key':'announcement:'+str(r['id']),'text':r['payload']['title'],'body':r['payload']['body'],'sender':r['sender'] or '','date':datetime.combine(day(r['payload']['date']),saat(),TZ)}
            for r in rows if r['payload']['all'] or units&set(r['payload']['unitIds'])]

def topic(c,kind,ident):
    """Personelin seçtiği etkin konu; bulunamazsa 400."""
    r=c.execute('SELECT data FROM aidexa_people.page_definition WHERE id=%s AND kind=%s AND active',(uuid(ident),TOPICS[kind])).fetchone()
    if not r: raise Invalid('Seçtiğiniz konu artık kullanılmıyor; sayfayı yenileyin')
    unit=r['data']['unitId']
    if unit and not c.execute('SELECT 1 FROM aidexa_people.units WHERE id=%s AND active',(uuid(unit),)).fetchone(): unit=None
    return r['data']['name'],uuid(unit) if unit else None


class Page:
    def __init__(self,store): self.store=store
    def _log(self,c,actor,kind,ident,action,old,new):
        from psycopg.types.json import Jsonb
        c.execute('INSERT INTO aidexa_people.hr_definition_log(kind,definition_id,action,actor,old_data,new_data) VALUES(%s,%s,%s,%s,%s,%s)',(kind,ident,action,actor,Jsonb(old) if old else None,Jsonb(new) if new else None))
        self.store.audit(c,actor,str(ident),'page.'+kind+'.'+action)
    def _units(self,c,ids):
        if ids and len(c.execute('SELECT id FROM aidexa_people.units WHERE active AND id=ANY(%s::uuid[])',(list(ids),)).fetchall())!=len(set(ids)): raise Invalid('Aktif birim seçin')
    def texts(self,c):
        """Benim Sayfam'ın okuduğu metinler: kayıt yoksa varsayılan."""
        own={r['key']:r['data'] for r in c.execute("SELECT key,data FROM aidexa_people.page_definition WHERE kind='page_text'").fetchall()}
        return {k:v for g,d in TEXTS.items() for k,v in {**d,**own.get(g,{})}.items()},own
    def mine(self,sub):
        """/me içindeki sayfa ayarı: gizli ve kapatılamayan kartlar, metinler, seçilebilir konular."""
        with self.store.tx() as c:
            rows=[r['data'] for r in c.execute("SELECT data FROM aidexa_people.hr_definition WHERE kind='component' AND active").fetchall()]
            t,own=self.texts(c);topics={'feedback':[],'support':[]}
            for r in c.execute("SELECT id,kind,data FROM aidexa_people.page_definition WHERE kind<>'page_text' AND active ORDER BY (data->>'sort')::int,key").fetchall():
                topics['feedback' if r['kind']=='feedback_topic' else 'support'].append({'id':str(r['id']),'name':r['data']['name']})
            return {'cards':visible(rows,chain(c,sub) if rows else ()),'texts':t,'speed':own['hiz']['hiz'] if 'hiz' in own else None,'topics':topics}
    def assets(self,sub):
        """Kişinin üzerindeki zimmet ve KKD teslimleri (Zimmet Paneli kayıtları); bedel, raf ve servis bilgisi dönmez."""
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True)
            items=c.execute("""SELECT z.id,z.data->>'no' AS no,k.data->>'ad' AS name,k.data->>'marka' AS brand,k.data->>'model' AS model,g.data->>'ad' AS category,z.data->>'seri' AS serial,z.data->>'d' AS given,z.data->>'st' AS state,z.data->>'tut' AS receipt
              FROM aidexa_people.hr_record z JOIN aidexa_people.hr_record k ON k.kind='zkalem' AND k.id=(z.data->>'k')::uuid JOIN aidexa_people.hr_record g ON g.kind='zkat' AND g.id=(k.data->>'cat')::uuid
              WHERE z.kind='zdemirbas' AND z.subject=%s AND z.data->>'st' IN ('Zimmette','İade bekliyor') ORDER BY z.data->>'d' DESC,z.id""",(sub,)).fetchall()
            gear=c.execute("""SELECT t.id,k.data->>'ad' AS name,k.data->>'std' AS standard,t.data->>'teslim' AS given,t.data->>'yen' AS renew,t.data->>'tut' AS receipt
              FROM aidexa_people.hr_record t JOIN aidexa_people.hr_record k ON k.kind='kk' AND k.id=(t.data->>'k')::uuid WHERE t.kind='kkt' AND t.subject=%s AND t.data->>'durum'='Aktif' ORDER BY t.data->>'yen',t.id""",(sub,)).fetchall()
            # EXA-144: kişinin üzerindeki araç ve o araçtaki demirbaşlar aynı listede görünür
            items+=c.execute("""SELECT a.no AS id,a.no,v.plaka||' '||v.ad AS name,'' AS brand,'' AS model,'Araç' AS category,v.plaka AS serial,a.veris::text AS given,'Zimmette' AS state,a.tutanak AS receipt
              FROM aidexa_people.filo_zimmet a JOIN aidexa_people.filo_arac v ON v.id=a.arac WHERE a.kisi=%s AND a.iade IS NULL ORDER BY a.veris DESC,a.id""",(sub,)).fetchall()
            items+=c.execute("""SELECT z.id,z.data->>'no' AS no,k.data->>'ad' AS name,k.data->>'marka' AS brand,k.data->>'model' AS model,g.data->>'ad' AS category,z.data->>'seri' AS serial,z.data->>'d' AS given,z.data->>'st' AS state,z.data->>'tut' AS receipt
              FROM aidexa_people.filo_zimmet a JOIN aidexa_people.hr_record z ON z.kind='zdemirbas' AND z.data->>'arac'=a.arac::text JOIN aidexa_people.hr_record k ON k.kind='zkalem' AND k.id=(z.data->>'k')::uuid JOIN aidexa_people.hr_record g ON g.kind='zkat' AND g.id=(k.data->>'cat')::uuid
              WHERE a.kisi=%s AND a.iade IS NULL ORDER BY z.data->>'d' DESC,z.id""",(sub,)).fetchall()
        return {'items':items,'gear':gear,'today':today().isoformat()}
    def manage(self):
        with self.store.tx() as c:
            rows=c.execute('SELECT id,kind,key,data,active,version FROM aidexa_people.page_definition ORDER BY kind,(data->>%s)::int NULLS LAST,key',('sort',)).fetchall()
            log=c.execute("SELECT l.id,l.kind,l.action,l.old_data,l.new_data,l.created_at,p.first_name,p.last_name FROM aidexa_people.hr_definition_log l LEFT JOIN aidexa_people.person p ON p.subject=l.actor WHERE l.kind IN ('page_text','feedback_topic','support_topic','announcement','page_reset') ORDER BY l.id DESC LIMIT 100").fetchall()
            gone=c.execute('SELECT kind,id FROM aidexa_people.page_item_removed').fetchall()
            ann=c.execute("SELECT n.id,n.payload,n.active,n.version FROM aidexa_people.content n WHERE n.kind='announcement' AND NOT EXISTS(SELECT 1 FROM aidexa_people.page_item_removed r WHERE r.kind='announcement' AND r.id=n.id::text) ORDER BY n.payload->>'date' DESC,n.id LIMIT 2000").fetchall()
        return {'today':today().isoformat(),'texts':{g:{'values':{**d,**next((r['data'] for r in rows if r['kind']=='page_text' and r['key']==g),{})},'version':next((r['version'] for r in rows if r['kind']=='page_text' and r['key']==g),None)} for g,d in TEXTS.items()},
                'topics':[{'id':str(r['id']),'type':'feedback' if r['kind']=='feedback_topic' else 'support','name':r['data']['name'],'unitId':r['data']['unitId'],'active':r['active'],'version':r['version']} for r in rows if r['kind']!='page_text'],
                'announcements':[dict(r,id=str(r['id'])) for r in ann],'removed':[{'kind':r['kind'],'id':r['id']} for r in gone],
                'log':[{'id':r['id'],'kind':r['kind'],'action':r['action'],'old':r['old_data'],'new':r['new_data'],'by':' '.join(filter(None,(r['first_name'],r['last_name']))) or None,'at':r['created_at'].isoformat()} for r in log]}
    def _save(self,c,actor,kind,ident,key,data,active,old):
        from psycopg.types.json import Jsonb
        r=c.execute('INSERT INTO aidexa_people.page_definition(id,kind,key,data,active) VALUES(%s,%s,%s,%s,%s) ON CONFLICT(id) DO UPDATE SET key=EXCLUDED.key,data=EXCLUDED.data,active=EXCLUDED.active,version=aidexa_people.page_definition.version+1,updated_at=clock_timestamp() RETURNING version',(ident,kind,key,Jsonb(data),active)).fetchone()
        self._log(c,actor,kind,ident,'update' if old else 'add',dict(old['data'],active=old['active']) if old else None,dict(data,active=active));return {'id':str(ident),'version':r['version']}
    def put_text(self,actor,group,d):
        from uuid import uuid4
        shape(d,('version','values'));data=text_values(group,d['values'])
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)',(LOCK,))
            old=c.execute("SELECT * FROM aidexa_people.page_definition WHERE kind='page_text' AND key=%s FOR UPDATE",(group,)).fetchone()
            if (old['version'] if old else None)!=(version(d['version']) if d['version'] is not None else None): raise Conflict(CHANGED)
            return self._save(c,actor,'page_text',old['id'] if old else uuid4(),group,data,True,old)
    def put_topic(self,actor,ident,d):
        kind,name,unit,active=topic_values(d);ident=uuid(ident)
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)',(LOCK,))
            old=c.execute('SELECT * FROM aidexa_people.page_definition WHERE id=%s FOR UPDATE',(ident,)).fetchone()
            if old and (old['kind']!=kind or d['version'] is None or old['version']!=version(d['version'])): raise Conflict(CHANGED)
            if not old and d['version'] is not None: raise Conflict('Kayıt silinmiş. Güncel bilgiyi yeniden alın')
            if c.execute('SELECT 1 FROM aidexa_people.page_definition WHERE kind=%s AND key=%s AND id<>%s',(kind,_fold(name),ident)).fetchone(): raise Conflict('Bu konu zaten var')
            if unit and (not old or old['data']['unitId']!=unit): self._units(c,[unit])
            if not active: self._last(c,kind,ident)
            sort=old['data']['sort'] if old else c.execute('SELECT COALESCE(MAX((data->>%s)::int),0)+1 AS n FROM aidexa_people.page_definition WHERE kind=%s',('sort',kind)).fetchone()['n']
            return self._save(c,actor,kind,ident,_fold(name),{'name':name,'unitId':unit,'sort':sort},active,old)
    def _last(self,c,kind,ident):
        if not c.execute('SELECT 1 FROM aidexa_people.page_definition WHERE kind=%s AND active AND id<>%s LIMIT 1',(kind,ident)).fetchone(): raise Conflict('En az bir seçenek yayında kalmalı')
    def delete_topic(self,actor,ident,d):
        shape(d,('version',));v=version(d['version']);ident=uuid(ident)
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)',(LOCK,))
            r=c.execute("SELECT * FROM aidexa_people.page_definition WHERE id=%s AND kind<>'page_text' FOR UPDATE",(ident,)).fetchone()
            if not r: raise Missing('Konu bulunamadı')
            if r['version']!=v: raise Conflict(CHANGED)
            self._last(c,r['kind'],ident)
            c.execute('DELETE FROM aidexa_people.page_definition WHERE id=%s',(ident,));self._log(c,actor,r['kind'],ident,'delete',dict(r['data'],active=r['active']),None)
        return {'deleted':True}
    def reset(self,actor,d):
        """Bileşen ayarları ve kart metinleri başlangıca döner; duyuru, konu ve içerik kayıtlarına dokunulmaz. Eski hâl günlükte durur."""
        shape(d,())
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216050)');c.execute('SELECT pg_advisory_xact_lock(%s)',(LOCK,))
            a=c.execute("DELETE FROM aidexa_people.hr_definition WHERE kind='component' RETURNING id,data,active").fetchall()
            b=c.execute("DELETE FROM aidexa_people.page_definition WHERE kind='page_text' RETURNING id,data,active").fetchall()
            for kind,l in (('component',a),('page_text',b)):
                for r in l: self._log(c,actor,kind,r['id'],'delete',dict(r['data'],active=r['active']),None)
        return {'reset':len(a)+len(b)}
    def put_announcement(self,actor,ident,d):
        shape(d,('version','active','payload'));p=announcement_values(d['payload']);active=boolean(d['active']);ident=uuid(ident)
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216004)')
            old=c.execute("SELECT * FROM aidexa_people.content WHERE kind='announcement' AND id=%s FOR UPDATE",(ident,)).fetchone()
            if (old['version'] if old else None)!=(version(d['version']) if d['version'] is not None else None): raise Conflict(CHANGED)
            if old and self._gone(c,'announcement',str(ident)): raise Missing('Duyuru silinmiş')
            was=old['payload'] if old else {'senderUnitId':None,'unitIds':[]}
            self._units(c,{x for x in [p['senderUnitId'],*p['unitIds']] if x!=was['senderUnitId'] and x not in was['unitIds']})
            Content(self.store)._save(c,'announcement',ident,p,active,'manual',old)
            self._log(c,actor,'announcement',ident,'update' if old else 'add',{'title':was['title'],'active':old['active']} if old else None,{'title':p['title'],'active':active})
        return {'id':str(ident)}
    def _gone(self,c,kind,ident): return c.execute('SELECT 1 FROM aidexa_people.page_item_removed WHERE kind=%s AND id=%s',(kind,ident)).fetchone() is not None
    def remove(self,actor,kind,ident,d):
        """Listeden sil: kayıt yayından kalkar ve yönetim listesinden düşer; satırı ve geçmişi durur."""
        shape(d,('version',));v=version(d['version'])
        with self.store.tx() as c:
            if kind in ('announcement','daily','news','price'):
                ident=uuid(ident);c.execute('SELECT pg_advisory_xact_lock(8216004)')
                r=c.execute('SELECT * FROM aidexa_people.content WHERE kind=%s AND id=%s FOR UPDATE',(kind,ident)).fetchone();self._same(r,v)
                Content(self.store)._save(c,kind,ident,r['payload'],False,'manual',r)  # manual: otomatik kaynak bunu yeniden yayına almaz
                if kind=='announcement': self._log(c,actor,kind,ident,'delete',{'title':r['payload']['title'],'active':r['active']},None)
            elif kind=='recognition':
                ident=uuid(ident);r=c.execute('SELECT version FROM aidexa_people.recognition WHERE id=%s FOR UPDATE',(ident,)).fetchone();self._same(r,v)
                c.execute('UPDATE aidexa_people.recognition SET active=false,version=version+1 WHERE id=%s',(ident,))
            elif kind=='life':
                ident=uuid(ident);r=c.execute('SELECT version,status FROM aidexa_people.life_news WHERE id=%s FOR UPDATE',(ident,)).fetchone();self._same(r,v)
                if r['status'] not in ('rejected','withdrawn'): c.execute("UPDATE aidexa_people.life_news SET status='withdrawn',version=version+1 WHERE id=%s",(ident,))
            elif kind=='city':
                from .city import code
                ident=code(ident);c.execute('SELECT pg_advisory_xact_lock(8216006)');r=c.execute('SELECT version FROM aidexa_people.city WHERE code=%s FOR UPDATE',(ident,)).fetchone();self._same(r,v)
                if c.execute('SELECT 1 FROM aidexa_people.units WHERE city_code=%s AND active LIMIT 1',(ident,)).fetchone(): raise Conflict('Bu şehre bağlı birim var; önce birimin şehrini değiştirin')
                c.execute('UPDATE aidexa_people.city SET active=false,version=version+1 WHERE code=%s',(ident,))
            elif kind=='calendar':
                from .calendar_service import revoke
                ident=uuid(ident);c.execute('SELECT pg_advisory_xact_lock(8216005)');r=c.execute('SELECT * FROM aidexa_people.calendar_entry WHERE id=%s FOR UPDATE',(ident,)).fetchone();self._same(r,v)
                c.execute('UPDATE aidexa_people.calendar_entry SET active=false,version=version+1 WHERE id=%s',(ident,));revoke(c,[r])
            else: raise Missing('Kayıt türü bulunamadı')
            c.execute('INSERT INTO aidexa_people.page_item_removed(kind,id,actor) VALUES(%s,%s,%s) ON CONFLICT DO NOTHING',(kind,str(ident),actor))
            self.store.audit(c,actor,str(ident),'page.'+kind+'.remove')
        return {'removed':True}
    def _same(self,r,v):
        if not r: raise Missing('Kayıt bulunamadı')
        if r['version']!=v: raise Conflict(CHANGED)
    def revise_news(self,actor,ident,d):
        """İK metni değiştirirse kişinin önceki onayı geçersizdir: kayıt yeniden onay bekler ve yayından kalkar."""
        from .social import news_fields
        shape(d,('version','news'));ident=uuid(ident);v=version(d['version']);cat,title,msg,aud,a,b,consent,event=news_fields(d['news'])
        if consent: raise Invalid('Personel onayı gerekli; İK yalnız onay taslağı oluşturabilir')
        with self.store.tx() as c:
            r=c.execute('SELECT * FROM aidexa_people.life_news WHERE id=%s FOR UPDATE',(ident,)).fetchone();self._same(r,v)
            p=self.store.lock(c,r['subject'],staff=True)
            if aud=='unit' and not p['unit_id']: raise Invalid('Personelin birimi tanımlanmamış')
            c.execute("UPDATE aidexa_people.life_news SET category=%s,title=%s,message=%s,audience=%s,unit_id=%s,starts=%s,ends=%s,event_date=%s,status='consent',consent_at=NULL,approved_at=NULL,version=version+1 WHERE id=%s",(cat,title,msg,aud,p['unit_id'] if aud=='unit' else None,a,b,event,ident))
            self.store.audit(c,actor,r['subject'],'life_news.revise')
        return {'version':v+1,'status':'consent'}
    def revise_recognition(self,actor,ident,d):
        shape(d,('version','title','message','active'),('date',));on_=day(d['date']) if d.get('date') else None
        if on_ and on_>today(): raise Invalid('Takdir tarihi gelecekte olamaz')
        ident=uuid(ident);v=version(d['version']);t,m,on=text(d['title'],160),text(d['message'],1200),boolean(d['active'])
        with self.store.tx() as c:
            r=c.execute('SELECT version,subject FROM aidexa_people.recognition WHERE id=%s FOR UPDATE',(ident,)).fetchone();self._same(r,v)
            if self._gone(c,'recognition',str(ident)): raise Missing('Takdir silinmiş')
            c.execute('UPDATE aidexa_people.recognition SET title=%s,message=%s,active=%s,given_on=COALESCE(%s,given_on),version=version+1 WHERE id=%s',(t,m,on,on_,ident));self.store.audit(c,actor,r['subject'],'recognition.revise')
        return {'version':v+1}
