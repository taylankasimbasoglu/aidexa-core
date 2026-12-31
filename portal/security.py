"""Portal security integration. No identity realm mutations or application business data."""
import math, os, time, re, hmac
from pathlib import Path
from urllib.parse import urlsplit
import requests

import envconfig
import insan_kaynaklari
from people_mount import gorunen_ad
import mfa_policy
import page_paths
ISSUER_EXPECTED=envconfig.oidc_issuer()
CLIENT_EXPECTED=envconfig.oidc_client_id()
PUBLIC_ORIGIN=envconfig.public_origin()
class IdentityUnavailable(Exception): pass

def check_claims(data, subject, now=None):
    now=time.time() if now is None else now
    if not isinstance(data,dict) or data.get('active') is not True:return None
    if not isinstance(subject,str) or not subject or data.get('sub')!=subject:return None
    if data.get('iss')!=ISSUER_EXPECTED:return None
    if (data.get('client_id') or data.get('azp'))!=CLIENT_EXPECTED:return None
    if data.get('azp',CLIENT_EXPECTED)!=CLIENT_EXPECTED:return None
    aud=data.get('aud');aud=[aud] if isinstance(aud,str) else aud
    if not isinstance(aud,list) or CLIENT_EXPECTED not in aud:return None
    exp=data.get('exp');nbf=data.get('nbf',0)
    if any(type(x) not in (int,float) or not math.isfinite(x) for x in (exp,nbf)):return None
    if exp<=now or nbf>now:return None
    realm=data.get('realm_access')
    if realm is None:
        # Portal rolu olmayan kullanicinin token'inda realm_access hic bulunmaz. Bu gecersiz token degil,
        # "yetkisiz kullanici"dir: bos rol listesiyle devam edilir, portal 'erisim yok' ekranini gosterir.
        realm={'roles':[]};data={**data,'realm_access':realm}
    if not isinstance(realm,dict):return None
    roles=realm.get('roles')
    if not isinstance(roles,list) or any(not isinstance(r,str) for r in roles):return None
    return data

class Identity:
    def __init__(self,issuer,client,secret,post=None):
        if issuer!=ISSUER_EXPECTED or client!=CLIENT_EXPECTED or not secret:raise ValueError('Unexpected identity configuration')
        self.issuer=issuer;self.client=client;self.secret=secret;self.post=post or self._post
    @staticmethod
    def _post(*args,**kwargs):
        with requests.Session() as http:
            http.trust_env=False
            return http.post(*args,**kwargs)
    def claims(self,token,subject):
        if not isinstance(token,str) or not token or len(token)>32768:return None
        try:
            r=self.post(self.issuer+'/protocol/openid-connect/token/introspect',auth=(self.client,self.secret),data={'token':token},timeout=(5,10),allow_redirects=False)
            if r.status_code!=200:raise IdentityUnavailable('Identity verification unavailable')
            return check_claims(r.json(),subject)
        except IdentityUnavailable:raise
        except Exception:raise IdentityUnavailable('Identity verification unavailable') from None
    def refresh(self,refresh_token):
        """A-13: Keycloak'tan refresh_token ile yeni token seti ister. Yeni access token'i DOGRULAMAZ (cagiran claims() ile dogrular).
        Dondurur: {'access_token':..,'refresh_token'?:..,'id_token'?:..} | None (400/401: invalid_grant vb., oturum bitmis).
        Ag hatasi, 5xx ve beklenmeyen yanitlar IdentityUnavailable. Token'lar asla loglanmaz."""
        if not isinstance(refresh_token,str) or not refresh_token or len(refresh_token)>32768:return None
        try:
            r=self.post(self.issuer+'/protocol/openid-connect/token',auth=(self.client,self.secret),data={'grant_type':'refresh_token','refresh_token':refresh_token},timeout=(5,10),allow_redirects=False)
            if r.status_code in (400,401):return None
            if r.status_code!=200:raise IdentityUnavailable('Token refresh unavailable')
            data=r.json()
            if not isinstance(data,dict) or not isinstance(data.get('access_token'),str) or not data['access_token'] or len(data['access_token'])>32768:raise IdentityUnavailable('Token refresh unavailable')
            out={'access_token':data['access_token']}
            for k in ('refresh_token','id_token'):
                v=data.get(k)
                if isinstance(v,str) and v and len(v)<=32768:out[k]=v
            return out
        except IdentityUnavailable:raise
        except Exception:raise IdentityUnavailable('Token refresh unavailable') from None

