"""KAR-069: sol menünün seçili satır, üzerine gelince ve sayı yuvarlağı renkleri bütün modüllerde ortak değişkenden gelir."""
import re, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# dosya -> (menü satırının seçicileri, sayı yuvarlağı da var mı)
MENULER = {
    'portal/v10.css': (r'\.navbutton|\.groupbutton|\.appbutton|\.fly-row|\.nav-tip-item', True),
    'portal/insan_kaynaklari/menu.css': (r'\.sh-mi', True),  # İnsan Kaynakları, Araç ve Filo, Şartlı Bağış, Giyim Performans
    'portal/dokumantasyon/ekran.css': (r'\.sh-mi', 'yalniz'),  # seçili satır ve üzerine gelince menu.css'ten gelir
    'portal/arsiv/ekran.css': (r'\.ghr|\.gh|\.it', True),  # Arşiv ve Belge Koçan
    'portal/isg_modulu/index.html': (r'\.sh-mi', True),
    'aidexa_people/beden_olcu/ekran/panel.css': (r'\.sh-mi', True),
    'aidexa_people/gorevler/ekran/gorevler.css': (r'\.mo', False),
}


class MenuRenkleri(unittest.TestCase):
    def test_her_menu_ortak_renkleri_kullanir(self):
        for dosya, (_, sayi) in MENULER.items():
            metin = (ROOT / dosya).read_text(encoding='utf-8')
            for ad in (() if sayi == 'yalniz' else ('--menu-secili', '--menu-uzeri')) + (('--menu-sayi', '--menu-sayi-yazi') if sayi else ()):
                self.assertRegex(metin, r'var\(' + ad + r',', f'{dosya}: {ad} kullanılmıyor')

    def test_secili_satir_rengi_elle_yazilmaz(self):
        for dosya, (satir, _) in MENULER.items():
            metin = (ROOT / dosya).read_text(encoding='utf-8')
            # aynı seçici ikinci kez yazıldıysa ekranda sonuncusu geçerlidir (v10.css'in ilk satırındaki eski renk gibi)
            for secici, govde in {k.strip(): v for k, v in re.findall(r'([^{}]+)\{([^{}]*)\}', metin)}.items():
                if re.search(r'(?:' + satir + r')(?:\.single)?(?:\.on|\.sel|\.active|:has\(\.cur\)|\[aria-current="true"\])(?![\w-])\s*(?:,|$)', secici):
                    self.assertNotRegex(govde, r'background:#', f'{dosya}: {secici}')


if __name__ == '__main__':
    unittest.main()
