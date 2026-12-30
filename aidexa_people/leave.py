"""HR-reviewed leave requests (EXA-105, A-107 ek): leave types, manager step, optional same-unit deputy.

Yillik izin bakiyeden duser; diger turler bakiye gerektirmez. Sabit sureli turlerde bitis tarihi turun gun sayisina esittir.
Onay zinciri: talep eden -> amir (varsa) -> IK. Amir onaylamadan IK onayi acilmaz; amiri olmayan talep dogrudan IK'ya gider.
"""
import hashlib
from datetime import timedelta
from .domain import *
from .db import uuid
from .bildirim_metni import metin
from .izinli import izinler

ACTIVE=('pending','approved')
RETURN_WINDOW=14

def request_values(d):
    shape(d,('version','start','end','days'),('kind','returnDate','deputy'))
    v=version(d['version']); a,b=day(d['start']),day(d['end']); n=amount(d['days'])
    if b<a or (b-a).days>365 or n<=0 or n>(b-a).days+1: raise Invalid('İzin tarihleri veya gün sayısı geçersiz')
    kind=d.get('kind','annual')
    if not isinstance(kind,str) or not kind or len(kind)>32: raise Invalid('İzin türü seçin')
    ret=d.get('returnDate'); ret=day(ret) if ret is not None else None
    check_return(b,ret)
    dep=d.get('deputy')
    if dep is not None and (not isinstance(dep,str) or len(dep)!=32 or any(ch not in '0123456789abcdef' for ch in dep)): raise Invalid('Vekil seçimi geçersiz')
    return v,a,b,n,kind,ret,dep

def check_start(t,a,now=None):
    """Gecmis baslangic yalniz backdate_days tanimli turde (hastalik/rapor) ve o sinir icinde kabul edilir."""
    late=((now or today())-a).days; limit=t['backdate_days']
    if late>limit: raise Invalid('Başlangıç en çok '+str(limit)+' gün geriye girilebilir' if limit else 'Geçmiş tarihli izin talebi girilemez')

def check_yearly(t,used,n):
    """Yillik ust siniri olan turde (cocuk tedavi izni) ayni takvim yilindaki toplam siniri asamaz."""
    limit=t['yearly_days']
    if limit and used+n>limit: raise Invalid('Bu izin yılda en çok '+str(limit)+' gündür; bu yıl kalan: '+format(max(limit-used,0),'f').replace('.',',')+' gün')

def check_kind(t,a,b,n):
    """t: aidexa_people.leave_type satiri. Sabit sureli turde tarih araligi ve gun sayisi turun suresine esit olmali."""
    if not t or not t['active']: raise Invalid('İzin türü seçin')
    f=t['fixed_days']
    if f and ((b-a).days+1!=f or n!=f): raise Invalid(t['name']+' '+str(f)+' gündür; bitiş tarihi buna göre dolar')

def check_limits(t,a,n,now=None):
    """Tur taniminin azami suresi, ardisik gun siniri ve asgari bildirimi (Izin Turleri ve Kurallar, leave_admin.py)."""
    gun=lambda x: format(x,'f').replace('.',',')
    if t['max_days'] and n>t['max_days']: raise Invalid(t['name']+' en çok '+str(t['max_days'])+' gündür; istenen '+gun(n)+' gün')
    if t['max_run'] and n>t['max_run']: raise Invalid(t['name']+' için ardışık gün sınırı '+str(t['max_run'])+' gündür; istenen '+gun(n)+' gün')
    if t['notice_days'] and (a-(now or today())).days<t['notice_days']: raise Invalid(t['name']+' için en az '+str(t['notice_days'])+' gün önceden bildirim gerekir')

def check_return(b,ret):
    if ret is None: return
    if ret<=b: raise Invalid('İşe başlama tarihi izin bitişinden sonra olmalı')
    if (ret-b).days>RETURN_WINDOW: raise Invalid('İşe başlama tarihi izin bitişinden en çok '+str(RETURN_WINDOW)+' gün sonra olabilir')

def first_workday(b):
    """Kullanici karari: donusun ertesi gunu Cumartesi veya Pazar ise Pazartesi. Resmi tatil verisi A-105 ile gelir."""
    d=b+timedelta(days=1)
    while d.weekday()>=5: d+=timedelta(days=1)
    return d

def deputy_ref(sub): return hashlib.sha256(('leave-deputy:'+sub).encode()).hexdigest()[:32]

