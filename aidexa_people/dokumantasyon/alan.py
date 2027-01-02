"""EXA-16: istekten gelen alanların denetimi."""
from datetime import date

from ..domain import Invalid


def metin(d, ad, en_az, sinir, mesaj):
    v = d.get(ad, '')
    if not isinstance(v, str) or any(ord(c) < 32 and c not in '\n\t' or 127 <= ord(c) < 160 or 0xD800 <= ord(c) < 0xE000 for c in v): raise Invalid('Yazı alanında geçersiz karakter var')
    v = v.strip()
    if len(v) > sinir: raise Invalid(f'Yazı en çok {sinir} karakter olabilir')
    if len(v) < en_az: raise Invalid(mesaj)
    return v


def adi(d, en_az, mesaj, ad='ad'): return ' '.join(metin(d, ad, en_az, 120, mesaj).split())


def sayi(d, ad):
    v = d.get(ad)
    if type(v) is not int or not 0 < v < 2 ** 53: raise Invalid('Seçim geçersiz')
    return v


def evet(d, ad):
    v = d.get(ad, False)
    if type(v) is not bool: raise Invalid('Seçim geçersiz')
    return v


def gecerlilik(d, bugun):
    """Boşsa süresiz; doluysa bugünden sonra olmalı."""
    v = d.get('gecer') or None
    if v is None: return None
    try: t = date.fromisoformat(v) if isinstance(v, str) and len(v) == 10 else None
    except ValueError: t = None
    if t is None or t.year > 2200: raise Invalid('Geçerlilik tarihi geçersiz')
    if t <= bugun: raise Invalid('Geçerlilik tarihi bugünden sonra olmalı.')
    return t


def iso(t): return t.isoformat() if t else None
