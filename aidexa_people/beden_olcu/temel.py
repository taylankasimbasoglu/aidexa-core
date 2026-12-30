"""Paketin dışarıdan aldığı genel doğrulamalar ve hata türleri (A-267)."""
from datetime import datetime

from ..domain import TZ, Conflict, Forbidden, Invalid, Missing, boolean, day, shape, text, today


class RizaGerek(Invalid):
    """Sağlık bilgisi yazılmış, açık rıza kutusu işaretlenmemiş."""


def simdi(): return datetime.now(TZ)
def z(t): return t.astimezone(TZ).strftime('%d.%m.%Y %H:%M') if t else ''


__all__ = ['TZ', 'Conflict', 'Forbidden', 'Invalid', 'Missing', 'RizaGerek', 'boolean', 'day', 'shape', 'simdi', 'text', 'today', 'z']
