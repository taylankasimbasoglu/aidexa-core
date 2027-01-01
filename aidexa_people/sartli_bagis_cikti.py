"""EXA-137: Şartlı Bağış raporları (PDF ve Excel) ve doldurulacak Excel şablonu. Dosya sunucuda saklanmaz, istendiğinde hazırlanır."""
import io
import zipfile
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from xml.sax.saxutils import escape

from .beden_olcu.excel import _NS, _UST, _hucre, _sutun, xlsx
from .beden_olcu.pdf import _hazirla, _isaretle
from .domain import TZ, Invalid
from .sartli_bagis import EN_COK_SATIR, SUTUN, birim, gun, miktar, miktar_yaz, nf, sirali, tl, verilen

LOGO = Path(__file__).parent / 'beden_olcu/ekran/logo.png'
XLSX = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
ALINAN = lambda b: nf(b['adet']) + ' × ' + tl(b['tutar']) if b['tur'] == 'kart' else tl(b['tutar'])
kucuk = lambda s: s.replace('I', 'ı').replace('İ', 'i').lower()


def _say(n): n = Decimal(n); return int(n) if n == int(n) else float(n)


def _dosya(ad, bicim, pdf, excel):
    if bicim == 'pdf': return ad + '.pdf', 'application/pdf', pdf()
    if bicim == 'xlsx': return ad + '.xlsx', XLSX, excel()
    raise Invalid('Geçersiz dosya türü')


def _ad(s): return ''.join(c if c.isalnum() or c in '-_' else '-' for c in s)[:60]


# ---------- PDF ----------
def _pdf(baslik, alt, icerik):
    """A4 sayfa: her sayfada logo, kurum adı, tarih, sayfa no ve alt satır; başlık yalnız ilk sayfada."""
    from reportlab.lib.colors import HexColor as R
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Table
    _hazirla(); W, H = A4; K = 34; tarih = gun(datetime.now(TZ))
    st = lambda punto=9.5, kalin=False, hiza=0, renk='#0B0F14': ParagraphStyle('x', fontName='AidexaKalin' if kalin else 'Aidexa', fontSize=punto, leading=punto * 1.3, alignment=hiza, textColor=R(renk), splitLongWords=1)
    P = lambda s, *a, **k: Paragraph(_isaretle(s), st(*a, **k))

    class Sayfali(Canvas):
        def __init__(self, *a, **k): super().__init__(*a, **k); self._s = []
        def showPage(self): self._s.append(dict(self.__dict__)); self._startPage()

        def save(self):
            for i, d in enumerate(self._s, 1):
                self.__dict__.update(d); self.drawImage(str(LOGO), K, H - 92, width=88, height=57, preserveAspectRatio=True, mask='auto')
                self.setFillColor(R('#1B3F8B')); self.setFont('AidexaKalin', 13); self.drawString(K + 106, H - 60, 'DENİZ FENERİ DERNEĞİ')
                self.setFillColor(R('#0B0F14')); self.setFont('AidexaKalin', 10.5); self.drawString(K + 106, H - 76, 'Akdeniz Bölge Temsilciliği')
                self.setFont('Aidexa', 9); self.drawRightString(W - K, H - 60, 'Tarih: ' + tarih); self.drawRightString(W - K, H - 74, 'Sayfa: %d / %d' % (i, len(self._s)))
                self.setStrokeColor(R('#B8C4D1')); self.setLineWidth(.6); self.line(K, 38, W - K, 38); self.setFillColor(R('#39424E')); self.drawString(K, 25, 'Deniz Feneri Derneği | Şartlı Bağış Takip Yönetimi')
                super().showPage()
            super().save()

    en = W - 2 * K; f = io.BytesIO()
    ust = Table([[P(baslik, 14, True, 1)], [P(alt, 10, False, 1)]], colWidths=[en]); ust.setStyle([('BACKGROUND', (0, 0), (-1, -1), R('#DCEBFA')), ('TOPPADDING', (0, 0), (-1, 0), 8), ('BOTTOMPADDING', (0, 1), (-1, 1), 9)])
    SimpleDocTemplate(f, pagesize=A4, leftMargin=K, rightMargin=K, topMargin=104, bottomMargin=48, title=baslik, author='Deniz Feneri Derneği').build([ust, *icerik(en, P, R)], canvasmaker=Sayfali)
    return f.getvalue()


