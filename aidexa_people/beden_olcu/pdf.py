"""Dağıtım PDF'i (yatay A4). Görünüm eski sistemdeki "GİYİM YARDIMI BEDEN RAPORU" ile aynıdır; aile blokları sayfa ortasında bölünmez."""
import io
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from xml.sax.saxutils import escape

from . import kurallar as K
from .rapor import aciklama, bez, bez_talepleri, sz

YAZI = Path(__file__).parent / 'yazi'
KENAR = 24
_ARAP = re.compile('[\u0600-\u06ff\u0750-\u077f\ufb50-\ufdff\ufe70-\ufeff]')


# ---------- Arap ve Fars harfleri: PDF kitaplığı harfleri birleştirmez, biçim ve yön burada verilir ----------
@lru_cache(1)
def _bicimler():
    """harf -> {isolated, final, initial, medial}; Unicode'un kendi biçim tablosundan."""
    out = {}
    for k in (*range(0xFB50, 0xFC00), *range(0xFE70, 0xFEFD)):
        d = unicodedata.decomposition(chr(k)).split()
        if d and d[0] in ('<isolated>', '<final>', '<initial>', '<medial>') and d[1] != '0020': out.setdefault(''.join(chr(int(x, 16)) for x in d[1:]), {})[d[0][1:-1]] = chr(k)
    return out


def _sekillendir(s):
    B, out, i, onceki = _bicimler(), [], 0, False  # onceki: önceki harf bu harfe bağlanıyor mu
    s = ''.join(c for c in s if not unicodedata.combining(c))
    while i < len(s):
        h = s[i:i + 2] if s[i:i + 2] in B else s[i]; b = B.get(h)
        if not b: out.append(h); onceki = False; i += len(h); continue
        sonra = s[i + len(h):i + len(h) + 1]; bagli = 'initial' in b and any(k in ('final', 'medial') for k in B.get(sonra, ()))
        bas = onceki and 'final' in b
        out.append(b.get('medial' if bas and bagli else 'final' if bas else 'initial' if bagli else 'isolated') or b.get('isolated') or h); onceki = bagli; i += len(h)
    return ''.join(out)


def _isaretle(s):
    """Paragraf işaretlemesi: Arapça bölümler şekillenir, sağdan sola çevrilir ve Arapça yazı tipiyle basılır."""
    s = str(s or '')
    if not _ARAP.search(s): return escape(s)
    out = []
    for p in re.split('((?:[\u0600-\u06ff\u0750-\u077f\ufb50-\ufdff\ufe70-\ufeff]+[ \u200c]*(?:[0-9]+ )?)+)', s):
        if not _ARAP.search(p): out.append(escape(p)); continue
        ters = _sekillendir(p.rstrip())[::-1]; ters = re.sub(r'[0-9\u0660-\u0669\u06f0-\u06f9]+', lambda m: m[0][::-1], ters)
        out.append('<font name="AidexaArap">' + escape(ters) + '</font>' + ' ' * (len(p) - len(p.rstrip())))
    return ''.join(out)


@lru_cache(1)
def _hazirla():
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    for ad, d in (('Aidexa', 'rapor.ttf'), ('AidexaKalin', 'rapor-kalin.ttf'), ('AidexaArap', 'rapor-arap.ttf')): pdfmetrics.registerFont(TTFont(ad, str(YAZI / d)))


def _notu(u):
    return '    |    '.join(a + ': ' + b for a, b in (('Açıklama', aciklama({**u, 'not': u.get('cev') or u['not']})), ('Özel ihtiyaç', u['bakim'] != 'SPECIAL_CARE_NONE' and sz(u['bakim']))) if b)


