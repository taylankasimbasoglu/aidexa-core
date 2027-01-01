"""Excel (.xlsx) çıktısı; ek kitaplık gerektirmez. Yazılar formül olarak değil düz metin olarak yazılır."""
import io
import re
import zipfile
from xml.sax.saxutils import escape

_BOZUK = re.compile('[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]')
_UST = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
_NS = 'http://schemas.openxmlformats.org/'


def _sutun(i):
    s = ''
    while i >= 0: s = chr(65 + i % 26) + s; i = i // 26 - 1
    return s


def _hucre(r, i, v, stil):
    ref = _sutun(i) + str(r)
    if type(v) in (int, float): return '<c r="%s" s="%d"><v>%s</v></c>' % (ref, stil, v)
    return '<c r="%s" s="%d" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>' % (ref, stil, escape(_BOZUK.sub('', str(v or ''))[:32000]))


def xlsx(sayfalar, metin=False):
    """sayfalar: [(sayfa adı, başlıklar, satırlar)]. İlk satır kalın ve sabittir.

    metin: doldurulacak şablonda sütunlar "Metin" biçimindedir; Excel dosya numarasının ve telefonun başındaki sıfırı silmez."""
    b = io.BytesIO(); adlar = []
    with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as f:
        for n, (ad, bas, satir) in enumerate(sayfalar, 1):
            t = re.sub(r"[\[\]:*?/\\']", ' ', ad).strip()[:28] or 'Sayfa'; adlar.append(t if t not in adlar else '%s %d' % (t, n))
            en = [min(60, max([len(str(b_))] + [len(str(s[i] or '')) for s in satir[:300]]) + 2) for i, b_ in enumerate(bas)]
            f.writestr('xl/worksheets/sheet%d.xml' % n, _UST + '<worksheet xmlns="%sspreadsheetml/2006/main"><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><cols>' % _NS
                       + ''.join('<col min="%d" max="%d" width="%d" customWidth="1"%s/>' % (i, i, w, ' style="2"' if metin else '') for i, w in enumerate(en, 1)) + '</cols><sheetData>'
                       + ''.join('<row r="%d">%s</row>' % (r, ''.join(_hucre(r, i, v, 1 if r == 1 else 2 if metin else 0) for i, v in enumerate(s))) for r, s in enumerate([bas, *satir], 1)) + '</sheetData></worksheet>')
        N = range(1, len(adlar) + 1)
        f.writestr('xl/workbook.xml', _UST + '<workbook xmlns="%sspreadsheetml/2006/main" xmlns:r="%sofficeDocument/2006/relationships"><sheets>%s</sheets></workbook>' % (_NS, _NS, ''.join('<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (escape(a, {'"': '&quot;'}), i, i) for i, a in zip(N, adlar))))
        R = '<Relationship Id="rId%s" Type="' + _NS + 'officeDocument/2006/relationships/%s" Target="%s"/>'
        f.writestr('xl/_rels/workbook.xml.rels', _UST + '<Relationships xmlns="%spackage/2006/relationships">%s</Relationships>' % (_NS, ''.join(R % (i, 'worksheet', 'worksheets/sheet%d.xml' % i) for i in N) + R % (len(adlar) + 1, 'styles', 'styles.xml')))
        f.writestr('xl/styles.xml', _UST + '<styleSheet xmlns="%sspreadsheetml/2006/main"><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts><fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FFEAF1FB"/></patternFill></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs><cellXfs count="3"><xf fontId="0" fillId="0"/><xf fontId="1" fillId="2" applyFont="1" applyFill="1"/><xf numFmtId="49" fontId="0" fillId="0" applyNumberFormat="1"/></cellXfs></styleSheet>' % _NS)
        f.writestr('_rels/.rels', _UST + '<Relationships xmlns="%spackage/2006/relationships">%s</Relationships>' % (_NS, R % (1, 'officeDocument', 'xl/workbook.xml')))
        f.writestr('[Content_Types].xml', _UST + '<Types xmlns="%spackage/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>%s</Types>'
                   % (_NS, ''.join('<Override PartName="/xl/worksheets/sheet%d.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' % i for i in N)))
    return b.getvalue()
