"""EXA-121: İnsan Kaynakları tanımları: mesai şablonu, vardiya, vardiya ataması, okuyucu, mobil konum, vekalet kuralı, Benim Sayfam bileşenleri;
rapor şablonu, hatırlatma kuralı, puantör ve kurum ayarları (ik_ayar.py).

Her tür kendi doğrulayıcısından geçer. Birime atanmış vardiyanın mesai şablonu puantajdaki haftalık iş gününü belirler (vardiya.py);
okuyucu ve konum tanımları yalnız kayıttır. Bileşen ayarı Benim Sayfam'da kartın görünmesini belirler (cards); kişisel veri yetkisini değiştirmez.
"""
import re
from . import ik_ayar
from .db import uuid
from .domain import *

KINDS_HR=('worktime','shift','shift_unit','reader','place','delegation_rule','component')+ik_ayar.TURLER
COMPONENTS=('announcements','inspiration','achievements','colleagues','recognition','aidPrices','city','images','auto','weather','clock','holidays','events','celebrate','tenure','badge','leave','family','development','feedback','support')
RULE={'scope':'parent','group':'equal','maxDays':60,'overLimit':True,'expired':'fade'}


def _in(v,allowed,msg):
    if not isinstance(v,str) or v not in allowed: raise Invalid(msg)
    return v

def _int(v,a,b,ad):
    if type(v) is not int or not a<=v<=b: raise Invalid(f'{ad} {a} ile {b} arasında tam sayı olmalı')
    return v

def _num(v,a,b,ad):
    if isinstance(v,bool) or not isinstance(v,(int,float)) or not a<=v<=b: raise Invalid(f'{ad} {a} ile {b} arasında olmalı')
    return round(float(v),6)

def _clock(v):
    if not isinstance(v,str) or not re.fullmatch(r'([01][0-9]|2[0-3]):[0-5][0-9]',v): raise Invalid('Saati ss:dd biçiminde girin')
    return int(v[:2])*60+int(v[3:])

def _name(v,limit):
    v=text(v,limit)
    if len(v)<3: raise Invalid('Ad en az 3 karakter olmalı')
    return v

def _fold(v): return ' '.join(v.replace('İ','i').replace('I','ı').lower().split())

def _hours(start,end,rest,night):
    """Net çalışma süresi (dk). 4857 sayılı Kanun: günlük en çok 11 saat (md. 63), ara dinlenmesi en az 15/30/60 dk (md. 68)."""
    a,b=_clock(start),_clock(end);rest=_int(rest,0,180,'Mola')
    if a==b or (b<a and not night): raise Invalid('Bitiş saati başlangıçtan sonra olmalı')
    net=(b-a)%1440-rest
    if net<60: raise Invalid('Net çalışma süresi en az 1 saat olmalı')
    if net>660: raise Invalid('Günlük çalışma 11 saati aşamaz')
    least=15 if net<=240 else 30 if net<=450 else 60
    if rest<least: raise Invalid(f'Bu süre için mola en az {least} dakika olmalı')
    return net


def values(kind,d,now=None):
    """(benzersiz anahtar, temizlenmiş kayıt)."""
    if kind=='worktime':
        shape(d,('name','start','end','rest','tolerance','days','default'));name=_name(d['name'],60)
        net=_hours(d['start'],d['end'],d['rest'],False);days=_int(d['days'],1,6,'Haftalık gün')
        if net*days>2700: raise Invalid('Haftalık çalışma 45 saati aşamaz')
        return _fold(name),{'name':name,'start':d['start'],'end':d['end'],'rest':d['rest'],'tolerance':_int(d['tolerance'],0,60,'Tolerans'),'days':days,'default':boolean(d['default'])}
    if kind=='shift':
        shape(d,('name','start','end','rest','worktimeId'));name=_name(d['name'],40);_hours(d['start'],d['end'],d['rest'],True)
        return _fold(name),{'name':name,'start':d['start'],'end':d['end'],'rest':d['rest'],'worktimeId':str(uuid(d['worktimeId']))}
    if kind=='shift_unit':
        shape(d,('unitId','shiftId','starts'));u,s,a=str(uuid(d['unitId'])),str(uuid(d['shiftId'])),day(d['starts'])
        if a<(now or today()): raise Invalid('Başlangıç tarihi geçmişte olamaz')
        return u+':'+s,{'unitId':u,'shiftId':s,'starts':a.isoformat()}
    if kind=='reader':
        shape(d,('name','unitId','state'));name,u=_name(d['name'],60),str(uuid(d['unitId']))
        return u+':'+_fold(name),{'name':name,'unitId':u,'state':_in(d['state'],('on','service','off'),'Cihaz durumunu seçin')}
    if kind=='place':
        shape(d,('unitId','mode','lat','lng','radius'));u=str(uuid(d['unitId']))
        return u,{'unitId':u,'mode':_in(d['mode'],('required','warn'),'Konum kuralını seçin'),'lat':_num(d['lat'],35.5,42.5,'Enlem'),'lng':_num(d['lng'],25.5,45,'Boylam'),'radius':_int(d['radius'],25,1000,'Yarıçap')}
    if kind=='delegation_rule':
        shape(d,tuple(RULE))
        return 'rule',{'scope':_in(d['scope'],('same','parent','tree'),'Birim kapsamını seçin'),'group':_in(d['group'],('equal','higher'),'Unvan grubu kuralını seçin'),
                       'maxDays':_int(d['maxDays'],1,365,'Azami süre'),'overLimit':boolean(d['overLimit']),'expired':_in(d['expired'],('fade','hide','normal'),'Liste görünümünü seçin')}
    if kind=='component':
        shape(d,('name','on','hideable','ownerUnitId','all','unitIds'));ids=d['unitIds']
        if not isinstance(ids,list) or len(ids)>500: raise Invalid('Birim seçimi geçersiz')
        ids=sorted({str(uuid(x)) for x in ids});own=d['ownerUnitId']
        return _in(d['name'],COMPONENTS,'Bileşen bulunamadı'),{'name':d['name'],'on':boolean(d['on']),'hideable':boolean(d['hideable']),'ownerUnitId':str(uuid(own)) if own is not None else None,'all':boolean(d['all']),'unitIds':ids}
    ek=ik_ayar.degerler(kind,d)
    if ek: return ek
    raise Missing('Tanım türü bulunamadı')


