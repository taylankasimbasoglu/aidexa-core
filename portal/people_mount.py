"""Optional personnel module mount (aidexa_people). Feature flag: AIDEXA_PEOPLE_DSN.
Without the DSN nothing is imported or registered and the portal behaves as before.
The DSN is never logged, printed or placed in an exception message."""
import os, threading, time

AD_SURESI=30  # saniye; İK adı düzeltince üst çubuk en geç bu sürede yenilenir
AD_SINIRI=5000


def make_kart_adi(store,clock=time.monotonic):
    """A-278: kişinin personel kartındaki adı; kartı yoksa ya da okunamıyorsa None (çağıran giriş hesabındaki adı gösterir).
    Yalnız gösterim içindir, yetki kararı değildir. Okuma hatası da kısa süre tutulur: veritabanı kapalıyken sayfalar beklemez."""
    kayit,kilit={},threading.Lock()
    def kart_adi(sub):
        simdi=clock()
        with kilit:
            v=kayit.get(sub)
            if v and v[0]>simdi:return v[1]
        try:
            with store.tx() as c:p=c.execute('SELECT first_name,last_name FROM aidexa_people.person WHERE subject=%s',(sub,)).fetchone()
            ad=' '.join(' '.join((p['first_name'] or '',p['last_name'] or '')).split()) if p else ''
        except Exception:ad=''
        with kilit:
            if len(kayit)>=AD_SINIRI:kayit.clear()
            kayit[sub]=(clock()+AD_SURESI,ad or None)
        return ad or None
    return kart_adi


def gorunen_ad(session,varsayilan=None):
    """Oturumdaki kişinin ekranda görünen adı (A-278): önce personel kartı, yoksa giriş hesabı."""
    from flask import current_app, has_app_context
    oku=current_app.extensions.get('aidexa_kart_adi') if has_app_context() else None
    sub=session.get('sub')
    return (oku(sub) if oku and sub else None) or session.get('name') or varsayilan


def make_subject_exists(directory):
    """Exact subject lookup against the trusted Keycloak directory (admin_backend.Keycloak).
    No directory configured -> always False (deny). Directory errors propagate: the people API turns
    them into 503, which also denies. Never returns True without a verified exact match."""
    def subject_exists(sub):
        if directory is None:return False
        return directory.subject_exists(sub) is True
    return subject_exists


def make_directory_users(directory):
    """Listing callback for the personnel form (A-23): members of the managed Keycloak group as
    [{id,username,firstName,lastName}] only (no e-mail or other attributes, no service/federated accounts).
    No directory configured -> None (the API answers 503). Directory errors propagate (the API answers 502)."""
    if directory is None:return None
    def directory_users():
        return directory.directory_users()
    return directory_users


def mount_people(app,environ,*,directory=None):
    """Mount aidexa_people.api.register when environ has AIDEXA_PEOPLE_DSN. Returns True if mounted."""
    dsn=environ.get('AIDEXA_PEOPLE_DSN','')
    if not dsn:return False
    acr=environ.get('AIDEXA_ADMIN_ACR','')
    if not acr:raise RuntimeError('AIDEXA_ADMIN_ACR (MFA assurance) is required when AIDEXA_PEOPLE_DSN is set')
    identity=app.extensions.get('aidexa_identity_v1')
    if not identity:raise RuntimeError('Verified identity callbacks unavailable; security.mount must run first')
    import envconfig
    from aidexa_people.api import register
    from aidexa_people.db import Store
    try:
        from portal_backend import CATALOG
    except Exception:
        CATALOG=None
    store=Store(dsn)
    register(app,store,identity['roles'],identity['claims'],make_subject_exists(directory),acr,public_origin=envconfig.public_origin(environ),verified_directory_users=make_directory_users(directory),catalog=CATALOG)
    app.extensions['aidexa_kart_adi']=make_kart_adi(store)
    # A-14 (25.12.2026): giris sonrasi ve kok adres herkes icin /panel (Calisma Sayfam); Benim Sayfam sol menuden acilir.
    return True
