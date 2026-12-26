"""EXA-121: okundu onayı, performans ve İSG bildirimi, İSG sağlık gözetimi ve birim vardiyası uçları (api.py kaydeder)."""
from flask import request
from .ik_bildirim import IkBildirim
from .isg_saglik import IsgSaglik
from .okundu import Okundu
from .vardiya import BirimVardiya


def dosya(app, ad, bicim, veri):
    r = app.response_class(veri, mimetype=bicim); r.headers.set('Content-Disposition', 'attachment', filename=ad)
    r.headers['Content-Security-Policy'] = "default-src 'none'; sandbox"; return r


def kaydet(app, prefix, wrap, actor, body, store, hassas, dokumanlar, definitions):
    okundu, gonder, saglik, vardiya = Okundu(store, dokumanlar), IkBildirim(store), IsgSaglik(store, hassas), BirimVardiya(store, definitions)

    # Personelin kendisi: yalnız kendisine yönelen belge, kendi talebi, yönettiği birim
    U = [('GET', '/me/documents', lambda: okundu.benim(actor())), ('GET', '/me/documents/<ident>', lambda ident: dosya(app, *okundu.dosya(actor(), ident, request.args.get('islem')))), ('PUT', '/me/documents/<ident>/ack', lambda ident: okundu.onayla(actor(), ident, body())),
         ('GET', '/me/safety-requests', lambda: saglik.benim(actor())),
         ('GET', '/me/unit-shifts', lambda: vardiya.listele(actor())), ('PUT', '/me/unit-shifts/<ident>', lambda ident: vardiya.ata(actor(), ident, body())), ('DELETE', '/me/unit-shifts/<ident>', lambda ident: vardiya.kaldir(actor(), ident, body())),
         # Yönetim: rol ve taze MFA; belge ve sağlık için modül ayrıca etkin görev yetkisi arar
         ('PUT', '/admin/hr/documents/instruction/<ident>/remind', lambda ident: okundu.hatirlat(actor(True), ident, body())),
         ('PUT', '/admin/hr/performance/remind', lambda: gonder.performans(actor(True), body())), ('PUT', '/admin/hr/safety/program/notify', lambda: gonder.program(actor(True), body())),
         ('GET', '/admin/hr/safety/health', lambda: saglik.listele(actor(True))), ('PUT', '/admin/hr/safety/health/<ident>', lambda ident: saglik.yaz(actor(True), ident, body())),
         ('DELETE', '/admin/hr/safety/health/<ident>', lambda ident: saglik.sil(actor(True), ident, body())), ('PUT', '/admin/hr/safety/health/<ident>/remind', lambda ident: saglik.hatirlat(actor(True), ident, body()))]
    for i, (method, path, fn) in enumerate(U): app.add_url_rule(prefix + path, f'people_v1_ik_{i}', wrap(fn), methods=[method])
