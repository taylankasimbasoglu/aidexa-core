"""EXA-121: İzin Takvimi'nin İK işlemleri: izin türü, kıdem hakkı, devir ve birim eşiği tanımları, İK adına giriş, vekil değiştirme.

Kanuni türün adı, süresi ve ücreti değişmez; tür silinmez ve pasife alınmaz. Kıdem hakkı yalnız kanuni asgarinin üstüne ek gün alır.
Devir kuralı ve kıdem hakkı bakiye girişine öneri verir: İK'nın doğruladığı bakiyeyi ve sonuçlanmış talebi değiştirmez.
Birim eşiği uyarıdır, onayı engellemez.
"""
from datetime import date
from .db import uuid
from .domain import *
from .ik_erisim import KENDI_KAYDI
from .leave import LeaveWorkflow,request_values

APPROVALS=('manager','manager_hr','hr')
DURATIONS=('workday','week','request','tenure','report')
PAYS=('paid','unpaid','sgk')
REPORT_BACKDATE=30     # rapor türü: kullanıcı kararı 25.12.2026
ANNUAL_PART=10         # 4857 md. 56: yıllık iznin bir bölümü 10 günden az olamaz
STATUTORY=(14,20,26)   # 4857 md. 53: 1-5 yıl, 5-15 yıl, 15 yıl ve üzeri
AGE_MIN=20             # 4857 md. 53: 18 yaş ve altı ile 50 yaş ve üzeri
LOCK=8216065


def _int(v,a,b,ad):
    if type(v) is not int or not a<=v<=b: raise Invalid(f'{ad} {a} ile {b} arasında tam sayı olmalı')
    return v

def _pick(v,allowed,msg):
    if not isinstance(v,str) or v not in allowed: raise Invalid(msg)
    return v

def _fold(v): return ' '.join(v.replace('İ','i').replace('I','ı').lower().split())

def type_code(ident):
    """Yeni türün kodu istemcinin ürettiği kimlikten türer: aynı istek iki kez gelirse ikinci tür açılmaz."""
    return 'c_'+uuid(ident).hex[:30].translate(str.maketrans('0123456789abcdef','abcdefghijklmnop'))

def type_values(d,old=None):
    """leave_type sütunları. old: mevcut satır; kanuni türde yalnız bildirim, ardışık gün, belge ve onay akışı değişir."""
    shape(d,('version','name','hint','duration','days','pay','noticeDays','maxRun','approval','document'))
    notice=_int(d['noticeDays'],0,90,'Asgari bildirim süresi'); run=_int(d['maxRun'],0,365,'Ardışık gün sınırı')
    out={'hint':text(d['hint'],200,False),'notice_days':notice,'max_run':run,'approval':_pick(d['approval'],APPROVALS,'Onay akışını seçin'),'document_name':text(d['document'],80,False)}
    if old and old['locked']:
        if notice and not old['uses_balance']: raise Invalid('Kanuni izinde asgari bildirim süresi konulamaz')
        least=ANNUAL_PART if old['uses_balance'] else old['fixed_days'] or old['yearly_days']
        if run and (least is None or run<least): raise Invalid(f'Bu kanuni izinde ardışık gün sınırı {least} günden az olamaz' if least else 'Rapor izninde ardışık gün sınırı konulamaz')
        return out
    name=text(d['name'],80)
    if len(name)<2: raise Invalid('İzin türünün adı en az 2 karakter olmalı')
    kind=_pick(d['duration'],DURATIONS,'Süre türünü seçin'); pay=_pick(d['pay'],PAYS,'Ücret durumunu seçin'); n=d['days']
    if kind in ('tenure','report'): n=None
    elif not (kind=='request' and n is None): n=_int(n,1,52 if kind=='week' else 365,'Süre')
    if kind=='report' and notice: raise Invalid('Rapor türünde asgari bildirim süresi konulamaz')
    if kind=='tenure' and pay!='paid': raise Invalid('Yıllık izin bakiyesinden düşen tür ücretli olmalı')
    fixed=n*7 if kind=='week' else None
    if run and fixed and run<fixed: raise Invalid('Ardışık gün sınırı izin süresinden az olamaz')
    return dict(out,name=name,duration_kind=kind,fixed_days=fixed,max_days=n if kind in ('workday','request') else None,uses_balance=kind=='tenure',
                paid=pay=='paid',sgk=pay=='sgk',backdate_days=REPORT_BACKDATE if kind=='report' else 0)