def decision_values(d):
    shape(d,('version','action'),('charged',))
    v=version(d['version']); act=d['action']
    if not isinstance(act,str) or act not in ('approve','reject','cancel','complete'): raise Invalid('Geçersiz işlem')
    if act=='approve':
        if 'charged' not in d: raise Invalid('İK tarafından doğrulanan gün sayısı gerekli')
        n=amount(d['charged'])
        if n<=0: raise Invalid('Gün sayısı pozitif olmalı')
    else:
        if 'charged' in d: raise Invalid('Gün sayısı yalnızca onay sırasında girilir')
        n=None
    return v,act,n

def transition(status, action, owner=False):
    if owner:
        if (status,action)==('pending','cancel'): return 'cancelled'
        raise Forbidden('Personel yalnızca bekleyen talebi iptal edebilir')
    result={('pending','approve'):'approved',('pending','reject'):'rejected',('approved','cancel'):'cancelled',('approved','complete'):'completed'}.get((status,action))
    if not result: raise Conflict('Bu durumdan istenen işlem yapılamaz')
    return result

def manager_values(d):
    shape(d,('version','action'),('note',))
    v=version(d['version']); act=d['action']
    if not isinstance(act,str) or act not in ('approve','reject'): raise Invalid('Geçersiz işlem')
    note=text(d['note'],300,False) if d.get('note') is not None else ''
    if act=='reject' and not note: raise Invalid('Ret gerekçesi yazınız')
    return v,act,note

def manager_transition(status,manager_status,action):
    """Amir adimi: (talep durumu, amir durumu). Amir reddi talebi kapatir; amir onayi talebi IK'ya acar."""
    if status!='pending' or manager_status!='pending': raise Conflict('Bu talep amir onayı beklemiyor')
    return ('pending','approved') if action=='approve' else ('rejected','rejected')

def available(balance,reserved):
    return balance['carry']+balance['earned']-balance['used']-balance['pending']-reserved

OWNER_COLS=("r.*,t.name AS kind_name,t.uses_balance,t.fixed_days,"
 "m.first_name AS manager_first,m.last_name AS manager_last,m.title AS manager_title,"
 "dp.first_name AS deputy_first,dp.last_name AS deputy_last,dp.title AS deputy_title")
OWNER_JOIN=(" FROM aidexa_people.leave_request r JOIN aidexa_people.leave_type t ON t.code=r.kind"
 " LEFT JOIN aidexa_people.person m ON m.subject=r.manager LEFT JOIN aidexa_people.person dp ON dp.subject=r.deputy")

def _public(r):
    """Kimlik (subject) donmez; ad, unvan ve durum doner."""
    out={k:v for k,v in r.items() if k not in ('manager','deputy','subject','entered_by','deputy_by')}
    out['hasManager']=r.get('manager') is not None; out['hasDeputy']=r.get('deputy') is not None; out['enteredByHr']=r.get('entered_by') is not None
    return out

