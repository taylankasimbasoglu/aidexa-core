# DS-02 — Bileşen önizleme köprüsü ve Chromium kanıtı

ChatGPT, 13.12.2026. EXA-59; DS-01 bağımlılığı açık. Mevcut tasarımın korunması ve KAR-002 için hazırlık. Yeni karar veya üretim entegrasyonu değil.

## Uygulama
component-preview-bridge.css yalnız eşleşen data-aidx-token-scope ve data-aidx-preview işaretli sentetik alanlarda, mevcut CSS ve factory-tokens.css sonrasında çalışır. UI Kit'in beş mevcut --ui-* değişkeni merkezi tokenlara bağlanır. Ekle ve ilişkili ikon/metin, alan yardımının açık/hover durumu, aranabilir seçim onay düğmesi, ikon ölçüsü, buton boşluğu, geri düğmesi; personel yönetiminde sayfa renk/font, kart ölçü/gölge, form köşesi kapsanır. A-33 bildirim ve tablo özgün kaynakları korunur; bunlar henüz dinamik token tüketicisi değildir. Motion ve JS değiştirilmez.

## Gerçek tarayıcı testi (sentetik izole ekran)
Yerel Chromium 144.0.7559.96 / Playwright; 1280x900 ve 390x900. Orijinal dosyalar ve fabrika token CSS yerelde Git blob SHA ile doğrulandı:
- ui-kit.css 08366aea8b22c2e5b106a0d59110ddde2547b508
- management.css e98115b8d87470d2e4a860af55ec5c1cdd893cb3
- update-notice.css 603fc434f02ab55209c4122742ff226aef1e7d94
- factory-tokens.css cd4dc052b6522869595864bc5129f59ea48657d8
- test edilen bridge 67401112543c26aa56559a703f4f882d2e49d1bd
- test betiği 19e03bf57d488ad17a3ae73d27fcc928d1f1b9df

CHROMIUM_PATH=/usr/bin/chromium python tests/test_design_token_preview_browser.py
Sonuç 2/2 viewport başarılı. 18 hedef öğe x 18 computed-style özelliği, işaret yok / yalnız token / köprü açık karşılaştırması; her viewport için başlangıç ile fabrika köprüsü PNG byte eşitliği. Hover, klavye odak kalınlığı, disabled, reduced motion ve sentetik renk değişiminde dış buton/bildirim korunumu. Test inline style ile yalnız sentetik değişim simüle eder; üretimde bu yöntem önerilmez. Gerçek uygulama JS, açılır alan yardımının body portalı, tam AidexaSelect davranışı, tüm ekranlar, CSP/SSO/DB, dinamik yayın ve erişilebilirlik kabulü test edilmedi. Bu kanıt DS-01 gerçek sunucu ve DS-06 bütünleşik kabulünü kapatmaz.

## Kalan işler
Gerçek scope ve overlay yerleşimi, V10 ve portal tema tüketicileri, tablo/bildirim tokenları, tüm durumlar, doğrulayıcı ile sunucu tarafı güvenli entegrasyon. Orijinal CSS/JS/HTML, main, Dockerfile, canlı ve veri tabanı değişmedi. DS-03 ve DS-07 bağımlılıkları devam eder.