@lru_cache(1)
def _rozet_sinifi():
    from reportlab.lib.colors import HexColor as R
    from reportlab.pdfbase.pdfmetrics import stringWidth
    from reportlab.platypus import Flowable

    class Rozet(Flowable):
        """İkonlu bez etiketi. İkon ve yazı türü birlikte söyler; siyah beyaz baskıda da ayırt edilir."""
        def __init__(self, tur, yazi): super().__init__(); self.tur, self.yazi = tur, yazi
        def wrap(self, w, h): return w, 15

        def draw(self):
            c = self.canv; renk, zemin = (R('#9A4B00'), R('#FFF1DC')) if self.tur == 'bBez' else (R('#6B2A8C'), R('#F4E8FA'))
            c.setStrokeColor(renk); c.setFillColor(zemin); c.setLineWidth(.7); c.roundRect(0, 0, 22 + stringWidth(self.yazi, 'AidexaKalin', 8), 13, 3, stroke=1, fill=1); c.setFillColor(renk); c.setLineWidth(.9)
            if self.tur == 'bBez':  # bebek yüzü
                c.circle(10, 6.5, 4.4, stroke=1, fill=0); c.arc(8.2, 3.6, 11.8, 6.6, 200, 140); c.arc(9, 9.2, 11.4, 12, 200, 200)
                for x in (8.4, 11.6): c.circle(x, 7.2, .6, stroke=0, fill=1)
            else:  # yatak
                c.line(4, 2.5, 4, 10.5); c.line(4, 4.5, 16, 4.5); c.line(16, 2.5, 16, 7); c.circle(6.6, 7.2, 1.5, stroke=0, fill=1); c.roundRect(8.8, 5.2, 6.8, 2.9, 1.2, stroke=0, fill=1)
            c.setFont('AidexaKalin', 8); c.drawString(19, 3.7, self.yazi)
    return Rozet


