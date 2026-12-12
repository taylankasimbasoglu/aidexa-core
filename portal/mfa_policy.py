"""Rol bazli MFA politikasi (karar A-08): saf mantik, Flask/ag/DB bagimliligi yok.

Varsayilan: yalniz yonetici rolu (portal-admin) MFA ister; diger tum roller kapali.
portal-admin kilitlidir: yonetici ekranlari her zaman MFA (ACR) ister, bu kural politikadan bagimsizdir.
"""

import re
import time

# A-21: yonetici ekranlari icin MFA tazelik penceresi (auth_time'dan bu yana en cok 15 dk).
# Ayni deger aidexa_people/domain.py icinde de tanimlidir (paket bagimsizligi icin); test esitligi dogrular.
ADMIN_MFA_MAX_AGE = 900

LOCKED_ON = frozenset({'portal-admin'})
DEFAULT_REQUIRED = frozenset({'portal-admin'})

PROCEED = 'proceed'   # giris devam eder
RETRY = 'retry'       # bir kez MFA ile yeniden kimlik dogrulama istenir
FAIL = 'fail'         # Keycloak MFA ACR dondurmedi: acik hata sayfasi


def effective_required(stored_required):
    """Kayitli 'zorunlu' roller kumesi + kilitli roller. Kayit yoksa varsayilan."""
    return frozenset(stored_required or ()) | LOCKED_ON


def stepup_decision(roles, token_acr, required_roles, expected_acr, attempt):
    """Giris sonrasi karar.

    roles          : dogrulanmis (introspect) kullanici rolleri
    token_acr      : dogrulanmis token'daki acr
    required_roles : MFA zorunlu roller (effective_required)
    expected_acr   : AIDEXA_ADMIN_ACR (orn. 'aidexa-mfa')
    attempt        : bu giris denemesinde MFA yukseltmesi kac kez istendi (dongu korumasi)
    """
    if not expected_acr:
        return FAIL  # yapilandirma eksik: kapali basarisiz
    needed = set(roles or ()) & set(required_roles)
    if not needed:
        return PROCEED
    if token_acr == expected_acr:
        return PROCEED
    return FAIL if attempt >= 1 else RETRY


# A-21: yeniden dogrulamaya izin verilen yonetici SAYFA yollari (API ve dosya istekleri degil).
_ADMIN_PAGE = re.compile(r'/(admin|panel/people-v1/admin/(ui|[a-z]+-ui))')


def admin_page_path(path):
    """True yalniz izin listesindeki yonetici sayfa yolu icin (sorgu/parca/ek dizin yok)."""
    return isinstance(path, str) and len(path) <= 128 and _ADMIN_PAGE.fullmatch(path) is not None


def safe_admin_next(value):
    """Yeniden dogrulama sonrasi donulecek yol: ayni kaynak, '/' ile baslar, '//' yok, izin listesinde."""
    if not isinstance(value, str) or not value.startswith('/') or value.startswith('//'):
        return None
    return value if admin_page_path(value) else None


def admin_claims_state(claims, expected_acr, sub, now=None):
    """Yonetici talepleri (introspection) durumu: 'ok' | 'reverify' | 'deny'.

    'reverify': token aktif ve dogru kullanici, ama acr beklenen degil veya auth_time yok/eski (> ADMIN_MFA_MAX_AGE).
    'deny': yapilandirma yok, token aktif degil veya kullanici uyusmuyor (yeniden dogrulama cozmez).
    """
    now = time.time() if now is None else now
    if not expected_acr or not isinstance(claims, dict) or claims.get('active') is not True:
        return 'deny'
    if not isinstance(sub, str) or not sub or claims.get('sub') != sub:
        return 'deny'
    t = claims.get('auth_time')
    fresh = type(t) in (int, float) and 0 <= now - t <= ADMIN_MFA_MAX_AGE
    return 'ok' if claims.get('acr') == expected_acr and fresh else 'reverify'