def _origin(url):
    p=urlsplit(url);return p.scheme+'://'+p.netloc
# Cikis sonrasi Keycloak oturum kapatma adresine yonlendirme bir form gonderiminin devamidir;
# Keycloak baska bir kaynakta ise (test.* -> www.*/auth) form-action bu kaynagi da icermeli.
ISSUER_ORIGIN=_origin(ISSUER_EXPECTED)
FORM_ACTION="'self'" if ISSUER_ORIGIN==PUBLIC_ORIGIN else "'self' "+ISSUER_ORIGIN
CSP="default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; font-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action "+FORM_ACTION+"; object-src 'none'"

def headers(path):
    return {'Cache-Control':'no-store, private','Pragma':'no-cache','X-Content-Type-Options':'nosniff','Cross-Origin-Resource-Policy':'same-origin','X-Frame-Options':'DENY','Referrer-Policy':'same-origin','Permissions-Policy':'camera=(), microphone=(), geolocation=()','Content-Security-Policy':CSP}

def same_origin(origin):return origin==PUBLIC_ORIGIN

def valid_csrf(expected, supplied):
    if not isinstance(expected,str) or not isinstance(supplied,str):return False
    if not (16 <= len(expected) <= 256 and 16 <= len(supplied) <= 256):return False
    try:return hmac.compare_digest(expected.encode('ascii'),supplied.encode('ascii'))
    except UnicodeEncodeError:return False

def mutation_allowed(origin,expected,supplied,fetch_site=None):
    return same_origin(origin) and fetch_site in (None,'same-origin') and valid_csrf(expected,supplied)


def is_protected(path,app_paths):
    return path=='/panel' or path.startswith('/panel/') or path in ('/admin','/cikis') or path.startswith(('/portal-v127/','/portal-admin-v128/')) or path in page_paths.PEOPLE_PATHS or path in app_paths or path in ('/belge-kocan','/insan-kaynaklari') or path.startswith(('/belge-kocan/','/insan-kaynaklari/'))  # EXA-74, EXA-121

