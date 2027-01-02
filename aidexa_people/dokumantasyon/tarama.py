"""EXA-16: virüs taraması. Sunucudaki clamd hizmetine INSTREAM ile sorulur; dosya diske yazılmaz.

AIDEXA_DOKUMANTASYON_TARAMA: clamd'nin soket yolu (/…) ya da 'adres:kapı'. Tanımlı değilse ya da tarama yapılamazsa dosya kabul edilmez (EXA-16 kabul koşulu).
"""
import os
import re
import socket
import struct
import threading
import time

from ..hassas import Kapali

ANAHTAR = 'AIDEXA_DOKUMANTASYON_TARAMA'
YOK = 'Dosya eklenemiyor: sunucuda virüs taraması kurulu değil. Sistem yöneticisine bildirin.'
OLMADI = 'Dosya virüs taramasından geçirilemedi, kabul edilmedi. Biraz sonra yeniden deneyin.'


YOGUN = 'Şu anda başka dosyalar taranıyor. Biraz sonra yeniden deneyin.'
_sira = threading.BoundedSemaphore(2)  # tarama portalın bütün iş parçacıklarını tutmasın


def adres(): return os.environ.get(ANAHTAR, '').strip()


def tara(parcalar, yer=None, sure=35, toplam=75):
    """Temizse '', virüs varsa adı döner. Sonuç kesin değilse Kapali (503)."""
    yer = adres() if yer is None else yer
    if not yer: raise Kapali(YOK)
    if not _sira.acquire(timeout=5): raise Kapali(YOGUN)
    try: return _tara(parcalar, yer, sure, time.monotonic() + toplam)
    finally: _sira.release()


def _tara(parcalar, yer, sure, son):
    def kalan(s):
        k = son - time.monotonic()
        if k <= 0: raise TimeoutError
        s.settimeout(min(sure, k))
    try:
        if yer.startswith('/'): s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM); hedef = yer
        else: s = socket.socket(socket.AF_INET, socket.SOCK_STREAM); ad, kapi = yer.rsplit(':', 1); hedef = (ad, int(kapi))
        with s:
            kalan(s); s.connect(hedef); s.sendall(b'zINSTREAM\0')
            try:
                for p in parcalar:
                    for i in range(0, len(p), 65536): b = p[i:i + 65536]; kalan(s); s.sendall(struct.pack('!I', len(b)) + b)
                s.sendall(struct.pack('!I', 0))
            except (BrokenPipeError, ConnectionResetError): pass  # clamd sınırı aşan dosyada yanıtı yazıp bağlantıyı kapatır
            y = b''
            while b'\0' not in y and len(y) < 4096:
                kalan(s); b = s.recv(4096)
                if not b: break
                y += b
    except (OSError, ValueError): raise Kapali(OLMADI) from None
    y = y.split(b'\0')[0].decode('utf-8', 'replace').strip()
    if y == 'stream: OK': return ''
    m = re.fullmatch(r'stream: (.{1,200}) FOUND', y)
    if m: return m[1]
    if 'size limit exceeded' in y: raise Kapali('Dosya, sunucudaki virüs taramasının boyut sınırını aşıyor; kabul edilmedi. Sistem yöneticisine bildirin.')
    raise Kapali(OLMADI)
