"""EXA-121: okundu onayı, performans ve İSG bildirimi, İSG sağlık gözetimi ve birim vardiyası uçları (api.py kaydeder)."""
from flask import g, request
from .domain import indirme_adi
from .ik_bildirim import IkBildirim
from .isg_saglik import IsgSaglik
from .okundu import Okundu
from .onayladiklarim import Onayladiklarim
from .talimat_gozden import TalimatGozden
from .teblig import Teblig
from .teblig_duzen import TebligDuzen
from .teblig_kaynak import TebligKaynak
from .teblig_kutuphane import TebligKutuphane
from .teblig_okuma import TebligOkuma
from .vardiya import BirimVardiya


def dosya(app, ad, bicim, veri):
    r = app.response_class(veri, mimetype=bicim); indirme_adi(r, ad)
    r.headers['Content-Security-Policy'] = "default-src 'none'; sandbox"; return r


def akis(app, ad, bicim, boyut, parcalar):
    """Parça parça açılan dosya; belleğe bütünüyle alınmaz."""
    r = app.response_class(parcalar, mimetype=bicim); indirme_adi(r, ad); r.content_length = boyut
    r.headers['Content-Security-Policy'] = "default-src 'none'; sandbox"; return r


def kaydet(app, prefix, wrap, actor, body, store, hassas, dokumanlar, definitions):
    okundu, gonder, saglik, vardiya = Okundu(store, dokumanlar), IkBildirim(store), IsgSaglik(store, hassas), BirimVardiya(store, definitions)

    def govde(sinir): request.max_content_length = sinir; return body(sinir)  # portal genel sınırı 16 KB; yalnız çağıran uçta büyür

    teblig = Teblig(store); T = lambda fn: lambda **k: fn(actor(True), yonetici=not g.aidexa_ik_rolu, **k)  # noqa: E731  portal yöneticisi rol kapısından geçmez
    TG = lambda fn: lambda **k: fn(actor(True), d=govde(262144), yonetici=not g.aidexa_ik_rolu, **k)  # noqa: E731

    okuma = TebligOkuma(store, hassas); Y = lambda: dict(yonetici=not g.aidexa_ik_rolu)  # noqa: E731

    duzen, kutup, kaynak = TebligDuzen(store, teblig), TebligKutuphane(store, teblig, okuma), TebligKaynak(store, teblig, okuma, dokumanlar); onaylar, gozden = Onayladiklarim(store, dokumanlar, okuma), TalimatGozden(store, dokumanlar)

    def ek_baslat(ident): a = actor(True); teblig.yukleyebilir(a, **Y()); return okuma.baslat(a, ident, body(), 'ek')
    def ek_parca(ident, sira): a = actor(True); teblig.yukleyebilir(a, **Y()); return okuma.parca(a, ident, sira, govde(1048576), 'ek')
    def teblig_ayar(): a = actor(True); d = body(); teblig.kurum_ayari(a, **Y()); return okuma.ayarla(a, d)

    # Personelin kendisi: yalnız kendisine yönelen belge, kendi talebi, yönettiği birim
    U = [('GET', '/me/notice-logo/<ident>', lambda ident: (actor(), dosya(app, *duzen.logo(ident)))[1]), ('GET', '/me/approvals', lambda: onaylar.listele(actor())), ('GET', '/me/approvals/<ident>', lambda ident: dosya(app, *onaylar.dosya(actor(), ident, request.args.get('islem')))), ('GET', '/me/documents', lambda: okundu.benim(actor())), ('GET', '/me/documents/<ident>', lambda ident: dosya(app, *okundu.dosya(actor(), ident, request.args.get('islem')))), ('PUT', '/me/documents/<ident>/ack', lambda ident: okundu.onayla(actor(), ident, body())),
         ('GET', '/me/notices', lambda: okuma.benim(actor())), ('GET', '/me/notices/<ident>', lambda ident: okuma.oku(actor(), ident)), ('PUT', '/me/notices/<ident>/open', lambda ident: okuma.ac(actor(), ident, body())), ('PUT', '/me/notices/<ident>/ack', lambda ident: okuma.onayla(actor(), ident, body())),
         ('PUT', '/me/notices/<ident>/questions/<soru>', lambda ident, soru: okuma.sor(actor(), ident, soru, body())), ('GET', '/me/notices/<ident>/files/<dosya_id>', lambda ident, dosya_id: akis(app, *okuma.dosyam(actor(), ident, dosya_id))),
         ('PUT', '/me/notices/<ident>/signed/<dosya_id>', lambda ident, dosya_id: okuma.baslat(actor(), dosya_id, body(), 'imza', ident)), ('PUT', '/me/notices/<ident>/signed/<dosya_id>/<int:sira>', lambda ident, dosya_id, sira: okuma.parca(actor(), dosya_id, sira, govde(1048576), 'imza', ident)),
         ('GET', '/me/safety-requests', lambda: saglik.benim(actor())),
         ('GET', '/me/unit-shifts', lambda: vardiya.listele(actor())), ('PUT', '/me/unit-shifts/<ident>', lambda ident: vardiya.ata(actor(), ident, body())), ('DELETE', '/me/unit-shifts/<ident>', lambda ident: vardiya.kaldir(actor(), ident, body())),
         # Yönetim: rol ve taze MFA; belge ve sağlık için modül ayrıca etkin görev yetkisi arar
         ('PUT', '/admin/hr/documents/instruction/<ident>/remind', lambda ident: okundu.hatirlat(actor(True), ident, body())), ('PUT', '/admin/hr/documents/instruction/<ident>/review', lambda ident: gozden.tamam(actor(True), ident, body())), ('PUT', '/admin/hr/documents/instruction/<ident>/review-interval', lambda ident: gozden.aralik(actor(True), ident, body())),
         ('PUT', '/admin/hr/performance/remind', lambda: gonder.performans(actor(True), body())), ('PUT', '/admin/hr/safety/program/notify', lambda: gonder.program(actor(True), body())),
         ('GET', '/admin/hr/safety/health', lambda: saglik.listele(actor(True))), ('PUT', '/admin/hr/safety/health/<ident>', lambda ident: saglik.yaz(actor(True), ident, body())),
         ('DELETE', '/admin/hr/safety/health/<ident>', lambda ident: saglik.sil(actor(True), ident, body())), ('PUT', '/admin/hr/safety/health/<ident>/remind', lambda ident: saglik.hatirlat(actor(True), ident, body())),
         # Tebliğ hazırlama ve onay (EXA-132): kapsam ve onay kuralı teblig.py içinde
         ('GET', '/admin/hr/notices', T(teblig.listele)), ('GET', '/admin/hr/notices/<ident>', T(teblig.detay)), ('PUT', '/admin/hr/notices/<ident>', TG(teblig.kaydet)), ('PATCH', '/admin/hr/notices/<ident>', TG(teblig.islem)),
         ('PUT', '/admin/hr/notices/<ident>/revision', TG(teblig.yeni_surum)), ('PATCH', '/admin/hr/notices/<ident>/decision', TG(teblig.karar)), ('PUT', '/admin/hr/notice-audience', TG(teblig.onizle)),
         ('PUT', '/admin/hr/notice-types', TG(teblig.tur)), ('PUT', '/admin/hr/notice-library/<ident>', TG(teblig.hazir)),
         # Ekler, okuma ayarı ve takip (EXA-133)
         ('PUT', '/admin/hr/notice-files/<ident>', ek_baslat), ('PUT', '/admin/hr/notice-files/<ident>/<int:sira>', ek_parca), ('PUT', '/admin/hr/notice-settings', teblig_ayar), ('PUT', '/admin/hr/notices/<ident>/remind', TG(teblig.hatirlat)), ('PUT', '/admin/hr/notices/<ident>/questions/<soru>', TG(teblig.yanitla)),
         ('GET', '/admin/hr/notices/<ident>/files/<dosya_id>', lambda ident, dosya_id: akis(app, *okuma.yonetim_dosyasi(teblig, actor(True), ident, dosya_id, **Y()))),
         # Numara, tasarım, unvana göre yetki ve kütüphane (EXA-150)
         ('PUT', '/admin/hr/notice-series/<ident>', TG(duzen.seri)), ('PUT', '/admin/hr/notice-design', lambda: duzen.duzenle(actor(True), govde(524288), **Y())), ('PUT', '/admin/hr/notice-numbers', TG(duzen.talimatlar)), ('PUT', '/admin/hr/notice-authority/<ident>', TG(duzen.yetki)),
         ('GET', '/admin/hr/notice-sources', T(kaynak.listele)), ('PUT', '/admin/hr/notice-sources/<ident>', TG(kaynak.bagla)), ('GET', '/admin/hr/notice-sources/<ident>', lambda ident: akis(app, *kaynak.dosya(actor(True), ident, **Y()))),
         ('GET', '/admin/hr/notice-archive', T(kutup.listele)), ('GET', '/admin/hr/notice-archive/<ident>', lambda ident: kutup.ac(actor(True), ident, request.args.get('islem', 'ac'), **Y())), ('GET', '/admin/hr/notice-archive/<ident>/files/<dosya_id>', lambda ident, dosya_id: akis(app, *kutup.dosya(actor(True), ident, dosya_id, **Y())))]
    for i, (method, path, fn) in enumerate(U): app.add_url_rule(prefix + path, f'people_v1_ik_{i}', wrap(fn), methods=[method])
