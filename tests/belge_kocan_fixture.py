"""EXA-74 · Belge Koçan Yönetimi testleri için sentetik düzen (gerçek HTTP/Keycloak/Postgres/canlı DSN yok).

Gerçek portal_backend.register ve gerçek belge_kocan modülü küçük bir Flask uygulamasına bağlanır; oturum ve roller
yalnız bu test düzeninde sentetiktir. Tarayıcı istekleri Playwright yönlendirmesiyle Flask test istemcisine gider,
böylece sunucunun verdiği güvenlik başlıkları (CSP) tarayıcıda aynen uygulanır.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORTAL = ROOT / 'portal'
BASE = 'https://portal.test'
CHROME = next((c for c in ('/usr/bin/chromium', '/usr/bin/google-chrome') if Path(c).exists()), '/usr/bin/chromium')
# app.py / security.py ile aynı kural (form-action 'self'); modül yollarında page_paths.own_csp uygulanır.
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; "
       "font-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'; object-src 'none'")

sys.path.insert(0, str(PORTAL))


def make_app(roles, acik=True):
    """roles: None (oturum yok) ya da rol kümesi. acik: AIDEXA_BELGE_KOCAN_ACIK anahtarı."""
    from flask import Flask, session, request
    if acik:
        os.environ['AIDEXA_BELGE_KOCAN_ACIK'] = '1'
    else:
        os.environ.pop('AIDEXA_BELGE_KOCAN_ACIK', None)
    import importlib
    import page_paths
    import portal_backend
    importlib.reload(portal_backend)
    app = Flask('bky_test', static_folder=None, template_folder=str(PORTAL))
    app.secret_key = 'yalniz-test-anahtari-0123456789'
    app.add_url_rule('/panel', 'panel', lambda: '')
    app.add_url_rule('/giris', 'giris', lambda: 'giris')

    @app.before_request
    def sentetik_oturum():
        if roles is not None:
            session['sub'] = 'sentetik'
            session['access_token'] = 'sentetik'
            session['csrf'] = 'csrf-test-token-0123456789abcdef'
            session['name'] = 'Sentetik Kullanıcı'

    @app.after_request
    def csp(response):
        response.headers['Content-Security-Policy'] = page_paths.own_csp(request.path, CSP)
        return response

    portal_backend.register(app, lambda: None if roles is None else set(roles))
    return app


def handler(app):
    client = app.test_client()

    def handle(route):
        url = route.request.url
        if not url.startswith(BASE):
            return route.fulfill(status=404, body='')  # dış adres yok (Google Fonts vb. kullanılmaz)
        r = client.get(url[len(BASE):], headers={'Host': 'portal.test'})
        headers = {k: v for k, v in r.headers.items() if k.lower() not in ('content-length',)}
        return route.fulfill(status=r.status_code, headers=headers, body=r.get_data())
    return handle


GRANTED = {'portal-access', 'access-serial-document-control'}
