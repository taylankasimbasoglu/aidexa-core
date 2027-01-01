"""A-69: kullanicinin adres cubugunda gordugu kisa Turkce sayfa adresleri (tek kaynak).

Veri (API) ve dosya adresleri /panel/people-v1/... olarak kalir. /panel yalniz Calisma Sayfam ana sayfasidir.
Nginx canlida yalniz tanimli adresleri gecirir: buraya adres eklenince Nginx eki de guncellenmelidir.
"""
PEOPLE_API = '/panel/people-v1'
# EXA-144: onaylı telefonla doldurulan görev formu oturumsuzdur, oturum anahtarı (CSRF) yoktur. Köken denetimi bu uçların kendisindedir (aidexa_people/filo/aidexa.py).
FILO_TELEFON = frozenset(PEOPLE_API + '/filo/telefon/' + x for x in ('kayit', 'islem', 'dosya'))
ANASAYFA = '/Anasayfa'             # KAR-051: Calisma Sayfam ana sayfasi; AIDEXA_ANASAYFA_ACIK=1 iken /panel buraya yonlenir
HOME = '/benim-sayfam'
CARD = '/benim-sayfam/kartim'      # Benim Sayfam, personel karti penceresi acik
NOTICES = '/bildirim'              # Calisma Sayfam, bildirim penceresi acik
ISG_PAGE = '/idari-isler/isg'      # EXA-117: ISG modulu sayfasi (isg_modulu)

# eski adres (PEOPLE_API altinda) -> yeni adres
SELF_PAGES = {
    '/me/home-ui': HOME,
    '/me/leave-ui': '/benim-sayfam/izinlerim',
    '/me/development-ui': '/benim-sayfam/gelisimim',
    '/me/support-ui': '/benim-sayfam/destek',
    '/me/feedback-ui': '/benim-sayfam/geri-bildirim',
    '/me/releases-ui': '/yenilikler',
}
ADMIN_PAGES = {
    '/admin/training-ui': '/personel/egitim',
    '/admin/development-ui': '/personel/gelisim',
    '/admin/support-ui': '/personel/destek',
    '/admin/feedback-ui': '/personel/geri-bildirim',
    '/admin/content-ui': '/personel/icerik',
    '/admin/city-ui': '/personel/sehir',
    '/admin/calendar-ui': '/personel/takvim',
    '/admin/retention-ui': '/personel/saklama',
    '/admin/organization-ui': '/organizasyon-yonetimi',
    '/admin/resources-ui': '/kurumsal-bilgi-yonetimi',
    '/admin/resources-home-ui': '/kaynak-yonetimi',
    '/admin/releases-ui': '/yenilikler/yonetim',
    '/admin/theme-ui': '/tasarim-yonetimi',
    '/admin/design-catalog-ui': '/tasarim-yonetimi/bilesen-katalogu',  # EXA-100: bilesen katalogu kisa adresi
}
PEOPLE_ADMIN_PATHS = frozenset(ADMIN_PAGES.values())
PEOPLE_PATHS = frozenset(SELF_PAGES.values()) | PEOPLE_ADMIN_PATHS | {CARD}


def group_path(group):
    """Ana modul ozet adresi (A-69 ek 2): catalog.json'daki path. Modul kimligi (id) simge ve yetki anahtari olarak kalir."""
    return '/' + group['path']


def app_path(app):
    """Uygulama adresi: /<id>. Ayni adres modul ozetine verildiyse catalog.json'daki path (Beden Olcu Talep) gecerlidir."""
    return '/' + app.get('path', app['id'])


def section_path(app, section):
    """Alt menu adresi: /<uygulama>/<alt-menu>. Kisa ad catalog.json'daki section.path alanidir."""
    return '/' + app['id'] + '/' + section['path']


def own_groups(catalog):
    """Kendi ozet sayfasi olan ana moduller. Tek uygulamali modulun (single) adresi uygulamanin adresidir; ayri kural eklenmez."""
    return [g for g in catalog if not g.get('single')]


def catalog_paths(catalog):
    """Katalogdan gelen butun sayfa adresleri: ana moduller (eski uzun adresleriyle), uygulamalar ve alt menuleri."""
    apps = [a for g in catalog for a in g['apps']]
    return {group_path(g) for g in own_groups(catalog)} | {'/' + g['id'] for g in own_groups(catalog)} | {app_path(a) for a in apps} | {
        section_path(a, s) for a in apps for s in a['workspace']['sections']} | {ISG_PAGE}


def own_csp(path, csp):
    """EXA-74: Belge Koçan yollarında yalnız iki sabit A4 sayfa stili özeti eklenir (belge_kocan.csp_for)."""
    import belge_kocan
    import insan_kaynaklari  # EXA-121: yalniz sabit yazdirma stilinin ozeti
    import filo  # EXA-144: ana ekrana ekleme tanimi
    return filo.csp_for(path, insan_kaynaklari.csp_for(path, belge_kocan.csp_for(path, csp)))


def people_path(path):
    """Kendi CSP'sini belirleyebilen yollar: personel modulunun sayfa, dosya ve API yollari ile ISG sayfasi (EXA-117)."""
    return path.startswith(PEOPLE_API + '/') or path in PEOPLE_PATHS or path == ISG_PAGE


def moved(target):
    """Eski adresten kalici (301) yonlendirme; sorgu korunur. no-store: tarayici saklamasin, geri donus mumkun kalsin."""
    from flask import redirect, request
    query = request.query_string.decode('latin-1')
    response = redirect(target + ('?' + query if query else ''), 301)
    response.headers['Cache-Control'] = 'no-store'
    return response
