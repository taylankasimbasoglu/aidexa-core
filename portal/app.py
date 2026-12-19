import os
import secrets
import time
import requests

from datetime import timedelta
from pathlib import Path
from urllib.parse import urlencode, urlsplit

from flask import (
    Flask, session, request, redirect,
    render_template, abort, send_from_directory
)

import envconfig
import aidx_icons
import mfa_policy
import page_paths
from flask_session import Session
from cachelib.file import FileSystemCache
from authlib.integrations.base_client import MismatchingStateError
from authlib.integrations.flask_client import OAuth

BASE = Path(__file__).parent
ISSUER = os.environ["OIDC_ISSUER"]
CLIENT = os.environ["OIDC_CLIENT_ID"]
SECRET = os.environ["OIDC_CLIENT_SECRET"]
_issuer = urlsplit(ISSUER)
_issuer_origin = _issuer.scheme + "://" + _issuer.netloc
_form_action = "'self'" if _issuer_origin == envconfig.public_origin() else "'self' " + _issuer_origin
APP_CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
    "connect-src 'self'; font-src 'self'; base-uri 'none'; frame-ancestors 'none'; "
    "form-action " + _form_action + "; object-src 'none'"
)
CALLBACK = os.environ["OIDC_REDIRECT_URI"]
LOGOUT_URI = os.environ["OIDC_POST_LOGOUT_REDIRECT_URI"]

app = Flask(
    __name__,
    static_folder=None,
    template_folder=str(BASE)
)
app.jinja_env.globals['aidx_icon'] = aidx_icons.icon_markup  # EXA-61 / DS-04: merkezi simge sözlüğü

app.config.update(
    SECRET_KEY=os.environ["PORTAL_SECRET_KEY"],
    TRUSTED_HOSTS=envconfig.trusted_hosts(),
    SESSION_TYPE="cachelib",
    SESSION_CACHELIB=FileSystemCache(
        cache_dir="/sessions",
        threshold=500,
        mode=0o600
    ),
    SESSION_COOKIE_NAME="__Host-aidexa-portal",
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_PATH="/",
    SESSION_PERMANENT=True,
    # Varsayilan 120 dk KAYAN sure (her istekte uzar); gercek deger yonetim panelinden gelir (security.mount, before_request).
    PERMANENT_SESSION_LIFETIME=timedelta(minutes=120),
    SESSION_REFRESH_EACH_REQUEST=True,
    MAX_CONTENT_LENGTH=16384
)

Session(app)

oauth = OAuth(app)

oauth.register(
    name="keycloak",
    client_id=CLIENT,
    client_secret=SECRET,
    server_metadata_url=(
        ISSUER + "/.well-known/openid-configuration"
    ),
    client_kwargs={
        "scope": "openid profile",
        "code_challenge_method": "S256",
        "token_endpoint_auth_method": "client_secret_basic"
    }
)

CATEGORIES = {
    "01": ("Küresel Araştırma ve Kaynak Geliştirme",
           "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20 M2 12h20 M12 2c-6 6-6 14 0 20 M12 2c6 6 6 14 0 20"),
    "02": ("Proje ve Kurumsal Gelişim",
           "M3 6h6l2 3h10v12H3z M7 13h10 M7 17h6"),
    "03": ("Sosyal Yardım Hizmetleri",
           "M12 21L3 12C-2 4 8 1 12 7c4-6 14-3 9 5z"),
    "04": ("Giyim Yardımı ve Mağaza Operasyonları",
           "M8 3l4 3 4-3 6 5-3 5-3-2v10H8V11l-3 2-3-5z"),
    "05": ("Kurumsal Uyum, Kalite ve Denetim",
           "M12 2l9 4v6c0 5-5 9-9 10-4-1-9-5-9-10V6z M8 12l3 3 5-6"),
    "06": ("Kurumsal Bilgi, Belge ve Arşiv Yönetimi",
           "M5 2h9l5 5v15H5z M14 2v6h5 M8 12h8 M8 16h8"),
    "07": ("İdari İşler ve Kurumsal Varlık Yönetimi",
           "M3 22V8l9-6 9 6v14z M9 22v-7h6v7 M7 10h2 M15 10h2"),
    "08": ("Afet, Acil Durum ve Sağlık Operasyonları",
           "M5 18v-6a7 7 0 0 1 14 0v6 M3 18h18v4H3z M12 2v2 M3 5l2 2 M21 5l-2 2"),
    "09": ("Eğitim ve Kurumsal Yetkinlik Geliştirme",
           "M2 8l10-5 10 5-10 5z M6 10v7l6 4 6-4v-7 M22 8v9"),
    "10": ("Mali İşler, Bağış ve Finansal Kontrol",
           "M3 5h18v16H3z M3 10h18 M16 13h5v5h-5z")
}

