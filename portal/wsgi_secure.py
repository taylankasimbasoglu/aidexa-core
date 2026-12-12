"""Opt-in administration. No secret in image; default disabled."""
import json, os, ssl
from pathlib import Path
import app as legacy
from security import mount
from people_mount import mount_people

import envconfig
# Rol bazli MFA yukseltmesi (A-08): varsayilan KAPALI. Acikken AIDEXA_ADMIN_ACR zorunlu (ortam, gizli degil).
stepup_acr=None
if envconfig.mfa_stepup_enabled():
    stepup_acr=os.environ.get('AIDEXA_ADMIN_ACR','')
    if not stepup_acr:raise ValueError('AIDEXA_MFA_STEPUP_ENABLED=1 icin AIDEXA_ADMIN_ACR gerekli')

gateway=None
if os.environ.get('AIDEXA_ADMIN_ENABLED','0') == '1':
    from admin_backend import Keycloak, Store, Admin
    config=Path('/run/aidexa-admin')
    data=json.loads((config/'service.json').read_text())
    tls=ssl.create_default_context(cafile=str(config/'ca.crt'))
    tls.minimum_version=ssl.TLSVersion.TLSv1_2
    tls.load_cert_chain(str(config/'client.crt'),str(config/'client.key'))
    base=os.environ['AIDEXA_ADMIN_BASE']
    acr=os.environ['AIDEXA_ADMIN_ACR']
    if not acr:raise ValueError('MFA assurance is required')
    gateway=Keycloak(base,data['client_id'],data['client_secret'],data['managed_group_id'],data['managed_group_path'],tls_context=tls)
    app=mount(legacy,admin_service=Admin(gateway,Store('/var/lib/aidexa-portal-admin/admin.db')),expected_acr=acr,mfa_stepup_acr=stepup_acr)
else:
    app=mount(legacy,mfa_stepup_acr=stepup_acr)

# Optional personnel module: only when AIDEXA_PEOPLE_DSN is set (runtime, least-privileged role).
mount_people(app,os.environ,directory=gateway)
