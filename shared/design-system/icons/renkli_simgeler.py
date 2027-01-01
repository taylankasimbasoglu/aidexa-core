#!/usr/bin/env python3
"""KAR-053, KAR-061, KAR-063, KAR-066, FLO-K27, TES-K15: hava durumu, özel gün, arşiv, doküman yönetimi, çalışan, filo, bina ve tesis için renkli simge takımı (64x64, AIDEXA çizimi).

Kaynak: shared/design-system/icons/src/renkli/*.svg
Çıktı:  portal/insan_kaynaklari/renkli-simge.js ve bileşen kataloğunun "Renkli simgeler" bölümü.

  python3 shared/design-system/icons/renkli_simgeler.py            # üret
  python3 shared/design-system/icons/renkli_simgeler.py --check    # çıktılar güncel mi
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC = 'shared/design-system/icons/src/renkli'
JS = 'portal/insan_kaynaklari/renkli-simge.js'
CATALOG = 'aidexa_people/static/design-catalog.html'
BEGIN, END = '<!-- RENKLI-SIMGE:BEGIN (renkli_simgeler.py üretir, elle düzenlemeyin) -->', '<!-- RENKLI-SIMGE:END -->'
# Open-Meteo (WMO) hava kodu -> simge. Sunucudaki aidexa_people/city.py LABELS ile aynı kodlar (testlidir).
KOD = {0: 'acik', 1: 'az', 2: 'parcali', 3: 'kapali', 45: 'sis', 48: 'sis', 51: 'cisenti', 53: 'cisenti', 55: 'cisenti', 56: 'donan', 57: 'donan',
       61: 'hafif', 63: 'yagmur', 65: 'kuvvetli', 66: 'donan', 67: 'donan', 71: 'hafifkar', 73: 'kar', 75: 'yogunkar', 77: 'hafifkar',
       80: 's-hafif', 81: 's-yagmur', 82: 's-kuvvetli', 85: 's-kar', 86: 's-yogunkar', 95: 'firtina', 96: 'dolu', 99: 'dolu'}
AD = {'hava-acik': 'Açık', 'hava-az': 'Az bulutlu', 'hava-parcali': 'Parçalı bulutlu', 'hava-kapali': 'Kapalı', 'hava-sis': 'Sis', 'hava-cisenti': 'Çisenti',
      'hava-donan': 'Donan yağmur', 'hava-hafif': 'Hafif yağmur', 'hava-yagmur': 'Yağmur', 'hava-kuvvetli': 'Kuvvetli yağmur', 'hava-s-hafif': 'Hafif sağanak',
      'hava-s-yagmur': 'Sağanak', 'hava-s-kuvvetli': 'Kuvvetli sağanak', 'hava-hafifkar': 'Hafif kar', 'hava-kar': 'Kar', 'hava-yogunkar': 'Yoğun kar',
      'hava-s-kar': 'Kar sağanağı', 'hava-s-yogunkar': 'Yoğun kar sağanağı', 'hava-firtina': 'Gök gürültülü sağanak', 'hava-dolu': 'Dolu',
      'ozel-cocuk': 'Çocuğumun doğum günü', 'ozel-es': 'Eşimin doğum günü', 'ozel-kendi': 'Kendi doğum günüm', 'ozel-aile': 'Diğer aile doğum günü',
      'ozel-evlilik': 'Evlilik yıl dönümü', 'ozel-vefat': 'Vefat günü', 'ozel-diger': 'Diğer özel gün',
      'tesis-kapi': 'Kapı', 'tesis-pencere': 'Pencere', 'tesis-kepenk': 'Kepenk', 'tesis-ampul': 'Ampul', 'tesis-acik-rafli-dolap': 'Açık raflı dolap',
      'tesis-afet-sandigi': 'Afet sandığı', 'tesis-yangin-tupu': 'Yangın tüpü', 'tesis-elektrik-panosu': 'Elektrik panosu', 'tesis-su-vanasi': 'Su vanası', 'tesis-acil-cikis': 'Acil çıkış',
      'tesis-qr-etiketi': 'QR etiketi', 'tesis-yuk-asansoru': 'Yük asansörü', 'tesis-led-armatur': 'LED armatür', 'tesis-sistem-kasasi': 'Sistem kasası', 'tesis-guvenlik-kamerasi': 'Güvenlik kamerası',
      'tesis-yangin-algilama': 'Yangın algılama', 'tesis-gaz-dedektoru': 'Gaz dedektörü', 'tesis-yangin-dolabi': 'Yangın dolabı', 'tesis-merdiven': 'Merdiven', 'tesis-kutuphane-masasi': 'Kütüphane masası',
      'tesis-kutuphane-sandalyesi': 'Kütüphane sandalyesi', 'tesis-diger-parca': 'Diğer parça',
      'arsiv-belge': 'Belge', 'arsiv-kocan': 'Koçan', 'arsiv-paket': 'Paket', 'arsiv-klasor': 'Klasör', 'arsiv-koli': 'Koli', 'arsiv-sandik': 'Arşiv sandığı',
      'arsiv-raf': 'Raf', 'arsiv-dolap': 'Arşiv dolabı', 'arsiv-depo': 'Depo', 'arsiv-konum': 'Konum', 'arsiv-takvim': 'Takvim', 'arsiv-gelen': 'Gelen',
      'arsiv-saat': 'Bekleyen', 'arsiv-onay': 'Onaylandı', 'arsiv-ret': 'Reddedildi', 'arsiv-geciken': 'Geciken', 'arsiv-kisi': 'Kişi', 'arsiv-kalkan': 'Yetki',
      'arsiv-kilit': 'Kilit',
      'dokuman-oda': 'Doküman odası', 'dokuman-kutuphane': 'Kütüphane', 'dokuman-genel-durum': 'Genel durum', 'dokuman-arama': 'Detaylı arama',
      'dokuman-elimde': 'Üzerimdekiler', 'dokuman-dagitim': 'Dağıtım', 'dokuman-dijital-arsiv': 'Doküman arşivi', 'dokuman-yayin': 'Yayın',
      'dokuman-calisma': 'Taslak', 'dokuman-surum': 'Sürümler', 'dokuman-word': 'Word', 'dokuman-excel': 'Excel', 'dokuman-sunum': 'PowerPoint',
      'dokuman-pdf': 'PDF', 'dokuman-tarama': 'Taranmış doküman', 'dokuman-cizim': 'Çizim', 'dokuman-kalite': 'Kalite dokümanı',
      'dokuman-sozlesme': 'Sözleşme', 'dokuman-sablon': 'Form ve diğer tipler', 'dokuman-firma': 'Tedarikçi, firma',
      'calisan-erkek': 'Erkek çalışan', 'calisan-kadin': 'Kadın çalışan',
      'filo-arac': 'Araç', 'filo-gorev': 'Görev formu', 'filo-servis': 'Servis', 'filo-lastik': 'Lastik', 'filo-kaza': 'Kaza ve hasar', 'filo-ceza': 'Trafik cezası', 'filo-gider': 'Gider', 'filo-zimmet': 'Araç zimmeti', 'filo-demirbas': 'Demirbaş', 'filo-islem': 'Yapılan iş'}
ACILIS = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" fill="none" aria-hidden="true">'


def load(root=ROOT):
    out = {}
    for p in (root / SRC).glob('*.svg'):
        s = p.read_text(encoding='utf-8').strip()
        if not s.startswith(ACILIS) or not s.endswith('</svg>') or re.search(r'<(?!/?(?:svg|g|path|circle|ellipse|rect)\b)|\bon\w+=|href|style=|url\(', s):
            raise ValueError('Simge biçimi uygun değil: ' + p.name)
        out[p.stem] = s[len(ACILIS):-6]
    eksik = set(AD) ^ {k[:-5] if k.endswith('-gece') else k for k in out}
    if eksik:
        raise ValueError('Adı ya da çizimi eksik simge: ' + ', '.join(sorted(eksik)))
    sira = list(AD)
    return dict(sorted(out.items(), key=lambda x: (sira.index(x[0].removesuffix('-gece')), x[0].endswith('-gece'))))


def build(root=ROOT):
    s = load(root)
    js = ('/* KAR-053, KAR-061, KAR-063, KAR-066, FLO-K27: renkli hava durumu, özel gün, arşiv, doküman yönetimi, çalışan ve filo simgeleri. shared/design-system/icons/renkli_simgeler.py üretir, elle düzenlemeyin. */\n'
          '(function () {\n  var CIZIM = ' + json.dumps(s, ensure_ascii=False, indent=2).replace('\n', '\n  ') + ';\n'
          '  var KOD = ' + json.dumps({str(k): v for k, v in KOD.items()}) + ';\n'
          '  function svg(ad) { return Object.prototype.hasOwnProperty.call(CIZIM, ad) ? \'<svg viewBox="0 0 64 64" fill="none" aria-hidden="true">\' + CIZIM[ad] + \'</svg>\' : \'\'; }\n'
          '  /* Bilinmeyen kodda boş döner; ekran kendi çizgi simgesini gösterir. */\n'
          '  function hava(kod, gunduz) { var a = KOD[String(kod)]; return a ? (gunduz === false || gunduz === 0 ? svg(\'hava-\' + a + \'-gece\') : \'\') || svg(\'hava-\' + a) : \'\'; }\n'
          '  function ozelGun(tur) { return svg(\'ozel-\' + (tur.indexOf(\'yıl dönümü\') >= 0 ? \'evlilik\' : tur.indexOf(\'Vefat\') >= 0 ? \'vefat\' : tur.indexOf(\'doğum\') < 0 ? \'diger\' : tur.indexOf(\'Çocu\') >= 0 ? \'cocuk\' : tur.indexOf(\'Eş\') >= 0 ? \'es\' : tur.indexOf(\'Kendi\') >= 0 ? \'kendi\' : \'aile\')); }\n'
          '  window.AidexaRenkliSimge = { svg: svg, hava: hava, ozelGun: ozelGun };\n})();\n')
    li = lambda k: '<li>' + ACILIS.replace(' xmlns="http://www.w3.org/2000/svg"', ' width="48" height="48"') + s[k] + '</svg><span>' + AD[k.removesuffix('-gece')] + (' (gece)' if k.endswith('-gece') else '') + '</span><code>' + k + '</code></li>'
    html = (root / CATALOG).read_text(encoding='utf-8')
    a, b = html.index(BEGIN), html.index(END)
    govde = '\n<h3>Hava durumu</h3>\n<ul class="renkli-simge">\n' + '\n'.join(li(k) for k in s if k.startswith('hava')) + '\n</ul>\n<h3>Özel günler</h3>\n<ul class="renkli-simge">\n' + '\n'.join(li(k) for k in s if k.startswith('ozel')) + '\n</ul>\n<h3>Arşiv</h3>\n<ul class="renkli-simge">\n' + '\n'.join(li(k) for k in s if k.startswith('arsiv')) + '\n</ul>\n<h3>Doküman Yönetimi</h3>\n<ul class="renkli-simge">\n' + '\n'.join(li(k) for k in s if k.startswith('dokuman')) + '\n</ul>\n<h3>Çalışan</h3>\n<ul class="renkli-simge">\n' + '\n'.join(li(k) for k in s if k.startswith('calisan')) + '\n</ul>\n<h3>Araç ve filo</h3>\n<ul class="renkli-simge">\n' + '\n'.join(li(k) for k in s if k.startswith('filo')) + '\n</ul>\n'
    govde += '<h3>Bina ve Tesis</h3>\n<ul class="renkli-simge">\n' + '\n'.join(li(k) for k in s if k.startswith('tesis')) + '\n</ul>\n'
    return {JS: js, CATALOG: html[:a] + BEGIN + govde + html[b:]}


def main(argv=None):
    check, kotu = '--check' in (sys.argv[1:] if argv is None else argv), []
    for rel, icerik in build().items():
        p = ROOT / rel
        if not p.exists() or p.read_text(encoding='utf-8') != icerik:
            kotu.append(rel)
            if not check:
                p.write_text(icerik, encoding='utf-8')
    print(('Güncel değil: ' if check else 'Yazıldı: ') + ', '.join(kotu) if kotu else 'Güncel')
    return 1 if check and kotu else 0


if __name__ == '__main__':
    sys.exit(main())
