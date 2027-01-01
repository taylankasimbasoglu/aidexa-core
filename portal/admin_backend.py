"""ADM v1.2.8: opt-in administration, no master credentials, fail closed.
Register only after trusted assurance and delegated permissions are configured.
"""
import json, logging, sqlite3, time, secrets, re, hmac, os, ssl
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.error import HTTPError
from urllib.request import Request, build_opener, HTTPRedirectHandler, HTTPSHandler, ProxyHandler
import envconfig
import mfa_policy
from insan_kaynaklari import ROL_IK
from portal_backend import CATALOG
from people_mount import gorunen_ad
ROOT=Path(__file__).resolve().parent
APPS={a['slug']:a for g in CATALOG for a in g['apps']}
ROLES={'portal-access',*('access-'+s for s in APPS)}
# A-262 (EXA-121): IK yoneticisi rolu yalniz tek tek verilir/alinir (yeni kullanici formunda ve MFA listesinde yoktur; MFA'si security.mount'ta hep zorunlu).
def assignable():return ROLES|({ROL_IK} if os.environ.get('AIDEXA_IK_ACIK','')=='1' else set())
MFA_ROLES=('portal-access','portal-admin',*sorted(ROLES-{'portal-access'}))
SESSION_KEYS=('portal_session_idle_minutes','admin_reverify_idle_minutes')
STATES={'unpublished','in_development','review_ready'}
class Rejected(Exception): pass
class Conflict(Rejected): pass
class UpstreamError(Exception):
    step=None  # 'GET /users/{id}/groups' gibi; kimlik ve sorgu icermez
    @property
    def code(self):return self.__cause__.code if isinstance(self.__cause__,HTTPError) else None

class Incomplete(UpstreamError):
    """Hesap olusmus (veya olusmus olabilir) ama kurulumu bitmedi; iletisi yoneticiye gosterilir, kisisel veri icermez."""
    def __init__(self,message,cause=None):
        super().__init__(message);self.step=getattr(cause,'step',None);self.http=getattr(cause,'code',None)
    @property
    def code(self):return self.http

log=logging.getLogger('aidexa.admin')
def step_name(method,path):
    """Gunluk icin istek adi: sorgu atilir, kullanici/grup kimligi ve realm adi maskelenir."""
    return method+' '+re.sub(r'/(users|groups)/[^/]+',r'/\1/{id}',re.sub(r'^/(admin/)?realms/[^/]+','',path.split('?',1)[0]))

def authorize(roles, claims, expected_acr, subject, now=None, seen=None, max_age=mfa_policy.ADMIN_MFA_MAX_AGE):
    now=time.time() if now is None else now
    if not roles or not {'portal-access','portal-admin'}.issubset(roles):return False
    if not expected_acr or not isinstance(claims,dict):return False
    return (claims.get('active') is True and claims.get('sub')==subject and claims.get('acr')==expected_acr and mfa_policy.admin_fresh(claims.get('auth_time'),seen,now,max_age))