def visible(rows,chain):
    """Kişinin birim zincirine göre: kapalı ya da hedef kitlede olmadığı bileşenler ve kişinin kapatamadıkları."""
    chain={str(x) for x in chain};hidden,locked=[],[]
    for d in rows:
        if not d['on'] or not (d['all'] or chain&set(d['unitIds'])): hidden.append(d['name'])
        elif not d['hideable']: locked.append(d['name'])
    return {'hidden':sorted(hidden),'locked':sorted(locked)}


def rule(c):
    r=c.execute("SELECT data FROM aidexa_people.hr_definition WHERE kind='delegation_rule' AND key='rule'").fetchone()
    return dict(RULE,**r['data']) if r else dict(RULE)


class HrDefinitions:
    def __init__(self,store): self.store=store
    def listing(self):
        with self.store.tx() as c:
            rows=c.execute('SELECT id,kind,data,active,version,updated_at FROM aidexa_people.hr_definition ORDER BY kind,key LIMIT 5000').fetchall()
            log=c.execute("SELECT * FROM (SELECT l.id,l.kind,l.action,l.old_data,l.new_data,l.created_at,p.first_name,p.last_name,row_number() OVER(PARTITION BY CASE WHEN l.kind=ANY(%s) THEN 1 WHEN l.kind='component' THEN 2 ELSE 3 END ORDER BY l.id DESC) AS n FROM aidexa_people.hr_definition_log l LEFT JOIN aidexa_people.person p ON p.subject=l.actor) x WHERE n<=100 ORDER BY id DESC",(list(ik_ayar.TURLER),)).fetchall()
        return {'today':today().isoformat(),'rule':RULE,'items':[dict(r,id=str(r['id']),updated_at=r['updated_at'].isoformat()) for r in rows],
                'log':[{'id':r['id'],'kind':r['kind'],'action':r['action'],'old':r['old_data'],'new':r['new_data'],'by':' '.join(filter(None,(r['first_name'],r['last_name']))) or None,'at':r['created_at'].isoformat()} for r in log]}
    def _refs(self,c,kind,ident,data,active):
        """Başka kayda bağlı kurallar; tür kilidi altında çağrılır."""
        def one(k,i): return c.execute('SELECT data,active FROM aidexa_people.hr_definition WHERE kind=%s AND id=%s',(k,uuid(i))).fetchone()
        units=[data[k] for k in ('unitId','ownerUnitId') if data.get(k)]+data.get('unitIds',[])
        if units:
            found={str(r['id']) for r in c.execute('SELECT id FROM aidexa_people.units WHERE active AND id=ANY(%s::uuid[])',(units,)).fetchall()}
            if set(units)-found: raise Invalid('Aktif birim seçin')
        if kind=='shift':
            t=one('worktime',data['worktimeId'])
            if not t or not t['active']: raise Invalid('Etkin mesai şablonu seçin')
        if kind=='shift_unit':
            s=one('shift',data['shiftId'])
            if not s or not s['active']: raise Invalid('Etkin vardiya seçin')
        if kind=='worktime' and data['default'] and not active: raise Conflict('Varsayılan şablon kapatılamaz; önce başka şablonu varsayılan yapın')
        if kind in ('worktime','shift') and not active: self._unused(c,kind,ident)
    def _unused(self,c,kind,ident):
        if kind=='worktime' and c.execute("SELECT 1 FROM aidexa_people.hr_definition WHERE kind='shift' AND data->>'worktimeId'=%s LIMIT 1",(str(ident),)).fetchone(): raise Conflict('Bu şablonu kullanan vardiya var')
        if kind=='shift' and c.execute("SELECT 1 FROM aidexa_people.hr_definition WHERE kind='shift_unit' AND data->>'shiftId'=%s LIMIT 1",(str(ident),)).fetchone(): raise Conflict('Bu vardiyaya atanmış birim var')
    def _log(self,c,actor,kind,ident,action,old,new):
        from psycopg.types.json import Jsonb
        c.execute('INSERT INTO aidexa_people.hr_definition_log(kind,definition_id,action,actor,old_data,new_data) VALUES(%s,%s,%s,%s,%s,%s)',(kind,ident,action,actor,Jsonb(old) if old else None,Jsonb(new) if new else None))
        self.store.audit(c,actor,str(ident),'hr_definition.'+kind+'.'+action)
    def put(self,actor,kind,ident,d):
        from psycopg.types.json import Jsonb
        shape(d,('version','active','data'));active=boolean(d['active']);key,data=values(kind,d['data']);ident=uuid(ident)
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216050)')
            old=c.execute('SELECT kind,data,active,version FROM aidexa_people.hr_definition WHERE id=%s FOR UPDATE',(ident,)).fetchone()
            if old and (old['kind']!=kind or d['version'] is None or old['version']!=version(d['version'])): raise Conflict('Kayıt değişti. Güncel bilgiyi yeniden alın')
            if not old and d['version'] is not None: raise Conflict('Kayıt silinmiş. Güncel bilgiyi yeniden alın')
            if c.execute('SELECT 1 FROM aidexa_people.hr_definition WHERE kind=%s AND key=%s AND id<>%s',(kind,key,ident)).fetchone(): raise Conflict('Bu kayıt zaten var')
            self._refs(c,kind,ident,data,active)
            if kind in ik_ayar.TURLER: ik_ayar.denetle(c,actor,kind,data,active,old)
            if kind=='worktime':
                other=c.execute("SELECT id,data,active FROM aidexa_people.hr_definition WHERE kind='worktime' AND (data->>'default')::boolean AND id<>%s FOR UPDATE",(ident,)).fetchone()
                if data['default'] and other:
                    new=dict(other['data'],default=False)
                    c.execute('UPDATE aidexa_people.hr_definition SET data=%s,version=version+1,updated_at=clock_timestamp() WHERE id=%s',(Jsonb(new),other['id']))
                    self._log(c,actor,kind,other['id'],'update',dict(other['data'],active=other['active']),dict(new,active=other['active']))
                elif not data['default'] and not other:
                    if old: raise Conflict('Varsayılan şablon kalmalı; önce başka şablonu varsayılan yapın')
                    data['default']=True;active=True  # ilk şablon varsayılandır
            r=c.execute('INSERT INTO aidexa_people.hr_definition(id,kind,key,data,active) VALUES(%s,%s,%s,%s,%s) ON CONFLICT(id) DO UPDATE SET key=EXCLUDED.key,data=EXCLUDED.data,active=EXCLUDED.active,version=aidexa_people.hr_definition.version+1,updated_at=clock_timestamp() RETURNING version',(ident,kind,key,Jsonb(data),active)).fetchone()
            self._log(c,actor,kind,ident,'update' if old else 'add',dict(old['data'],active=old['active']) if old else None,dict(data,active=active))
        return {'id':str(ident),'version':r['version']}
    def delete(self,actor,kind,ident,d):
        shape(d,('version',));v=version(d['version']);ident=uuid(ident)
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216050)')
            r=c.execute('SELECT data,active,version FROM aidexa_people.hr_definition WHERE id=%s AND kind=%s FOR UPDATE',(ident,kind)).fetchone()
            if not r: raise Missing('Kayıt bulunamadı')
            if r['version']!=v: raise Conflict('Kayıt değişti. Güncel bilgiyi yeniden alın')
            if kind=='worktime' and r['data']['default']: raise Conflict('Varsayılan şablon silinemez; önce başka şablonu varsayılan yapın')
            if kind=='reader' and r['data']['state']!='off': raise Conflict('Yalnız pasif cihaz silinebilir')
            self._unused(c,kind,ident)
            if kind in ik_ayar.TURLER: ik_ayar.denetle(c,actor,kind,r['data'],r['active'],r,siliniyor=True)
            c.execute('DELETE FROM aidexa_people.hr_definition WHERE id=%s',(ident,))
            self._log(c,actor,kind,ident,'delete',dict(r['data'],active=r['active']),None)
        return {'deleted':True}
    def cards(self,sub):
        with self.store.tx() as c:
            rows=[r['data'] for r in c.execute("SELECT data FROM aidexa_people.hr_definition WHERE kind='component' AND active").fetchall()]
            chain=[] if not rows else [r['id'] for r in c.execute('WITH RECURSIVE z AS (SELECT u.id,u.parent_id FROM aidexa_people.person p JOIN aidexa_people.units u ON u.id=p.unit_id WHERE p.subject=%s UNION SELECT u.id,u.parent_id FROM aidexa_people.units u JOIN z ON u.id=z.parent_id) SELECT id FROM z',(sub,)).fetchall()]
        return visible(rows,chain)