def setting_values(key,d):
    if key=='tenure':
        shape(d,('b1','b2','b3')); return {k:_int(d[k],0,30,'Kurum ek hakkı') for k in ('b1','b2','b3')}
    if key=='carry':
        shape(d,('on','when','max')); return {'on':boolean(d['on']),'when':_pick(d['when'],('year_end','anniversary'),'Devir zamanını seçin'),'max':_int(d['max'],0,60,'Azami devir')}
    shape(d,('limit',)); return {'limit':_int(d['limit'],1,50 if key=='threshold' else 5000,'Eşik')}

def _years_after(d,n):
    try: return d.replace(year=d.year+n)
    except ValueError: return date(d.year+n,3,1)

def _completed(start,now): return now.year-start.year-(now<_years_after(start,now.year-start.year))

def entitlement(start,birth,extra,now):
    """Yıllık hak (gün): kanuni asgari, yaş kuralı ve kurum ek hakkı. Kıdemi bilinmeyende None, bir yılı dolmayanda 0."""
    if start is None or start>now: return None
    if now<_years_after(start,1): return 0
    band=0 if now<=_years_after(start,5) else 1 if now<_years_after(start,15) else 2; n=STATUTORY[band]
    if birth is not None and not 18<_completed(birth,now)<50: n=max(n,AGE_MIN)
    return n+extra['b'+str(band+1)]

def carry_due(rule,balance,start,now):
    """Bakiye doğrulandıktan sonra dönem değiştiyse önerilen devir günü; kural kapalıysa ya da dönem değişmediyse None."""
    if not rule or not rule['on'] or balance['as_of'] is None: return None
    if rule['when']=='year_end': turn=date(now.year,1,1)
    elif start is None or start>now: return None
    else: turn=_years_after(start,_completed(start,now))
    if balance['as_of']>=turn: return None
    return max(min(balance['carry']+balance['earned']-balance['used'],rule['max']),0)