PROJECTS = []

for line in (BASE / "catalog.txt").read_text().splitlines():
    code, slug, route, name = line.split("|")

    PROJECTS.append({
        "code": code,
        "category": code[:2],
        "name": name,
        "route": "/" + route,
        "role": "access-" + slug
    })

assert len(PROJECTS) == 29
assert len({p["route"] for p in PROJECTS}) == 29
assert len({p["role"] for p in PROJECTS}) == 29


def landing_path():
    """Post-login landing. /panel unless an optional module (personnel) sets POST_LOGIN_LANDING."""
    return app.config.get("POST_LOGIN_LANDING") or "/panel"


def page(view, **kwargs):
    return render_template("portal.html", view=view, **kwargs)


@app.after_request
def security_headers(response):

    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "same-origin"

    if not (page_paths.people_path(request.path) and response.headers.get("Content-Security-Policy")):
        response.headers["Content-Security-Policy"] = APP_CSP

    return response


@app.get("/saglik")
def health():
    return {"status": "ok", "projects": len(PROJECTS)}


@app.get("/portal.css")
def stylesheet():
    return send_from_directory(BASE, "portal.css")


@app.get("/")
@app.get("/giris")
def login_page():

    if session.get("sub"):
        return redirect(landing_path())

    return redirect("/giris/baslat")


@app.get("/giris/baslat")
def start_login():

    stepup = app.extensions.get("aidexa_mfa_stepup_v1")
    mfa_retry = bool(stepup) and request.args.get("mfa") == "1"
    login_next = mfa_policy.safe_admin_next(request.args.get("next"))

    session.clear()

    if login_next:
        # Oturumsuz acilan yonetici sayfasi: giris bitince oraya donulur (yalniz izin listesindeki yollar).
        session["login_next"] = login_next

    extra = {}
    if mfa_retry:
        # Dongu korumasi: bu denemede MFA zaten bir kez istendi; callback ikinci kez yonlendirmez.
        session["mfa_attempt"] = 1
        extra["acr_values"] = stepup["acr"]

    try:
        return oauth.keycloak.authorize_redirect(
            CALLBACK,
            nonce=secrets.token_urlsafe(32),
            **extra
        )
    except Exception:
        return page(
            "error",
            message="Kimlik doğrulama servisine ulaşılamadı."
        ), 503


