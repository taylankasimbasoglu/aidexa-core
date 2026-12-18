"""EXA-61 / DS-04 / KAR-014: sunucu tarafı simge yardımcısı (portal.html için).

Tek kaynak: portal/portal.js içindeki AIDX-ICONS bölgesi (build_icons.py üretir).
Aynı çerçeve ve geri dönüş (file) kuralı portal/portal.js içindeki icon() ile aynıdır.
"""
import re
from functools import lru_cache
from pathlib import Path
from markupsafe import Markup

_JS = Path(__file__).resolve().parent / 'portal.js'
_FRAME = ('viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" '
          'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"')


@lru_cache(maxsize=1)
def _region():
    js = _JS.read_text(encoding='utf-8')
    obj = lambda name: dict(re.findall(r"'([^']+)':'([^']*)'", re.search(rf'const {name}=\{{(.*?)\}};\n', js).group(1)))
    return obj('paths'), obj('aliases')


def icon_markup(key, css_class=None):
    """İstenen simgenin SVG işaretlemesi; bilinmeyen anahtar 'file' çizimine düşer (JS icon() ile aynı)."""
    paths, aliases = _region()
    body = paths.get(key) or paths.get(aliases.get(key)) or paths['file']
    cls = f' class="{css_class}"' if css_class else ''
    return Markup(f'<svg{cls} {_FRAME}>{body}</svg>')
