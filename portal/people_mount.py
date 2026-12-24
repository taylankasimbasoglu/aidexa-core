"""Optional personnel module mount (aidexa_people). Feature flag: AIDEXA_PEOPLE_DSN.
Without the DSN nothing is imported or registered and the portal behaves as before.
The DSN is never logged, printed or placed in an exception message."""
import os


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
    register(app,Store(dsn),identity['roles'],identity['claims'],make_subject_exists(directory),acr,public_origin=envconfig.public_origin(environ),verified_directory_users=make_directory_users(directory),catalog=CATALOG)
    # A-14 (25.12.2026): giris sonrasi ve kok adres herkes icin /panel (Calisma Sayfam); Benim Sayfam sol menuden acilir.
    return True