@app.get("/giris/yeniden-dogrula")
def reverify_login():
    """A-21: yonetici ekrani icin MFA'yi yenile. Yalniz portal-access+portal-admin sahibi, yalniz izinli yonetici sayfa yollari.
    acr_values (beklenen MFA seviyesi) + max_age=0 (Keycloak kimligi yeniden sorar, auth_time yenilenir, OTP istenir).
    Oturum TEMIZLENMEZ (authlib state/nonce ayni oturumda tutulur); donus yolu ve tek seferlik bayrak oturumdadir."""
    target = mfa_policy.safe_admin_next(request.args.get("next"))
    if not target:
        return page("error", message="Geçersiz yönlendirme isteği."), 400

    acr = os.environ.get("AIDEXA_ADMIN_ACR", "")
    identity = app.extensions.get("aidexa_identity_v1")
    if not acr or not identity:
        abort(404)

    if not session.get("sub") or not session.get("access_token"):
        return redirect("/giris")

    try:
        roles = identity["roles"]()
    except Exception:
        return page(
            "error",
            message="Erişim yetkileri doğrulanamadı."
        ), 503

    if roles is None:
        session.clear()
        return redirect("/giris")

    if not {"portal-access", "portal-admin"} <= set(roles):
        return page(
            "denied",
            name=session.get("name"),
            csrf=session.get("csrf")
        ), 403

    session["reverify"] = {"next": target, "sub": session["sub"]}
    session.pop("reverify_done", None)

    try:
        return oauth.keycloak.authorize_redirect(
            CALLBACK,
            nonce=secrets.token_urlsafe(32),
            acr_values=acr,
            max_age=0
        )
    except Exception:
        session.pop("reverify", None)
        return page(
            "error",
            message="Kimlik doğrulama servisine ulaşılamadı."
        ), 503


@app.get("/giris/dogrula")
def callback():

    if not request.args.get("code") or not request.args.get("state"):
        return page(
            "error",
            message="Geçersiz giriş isteği."
        ), 400

    mfa_attempt = session.get("mfa_attempt", 0)
    reverify = session.get("reverify")
    reverify_next = None
    login_next = mfa_policy.safe_admin_next(session.get("login_next"))
    if isinstance(reverify, dict):
        reverify_next = mfa_policy.safe_admin_next(reverify.get("next"))
        # Yeniden dogrulamada MFA yukseltmesi bir kez daha 'retry' dongusune girmez.
        mfa_attempt = 1

    try:

        token = oauth.keycloak.authorize_access_token()
        user = token.get("userinfo")

        if not user or not user.get("sub"):
            raise ValueError("Missing verified identity")

        if not token.get("access_token"):
            raise ValueError("Missing access token")

        previous_sub = reverify.get("sub") if isinstance(reverify, dict) else None

        session.clear()

        session["sub"] = user["sub"]

        session["name"] = (
            user.get("name")
            or user.get("preferred_username")
            or "Kullanıcı"
        )

        session["access_token"] = token["access_token"]
        # A-11: Keycloak cikisinda id_token_hint gonderilebilsin diye (yalniz sunucu tarafli oturumda).
        if token.get("id_token"):
            session["id_token"] = token["id_token"]
        # A-13: refresh token yalniz sunucu tarafli oturumda tutulur, tarayiciya gitmez.
        if token.get("refresh_token"):
            session["refresh_token"] = token["refresh_token"]
        session["csrf"] = secrets.token_urlsafe(32)

        app.session_interface.regenerate(session)

        stepup = app.extensions.get("aidexa_mfa_stepup_v1")
        if stepup:
            outcome = stepup["decide"](mfa_attempt)
            if outcome == "retry":
                session.clear()
                return redirect("/giris/baslat?mfa=1" + ("&next=" + login_next if login_next else ""))
            if outcome == "unavailable":
                session.clear()
                return page(
                    "error",
                    message="Erişim yetkileri doğrulanamadı."
                ), 503
            if outcome != "proceed":
                session.clear()
                return page(
                    "error",
                    message="İki adımlı doğrulama (MFA) tamamlanamadı. "
                            "Rolünüz için MFA gerekiyor; lütfen doğrulama uygulamanızdaki 6 haneli kodla yeniden giriş yapın. "
                            "Sorun sürerse yöneticinizle iletişime geçin."
                ), 403

        if reverify_next and previous_sub == user["sub"]:
            # A-21: yeniden dogrulama tamam; ayni kullanici ise yonetici sayfasina don. Bayrak dongu korumasi icindir.
            session["reverify_done"] = time.time()
            return redirect(reverify_next)

        # Yetki burada verilmez: yonetici sayfasi rol ve MFA kontrolunu her istekte kendisi yapar.
        return redirect(login_next or landing_path())

    except MismatchingStateError:
        # Acik kalmis eski giris sekmesi: Keycloak sayfasi baska sekmedeki girisi gorup kendiliginden buraya doner,
        # ama state'i bu oturumda yoktur. Donus reddedilir (token alinmaz); mevcut oturum ya da baska sekmede
        # suren MFA adimi SILINMEZ. Panel, oturumun yetkisini kendisi yeniden dogrular.
        app.logger.warning("Giris donusu reddedildi: state bu oturumda yok (mevcut oturum korundu)")

        if session.get("sub") and session.get("access_token"):
            return redirect(landing_path())

        return page(
            "error",
            message="Bu giriş sayfasının süresi dolmuş. Başka bir sekmede giriş yapıyorsanız oradan devam edin."
        ), 400

    except Exception:

        session.clear()

        return page(
            "error",
            message="Giriş doğrulanamadı. Yeniden giriş yapınız."
        ), 400


