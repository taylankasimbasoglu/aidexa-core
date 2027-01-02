import json, hashlib, time, math, threading, os
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.parse import urlencode, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler
from datetime import datetime
from zoneinfo import ZoneInfo
import page_paths, people_mount, studio_identity, belge_kocan, belge_stok, insan_kaynaklari, giyim_performans, arsiv, dokumantasyon, sartli_bagis, filo, mfa_policy
ROOT=Path(__file__).resolve().parent
# EXA-99: aidx-icons.js tek kaynaktır; repo ve konteyner düzenleri farklı olduğu için ilk var olan konum alınır.
ICONS_DIR=next((d for d in (ROOT/'aidexa_people'/'static',ROOT.parent/'aidexa_people'/'static') if (d/'aidx-icons.js').exists()),ROOT/'aidexa_people'/'static')
CATALOG=json.loads((ROOT/'catalog.json').read_text())
assert len(CATALOG)==13 and sum(len(g['apps']) for g in CATALOG)==29

# KAR-051: her modulun sol menusunde ayni olan logo ve "Anlami ?" penceresinin dosyalari.
MARKA_DOSYALARI=frozenset({'marka.js','marka.css','pencere.js','pencere.css','pencere-dugme.js','pencere-dugme.css','logo.png','logo-marka.png','logo-kufi.svg','logo-izgara.svg','logo-anlam-yazi.woff2','ust.js','ust.css','zil.js','zil.css','kilavuz.json','isg-kayit.js'})

FILO_ROL='access-fleet-management'
PERSONEL_GROUP='personel'  # A-17: katalogda olmayan sanal modul kimligi
assert all(g['id']!=PERSONEL_GROUP for g in CATALOG)
# Tek uygulamali modul (single): modulun adresi uygulamanin mevcut adresidir (yeni Nginx adresi gerekmez).
assert all(len(g['apps'])==1 and g['path']==g['apps'][0]['id'] for g in CATALOG if g.get('single'))

def portal_context(session, roles, publication=None, bolumler=None):
    """bolumler: yetki duzeni etkinken modul -> acik alt menuler; None: modulun hepsi."""
    name = people_mount.gorunen_ad(session)
    name = " ".join(name.split())[:200] if isinstance(name, str) else ""
    roles = set(roles or ())
    states = publication or {}
    catalog = []
    # Visibility is not authorization. Never send workspace/features of locked apps.
    if 'portal-access' in roles:
        for group in CATALOG:
            apps = []
            for a in group['apps']:
                granted = 'access-' + a['slug'] in roles
                visible = dict(a) if granted else {k: a[k] for k in (
                    'slug', 'id', 'title', 'short', 'description', 'icon', 'code', 'asset')}
                if granted and bolumler is not None and visible.get('workspace', {}).get('sections'):
                    acik = bolumler.get(a['slug'], {})
                    visible['workspace'] = {**visible['workspace'], 'sections': [s for s in visible['workspace']['sections'] if s['path'] in acik]}
                visible['access_granted'] = granted
                state = states.get(a['slug'], 'unpublished')
                visible['publication_state'] = state if state in ('in_development', 'review_ready') else 'unpublished'
                apps.append(visible)
            catalog.append({**group, 'apps': apps, 'access_granted': any(a['access_granted'] for a in apps)})
    return dict(name=name or "Kullanıcı", preference_key=hashlib.sha256(str(session["sub"]).encode()).hexdigest(), csrf=session["csrf"], catalog=catalog, app_count=sum(a['access_granted'] for g in catalog for a in g['apps']), catalog_count=sum(len(g['apps']) for g in catalog))

def allowed_catalog(roles):
    if 'portal-access' not in roles: return []
    return [{**g,'apps':apps} for g in CATALOG if (apps:=[a for a in g['apps'] if 'access-'+a['slug'] in roles])]