class LeaveWorkflow:
    def __init__(self,store): self.store=store
    def list(self,sub=None):
        with self.store.tx() as c:
            if sub is not None:
                self.store.lock(c,sub,staff=True)
                return [_public(r) for r in c.execute('SELECT '+OWNER_COLS+OWNER_JOIN+' WHERE r.subject=%s ORDER BY r.created_at DESC LIMIT 500',(sub,)).fetchall()]
            return c.execute('SELECT r.*,p.first_name,p.last_name,t.name AS kind_name,m.first_name AS manager_first,m.last_name AS manager_last,e.first_name AS entered_first,e.last_name AS entered_last FROM aidexa_people.leave_request r JOIN aidexa_people.person p ON p.subject=r.subject JOIN aidexa_people.leave_type t ON t.code=r.kind LEFT JOIN aidexa_people.person m ON m.subject=r.manager LEFT JOIN aidexa_people.person e ON e.subject=r.entered_by ORDER BY (r.status=\'pending\') DESC,r.created_at DESC LIMIT 1000').fetchall()
    def types(self):
        with self.store.tx() as c:
            return {'items':c.execute('SELECT code,name,paid,uses_balance,fixed_days,backdate_days,yearly_days,legal_ref,hint,max_days,max_run,notice_days,document_name,approval FROM aidexa_people.leave_type WHERE active ORDER BY sort_order,code').fetchall()}
    def overview(self):
        """EXA-121 Izin Takvimi (IK): sunucu gunu, izin turleri, onceki yildan gelecek yila resmi tatiller ve aktif personelin bakiyesi.

        Surum ve bakiye ayni sorgudan gelir; bakiye formu bu surumle kaydeder. total: talep listesi 1000 kayitla sinirli oldugu icin."""
        from datetime import date
        from .calendar_service import CalendarService
        now=today(); cal=CalendarService(self.store)
        old,cur=cal.snapshot(now=date(now.year-1,1,1)),cal.snapshot(now=date(now.year,1,1))
        holidays=[h for h in old['holidays'] if h['starts'].year<now.year]+[h for h in cur['holidays'] if h['starts'].year>=now.year]
        with self.store.tx() as c:
            people=c.execute("SELECT p.subject,p.version,b.carry,b.earned,b.used,b.pending,b.as_of,b.reference,COALESCE(s.reserved,0) AS reserved,COALESCE(s.requested,0) AS requested"
                " FROM aidexa_people.person p LEFT JOIN aidexa_people.leave_balance b ON b.subject=p.subject"
                " LEFT JOIN (SELECT r.subject,SUM(r.charged) FILTER(WHERE r.status='approved') AS reserved,SUM(r.requested) FILTER(WHERE r.status='pending') AS requested"
                " FROM aidexa_people.leave_request r JOIN aidexa_people.leave_type t ON t.code=r.kind WHERE t.uses_balance GROUP BY r.subject) s ON s.subject=p.subject"
                " WHERE p.active AND p.account_type='staff' LIMIT 5000").fetchall()
            total=c.execute('SELECT count(*) AS n FROM aidexa_people.leave_request').fetchone()['n']
        return {'today':now,'types':self.types()['items'],'holidays':[{k:h[k] for k in ('title','starts','ends','half_day')} for h in holidays],'notice':cur['notice'],'people':people,'total':total}
    def _deputies(self,c,sub):
        from .personnel import WORKING
        me=c.execute('SELECT unit_id FROM aidexa_people.person WHERE subject=%s',(sub,)).fetchone()
        if not me or me['unit_id'] is None: return []
        rows=c.execute("SELECT p.subject,p.first_name,p.last_name,p.title FROM aidexa_people.person p WHERE p.unit_id=%s AND p.subject<>%s AND p.account_type='staff' AND "+WORKING+" ORDER BY p.first_name,p.last_name LIMIT 200",(me['unit_id'],sub,today())).fetchall()
        return rows
    def deputies(self,sub,bas=None,bit=None):
        """Ayni birimdeki aktif personel (kullanici karari: istege bagli, ayni birim). Kimlik yerine tek yonlu referans doner.

        bas ve bit verilirse o tarihlerde onayli izni olan isaretlenir (A-287); iznin tarihi, turu ve nedeni donmez."""
        if bas or bit:
            bas,bit=day(bas),day(bit)
            if bit<bas or (bit-bas).days>366: raise Invalid('Geçersiz tarih')
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True)
            yok={r['subject'] for r in izinler(c,bas,bit)} if bas else set()
            return {'items':[{'izinli':r['subject'] in yok,'ref':deputy_ref(r['subject']),'name':(r['first_name']+' '+r['last_name']).strip(),'title':r['title'] or ''} for r in self._deputies(c,sub)]}
    def _manager(self,c,sub):
        from .personnel import Personnel
        _,_,_,links=Personnel(self.store)._graph(c)
        return links.get(sub,{}).get('manager')
    def reserved(self,c,sub):
        return c.execute("SELECT COALESCE(SUM(r.charged),0) AS n FROM aidexa_people.leave_request r JOIN aidexa_people.leave_type t ON t.code=r.kind WHERE r.subject=%s AND r.status='approved' AND t.uses_balance",(sub,)).fetchone()['n']
    def _year_used(self,c,sub,kind,a,skip=None):
        """Baslangic yilina gore toplam: bekleyende istenen, onaylananda sayilan gun."""
        return c.execute("SELECT COALESCE(SUM(CASE WHEN status='pending' THEN requested ELSE charged END),0) AS n FROM aidexa_people.leave_request WHERE subject=%s AND kind=%s AND status IN ('pending','approved','completed') AND EXTRACT(YEAR FROM starts)=%s AND id IS DISTINCT FROM %s::uuid",(sub,kind,a.year,skip)).fetchone()['n']
    def _notify(self,c,target,ident,role,title,starts,rev=None):
        """rev: ayni talepte ayni kisiye yeni bildirim (vekil degisikligi)."""
        key=hashlib.sha256(('leave-request:'+str(ident)+':'+role+(':'+str(rev) if rev else '')).encode()).hexdigest()
        c.execute('INSERT INTO aidexa_people.calendar_notification(subject,notification_key,title,kind,starts) VALUES(%s,%s,%s,%s,%s) ON CONFLICT(subject,notification_key) DO NOTHING',(target,key,title[:300],'leave_'+role,starts))
    def create(self,sub,ident,d): return self.open(sub,uuid(ident),request_values(d))
    def open(self,sub,ident,values,entered_by=None,document=''):
        """entered_by: IK adina giriste giren kisi (leave_admin.enter); personelin kendi talebinde None."""
        v,a,b,n,kind,ret,dep=values
        with self.store.tx() as c:
            p=self.store.lock(c,sub,v,staff=True)
            t=c.execute('SELECT * FROM aidexa_people.leave_type WHERE code=%s',(kind,)).fetchone()
            check_kind(t,a,b,n); check_start(t,a); check_limits(t,a,n)
            if entered_by is not None and t['document_name'] and not document: raise Invalid('Bu tür için belge zorunlu: '+t['document_name'])
            if t['yearly_days']: check_yearly(t,self._year_used(c,sub,kind,a),n)
            if t['uses_balance']:
                balance=c.execute('SELECT * FROM aidexa_people.leave_balance WHERE subject=%s',(sub,)).fetchone()
                if not balance: raise Conflict('Önce doğrulanmış izin bakiyesi gerekli')
                if entered_by is not None and n>available(balance,self.reserved(c,sub)): raise Conflict('Kullanılabilir izin bakiyesi yetersiz')
            if c.execute("SELECT 1 FROM aidexa_people.leave_request WHERE subject=%s AND status IN ('pending','approved','completed') AND starts<=%s AND ends>=%s LIMIT 1",(sub,b,a)).fetchone(): raise Conflict('Çakışan izin talebi mevcut')
            deputy=None
            if dep is not None:
                deputy=next((r for r in self._deputies(c,sub) if deputy_ref(r['subject'])==dep),None)
                if not deputy: raise Invalid('Vekil aynı birimdeki aktif personelden seçilmeli')
                if any(r['subject']==deputy['subject'] for r in izinler(c,a,b)): raise Conflict('Seçilen vekil bu tarihlerde izinli')  # A-287
            manager=self._manager(c,sub) if t['approval']!='hr' else None  # akisi yalniz IK olan turde amir adimi yoktur
            r=c.execute("INSERT INTO aidexa_people.leave_request(id,subject,starts,ends,requested,status,kind,return_date,deputy,manager,manager_status,approval,entered_by,document_ref) VALUES(%s,%s,%s,%s,%s,'pending',%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id,version,manager_status",
                        (ident,sub,a,b,n,kind,ret,deputy['subject'] if deputy else None,manager,'pending' if manager else 'none',t['approval'],entered_by,document)).fetchone()
            who=(p['first_name']+' '+p['last_name']).strip(); span=a.strftime('%d.%m.%Y')+' – '+b.strftime('%d.%m.%Y')
            if manager: self._notify(c,manager,ident,'manager',metin(c,'leave_manager',kisi=who,tur=t['name'],tarih=span),a)
            if deputy: self._notify(c,deputy['subject'],ident,'deputy',metin(c,'leave_deputy',kisi=who,tarih=span),a)
            self.store.audit(c,entered_by or sub,sub,'leave.request' if entered_by is None else 'leave.hr_entry');self.store.bump(c,sub);return r
    def approvals(self,sub):
        """Amirin onayini bekleyen talepler (Benim Sayfam > Izin > Onayimi bekleyen izinler)."""
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True)
            rows=c.execute("SELECT r.id,r.version,r.kind,t.name AS kind_name,r.starts,r.ends,r.return_date,r.requested,r.created_at,"
                           "p.first_name,p.last_name,p.title,u.name AS unit,dp.first_name AS deputy_first,dp.last_name AS deputy_last,dp.title AS deputy_title"
                           " FROM aidexa_people.leave_request r JOIN aidexa_people.leave_type t ON t.code=r.kind JOIN aidexa_people.person p ON p.subject=r.subject"
                           " LEFT JOIN aidexa_people.units u ON u.id=p.unit_id LEFT JOIN aidexa_people.person dp ON dp.subject=r.deputy"
                           " WHERE r.manager=%s AND r.manager_status='pending' AND r.status='pending' ORDER BY r.created_at LIMIT 200",(sub,)).fetchall()
            me=c.execute('SELECT first_name,last_name,title FROM aidexa_people.person WHERE subject=%s',(sub,)).fetchone()
        return {'items':rows,'manager':{'name':(me['first_name']+' '+me['last_name']).strip(),'title':me['title'] or ''}}
    def manager_decide(self,sub,ident,d):
        ident=uuid(ident); v,act,note=manager_values(d)
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True)
            r=c.execute('SELECT r.*,t.uses_balance,t.backdate_days,t.yearly_days FROM aidexa_people.leave_request r JOIN aidexa_people.leave_type t ON t.code=r.kind WHERE r.id=%s AND r.manager=%s FOR UPDATE OF r',(ident,sub)).fetchone()
            if not r: raise Missing('İzin talebi bulunamadı')
            if r['version']!=v: raise Conflict('Talep güncellendi')
            status,mstatus=manager_transition(r['status'],r['manager_status'],act)
            if act=='approve' and r['starts']<today() and not r['backdate_days']: raise Conflict('Geçmiş başlangıç tarihli talep onaylanamaz')
            charged=None
            if act=='approve' and r['approval']=='manager':  # akisi amirde biten tur: IK adimi yoktur, sayilan gun istenen gundur
                charged=r['requested']; self._check_approval(c,r,charged); status='approved'
            out=c.execute('UPDATE aidexa_people.leave_request SET status=%s,charged=COALESCE(%s,charged),manager_status=%s,manager_at=clock_timestamp(),manager_note=%s,version=version+1,updated_at=clock_timestamp() WHERE id=%s RETURNING id,status,manager_status,version',(status,charged,mstatus,note,ident)).fetchone()
            self.store.audit(c,sub,r['subject'],'leave.manager_'+act);self.store.bump(c,r['subject']);return out
    def _check_approval(self,c,r,n):
        """Son onayin ortak denetimi: tarih, aralik, yillik sinir ve bakiye."""
        sub=r['subject']
        if r['starts']<today() and not r['backdate_days']: raise Conflict('Geçmiş başlangıç tarihli talep onaylanamaz')
        if n>(r['ends']-r['starts']).days+1: raise Invalid('Onaylanan gün tarih aralığını aşamaz')
        if r['yearly_days']: check_yearly(r,self._year_used(c,sub,r['kind'],r['starts'],r['id']),n)
        if r['uses_balance']:
            balance=c.execute('SELECT * FROM aidexa_people.leave_balance WHERE subject=%s FOR UPDATE',(sub,)).fetchone()
            if not balance or n>available(balance,self.reserved(c,sub)): raise Conflict('Kullanılabilir izin bakiyesi yetersiz')
    def decide(self,actor,sub,ident,d,owner=False):
        ident=uuid(ident);v,act,n=decision_values(d)
        with self.store.tx() as c:
            self.store.lock(c,sub,staff=True)
            r=c.execute('SELECT r.*,t.uses_balance,t.backdate_days,t.yearly_days FROM aidexa_people.leave_request r JOIN aidexa_people.leave_type t ON t.code=r.kind WHERE r.id=%s AND r.subject=%s FOR UPDATE OF r',(ident,sub)).fetchone()
            if not r: raise Missing('İzin talebi bulunamadı')
            if r['version']!=v: raise Conflict('Talep güncellendi')
            status=transition(r['status'],act,owner)
            if act=='approve':
                if r['manager_status']=='pending': raise Conflict('Amir onayı bekleniyor; İK onayı amir onayından sonra açılır')
                self._check_approval(c,r,n)
            if act=='complete':
                if r['ends']>=today(): raise Conflict('İzin bitiş gününden sonra tamamlanabilir')
                if r['uses_balance']:
                    balance=c.execute('SELECT * FROM aidexa_people.leave_balance WHERE subject=%s FOR UPDATE',(sub,)).fetchone()
                    if not balance or r['charged']>balance['carry']+balance['earned']-balance['used']: raise Conflict('İzin bakiyesi yetersiz')
                    c.execute('UPDATE aidexa_people.leave_balance SET used=used+%s,as_of=%s WHERE subject=%s',(r['charged'],today(),sub))
            out=c.execute('UPDATE aidexa_people.leave_request SET status=%s,charged=COALESCE(%s,charged),version=version+1,updated_at=clock_timestamp() WHERE id=%s RETURNING id,status,version',(status,n,ident)).fetchone()
            self.store.audit(c,actor,sub,'leave.'+act);self.store.bump(c,sub);return out