def verified_roles():

    response = requests.post(
        ISSUER + "/protocol/openid-connect/token/introspect",
        auth=(CLIENT, SECRET),
        data={"token": session["access_token"]},
        timeout=(5, 10),
        allow_redirects=False
    )

    response.raise_for_status()

    data = response.json()

    if data.get("active") is not True:
        return None

    if data.get("sub") != session["sub"]:
        return None

    if (data.get("client_id") or data.get("azp")) != CLIENT:
        return None

    if data.get("iss", ISSUER) != ISSUER:
        return None

    roles = data.get("realm_access", {}).get("roles", [])

    return set(roles)


@app.get("/panel")
def panel():

    if not session.get("sub") or not session.get("access_token"):
        return redirect("/giris")

    try:
        roles = verified_roles()
    except Exception:
        return page(
            "error",
            message="Erişim yetkileri doğrulanamadı."
        ), 503

    if roles is None:
        session.clear()
        return redirect("/giris")

    if "portal-access" not in roles:
        return page(
            "denied",
            name=session["name"],
            csrf=session["csrf"]
        ), 403

    allowed = [
        project for project in PROJECTS
        if project["role"] in roles
    ]

    groups = []

    for code, category in CATEGORIES.items():

        projects = [
            p for p in allowed
            if p["category"] == code
        ]

        if projects:
            groups.append({
                "name": category[0],
                "icon": category[1],
                "projects": projects
            })

    return page(
        "panel",
        name=session["name"],
        groups=groups,
        count=len(allowed),
        csrf=session["csrf"]
    )


@app.post("/cikis")
def logout():

    csrf = request.form.get("csrf", "")
    expected = session.get("csrf", "")

    if not expected or not secrets.compare_digest(csrf, expected):
        abort(403)

    # A-11: id_token session.clear() oncesinde okunur; Keycloak'in kendi onay sayfasi cikmasin.
    id_token = session.get("id_token")

    session.clear()

    params = {
        "client_id": CLIENT,
        "post_logout_redirect_uri": LOGOUT_URI
    }
    if id_token:
        params["id_token_hint"] = id_token

    return redirect(
        ISSUER + "/protocol/openid-connect/logout?"
        + urlencode(params)
    )


@app.get("/admin")
def administration():
    abort(404)


@app.get("/aidexa-logo.png")
def branding_asset_0():
    return send_from_directory(BASE, "aidexa-logo.png", mimetype="image/png")


@app.get("/favicon.png")
def branding_asset_1():
    return send_from_directory(BASE, "favicon.png", mimetype="image/png")


@app.get("/favicon.ico")
def branding_asset_2():
    return send_from_directory(BASE, "favicon.ico", mimetype="image/x-icon")


@app.get("/apple-touch-icon.png")
def branding_asset_3():
    return send_from_directory(BASE, "apple-touch-icon.png", mimetype="image/png")