def _tablo(en, P, R, bas, oran, satir, sag, koyu=()):
    from reportlab.platypus import LongTable
    t = LongTable([[P(x, 9, True, 2 if i in sag else 0, '#FFFFFF') for i, x in enumerate(bas)], *satir], colWidths=[en * o for o in oran], repeatRows=1)
    t.setStyle([('GRID', (0, 0), (-1, -1), .6, R('#B8C4D1')), ('BACKGROUND', (0, 0), (-1, 0), R('#1F4E79')), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('LEFTPADDING', (0, 0), (-1, -1), 5), ('RIGHTPADDING', (0, 0), (-1, -1), 5), ('TOPPADDING', (0, 0), (-1, -1), 3.5), ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
                *(('BACKGROUND', (0, i), (-1, i), R(renk)) for i, renk in koyu)]); return t


# ---------- bir bağışın raporu ----------
def bagis(b, sart, L, bicim):
    v = verilen(L); kalan = miktar(b) - v

    def pdf():
        def ic(en, P, R):
            from reportlab.platypus import Spacer, Table
            B = [('Bağışçı', b['bagisci_ad']), ('Bağışçı ID', b['bagisci_no']), ('Tarih', gun(b['tarih'])), ('Bağışın şartı', sart), ('Alınan', ALINAN(b)), ('Verilen', miktar_yaz(b, v)), ('Kalan', miktar_yaz(b, kalan) + (' (%s)' % tl(kalan * b['tutar']) if b['tur'] == 'kart' else '')), ('', '')]
            t = Table([[[P(a, 8.5, renk='#39424E'), P(x, 10.5, True)] for a, x in B[i:i + 4]] for i in (0, 4)], colWidths=[en / 4] * 4); t.setStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LEFTPADDING', (0, 0), (-1, -1), 0), ('BOTTOMPADDING', (0, 0), (-1, -1), 9)])
            satir = [[P(gun(c['tarih'])), P(c['aile_no']), P(c['aile_ad']), P(c['makbuz']), P(miktar_yaz(b, c['miktar']), hiza=2)] for c in L] or [[P('Henüz bir aileye verilmedi.'), '', '', '', '']]
            satir.append([P('Toplam', kalin=True), '', '', '', P(miktar_yaz(b, v), kalin=True, hiza=2)])
            return [Spacer(1, 14), t, Spacer(1, 6), P('Bu bağıştan verilenler', 11, True), Spacer(1, 6), _tablo(en, P, R, ['Tarih', 'Aile ID', 'Aile adı soyadı', 'Gider makbuzu', 'Verilen'], (.14, .16, .32, .2, .18), satir, {4}, [(len(satir), '#DCEBFA')])]
        return _pdf('ŞARTLI BAĞIŞ RAPORU', 'Belge no ' + b['no'], ic)

    def excel():
        bas = ['Bağış belge no', 'Bağışçı ID', 'Bağışçı', 'Bağışın şartı', 'Verme tarihi', 'Aile ID', 'Aile adı soyadı', 'Gider makbuzu', 'Kart adedi', 'Tutar (TL)']
        ozet = [['Belge no', b['no']], ['Tarih', gun(b['tarih'])], ['Bağışçı ID', b['bagisci_no']], ['Bağışçı', b['bagisci_ad']], ['Bağışın şartı', sart], ['Alınan', ALINAN(b)], ['Verilen', miktar_yaz(b, v)], ['Kalan', miktar_yaz(b, kalan)]]
        return xlsx([('Verilenler', bas, [[b['no'], b['bagisci_no'], b['bagisci_ad'], sart, gun(c['tarih']), c['aile_no'], c['aile_ad'], c['makbuz'], _say(c['miktar']) if b['tur'] == 'kart' else '', _say(c['miktar'] * birim(b))] for c in L]), ('Bağış', ['Bilgi', 'Değer'], ozet)])
    return _dosya('sartli-bagis-' + _ad(b['no']), bicim, pdf, excel)