class LeaveAdmin:
    def __init__(self,store): self.store=store; self.flow=LeaveWorkflow(store)
    # ---- okuma
    def overview(self):
        """LeaveWorkflow.overview'a tanımlar ve kişi başına hesaplanan hak eklenir."""
        out=self.flow.overview(); now=out['today']
        with self.store.tx() as c:
            types=c.execute('SELECT t.*,(SELECT count(*) FROM aidexa_people.leave_request r WHERE r.kind=t.code) AS used FROM aidexa_people.leave_type t ORDER BY sort_order,code').fetchall()
            rows=c.execute('SELECT key,data,version FROM aidexa_people.leave_setting').fetchall()
            dates={r['subject']:r for r in c.execute("SELECT p.subject,p.start_date,d.birth_date FROM aidexa_people.person p LEFT JOIN aidexa_people.person_detail d ON d.subject=p.subject WHERE p.active AND p.account_type='staff'").fetchall()}
        s={r['key']:r for r in rows}; extra=s['tenure']['data'] if 'tenure' in s else {'b1':0,'b2':0,'b3':0}; rule=s['carry']['data'] if 'carry' in s else None
        for p in out['people']:
            d=dates.get(p['subject'],{'start_date':None,'birth_date':None})
            p['entitled']=entitlement(d['start_date'],d['birth_date'],extra,now); p['carry_due']=carry_due(rule,p,d['start_date'],now)
        return dict(out,allTypes=types,settings={k:{'data':r['data'],'version':r['version']} for k,r in s.items()})
    # ---- tanımlar
    def _log(self,c,actor,target,action,old,new):
        from psycopg.types.json import Jsonb
        c.execute('INSERT INTO aidexa_people.leave_definition_log(target,action,actor,old_data,new_data) VALUES(%s,%s,%s,%s,%s)',(target,action,actor,Jsonb(old) if old is not None else None,Jsonb(new) if new is not None else None))
        self.store.audit(c,actor,target,'leave_definition.'+action)
    def _type(self,c,code,v):
        r=c.execute('SELECT t.*,EXISTS(SELECT 1 FROM aidexa_people.leave_request r WHERE r.kind=t.code) AS used FROM aidexa_people.leave_type t WHERE code=%s FOR UPDATE OF t',(code,)).fetchone()
        if r is None: raise Missing('İzin türü bulunamadı')
        if r['version']!=version(v): raise Conflict('İzin türü değişti. Güncel bilgiyi yeniden alın')
        return r
    def put_type(self,actor,ident,d):
        new=d.get('version') is None; code=type_code(ident) if new else ident
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)',(LOCK,))
            old=None if new else self._type(c,code,d['version']); vals=type_values(d,old)
            if 'name' in vals and any(_fold(r['name'])==_fold(vals['name']) for r in c.execute('SELECT name FROM aidexa_people.leave_type WHERE code<>%s',(code,)).fetchall()): raise Conflict('Bu adla bir izin türü zaten var')
            if new:
                if c.execute('SELECT 1 FROM aidexa_people.leave_type WHERE code=%s',(code,)).fetchone(): raise Conflict('Bu izin türü zaten eklendi')
                n=c.execute('SELECT COALESCE(max(sort_order),0)+10 AS n FROM aidexa_people.leave_type').fetchone()['n']; row=dict(vals,code=code,sort_order=n,legal_ref='')
                c.execute('INSERT INTO aidexa_people.leave_type('+','.join(row)+') VALUES('+','.join(['%s']*len(row))+')',tuple(row.values()))
                self._log(c,actor,code,'add',None,vals); return {'code':code,'version':1}
            # Onaylı kayıtların bakiye ve puantaj hesabı türün süre türünü ve ücretini okur; kullanılmış türde bunlar değişmez.
            if old['used'] and any(k in vals and vals[k]!=old[k] for k in ('uses_balance','paid','sgk')): raise Conflict('Kullanılmış türün ücreti ve bakiye etkisi değiştirilemez; pasife alıp yeni tür ekleyin')
            r=c.execute('UPDATE aidexa_people.leave_type SET '+','.join(k+'=%s' for k in vals)+',version=version+1 WHERE code=%s RETURNING version',tuple(vals.values())+(code,)).fetchone()
            self._log(c,actor,code,'update',{k:old[k] for k in vals},vals); return {'code':code,'version':r['version']}
    def set_active(self,actor,code,d):
        shape(d,('version','active')); on=boolean(d['active'])
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)',(LOCK,)); old=self._type(c,code,d['version'])
            if old['locked'] and not on: raise Conflict('Kanuni izin türü pasife alınamaz')
            if old['active']==on: raise Conflict('İzin türü zaten bu durumda')
            r=c.execute('UPDATE aidexa_people.leave_type SET active=%s,version=version+1 WHERE code=%s RETURNING version',(on,code)).fetchone()
            self._log(c,actor,code,'update',{'active':old['active']},{'active':on}); return {'code':code,'version':r['version']}
    def delete_type(self,actor,code,d):
        shape(d,('version',))
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)',(LOCK,)); old=self._type(c,code,d['version'])
            if old['locked']: raise Conflict('Kanuni izin türü silinemez')
            if old['used']: raise Conflict('Kullanılmış izin türü silinemez; pasife alın')
            c.execute('DELETE FROM aidexa_people.leave_type WHERE code=%s',(code,))
            self._log(c,actor,code,'delete',{k:old[k] for k in ('name','duration_kind','fixed_days','max_days','paid','sgk','active')},None); return {'deleted':True}
    def order(self,actor,d):
        """previous: ekranın bildiği sıra; başka oturum sırayı değiştirmişse yeni sıra yazılmaz."""
        shape(d,('previous','codes')); a,b=d['previous'],d['codes']
        if not all(isinstance(x,list) and all(isinstance(k,str) for k in x) for x in (a,b)): raise Invalid('Sıralama geçersiz')
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)',(LOCK,))
            now=[r['code'] for r in c.execute('SELECT code FROM aidexa_people.leave_type ORDER BY sort_order,code').fetchall()]
            if now!=a: raise Conflict('İzin türü sırası değişti. Güncel bilgiyi yeniden alın')
            if sorted(b)!=sorted(now): raise Invalid('Sıralama bütün izin türlerini içermeli')
            for i,k in enumerate(b): c.execute('UPDATE aidexa_people.leave_type SET sort_order=%s WHERE code=%s AND sort_order<>%s',((i+1)*10,k,(i+1)*10))
            self._log(c,actor,'order','order',{'codes':a},{'codes':b}); return {'codes':b}
    def put_setting(self,actor,key,d):
        """data=None: birime özel eşik (ya da varsayılan eşik) kaldırılır."""
        from psycopg.types.json import Jsonb
        shape(d,('version','data')); unit=None
        if key not in ('tenure','carry','threshold'): unit=uuid(key); key=str(unit)
        data=None if d['data'] is None and key not in ('tenure','carry') else setting_values(key,d['data'])
        with self.store.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(%s)',(LOCK,))
            if unit is not None and data is not None:
                if not c.execute('SELECT 1 FROM aidexa_people.units WHERE id=%s AND active',(unit,)).fetchone(): raise Invalid('Aktif birim seçin')
                n=c.execute("SELECT count(*) AS n FROM aidexa_people.person WHERE unit_id=%s AND active AND account_type='staff'",(unit,)).fetchone()['n']
                if data['limit']>n: raise Invalid(f'Eşik birimdeki kişi sayısından ({n}) büyük olamaz')
            old=c.execute('SELECT data,version FROM aidexa_people.leave_setting WHERE key=%s FOR UPDATE',(key,)).fetchone()
            if (old is None)!=(d['version'] is None) or old and old['version']!=version(d['version']): raise Conflict('Tanım değişti. Güncel bilgiyi yeniden alın')
            if data is None:
                if old is None: raise Missing('Tanım bulunamadı')
                c.execute('DELETE FROM aidexa_people.leave_setting WHERE key=%s',(key,)); self._log(c,actor,key,'delete',old['data'],None); return {'key':key,'version':None}
            r=c.execute('INSERT INTO aidexa_people.leave_setting(key,data) VALUES(%s,%s) ON CONFLICT(key) DO UPDATE SET data=EXCLUDED.data,version=aidexa_people.leave_setting.version+1,updated_at=clock_timestamp() RETURNING version',(key,Jsonb(data))).fetchone()
            self._log(c,actor,key,'update' if old else 'add',old['data'] if old else None,data); return {'key':key,'version':r['version']}
    # ---- İK adına giriş ve vekil
    def enter(self,actor,sub,ident,d):
        """Personelin kendi talebiyle aynı kurallar; ayrıca belge zorunluluğu ve yeterli bakiye aranır. Talep onay bekleyerek açılır."""
        d=dict(d); doc=text(d.pop('document',''),120,False)
        return self.flow.open(sub,uuid(ident),request_values(d),entered_by=actor,document=doc)
    def deputy(self,actor,sub,ident,d,own=True):
        """Vekil kural dışı da seçilebilir (İK'nın ataması onay sayılır); vekalet yetki devretmez."""
        shape(d,('version','deputy')); v=version(d['version']); dep=subject(d['deputy']); ident=uuid(ident)
        if dep==sub: raise Invalid('Vekil eden ile vekil aynı kişi olamaz')
        if not own and actor==dep: raise Forbidden(KENDI_KAYDI)
        with self.store.tx() as c:
            who={s:self.store.lock(c,s,staff=True) for s in sorted((sub,dep))}
            r=c.execute('SELECT * FROM aidexa_people.leave_request WHERE id=%s AND subject=%s FOR UPDATE',(ident,sub)).fetchone()
            if not r: raise Missing('İzin talebi bulunamadı')
            if r['version']!=v: raise Conflict('Talep güncellendi')
            if r['status'] not in ('pending','approved') or r['ends']<today(): raise Conflict('Yalnız bekleyen ya da süren izinde vekil değiştirilebilir')
            if r['deputy']==dep: raise Conflict('Bu kişi zaten vekil')
            k={'p':sub,'v':dep,'a':r['starts'],'b':r['ends']}
            if c.execute("SELECT 1 FROM aidexa_people.leave_request WHERE subject=%(v)s AND status='approved' AND starts<=%(b)s AND ends>=%(a)s LIMIT 1",k).fetchone(): raise Conflict('Seçilen vekil bu tarihlerde izinli')
            if c.execute("SELECT 1 FROM aidexa_people.staff_delegation WHERE principal=%(p)s AND status='active' AND starts<=%(b)s AND ends>=%(a)s LIMIT 1",k).fetchone(): raise Conflict('Bu kişinin izin tarihlerinde izin dışı bir vekalet kaydı var')
            out=c.execute('UPDATE aidexa_people.leave_request SET deputy=%s,deputy_by=%s,deputy_at=clock_timestamp(),version=version+1,updated_at=clock_timestamp() WHERE id=%s RETURNING id,version',(dep,actor,ident)).fetchone()
            name=(who[sub]['first_name']+' '+who[sub]['last_name']).strip(); span=r['starts'].strftime('%d.%m.%Y')+' – '+r['ends'].strftime('%d.%m.%Y')
            self.flow._notify(c,dep,ident,'deputy',f'Vekâlet · {name} izinde, vekili sizsiniz · {span}',r['starts'],out['version'])
            if r['deputy']: self.flow._notify(c,r['deputy'],ident,'deputy',f'Vekâlet kaldırıldı · {name} · {span}',r['starts'],out['version'])
            self.store.audit(c,actor,sub,'leave.deputy'); self.store.bump(c,sub); return out