def rapor_pdf(aileler, nokta, tarih, ic, yil):
    """aileler: raporun anlık kopyası; nokta: 'Ad (No)'; yil: yaşın hesaplandığı yıl (raporun yılı)."""
    from reportlab.lib.colors import HexColor as R
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.platypus import Paragraph, Table
    _hazirla(); Rozet = _rozet_sinifi(); W, H = landscape(A4); en = W - 2 * KENAR
    st = lambda ad, yazi='Aidexa', punto=9, renk='#0B0F14', hiza=1: ParagraphStyle(ad, fontName=yazi, fontSize=punto, leading=punto * 1.25, textColor=R(renk), alignment=hiza, splitLongWords=1)
    orta, sol, bas, aile_st, not_st = st('o'), st('s', hiza=0), st('b', 'AidexaKalin'), st('a', 'AidexaKalin', 10, '#173D72', 0), st('n', hiza=0)
    P = lambda s, b: Paragraph(_isaretle(s).replace('    ', '&nbsp;&nbsp;&nbsp; '), b)
    kolon = ['No', 'Fert Adı Soyadı', 'Cinsiyet / Yaş', 'Kişi Grubu', 'Üst Giyim', 'Alt Giyim', *(['İç Giyim'] if ic else []), 'Ayakkabı', 'Mont / Kaban']; n = len(kolon); sabit = [30, 142, 80, 100]
    gen = sabit + [(en - sum(sabit)) / (n - 4)] * (n - 4); BUY = lambda s: s.replace(' yaş', ' Yaş').replace('Bilinmiyor', 'Bilmiyor / Emin Değil')

    cins = lambda u: ('Kadın' if u['cins'] == 'FEMALE' else 'Erkek') + ' / %d' % K.yas(u, yil)
    temel = lambda: [('GRID', (0, 0), (-1, -1), .6, R('#D2DBE7')), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('SPAN', (0, 0), (-1, 0)), ('BACKGROUND', (0, 0), (-1, 0), R('#D9E9FB')), ('BACKGROUND', (0, 1), (-1, 1), R('#EAF1FB')),
                     ('LEFTPADDING', (0, 0), (-1, -1), 4), ('RIGHTPADDING', (0, 0), (-1, -1), 4), ('TOPPADDING', (0, 0), (-1, -1), 3), ('BOTTOMPADDING', (0, 0), (-1, -1), 4)]

    def blok(a, uyeler, ilk):
        satir = [[P('DOSYA NO: %s     DOSYA SAHİBİ: %s     İL / İLÇE: %s     FERT: %d%s' % (a['no'], a['ad'], (a['il'] + ' / ' + a['ilce']).replace('i', 'İ').upper(), len(a['uyeler']), '' if not ilk else '     (devamı)'), aile_st)] + [''] * (n - 1), [P(k, bas) for k in kolon]]
        s = temel()
        for i, u in enumerate(uyeler, ilk):
            y = K.yas(u, yil); g = K.grup(y, u['cins']).replace(' k', ' K').replace(' e', ' E')
            satir.append([P(i + 1, orta), [P(u['ad'], sol), *(Rozet(*b) for b in bez(u))], P(cins(u), orta), P(g, orta),
                          *(P(BUY(K.etiket(k)), orta) for k in (u['ust'], u['alt'], *([u['ic']] if ic else []), u['ayak'], u['mont'] if u['montFarkli'] else u['ust']))])
            if i % 2: s.append(('BACKGROUND', (0, len(satir) - 1), (-1, len(satir) - 1), R('#F7FAFF')))
            t = _notu(u)
            if t: satir.append([P('%d. fert – %s' % (i + 1, t), not_st)] + [''] * (n - 1)); r = len(satir) - 1; s += [('SPAN', (0, r), (-1, r)), ('BACKGROUND', (0, r), (-1, r), R('#FAFBFD'))]
        t = Table(satir, colWidths=gen); t.setStyle(s); return t, t.wrap(en, H)[1]

    def bez_blok(l, ilk, toplam):
        satir = [[P('BEZ TALEBİ LİSTESİ' + ('     (devamı)' if ilk else ''), aile_st)] + [''] * 5, [P(k, bas) for k in ('No', 'Dosya No', 'Dosya Sahibi', 'Bez Kullanan Kişi', 'Cinsiyet / Yaş', 'Bez Talebi')]]; s = temel()
        for i, (a, u, k) in enumerate(l, ilk + 1): satir.append([P(i, orta), P(a['no'], orta), P(a['ad'], sol), P(u['ad'], sol), P(cins(u), orta), Rozet(k, dict(bez(u))[k])])
        for x in toplam: satir.append([P(x, st('t', 'AidexaKalin', hiza=0))] + [''] * 5); r = len(satir) - 1; s += [('SPAN', (0, r), (-1, r)), ('BACKGROUND', (0, r), (-1, r), R('#F7FAFF'))]
        t = Table(satir, colWidths=[30, 90, 190, 190, 100, en - 600]); t.setStyle(s); return t, t.wrap(en, H)[1]

    UST = 52; bos = H - 2 * KENAR - UST; sayfa, dolu = [], bos + 1
    for a in aileler:
        kalan, ilk = a['uyeler'], 0
        while kalan:
            k = len(kalan); t, b = blok(a, kalan, ilk)
            while b > bos and k > 1: k -= 1; t, b = blok(a, kalan[:k], ilk)  # yalnız tek sayfaya sığmayan kalabalık aile bölünür
            if dolu + b > bos: sayfa.append([]); dolu = 0
            sayfa[-1].append((t, b, dolu)); dolu += b + 10; kalan, ilk = kalan[k:], ilk + k
    kalan, toplam = bez_talepleri(aileler); ilk = 0
    while kalan:
        k = min(len(kalan), 40); t, b = bez_blok(kalan[:k], ilk, toplam if k == len(kalan) else ())  # bir sayfaya 40 satır sığmaz; daha fazlasını denemek boşuna
        if dolu + b > bos: sayfa.append([]); dolu = 0
        while b > bos and k > 1: k -= 1; t, b = bez_blok(kalan[:k], ilk, ())  # uzun liste sonraki sayfada sürer, toplam en sonda yazar
        sayfa[-1].append((t, b, dolu)); dolu += b + 10; kalan, ilk = kalan[k:], ilk + k
    f = io.BytesIO(); c = Canvas(f, pagesize=(W, H)); c.setTitle('Giyim Yardımı Beden Raporu'); c.setAuthor('Deniz Feneri Derneği')
    for i, l in enumerate(sayfa or [[]], 1):
        y = H - KENAR; c.setFillColor(R('#E5EEF9')); c.rect(KENAR, y - 24, en, 24, stroke=0, fill=1); c.setFillColor(R('#153C74')); c.setFont('AidexaKalin', 14)
        c.drawCentredString(W / 2, y - 17, 'DENİZ FENERİ DERNEĞİ  |  GİYİM YARDIMI BEDEN RAPORU'); c.setFillColor(R('#0B0F14')); c.setFont('Aidexa', 10.5)
        c.drawCentredString(W / 2, y - 41, 'Teslim Noktası: %s     Tarih: %s     Sayfa: %d / %d' % (nokta, tarih, i, max(1, len(sayfa))))
        for t, b, d in l: t.drawOn(c, KENAR, y - UST - d - b)
        c.showPage()
    c.save(); return f.getvalue()
