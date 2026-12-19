"""Proje ve Oneri Studyosu (ayri uygulama) icin kisa omurlu imzali kimlik.

Nginx, /proje-studyosu altindaki her istekte once portala sorar (auth_request). Portal oturumu ve modul yetkisini
kendi kurallariyla denetler; gecerse imzali kimligi baslikta doner. Bicim: v1.<base64url JSON>.<base64url HMAC-SHA256>.
Sir (AIDEXA_STUDYO_SECRET) tanimli degilse uc hic kaydedilmez.
"""
import base64, hashlib, hmac, json, re, time

SECRET_ENV = 'AIDEXA_STUDYO_SECRET'
HEADER = 'X-Aidexa-Identity'
APP_ID = 'proje-studyosu'
LIFETIME = 60


def valid_secret(value):
    return isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_-]{43,128}', value) is not None


def _b64(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b'=').decode('ascii')


def clean_name(name):
    name = ''.join(ch if ch.isprintable() else ' ' for ch in name) if isinstance(name, str) else ''
    return ' '.join(name.split())[:200].strip() or 'Kullanıcı'


def sign(secret, sub, name, admin, now=None):
    if not valid_secret(secret):
        raise ValueError('Invalid studio secret')
    issued = int(time.time() if now is None else now)
    data = {'sub': sub, 'name': clean_name(name), 'admin': bool(admin), 'iat': issued, 'exp': issued + LIFETIME}
    body = 'v1.' + _b64(json.dumps(data, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
    return body + '.' + _b64(hmac.new(secret.encode('ascii'), body.encode('ascii'), hashlib.sha256).digest())