# ---------- belge takibi ----------
def belge(sart, B, C, ara, bas, son, sira, yon, bicim):
    """Alınan her belgenin altında teslim belgeleri. Süzme ve sıralama ekrandakiyle aynıdır (portal/sartli_bagis/ekranlar.js)."""
    cik = {}
    for c in sorted(C, key=lambda c: (c['tarih'], sirali(c['makbuz']))): cik.setdefault(c['bagis_id'], []).append(c)
    q = kucuk(ara); al = lambda b: cik.get(b['id'], [])
    L = [b for b in B if (not bas or b['tarih'] >= bas) and (not son or b['tarih'] <= son) and (not q or q in kucuk(' '.join([b['no'], b['bagisci_no'], b['bagisci_ad'], *(x for c in al(b) for x in (c['makbuz'], c['aile_no'], c['aile_ad']))])))]
    L.sort(key=lambda b: (b['tarih'], sirali(b['no'])))
    deger = {'no': lambda b: sirali(b['no']), 'mk': lambda b: sirali(al(b)[0]['makbuz'] if al(b) else ''), 'tarih': lambda b: b['tarih'], 'ad': lambda b: sirali(b['bagisci_ad']), 'a': lambda b: miktar(b) * birim(b), 'v': lambda b: verilen(al(b)) * birim(b), 'kl': lambda b: (miktar(b) - verilen(al(b))) * birim(b)}
    if sira:
        if sira not in deger: raise Invalid('Geçersiz sıralama')
        L.sort(key=deger[sira], reverse=yon < 0)
    if sum(1 + len(al(b)) for b in L) > EN_COK_SATIR: raise Invalid('Raporda 5.000 satırdan fazlası var. Tarih aralığını daralt.')
    kapsam = ('Alınma tarihi: %s - %s' % (gun(bas) or 'ilk kayıt', gun(son) or 'bugün') if bas or son else 'Tüm bağışlar') + (', arama: ' + ara if ara else '')
    top = []
    for t, ad in (('nakit', 'Nakit para'), ('kart', 'Alışveriş kartı')):
        M = [b for b in L if b['tur'] == t]
        if not M: continue
        y = lambda f: (nf(sum(f(b) for b in M)) + ' kart (%s)' if t == 'kart' else '%s') % tl(sum(f(b) * birim(b) for b in M))
        top.append('%s: alınan %s, teslim edilen %s, kalan %s' % (ad, y(miktar), y(lambda b: verilen(al(b))), y(lambda b: miktar(b) - verilen(al(b)))))

    def pdf():
        def ic(en, P, R):
            from reportlab.platypus import Spacer
            satir, koyu = [], []
            for b in L:
                v = verilen(al(b)); k = dict(kalin=True); koyu.append((len(satir) + 1, '#EDF3FF'))
                satir.append([P(b['no'], **k), P('' if al(b) else 'Teslim edilmedi', renk='#B10E1C', **k), P(gun(b['tarih']), **k), [P(b['bagisci_ad'], **k), P(sart[b['sart_id']], 8.5)], P(ALINAN(b), hiza=2, **k), P(miktar_yaz(b, v), hiza=2, **k), P(miktar_yaz(b, miktar(b) - v), hiza=2, **k)])
                satir += [['', P(c['makbuz']), P(gun(c['tarih'])), [P(c['aile_ad']), P(c['aile_no'], 8.5)], '', P(miktar_yaz(b, c['miktar']), hiza=2), ''] for c in al(b)]
            t = _tablo(en, P, R, ['Alınan belge', 'Teslim belgesi', 'Tarih', 'Bağışçı / Aile', 'Alınan', 'Teslim edilen', 'Kalan'], (.14, .15, .125, .225, .125, .125, .11), satir or [[P('Kayıt yok.'), '', '', '', '', '', '']], {4, 5, 6}, koyu)
            return [Spacer(1, 14), t, Spacer(1, 12), *(P(x, 10, True) for x in top)]
        return _pdf('ŞARTLI BAĞIŞ BELGE TAKİP RAPORU', kapsam, ic)

    def excel():
        satir = []
        for b in L:
            o = [b['no'], gun(b['tarih']), b['bagisci_no'], b['bagisci_ad'], sart[b['sart_id']]]
            satir += [[*o, c['makbuz'], gun(c['tarih']), c['aile_no'], c['aile_ad'], _say(c['miktar']) if b['tur'] == 'kart' else '', _say(c['miktar'] * birim(b))] for c in al(b)] or [[*o, 'Teslim edilmedi', '', '', '', '', 0]]
        return xlsx([('Belge takibi', ['Alınan belge no', 'Alınma tarihi', 'Bağışçı ID', 'Bağışçı', 'Bağışın şartı', 'Teslim belgesi no', 'Teslim tarihi', 'Aile ID', 'Aile adı soyadı', 'Kart adedi', 'Teslim edilen (TL)'], satir), ('Toplam', ['Kapsam', kapsam], [['Toplam', x] for x in top])])
    return _dosya('sartli-bagis-belge-takibi', bicim, pdf, excel)


