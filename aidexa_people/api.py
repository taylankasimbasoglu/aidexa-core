"""Mount into existing verified portal Flask app. No independent login or token parsing."""
import hmac, os, re, time
from datetime import date, datetime
from uuid import UUID
from decimal import Decimal
from .domain import Invalid, Conflict, Missing, Forbidden, subject, admin_allowed, indirme_adi, ADMIN_MFA_MAX_AGE

def jsonable(v):
    if isinstance(v,(date,datetime)): return v.isoformat()
    if isinstance(v,UUID): return str(v)
    if isinstance(v,Decimal): return str(v)
    if isinstance(v,dict): return {k:jsonable(x) for k,x in v.items()}
    if isinstance(v,(tuple,list)): return [jsonable(x) for x in v]
    return v

def home_form_action(public_origin,env=None):
    """Benim Sayfam CSP form-action: POST /cikis (ayni kaynak) ve ardindan Keycloak cikis adresine yonlendirme.
    Keycloak baska bir kaynaktaysa o kaynak da eklenir (portal/security.py ile ayni kural)."""
    try:
        import envconfig
        from urllib.parse import urlsplit
        u=urlsplit(envconfig.oidc_issuer(env)); origin=u.scheme+'://'+u.netloc
    except Exception:
        return "'self'"
    return "'self'" if origin==public_origin else "'self' "+origin

