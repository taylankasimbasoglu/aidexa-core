"""Kontrast kontrolü: aidexa-core-v117 giriş teması (WCAG 2.x oran hesabı).

Her metin/zemin çifti için oran hesaplanır. Kural:
- küçük metin: oran >= 4,5:1
- büyük metin (>= 18,66px kalın veya >= 24px): oran >= 3:1

Çiftlerdeki renkler, aidexa.css içinde gerçekten bulunmalıdır; CSS'te bir renk
değişirse test başarısız olur ve tablo güncellenmek zorunda kalır.

Çalıştırma: python3 -m unittest identity/keycloak-theme/tests/test_contrast.py
"""

import pathlib
import re
import unittest

CSS = pathlib.Path(__file__).resolve().parents[1] / "aidexa-core-v117" / "login" / "resources" / "css" / "aidexa.css"

SMALL_MIN = 4.5
LARGE_MIN = 3.0

# (etiket, metin rengi, zemin rengi, büyük metin mi)
PAIRS = [
    ("Marka metni CORE / Tek Merkezde. (teal) — html zemini", "#006a72", "#dceaf5", True),
    ("Marka metni — gövde gradyanı orta", "#006a72", "#dbe8f4", True),
    ("Marka metni — gövde gradyanı koyu köşe", "#006a72", "#a9c9df", True),
    ("Marka metni — gövde gradyanı açık", "#006a72", "#edf5fb", True),
    ("GÜVENLİ GİRİŞ kaşesi — kart başlangıcı", "#006a72", "#fbfdff", False),
    ("GÜVENLİ GİRİŞ kaşesi — kart ortası", "#006a72", "#edf6fc", False),
    ("GÜVENLİ GİRİŞ kaşesi — kart sonu", "#006a72", "#e6f4f9", False),
    ("Şifremi unuttum / bağlantılar — kart ortası", "#006a72", "#edf6fc", False),
    ("Bağlantılar — kart başlangıcı", "#006a72", "#fbfdff", False),
    ("Alt yazı (subtitle) — kart ortası", "#40556b", "#edf6fc", False),
    ("Alt yazı (subtitle) — kart sonu", "#40556b", "#e6f4f9", False),
    ("Gri yardımcı metin (--muted) — kart başlangıcı", "#354d61", "#fbfdff", False),
    ("Gri yardımcı metin (--muted) — kart ortası", "#354d61", "#edf6fc", False),
    ("Gri yardımcı metin (--muted) — destek kutusu", "#354d61", "#d3eff6", False),
    ("Gri yardımcı metin (--muted) — html zemini", "#354d61", "#dceaf5", False),
    ("Dil seçici (--muted) — html zemini", "#354d61", "#dceaf5", False),
    ("Dil seçici (--muted) — kart ortası", "#354d61", "#edf6fc", False),
    ("Destek kutusu metni", "#23465c", "#e6f8fa", False),
    ("Destek kutusu metni — koyu uç", "#23465c", "#d3eff6", False),
    ("Başlık (ink) — kart ortası", "#0b243b", "#edf6fc", True),
    ("Girdi yer tutucusu — girdi zemini", "#5d7182", "#f9fcff", False),
    ("Giriş düğmesi beyaz yazı — koyu uç", "#ffffff", "#006a72", True),
    ("Giriş düğmesi beyaz yazı — gradyan sonu", "#ffffff", "#00616a", True),
]

# Bu renkler aidexa.css içinde literal olarak bulunmalı (değişirse test uyarır).
REQUIRED_LITERALS = {
    "#006a72", "#00616a", "#40556b", "#354d61", "#23465c", "#0b243b", "#5d7182",
    "#dceaf5", "#dbe8f4", "#a9c9df", "#edf5fb", "#fbfdff", "#edf6fc", "#e6f4f9",
    "#d3eff6", "#e6f8fa", "#f9fcff",
}


def _channel(c: int) -> float:
    c = c / 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * _channel(r) + 0.7152 * _channel(g) + 0.0722 * _channel(b)


def contrast(fg: str, bg: str) -> float:
    a, b = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (a + 0.05) / (b + 0.05)


class ContrastTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.css = CSS.read_text(encoding="utf-8").lower()

    def test_css_declares_required_colors(self):
        missing = sorted(c for c in REQUIRED_LITERALS if c not in self.css)
        self.assertEqual(missing, [], f"aidexa.css içinde bulunamayan renkler: {missing}")

    def test_every_pair_meets_threshold(self):
        failures = []
        for label, fg, bg, large in PAIRS:
            minimum = LARGE_MIN if large else SMALL_MIN
            ratio = contrast(fg, bg)
            if ratio < minimum:
                failures.append(f"{label}: {fg} / {bg} = {ratio:.2f}:1 (en az {minimum}:1)")
        self.assertEqual(failures, [], "\n".join(failures))

    def test_ratio_table_is_printable(self):
        # Tablo PR açıklamasına kopyalanır: python3 test_contrast.py --table
        for label, fg, bg, large in PAIRS:
            self.assertGreater(contrast(fg, bg), 1.0, label)


def table() -> str:
    rows = ["| Çift | Metin | Zemin | Oran | Eşik | Sonuç |", "| -- | -- | -- | -- | -- | -- |"]
    for label, fg, bg, large in PAIRS:
        minimum = LARGE_MIN if large else SMALL_MIN
        ratio = contrast(fg, bg)
        verdict = "geçer" if ratio >= minimum else "kalır"
        rows.append(f"| {label} | {fg} | {bg} | {ratio:.2f}:1 | {minimum}:1 | {verdict} |")
    return "\n".join(rows)


if __name__ == "__main__":
    import sys

    if "--table" in sys.argv:
        print(table())
    else:
        unittest.main(argv=[sys.argv[0]])
