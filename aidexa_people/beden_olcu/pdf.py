"""Dağıtım PDF'i (yatay A4). Görünüm eski sistemdeki "GİYİM YARDIMI BEDEN RAPORU" ile aynıdır; aile blokları sayfa ortasında bölünmez."""
import io
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from xml.sax.saxutils import escape

from . import kurallar as K
from .rapor import aciklama, sz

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
    return '    |    '.join(a + ': ' + b for a, b in (('Açıklama', aciklama({**u, 'not': u.get('cev') or u['not']})), ('Bebek bezi', u['bBez'] and K.etiket(u['bBez'])), ('Hasta bezi', u['hBez'] and K.etiket(u['hBez'])),
                                                        ('Özel ihtiyaç', u['bakim'] != 'SPECIAL_CARE_NONE' and sz(u['bakim']))) if b)


def rapor_pdf(aileler, nokta, tarih, ic, yil):
    """aileler: raporun anlık kopyası; nokta: 'Ad (No)'; yil: yaşın hesaplandığı yıl (raporun yılı)."""
    from reportlab.lib.colors import HexColor as R
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.platypus import Paragraph, Table
    _hazirla(); W, H = landscape(A4); en = W - 2 * KENAR
    st = lambda ad, yazi='Aidexa', punto=9, renk='#0B0F14', hiza=1: ParagraphStyle(ad, fontName=yazi, fontSize=punto, leading=punto * 1.25, textColor=R(renk), alignment=hiza, splitLongWords=1)
    orta, sol, bas, aile_st, not_st = st('o'), st('s', hiza=0), st('b', 'AidexaKalin'), st('a', 'AidexaKalin', 10, '#173D72', 0), st('n', hiza=0)
    P = lambda s, b: Paragraph(_isaretle(s).replace('    ', '&nbsp;&nbsp;&nbsp; '), b)
    kolon = ['No', 'Fert Adı Soyadı', 'Cinsiyet / Yaş', 'Kişi Grubu', 'Üst Giyim', 'Alt Giyim', *(['İç Giyim'] if ic else []), 'Ayakkabı', 'Mont / Kaban']; n = len(kolon); sabit = [30, 142, 80, 100]
    gen = sabit + [(en - sum(sabit)) / (n - 4)] * (n - 4); BUY = lambda s: s.replace(' yaş', ' Yaş').replace('Bilinmiyor', 'Bilmiyor / Emin Değil')

    def blok(a, uyeler, ilk):
        satir = [[P('DOSYA NO: %s     DOSYA SAHİBİ: %s     İL / İLÇE: %s     FERT: %d%s' % (a['no'], a['ad'], (a['il'] + ' / ' + a['ilce']).replace('i', 'İ').upper(), len(a['uyeler']), '' if not ilk else '     (devamı)'), aile_st)] + [''] * (n - 1), [P(k, bas) for k in kolon]]
        s = [('GRID', (0, 0), (-1, -1), .6, R('#D2DBE7')), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('SPAN', (0, 0), (-1, 0)), ('BACKGROUND', (0, 0), (-1, 0), R('#D9E9FB')), ('BACKGROUND', (0, 1), (-1, 1), R('#EAF1FB')),
             ('LEFTPADDING', (0, 0), (-1, -1), 4), ('RIGHTPADDING', (0, 0), (-1, -1), 4), ('TOPPADDING', (0, 0), (-1, -1), 3), ('BOTTOMPADDING', (0, 0), (-1, -1), 4)]
        for i, u in enumerate(uyeler, ilk):
            y = K.yas(u, yil); g = K.grup(y, u['cins']).replace(' k', ' K').replace(' e', ' E')
            satir.append([P(i + 1, orta), P(u['ad'], sol), P(('Kadın' if u['cins'] == 'FEMALE' else 'Erkek') + ' / %d' % y, orta), P(g, orta),
                          *(P(BUY(K.etiket(k)), orta) for k in (u['ust'], u['alt'], *([u['ic']] if ic else []), u['ayak'], u['mont'] if u['montFarkli'] else u['ust']))])
            if i % 2: s.append(('BACKGROUND', (0, len(satir) - 1), (-1, len(satir) - 1), R('#F7FAFF')))
            t = _notu(u)
            if t: satir.append([P('%d. fert – %s' % (i + 1, t), not_st)] + [''] * (n - 1)); r = len(satir) - 1; s += [('SPAN', (0, r), (-1, r)), ('BACKGROUND', (0, r), (-1, r), R('#FAFBFD'))]
        t = Table(satir, colWidths=gen); t.setStyle(s); return t, t.wrap(en, H)[1]

    UST = 52; bos = H - 2 * KENAR - UST; sayfa, dolu = [], bos + 1
    for a in aileler:
        kalan, ilk = a['uyeler'], 0
        while kalan:
            k = len(kalan); t, b = blok(a, kalan, ilk)
            while b > bos and k > 1: k -= 1; t, b = blok(a, kalan[:k], ilk)  # yalnız tek sayfaya sığmayan kalabalık aile bölünür
            if dolu + b > bos: sayfa.append([]); dolu = 0
            sayfa[-1].append((t, b, dolu)); dolu += b + 10; kalan, ilk = kalan[k:], ilk + k
    f = io.BytesIO(); c = Canvas(f, pagesize=(W, H)); c.setTitle('Giyim Yardımı Beden Raporu'); c.setAuthor('Deniz Feneri Derneği')
    for i, l in enumerate(sayfa or [[]], 1):
        y = H - KENAR; c.setFillColor(R('#E5EEF9')); c.rect(KENAR, y - 24, en, 24, stroke=0, fill=1); c.setFillColor(R('#153C74')); c.setFont('AidexaKalin', 14)
        c.drawCentredString(W / 2, y - 17, 'DENİZ FENERİ DERNEĞİ  |  GİYİM YARDIMI BEDEN RAPORU'); c.setFillColor(R('#0B0F14')); c.setFont('Aidexa', 10.5)
        c.drawCentredString(W / 2, y - 41, 'Teslim Noktası: %s     Tarih: %s     Sayfa: %d / %d' % (nokta, tarih, i, max(1, len(sayfa))))
        for t, b, d in l: t.drawOn(c, KENAR, y - UST - d - b)
        c.showPage()
    c.save(); return f.getvalue()
