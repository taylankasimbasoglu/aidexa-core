"""PostgreSQL repository. SQL parameters only; one transaction per operation."""
import re
from contextlib import contextmanager
from contextvars import ContextVar
from uuid import UUID, uuid4
from .domain import *

vekaleten=ContextVar('aidexa_vekaleten',default=None)  # A-87: istek yalniz vekaletle gelen yetkiyle yapiliyorsa {'kisiler':(vekil olunan,...),'n':yazilan satir}


def uuid(v):
    try: return UUID(str(v))
    except (ValueError,TypeError): raise Invalid('Geçersiz kayıt kimliği') from None

def gecmis_kimligi(c,kim,olay='',aciklama=''):
    """EXA-109: islem suresince Gorev gecmisine (080) yazilacak kisi, olay ve aciklama."""
    c.execute("SELECT set_config('aidexa.gorev_kim',%s,true),set_config('aidexa.gorev_olay',%s,true),set_config('aidexa.gorev_aciklama',%s,true)",(kim,olay,aciklama))

UNIT_SELECT=('SELECT u.id,u.code,u.name,u.parent_id,u.active,u.version,u.unit_type_id,u.manager_title AS manager_title_raw,u.manager_subject,u.functional_unit_id,'
 't.name AS type_name,t.default_manager_title AS type_default_title,t.active AS type_active,'
 'mp.first_name AS manager_first,mp.last_name AS manager_last,f.code AS functional_code,f.name AS functional_name,u.city_code,u.location_id,u.hazard_class,u.sort_order '
 'FROM aidexa_people.units u LEFT JOIN aidexa_people.unit_types t ON t.id=u.unit_type_id LEFT JOIN aidexa_people.person mp ON mp.subject=u.manager_subject LEFT JOIN aidexa_people.units f ON f.id=u.functional_unit_id')

def code_or_none(v):
    """Şehir kodu: boş değer NULL, dolu değer kısa kod (city tablosundaki kodla doğrulanır)."""
    if v is None or v=='': return None
    if not isinstance(v,str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,39}',v): raise Invalid('Geçersiz şehir kodu')
    return v

def unit_row(r):
    """Flat DB row -> API shape: keeps legacy columns, adds nested type/manager/functional objects."""
    raw=r['manager_title_raw']
    return {'id':r['id'],'code':r['code'],'name':r['name'],'parent_id':r['parent_id'],'active':r['active'],'version':r['version'],
     'unit_type_id':r['unit_type_id'],'unit_type':{'id':r['unit_type_id'],'name':r['type_name'],'active':r['type_active']} if r['unit_type_id'] else None,
     'manager_title_raw':raw,'manager_title':raw or r['type_default_title'],'manager_title_default':r['type_default_title'],
     'manager_subject':r['manager_subject'],'manager_person':{'subject':r['manager_subject'],'name':(r['manager_first']+' '+r['manager_last']).strip()} if r['manager_subject'] and r['manager_first'] is not None else None,
     'functional_unit_id':r['functional_unit_id'],'functional_unit':{'id':r['functional_unit_id'],'code':r['functional_code'],'name':r['functional_name']} if r['functional_unit_id'] else None,
     'city_code':r['city_code'],'location_id':r.get('location_id'),'hazard_class':r['hazard_class'],
     'sort_order':r.get('sort_order') or 0,'titles':list(r.get('titles') or [])}

