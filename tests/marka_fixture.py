"""KAR-051: sabit logo dosyalarini test sayfalarina sunar (portal/marka)."""
from pathlib import Path
from urllib.parse import urlparse

DIZIN = Path(__file__).resolve().parents[1] / 'portal' / 'marka'
TUR = {'.js': 'text/javascript', '.css': 'text/css', '.png': 'image/png', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.json': 'application/json'}


BILDIRIM_YOK = {'okunmamis': 0, 'acikGorev': None, 'gorevlereEkle': False, 'kisi': 'k1', 'ayar': {'sus': None, 'susTur': None, 'kapali': [], 'kart': True},
                'gruplar': [{'id': i, 'ad': a, 'okunmamis': 0, 'satirlar': []} for i, a in (('gorevler', 'Görevler'), ('takvim', 'Takvim'), ('sosyal', 'Sosyal'))]}


def sun(route, path=None):
    """Istek logo ya da ust serit dosyasi (ve yenilik sayisi) ise yanitlar ve True doner."""
    path = path or urlparse(route.request.url).path
    if path.endswith('/people-v1/me/releases/status'):  # KAR-052: üst şerit okunmamış yenilik sayısını sorar
        route.fulfill(json={'unread': 0, 'running': '1', 'update': None, 'key': 'k'})
        return True
    if route.request.method == 'GET' and path.endswith('/people-v1/me/bildirimler'):  # KAR-062: her modülün üst şeridindeki zil ortak listeyi sorar
        route.fulfill(json=BILDIRIM_YOK)
        return True
    f = DIZIN / path.rsplit('/', 1)[1]
    if not path.startswith('/portal-v127/marka/') or not f.is_file():
        return False
    route.fulfill(status=200, content_type=TUR[f.suffix], body=f.read_bytes())
    return True
