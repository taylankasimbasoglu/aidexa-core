"""Paketin dışarıdan aldığı genel doğrulamalar ve hata türleri (A-267)."""
from datetime import datetime

from ..db import uuid
from ..domain import TZ, Conflict, Forbidden, Invalid, Missing, boolean, day, shape, text, today, version


def simdi(): return datetime.now(TZ)


__all__ = ['TZ', 'Conflict', 'Forbidden', 'Invalid', 'Missing', 'boolean', 'day', 'shape', 'simdi', 'text', 'today', 'uuid', 'version']
