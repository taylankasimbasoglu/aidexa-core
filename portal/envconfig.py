"""Ortama bagli degerler (host, origin, issuer, client). Yalniz standart kutuphane.

Ortam degiskeni yoksa varsayilanlar CANLI degerlerdir; canli davranis degismez.
Gecersiz deger acilista ValueError ile reddedilir (fail fast).
"""
import os, re
from urllib.parse import urlsplit

DEFAULT_ORIGIN = 'https://www.aidexacore.org.tr'
DEFAULT_ISSUER = 'https://www.aidexacore.org.tr/auth/realms/aidexa'
DEFAULT_CLIENT_ID = 'aidexa-portal'

_HOST = re.compile(r'(?=.{1,253}\Z)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)*\Z')
_SEGMENT = re.compile(r'[A-Za-z0-9._-]{1,64}\Z')


def _get(env, name):
    value = (env if env is not None else os.environ).get(name)
    if value is None or not value.strip():
        return None
    return value.strip()


def _host(value, label):
    if not isinstance(value, str) or '*' in value or not _HOST.match(value):
        raise ValueError('%s gecersiz: joker karakter, nokta ile baslama, port veya bos deger kabul edilmez' % label)
    return value


def validate_origin(value):
    """https://<host>; yol, sorgu, parca, kullanici bilgisi, port ve sondaki egik cizgi yok."""
    if not isinstance(value, str) or not value.startswith('https://'):
        raise ValueError('AIDEXA_PUBLIC_ORIGIN https:// ile baslamali')
    try:
        p = urlsplit(value)
        port = p.port
    except ValueError:
        raise ValueError('AIDEXA_PUBLIC_ORIGIN gecersiz') from None
    if p.scheme != 'https' or not p.hostname or p.username is not None or p.password is not None or port is not None \
            or p.path or p.query or p.fragment or '@' in value or value != 'https://' + p.hostname:
        raise ValueError('AIDEXA_PUBLIC_ORIGIN yalniz https://<host> olmali (yol, sorgu, kullanici bilgisi, port yok)')
    _host(p.hostname, 'AIDEXA_PUBLIC_ORIGIN host')
    return value


def validate_issuer(value):
    if not isinstance(value, str) or not value.startswith('https://'):
        raise ValueError('OIDC_ISSUER https:// ile baslamali')
    try:
        p = urlsplit(value)
        p.port
    except ValueError:
        raise ValueError('OIDC_ISSUER gecersiz') from None
    if not p.hostname or p.username is not None or p.password is not None or p.query or p.fragment or value.endswith('/'):
        raise ValueError('OIDC_ISSUER gecersiz (kullanici bilgisi, sorgu, parca veya sondaki / yok)')
    m = re.fullmatch(r'(?:/[^/]+)*/realms/([^/]+)', p.path)
    if not m or not _SEGMENT.match(m.group(1)):
        raise ValueError('OIDC_ISSUER .../realms/<realm> ile bitmeli')
    return value


def validate_client_id(value):
    if not isinstance(value, str) or not _SEGMENT.match(value):
        raise ValueError('OIDC_CLIENT_ID gecersiz')
    return value


def public_origin(env=None):
    return validate_origin(_get(env, 'AIDEXA_PUBLIC_ORIGIN') or DEFAULT_ORIGIN)


def trusted_hosts(env=None):
    """AIDEXA_TRUSTED_HOSTS (virgullu). Yoksa public origin'in hostu. Origin hostu listede olmali."""
    origin_host = urlsplit(public_origin(env)).hostname
    raw = _get(env, 'AIDEXA_TRUSTED_HOSTS')
    if raw is None:
        return [origin_host]
    hosts = [h.strip() for h in raw.split(',')]
    if not hosts or any(not h for h in hosts):
        raise ValueError('AIDEXA_TRUSTED_HOSTS bos oge iceremez')
    hosts = [_host(h, 'AIDEXA_TRUSTED_HOSTS ogesi') for h in hosts]
    if origin_host not in hosts:
        raise ValueError('AIDEXA_PUBLIC_ORIGIN hostu AIDEXA_TRUSTED_HOSTS icinde olmali')
    return hosts


def oidc_issuer(env=None):
    return validate_issuer(_get(env, 'OIDC_ISSUER') or DEFAULT_ISSUER)


def oidc_client_id(env=None):
    return validate_client_id(_get(env, 'OIDC_CLIENT_ID') or DEFAULT_CLIENT_ID)


def oidc_realm(env=None):
    return urlsplit(oidc_issuer(env)).path.rsplit('/', 1)[1]


def mfa_stepup_enabled(env=None):
    """AIDEXA_MFA_STEPUP_ENABLED: giriste rol bazli MFA yukseltmesi. Varsayilan KAPALI.

    Yalniz 1/true/yes/on (acik) ve 0/false/no/off (kapali) kabul edilir; baska deger acilista reddedilir.
    Yonetici ekranlarinin kendi ACR sarti bu bayraktan bagimsizdir.
    """
    raw = _get(env, 'AIDEXA_MFA_STEPUP_ENABLED')
    if raw is None:
        return False
    value = raw.lower()
    if value in ('1', 'true', 'yes', 'on'):
        return True
    if value in ('0', 'false', 'no', 'off'):
        return False
    raise ValueError('AIDEXA_MFA_STEPUP_ENABLED yalniz 1/0 (true/false) olabilir')


def admin_enabled(env=None):
    """AIDEXA_ADMIN_ENABLED: yonetici (IK) servisini acar. Varsayilan KAPALI.

    Yalniz 1/true/yes/on (acik) ve 0/false/no/off/bos (kapali) kabul edilir; baska deger acilista reddedilir.
    """
    raw = _get(env, 'AIDEXA_ADMIN_ENABLED')
    if raw is None:
        return False
    value = raw.lower()
    if value in ('1', 'true', 'yes', 'on'):
        return True
    if value in ('0', 'false', 'no', 'off'):
        return False
    raise ValueError('AIDEXA_ADMIN_ENABLED yalniz 1/0 (true/false) olabilir')