def mount(existing, *, admin_service=None, expected_acr=None, mfa_stepup_acr=None):
    """Call once AFTER original app is imported. Keep its OIDC login and logout handlers.
    Admin disabled by default. Enable only after real MFA and delegated permissions test.
    """
    from flask import session, g, request, abort
    from portal_backend import register, CATALOG
    from admin_backend import register_admin
    app=existing.app
    if app.extensions.get('aidexa_security_v129'):raise RuntimeError('Already mounted')
    for key,value in {'SESSION_COOKIE_NAME':'__Host-aidexa-portal','SESSION_COOKIE_SECURE':True,'SESSION_COOKIE_HTTPONLY':True,'SESSION_COOKIE_SAMESITE':'Lax','SESSION_COOKIE_PATH':'/'}.items():
        if app.config.get(key)!=value:raise RuntimeError('Unsafe session configuration: '+key)
    if app.config.get('SESSION_COOKIE_DOMAIN'):raise RuntimeError('Host-only cookie required')
    if app.config.get('SESSION_TYPE') not in {'cachelib','redis','filesystem','sqlalchemy','memcached','mongodb'}:
        raise RuntimeError('Server-side session required')
    from flask_session.base import ServerSideSessionInterface
    if not isinstance(app.session_interface, ServerSideSessionInterface):
        raise RuntimeError('Server-side session interface required')
    identity=Identity(existing.ISSUER,existing.CLIENT,existing.SECRET)
    app_paths=page_paths.catalog_paths(CATALOG)|{page_paths.NOTICES,page_paths.ANASAYFA,page_paths.ANASAYFA.lower()}
    def verified_with_refresh():
        """A-13: access token suresi dolduysa (introspection active=false) oturumdaki refresh token ile sessizce yenile.
        Yeni token ayni check_claims kontrollerinden (ayni sub dahil) gecmeden oturuma yazilmaz.
        Yenileme basarisizsa oturum temizlenir (temiz giris); ag/5xx hatasi IdentityUnavailable (503) olarak yayilir."""
        sub=session.get('sub')
        data=identity.claims(session.get('access_token'),sub)
        if data is not None:return data
        refresh_token=session.get('refresh_token')
        if not isinstance(sub,str) or not sub or not isinstance(refresh_token,str) or not refresh_token:return None
        tokens=identity.refresh(refresh_token)
        data=identity.claims(tokens['access_token'],sub) if tokens else None
        if data is None:
            session.clear();return None
        session['access_token']=tokens['access_token']
        session['refresh_token']=tokens.get('refresh_token',refresh_token)
        if tokens.get('id_token'):session['id_token']=tokens['id_token']
        session.modified=True
        return data
    def claims():
        if not hasattr(g,'aidexa_claims'):
            g.aidexa_claims=verified_with_refresh()
        return g.aidexa_claims
    def turetilmis(raw,sub):
        """A-263: yetki duzeni etkinse modul erisimi rol kaydindan gelir; degilse Keycloak rolleri aynen doner. Portal yoneticisi icin sorulmaz."""
        karar=app.extensions.get('aidexa_yetki_v1')
        if not karar or not sub or 'portal-access' not in raw or 'portal-admin' in raw:return raw
        try:k=karar(sub)
        except Exception:return {r for r in raw if not r.startswith('access-')}  # duzenin durumu okunamadi: portal acilir, modul erisimi kapali kalir
        return k.roller(raw) if k else raw
    def roles():
        if not hasattr(g,'aidexa_roles'):
            data=claims()
            g.aidexa_roles=turetilmis(set(data['realm_access']['roles']),data.get('sub') or session.get('sub')) if data else None
        return set(g.aidexa_roles) if g.aidexa_roles is not None else None
    # Request-scoped verified identity callbacks (introspected token), reused by optional modules.
    app.extensions['aidexa_identity_v1']={'roles':roles,'claims':claims}
    # Oturum suresi karari (16.12.2026): portal oturumu ve yonetici MFA tazeligi KAYAN penceredir; sureler yonetim
    # panelinden (admin_backend.Store.session_settings) dakika olarak ayarlanir. Depo yoksa/okunamazsa varsayilan 120 dk.
    from datetime import timedelta
    def _minutes(key):
        if admin_service is None:return mfa_policy.DEFAULT_IDLE_MINUTES
        try:return admin_service.store.session_minutes(key)
        except Exception:return mfa_policy.DEFAULT_IDLE_MINUTES
    def admin_max_age():return _minutes('admin_reverify_idle_minutes')*60
    def admin_seen():
        value=session.get('admin_seen')
        return value if type(value) in (int,float) else None
    def admin_touch():
        """Son basarili yonetici istegi zamani. YALNIZ yetki kontrolu gectikten sonra cagrilir; acr kuralini gevsetmez."""
        session['admin_seen']=time.time()
    app.extensions['aidexa_admin_session_v1']={'max_age':admin_max_age,'seen':admin_seen,'touch':admin_touch}
    @app.before_request
    def apply_session_lifetime():
        # Her istekte oturum omru ayardan gelir; flask-session depo TTL'ini ve cerez omrunu kaydederken bu degerden alir.
        app.config['PERMANENT_SESSION_LIFETIME']=timedelta(minutes=_minutes('portal_session_idle_minutes'))
    register(app,roles,publication=admin_service.store.publication if admin_service is not None else None,admin_enabled=admin_service is not None)
    if admin_service is not None:
        if not expected_acr:raise RuntimeError('Explicit MFA assurance required')
        register_admin(app,roles,claims,admin_service,expected_acr,stepup_enabled=bool(mfa_stepup_acr))
    if mfa_stepup_acr:
        # Rol bazli MFA yukseltmesi (A-08). Yalniz AIDEXA_MFA_STEPUP_ENABLED=1 iken kurulur; yoksa giris akisi degismez.
        def required_roles():
            stored=admin_service.store.mfa_required_roles() if admin_service is not None else mfa_policy.effective_required(())
            # EXA-121: IK yoneticisi personel verisine MFA'siz erisemez; modul acikken giriste MFA istenir (yalniz sikilastirir).
            return stored|{insan_kaynaklari.ROL_IK} if os.environ.get('AIDEXA_IK_ACIK','')=='1' else stored
        def decide(attempt):
            """'proceed' | 'retry' | 'fail' | 'unavailable'. Callback'te yeni oturum icin cagrilir."""
            try:data=identity.claims(session.get('access_token'),session.get('sub'))
            except IdentityUnavailable:return 'unavailable'
            if not data:return mfa_policy.FAIL
            raw=set(data['realm_access']['roles'])
            return mfa_policy.stepup_decision(raw|turetilmis(raw,session.get('sub')),data.get('acr'),required_roles(),mfa_stepup_acr,attempt)
        app.extensions['aidexa_mfa_stepup_v1']={'acr':mfa_stepup_acr,'decide':decide}
    def admin_gate(roles,claims,expected,sub,path):
        """A-21: yonetici SAYFA istegi reddedildiginde bos 403 yerine Turkce sayfa ya da MFA yeniden dogrulama yonlendirmesi.
        Yetkisi (portal-access+portal-admin) olmayana asla yeniden dogrulama sunulmaz. Sayfa disi yol: None (cagiran 403 verir)."""
        import time as _t
        from flask import render_template, make_response, redirect
        from urllib.parse import quote
        if not mfa_policy.admin_page_path(path):return None
        common={'name':gorunen_ad(session),'csrf':session.get('csrf')}
        def shown(body,status):
            r=make_response(body,status);r.headers['Cache-Control']='no-store';return r
        if not roles or 'portal-access' not in roles or 'portal-admin' not in roles:
            return shown(render_template('portal.html',view='denied',**common),403)
        retry='/giris/yeniden-dogrula?next='+quote(path,safe='/')
        if mfa_policy.admin_claims_state(claims,expected,sub,seen=admin_seen(),max_age=admin_max_age())!='reverify':
            return shown(render_template('portal.html',view='error',message='Bu sayfaya erişim yetkiniz bulunmuyor.',**common),403)
        done=session.get('reverify_done')
        if type(done) in (int,float) and 0<=_t.time()-done<=120:
            # Dongu korumasi: yeniden dogrulamadan hemen sonra kontrol yine basarisizsa otomatik yonlendirme yok.
            session.pop('reverify_done',None);session.modified=True
            return shown(render_template('portal.html',view='error',message='Yönetici ekranı için iki adımlı doğrulama tamamlanamadı. Lütfen telefonunuzdaki doğrulama uygulamasıyla yeniden giriş yapın; sorun sürerse yöneticinizle iletişime geçin.',retry_href=retry,retry_label='Yeniden dene',**common),403)
        return redirect(retry)
    app.extensions['aidexa_admin_gate_v1']=admin_gate
    @app.before_request
    def origin_guard():
        if request.method=='POST' and request.path in page_paths.FILO_TELEFON:
            if not same_origin(request.headers.get('Origin')) or request.headers.get('Sec-Fetch-Site') not in (None,'same-origin'):abort(403)
            return
        if request.method not in ('GET','HEAD','OPTIONS') and (request.path=='/cikis' or is_protected(request.path,app_paths)):
            supplied=request.form.get('csrf','') if request.path=='/cikis' else request.headers.get('X-CSRF-Token','')
            if not mutation_allowed(request.headers.get('Origin'),session.get('csrf'),supplied,request.headers.get('Sec-Fetch-Site')):abort(403)
    @app.after_request
    def secure_response(response):
        if is_protected(request.path,app_paths):
            for k,v in headers(request.path).items():
                if k=='Content-Security-Policy' and page_paths.people_path(request.path) and response.headers.get(k):continue  # personnel module sets its own per-page CSP
                response.headers[k]=page_paths.own_csp(request.path,v) if k=='Content-Security-Policy' else v
        return response
    app.extensions['aidexa_security_v129']=True
    return app