# ---------- doldurulacak şablon ----------
def sablon(tur, sartlar):
    """Onaylanan şablon (SBT-K15): biçimli sütunlar, girişte açıklama ve uyarı. Şart sütunu, güncel şart listesinden seçilir (Şartlar sayfası)."""
    ad = {'bagis': 'Bağışlar', 'cikis': 'Ailelere verilenler'}[tur]; K = SUTUN[tur]; son = EN_COK_SATIR + 1; b = io.BytesIO()
    stil = {'yazi': 2, 'liste': 2, 'tarih': 3, 'tam': 4, 'sayi': 5}
    kural = {'tarih': ('date" operator="greaterThan', '36526', 'Tarihi gün.ay.yıl olarak yaz. Örnek: 05.12.2026'), 'liste': ('list', 'Şartlar!$A$2:$A$%d' % (len(sartlar) + 1), 'Listeden seç.'), 'tam': ('whole" operator="greaterThan', '0', 'Tam sayı yaz.'), 'sayi': ('decimal" operator="greaterThan', '0', 'Sıfırdan büyük bir sayı yaz.')}
    x = lambda s: escape(s, {'"': '&quot;'})

    def dv(i, k):
        _, bas, t, ac, _, _ = k; h = _sutun(i); r = kural.get(t)
        return '<dataValidation %s allowBlank="1" showInputMessage="1" %spromptTitle="%s" prompt="%s" sqref="%s2:%s%d">%s</dataValidation>' % ('type="%s"' % r[0] if r else '', 'showErrorMessage="1" errorTitle="%s" error="%s" ' % (x(bas), x(r[2])) if r else '', x(bas), x(ac), h, h, son, '<formula1>%s</formula1>' % x(r[1]) if r else '')

    def sayfa(satir, en, bas_stil, ek='', kolon=None):
        return (_UST + '<worksheet xmlns="%sspreadsheetml/2006/main">' % _NS + '<sheetPr><pageSetUpPr fitToPage="1"/></sheetPr><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><cols>'
                + ''.join('<col min="%d" max="%d" width="%d" style="%d" customWidth="1"/>' % (i, i, w, (kolon or [0] * len(en))[i - 1]) for i, w in enumerate(en, 1)) + '</cols><sheetData>'
                + ''.join('<row r="%d"%s>%s</row>' % (r, ' ht="24" customHeight="1"' if r == 1 else '', ''.join(_hucre(r, i, v, bas_stil if r == 1 else 0) for i, v in enumerate(s))) for r, s in enumerate(satir, 1)) + '</sheetData>' + ek + '<pageSetup orientation="landscape" fitToHeight="0"/></worksheet>')
    S = [(ad, sayfa([[k[1] for k in K]], [k[5] for k in K], 1, '<dataValidations count="%d">%s</dataValidations>' % (len(K), ''.join(dv(i, k) for i, k in enumerate(K))), [stil[k[2]] for k in K])),
         ('Açıklama', sayfa([['Sütun', 'Nasıl doldurulur', 'Örnek'], *([k[1], k[3], k[4]] for k in K), [], ['Not', 'Başlık satırını değiştirme. Bir seferde en çok 5.000 satır aktarılır.']], (20, 62, 20), 1)),
         ('Şartlar', sayfa([['Şartlar'], *([s] for s in sartlar)], (40,), 1))]
    N = range(1, len(S) + 1); T = 'application/vnd.openxmlformats-'; R = '<Relationship Id="rId%d" Type="' + _NS + 'officeDocument/2006/relationships/%s" Target="%s"/>'
    with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as f:
        for i, (_, m) in zip(N, S): f.writestr('xl/worksheets/sheet%d.xml' % i, m)
        f.writestr('xl/workbook.xml', _UST + '<workbook xmlns="%sspreadsheetml/2006/main" xmlns:r="%sofficeDocument/2006/relationships"><sheets>%s</sheets></workbook>' % (_NS, _NS, ''.join('<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (a, i, i) for i, (a, _) in zip(N, S))))
        f.writestr('xl/_rels/workbook.xml.rels', _UST + '<Relationships xmlns="%spackage/2006/relationships">%s</Relationships>' % (_NS, ''.join(R % (i, 'worksheet', 'worksheets/sheet%d.xml' % i) for i in N) + R % (len(S) + 1, 'styles', 'styles.xml')))
        f.writestr('xl/styles.xml', _UST + '<styleSheet xmlns="%sspreadsheetml/2006/main"><numFmts count="1"><numFmt numFmtId="164" formatCode="dd\\.mm\\.yyyy"/></numFmts><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font></fonts><fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF1F4E79"/></patternFill></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs><cellXfs count="6"><xf fontId="0" fillId="0"/><xf fontId="1" fillId="2" applyFont="1" applyFill="1" applyAlignment="1"><alignment vertical="center"/></xf>%s</cellXfs></styleSheet>' % (_NS, ''.join('<xf numFmtId="%d" fontId="0" fillId="0" applyNumberFormat="1"/>' % n for n in (49, 164, 3, 4))))
        f.writestr('_rels/.rels', _UST + '<Relationships xmlns="%spackage/2006/relationships">%s</Relationships>' % (_NS, R % (1, 'officeDocument', 'xl/workbook.xml')))
        f.writestr('[Content_Types].xml', _UST + '<Types xmlns="%spackage/2006/content-types"><Default Extension="rels" ContentType="%spackage.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="%sofficedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="%sofficedocument.spreadsheetml.styles+xml"/>%s</Types>' % (_NS, T, T, T, ''.join('<Override PartName="/xl/worksheets/sheet%d.xml" ContentType="%sofficedocument.spreadsheetml.worksheet+xml"/>' % (i, T) for i in N)))
    return {'bagis': 'sartli-bagis-bagislar-sablonu.xlsx', 'cikis': 'sartli-bagis-ailelere-verilenler-sablonu.xlsx'}[tur], XLSX, b.getvalue()
