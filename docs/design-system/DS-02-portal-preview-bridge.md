# DS-02 / EXA-59 — V10 ve portal token köprüsü
13.12.2026 — ChatGPT. KAR-002 gereksinimi için hazırlık, yeni renk veya yayın kararı değildir.

## Teslim
portal-preview-bridge.css, root düzeyinde iki açık işaretle etkinleşen önizleme adaptörüdür. V10 9 mevcut CSS değişkeni ve aktif menü renkleri; portal 13 mevcut CSS değişkeni. Mavi (tema işareti yok veya blue), Fluent Gri (slate), Gece (night), Mor (violet) eşleşmeleri. Bilinmeyen/uyuşmayan tema işareti adaptörü etkinleştirmez. V10 responsive --nav geçersiz kılınmaz. Mevcut sabit renkler, CSS yükleme, sidebar/flyout JS, logo, erişim ve A-28/29/31/32/33 davranışları değiştirilmez. Portal adaptörü factory-tokens.css ile birlikte yüklenmelidir; dosya yoksa portal adaptörünün bağımsız açılması güvenli değildir ve üretim entegrasyonunda bu önkoşul doğrulanmalıdır. Bu aşamada yalnız sentetik önizleme; serbest stil girişi veya yayın yok.

## Test kanıtı
Chromium 144.0.7559.96 / Playwright, yerel izole test:
AIDEXA_SELECTED_FIXTURE=1 CHROMIUM_PATH=/usr/bin/chromium python -u tests/test_portal_token_preview_browser.py
18/18 geçti (6 tema/işaret kombinasyonu x 1280,1024,390 genişliği). 7 hedef öğenin 10 computed style özelliği ve 9/13 orijinal değişkeni, yalnız token işareti ve köprü açık durumda fabrika eşitliği. V10 248/220/64/72/218 px sidebar durumları, flyout z-index 1050 ve transition 0s. Sayfa zemini değişimi, bilinmeyen tema ve önizlemenin kapatılması kontrolleri. Seçili CSS kural fixture'ları GitHub kaynaklarından çıkarıldı; tam CSS, ekranın JS davranışı veya piksel regresyonu bu testte yoktur. İlk ölçümde portal buton gölge animasyonu geçiş halindeydi; bekleme eklendi. Tek sayfa kullanımıyla test tekrarlandı. Nihai çalıştırma 18/18 geçti.

Kaynak: main ac056cd569c75b6c9f71daf2528b782a12e349bb, portal/v10.css blob 9a04b497aebe03bee7548c5ed0c1e196f8999c06, portal/ui.css blob 62ff3d9c4db7aebb2dcfe3ae0cb6415167514888. Yerel test ve GitHub blobları birebir:
- portal-preview-bridge.css 8689ca6e7d86e2cc6437bcfcca2ea2d98b0351d1
- test_portal_token_preview_browser.py 52774a695df659c0cd71304aeb923ad156f28f03
- v10-selected.css 301e8e63bd337f16d97caa4a4eda95164f99554e
- ui-selected.css 3c57e233d1645f6c3be38b5f41761191cd685896
- factory-tokens.css cd4dc052b6522869595864bc5129f59ea48657d8

Tam kaynak modunda çalışma komutu: CHROMIUM_PATH=/usr/bin/chromium python tests/test_portal_token_preview_browser.py (henüz çalıştırılmadı). Testin tam repo CSS moduna uygunluğu ve gerçek ekran davranışları Claude kabulünde doğrulanır.

## Açık kabul
DS-01 katalog ve gerçek ekran kabulü; tam CSS/JS, erişilebilirlik (V10 ikincil metin 4.2259:1 bulgusu), portal eksik token kaynağı hata güvenliği, gerçek bildirim/tablo tokenları, DS-03/04/07 runtime adaptasyonu, PR incelemesi. Main, canlı ve mevcut ekran kaynakları değişmedi.
