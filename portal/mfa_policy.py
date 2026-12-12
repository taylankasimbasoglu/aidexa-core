"""Rol bazli MFA politikasi (karar A-08): saf mantik, Flask/ag/DB bagimliligi yok.

Varsayilan: yalniz yonetici rolu (portal-admin) MFA ister; diger tum roller kapali.
portal-admin kilitlidir: yonetici ekranlari her zaman MFA (ACR) ister, bu kural politikadan bagimsizdir.
"""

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