def route_status(roles, group=None, app_id=None):
    """HTTP decision for protected portal/module/preview routes. No I/O."""
    if roles is None: return 302
    if 'portal-access' not in roles: return 403
    permitted=allowed_catalog(roles)
    if group is not None:
        if not any(g['id']==group for g in CATALOG):return 404
        if not any(g['id']==group for g in permitted):return 403
    if app_id is not None:
        if not any(a['id']==app_id for g in CATALOG for a in g['apps']):return 404
        if not any(a['id']==app_id for g in permitted for a in g['apps']):return 403
    return 200

def condition(code):
    if code==0: return 'Açık'
    if code in (1,2): return 'Parçalı bulutlu'
    if code==3: return 'Bulutlu'
    if code in (45,48): return 'Sisli'
    if code in (51,53,55,56,57): return 'Çisenti'
    if code in (61,63,65,66,67,80,81,82): return 'Yağmurlu'
    if code in (71,73,75,77,85,86): return 'Karlı'
    if code in (95,96,99): return 'Gök gürültülü'
    return 'Durum bilgisi yok'

class Weather:
    def __init__(self,fetch=None):
        self.fetch=fetch or self.remote;self.lock=threading.Lock();self.value=None;self.until=0
    @staticmethod
    def remote():
        endpoint=os.environ.get('AIDEXA_WEATHER_ENDPOINT','')
        u=urlsplit(endpoint)
        if u.scheme!='https' or u.hostname not in {'api.open-meteo.com','customer-api.open-meteo.com'} or u.path!='/v1/forecast' or u.username or u.password or u.port not in (None,443) or u.query or u.fragment:
            raise ValueError('Weather endpoint not configured or invalid')
        params={'latitude':36.8969,'longitude':30.7133,'current':'temperature_2m,weather_code,is_day','timezone':'Europe/Istanbul','temperature_unit':'celsius'}
        if u.hostname=='customer-api.open-meteo.com':
            key=os.environ.get('AIDEXA_WEATHER_API_KEY')
            if not key:raise ValueError('Weather API key missing')
            params['apikey']=key
        class NoRedirect(HTTPRedirectHandler):
            def redirect_request(self,*args,**kwargs):return None
        with build_opener(NoRedirect()).open(Request(endpoint+'?'+urlencode(params),headers={'Accept':'application/json'}),timeout=5) as r:
            raw=r.read(131073)
            if len(raw)>131072:raise ValueError('Weather response too large')
            return json.loads(raw)
    def get(self):
        with self.lock:
            now=time.monotonic()
            if self.value is not None and now<self.until:return self.value
            try:
                data=self.fetch()['current'];temp=data['temperature_2m'];code=data['weather_code']
                if type(temp) not in (int,float) or not math.isfinite(temp) or not -80<temp<80 or type(code) is not int or data['is_day'] not in (0,1):raise ValueError('Invalid weather values')
                observed=datetime.fromisoformat(data['time'])
                if observed.tzinfo is None:observed=observed.replace(tzinfo=ZoneInfo('Europe/Istanbul'))
                if abs((datetime.now(ZoneInfo('Europe/Istanbul'))-observed).total_seconds())>7200:raise ValueError('Stale weather')
                self.value={'available':True,'temperature':temp,'description':condition(code),'observed_at':str(data['time']),'is_day':bool(data['is_day'])};self.until=now+600
            except Exception:
                self.value={'available':False};self.until=now+60
            return self.value