def register(app,store,verified_roles,verified_claims,verified_subject_exists,expected_acr,public_origin=None,verified_directory_users=None,catalog=None,running_version=None):
    from flask import request, session, jsonify, abort, g
    import psycopg
    if app.extensions.get('aidexa_people_v1'): raise RuntimeError('Already mounted')
    if not all(callable(fn) for fn in (verified_roles,verified_claims,verified_subject_exists)): raise ValueError('Verified identity callbacks required')
    if verified_directory_users is not None and not callable(verified_directory_users): raise ValueError('Directory listing callback must be callable')
    if not isinstance(expected_acr,str) or not expected_acr: raise ValueError('Explicit admin MFA assurance required')
    from .titles import Titles
    titles=Titles(store)
    from .releases import Releases
    releases=Releases(store,catalog,running_version)
    from .theme import Theme, theme_enabled
    from .theme_validation import ThemeRulesUnavailable
    theme=Theme(store)
    from .theme_logo import ThemeLogo, ENCODED_LIMIT, BRAND_CACHE_SECONDS
    logo=ThemeLogo(store)
    from .catalog import Catalog
    catalogs={'trainings':Catalog(store,'training'),'competencies':Catalog(store,'competency')}
    from .training_sessions import TrainingSessions
    sessions=TrainingSessions(store)
    from .family_requests import FamilyRequests
    from .contact_requests import ContactRequests
    from .document_requests import DocumentRequests
    from .leave import LeaveWorkflow
    leave=LeaveWorkflow(store)
    from .leave_admin import LeaveAdmin
    leave_admin=LeaveAdmin(store)
    from .social import Social
    social=Social(store)
    from .content import Content
    content=Content(store)
    from .calendar_service import CalendarService
    cal=CalendarService(store)
    from .city import CityService
    city=CityService(store)
    from .development import Development
    development=Development(store)
    from .support import Support
    support=Support(store)
    from .feedback import Feedback
    feedback=Feedback(store)
    from .personnel import Personnel, PHOTO_ENCODED
    personnel=Personnel(store)
    from .vehicle import Vehicle
    vehicle=Vehicle(store)
    from .duties import Duties
    duties=Duties(store)
    from .yetki import Yetki
    yetki=Yetki(store,catalog)
    from .hassas import Hassas, Kapali, BELGE_GOVDE
    hassas=Hassas(store)
    from .anahtar_yedek import AnahtarYedek, GOVDE as YEDEK_GOVDE, TAZE as YEDEK_TAZE
    anahtar_yedek=AnahtarYedek(store,hassas)
    from .hr_records import ALANLAR, HrRecords, IsgEgitim
    from .dokuman import Dokumanlar
    dokumanlar=Dokumanlar(store,hassas)
    hr_records=HrRecords(store);isg_egitim=IsgEgitim(store,development)
    from .personel_ek import PersonelEk
    personel_ek=PersonelEk(store,personnel,hassas,hr_records)
    from .hr_definitions import HrDefinitions
    from . import bildirim_metni,denetim,ik_ayar
    definitions=HrDefinitions(store)
    from .ik_rapor import IkRapor
    ik_rapor=IkRapor(store,hassas)
    from .benim import Page
    page_settings=Page(store)
    from .delegations import Delegations
    delegations=Delegations(store,yetki.adlar())
    from .calendar_notifications import CalendarNotifications
    inbox=CalendarNotifications(store)
    if public_origin is None:
        from envconfig import public_origin as _origin  # portal/envconfig.py, AIDEXA_PUBLIC_ORIGIN; varsayilan canli origin
        public_origin=_origin()
    prefix='/panel/people-v1'
    # A-263: yetki duzeni. Duzen etkin degilken karar None'dir ve asagidaki eski kurallar aynen gecerlidir. Portal yoneticisi icin sorulmaz.
    from .yetki_kapi import Kapi, DISI, GOVDEDE, SAHIBI
    from .db import vekaleten
    kapi=Kapi(store,catalog)
    def karar(sub):
        if getattr(g,'aidexa_karar_kim',None)!=sub: g.aidexa_karar=kapi.karar(sub);g.aidexa_karar_kim=sub
        return g.aidexa_karar
    app.extensions['aidexa_yetki_v1']=karar
    sor=lambda sub: app.extensions['aidexa_yetki_v1'](sub)
    def kapsam_denetle(izin,kural,s):
        """Kapsami sinirli rolde istegin konusu olan personel kapsamda olmali."""
        S=izin.sinir; va=request.view_args or {}; u=(request.method,kural)
        if S is None and not izin.kaynak: return
        if 'sub' in va: kisi=va['sub']
        elif u in SAHIBI: kisi=kapi.sahibi(SAHIBI[u],va['ident'])
        elif u in GOVDEDE: d=request.get_json(silent=True); kisi=d.get('subject') if isinstance(d,dict) else None
        else: kisi=None  # okuma yanitta suzulur; defter kaydini hr_records.save denetler
        if S is not None and kisi not in S and ('sub' in va or u in SAHIBI or u in GOVDEDE): raise Forbidden(DISI)
        if izin.kaynak: vekaleten.set({'kisiler':izin.vekaleten(kisi),'n':0})
    from . import ik_erisim
    ik_acik=os.environ.get('AIDEXA_IK_ACIK','')=='1'
    home_csp="default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https://www.denizfeneri.org.tr https://denizfeneri.org.tr; connect-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action "+home_form_action(public_origin)
    def admin_window():
        """Kayan MFA tazelik penceresi: portal guvenlik katmani (security.mount) sunar; yoksa varsayilan 120 dk."""
        ext=app.extensions.get('aidexa_admin_session_v1')
        return {'seen':ext['seen']() if ext else None,'max_age':ext['max_age']() if ext else ADMIN_MFA_MAX_AGE}
    def admin_touch():
        ext=app.extensions.get('aidexa_admin_session_v1')
        if ext: ext['touch']()
    def actor(admin=False,page=False,with_roles=False):
        s=session.get('sub')
        if not s or not session.get('access_token'): abort(401)
        try:
            roles=verified_roles()
            # EXA-121: IK yoneticisi yalniz ik_erisim.IZINLI uclarinda, ayni MFA ve tazelik kuraliyla; sayfalarda ve portal-admin'de gecersiz.
            hr=bool(ik_acik and admin and not page and roles and 'portal-admin' not in roles and ik_erisim.ROL_IK in roles and request.url_rule and ik_erisim.izinli(request.method,request.url_rule.rule,prefix))
            izin=None
            if admin and not page and roles and 'portal-access' in roles and 'portal-admin' not in roles and ik_erisim.ROL_IK in roles and request.url_rule and (k:=sor(s)):  # etkinken bu rol, kisinin en az bir IK ekrani oldugunu gosterir (security.roles)
                kural=request.url_rule.rule[len(prefix):]; izin=k.uc(request.method,kural,(request.view_args or {}).get('kind')) if ik_acik else None; hr=bool(izin and not izin.red)
            claims=verified_claims() if admin and roles and ('portal-admin' in roles or hr) else None
        except Exception: abort(503)
        if roles is None: abort(401)
        if page and (('portal-access' not in roles) or (admin and not admin_allowed(roles,claims,expected_acr,s,**admin_window()))):
            # A-21: yonetici SAYFA istegi: Turkce 'erisim yok' sayfasi veya MFA yeniden dogrulama yonlendirmesi (API'de degil).
            gate=app.extensions.get('aidexa_admin_gate_v1')
            response=gate(roles,claims,expected_acr,s,request.path) if gate else None
            if response is not None: abort(response)
        if 'portal-access' not in roles: abort(403)
        if izin and izin.red: raise Forbidden(izin.red)
        if admin and not admin_allowed(roles,claims,expected_acr,s,**admin_window(),role=ik_erisim.ROL_IK if hr else 'portal-admin'): abort(403)
        g.aidexa_ik_rolu=hr
        if hr and request.method!='GET' and str((request.view_args or {}).get('sub','')).casefold()==s.casefold(): raise Forbidden(ik_erisim.KENDI_KAYDI)
        if izin: kapsam_denetle(izin,kural,s);g.aidexa_sinir=izin.sinir;g.aidexa_suz=izin.suz
        if admin: admin_touch()  # yalniz yetki gectikten sonra: kayan pencere uzar
        return (subject(s),set(roles)) if with_roles else subject(s)
    def body(limit=32768):
        if request.headers.get('Origin')!=public_origin or request.headers.get('Sec-Fetch-Site') not in (None,'same-origin'): abort(403)
        a=session.get('csrf'); b=request.headers.get('X-CSRF-Token')
        if not isinstance(a,str) or not isinstance(b,str) or not 16<=len(a)<=256 or not 16<=len(b)<=256 or not a.isascii() or not b.isascii() or not hmac.compare_digest(a,b): abort(403)
        if not request.is_json or request.content_length is None or request.content_length>limit: abort(400)
        d=request.get_json();
        if not isinstance(d,dict): raise Invalid('JSON nesnesi gerekli')
        return d
    def wrap(fn):
        from functools import wraps
        @wraps(fn)
        def call(**kwargs):
            vekaleten.set(None)
            try:
                r=fn(**kwargs)
                if vekaleten.get(): store.vekaleten_tamamla(session.get('sub'))
                if getattr(g,'aidexa_suz',None) and isinstance(r,dict): r=g.aidexa_suz(r,g.aidexa_sinir)
                return r if isinstance(r,app.response_class) else jsonify(jsonable(r))
            except Invalid as e: return jsonify(error=str(e),**({'code':e.code} if hasattr(e,'code') else {})),400
            except Conflict as e: return jsonify(error=str(e)),409
            except Missing as e: return jsonify(error=str(e)),404
            except Forbidden as e: return jsonify(error=str(e)),403
            except Kapali as e: return jsonify(error=str(e),**({'code':e.code} if hasattr(e,'code') else {})),503
            except psycopg.errors.UniqueViolation: return jsonify(error='Bu kayıt zaten mevcut'),409
            except psycopg.Error: return jsonify(error='Veri servisi işlemi tamamlanamadı'),503
            except ThemeRulesUnavailable: return jsonify(error='Tema kuralları yüklenemedi'),503
            finally: vekaleten.set(None)
        return call
    @app.after_request
    def headers(r):
        if request.path.startswith(prefix+'/') and not request.path.startswith(prefix+'/brand/'):  # herkese acik logo kendi onbellek basligini tasir
            r.headers['Cache-Control']='no-store, private';r.headers['Pragma']='no-cache';r.headers['X-Content-Type-Options']='nosniff';r.headers['Cross-Origin-Resource-Policy']='same-origin'
        return r
    def me():
        from .celebrations import celebrations
        a,roller=actor(with_roles=True)
        snapshot=store.snapshot(a)
        if 'portal-admin' in roller:  # A-272: anahtar yedeği bildirimi ve hatırlatmaları; Çalışma Sayfam › Bildirimler
            with store.tx() as c: snapshot['adminNotices']=anahtar_yedek.bildirimler(c,a)
        snapshot['page']=page_settings.mine(a) if snapshot.get('status')=='linked' else None
        snapshot['celebrations']=celebrations(snapshot.get('profile'),snapshot.get('family',[]),snapshot.get('prefs',{}),texts=(snapshot['page'] or {}).get('texts'))
        snapshot['familyRequests']=family_requests.mine(a) if (snapshot.get('profile') or {}).get('type')=='staff' else []
        snapshot['contactRequest']=contact_requests.mine(a) if (snapshot.get('profile') or {}).get('type')=='staff' else None
        snapshot['social']=social.snapshot(a)
        snapshot['content']=content.snapshot() if snapshot.get('status')=='linked' else None
        snapshot['calendar']=cal.snapshot(sub=a) if snapshot.get('status')=='linked' else None
        from .calendar_reminders import reminders
        if snapshot['calendar'] is not None:
            snapshot['calendar']['reminders']=reminders(snapshot['calendar'],snapshot.get('prefs',{})) if snapshot.get('profile',{}).get('type')=='staff' else []
        if snapshot.get('status')=='linked' and (snapshot.get('profile') or {}).get('type')=='staff':
            snapshot['calendarInbox'],snapshot['calendarUnread']=inbox.sync(a,lambda: reminders(cal.snapshot(sub=a),snapshot.get('prefs',{})),with_count=True)
        prefs=snapshot.get('prefs',{})
        detected=city.unit_city(a) if prefs.get('cityMode')=='auto' else None
        snapshot['city']=city.snapshot(prefs,detected) if snapshot.get('status')=='linked' else None
        snapshot['development']=development.snapshot(a) if snapshot.get('status')=='linked' else None
        snapshot['support']=support.snapshot(a) if snapshot.get('status')=='linked' else None
        snapshot['feedback']=feedback.snapshot(a) if snapshot.get('status')=='linked' else None
        return snapshot
    family_requests=FamilyRequests(store);contact_requests=ContactRequests(store)
    # EXA-101: personelin aile degisikligi IK onayina gider; kayit onaydan sonra degisir.
    def family_put(ident): return family_requests.propose(actor(),ident,body())
    def family_delete(ident): return family_requests.propose_delete(actor(),ident,body())
    def family_withdraw(ident): return family_requests.withdraw(actor(),ident,body())
    def contact_put(): return contact_requests.propose(actor(),body())
    def contact_withdraw(ident): return contact_requests.withdraw(actor(),ident,body())
    # EXA-104: belge talebi; personel ister, IK karsilar.
    documents=DocumentRequests(store)
    # EXA-109: Gorevler; her islem oturum sahibinin kendi gorevi veya verdigi gorev icindir.
    from .tasks import Tasks
    tasks=tasks_yaz=Tasks(store)
    def task_list(): return tasks.listing(actor())
    def task_people(): return tasks.people(actor())
    def task_create(ident): return tasks_yaz.create(actor(),ident,body())
    def task_act(ident): return tasks_yaz.act(actor(),ident,body())
    def document_mine(): return documents.mine(actor())
    def document_create(ident): return documents.create(actor(),ident,body())
    def document_cancel(ident): return documents.cancel(actor(),ident,body())
    def document_queue(): actor(True);return documents.queue()
    def document_decide(ident): a=actor(True);return documents.decide(a,ident,body(),own=not g.aidexa_ik_rolu)
    def admin_family_requests(): actor(True);return family_requests.pending()
    def admin_contact_requests(): actor(True);return contact_requests.pending()
    def admin_contact_decide(ident): a=actor(True);return contact_requests.decide(a,ident,body(),own=not g.aidexa_ik_rolu)
    def admin_family_decide(ident): a=actor(True);return family_requests.decide(a,ident,body(),own=not g.aidexa_ik_rolu)
    def admin_family_put(sub,ident): a=actor(True); return store.put_family_hr(a,subject(sub),ident,body())
    def admin_family_list(sub): actor(True);return store.family_hr_list(subject(sub))
    def vehicle_notice_get(): actor(True);return store.vehicle_notice_settings()
    def vehicle_notice_put(): return store.put_vehicle_notice_settings(actor(True),body())
    def settings(): return store.put_prefs(actor(),body())
    def people(): actor(True);personel_ek.vadesi_gelen();return {'items':store.list_people()}
    def person_put(sub):
        a=actor(True); sub=subject(sub); d=body()
        try: exists=verified_subject_exists(sub)
        except Exception: abort(503)
        if exists is not True: abort(404)
        return store.put_person(a,sub,d,require_registry_no=True)
    def directory_users():
        # A-23: yonetilen Keycloak grubu uyeleri; yalniz id/username/ad/soyad. E-posta ve diger alanlar sunucuda elenir.
        actor(True)
        if verified_directory_users is None: return jsonify(error='Yönetim dizini bağlı değil'),503
        try:
            listed=verified_directory_users()
            linked={p['subject'] for p in store.list_people()}
        except Exception: return jsonify(error='Yönetim dizinine şu anda ulaşılamıyor'),502
        out=[]
        for u in listed if isinstance(listed,list) else []:
            if not isinstance(u,dict) or not isinstance(u.get('id'),str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',u['id']): continue
            name=lambda k:u.get(k) if isinstance(u.get(k),str) else ''
            out.append({'id':u['id'],'username':name('username'),'firstName':name('firstName'),'lastName':name('lastName'),'linked':u['id'] in linked})
        return jsonify(items=out)
    def registry_suggest():
        actor(True); return store.suggest_registry_no(request.args.get('unit_id',''))
    def units(): actor(True);return {'items':store.list_units()}
    def unit_put(ident): return store.put_unit(actor(True),ident,body())
    def unit_types(): actor(True);return {'items':store.list_unit_types()}
    def unit_type_put(ident): return store.put_unit_type(actor(True),ident,body())
    def unit_type_delete(ident): return store.delete_unit_type(actor(True),ident,body())
    def leave_put(sub): return store.put_leave(actor(True),subject(sub),body())
    def titles_list(): actor(True);return titles.catalog(include_inactive=request.args.get('all')=='1')
    def titles_add(): return titles.add(actor(True),body())
    def titles_put(ident): return titles.update(actor(True),ident,body())
    def titles_merge(ident): return titles.merge(actor(True),ident,body())
    def titles_delete(ident): return titles.delete(actor(True),ident,body())
    def context():
        a=actor(); return {'subject':a,'csrf':session.get('csrf')}
    def admin_context():
        a=actor(True); k=sor(a) if g.aidexa_ik_rolu else None
        return {'subject':a,'csrf':session.get('csrf'),**({'yetki':{'ekranlar':{e:k.duzey('ik/'+e) for e in sorted(k.ik_ekranlari())},'salt':k.yalniz_salt()}} if k else {})}
    def my_requests(): return {'items':leave.list(actor())}
    def request_create(ident): return leave.create(actor(),ident,body())
    def request_cancel(ident):
        a=actor();return leave.decide(a,a,ident,body(),owner=True)
    def leave_types(): actor();return leave.types()
    def leave_deputies(): return leave.deputies(actor(),request.args.get('start'),request.args.get('end'))
    def leave_approvals(): return leave.approvals(actor())
    def leave_approval_decide(ident): return leave.manager_decide(actor(),ident,body())
    def admin_leave(sub): actor(True);return store.read_leave(subject(sub))
    def admin_requests(): actor(True);return {'items':leave.list()}
    def leave_overview(): actor(True);return leave_admin.overview()
    def request_decide(sub,ident): return leave.decide(actor(True),subject(sub),ident,body())
    routes=[('GET','/me/tasks',task_list),('GET','/me/task-people',task_people),('PUT','/me/tasks/<ident>',task_create),('PATCH','/me/tasks/<ident>',task_act),('GET','/me/document-requests',document_mine),('PUT','/me/document-requests/<ident>',document_create),('PATCH','/me/document-requests/<ident>',document_cancel),('GET','/admin/document-requests',document_queue),('PATCH','/admin/document-requests/<ident>',document_decide),('GET','/admin/registry-no/suggest',registry_suggest),('GET','/admin/leave/<sub>',admin_leave),('GET','/context',context),('GET','/admin/context',admin_context),('GET','/me/leave-requests',my_requests),('GET','/me/leave-types',leave_types),('GET','/me/leave-deputies',leave_deputies),('GET','/me/leave-approvals',leave_approvals),('PATCH','/me/leave-approvals/<ident>',leave_approval_decide),('PUT','/me/leave-requests/<ident>',request_create),('PATCH','/me/leave-requests/<ident>',request_cancel),('GET','/admin/leave-requests',admin_requests),('GET','/admin/leave-overview',leave_overview),('PATCH','/admin/leave-requests/<sub>/<ident>',request_decide),('GET','/me',me),('PUT','/me/family/<ident>',family_put),('DELETE','/me/family/<ident>',family_delete),('DELETE','/me/family-requests/<ident>',family_withdraw),('PUT','/me/contact-request',contact_put),('DELETE','/me/contact-request/<ident>',contact_withdraw),('GET','/admin/contact-requests',admin_contact_requests),('PATCH','/admin/contact-requests/<ident>',admin_contact_decide),('GET','/admin/family-requests',admin_family_requests),('PATCH','/admin/family-requests/<ident>',admin_family_decide),('PATCH','/me/settings',settings),('GET','/admin/people',people),('PUT','/admin/people/<sub>',person_put),('GET','/admin/people/<sub>/family',admin_family_list),('PUT','/admin/people/<sub>/family/<ident>',admin_family_put),('GET','/admin/vehicle-notice',vehicle_notice_get),('PUT','/admin/vehicle-notice',vehicle_notice_put),('GET','/admin/units',units),('PUT','/admin/units/<ident>',unit_put),('GET','/admin/unit-types',unit_types),('PUT','/admin/unit-types/<ident>',unit_type_put),('DELETE','/admin/unit-types/<ident>',unit_type_delete),('GET','/admin/titles',titles_list),('POST','/admin/titles',titles_add),('PUT','/admin/titles/<ident>',titles_put),('POST','/admin/titles/<ident>/merge',titles_merge),('DELETE','/admin/titles/<ident>',titles_delete),('PUT','/admin/leave/<sub>',leave_put)]
    from .gorevler import aidexa as gorevler  # EXA-109: yeni Görevler; ekran hazır olana kadar kapalı
    if gorevler.acik():
        tasks_yaz=gorevler.EskiUclar(gorevler.hizmet(store,catalog,hassas))  # eski görev uçları da yeni kurallardan geçer
        routes+=gorevler.uclar(store,catalog,actor,body,request,hassas,app.response_class)
    from .beden_olcu import aidexa as beden_olcu  # EXA-118: Beden Ölçü Talep Yönetimi; canlıya alma onayına kadar kapalı
    if beden_olcu.acik(): beden_olcu.bagla(app,prefix,store,hassas,actor,body,wrap,public_origin)
    # GRV-K25–K28: ana sayfadaki gruplu bildirimler ve "Görevlere ekle"
    from .bildirim_merkezi import Merkez
    from .calendar_reminders import reminders as hatirlatmalar
    from .arsiv import aidexa as arsiv  # EXA-151: Arşiv Yönetimi; AIDEXA_ARSIV_ACIK=1 ile açılır
    from .dokumantasyon import aidexa as dokumantasyon  # EXA-16: Dokümantasyon Yönetimi; AIDEXA_DOKUMANTASYON_ACIK=1 olana kadar kapalı
    from .filo import aidexa as filo  # EXA-144: Araç ve Filo; AIDEXA_FILO_ACIK=1 olana kadar kapalı
    from .belge_kocan import aidexa as belge_kocan  # EXA-114: Belge Koçan Yönetimi; AIDEXA_BELGE_KOCAN_VERI_ACIK=1 olana kadar kapalı (K-98)
    dokuman_acik=dokumantasyon.acik()
    merkez=Merkez(store,cal,inbox,hatirlatmalar,social,anahtar_yedek,gorevler.hizmet(store,catalog,hassas) if gorevler.acik() else None,ekler=tuple(m.Bildirimler(store) for m in (arsiv,filo,dokumantasyon,belge_kocan) if m.acik()),ik=ik_acik)
    def bildirim_kim(): a,roller=actor(with_roles=True);return a,'portal-admin' in roller
    def bildirim_liste(): return merkez.liste(*bildirim_kim())
    def bildirim_okundu(): return merkez.okundu(*bildirim_kim(),body())
    def bildirim_goreve(): return merkez.goreve_ekle(*bildirim_kim(),body())
    def bildirim_ayar(): return merkez.ayar_yaz(*bildirim_kim(),body())
    def bildirim_ertele(): return merkez.ertele(*bildirim_kim(),body())
    routes+=[('PUT','/me/bildirimler/ayar',bildirim_ayar),('POST','/me/bildirimler/ertele',bildirim_ertele),('GET','/me/bildirimler',bildirim_liste),('PUT','/me/bildirimler',bildirim_okundu),('POST','/me/bildirimler/gorev',bildirim_goreve)]
    for method,path,fn in routes: app.add_url_rule(prefix+path,'people_v1_'+fn.__name__,wrap(fn),methods=[method])
    # EXA-121 Izin Takvimi (leave_admin.py): IK adina giris, vekil degistirme, tur ve kural tanimlari.
    def leave_enter(sub,ident): return leave_admin.enter(actor(True),subject(sub),ident,body())
    def leave_deputy_put(sub,ident): a=actor(True);return leave_admin.deputy(a,subject(sub),ident,body(),own=not g.aidexa_ik_rolu)
    def leave_type_put(code): return leave_admin.put_type(actor(True),code,body())
    def leave_type_active(code): return leave_admin.set_active(actor(True),code,body())
    def leave_type_delete(code): return leave_admin.delete_type(actor(True),code,body())
    def leave_type_order(): return leave_admin.order(actor(True),body())
    def leave_setting_put(key): return leave_admin.put_setting(actor(True),key,body())
    for method,path,fn in [('PUT','/admin/leave-requests/<sub>/<ident>',leave_enter),('PATCH','/admin/leave-requests/<sub>/<ident>/deputy',leave_deputy_put),('PUT','/admin/leave-types/<code>',leave_type_put),
                           ('PATCH','/admin/leave-types/<code>',leave_type_active),('DELETE','/admin/leave-types/<code>',leave_type_delete),('PATCH','/admin/leave-type-order',leave_type_order),('PUT','/admin/leave-settings/<key>',leave_setting_put)]:
        app.add_url_rule(prefix+path,'people_v1_'+fn.__name__,wrap(fn),methods=[method])
    # EXA-121: lokasyon, birim sirasi/silme, norm kadro, gecmis yapi, semada gizlenenler (organizasyon.py)
    from .organizasyon import yollar as organizasyon_yollari
    organizasyon_yollari(app,prefix,store,actor,body,wrap)
    # EXA-97 Paket 1: Personel prototipi ekranlari. Tum uclar portal-admin (EXA-121: IK yoneticisi, ik_erisim.py) + taze MFA; yazmalar Origin + CSRF.
    def hr_people(): actor(True);return personnel.directory()
    def hr_summary(): actor(True);return personnel.summary(getattr(g,'aidexa_sinir',None))
    def hr_card(sub): actor(True);personel_ek.vadesi_gelen();return personnel.card(subject(sub))
    def hr_detail(sub): return personnel.put_detail(actor(True),subject(sub),body())
    def hr_photo_put(sub):
        a=actor(True)
        request.max_content_length=PHOTO_ENCODED+4096  # portal genel siniri 16 KB; yalniz bu ucta fotograf boyutuna acilir
        return personnel.put_photo(a,subject(sub),body(limit=PHOTO_ENCODED+4096))
    def hr_move(sub,ident): return personnel.move(actor(True),subject(sub),ident,body())
    def hr_experience_put(sub,ident): return personnel.put_experience(actor(True),subject(sub),ident,body())
    def hr_experience_delete(sub,ident): return personnel.delete_experience(actor(True),subject(sub),ident,body())
    def my_team(): return personnel.my_team(actor())
    # EXA-112: kurum araci yetkisi; IK girer, personel yalniz kendi durumunu gorur.
    def my_vehicle(): return vehicle.mine(actor())
    def hr_vehicle(sub): actor(True);return vehicle.card(subject(sub))
    def hr_vehicle_put(sub): return vehicle.put(actor(True),subject(sub),body())
    def hr_manager(sub): return personnel.put_manager(actor(True),subject(sub),body())
    # EXA-121 2. asama: IK tanimlari ve izin disi vekalet; vekalet yetki devretmez.
    def hr_definitions(): return dict(ik_ayar.gorunur(definitions.listing(),actor(True)),notices=bildirim_metni.liste(),**ik_ayar.okundu(store,actor(True)))
    def hr_definition_log(kind): actor(True);return ik_ayar.gecmis(store,kind)
    def hr_definition_seen(): return ik_ayar.okundu(store,actor(True),body())
    for method,path,fn in (('GET','/<kind>/log',hr_definition_log),('PUT','/seen',hr_definition_seen)): app.add_url_rule(prefix+'/admin/hr/definitions'+path,'people_v1_'+fn.__name__,wrap(fn),methods=[method])
    def hr_definition_put(kind,ident): return definitions.put(actor(True),kind,ident,body())
    def hr_definition_delete(kind,ident): return definitions.delete(actor(True),kind,ident,body())
    def hr_audit(): actor(True);return denetim.liste(store,*(request.args.get(k,'') for k in ('module','from','to','before','q')))
    app.add_url_rule(prefix+'/admin/hr/audit','people_v1_hr_audit',wrap(hr_audit),methods=['GET'])
    def hr_reports(): return ik_rapor.ozet(actor(True))
    def hr_report_data(source): return ik_rapor.veri(actor(True),source,request.args.get('from'),request.args.get('to'))
    def hr_report_run(ident): return ik_rapor.calisti(actor(True),ident,body())
    for method,path,fn in (('GET','',hr_reports),('GET','/data/<source>',hr_report_data),('PUT','/runs/<ident>',hr_report_run)): app.add_url_rule(prefix+'/admin/hr/reports'+path,'people_v1_'+fn.__name__,wrap(fn),methods=[method])
    def hr_delegations(): actor(True);return delegations.listing()
    def hr_delegation_put(ident): a=actor(True);return delegations.create(a,ident,body(),own=not g.aidexa_ik_rolu)
    def hr_delegation_cancel(ident): a=actor(True);return delegations.cancel(a,ident,body(),own=not g.aidexa_ik_rolu)
    def duty_list(): actor(True);return duties.listing()
    def duty_put(code): return duties.put(actor(True),code,body())
    def duty_assign(ident): return duties.assign(actor(True),ident,body())
    def duty_end(ident): return duties.end(actor(True),ident,body())
    def hr_record_routes(area):
        def oku(): actor(True);return hr_records.listing(area)
        def yaz():
            a=actor(True)
            request.max_content_length=262144  # portal genel siniri 16 KB; toplu kayit (form, tutanak) yalniz bu ucta buyur
            return (personel_ek.kart_yaz(a,body(262144),g.aidexa_ik_rolu) if area=='kart' else hr_records.save(a,area,body(262144),ik=g.aidexa_ik_rolu,sinir=getattr(g,'aidexa_sinir',None)))
        for method,fn in (('GET',oku),('PUT',yaz)): app.add_url_rule(prefix+'/admin/hr/records/'+area,'people_v1_hr_records_'+area+'_'+method.lower(),wrap(fn),methods=[method])
    for area in ALANLAR:
        if area!='dokuman': hr_record_routes(area)
    # EXA-121 personel kayitlari (personel_ek.py): hareket talebi ve ileri tarihli hareket, son degisiklikler, disiplin, aday ozgecmisi, aile kaydi silme.
    def pek_hareketler(sub): actor(True);return personel_ek.hareketler(subject(sub))
    def pek_hareket_ac(sub,ident): return personel_ek.hareket_ac(actor(True),subject(sub),ident,body())
    def pek_hareket_karar(sub,ident): return personel_ek.hareket_karar(actor(True),subject(sub),ident,body())
    def pek_degisiklik(): actor(True);return personel_ek.degisiklikler(getattr(g,'aidexa_sinir',None))
    def pek_aile_sil(sub,ident): return personel_ek.aile_sil(actor(True),subject(sub),ident,body())
    def pek_disiplin(sub): return personel_ek.disiplin_listesi(actor(True),subject(sub))
    def pek_disiplin_ac(sub,ident): return personel_ek.disiplin_ac(actor(True),subject(sub),ident)
    def pek_disiplin_ekle(sub,ident):
        a=actor(True); request.max_content_length=BELGE_GOVDE+65536
        return personel_ek.disiplin_ekle(a,subject(sub),ident,body(BELGE_GOVDE+65536))
    def pek_dosya(ad,bicim,veri):
        r=app.response_class(veri,mimetype=bicim); indirme_adi(r,ad)
        r.headers['Content-Security-Policy']="default-src 'none'; sandbox"; return r
    def pek_disiplin_eki(sub,ident): return pek_dosya(*personel_ek.disiplin_eki(actor(True),subject(sub),ident))
    def pek_cv(ident): return pek_dosya(*personel_ek.cv(actor(True),ident))
    def pek_cv_yaz(ident):
        a=actor(True); request.max_content_length=BELGE_GOVDE+65536
        return personel_ek.cv_yaz(a,ident,body(BELGE_GOVDE+65536))
    for method,path,fn in [('GET','/admin/hr/people/<sub>/movement-requests',pek_hareketler),('PUT','/admin/hr/people/<sub>/movement-requests/<ident>',pek_hareket_ac),('PATCH','/admin/hr/people/<sub>/movement-requests/<ident>',pek_hareket_karar),
                           ('GET','/admin/hr/changes',pek_degisiklik),('DELETE','/admin/people/<sub>/family/<ident>',pek_aile_sil),
                           ('GET','/admin/hr/people/<sub>/discipline',pek_disiplin),('GET','/admin/hr/people/<sub>/discipline/<ident>',pek_disiplin_ac),('PUT','/admin/hr/people/<sub>/discipline/<ident>',pek_disiplin_ekle),('GET','/admin/hr/people/<sub>/discipline/<ident>/file',pek_disiplin_eki),
                           ('GET','/admin/recruitment/candidates/<ident>/cv',pek_cv),('PUT','/admin/recruitment/candidates/<ident>/cv',pek_cv_yaz)]:
        app.add_url_rule(prefix+path,'people_v1_'+fn.__name__,wrap(fn),methods=[method])
    # EXA-121 Dokuman Yonetimi (dokuman.py): tanimlar kayit defterinde, dosyalar sifreli; dosya icin etkin Gorev Yetkisi de aranir.
    def dokuman_liste(): return dokumanlar.listele(actor(True))
    def dokuman_yapi():
        a=actor(True);request.max_content_length=262144
        return dokumanlar.yapi(a,body(262144),ik=g.aidexa_ik_rolu)
    def dokuman_govde():
        request.max_content_length=BELGE_GOVDE+65536
        return body(BELGE_GOVDE+65536)
    def dokuman_yukle(ident): a=actor(True);return dokumanlar.yukle(a,ident,dokuman_govde())
    def dokuman_talimat(ident): a=actor(True);return dokumanlar.talimat(a,ident,dokuman_govde())
    def dokuman_personel(ident): a=actor(True);return dokumanlar.personel(a,ident,dokuman_govde())
    def dokuman_personel_degis(ident): a=actor(True);return dokumanlar.personel_degis(a,ident,body())
    def dokuman_dosya(ident):
        ad,bicim,veri=dokumanlar.dosya(actor(True),ident,request.args.get('islem'))
        r=app.response_class(veri,mimetype=bicim); indirme_adi(r,ad)
        r.headers['Content-Security-Policy']="default-src 'none'; sandbox"; return r
    for method,path,fn in [('GET','/admin/hr/records/dokuman',dokuman_liste),('PUT','/admin/hr/records/dokuman',dokuman_yapi),('PUT','/admin/hr/documents/folder/<ident>',dokuman_yukle),('PUT','/admin/hr/documents/instruction/<ident>',dokuman_talimat),
                           ('PUT','/admin/hr/documents/personal/<ident>',dokuman_personel),('PATCH','/admin/hr/documents/personal/<ident>',dokuman_personel_degis),('GET','/admin/hr/documents/<ident>',dokuman_dosya)]:
        app.add_url_rule(prefix+path,'people_v1_'+fn.__name__,wrap(fn),methods=[method])
    from . import ik_uclar
    ik_uclar.kaydet(app,prefix,wrap,actor,body,store,hassas,dokumanlar,definitions)
    # EXA-121: ISG ekraninin egitim gecerliligi; kayit ortak egitim kaydidir (development ile ayni tablo ve kurallar).
    def hr_learning(): actor(True);return isg_egitim.listing()
    def hr_learning_put(sub,ident): return isg_egitim.put(actor(True),subject(sub),ident,body())
    for method,path,fn in [('GET','/admin/hr/learning',hr_learning),('PUT','/admin/hr/people/<sub>/learning/<ident>',hr_learning_put)]: app.add_url_rule(prefix+path,'people_v1_'+fn.__name__,wrap(fn),methods=[method])
    for method,path,fn in [('GET','/admin/hr/people',hr_people),('GET','/admin/hr/summary',hr_summary),('GET','/admin/hr/people/<sub>',hr_card),('PUT','/admin/hr/people/<sub>/detail',hr_detail),
                           ('PUT','/admin/hr/people/<sub>/photo',hr_photo_put),('PUT','/admin/hr/people/<sub>/movements/<ident>',hr_move),('PUT','/admin/hr/people/<sub>/experience/<ident>',hr_experience_put),
                           ('GET','/me/team',my_team),('GET','/me/vehicle',my_vehicle),('GET','/admin/hr/people/<sub>/vehicle',hr_vehicle),('PUT','/admin/hr/people/<sub>/vehicle',hr_vehicle_put),('DELETE','/admin/hr/people/<sub>/experience/<ident>',hr_experience_delete),('PUT','/admin/hr/people/<sub>/manager',hr_manager),('GET','/admin/duties',duty_list),
                           ('PUT','/admin/duties/<code>',duty_put),('PUT','/admin/duty-assignments/<ident>',duty_assign),('PATCH','/admin/duty-assignments/<ident>',duty_end),
                           ('GET','/admin/hr/definitions',hr_definitions),('PUT','/admin/hr/definitions/<kind>/<ident>',hr_definition_put),('DELETE','/admin/hr/definitions/<kind>/<ident>',hr_definition_delete),
                           ('GET','/admin/hr/delegations',hr_delegations),('PUT','/admin/hr/delegations/<ident>',hr_delegation_put),('PATCH','/admin/hr/delegations/<ident>',hr_delegation_cancel)]:
        app.add_url_rule(prefix+path,'people_v1_'+fn.__name__,wrap(fn),methods=[method])
    # A-263: yetki duzeni kayitlari (yetki.py). Yalniz portal yoneticisi; IK yoneticisi rolu bu uclari acamaz.
    def yetki_liste(): actor(True);return yetki.listing()
    def yetki_kisi(sub): actor(True);return yetki.kisi(subject(sub))
    def yetki_rol(code): return yetki.rol(actor(True),code,body())
    def yetki_unvanlar(): a=actor(True);request.max_content_length=131072;return yetki.unvanlar(a,body(131072))
    def yetki_karsilastir(): actor(True);return yetki.karsilastir()
    def yetki_durum(): return yetki.durum(actor(True),body())
    def yetki_vekaletler(): actor(True);return yetki.vekaletler()
    def yetki_vekalet(source,ident): actor(True);return yetki.vekalet(source,ident)
    def yetki_vekalet_ver(source,ident): a=actor(True);request.max_content_length=131072;return yetki.vekalet_ver(a,source,ident,body(131072))
    def yetki_oneri(): return yetki.oneri_uygula(actor(True),body())
    for method,path,fn in [('GET','/admin/yetki',yetki_liste),('GET','/admin/yetki/kisi/<sub>',yetki_kisi),('PUT','/admin/yetki/rol/<code>',yetki_rol),('PUT','/admin/yetki/unvanlar',yetki_unvanlar),('PUT','/admin/yetki/oneri',yetki_oneri),('GET','/admin/yetki/karsilastir',yetki_karsilastir),('PUT','/admin/yetki/durum',yetki_durum),
                           ('GET','/admin/yetki/vekalet',yetki_vekaletler),('GET','/admin/yetki/vekalet/<source>/<ident>',yetki_vekalet),('PUT','/admin/yetki/vekalet/<source>/<ident>',yetki_vekalet_ver)]:
        app.add_url_rule(prefix+path,'people_v1_'+fn.__name__,wrap(fn),methods=[method])
    # EXA-121 hassas veri (hassas.py): rol ve taze MFA burada, etkin Gorev Yetkisi ve goruntuleme kaydi Hassas icinde denetlenir.
    def hassas_yeni(): return hassas.yeni(actor(True))
    def hassas_ozet(sub): return hassas.ozet(actor(True),subject(sub))
    def hassas_goster(sub,alan):
        r=hassas.goster(actor(True),subject(sub),alan)
        if alan=='ucret_brut':  # Personel Listesi > Ucret: kesin hesap mali musavirdedir
            from .para import tahmini_net
            r['net']='%.2f'%(tahmini_net(round(float(r['deger'])*100))/100)
        return r
    def hassas_yaz(sub,alan): a=actor(True);return hassas.yaz(a,subject(sub),alan,body())
    def hassas_belge_ekle(sub,ident):
        a=actor(True); request.max_content_length=BELGE_GOVDE  # portal genel siniri 16 KB; yalniz bu ucta acilir
        return hassas.belge_ekle(a,subject(sub),ident,body(limit=BELGE_GOVDE))
    def hassas_belge_indir(sub,ident):
        ad,bicim,veri=hassas.belge_indir(actor(True),subject(sub),ident)
        r=app.response_class(veri,mimetype=bicim); indirme_adi(r,ad)
        r.headers['Content-Security-Policy']="default-src 'none'; sandbox"; return r
    def hassas_belge_sil(sub,ident): a=actor(True);body();return hassas.belge_sil(a,subject(sub),ident)
    def hassas_goruntulemeler(): actor(True);return hassas.goruntulemeler(request.args.get('subject'),request.args.get('once'))
    kok='/admin/hr/people/<sub>/hassas'
    for method,path,fn in [('GET','/admin/hr/hassas/yeni',hassas_yeni),('GET',kok,hassas_ozet),('GET',kok+'/<alan>',hassas_goster),('PUT',kok+'/<alan>',hassas_yaz),('PUT',kok+'/belge/<ident>',hassas_belge_ekle),
                           ('GET',kok+'/belge/<ident>',hassas_belge_indir),('DELETE',kok+'/belge/<ident>',hassas_belge_sil),('GET','/admin/hassas/goruntulemeler',hassas_goruntulemeler)]:
        app.add_url_rule(prefix+path,'people_v1_'+fn.__name__,wrap(fn),methods=[method])
    # A-272: Admin › Şifreli bilgiler. Yalnız portal-admin. Yedek almak ayrıca son birkaç dakikada girilmiş tek kullanımlık şifre ister (kayan pencere sayılmaz).
    def taze_kod():
        try: t=(verified_claims() or {}).get('auth_time')
        except Exception: abort(503)
        return type(t) in (int,float) and 0<=time.time()-t<=YEDEK_TAZE
    def sifreli_liste(): return {**anahtar_yedek.listele(actor(True)),'taze':taze_kod()}
    def sifreli_yedek():
        a=actor(True);d=body()
        if not taze_kod():
            r=jsonify(error='Tek kullanımlık şifrenizi yeniden girmeniz gerekiyor',code='yeniden_dogrula');r.status_code=403;return r
        ad,veri=anahtar_yedek.yedekle(a,d)
        r=app.response_class(veri,mimetype='application/octet-stream');indirme_adi(r,ad)
        r.headers['Content-Security-Policy']="default-src 'none'; sandbox";return r
    def sifreli_denetle(): a=actor(True);request.max_content_length=YEDEK_GOVDE;return anahtar_yedek.denetle(a,body(limit=YEDEK_GOVDE))
    def sifreli_kisi(ident): return anahtar_yedek.kisi_ekle(actor(True),ident,body())
    for method,path,fn in [('GET','/admin/sifreli',sifreli_liste),('POST','/admin/sifreli/yedek',sifreli_yedek),('POST','/admin/sifreli/denetle',sifreli_denetle),('PUT','/admin/sifreli/kisi/<ident>',sifreli_kisi)]:
        app.add_url_rule(prefix+path,'people_v1_'+fn.__name__,wrap(fn),methods=[method])
    # EXA-121: İşe Alım, İşe Başlatma ve Oryantasyon Takibi.
    from .recruitment import Recruitment
    from .onboarding import BODY_LIMIT, Onboarding
    recruitment,onboarding=Recruitment(store),Onboarding(store)
    def recruit_list(): actor(True);return recruitment.snapshot()
    def recruit_def_put(ident): return recruitment.put_definition(actor(True),ident,body())
    def recruit_def_act(ident): return recruitment.act_definition(actor(True),ident,body())
    def recruit_def_delete(ident): return recruitment.delete_definition(actor(True),ident,body())
    def recruit_pos_put(ident): return recruitment.put_position(actor(True),ident,body())
    def recruit_pos_act(ident): a=actor(True);return recruitment.act_position(a,ident,body(),own=not g.aidexa_ik_rolu)
    def recruit_pos_delete(ident): return recruitment.delete_position(actor(True),ident,body())
    def recruit_cand_put(ident): return recruitment.put_candidate(actor(True),ident,body())
    def recruit_cand_act(ident): return recruitment.act_candidate(actor(True),ident,body())
    def recruit_cand_delete(ident): return recruitment.delete_candidate(actor(True),ident,body())
    def onboard_list(): actor(True);return onboarding.listing()
    def onboard_put(sub):
        a=actor(True)
        request.max_content_length=BODY_LIMIT  # yalniz bu ucta: planin tamami tek istekte gelir
        return onboarding.put(a,subject(sub),body(limit=BODY_LIMIT))
    def onboard_delete(sub): return onboarding.delete(actor(True),subject(sub),body())
    for method,path,fn in [('GET','/admin/recruitment',recruit_list),('GET','/admin/onboarding',onboard_list),('PUT','/admin/onboarding/<sub>',onboard_put),('DELETE','/admin/onboarding/<sub>',onboard_delete),
                           *[(m,'/admin/recruitment/'+k+'/<ident>',f) for k,m,f in (('definitions','PUT',recruit_def_put),('definitions','PATCH',recruit_def_act),('definitions','DELETE',recruit_def_delete),
                             ('positions','PUT',recruit_pos_put),('positions','PATCH',recruit_pos_act),('positions','DELETE',recruit_pos_delete),('candidates','PUT',recruit_cand_put),('candidates','PATCH',recruit_cand_act),('candidates','DELETE',recruit_cand_delete))]]:
        app.add_url_rule(prefix+path,'people_v1_'+fn.__name__,wrap(fn),methods=[method])
    # EXA-121: Giriş-Çıkış.
    from .attendance import Attendance
    from .giris_cikis_belge import GirisCikisBelge
    attendance=Attendance(store);attend_belge=GirisCikisBelge(store,hassas)
    def attend_belge_put(tur,talep,ident): a=actor(True);return attend_belge.ekle(a,tur,talep,ident,dokuman_govde())
    def attend_belge_ac(ident): return ik_uclar.dosya(app,*attend_belge.ac(actor(True),ident))
    for method,path,fn in (('PUT','/<tur>/<talep>/file/<ident>',attend_belge_put),('GET','/files/<ident>',attend_belge_ac)): app.add_url_rule(prefix+'/admin/attendance'+path,'people_v1_'+fn.__name__,wrap(fn),methods=[method])
    # EXA-117 (İSG-K11): İSG Yönetimi modülünün kayıtları. Yetki, /isg sayfasını açan kuralla aynıdır (isg_yonetim.yetki); yönetici ucu değildir.
    from .isg_saglik import IsgSaglik
    from .isg_yonetim import IsgYonetim
    isg_yonetim=IsgYonetim(store,hr_records,IsgSaglik(store,hassas),attendance._holidays)
    def isg_kim(): sub,roles=actor(with_roles=True);return sub,roles,sor(sub)
    if arsiv.acik(): arsiv.bagla(app,prefix,store,isg_kim,body,wrap,request)
    if dokuman_acik: dokumantasyon.bagla(app,prefix,store,isg_kim,body,wrap,request)
    if filo.acik(): filo.bagla(app,prefix,store,hassas,hr_records,isg_kim,body,wrap,public_origin,request)
    if belge_kocan.acik(): belge_kocan.bagla(app,prefix,store,isg_kim,body,wrap,request)
    def isg_modul_oku(): return isg_yonetim.oku(*isg_kim()[1:])
    def isg_modul_yaz():
        kim=isg_kim();request.max_content_length=262144  # portal genel siniri 16 KB
        return isg_yonetim.yaz(*kim,body(262144))
    def isg_modul_saglik(): return isg_yonetim.saglik_oku(*isg_kim())
    for method,path,fn in (('GET','kayitlar',isg_modul_oku),('PUT','kayitlar',isg_modul_yaz),('GET','saglik',isg_modul_saglik)): app.add_url_rule(prefix+'/isg/'+path,'people_v1_'+fn.__name__,wrap(fn),methods=[method])
    # EXA-130: Giyim Performans kayıtları. Yetki, /giyim-performans sayfasını açan kuralla aynıdır.
    from .giyim_performans import GiyimPerformans
    giyim=GiyimPerformans(store)
    def giyim_oku(): return giyim.oku(*isg_kim()[1:])
    def giyim_yil_ac(yil): return giyim.yil_ac(*isg_kim(),yil,body())
    def giyim_ayar(yil): return giyim.ayar_yaz(*isg_kim(),yil,body())
    def giyim_tatil(yil): return giyim.tatil_yaz(*isg_kim(),yil,body())
    def giyim_renk(): return giyim.renk_yaz(*isg_kim(),body())
    def giyim_hafta(hafta): return giyim.hafta_yaz(*isg_kim(),hafta,body())
    for method,path,fn in (('GET','',giyim_oku),('PUT','/yil/<int:yil>',giyim_yil_ac),('PATCH','/yil/<int:yil>',giyim_ayar),('PUT','/yil/<int:yil>/tatil',giyim_tatil),('PUT','/hafta/<hafta>',giyim_hafta),('PUT','/renk',giyim_renk)):
        app.add_url_rule(prefix+'/giyim-performans'+path,'people_v1_'+fn.__name__,wrap(fn),methods=[method])
    # EXA-137: Şartlı Bağış kayıtları. Yetki, /sartli-bagis sayfasını açan kuralla aynıdır.
    from .sartli_bagis import PAKET, SartliBagis
    sartli=SartliBagis(store)
    def sartli_paket(): request.max_content_length=PAKET;return body(PAKET)  # portal genel siniri 16 KB; yalniz Excel satirlari buyur
    def sartli_dosya(ad,tur,veri):
        r=app.response_class(veri,mimetype=tur);indirme_adi(r,ad);r.headers['Content-Security-Policy']="default-src 'none'; sandbox";return r
    def sartli_oku(): return sartli.oku(*isg_kim()[1:])
    def sartli_sart(ident): return sartli.sart_yaz(*isg_kim(),ident,body())
    def sartli_bagis_yaz(ident): return sartli.bagis_yaz(*isg_kim(),ident,body())
    def sartli_bagis_sil(ident): return sartli.bagis_sil(*isg_kim(),ident,body())
    def sartli_cikis_yaz(ident): return sartli.cikis_yaz(*isg_kim(),ident,body())
    def sartli_cikis_sil(ident): return sartli.cikis_sil(*isg_kim(),ident,body())
    def sartli_denetle(): return sartli.aktar_denetle(*isg_kim(),sartli_paket())
    def sartli_aktar(): return sartli.aktar(*isg_kim(),sartli_paket())
    def sartli_geri(): return sartli.geri_al(*isg_kim(),body())
    def sartli_rapor(ident,bicim): return sartli_dosya(*sartli.bagis_raporu(*isg_kim()[1:],ident,bicim))
    def sartli_belge(bicim): return sartli_dosya(*sartli.belge_raporu(*isg_kim()[1:],body(),bicim))
    def sartli_sablon(tur): return sartli_dosya(*sartli.sablon(*isg_kim()[1:],tur))
    for method,path,fn in (('GET','',sartli_oku),('PUT','/sart/<ident>',sartli_sart),('PUT','/bagis/<ident>',sartli_bagis_yaz),('DELETE','/bagis/<ident>',sartli_bagis_sil),('PUT','/cikis/<ident>',sartli_cikis_yaz),('DELETE','/cikis/<ident>',sartli_cikis_sil),
                           ('POST','/aktar/denetle',sartli_denetle),('POST','/aktar',sartli_aktar),('POST','/geri-al',sartli_geri),('GET','/rapor/bagis/<ident>/<bicim>',sartli_rapor),('POST','/rapor/belge/<bicim>',sartli_belge),('GET','/sablon/<tur>',sartli_sablon)):
        app.add_url_rule(prefix+'/sartli-bagis'+path,'people_v1_'+fn.__name__,wrap(fn),methods=[method])
    def attend_list(): actor(True);return dict(attendance.snapshot(),**attend_belge.ozet(actor()))
    def attend_week(sub,first): actor(True);return attendance.week(sub,first)
    def attend_entry_put(ident): a=actor(True);return attendance.put_entry(a,ident,body(),own=not g.aidexa_ik_rolu)
    def attend_entry_undo(ident): a=actor(True);return attendance.undo_entry(a,ident,body(),own=not g.aidexa_ik_rolu)
    def attend_corr_put(ident): return attendance.put_correction(actor(True),ident,body())
    def attend_corr_act(ident): a=actor(True);return attendance.act_correction(a,ident,body(),own=not g.aidexa_ik_rolu)
    def attend_over_put(ident): return attendance.put_overtime(actor(True),ident,body())
    def attend_over_act(ident): a=actor(True);return attendance.act_overtime(a,ident,body(),own=not g.aidexa_ik_rolu)
    for method,path,fn in [('GET','',attend_list),('GET','/<sub>/week/<first>',attend_week),('PUT','/entries/<ident>',attend_entry_put),('PATCH','/entries/<ident>',attend_entry_undo),
                           ('PUT','/corrections/<ident>',attend_corr_put),('PATCH','/corrections/<ident>',attend_corr_act),('PUT','/overtime/<ident>',attend_over_put),('PATCH','/overtime/<ident>',attend_over_act)]:
        app.add_url_rule(prefix+'/admin/attendance'+path,'people_v1_'+fn.__name__,wrap(fn),methods=[method])
    # EXA-121: Personel Borçları, Harcama ve Avans, Bordro ve Puantaj, İK Bütçesi. Yetki kapsamı ve görüntüleme kaydı modüllerin içindedir (para.py).
    from .para import Para
    from .borc import Borc
    from .harcama import Harcama
    from .bordro import Bordro
    from .butce import Butce
    para=Para(store,hassas); borc,harcama,bordro,butce=Borc(para),Harcama(para),Bordro(para),Butce(para)
    def para_borc(): return borc.liste(actor(True))
    def para_borc_yaz(): a=actor(True);return borc.yaz(a,body())
    def para_borc_sinir(sub): return borc.sinir(actor(True),subject(sub))
    def para_harcama(): return harcama.liste(actor(True))
    def para_harcama_yaz():
        a=actor(True); request.max_content_length=BELGE_GOVDE  # fiş ve ek aynı istekte gelir
        return harcama.yaz(a,body(limit=BELGE_GOVDE))
    def para_harcama_belge(ident,alan):
        ad,bicim,veri=harcama.belge(actor(True),ident,alan)
        r=app.response_class(veri,mimetype=bicim); indirme_adi(r,ad)
        r.headers['Content-Security-Policy']="default-src 'none'; sandbox"; return r
    def para_bordro(): return bordro.liste(actor(True),request.args.get('donem'))
    def para_bordro_yaz(): a=actor(True);return bordro.yaz(a,body())
    def para_bordro_tutar(): return bordro.tutar(actor(True),request.args.get('donem'))
    def para_butce(): return butce.liste(actor(True))
    def para_butce_yaz(): a=actor(True);return butce.yaz(a,body())
    for method,path,fn in [('GET','/borc',para_borc),('PATCH','/borc',para_borc_yaz),('GET','/borc/sinir/<sub>',para_borc_sinir),('GET','/harcama',para_harcama),('PATCH','/harcama',para_harcama_yaz),
                           ('GET','/harcama/<ident>/belge/<alan>',para_harcama_belge),('GET','/bordro',para_bordro),('PATCH','/bordro',para_bordro_yaz),('GET','/bordro/tutar',para_bordro_tutar),
                           ('GET','/butce',para_butce),('PATCH','/butce',para_butce_yaz)]:
        app.add_url_rule(prefix+'/admin/para'+path,'people_v1_'+fn.__name__,wrap(fn),methods=[method])
    def photo_response(sub):
        try: data=personnel.photo(subject(sub))
        except Missing as e: return jsonify(error=str(e)),404
        except Invalid as e: return jsonify(error=str(e)),400
        except psycopg.Error: return jsonify(error='Veri servisi işlemi tamamlanamadı'),503
        return app.response_class(data,mimetype='image/jpeg')
    def hr_photo_get(sub): actor(True);return photo_response(sub)
    def my_photo(): return photo_response(actor())  # personel yalniz kendi fotografini alir
    app.add_url_rule(prefix+'/admin/hr/people/<sub>/photo','people_v1_hr_photo_get',hr_photo_get,methods=['GET'])
    app.add_url_rule(prefix+'/me/photo','people_v1_my_photo',my_photo,methods=['GET'])
    def rel_status(): a,r=actor(with_roles=True);return releases.status(a,r)
    def rel_list(): a,r=actor(with_roles=True);return releases.listing(a,r)
    def rel_read(): a,r=actor(with_roles=True);return releases.mark(a,r,body())
    def rel_admin_list(): actor(True);return releases.admin_list()
    def rel_put(ident): return releases.put(actor(True),ident,body())
    def rel_publish(ident): return releases.publish(actor(True),ident,body())
    def rel_delete(ident): return releases.delete(actor(True),ident,body())
    for method,path,fn in [('GET','/me/releases/status',rel_status),('GET','/me/releases',rel_list),('POST','/me/releases/read',rel_read),('GET','/admin/releases',rel_admin_list),('PUT','/admin/releases/<ident>',rel_put),('POST','/admin/releases/<ident>/publish',rel_publish),('DELETE','/admin/releases/<ident>',rel_delete)]:
        app.add_url_rule(prefix+path,'people_v1_'+fn.__name__,wrap(fn),methods=[method])
    # DS-07 / EXA-64: tema surumleri. AIDEXA_THEME_ENABLED=1 degilse uclar hic kaydedilmez (404) ve tema tablolarina erisilmez.
    # Yonetici uclari portal-admin + taze MFA; yazmalar Origin + CSRF. Tek rol: onay adimi yok (e77e398a); taslak/onizleme aktif temayi degistirmez.
    def theme_admin_list(): actor(True);return theme.admin_list(request.args.get('area') or None)
    def theme_admin_audit(): actor(True);return theme.audit_list(request.args.get('area') or None,request.args.get('scope') or None)
    def theme_admin_get(ident): actor(True);return theme.admin_get(ident)
    def theme_preview(): actor(True);return theme.preview(body())
    def theme_create(): return theme.create(actor(True),body())
    def theme_update(ident): return theme.update(actor(True),ident,body())
    def theme_validate(ident): return theme.validate(actor(True),ident,body())
    def theme_publish(ident): return theme.publish(actor(True),ident,body())
    def theme_withdraw(ident): return theme.withdraw(actor(True),ident,body())
    def theme_rollback(area,scope): return theme.rollback(actor(True),area,scope,body())
    # KAR-019 kisisel secim: subject yalniz dogrulanmis oturumdan; baska kullanicinin secimine erisen uc yok.
    def theme_me(): return theme.me(actor())
    def theme_choose(): return theme.choose(actor(),body())
    def theme_approve_removed(ident): return jsonify(error='Bu uç kaldırıldı: tema tek adımda yayınlanır (onay yok)'),410
    # DS-07 logo (2dd514c2, 8db1b6ad): yalniz portal-admin + taze MFA; yukleme govdesi base64 PNG (en fazla ~3 MB metin).
    def logo_state(): actor(True); return logo.admin_state()
    # EXA-64 acil duzeltme: portal genel sinir 16 KB (portal/app.py); yalniz bu ucta istek sinirini logo boyutuna ayarla.
    # Flask get_json'dan once uygulanmali; yoksa 2 MB PNG 413 alir. Diger uclar 16 KB'da kalir.
    def logo_upload():
        request.max_content_length=ENCODED_LIMIT+4096
        return logo.upload(actor(True),body(limit=ENCODED_LIMIT+4096))
    def logo_publish(ident): return logo.publish(actor(True),ident,body())
    def logo_rollback(): return logo.rollback(actor(True),body())
    def notes_list(): return logo.notifications(actor(True))
    def notes_read(ident): return logo.mark_read(actor(True),ident)
    def logo_image(ident):
        actor(True)
        try: img=logo.image(ident)
        except Missing as e: return jsonify(error=str(e)),404
        except Invalid as e: return jsonify(error=str(e)),400
        except psycopg.Error: return jsonify(error='Veri servisi işlemi tamamlanamadı'),503
        r=app.response_class(img['content'],mimetype='image/png'); r.headers['Cache-Control']='no-store, private'; r.headers['X-Content-Type-Options']='nosniff'; return r
    def brand_logo():
        try: img=logo.serve()
        except Missing: return jsonify(error='Logo bulunamadı'),404
        r=app.response_class(img['content'],mimetype='image/png')
        r.headers['ETag']='"'+img['sha256']+'"'; r.headers['Cache-Control']='public, max-age=%d' % BRAND_CACHE_SECONDS; r.headers['X-Content-Type-Options']='nosniff'; return r
    # Acik marka uc noktasi: anahtar kapaliyken fabrika logosu doner (veritabanina gitmez); oturum gerektirmez.
    app.add_url_rule(prefix+'/brand/logo.png','people_v1_brand_logo',brand_logo,methods=['GET'])
    if theme_enabled():
        app.extensions['aidexa_people_theme']=True  # portal menusu (Tasarim Yonetimi) yalniz bu bayrak aciksa gosterilir
        for method,path,fn in [('GET','/admin/theme',theme_admin_list),('GET','/admin/theme/audit',theme_admin_audit),('GET','/admin/theme/revisions/<ident>',theme_admin_get),
                               ('POST','/admin/theme/preview',theme_preview),('POST','/admin/theme/revisions',theme_create),('PUT','/admin/theme/revisions/<ident>',theme_update),
                               ('POST','/admin/theme/revisions/<ident>/validate',theme_validate),('POST','/admin/theme/revisions/<ident>/publish',theme_publish),
                               ('POST','/admin/theme/revisions/<ident>/withdraw',theme_withdraw),('POST','/admin/theme/active/<area>/<scope>/rollback',theme_rollback),
                               ('GET','/me/theme',theme_me),('PUT','/me/theme/selection',theme_choose)]:
            app.add_url_rule(prefix+path,'people_v1_'+fn.__name__,wrap(fn),methods=[method])
        app.add_url_rule(prefix+'/admin/theme/revisions/<ident>/approve','people_v1_theme_approve_removed',theme_approve_removed,methods=['POST'])
        for method,path,fn in [('GET','/admin/theme/logo',logo_state),('POST','/admin/theme/logo/revisions',logo_upload),
                               ('POST','/admin/theme/logo/revisions/<ident>/publish',logo_publish),('POST','/admin/theme/logo/rollback',logo_rollback),
                               ('GET','/admin/theme/notifications',notes_list),('POST','/admin/theme/notifications/<int:ident>/read',notes_read)]:
            app.add_url_rule(prefix+path,'people_v1_'+fn.__name__,wrap(fn),methods=[method])
        app.add_url_rule(prefix+'/admin/theme/logo/revisions/<ident>/image','people_v1_logo_image',logo_image,methods=['GET'])
    def social_mine(): return {'items':social.submissions(actor())}
    def social_submit(ident):
        a=actor();return social.create(a,a,ident,body(),True)
    def social_owner_decide(ident): return social.decide(actor(),ident,body(),True)
    def social_admin_list(): actor(True);return {'items':social.submissions()}
    def social_admin_create(sub,ident): return social.create(actor(True),subject(sub),ident,body(),False)
    def social_admin_decide(ident): return social.decide(actor(True),ident,body(),False)
    def social_react(ident): return social.react(actor(),ident,body())
    def calendar_history_page():
        a=actor()
        try:
            offset=int(request.args.get('offset','0')); limit=int(request.args.get('limit','50'))
        except ValueError: raise Invalid('Geçersiz sayfa')
        return inbox.page(a,request.args.get('status','all'),offset,limit)
    app.add_url_rule(prefix+'/me/calendar-inbox','people_calendar_inbox',wrap(calendar_history_page),methods=['GET'])
    def calendar_read_all(): return inbox.mark_all_read(actor(),body())
    app.add_url_rule(prefix+'/me/calendar-read-all','people_calendar_read_all',wrap(calendar_read_all),methods=['POST'])
    def calendar_read(): return inbox.mark_read(actor(),body())
    app.add_url_rule(prefix+'/me/calendar-read','people_calendar_read',wrap(calendar_read),methods=['POST'])
    def social_read(): return social.mark_read(actor(),body())
    def recognition_list(): actor(True);return {'items':social.recognitions()}
    def recognition_create(sub,ident): return social.recognition(actor(True),subject(sub),ident,body())
    def recognition_revoke(ident): return social.revoke(actor(True),ident,body())
    for method,path,fn in [('GET','/me/life-news',social_mine),('PUT','/me/life-news/<ident>',social_submit),('PATCH','/me/life-news/<ident>',social_owner_decide),('POST','/me/life-news/<ident>/react',social_react),('POST','/me/social-read',social_read),('GET','/admin/life-news',social_admin_list),('PUT','/admin/life-news/<sub>/<ident>',social_admin_create),('PATCH','/admin/life-news/<ident>',social_admin_decide),('GET','/admin/recognition',recognition_list),('PUT','/admin/recognition/<sub>/<ident>',recognition_create),('PATCH','/admin/recognition/<ident>',recognition_revoke)]:
        app.add_url_rule(prefix+path,'people_v1_'+fn.__name__,wrap(fn),methods=[method])
    # EXA-121 (iş 85): Benim Sayfam Yönetimi, İK hatırlatmaları ve kişinin kendi hedefleri.
    from .bildirim import Goals,Reminders
    from .sayfam import OwnPage
    hr_reminders,goals,own=Reminders(store),Goals(store),OwnPage(store)
    def page_manage(): actor(True);return page_settings.manage()
    def page_text_put(group): return page_settings.put_text(actor(True),group,body())
    def page_topic_put(ident): return page_settings.put_topic(actor(True),ident,body())
    def page_topic_delete(ident): return page_settings.delete_topic(actor(True),ident,body())
    def page_reset(): return page_settings.reset(actor(True),body())
    def announcement_put(ident): return page_settings.put_announcement(actor(True),ident,body())
    def announcement_delete(ident): return page_settings.remove(actor(True),'announcement',ident,body())
    def page_item_delete(kind,ident): return page_settings.remove(actor(True),kind,ident,body())
    def life_news_revise(ident): return page_settings.revise_news(actor(True),ident,body())
    def recognition_revise(ident): return page_settings.revise_recognition(actor(True),ident,body())
    def reminder_list(): return hr_reminders.listing(actor(True))
    def reminder_mark(): return hr_reminders.mark(actor(True),body(524288))
    def reminder_prefs(): return hr_reminders.put_preferences(actor(True),body())
    def asset_list(): return page_settings.assets(actor())
    def own_page(): return own.mine(actor())
    def own_leave_note(ident): return own.put_leave_note(actor(),ident,body())
    def hr_leave_note(ident): return own.put_leave_note(actor(True),ident,body(),hr=True)
    def own_event_put(ident): return own.put_event(actor(),ident,body())
    def own_event_delete(ident): return own.delete_event(actor(),ident,body())
    def goal_list(): return goals.mine(actor())
    def goal_update(ident): return goals.update(actor(),ident,body())
    for method,path,fn in [('GET','/admin/hr/page',page_manage),('PUT','/admin/hr/page/texts/<group>',page_text_put),('PUT','/admin/hr/page/topics/<ident>',page_topic_put),('DELETE','/admin/hr/page/topics/<ident>',page_topic_delete),
                           ('POST','/admin/hr/page/reset',page_reset),('PUT','/admin/hr/announcements/<ident>',announcement_put),('DELETE','/admin/hr/announcements/<ident>',announcement_delete),
                           ('DELETE','/admin/page-items/<kind>/<ident>',page_item_delete),('POST','/admin/life-news/<ident>/revise',life_news_revise),('POST','/admin/recognition/<ident>/revise',recognition_revise),
                           ('GET','/admin/hr/reminders',reminder_list),('POST','/admin/hr/reminders/read',reminder_mark),('PUT','/admin/hr/reminders/preferences',reminder_prefs),
                           ('GET','/me/assets',asset_list),('GET','/me/page',own_page),('PUT','/me/leave-requests/<ident>/note',own_leave_note),('PUT','/admin/leave-notes/<ident>',hr_leave_note),('PUT','/me/events/<ident>',own_event_put),('DELETE','/me/events/<ident>',own_event_delete),('GET','/me/goals',goal_list),('PUT','/me/goals/<ident>',goal_update)]: app.add_url_rule(prefix+path,'people_v1_'+fn.__name__,wrap(fn),methods=[method])
    def content_list(kind): actor(True);return {'items':content.list(kind)}
    def content_put(kind,ident): return content.put(actor(True),kind,ident,body())
    def content_history(ident): actor(True);return {'items':content.history(ident)}
    for method,path,fn in [('GET','/admin/content/<kind>',content_list),('PUT','/admin/content/<kind>/<ident>',content_put),('GET','/admin/content-history/<ident>',content_history)]:
        app.add_url_rule(prefix+path,'people_v1_'+fn.__name__,wrap(fn),methods=[method])
    def retention_status():
        actor(True)
        import os
        from .notification_retention import policy
        try: values=policy(os.environ)
        except (ValueError,KeyError): raise Invalid('Sunucu saklama yapılandırması geçersiz')
        return {'enabled':values is not None,'readDays':values[0] if values else None,'unreadDays':values[1] if values else None,'batch':500}
    def retention_preview():
        actor(True)
        from .notification_retention import run
        d=body()
        if set(d)!={'readDays','unreadDays'} or any(type(d[k]) is not int or not 31<=d[k]<=3650 for k in d): raise Invalid('Saklama süresi 31–3650 gün olmalıdır')
        return {'eligibleInBatch':run(store,d['readDays'],d['unreadDays'],preview=True),'batch':500}
    app.add_url_rule(prefix+'/admin/retention','people_retention_status',wrap(retention_status),methods=['GET'])
    app.add_url_rule(prefix+'/admin/retention-preview','people_retention_preview',wrap(retention_preview),methods=['POST'])
    def calendar_audience_count():
        actor(True); return cal.audience_count(body())
    app.add_url_rule(prefix+'/admin/calendar-audience-count','people_calendar_audience_count',wrap(calendar_audience_count),methods=['POST'])
    def calendar_list(): actor(True);return {'items':cal.list()}
    def calendar_put(ident): return cal.put(actor(True),ident,body())
    app.add_url_rule(prefix+'/admin/calendar','people_calendar_list',wrap(calendar_list),methods=['GET'])
    app.add_url_rule(prefix+'/admin/calendar/<ident>','people_calendar_put',wrap(calendar_put),methods=['PUT'])
    def calendar_candidates(year):
        actor(True)
        from .calendar_source_store import candidates
        from .calendar_source_store import publication_status
        return {'items':candidates(store,year),**publication_status(store,year)}
    def calendar_candidate_decision(year):
        from .calendar_source_store import review_candidate
        return review_candidate(store,actor(True),year,body())
    app.add_url_rule(prefix+'/admin/calendar-candidates/<int:year>','people_calendar_candidates',wrap(calendar_candidates),methods=['GET'])
    app.add_url_rule(prefix+'/admin/calendar-candidates/<int:year>/decision','people_calendar_candidate_decision',wrap(calendar_candidate_decision),methods=['POST'])
    def calendar_candidate_publication(year):
        from .calendar_source_store import publish_candidate
        return publish_candidate(store,actor(True),year,body())
    app.add_url_rule(prefix+'/admin/calendar-candidates/<int:year>/publication','people_calendar_candidate_publication',wrap(calendar_candidate_publication),methods=['POST'])
    def calendar_reviews(): actor(True);return {'items':cal.reviews()}
    def calendar_review(year): return cal.review(actor(True),year,body())
    app.add_url_rule(prefix+'/admin/calendar-reviews','people_calendar_reviews',wrap(calendar_reviews),methods=['GET'])
    app.add_url_rule(prefix+'/admin/calendar-reviews/<int:year>','people_calendar_review',wrap(calendar_review),methods=['PUT'])
    def calendar_history(year): actor(True);return {'items':cal.history(year)}
    app.add_url_rule(prefix+'/admin/calendar-reviews/<int:year>/history','people_calendar_history',wrap(calendar_history),methods=['GET'])
    def calendar_withdraw(year): return cal.withdraw(actor(True),year,body())
    app.add_url_rule(prefix+'/admin/calendar-reviews/<int:year>/withdraw','people_calendar_withdraw',wrap(calendar_withdraw),methods=['POST'])
    def city_list(): actor(True);return city.list()
    def city_put(ident): return city.put_city(actor(True),ident,body())
    def city_image_put(ident,slot): return city.put_image(actor(True),ident,slot,body(11_300_000))
    def city_reorder(ident): return city.reorder(actor(True),ident,body())
    for method,path,fn in [('GET','/admin/cities',city_list),('PUT','/admin/cities/<ident>',city_put),('PUT','/admin/city-image/<ident>/<int:slot>',city_image_put),('POST','/admin/city-order/<ident>',city_reorder)]:
        app.add_url_rule(prefix+path,'people_v1_'+fn.__name__,wrap(fn),methods=[method])
    def city_asset(ident,slot,admin=False):
        actor(admin)
        from flask import Response
        try: return Response(city.image(ident,slot,admin),mimetype='image/webp')
        except (Missing,Invalid): abort(404)
        except psycopg.Error: abort(503)
    app.add_url_rule(prefix+'/city-image/<ident>/<int:slot>','people_city_asset',city_asset)
    app.add_url_rule(prefix+'/admin/city-image/<ident>/<int:slot>','people_city_admin_asset',lambda ident,slot:city_asset(ident,slot,True),methods=['GET'])
    # A-30 egitim/yetkinlik katalogu ve A-37 toplu egitim girisi: yalniz yonetici (portal-admin + MFA).
    # Not: access-training-competency rolu uygulama erisim rolüdür (modülü açma); ayrı bir "Eğitim ve Yetkinlik yöneticisi" rolü tanımlı değildir.
    def catalog_routes(name,cat):
        def lst(): actor(True);return cat.catalog(include_inactive=request.args.get('all')=='1')
        def add(): return cat.add(actor(True),body())
        def put(ident): return cat.update(actor(True),ident,body())
        def merge(ident): return cat.merge(actor(True),ident,body())
        def delete(ident): return cat.delete(actor(True),ident,body())
        base=prefix+'/admin/'+name
        for method,path,fn,tag in [('GET','',lst,'list'),('POST','',add,'add'),('PUT','/<ident>',put,'put'),('POST','/<ident>/merge',merge,'merge'),('DELETE','/<ident>',delete,'delete')]:
            app.add_url_rule(base+path,'people_v1_catalog_%s_%s'%(name,tag),wrap(fn),methods=[method])
    for name,cat in catalogs.items(): catalog_routes(name,cat)
    def session_list(): actor(True);return sessions.list(request.args,development_page())
    def session_get(ident): actor(True);return sessions.get(ident)
    def session_put(ident): return sessions.put(actor(True),ident,body())
    def session_report(): actor(True);return sessions.report(request.args)
    def session_unit(): actor(True);return sessions.unit_members(request.args.get('unit_id',''),request.args.get('sub')=='1')
    def session_registry():
        actor(True);d=body();shape_keys=set(d)
        if shape_keys!={'registryNos'}: raise Invalid('Geçersiz alanlar')
        return sessions.resolve_registry(d['registryNos'])
    for method,path,fn in [('GET','/admin/training-sessions',session_list),('GET','/admin/training-sessions/<ident>',session_get),('PUT','/admin/training-sessions/<ident>',session_put),('GET','/admin/training-report',session_report),('GET','/admin/training-lookup/unit',session_unit),('POST','/admin/training-lookup/registry',session_registry)]:
        app.add_url_rule(prefix+path,'people_v1_'+fn.__name__,wrap(fn),methods=[method])
    def development_page():
        try: return int(request.args.get('page','1'))
        except ValueError: raise Invalid('Geçersiz sayfa')
    def development_mine(kind): return development.list(actor(),kind,page=development_page())
    def development_admin_list(sub,kind):
        actor(True);return development.list(subject(sub),kind,admin=True,page=development_page())
    def development_put(sub,kind,ident): return development.put(actor(True),subject(sub),kind,ident,body())
    for method,path,fn in [('GET','/me/development/<kind>',development_mine),('GET','/admin/development/<sub>/<kind>',development_admin_list),('PUT','/admin/development/<sub>/<kind>/<ident>',development_put)]:
        app.add_url_rule(prefix+path,'people_v1_'+fn.__name__,wrap(fn),methods=[method])
    def support_list(admin=False):
        a=actor(admin)
        return support.list(a,admin,development_page(),request.args.get('status',''),request.args.get('category',''))
    def support_create(ident): return support.create(actor(),ident,body())
    def support_detail(ident,admin=False): return support.detail(actor(admin),ident,admin)
    def support_change(ident,admin=False): return support.change(actor(admin),ident,body(),admin)
    for scope in ('me','admin'):
        is_admin=scope=='admin'
        base=prefix+'/'+scope+'/support'
        app.add_url_rule(base,'support_list_'+scope,wrap(lambda admin=is_admin:support_list(admin)),methods=['GET'])
        app.add_url_rule(base+'/<ident>','support_detail_'+scope,wrap(lambda ident,admin=is_admin:support_detail(ident,admin)),methods=['GET'])
        app.add_url_rule(base+'/<ident>','support_change_'+scope,wrap(lambda ident,admin=is_admin:support_change(ident,admin)),methods=['PATCH'])
    app.add_url_rule(prefix+'/me/support/<ident>','support_create',wrap(support_create),methods=['PUT'])
    def feedback_list(admin=False):return feedback.list(actor(admin),admin,development_page(),request.args.get('status',''),request.args.get('category',''))
    def feedback_create():return feedback.create(actor(),body())
    def feedback_change(ident):return feedback.change(actor(True),ident,body())
    def survey_list(admin=False):return feedback.surveys(actor(admin),admin,development_page())
    def survey_create(ident):return feedback.create_survey(actor(True),ident,body())
    def survey_change(ident):return feedback.survey_change(actor(True),ident,body())
    def survey_vote(ident):return feedback.vote(actor(),ident,body())
    def survey_results(ident):actor(True);return feedback.results(ident)
    for scope in ('me','admin'):
        is_admin=scope=='admin'
        app.add_url_rule(prefix+'/'+scope+'/feedback','feedback_list_'+scope,wrap(lambda admin=is_admin:feedback_list(admin)),methods=['GET'])
        app.add_url_rule(prefix+'/'+scope+'/surveys','survey_list_'+scope,wrap(lambda admin=is_admin:survey_list(admin)),methods=['GET'])
    for method,path,fn in [('POST','/me/feedback',feedback_create),('PATCH','/admin/feedback/<ident>',feedback_change),('PUT','/admin/surveys/<ident>',survey_create),('PATCH','/admin/surveys/<ident>',survey_change),('POST','/me/surveys/<ident>/vote',survey_vote),('GET','/admin/surveys/<ident>/results',survey_results)]:
        app.add_url_rule(prefix+path,'people_v1_'+fn.__name__,wrap(fn),methods=[method])
    app.add_url_rule(prefix+'/admin/directory-users','people_directory_users',directory_users,methods=['GET'])
    from flask import send_from_directory
    from pathlib import Path
    def admin_ui(asset='management.html'):
        actor(True,page=asset.endswith('.html'))
        if asset not in ('management.html','management.js','management.css','resources-home.html','aidx-icons.js','design-catalog.html','design-catalog.js','design-catalog.css','kurallar-kitabi.html','kurallar-kitabi.js','kurallar-kitabi.css','tarih-secici.js','tarih-secici.css','bilesenler.js','bilesenler.css','module-template.html','module-template.js','module-template.css','theme-admin.html','theme-admin.js','theme-admin.css','theme-panel.mjs','theme-panel-api.mjs','content.html','content.js','city.html','city.js','city.css','calendar.html','calendar.js','retention.html','retention.js','development.html','development.js','development.css','training.html','training.js','training.css','support.html','support.js','support.css','feedback.html','feedback.js','feedback.css','ui-kit.js','ui-kit.css','field-help-texts.js','searchable-select.js','releases.html','releases.js','releases.css','update-notice.js','update-notice.css'): abort(404)
        response=send_from_directory(Path(__file__).parent/'static',asset)
        response.headers['Content-Security-Policy']="default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' blob:; font-src 'self'; connect-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'"
        return response
    app.add_url_rule(prefix+'/ui/<asset>','people_admin_assets',admin_ui)
    def self_ui(asset='self-leave.html'):
        actor()
        if asset not in ('self-tasks.html','self-tasks.js','self-tasks.css','self-leave.html','self-leave.js','self-leave.css','development.html','development.js','development.css','management.css','support.html','support.js','support.css','feedback.html','feedback.js','feedback.css','ui-kit.js','ui-kit.css','field-help-texts.js','searchable-select.js','releases.html','releases.js','releases.css','update-notice.js','update-notice.css'): abort(404)
        response=send_from_directory(Path(__file__).parent/'static',asset)
        response.headers['Content-Security-Policy']="default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; font-src 'self'; connect-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'"
        return response
    app.add_url_rule(prefix+'/self-assets/<asset>','people_self_assets',self_ui)
    def gorevler_ui():
        # EXA-109: yeni ekran AIDEXA_GOREVLER_YENI=1 iken eskisinin yerine gecer; adres ve giris kurali ayni kalir.
        if not gorevler.acik(): return self_ui('self-tasks.html')
        actor();return gorevler.dosya('gorevler.html')
    def dokuman_ui():
        # EXA-16 (DOC-K32): Kalite yetkisi olmayan kişinin doküman talepleri ve onayları; kayıt içermez, yetkiyi uçlar denetler.
        import dokumantasyon as sayfa
        from flask import make_response
        actor();response=make_response(sayfa.SAYFA);response.headers['Cache-Control']='no-store';return response
    def home_ui(asset='live-home.html'):
        from werkzeug.exceptions import HTTPException
        from flask import redirect
        try: kim,roles=actor(with_roles=True)
        except HTTPException as e:
            # Sayfa istegi (Benim Sayfam): oturum yoksa girise, portal yetkisi yoksa portalin Turkce
            # 'Erisim yetkiniz bulunmuyor' sayfasina (/panel) yonlendirilir. Dosya istekleri ve 503 degismez.
            if asset=='live-home.html' and e.code==401:
                # Suresi dolmus/gecersiz token: /panel ile ayni davranis, oturum temizlenir. Temizlenmezse
                # /giris oturumu gorup tekrar Benim Sayfam'a yollar ve sonsuz yonlendirme olusur.
                session.clear(); return redirect('/giris')
            if asset=='live-home.html' and e.code==403: return redirect('/panel')
            raise
        if asset not in ('live-home.html','live-home.js','live-sync.js','ui-kit.js','ui-kit.css','field-help-texts.js','update-notice.js','update-notice.css'): abort(404)
        if ik_acik and asset=='live-home.html':
            # EXA-121 (kullanici karari 25.12.2026): giristen sonra acilan sayfa Insan Kaynaklari modulunun Benim Sayfam ekranidir.
            from flask import make_response
            import insan_kaynaklari
            response=make_response(insan_kaynaklari.giris_sayfasi(roles,izin=(lambda k:k.adresler() if k else None)(sor(kim) if ik_erisim.ROL_IK in roles and 'portal-admin' not in roles else None),dolap_talebi=dokuman_acik and dokumantasyon.talep_rolu(store,kim)));response.headers['Cache-Control']='no-store'
            response.headers['Content-Security-Policy']=home_csp+"; font-src 'self'"
            return response
        response=send_from_directory(Path(__file__).parent/'static',asset)
        response.headers['Content-Security-Policy']=home_csp
        return response
    app.add_url_rule(prefix+'/home-assets/<asset>','people_home_assets',home_ui)
    # A-69: kisa Turkce sayfa adresleri (portal/page_paths.py). Eski '-ui' adresleri 301 ile yenisine gider.
    try: from page_paths import SELF_PAGES,ADMIN_PAGES,CARD,moved
    except ModuleNotFoundError: from portal.page_paths import SELF_PAGES,ADMIN_PAGES,CARD,moved  # depo kokunden calistirma (testler)
    def page_view(render):
        from functools import wraps
        from werkzeug.exceptions import HTTPException
        from flask import redirect
        @wraps(render)
        def call():
            try: return render()
            except HTTPException as e:
                # Adres cubugundan acilan sayfada oturum yoksa bos 401 yerine giris ekrani (home_ui ile ayni kural).
                if e.code==401: session.clear(); return redirect('/giris')
                raise
        return call
    files={'/me/home-ui':'live-home.html','/me/leave-ui':'self-leave.html','/admin/theme-ui':'theme-admin.html','/admin/organization-ui':'management.html','/admin/resources-ui':'management.html','/admin/resources-home-ui':'resources-home.html'}
    # EXA-121: Insan Kaynaklari modulu aciksa bu sayfa 'Bilgi ve Haber Tanimlari' adini tasir.
    if ik_acik:files['/admin/resources-home-ui']='bilgi-haber-home.html'
    for pages,view in ((SELF_PAGES,self_ui),(ADMIN_PAGES,admin_ui)):
        for old,new in pages.items():
            html=files.get(old) or old.rsplit('/',1)[1][:-3]+'.html'
            render=home_ui if old=='/me/home-ui' else view
            # EXA-109: /benim-sayfam?ekran=gorevler Gorevler sayfasidir; ayni yol oldugu icin giris yonlendirmesi ve Nginx degismez.
            if old=='/me/home-ui': render=lambda asset:gorevler_ui() if request.args.get('ekran')=='gorevler' else dokuman_ui() if dokuman_acik and request.args.get('ekran')=='dokumanlar' else home_ui(asset)
            # Ayni dosyayi (management.html) birden cok adres kullanabilir; uç nokta adi adrese gore benzersiz olur.
            app.add_url_rule(new,'people_page_'+new.strip('/').replace('/','_').replace('-','_')+('_admin' if view is admin_ui else ''),page_view(lambda render=render,html=html,new=new:render(html)))
            app.add_url_rule(prefix+old,'people_moved'+old.replace('/','_').replace('-','_'),lambda new=new:moved(new))
    app.add_url_rule(CARD,'people_page_card',home_ui)
    # Tema paneli eski adresi (/panel/people-v1/ui/theme-admin.html) kisa adrese yonlenir; statik kural <asset> kuralindan once eslesir.
    app.add_url_rule(prefix+'/ui/theme-admin.html','people_theme_admin_moved',lambda: moved(ADMIN_PAGES['/admin/theme-ui']))
    # EXA-100: bilesen katalogu eski dosya adresi kisa adrese yonlenir (/tasarim-yonetimi/bilesen-katalogu).
    app.add_url_rule(prefix+'/ui/design-catalog.html','people_design_catalog_moved',lambda: moved(ADMIN_PAGES['/admin/design-catalog-ui']))
    app.extensions['aidexa_people_v1']=True
