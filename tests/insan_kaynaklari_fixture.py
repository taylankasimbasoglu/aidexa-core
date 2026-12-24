"""EXA-121 · İnsan Kaynakları Yönetimi testleri için sentetik düzen; Belge Koçan düzenini yeniden kullanır."""
import os

import belge_kocan_fixture as bky

ROOT, BASE, CHROME, CSP, handler = bky.ROOT, bky.BASE, bky.CHROME, bky.CSP, bky.handler
YONETICI = {'portal-access', 'portal-admin'}


def make_app(roles, acik=True):
    if acik:
        os.environ['AIDEXA_IK_ACIK'] = '1'
    else:
        os.environ.pop('AIDEXA_IK_ACIK', None)
    return bky.make_app(roles, acik=False)