def register(app,verified_roles,publication=None,admin_enabled=False):
    from flask import session, abort, redirect, jsonify, send_from_directory, make_response, request
    weather=Weather()
    studio_secret=os.environ.get(studio_identity.SECRET_ENV,'')
    if studio_secret and not studio_identity.valid_secret(studio_secret):raise RuntimeError('Invalid '+studio_identity.SECRET_ENV)
    def access():
        if not session.get('sub') or not session.get('access_token'):return None
        try: roles=verified_roles()
        except Exception:abort(503)
        if roles is None:session.clear();return None
        if 'portal-access' not in roles:abort(403)
        return set(roles)
    def karar():
        # A-263: yetki duzeni etkin degilse ya da kisi portal yoneticisiyse None.
        k=app.extensions.get('aidexa_yetki_v1')
        if not k or 'portal-admin' in (verified_roles() or ()):return None
        return k(session['sub'])
    def protected(response):
        response=make_response(response);response.headers['Cache-Control']='no-store';return response
    def filo_rol(roles):
        # EXA-144: araç kullanan personel rol almadan da /filo sayfasını açar. Yalnız sayfa ve menü içindir; kayıt yetkisini aidexa_people/filo her istekte kendisi denetler.
        erisim=app.extensions.get('aidexa_filo')
        if roles is None or erisim is None or FILO_ROL in roles:return roles
        try:return roles|{FILO_ROL} if erisim(session['sub'],roles,karar()) else roles
        except Exception:return roles
    def html_status(status, portal_denied=False, metin=None):
        # Sayfa isteklerinde Werkzeug'un Ingilizce hata sayfasi yerine portalin Turkce sayfasi gosterilir.
        # Durum kodu ayni kalir (403/404/503); yalniz govde degisir. API yollari (context, weather) degismez.
        from flask import render_template
        common={'name':people_mount.gorunen_ad(session),'csrf':session.get('csrf')}
        if portal_denied:
            body=render_template('portal.html',view='denied',**common)
        else:
            message=metin or {403:'Bu sayfaya erişim yetkiniz bulunmuyor.',404:'Aradığınız sayfa bulunamadı.',
                     503:'Erişim yetkileri şu anda doğrulanamıyor. Lütfen biraz sonra yeniden deneyin.'}.get(status,'İşlem tamamlanamadı.')
            body=render_template('portal.html',view='error',message=message,**common)
        return protected(make_response(body,status))
    def route_page(group=None, app_id=None, bolum=None):
        from werkzeug.exceptions import Forbidden, ServiceUnavailable
        try:roles=filo_rol(access())
        except Forbidden:return html_status(403,portal_denied=True)
        except ServiceUnavailable:return html_status(503)
        if roles is None and app_id==filo.APP_ID and app.extensions.get('aidexa_filo'):return redirect('/giris/baslat?next='+mfa_policy.filo_donus(request.full_path))
        status=route_status(roles, group=group, app_id=app_id)
        if status==302:return redirect('/giris')
        k=karar() if app_id is not None else None
        if status==403 and k and app_id==studio_identity.APP_ID and k.yalniz_salt():return html_status(403,metin='DF Project Studio, Denetçi ve Tanıtım rollerine şimdilik kapalıdır.')
        if status!=200:return html_status(status)
        if k and bolum and not (app_id==filo.APP_ID and app.extensions.get('aidexa_filo')) and bolum not in k.uygulamalar().get(next(a['slug'] for g in CATALOG for a in g['apps'] if a['id']==app_id),{}):return html_status(403)
        return protected(send_from_directory(ROOT,'index.html'))
    def isg_page():
        # EXA-117: giris ve yetki karari diger uygulama sayfalariyla ayni; yalniz izinliyse sayfa ve kendi CSP'si verilir.
        import isg_modulu
        response=route_page(app_id=isg_modulu.APP_ID)
        if getattr(response,'status_code',None)!=200:return response
        response=protected(make_response(isg_modulu.SAYFA));response.headers['Content-Security-Policy']=isg_modulu.CSP
        return response
    def page():return route_page()
    def group_page(group):return route_page(group=group)
    def old_group(group):
        # A-69: /panel/<modul> -> /<modul>. Bilinmeyen modulde eski davranis (giris / Turkce 404) korunur.
        match=next((g for g in CATALOG if g['id']==group),None)
        if match:return page_paths.moved(page_paths.group_path(match))
        return route_page(group=group)
    # EXA-130: Giyim Performans acikken uygulamanin adresleri kendi ekranini acar; giris ve yetki karari degismez.
    gp_acik=os.environ.get(giyim_performans.ANAHTAR,'')=='1'
    # EXA-151: Arşiv Yönetimi açıkken /arsiv kendi ekranını açar; giriş ve yetki kararı değişmez.
    ar_acik=os.environ.get(arsiv.ANAHTAR,'')=='1'
    # EXA-137: Şartlı Bağış açıkken uygulamanın adresleri kendi ekranını açar; giriş ve yetki kararı değişmez.
    sb_acik=os.environ.get(sartli_bagis.ANAHTAR,'')=='1'
    # EXA-16: Dokümantasyon Yönetimi açıkken /kalite ve alt adresleri onun ekranını açar (DOC-K15, K20); giriş ve yetki kararı değişmez.
    dk_acik=os.environ.get(dokumantasyon.ANAHTAR,'')=='1'
    kendi_sayfa={m.APP_ID:m.SAYFA for m,acik in ((giyim_performans,gp_acik),(sartli_bagis,sb_acik),(arsiv,ar_acik),(dokumantasyon,dk_acik)) if acik}
    def app_page(app_id,bolum=None):
        # EXA-118: Beden Ölçü açıkken eski boş sayfanın adresi gerçek ekrana gider; yetkiyi o ekran denetler.
        if app_id=='giyim-yardimi' and app.extensions.get('aidexa_beden_olcu'):return page_paths.moved('/giyim-yardimi/beden-olcu')
        if dk_acik and app_id==dokumantasyon.ESKI:return page_paths.moved(dokumantasyon.ADRES)  # DOC-K20: MOD-06.04'ün yerine geçer; yetkiyi yeni ekran denetler
        response=route_page(app_id=app_id,bolum=bolum)
        # EXA-144: oturum yokken karekodun adresi giriş yerine telefon formunu açar; sayfa kayıt içermez, yetkiyi telefon uçları denetler.
        if app_id==filo.APP_ID and app.extensions.get('aidexa_filo') and getattr(response,'status_code',None)==302 and filo.telefon_adresi(request.path,request.query_string):return protected(make_response(filo.TELEFON))
        if app_id==filo.APP_ID and app.extensions.get('aidexa_filo') and getattr(response,'status_code',None)==200:return protected(make_response(filo.SAYFA))
        if app_id not in kendi_sayfa or getattr(response,'status_code',None)!=200:return response
        return protected(make_response(kendi_sayfa[app_id]))
    def filo_varlik(ad):
        # Kayıt içermeyen sayfa dosyaları; oturum yeterlidir.
        if ad not in filo.GIRISSIZ and access() is None:abort(401)
        yer=filo.klasor(ad)
        if yer is None or not app.extensions.get('aidexa_filo'):abort(404)
        response=protected(send_from_directory(yer,ad))
        if ad.endswith('.webmanifest'):response.headers['Content-Type']='application/manifest+json'
        return response
    def giyim_varlik(ad):return modul_varlik(giyim_performans,ad)
    def arsiv_varlik(ad):return modul_varlik(arsiv,ad)
    def dokuman_varlik(ad):
        # Kayıt içermeyen sayfa dosyaları; Benim Sayfam'dan açan kişinin Kalite yetkisi olmayabilir, oturum yeterlidir.
        if access() is None:abort(401)
        yer=dokumantasyon.klasor(ad)
        if yer is None:abort(404)
        return protected(send_from_directory(yer,ad))
    def sartli_varlik(ad):return modul_varlik(sartli_bagis,ad)
    def modul_varlik(modul,ad):
        roles=access()
        if roles is None:abort(401)
        if route_status(roles,app_id=modul.APP_ID)!=200:abort(403)
        yer=modul.klasor(ad)
        if yer is None:abort(404)
        return protected(send_from_directory(yer,ad))
    def context():
        roles=access()
        if roles is None:abort(401)
        k=karar()
        data=portal_context(session,filo_rol(roles),publication() if publication else None,k.uygulamalar() if k else None)
        if app.extensions.get('aidexa_beden_olcu'):  # EXA-118: menü adı ve adresi yalnız modül açıkken değişir
            for a in (a for g in data['catalog'] for a in g['apps'] if a['slug']=='clothing-size-request'):
                a.update(title='Beden Ölçü Talep Yönetimi',short='Beden Ölçü Talep Yönetimi')
                if a['access_granted']:a.update(path='giyim-yardimi/beden-olcu',workspace={**a['workspace'],'sections':[]})
        if app.extensions.get('aidexa_filo'):  # EXA-144: menüler modülün kendi sayfasındadır
            for a in (a for g in data['catalog'] for a in g['apps'] if a['id']==filo.APP_ID and a['access_granted']):a['workspace']={**a['workspace'],'sections':[]}
        if dk_acik:data['catalog']=dokumantasyon.menu(data['catalog'])
        data['admin_available']=bool(admin_enabled and 'portal-admin' in roles)
        # A-17: YONETIM menu bolumu gorunurlugu icin; yetki degildir (ekranlar kendi MFA/rol korumasini uygular).
        data['is_admin']='portal-admin' in roles
        # A-14: Benim Sayfam menu ogesi yalniz personel modulu (aidexa_people) bagliyken gosterilir.
        data['personal_available']=bool(app.extensions.get('aidexa_people_v1'))
        # DS-07 / EXA-64: Tasarim Yonetimi menu ogesi yalniz tema anahtari aciksa gorunur (kullanici karari ce5263b9).
        data['theme_available']=bool(app.extensions.get('aidexa_people_theme'))
        # EXA-121: prototip modulu aciksa ve kullanici gorebiliyorsa menu Insan Kaynaklari Yonetimi'ni acar.
        data['hr_open']=bool(ik_acik)  # A-261: modul acikken bos Egitim ve Zimmet sayfalarinin yerini modul ekranlari alir
        data['hr_available']=ik_acik and insan_kaynaklari.yetkili(roles)
        return protected(jsonify(data))
    def studio_identity_check():
        # Yalniz Nginx auth_request icin: 204 + imzali kimlik, 401 oturum yok, 403 modul yetkisi yok.
        roles=access()
        if roles is None:abort(401)
        if route_status(roles,app_id=studio_identity.APP_ID)!=200:abort(403)
        response=protected(make_response('',204))
        response.headers[studio_identity.HEADER]=studio_identity.sign(studio_secret,session['sub'],people_mount.gorunen_ad(session),'portal-admin' in roles)
        return response
    def studio_people():
        # A-285: studyo sayfasi kisi secimi icin tarayicidan sorar; oturum ve modul yetkisi kimlik ucuyla aynidir.
        roles=access()
        if roles is None:abort(401)
        if route_status(roles,app_id=studio_identity.APP_ID)!=200:abort(403)
        liste=app.extensions.get('aidexa_kisi_listesi')
        if not liste:abort(503)
        try:data=liste(session['sub'])
        except Exception:abort(503)
        return protected(jsonify(data))
    def current_weather():
        if access() is None:abort(401)
        return protected(jsonify(weather.get()))
    def asset(filename):
        target=ROOT/'assets'/filename
        if target.suffix.lower() not in {'.svg','.png','.webp','.jpg','.jpeg','.ico','.woff2'}:abort(404)
        if not target.resolve().is_relative_to((ROOT/'assets').resolve()) or target.is_symlink():abort(404)
        return send_from_directory(ROOT/'assets',filename)
    def css():return send_from_directory(ROOT,'ui.css')
    def js():return send_from_directory(ROOT,'portal.js')
    def v10css():return send_from_directory(ROOT,'v10.css')
    # EXA-99: stüdyo kabuğu tek kaynaktan yüklenir (kullanıcı kararı 20.12.2026, B seçeneği).
    def studio_shell():return send_from_directory(ROOT,'studio-shell.js')
    def aidx_icons():return send_from_directory(ICONS_DIR,'aidx-icons.js')
    # KAR-051: sabit logo, "Anlami ?" penceresi ve "Ana Sayfaya don" dugmesi; butun moduller ayni dosyalari yukler.
    def marka(filename):
        if filename not in MARKA_DOSYALARI:abort(404)
        if filename=='kilavuz.json' and app.extensions.get('aidexa_filo'):return {**json.loads((ROOT/'marka'/filename).read_text(encoding='utf-8')),'/filo':filo.KILAVUZ}  # EXA-144: kapalı modülün kılavuzu görünmez
        return send_from_directory(ROOT/'marka',filename)
    def vendor(filename):
        # Yalniz Bootstrap dosyalari (ui/vendor ile ayni); baska yol 404.
        if filename not in {'bootstrap.min.css','bootstrap.bundle.min.js'}:abort(404)
        return send_from_directory(ROOT/'vendor',filename)
    if 'panel' not in app.view_functions:raise RuntimeError('Existing panel endpoint not found')
    # Exact unpublished application routes only. Do not replace existing endpoints.
    existing={rule.rule for rule in app.url_map.iter_rules()}
    planned={'/panel/<group>', '/portal-v127/context', '/portal-v127/studyo-kisiler', '/portal-v127/weather', '/portal-v127/assets/<path:filename>', '/portal-v127/ui.css', '/portal-v127/portal.js', '/portal-v127/v10.css', '/portal-v127/studio-shell.js', '/portal-v127/aidx-icons.js', '/portal-v127/vendor/<path:filename>', '/portal-v127/marka/<path:filename>', page_paths.ANASAYFA, page_paths.ANASAYFA.lower()} | page_paths.catalog_paths(CATALOG) | {page_paths.NOTICES}
    conflicts=existing.intersection(planned)
    if conflicts:raise RuntimeError('Application routes already exist: '+', '.join(sorted(conflicts)))
    # KAR-051: ana sayfanin adresi /Anasayfa. Adres Nginx'te acilinca AIDEXA_ANASAYFA_ACIK=1 ile /panel oraya yonlenir; anahtar yokken /panel eskisi gibi acilir.
    ana_acik=os.environ.get('AIDEXA_ANASAYFA_ACIK','')=='1'
    def ana_yonlendir():
        q=request.query_string.decode('latin-1')
        return protected(redirect(page_paths.ANASAYFA+('?'+q if q else ''),302))
    app.view_functions['panel']=ana_yonlendir if ana_acik else page
    app.add_url_rule(page_paths.ANASAYFA,'portal_v127_anasayfa',page)
    app.add_url_rule(page_paths.ANASAYFA.lower(),'portal_v127_anasayfa_kucuk',ana_yonlendir)
    # EXA-74 (T-26): Belge Koçan kendi sayfalarını kaydeder (tam sayfa, prototip birebir). Demo veri canlıya
    # aktarılmaz: AIDEXA_BELGE_KOCAN_ACIK=1 olmadıkça kök ve 8 menü grubu bugünkü portal sayfasını gösterir,
    # diğer modül adresleri Türkçe 404 verir (Aşama 2 / EXA-114'te açılır). Yetki denetimi her durumda önce yapılır.
    bky_acik=os.environ.get('AIDEXA_BELGE_KOCAN_ACIK','')=='1'
    def bky_guard():
        from werkzeug.exceptions import Forbidden, ServiceUnavailable
        try:roles=access()
        except Forbidden:return html_status(403,portal_denied=True)
        except ServiceUnavailable:return html_status(503)
        status=route_status(roles,app_id=belge_kocan.APP_ID)
        if status==302:return redirect('/giris')
        if status!=200:return html_status(status)
        return None
    # EXA-121: Insan Kaynaklari Yonetimi (onaylanan prototip, ornek veri isaretli). Yetki her durumda once denetlenir.
    ik_acik=os.environ.get('AIDEXA_IK_ACIK','')=='1'
    def ik_guard(kisisel=False):
        from werkzeug.exceptions import Forbidden, ServiceUnavailable
        try:roles=access()
        except Forbidden:return html_status(403,portal_denied=True)
        except ServiceUnavailable:return html_status(503)
        if roles is None:return redirect('/giris')
        return None if kisisel or insan_kaynaklari.yetkili(roles) else html_status(403)
    # Benim Sayfam (/benim-sayfam) butun personele aciktir: yalniz o ekranin dosyalari icin IK yetkisi aranmaz.
    insan_kaynaklari.register(app,ik_guard,acik=ik_acik,bulunamadi=lambda:html_status(404),kisisel_guard=lambda:ik_guard(kisisel=True),
                              izin=lambda:(lambda k:k.adresler() if k else None)(karar()),yasak=lambda:html_status(403))
    bky_app=next(a for g in CATALOG for a in g['apps'] if a['id']==belge_kocan.APP_ID)
    # EXA-114: gerçek kayıtlı ekranlar açıkken örnek verili prototip sunulmaz.
    if os.environ.get(belge_stok.ANAHTAR,'')=='1':
        belge_stok.kaydet(app,bky_guard,lambda sayfa:protected(make_response(sayfa)),lambda:html_status(404),{s['path'] for s in bky_app['workspace']['sections']})
        app.add_url_rule(belge_stok.VARLIK+'<ad>','portal_v127_belge_stok',lambda ad:modul_varlik(belge_stok,ad))
    else:belge_kocan.register(app,bky_guard,acik=bky_acik,
                         kapali_sayfa=lambda:app_page(belge_kocan.APP_ID),bulunamadi=lambda:html_status(404),
                         menu_gruplari={s['path'] for s in bky_app['workspace']['sections']})
    for g in CATALOG:
        for a in g['apps']:
            if a['id']==belge_kocan.APP_ID:continue
            route=page_paths.app_path(a)
            # Adresi ilk alt menusuyle ayni olan uygulamada (path) kok kural asagidaki alt menu kuralidir.
            if 'path' not in a:app.add_url_rule(route,'portal_v127_app_'+a['slug'],app_page,defaults={'app_id':a['id']})
            # A-69 eki: alt menu adresleri ayni sayfayi, ayni yetki denetimiyle acar; alt ekrani portal.js secer.
            for s in a['workspace']['sections']:
                app.add_url_rule(page_paths.section_path(a,s),'portal_v127_app_'+a['slug']+'_'+s['path'],app_page,defaults={'app_id':a['id'],'bolum':s['path']})
        if g.get('single'):continue
        app.add_url_rule(page_paths.group_path(g),'portal_v127_group_'+g['id'],group_page,defaults={'group':g['id']})
        # A-69 ek 2: eski uzun modul adresi kisa adrese yonlenir.
        app.add_url_rule('/'+g['id'],'portal_v127_group_old_'+g['id'],old_group,defaults={'group':g['id']})
    app.add_url_rule('/panel/<group>','portal_v127_group',old_group)
    app.add_url_rule(page_paths.NOTICES,'portal_v127_notices',page)
    app.add_url_rule('/portal-v127/context','portal_v127_context',context)
    if studio_secret:app.add_url_rule('/portal-v127/studyo-kimlik','portal_v127_studio_identity',studio_identity_check);app.add_url_rule('/portal-v127/studyo-kisiler','portal_v127_studio_people',studio_people)
    app.add_url_rule('/portal-v127/weather','portal_v127_weather',current_weather)
    app.add_url_rule('/portal-v127/assets/<path:filename>','portal_v127_asset',asset)
    app.add_url_rule('/portal-v127/ui.css','portal_v127_css',css)
    app.add_url_rule('/portal-v127/portal.js','portal_v127_js',js)
    app.add_url_rule('/portal-v127/v10.css','portal_v127_v10css',v10css)
    app.add_url_rule('/portal-v127/studio-shell.js','portal_v127_studio_shell',studio_shell)
    app.add_url_rule('/portal-v127/aidx-icons.js','portal_v127_aidx_icons',aidx_icons)
    app.add_url_rule('/portal-v127/vendor/<path:filename>','portal_v127_vendor',vendor)
    app.add_url_rule('/portal-v127/marka/<path:filename>','portal_v127_marka',marka)
    app.add_url_rule(page_paths.ISG_PAGE,'portal_v127_isg',isg_page)
    app.add_url_rule(filo.VARLIK+'<ad>','portal_v127_filo',filo_varlik)
    if gp_acik:app.add_url_rule(giyim_performans.VARLIK+'<ad>','portal_v127_giyim_performans',giyim_varlik)
    if ar_acik:app.add_url_rule(arsiv.VARLIK+'<ad>','portal_v127_arsiv',arsiv_varlik)
    if dk_acik:app.add_url_rule(dokumantasyon.VARLIK+'<ad>','portal_v127_dokumantasyon',dokuman_varlik)
    if sb_acik:app.add_url_rule(sartli_bagis.VARLIK+'<ad>','portal_v127_sartli_bagis',sartli_varlik)