def uid(value):
    if not isinstance(value,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',value):raise Rejected('Geçersiz kullanıcı kimliği.')
    return value

def user_fields(data,create=False):
    if not isinstance(data,dict):raise Rejected('Geçersiz kayıt.')
    keys=['firstName','lastName','email']+(['username'] if create else [])
    result={}
    for k in keys:
        v=data.get(k,'')
        if not isinstance(v,str) or not v.strip() or len(v)>254 or any(ord(c)<32 for c in v):raise Rejected('Zorunlu alanları kontrol edin.')
        result[k]=v.strip()
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',result['email']):raise Rejected('E-posta adresini kontrol edin.')
    if create and not re.fullmatch(r'[a-zA-Z0-9._-]{3,64}',result['username']):raise Rejected('Kullanıcı adı 3–64 ASCII harf, rakam, nokta, tire veya alt çizgi olmalıdır.')
    return result

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

class Keycloak:
    """Dedicated service account, HTTPS internal endpoint, scoped by managed group.
    The service account must have fine-grained permissions independently of this code.
    """
    def __init__(self,base,client,secret,group_id,group_path,*,tls_context=None,realm=None):
        p=urlsplit(base)
        if p.scheme!='https' or not p.hostname or p.username or p.password or p.query or p.fragment or p.path.rstrip('/')!='/auth':raise ValueError('HTTPS Keycloak /auth endpoint required')
        if not client or client in {'admin-cli','aidexa-portal',envconfig.oidc_client_id()} or not secret:raise ValueError('Dedicated service account required')
        self.realm=realm or envconfig.oidc_realm();self.base=base.rstrip('/');self.client=client;self.secret=secret;self.group=uid(group_id);self.group_path=group_path;self.opener=build_opener(ProxyHandler({}),NoRedirect(),HTTPSHandler(context=tls_context or ssl.create_default_context()))
        if not group_path.startswith('/') or group_path=='/':raise ValueError('Managed group required')
    def request(self,path,method='GET',data=None,token=None,form=False):
        headers={'Accept':'application/json'};body=None
        if token:headers['Authorization']='Bearer '+token
        if data is not None:
            body=(urlencode(data) if form else json.dumps(data)).encode();headers['Content-Type']='application/x-www-form-urlencoded' if form else 'application/json'
        try:
            with self.opener.open(Request(self.base+path,data=body,headers=headers,method=method),timeout=10) as r:
                raw=r.read(2_000_001)
                if len(raw)>2_000_000:raise UpstreamError('Response too large')
                return json.loads(raw) if raw else None
        except Exception as exc:
            error=UpstreamError('Kimlik servisi işlemi doğrulanamadı.');error.step=step_name(method,path)
            raise error from exc
    def token(self):
        return self.request('/realms/'+self.realm+'/protocol/openid-connect/token','POST',{'grant_type':'client_credentials','client_id':self.client,'client_secret':self.secret},form=True)['access_token']
    def call(self,path,method='GET',data=None):return self.request('/admin/realms/'+self.realm+path,method,data,self.token())
    def members(self):
        out=[]
        for start in range(0,10000,100):
            page=self.call('/groups/'+self.group+'/members?'+urlencode({'first':start,'max':100}))
            out.extend(page)
            if len(page)<100:return out
        raise UpstreamError('Yönetilen kullanıcı sınırı aşıldı.')
    def subject_exists(self,target):
        """Exact subject lookup for the personnel module. True only if the Keycloak user id equals target,
        the account is a normal (non service/federated) user and a member of the managed group.
        Unknown id or malformed id -> False. Upstream failure -> UpstreamError (caller must deny)."""
        try:target=uid(target)
        except Rejected:return False
        try:user=self.call('/users/'+target)
        except UpstreamError as exc:
            if isinstance(exc.__cause__,HTTPError) and exc.__cause__.code==404:return False
            raise
        if not isinstance(user,dict) or user.get('id')!=target or user.get('serviceAccountClientId') or user.get('federationLink'):return False
        groups=self.call('/users/'+target+'/groups')
        return isinstance(groups,list) and any(isinstance(g,dict) and g.get('id')==self.group for g in groups)
    def safe_target(self,target,actor):
        target=uid(target)
        if target==actor:raise Rejected('Kendi yönetici hesabınız değiştirilemez.')
        if not any(u['id']==target for u in self.members()):raise Rejected('Kullanıcı yönetilen grup dışında.')
        user=self.call('/users/'+target)
        if user.get('serviceAccountClientId') or user.get('federationLink'):raise Rejected('Korunan hesap.')
        # Fail closed for any non-portal effective realm privilege or client mapping.
        effective=self.call('/users/'+target+'/role-mappings/realm/composite')
        safe=ROLES|{ROL_IK,'default-roles-'+self.realm,'offline_access','uma_authorization'}
        if any(r['name'] not in safe for r in effective):raise Rejected('Korunan veya kapsam dışı rol.')
        # Refuse accounts with unexpected client role mappings (including realm-management).
        mappings=self.call('/users/'+target+'/role-mappings').get('clientMappings',{})
        if any(k!='account' or any(r.get('name') not in {'view-profile','manage-account','manage-account-links'} for r in v.get('mappings',[])) for k,v in mappings.items()):raise Rejected('Korunan istemci rolü.')
        return user
    def users(self):
        return [{k:u.get(k) for k in ('id','username','firstName','lastName','email','enabled')} for u in self.members()]
    def directory_users(self):
        """A-23: managed-group members for the personnel form. Only id/username/firstName/lastName; service-account and
        federated users are left out (same rule as subject_exists). Uses members() (group members, paginated)."""
        return [{k:(u.get(k) if isinstance(u.get(k),str) else '') for k in ('id','username','firstName','lastName')} for u in self.members() if isinstance(u,dict) and not u.get('serviceAccountClientId') and not u.get('federationLink')]
    def role_reps(self,target,names,source=''):
        """EXA-116: rol temsilleri kullanicinin rol listesinden alinir (source='/available': atanabilir, '': atanmis).
        GET /roles/{ad} view-realm ister; hizmet hesabinda yalniz map-role vardir ve yetkisi bilerek dar tutulur."""
        found={x.get('name'):x for x in self.call('/users/'+target+'/role-mappings/realm'+source) if x.get('name') in names}
        if any(x.get('composite') or x.get('clientRole') for x in found.values()):raise Rejected('Bileşik veya kapsam dışı rol.')
        if set(found)!=set(names):raise UpstreamError('Rol hizmet hesabının atayabildiği roller arasında yok.')
        return [found[n] for n in sorted(found)]
    def create(self,data,actor):
        user=user_fields(data,True);user['username']=user['username'].lower()  # Keycloak kullanici adini kucuk harfle saklar
        apps=data.get('apps',[])
        if not isinstance(apps,list) or len(apps)>len(APPS) or any(not isinstance(x,str) or x not in APPS for x in apps) or len(set(apps))!=len(apps):raise Rejected('Uygulama seçimi geçersiz.')
        requested={'portal-access',*('access-'+x for x in apps)}
        try:self.call('/users','POST',{**user,'enabled':False,'emailVerified':False,'requiredActions':['UPDATE_PASSWORD'],'groups':[self.group_path]})
        except UpstreamError as exc:
            if exc.code==409:raise Conflict('Bu kullanıcı adı veya e-posta zaten kayıtlı.') from exc
            if exc.code is None:raise Incomplete('Kimlik servisinden yanıt alınamadı. Hesap devre dışı olarak oluşmuş olabilir; yeniden denemeden önce kullanıcı listesine bakın.',exc) from exc
            raise
        try:return self.finish_create(user,requested,actor)
        except (UpstreamError,Rejected) as exc:
            raise Incomplete('Hesap devre dışı olarak oluşturuldu, ancak uygulama yetkileri doğrulanamadı. Yeniden oluşturmayın; hesabı listeden seçip yetkilerini "Uygulama yetkileri" ekranından verin.',exc) from exc
    def finish_create(self,user,requested,actor):
        matches=[u for u in self.members() if u.get('username')==user['username']]
        if len(matches)!=1:raise UpstreamError('Hesap oluşturulduysa devre dışı kaldı; grup üyeliği doğrulanamadı.')
        target=matches[0]['id']
        current=self.safe_target(target,actor)
        if current.get('enabled') is not False:raise UpstreamError('Yeni hesap devre dışı değil.')
        self.call('/users/'+target+'/role-mappings/realm','POST',self.role_reps(target,requested,'/available'))
        assigned={r['name'] for r in self.call('/users/'+target+'/role-mappings/realm') if r['name'] in ROLES}
        if assigned!=requested:raise UpstreamError('Rol ataması doğrulanamadı; hesap devre dışı kaldı.')
        return target
    def edit(self,target,data,actor):
        old=self.safe_target(target,actor); fields=user_fields(data)
        if fields['email']!=old.get('email'):fields['emailVerified']=False
        self.call('/users/'+target,'PUT',fields)
    def role(self,target,role,grant,actor):
        self.safe_target(target,actor)
        # Modul kapaliyken IK rolu verilmez ama geri alinabilir.
        if type(grant) is not bool or role not in (assignable() if grant else ROLES|{ROL_IK}):raise Rejected('Yalnızca tanımlı uygulama rolleri değiştirilebilir.')
        path='/users/'+target+'/role-mappings/realm'
        if any(r['name']==role for r in self.call(path)) is grant:return  # zaten istenen durumda
        try:reps=self.role_reps(target,{role},'/available' if grant else '')
        except UpstreamError as exc:
            if role==ROL_IK and grant and exc.step is None:raise Incomplete('İK yöneticisi rolü sunucuda henüz oluşturulmamış veya bu panelin rolü verme izni yok. Hiçbir yetki değişmedi.',exc) from exc
            raise
        self.call(path,'POST' if grant else 'DELETE',reps)
    def activate(self,target,password,actor):
        old=self.safe_target(target,actor)
        if old.get('enabled') is not False:raise Rejected('Yalnızca devre dışı hesap etkinleştirilebilir.')
        if not isinstance(password,str) or not 16<=len(password)<=128 or any(ord(c)<32 for c in password):raise Rejected('Geçici parola 16–128 karakter olmalıdır.')
        path='/users/'+target
        self.call(path+'/reset-password','PUT',{'type':'password','value':password,'temporary':True})
        current=self.safe_target(target,actor)
        if current.get('enabled') is not False or 'UPDATE_PASSWORD' not in current.get('requiredActions',[]):raise UpstreamError('Zorunlu parola değişimi doğrulanamadı.')
        self.call(path,'PUT',{'enabled':True})
        if self.safe_target(target,actor).get('enabled') is not True:raise UpstreamError('Etkinleştirme doğrulanamadı.')
    def disable(self,target,actor):
        self.safe_target(target,actor)
        self.call('/users/'+target,'PUT',{'enabled':False})
        self.call('/users/'+target+'/logout','POST')
        if self.safe_target(target,actor).get('enabled') is not False:raise UpstreamError('Devre dışı bırakma doğrulanamadı.')
    def roles(self,target,actor):
        self.safe_target(target,actor)
        return [r['name'] for r in self.call('/users/'+target+'/role-mappings/realm') if r['name'] in ROLES|{ROL_IK}]
    def access(self,start):
        """A-263: karsilastirma ekrani icin yonetilen kullanicilarin bugunku rolleri; yalniz okur, 25'er kullanici. Grup ve bilesik roller dahildir."""
        if not isinstance(start,str) or not re.fullmatch(r'0|[1-9][0-9]{0,4}',start):raise Rejected('Geçersiz sayfa.')
        start=int(start);page=self.call('/groups/'+self.group+'/members?'+urlencode({'first':start,'max':25}));wanted=ROLES|{ROL_IK,'portal-admin'}
        items=[{'id':u['id'],'roles':sorted({r['name'] for r in self.call('/users/'+uid(u['id'])+'/role-mappings/realm/composite')}&wanted)} for u in page]
        return {'items':items,'next':start+25 if len(page)==25 else None}
    def sessions(self,target,actor):
        self.safe_target(target,actor)
        return [{k:s.get(k) for k in ('id','start','lastAccess')} for s in self.call('/users/'+target+'/sessions')]
    def revoke(self,target,actor):
        self.safe_target(target,actor);self.call('/users/'+target+'/logout','POST')

class Store:
    def __init__(self,path):
        self.path=Path(path)
        if not self.path.parent.is_dir():raise ValueError('Persistent private directory required')
        if self.path.is_symlink():raise ValueError('Symlink forbidden')
        fd=os.open(self.path,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600);os.close(fd)
        if self.path.stat().st_mode & 0o077:raise ValueError('Private database required')
        with self.db() as db:
            db.executescript('CREATE TABLE IF NOT EXISTS audit(id TEXT PRIMARY KEY,ts INTEGER,actor TEXT,action TEXT,target TEXT,outcome TEXT);CREATE TABLE IF NOT EXISTS publication(slug TEXT PRIMARY KEY,state TEXT NOT NULL);CREATE TABLE IF NOT EXISTS mfa_policy(role TEXT PRIMARY KEY,required INTEGER NOT NULL CHECK(required IN (0,1)),updated_by TEXT NOT NULL,updated_at INTEGER NOT NULL,version INTEGER NOT NULL);CREATE TABLE IF NOT EXISTS session_settings(key TEXT PRIMARY KEY,minutes INTEGER NOT NULL CHECK(minutes BETWEEN 15 AND 480),updated_by TEXT NOT NULL,updated_at INTEGER NOT NULL,version INTEGER NOT NULL);')
            db.execute("INSERT OR IGNORE INTO mfa_policy VALUES('portal-admin',1,'system',?,1)",(int(time.time()),))
    @contextmanager
    def db(self):
        db=sqlite3.connect(self.path,timeout=10)
        try:
            with db:yield db
        finally:db.close()
    def intent(self,actor,action,target):
        key=secrets.token_hex(16)
        with self.db() as db:db.execute('INSERT INTO audit VALUES(?,?,?,?,?,?)',(key,int(time.time()),actor,action,target,'pending'))
        return key
    def finish(self,key,outcome):
        with self.db() as db:db.execute('UPDATE audit SET outcome=? WHERE id=?',(outcome,key))
    def audit(self):
        with self.db() as db:return [dict(zip(('id','ts','actor','action','target','outcome'),r)) for r in db.execute('SELECT * FROM audit ORDER BY ts DESC,rowid DESC LIMIT 200')]
    def publication(self):
        with self.db() as db:return {**dict.fromkeys(APPS,'unpublished'),**dict(db.execute('SELECT slug,state FROM publication'))}
    def set_publication(self,slug,state):
        if slug not in APPS or state not in STATES:raise Rejected('Yayın durumu geçersiz. Canlı yayın bu panelden açılamaz.')
        with self.db() as db:db.execute('INSERT INTO publication VALUES(?,?) ON CONFLICT(slug) DO UPDATE SET state=excluded.state',(slug,state))

    def mfa_policy(self):
        """Her bilinen rol icin {required,locked,version}. Kayit yok = kapali (surum 0); portal-admin her zaman acik+kilitli."""
        with self.db() as db:rows={r[0]:(bool(r[1]),r[2]) for r in db.execute('SELECT role,required,version FROM mfa_policy')}
        out={}
        for role in MFA_ROLES:
            locked=role in mfa_policy.LOCKED_ON;req,ver=rows.get(role,(False,0))
            out[role]={'required':True if locked else req,'locked':locked,'version':ver}
        return out
    def mfa_required_roles(self):
        return mfa_policy.effective_required(r for r,v in self.mfa_policy().items() if v['required'])
    @staticmethod
    def mfa_changes(changes):
        """Girdi dogrulamasi; [(rol,bool,surum)] dondurur."""
        if not isinstance(changes,list) or not 1<=len(changes)<=len(MFA_ROLES):raise Rejected('Geçersiz MFA değişikliği.')
        out=[];seen=set()
        for c in changes:
            if not isinstance(c,dict) or set(c)-{'role','required','version'}:raise Rejected('Geçersiz MFA değişikliği.')
            role,req,ver=c.get('role'),c.get('required'),c.get('version')
            if role not in MFA_ROLES or role in seen:raise Rejected('Tanımsız veya tekrarlanan rol.')
            if type(req) is not bool or type(ver) is not int or ver<0:raise Rejected('Geçersiz MFA değişikliği.')
            if role in mfa_policy.LOCKED_ON and not req:raise Rejected('Yönetici ekranları her zaman MFA ister; portal-admin için MFA kapatılamaz.')
            seen.add(role);out.append((role,req,ver))
        return out
    def set_mfa_policy(self,actor,changes):
        """Tek islemde atomik; herhangi bir rolun surumu uyusmazsa hicbiri uygulanmaz (Conflict -> 409)."""
        items=self.mfa_changes(changes);now=int(time.time())
        with self.db() as db:
            db.execute('BEGIN IMMEDIATE')
            current={r[0]:(bool(r[1]),r[2]) for r in db.execute('SELECT role,required,version FROM mfa_policy')}
            for role,req,ver in items:
                if current.get(role,(False,0))[1]!=ver:raise Conflict('MFA politikası başka bir yönetici tarafından değiştirilmiş; sayfayı yenileyip tekrar deneyin.')
            for role,req,ver in items:
                if current.get(role,(False,0))[0]==req and role in current:continue
                if role not in current and not req:continue
                db.execute('INSERT INTO mfa_policy VALUES(?,?,?,?,1) ON CONFLICT(role) DO UPDATE SET required=excluded.required,updated_by=excluded.updated_by,updated_at=excluded.updated_at,version=version+1',(role,int(req),actor,now))

    def session_minutes(self,key):
        """Etkin sure (dk). Kayit yok, gecersiz ya da okuma hatasi: varsayilan 120 (istek asla bu yuzden dusmez)."""
        if key not in SESSION_KEYS:raise KeyError(key)
        try:
            with self.db() as db:row=db.execute('SELECT minutes FROM session_settings WHERE key=?',(key,)).fetchone()
        except sqlite3.Error:return mfa_policy.DEFAULT_IDLE_MINUTES
        return row[0] if row and mfa_policy.valid_idle_minutes(row[0]) else mfa_policy.DEFAULT_IDLE_MINUTES
    def session_settings(self):
        """Yonetim paneli icin: her ayar {minutes,default,min,max,version}."""
        with self.db() as db:rows={r[0]:(r[1],r[2]) for r in db.execute('SELECT key,minutes,version FROM session_settings')}
        out={}
        for key in SESSION_KEYS:
            m,v=rows.get(key,(None,0))
            out[key]={'minutes':m if mfa_policy.valid_idle_minutes(m) else mfa_policy.DEFAULT_IDLE_MINUTES,'default':mfa_policy.DEFAULT_IDLE_MINUTES,'min':mfa_policy.MIN_IDLE_MINUTES,'max':mfa_policy.MAX_IDLE_MINUTES,'version':v}
        return out
    @staticmethod
    def session_changes(changes):
        """Girdi dogrulamasi; [(anahtar,dakika,surum)] dondurur. Sinir disi / tam sayi olmayan deger reddedilir."""
        if not isinstance(changes,list) or not 1<=len(changes)<=len(SESSION_KEYS):raise Rejected('Geçersiz oturum süresi değişikliği.')
        out=[];seen=set()
        for c in changes:
            if not isinstance(c,dict) or set(c)-{'key','minutes','version'}:raise Rejected('Geçersiz oturum süresi değişikliği.')
            key,minutes,ver=c.get('key'),c.get('minutes'),c.get('version')
            if key not in SESSION_KEYS or key in seen:raise Rejected('Tanımsız veya tekrarlanan ayar.')
            if type(ver) is not int or ver<0:raise Rejected('Geçersiz oturum süresi değişikliği.')
            if not mfa_policy.valid_idle_minutes(minutes):raise Rejected('Süre %d ile %d dakika arasında, tam sayı olmalıdır.'%(mfa_policy.MIN_IDLE_MINUTES,mfa_policy.MAX_IDLE_MINUTES))
            seen.add(key);out.append((key,minutes,ver))
        return out
    def set_session_settings(self,actor,changes):
        """Tek islemde atomik; herhangi bir ayarin surumu uyusmazsa hicbiri uygulanmaz (Conflict -> 409)."""
        items=self.session_changes(changes);now=int(time.time())
        with self.db() as db:
            db.execute('BEGIN IMMEDIATE')
            current={r[0]:(r[1],r[2]) for r in db.execute('SELECT key,minutes,version FROM session_settings')}
            for key,minutes,ver in items:
                if current.get(key,(None,0))[1]!=ver:raise Conflict('Oturum ayarı başka bir yönetici tarafından değiştirilmiş; sayfayı yenileyip tekrar deneyin.')
            for key,minutes,ver in items:
                db.execute('INSERT INTO session_settings VALUES(?,?,?,?,1) ON CONFLICT(key) DO UPDATE SET minutes=excluded.minutes,updated_by=excluded.updated_by,updated_at=excluded.updated_at,version=version+1',(key,minutes,actor,now))

class Admin:
    def __init__(self,gateway,store):self.gateway=gateway;self.store=store
    def mutate(self,actor,action,data):
        if not isinstance(data,dict):raise Rejected('Geçersiz istek.')
        target=data.get('id','')
        if action=='create':target='new-user'; fn=lambda:self.gateway.create(data,actor)
        elif action=='edit':target=uid(target);fn=lambda:self.gateway.edit(target,data,actor)
        elif action=='role':target=uid(target);fn=lambda:self.gateway.role(target,data.get('role'),data.get('grant'),actor)
        elif action=='activate':target=uid(target);fn=lambda:self.gateway.activate(target,data.get('password'),actor)
        elif action=='disable':target=uid(target);fn=lambda:self.gateway.disable(target,actor)
        elif action=='revoke':target=uid(target);fn=lambda:self.gateway.revoke(target,actor)
        elif action=='mfa_policy':
            try:items=self.store.mfa_changes(data.get('changes'));target='mfa:'+','.join(r+('=on' if q else '=off') for r,q,_ in items)
            except Rejected:target='mfa:invalid'  # reddedilen deneme de denetim kaydina girer; fn ayni hatayi tekrar uretir
            fn=lambda:self.store.set_mfa_policy(actor,data.get('changes'))
        elif action=='session_settings':
            # Denetim: kim (actor), ne zaman (ts), eski -> yeni degerler (target). Reddedilen deneme de kaydedilir.
            try:
                items=self.store.session_changes(data.get('changes'));old=self.store.session_settings()
                target='oturum:'+','.join('%s=%d->%d'%(k,old[k]['minutes'],m) for k,m,_ in items)
            except Rejected:target='oturum:invalid'
            fn=lambda:self.store.set_session_settings(actor,data.get('changes'))
        elif action=='publication':
            target=data.get('slug');
            if target not in APPS:raise Rejected('Geçersiz uygulama.')
            fn=lambda:self.store.set_publication(target,data.get('state'))
        else:raise Rejected('Geçersiz işlem.')
        key=self.store.intent(actor,action,target)
        try:result=fn()
        except Rejected:self.store.finish(key,'rejected');raise
        except Exception as exc:
            # Kullanici adi, e-posta, kimlik veya yanit govdesi yazilmaz; yalniz islem, adim ve HTTP kodu.
            log.warning('yonetim islemi dogrulanamadi: islem=%s adim=%s http=%s tur=%s',action,getattr(exc,'step',None) or '-',getattr(exc,'code',None) or '-',type(exc).__name__)
            self.store.finish(key,'unconfirmed');raise
        self.store.finish(key,'success');return result

def register_admin(app,verified_roles,verified_claims,service,expected_acr,stepup_enabled=False):
    """verified_claims must return *server-introspected* current token claims,
    with active/sub/client/issuer checks. Never pass decoded unsigned JWT claims.
    Explicitly configure ACR mapping and real MFA flow before enabling.
    """
    from flask import session,request,abort,redirect,jsonify,send_from_directory,make_response
    if not expected_acr or not callable(verified_claims):raise ValueError('MFA assurance is required')
    def window():
        """Kayan MFA tazelik penceresi: guvenlik katmani (security.mount) sunar; yoksa varsayilan."""
        ext=app.extensions.get('aidexa_admin_session_v1')
        return {'seen':ext['seen']() if ext else None,'max_age':ext['max_age']() if ext else mfa_policy.ADMIN_MFA_MAX_AGE}
    def touch():
        ext=app.extensions.get('aidexa_admin_session_v1')
        if ext:ext['touch']()
    def actor():
        sub=session.get('sub')
        if not sub or not session.get('access_token'):abort(401)
        try:roles=verified_roles();claims=verified_claims() if roles and 'portal-admin' in roles else None
        except Exception:abort(503)
        if not authorize(roles,claims,expected_acr,sub,**window()):abort(403)
        touch()  # yalniz yetki kontrolu gectikten sonra: kayan pencere son basarili yonetici istegiyle uzar
        return sub
    def page():
        # Oturum yok ya da bitmis: bos 401/403 yerine giris; giris bitince yeniden /admin acilir.
        login='/giris/baslat?next=/admin'
        sub=session.get('sub')
        if not sub or not session.get('access_token'):return redirect(login)
        try:roles=verified_roles();claims=verified_claims() if roles and 'portal-admin' in roles else None
        except Exception:abort(503)
        if roles is None:return redirect(login)
        if not authorize(roles,claims,expected_acr,sub,**window()):
            # A-21: bos Werkzeug 403 yerine Turkce sayfa / MFA yeniden dogrulama yonlendirmesi (yalniz sayfa istegi).
            gate=app.extensions.get('aidexa_admin_gate_v1')
            response=gate(roles,claims,expected_acr,sub,request.path) if gate else None
            if response is None:abort(403)
            return response
        touch()
        r=make_response(send_from_directory(ROOT,'admin.html'));r.headers['Cache-Control']='no-store';return r
    def links():
        """Yonetim menusundeki diger yonetici sayfalari; yalniz ilgili modul (ve tema anahtari) acikken gosterilir."""
        out=[]
        if app.extensions.get('aidexa_people_theme'):out.append({'title':'Tasarım Yönetimi','href':'/tasarim-yonetimi','icon':'palette'})
        if app.extensions.get('aidexa_people_v1'):out.append({'title':'Yenilikler','href':'/yenilikler/yonetim','icon':'sparkles'})
        return out
    def api(action):
        sub=actor()
        try:
            if request.method=='GET':
                if action=='context':data={'name':gorunen_ad(session,'Yönetici'),'csrf':session['csrf'],'links':links(),'users':service.gateway.users(),'roles':sorted(ROLES),'hr_role':ROL_IK if ROL_IK in assignable() else None,'mfa':{'stepup_enabled':bool(stepup_enabled),'roles':service.store.mfa_policy()},'session':service.store.session_settings(),'apps':[{'slug':a['slug'],'title':a['title'],'group':g['title'],'state':service.store.publication()[a['slug']]} for g in CATALOG for a in g['apps']]}
                elif action=='session_view':data={'session':service.store.session_settings()}  # EXA-121: Sistem Ayarları; kullanıcı listesi çekilmez
                elif action=='audit':data=service.store.audit()
                elif action=='roles':data=service.gateway.roles(uid(request.args.get('id')),sub)
                elif action=='access':data=service.gateway.access(request.args.get('start','0'))
                elif action=='sessions':data=service.gateway.sessions(uid(request.args.get('id')),sub)
                else:abort(404)
            else:
                expected=session.get('csrf','');provided=request.headers.get('X-CSRF-Token','')
                if not expected or not hmac.compare_digest(expected,provided):abort(403)
                if not request.is_json or request.content_length is None or request.content_length>16384:abort(400)
                data={'result':service.mutate(sub,action,request.get_json())}
            r=jsonify(data)
        except Conflict as e:r=jsonify(error=str(e));r.status_code=409
        except Rejected as e:r=jsonify(error=str(e));r.status_code=400
        except Incomplete as e:r=jsonify(error=str(e));r.status_code=502
        except UpstreamError:r=jsonify(error='Kimlik servisi işlemi doğrulanamadı; denetim kaydını kontrol edin.');r.status_code=502
        r.headers['Cache-Control']='no-store';return r
    existing=[r for r in app.url_map.iter_rules() if r.rule=='/admin']
    if len(existing)!=1:raise RuntimeError('Expected existing /admin route')
    app.view_functions[existing[0].endpoint]=page
    app.add_url_rule('/portal-admin-v128/api/<action>','portal_admin_api',api,methods=['GET','POST'])
    for name in ('admin.css','admin.js','yetki.js','sifreli.js'):
        app.add_url_rule('/portal-admin-v128/'+name,'portal_admin_'+name,lambda name=name:send_from_directory(ROOT,name))
    # A-28/A-31: personel modulundeki ortak arayuz dosyalari (yardim, dugme standardi); Docker'da /app/aidexa_people, kaynak agacinda ../aidexa_people
    shared=next((p for p in (ROOT/'aidexa_people'/'static',ROOT.parent/'aidexa_people'/'static') if p.is_dir()),None)
    if shared is not None:
        for name in ('ui-kit.css','ui-kit.js','field-help-texts.js','searchable-select.js','aidx-icons.js'):
            app.add_url_rule('/portal-admin-v128/'+name,'portal_admin_'+name.replace('.','_').replace('-','_'),lambda name=name:send_from_directory(shared,name))
