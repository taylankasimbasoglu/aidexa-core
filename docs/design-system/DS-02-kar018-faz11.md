# DS-02 / EXA-59 — KAR-018 (KAR-016 Faz 1.1) uygulaması

Kaynak: main 5f2144d. Karar: EXA-57 KAR-018 (17.12.2026). Renk paketi SHA-256 38ca0ca74e7ecc8602dcffeb2c744753d36657ef2ae218241290e74ecb0757f1.
Bu dal yalnız kodlama ve GitHub testleri içindir. Canlıya alma ayrı kullanıcı onayına bağlıdır.

## K1 — Renk rolleri
- `shared/design-system/module-color-roles.json` dosyasında 160 satır ve 156 anahtar bulunur. Her satır kaynak dosya, satır, sütun, seçici ve özellik ile izlenir.
- 39 rol satırı (37 benzersiz kaynak konumu) yeni fabrika değerine taşındı. Değişen dosyalar: training, releases, development, support, self-leave, feedback ve city CSS.
  - 28 metin ve zemin satırı
  - 5 birincil işlem satırı (#315F97)
  - 4 odak satırı (#3C6DA8)
  - 2 metin satırı: 26 için #44546A, 131 için #34475D
- 8 kenarlık satırı değiştirilmedi (`measure-required`, aday değer #526781). Bunlar gerçek ekranda ölçülecek ve ayrı onaya sunulacak.
- Fabrika, D, JS, baskı, alfa ve 128 satırları korunur.

## K2 — Kontrast
- `theme-color-validator.mjs` için kurallar:
  - 4,5'in altındaki oran `LOW_CONTRAST` hatası verir ve yayını engeller.
  - 4,5 ile 7 arasındaki oran `BELOW_TARGET` uyarısı verir ve yayını engellemez.
  - Geçerli bir aday da yayın yetkisi vermez.
- 15 kayıtlı istisna `module-color-roles.json#contrast_exceptions` içindedir.

## K3 — Tipografi
- `typography-menu-policy.json` için kurallar:
  - Tipografi rol bazlı yönetilir.
  - Fabrika değeri 13px/1,45 'Segoe UI',Arial,sans-serif'tir ve görünür değişiklik yoktur.
  - Düzenlenebilir alanlar: aile, temel boyut, satır yüksekliği, rol ölçeği.
  - Gövde metni en az 12px olmalıdır.
- `validateTypography` şu durumlarda hata verir: alan dışı anahtar, geçersiz sayı, CSS enjeksiyonu ve 12px altı boyut.
- Yönetici arayüzü, kalıcı kayıt ve yetki EXA-64 (DS-07) kapsamındadır.

## K4 — Menü
- `portal/v10.css` içinde, 760 px ve altında daraltılmış masaüstü tercihi artık 64 px gösterir. Önceki değer 72 px idi.
- Diğer genişlikler değişmedi: 248, 220, masaüstü daraltılmış 72 ve mobil açık 218.
- `test_portal_token_preview_browser.py` testinin mobil daraltılmış beklentisi karara göre 72'den 64'e güncellendi.

## Testler
- `tests/test_kar018_design_decisions.py`: kaynak ile rol haritası arasındaki eşleşmeyi, istisnaları ve politika ile tokenlar arasındaki tutarlılığı denetler.
- `tests/test_kar018_menu_validator_browser.py`: gerçek v10.css ile 16 menü durumunu ve tipografi değerini ölçer, doğrulayıcıyı tarayıcıda çalıştırır.
- `theme-color-validator.test.mjs`: 179 Node testi.
