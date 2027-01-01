"""Ekran dosyaları: onaylı taslağın şablonlarını tarayıcının çizeceği ağaca çevirir ve yalnız listedeki dosyaları verir.

Şablon dili taslaktakiyle aynıdır: {{alan}}, <sc-if>, <sc-for>, <dc-import>, [[ikon]]. Satır içi betik yoktur (CSP script-src 'self')."""
import json
import re
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path

from .excel import xlsx

YER = Path(__file__).parent
EKRAN = YER / 'ekran'
PREACT = next((p for p in (YER.parents[1] / 'belge_kocan/static/preact.min.js', YER.parents[1] / 'portal/belge_kocan/static/preact.min.js') if p.is_file()), None)  # kapsayıcıda ve depoda
TUR = {'js': 'text/javascript', 'css': 'text/css', 'png': 'image/png', 'html': 'text/html', 'xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'}
FORM = ('preact.js', 'cizim.js', 'sozluk.js', 'form-sablon.js', 'form.js', 'form-ac.js', 'form.css', 'logo.png')
PANEL = (*(x for x in FORM if x != 'form-ac.js'), 'panel-sablon.js', 'excel-oku.js', 'panel.js', 'panel.css', 'aile-listesi-sablonu.xlsx')
BOS = frozenset('input br col img hr path circle rect line polyline'.split())


class _Sablon(HTMLParser):
    def __init__(self): super().__init__(convert_charrefs=True); self.kok = ['', {}, []]; self.yigin = [self.kok]
    def _ekle(self, ad, alanlar, acik):
        n = [ad, {('viewBox' if k == 'viewbox' else k): v or '' for k, v in alanlar}, []]; self.yigin[-1][2].append(n)
        if acik: self.yigin.append(n)
    def handle_starttag(self, ad, alanlar): self._ekle(ad, alanlar, ad not in BOS)
    def handle_startendtag(self, ad, alanlar): self._ekle(ad, alanlar, False)
    def handle_endtag(self, ad):
        if ad in BOS: return
        if self.yigin[-1][0] != ad: raise ValueError('Şablonda kapanmayan etiket: %s %s' % (ad, self.getpos()))
        self.yigin.pop()
    def handle_data(self, d):
        if not d.strip():
            if '\n' in d or not d: return
            d = ' '
        self.yigin[-1][2].append(re.sub(r'\s+', ' ', d))


def agac(ad):
    ikon = json.loads((EKRAN / 'ikon.json').read_text(encoding='utf-8')); h = (EKRAN / ad).read_text(encoding='utf-8')
    h = re.sub(r'\[\[(\w+)\]\]', lambda m: '<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="%s"></path></svg>' % ikon[m[1]], h)
    s = _Sablon(); s.feed(h); s.close()
    if len(s.yigin) != 1: raise ValueError('Şablonda kapanmayan etiket')
    return s.kok[2]


def _sablon(): return json.loads((YER / 'excel-sablon.json').read_text(encoding='utf-8'))


def _aktar_css():
    """Design System'deki "Excel'den aktar" düzeni (KAR-058); tek kaynak bilesenler.css."""
    return re.search(r'/\* excel aktar baş \*/.*?/\* excel aktar son \*/', (YER.parent / 'static/bilesenler.css').read_text(encoding='utf-8'), re.S)[0]


def _js(v): return json.dumps(v, ensure_ascii=False, separators=(',', ':'))


@lru_cache(maxsize=None)
def icerik(ad):
    """Dosyanın baytları. İlk istekte hazırlanır, portal yeniden başlayana kadar değişmez."""
    if ad == 'preact.js': return re.sub(rb'\n?//# sourceMappingURL=.*', b'', PREACT.read_bytes())
    if ad == 'sozluk.js': return ('BO.SOZLUK=%s;BO.YENI=%s;BO.IKON=%s;' % (_js(json.loads((YER / 'sozluk.json').read_text(encoding='utf-8'))), _js(json.loads((YER / 'sozluk-ek.json').read_text(encoding='utf-8'))), _js(json.loads((EKRAN / 'ikon.json').read_text(encoding='utf-8'))))).encode()
    if ad in ('panel-sablon.js', 'form-sablon.js'): k = ad[:-10]; return ('BO.SABLON.%s=%s;' % (k, _js(agac(k + '-sablon.html')))).encode()
    if ad == 'panel.css': return (_aktar_css() + '\n' + (EKRAN / ad).read_text(encoding='utf-8')).encode()
    if ad == 'excel-oku.js': return ('BO.AKTAR=%s;' % _js(_sablon())).encode() + (EKRAN / ad).read_bytes()
    if ad == 'aile-listesi-sablonu.xlsx':  # ilk sayfa boştur: örnek satır silinmeden yüklenirse aile kaydı oluşmasın
        s = _sablon(); bas = [x['ad'] for x in s['sutun']]; return xlsx([('Aileler', bas, []), ('Örnek', bas, s['ornek'][:1])], metin=True)
    return (EKRAN / ad).read_bytes()


def tur(ad): return TUR[ad.rsplit('.', 1)[1]]