class Store:
    def __init__(self,dsn): self.dsn=dsn
    @contextmanager
    def tx(self):
        import psycopg
        from psycopg.rows import dict_row
        with psycopg.connect(self.dsn,connect_timeout=5,row_factory=dict_row) as c:
            c.execute("SET LOCAL statement_timeout = '5000ms'")
            c.execute("SET LOCAL lock_timeout = '3000ms'")
            yield c
    def audit(self,c,actor,target,action):
        q='INSERT INTO aidexa_people.audit(actor,target,action) VALUES(%s,%s,%s)';c.execute(q,(actor,target,action));v=vekaleten.get()
        if v and v['kisiler']:  # A-87: vekaletle yapilan islem, vekil olunan kisinin adina ikinci satirla isaretlenir
            for k in v['kisiler']: c.execute(q,(actor,k,('vekaleten.'+action)[:64]))
            v['n']+=1
    def vekaleten_tamamla(self,actor):
        """Islem kendi gunlugunu tutuyor ve merkezi kayda satir yazmadiysa isaret yine de dusulur."""
        v=vekaleten.get();vekaleten.set(None)
        if v and v['kisiler'] and not v['n']:
            with self.tx() as c:
                for k in v['kisiler']: c.execute('INSERT INTO aidexa_people.audit(actor,target,action) VALUES(%s,%s,%s)',(actor,k,'vekaleten.islem'))
    def lock(self,c,sub,ver=None,staff=False):
        p=c.execute('SELECT * FROM aidexa_people.person WHERE subject=%s FOR UPDATE',(sub,)).fetchone()
        if not p: raise Missing('Personel kaydı bulunamadı')
        if not p['active'] or (staff and p['account_type']!='staff'): raise Forbidden('Bu işlem için personel kaydı gerekli')
        if ver is not None and p['version']!=version(ver): raise Conflict('Kayıt değişti. Güncel bilgiyi yeniden alın.')
        return p
    def bump(self,c,sub):
        return c.execute('UPDATE aidexa_people.person SET version=version+1,updated_at=clock_timestamp() WHERE subject=%s RETURNING version',(sub,)).fetchone()['version']
    def snapshot(self,sub):
        with self.tx() as c:
            # Snapshot consistent across reads; subject writer holds same row lock.
            p=c.execute('SELECT p.*,u.name AS unit FROM aidexa_people.person p LEFT JOIN aidexa_people.units u ON u.id=p.unit_id WHERE p.subject=%s FOR SHARE OF p',(sub,)).fetchone()
            rev=c.execute('SELECT revision FROM aidexa_people.org_revision WHERE id=1').fetchone()['revision']
            if not p: return {'status':'unlinked','profile':None,'family':[],'leave':None,'tenure':None,'prefs':{},'revision':None,'orgRevision':rev}
            if not p['active']: raise Forbidden('Personel kaydı pasif')
            pref=c.execute('SELECT settings FROM aidexa_people.preference WHERE subject=%s',(sub,)).fetchone()
            f=[]; l=None; t=None
            if p['account_type']=='staff':
                for r in c.execute('SELECT id,name,kind,event,year,month,day,source FROM aidexa_people.family_day WHERE subject=%s ORDER BY month,day,id',(sub,)).fetchall():
                    n=next_day(r['month'],r['day']); f.append(dict(r,id=str(r['id']),kind=family_label(r['kind'],r['event']),kindCode=r['kind'],nextDate=n.isoformat(),remainingDays=(n-today()).days))
                l=c.execute('SELECT carry,earned,used,pending,as_of,reference FROM aidexa_people.leave_balance WHERE subject=%s',(sub,)).fetchone()
                if l:
                    sums=c.execute("SELECT COALESCE(SUM(charged) FILTER(WHERE status='approved'),0) AS reserved, COALESCE(SUM(requested) FILTER(WHERE status='pending'),0) AS requested FROM aidexa_people.leave_request WHERE subject=%s AND kind IN (SELECT code FROM aidexa_people.leave_type WHERE uses_balance)",(sub,)).fetchone()
                    l={**{k:float(l[k]) for k in ('carry','earned','used','pending')},'balance':float(l['carry']+l['earned']-l['used']),'asOf':l['as_of'].isoformat(),'source':'HR_verified','reserved':float(sums['reserved']),'workflowPending':float(sums['requested']),'available':float(l['carry']+l['earned']-l['used']-l['pending']-sums['reserved'])}
                t=tenure(p['start_date'])
            photo=c.execute('SELECT version FROM aidexa_people.person_photo WHERE subject=%s',(sub,)).fetchone()
            return {'status':'linked','profile':{'photo':photo['version'] if photo else None,'first':p['first_name'],'last':p['last_name'],'title':p['title'],'unit':p['unit'] or '', 'start':p['start_date'].isoformat() if p['start_date'] else None,'type':p['account_type']},'family':f,'leave':l,'tenure':t,'prefs':pref['settings'] if pref else {},'revision':p['version'],'orgRevision':rev}
    def list_people(self):
        with self.tx() as c:
            rows=c.execute('SELECT p.subject,p.registry_no,p.first_name,p.last_name,p.title,p.unit_id,p.start_date,p.account_type,p.active,p.version,p.hazard_class,p.vehicle_use,u.hazard_class AS unit_hazard_class,u.name AS unit FROM aidexa_people.person p LEFT JOIN aidexa_people.units u ON u.id=p.unit_id LIMIT 5000').fetchall()
            from .titles import Titles,tr_sort_key
            titles=Titles(self).person_titles(c,[r['subject'] for r in rows])
        for r in rows: r['titles']=titles.get(r['subject'],[])
        # Turkce alfabetik (A-32): soyad, ad, subject
        return sorted(rows,key=lambda r:(tr_sort_key(r['last_name']),tr_sort_key(r['first_name']),r['subject']))
    def list_units(self):
        with self.tx() as c:
            rows=c.execute(UNIT_SELECT+' ORDER BY u.name,u.id LIMIT 5000').fetchall()
            staff={}
            for t in c.execute('SELECT ut.unit_id,t.id,t.name,ut.norm,ut.version FROM aidexa_people.unit_titles ut JOIN aidexa_people.titles t ON t.id=ut.title_id ORDER BY ut.sort_order,t.name,t.id LIMIT 20000').fetchall():
                staff.setdefault(t['unit_id'],[]).append({'id':t['id'],'name':t['name'],'norm':t['norm'],'version':t['version']})
            rows=[{**r,'titles':staff.get(r['id'],[])} for r in rows]
        from .titles import tr_sort_key
        rows.sort(key=lambda r:(tr_sort_key(r['name']),str(r['id'])))
        return [unit_row(r) for r in rows]
    def list_unit_types(self):
        with self.tx() as c: return c.execute('SELECT t.*,(SELECT count(*) FROM aidexa_people.units u WHERE u.unit_type_id=t.id) AS unit_count FROM aidexa_people.unit_types t ORDER BY t.sort_order,t.name,t.id LIMIT 500').fetchall()
    def put_unit_type(self,actor,ident,d):
        shape(d,('code','name','defaultManagerTitle','sortOrder','active','version'))
        code=d['code']
        if not isinstance(code,str) or not re.fullmatch(r'[A-Z0-9_]{1,40}',code): raise Invalid('Tür kodu yalnız büyük harf, rakam ve alt çizgi içerebilir')
        name=text(d['name']); title=text(d['defaultManagerTitle']); active=boolean(d['active']); order=d['sortOrder']
        if type(order) is not int or not 0<=order<=9999: raise Invalid('Geçersiz sıra')
        ident=uuid(ident)
        with self.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216001)')
            old=c.execute('SELECT version,code,name,default_manager_title,sort_order,active FROM aidexa_people.unit_types WHERE id=%s FOR UPDATE',(ident,)).fetchone()
            from .titles import yonetici_unvani
            title=yonetici_unvani(c,title,old['default_manager_title'] if old else None)
            if old:
                if old['version']!=version(d['version']): raise Conflict('Birim türü değişti')
                if old['code']!=code: raise Invalid('Tür kodu değiştirilemez')
                r=c.execute('UPDATE aidexa_people.unit_types SET name=%s,default_manager_title=%s,sort_order=%s,active=%s,version=version+1,updated_at=clock_timestamp() WHERE id=%s RETURNING id,version',(name,title,order,active,ident)).fetchone()
            else:
                if d['version'] is not None: raise Conflict('Birim türü mevcut değil')
                r=c.execute('INSERT INTO aidexa_people.unit_types(id,code,name,default_manager_title,sort_order,active) VALUES(%s,%s,%s,%s,%s,%s) RETURNING id,version',(ident,code,name,title,order,active)).fetchone()
            from .organizasyon import gunluk,degisen,etkin_islem
            yeni=dict(name=name,default_manager_title=title,sort_order=order,active=active)
            gunluk(c,actor,'tur',ident,name,etkin_islem(old,yeni,degisen(old,yeni,(('name','ad'),('default_manager_title','varsayılan yönetici unvanı'),('sort_order','sıra')))) if old else 'Birim türü eklendi')
            self.audit(c,actor,str(ident),'unit_type.upsert'); return r
    def delete_unit_type(self,actor,ident,d):
        shape(d,('version',)); ident=uuid(ident)
        with self.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216001)')
            old=c.execute('SELECT version,name FROM aidexa_people.unit_types WHERE id=%s FOR UPDATE',(ident,)).fetchone()
            if not old: raise Missing('Birim türü bulunamadı')
            if old['version']!=version(d['version']): raise Conflict('Birim türü değişti')
            if c.execute('SELECT 1 FROM aidexa_people.units WHERE unit_type_id=%s LIMIT 1',(ident,)).fetchone(): raise Conflict('Kullanımdaki birim türü silinemez; pasif yapın')
            c.execute('DELETE FROM aidexa_people.unit_types WHERE id=%s',(ident,))
            from .organizasyon import gunluk
            gunluk(c,actor,'tur',ident,old['name'],'Birim türü silindi'); self.audit(c,actor,str(ident),'unit_type.delete'); return {'deleted':True}
    def put_person(self,actor,sub,d,require_registry_no=False):
        """require_registry_no=True: HTTP yonetim yolu (A-24). Eski dogrudan cagrilar (testler) sicil vermeden calisir; verilirse hep dogrulanir."""
        shape(d,('first','last','title','unitId','start','type','active','version'),('registryNo','titleIds','hazardClass','vehicleUse'))
        if 'hazardClass' in d and d['hazardClass'] not in (None,'az_tehlikeli','tehlikeli'): raise Invalid('Geçersiz tehlike sınıfı')
        if 'vehicleUse' in d and d['vehicleUse'] is not None and not isinstance(d['vehicleUse'],bool): raise Invalid('Geçersiz araç kullanım değeri')
        first,last=text(d['first']),text(d['last']); title=text(d['title'],200,False); active=boolean(d['active']); typ=d['type']
        if typ not in ('staff','review'): raise Invalid('Geçersiz hesap türü')
        unit=uuid(d['unitId']) if d['unitId'] is not None else None; start=day(d['start']) if d['start'] is not None else None
        if start and not date(1900,1,1)<=start<=today(): raise Invalid('İşe giriş tarihi gelecekte olamaz')
        if typ=='review' and (start or unit or title or d.get('titleIds') or d.get('registryNo') is not None): raise Invalid('İnceleme hesabına personel bilgisi eklenemez')
        reg=registry_no(d.get('registryNo'),required=require_registry_no and typ=='staff')
        with self.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216001)')
            old=c.execute('SELECT account_type,version,registry_no,hazard_class,vehicle_use FROM aidexa_people.person WHERE subject=%s FOR UPDATE',(sub,)).fetchone()
            hazard=d['hazardClass'] if 'hazardClass' in d else (old['hazard_class'] if old else None)
            vehicle=d['vehicleUse'] if 'vehicleUse' in d else (old['vehicle_use'] if old else None)
            if unit and not c.execute('SELECT 1 FROM aidexa_people.units WHERE id=%s AND active',(unit,)).fetchone(): raise Invalid('Aktif birim seçin')
            if reg:
                used=c.execute('SELECT person_subject FROM aidexa_people.used_registry_numbers WHERE registry_no=%s',(reg,)).fetchone()
                if (used and used['person_subject']!=sub) or c.execute('SELECT 1 FROM aidexa_people.person WHERE registry_no=%s AND subject<>%s',(reg,sub)).fetchone(): raise Conflict('Bu sicil numarası daha önce kullanıldı')
            if old:
                if old['version']!=version(d['version']): raise Conflict('Kayıt değişti')
                if old['account_type']!=typ: raise Conflict('Hesap türü dönüşümü ayrı onaylı süreç gerektirir')
                r=c.execute('UPDATE aidexa_people.person SET first_name=%s,last_name=%s,title=%s,unit_id=%s,start_date=%s,active=%s,registry_no=COALESCE(%s,registry_no),hazard_class=%s,vehicle_use=%s,version=version+1,updated_at=clock_timestamp() WHERE subject=%s RETURNING version',(first,last,title,unit,start,active,reg,hazard,vehicle,sub)).fetchone()
            else:
                if d['version'] is not None: raise Conflict('Kayıt mevcut değil')
                r=c.execute('INSERT INTO aidexa_people.person(subject,first_name,last_name,title,unit_id,start_date,account_type,active,registry_no,hazard_class,vehicle_use) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING version',(sub,first,last,title,unit,start,typ,active,reg,hazard,vehicle)).fetchone()
            if 'titleIds' in d:
                from .titles import Titles
                Titles(self).set_person_titles(c,actor,sub,d['titleIds'])
            if reg:
                c.execute('INSERT INTO aidexa_people.used_registry_numbers(registry_no,person_subject) VALUES(%s,%s) ON CONFLICT DO NOTHING',(reg,sub))
                before=old['registry_no'] if old else None
                if before!=reg: self.audit(c,actor,sub,'person.registry_no:%s>%s'%(before or '-',reg))
            self.audit(c,actor,sub,'person.upsert'); return r
    def suggest_registry_no(self,unit_id):
        """A-24: yer kodu = birimden yukari ilk Genel Mudurluk/Temsilcilik/Sube biriminin 4 haneli kodu; oneri = o yer kodundaki en buyuk sira + 1."""
        unit=uuid(unit_id)
        warn='Sicil numarası önerilemedi: bağlı olduğu Genel Müdürlük / Temsilcilik / Şube biriminin kodu 4 haneli olmalı.'
        with self.tx() as c:
            if not c.execute('SELECT 1 FROM aidexa_people.units WHERE id=%s',(unit,)).fetchone(): raise Missing('Birim bulunamadı')
            row=c.execute("WITH RECURSIVE chain(id,parent_id,code,type_id,depth) AS (SELECT id,parent_id,code,unit_type_id,0 FROM aidexa_people.units WHERE id=%s UNION ALL SELECT u.id,u.parent_id,u.code,u.unit_type_id,x.depth+1 FROM aidexa_people.units u JOIN chain x ON u.id=x.parent_id WHERE x.depth<50) SELECT ch.code FROM chain ch JOIN aidexa_people.unit_types t ON t.id=ch.type_id WHERE t.code IN ('GENEL_MUDURLUK','TEMSILCILIK','SUBE') ORDER BY ch.depth LIMIT 1",(unit,)).fetchone()
            if not row or not re.fullmatch(r'[0-9]{4}',row['code']): return {'suggestion':None,'placeCode':None,'warning':warn}
            place=row['code']
            n=c.execute("SELECT max(seq) AS m FROM (SELECT substr(registry_no,6)::int AS seq FROM aidexa_people.used_registry_numbers WHERE substr(registry_no,2,4)=%s UNION ALL SELECT substr(registry_no,6)::int FROM aidexa_people.person WHERE registry_no IS NOT NULL AND substr(registry_no,2,4)=%s) q",(place,place)).fetchone()['m'] or 0
            if n+1>999: return {'suggestion':None,'placeCode':place,'warning':'Sicil numarası önerilemedi: %s yer kodu için 999 sınırına ulaşıldı.'%place}
            return {'suggestion':'P%s%03d'%(place,n+1),'placeCode':place,'warning':None}
    def put_unit(self,actor,ident,d):
        shape(d,('code','name','parentId','active','version'),('typeId','managerTitle','managerSubject','functionalUnitId','cityCode','hazardClass','locationId'))
        code=text(d['code'],40); name=text(d['name'],200); active=boolean(d['active']); parent=uuid(d['parentId']) if d['parentId'] is not None else None
        ident=uuid(ident)
        ext={}
        if 'typeId' in d: ext['unit_type_id']=uuid(d['typeId']) if d['typeId'] is not None else None
        if 'managerTitle' in d:
            t=d['managerTitle']; ext['manager_title']=(text(t,100,False) or None) if t is not None else None
        if 'managerSubject' in d: ext['manager_subject']=subject(d['managerSubject']) if d['managerSubject'] is not None else None
        if 'functionalUnitId' in d: ext['functional_unit_id']=uuid(d['functionalUnitId']) if d['functionalUnitId'] is not None else None
        if 'cityCode' in d: ext['city_code']=code_or_none(d['cityCode'])
        if 'hazardClass' in d:
            if d['hazardClass'] not in (None,'az_tehlikeli','tehlikeli'): raise Invalid('Geçersiz tehlike sınıfı')
            ext['hazard_class']=d['hazardClass']
        if 'locationId' in d: ext['location_id']=uuid(d['locationId']) if d['locationId'] is not None else None
        if ext.get('functional_unit_id')==ident: raise Invalid('Fonksiyonel bağlı birim kendisi olamaz')
        with self.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216001)')
            old=c.execute('SELECT version,code,name,parent_id,active,unit_type_id,manager_title,manager_subject,functional_unit_id,city_code,hazard_class,location_id FROM aidexa_people.units WHERE id=%s',(ident,)).fetchone()
            if parent:
                if parent==ident: raise Invalid('Birim kendisine bağlanamaz')
                if not c.execute('SELECT 1 FROM aidexa_people.units WHERE id=%s AND active',(parent,)).fetchone(): raise Invalid('Aktif üst birim seçin')
                cycle=c.execute('WITH RECURSIVE chain(id,parent_id) AS (SELECT id,parent_id FROM aidexa_people.units WHERE id=%s UNION SELECT u.id,u.parent_id FROM aidexa_people.units u JOIN chain x ON u.id=x.parent_id) SELECT 1 FROM chain WHERE id=%s',(parent,ident)).fetchone()
                if cycle: raise Invalid('Organizasyon döngüsü oluşturulamaz')
            if not active and (c.execute('SELECT 1 FROM aidexa_people.units WHERE parent_id=%s AND active LIMIT 1',(ident,)).fetchone() or c.execute('SELECT 1 FROM aidexa_people.person WHERE unit_id=%s AND active LIMIT 1',(ident,)).fetchone()): raise Conflict('Aktif alt birim/personel mevcut')
            cur={k:(old[k] if old else None) for k in ('unit_type_id','manager_title','manager_subject','functional_unit_id','city_code','hazard_class','location_id')}
            new={**cur,**ext}
            if 'manager_title' in ext:
                from .titles import yonetici_unvani
                new['manager_title']=yonetici_unvani(c,ext['manager_title'],cur['manager_title'])
            if new['unit_type_id'] is not None and new['unit_type_id']!=cur['unit_type_id'] and not c.execute('SELECT 1 FROM aidexa_people.unit_types WHERE id=%s AND active',(new['unit_type_id'],)).fetchone(): raise Invalid('Aktif birim türü seçin')
            if new['functional_unit_id'] is not None and new['functional_unit_id']!=cur['functional_unit_id'] and not c.execute('SELECT 1 FROM aidexa_people.units WHERE id=%s',(new['functional_unit_id'],)).fetchone(): raise Invalid('Fonksiyonel bağlı birim bulunamadı')
            if new['manager_subject'] is not None and new['manager_subject']!=cur['manager_subject'] and not c.execute('SELECT 1 FROM aidexa_people.person WHERE subject=%s',(new['manager_subject'],)).fetchone(): raise Invalid('Birim yöneticisi için personel kartı bulunamadı')
            if new['city_code'] is not None and new['city_code']!=cur['city_code'] and not c.execute('SELECT 1 FROM aidexa_people.city WHERE code=%s',(new['city_code'],)).fetchone(): raise Invalid('Şehir bulunamadı')
            if new['location_id'] is not None and (new['location_id']!=cur['location_id'] or new['city_code']!=cur['city_code']):
                l=c.execute('SELECT city_code,active FROM aidexa_people.location WHERE id=%s',(new['location_id'],)).fetchone()
                if 'locationId' in d:
                    if not l or not l['active'] and new['location_id']!=cur['location_id']: raise Invalid('Aktif lokasyon seçin')
                    new['city_code']=l['city_code']  # hava durumu birimin şehrini okur; şehir lokasyondan gelir
                elif not l or l['city_code']!=new['city_code']: new['location_id']=None  # yalnız şehir değiştiren eski ekran: çelişen lokasyon bağı kalmaz
            vals=(new['unit_type_id'],new['manager_title'],new['manager_subject'],new['functional_unit_id'],new['city_code'],new['hazard_class'],new['location_id'])
            if old:
                if old['version']!=version(d['version']): raise Conflict('Birim değişti')
                r=c.execute('UPDATE aidexa_people.units SET code=%s,name=%s,parent_id=%s,active=%s,unit_type_id=%s,manager_title=%s,manager_subject=%s,functional_unit_id=%s,city_code=%s,hazard_class=%s,location_id=%s,version=version+1 WHERE id=%s RETURNING id,version',(code,name,parent,active,*vals,ident)).fetchone()
            else:
                if d['version'] is not None: raise Conflict('Birim mevcut değil')
                r=c.execute('INSERT INTO aidexa_people.units(id,code,name,parent_id,active,unit_type_id,manager_title,manager_subject,functional_unit_id,city_code,hazard_class,location_id,sort_order) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,(SELECT LEAST(9999,COALESCE(max(sort_order),0)+10) FROM aidexa_people.units WHERE parent_id IS NOT DISTINCT FROM %s)) RETURNING id,version',(ident,code,name,parent,active,*vals,parent)).fetchone()
            from .organizasyon import gunluk,degisen,etkin_islem
            y=dict(new,code=code,name=name,parent_id=parent,active=active)
            gunluk(c,actor,'birim',ident,name,etkin_islem(old,y,degisen(old,y,(('code','kod'),('name','ad'),('unit_type_id','birim türü'),('parent_id','üst birim'),('location_id','lokasyon'),('manager_title','yönetici unvanı'),('manager_subject','birim yöneticisi'),('functional_unit_id','fonksiyonel bağ'),('hazard_class','tehlike sınıfı')))) if old else 'Birim eklendi')
            c.execute('UPDATE aidexa_people.org_revision SET revision=revision+1 WHERE id=1');self.audit(c,actor,str(ident),'unit.upsert');return r
    def vehicle_notice_settings(self):
        with self.tx() as c: r=c.execute('SELECT warn_days,near_days,expire_days,version FROM aidexa_people.vehicle_notice_settings WHERE id=1').fetchone()
        return dict(r)
    def put_vehicle_notice_settings(self,actor,d):
        """A-62: 30 / 7 / 0 gün varsayılanı; İK/Ayarlar'dan değiştirilir. Sıra: expire <= near <= warn."""
        shape(d,('warnDays','nearDays','expireDays','version'))
        vals=[d[k] for k in ('warnDays','nearDays','expireDays')]
        if any(type(x) is not int or not 0<=x<=365 for x in vals): raise Invalid('Bildirim günleri 0-365 arasında olmalı')
        warn,near,expire=vals
        if not expire<=near<=warn: raise Invalid('Sıra: süre dolumu ≤ yakın ≤ uyarı olmalı')
        with self.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216002)')
            r=c.execute('UPDATE aidexa_people.vehicle_notice_settings SET warn_days=%s,near_days=%s,expire_days=%s,version=version+1 WHERE id=1 AND version=%s RETURNING version',(warn,near,expire,version(d['version']))).fetchone()
            if not r: raise Conflict('Bildirim ayarları değişti')
            self.audit(c,actor,'vehicle_notice','vehicle_notice.update')
            return {'version':r['version']}
    def family_hr_list(self,sub):
        with self.tx() as c:
            rows=c.execute('SELECT id,name,kind,event,year,month,day,source FROM aidexa_people.family_day WHERE subject=%s ORDER BY month,day,id',(sub,)).fetchall()
        return {'items':[dict(r,id=str(r['id'])) for r in rows]}
    def put_family_hr(self,actor,sub,ident,d):
        """A-60: İK aile kaydı girer. Kayıt source='hr' olur; personel değiştiremez, silemez."""
        shape(d,('version','record')); vals=family(d['record']); ident=uuid(ident)
        with self.tx() as c:
            c.execute('SELECT pg_advisory_xact_lock(8216001)')
            if not c.execute('SELECT 1 FROM aidexa_people.person WHERE subject=%s',(sub,)).fetchone(): raise Missing('Personel kartı bulunamadı')
            old=c.execute('SELECT subject,source FROM aidexa_people.family_day WHERE id=%s',(ident,)).fetchone()
            if old and old['subject']!=sub: raise Forbidden('Kayıt bu personele ait değil')
            r=c.execute('INSERT INTO aidexa_people.family_day(id,subject,name,kind,event,year,month,day,source) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(id) DO UPDATE SET name=EXCLUDED.name,kind=EXCLUDED.kind,event=EXCLUDED.event,year=EXCLUDED.year,month=EXCLUDED.month,day=EXCLUDED.day,source=EXCLUDED.source WHERE aidexa_people.family_day.subject=EXCLUDED.subject RETURNING id',(ident,sub,*vals,'hr')).fetchone()
            if not r: raise Missing('Özel gün bulunamadı')
            self.audit(c,actor,sub,'family.hr_upsert');return {'id':str(ident)}
    def put_prefs(self,sub,d):
        from psycopg.types.json import Jsonb
        shape(d,('version','settings')); settings=prefs(d['settings'])
        with self.tx() as c:
            self.lock(c,sub,d['version']); c.execute('INSERT INTO aidexa_people.preference(subject,settings) VALUES(%s,%s) ON CONFLICT(subject) DO UPDATE SET settings=aidexa_people.preference.settings || EXCLUDED.settings',(sub,Jsonb(settings)));return {'version':self.bump(c,sub)}
    def put_leave(self,actor,sub,d):
        shape(d,('version','carry','earned','used','pending','asOf','reference')); a=[amount(d[k]) for k in ('carry','earned','used','pending')]; asof=day(d['asOf']); ref=text(d['reference'],200)
        if a[2]+a[3]>a[0]+a[1] or asof>today(): raise Invalid('İzin bakiyesi veya tarih geçersiz')
        with self.tx() as c:
            self.lock(c,sub,d['version'],staff=True)
            reserved=c.execute("SELECT COALESCE(SUM(charged),0) AS n FROM aidexa_people.leave_request WHERE subject=%s AND status='approved' AND kind IN (SELECT code FROM aidexa_people.leave_type WHERE uses_balance)",(sub,)).fetchone()['n']
            if a[2]+a[3]+reserved>a[0]+a[1]: raise Conflict('Onaylanmış izinler için ayrılan bakiye korunmalı')
            c.execute('INSERT INTO aidexa_people.leave_balance(subject,carry,earned,used,pending,as_of,reference) VALUES(%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(subject) DO UPDATE SET carry=EXCLUDED.carry,earned=EXCLUDED.earned,used=EXCLUDED.used,pending=EXCLUDED.pending,as_of=EXCLUDED.as_of,reference=EXCLUDED.reference',(sub,*a,asof,ref)); self.audit(c,actor,sub,'leave.snapshot');return {'version':self.bump(c,sub)}

    def read_leave(self,sub):
        with self.tx() as c:
            p=self.lock(c,sub,staff=True)
            return {'version':p['version'],'leave':c.execute('SELECT * FROM aidexa_people.leave_balance WHERE subject=%s',(sub,)).fetchone()}
