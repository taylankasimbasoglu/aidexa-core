# DS-02 / EXA-59 — Merkezi tasarım tokenları hazırlığı

Kaynak kanalı: ChatGPT. GitHub main ac056cd569c75b6c9f71daf2528b782a12e349bb. DS-01 bağımlılığı açıktır. Bu teslim hazırlık olup yeni tasarım kararı, aktif stil değişikliği veya yayın yetkisi değildir. KAR-002 admin tema düzenlemesi için ortak semantik isimler sağlar; DS-07 yönetici arayüzü, kalıcı kayıt, yetki ve yayın kontrollerini henüz uygulamaz.

## Üretilen kaynak
- factory-tokens.json: 10 bağlam, 113 kaynak değer. Her token kaynak dosyası, selector, property, occurrence ve Git blob kimliği ile izlenir.
- factory-tokens.css: yalnız data-aidx-token-scope ile isteğe bağlı CSS custom property tanımları. Var olan --bg/--ui-blue gibi değişkenleri yeniden tanımlamaz. Hiçbir HTML, JS, CSS yükleme, Dockerfile veya runtime rotası değiştirilmedi. Bağlamlar portal, V10, giriş, personel, yönetici ve ortak kit olarak ayrıdır; Fluent Gri son tanımı esas alır, önceki slate değerleri etkin fabrika tokenına taşınmaz.
- contrast-baseline.json: seçili opak düz renk çiftlerinin sRGB kontrast hesabı. 4.5 eşiği normal metin için ön kontroldür; gradient, gerçek computed style, focus, disabled, grafik ve erişilebilirlik kabulü değildir.

## Bileşen ve token ilişkisi
| Bileşen | Bağlam / token |
|---|---|
| V10 sidebar | v10 / sidebar-width, sidebar-collapsed-width, sidebar-tablet-width, sidebar-mobile-width, sidebar-mobile-expanded-width, sidebar-bg |
| V10 menü | v10 / menu-active-bg, menu-active-text |
| V10 panel/flyout | v10 / panel-radius, panel-shadow, flyout-radius, flyout-z-index |
| Portal renk temaları | portal-blue, portal-fluent-gray, portal-night, portal-violet / page-bg, surface, text, text-muted, accent, border |
| Portal buton hareketi | portal-common / button-motion, button-hover-transform, button-active-transform |
| A-31/A-29 ortak kit | ui-kit / button-primary, button-primary-hover, button-primary-text, border, text, focus, icon-width, icon-height, icon-stroke-width, back-radius |
| Giriş | login / brand, accent, page-bg, text, button-bg, button-radius |
| Personel yönetim | people-management / font, font-size, card-radius, card-padding, card-shadow, input-radius |
| Admin | admin-layout / sidebar-padding, topbar-height, content-padding, panel-padding |

## Doğrulama
113 tokenın kaynak selector/property/occurrence karşılığı denetlendi. JSON round-trip ve CSS deterministik üretimi kontrol edildi. 15 seçili renk çifti: 15 >=4.5, 0 <4.5. Eksik kontrast varsa otomatik renk değiştirilmez; gerçek kullanım ve kullanıcı onayı gerekli. Gerçek tarayıcı veya uygulama testi yapılmadı. CSS mevcut üretim akışına bağlanmadı. Kod henüz deploy edilmez.

## Açık işler
DS-01 kapanışı; tüm durumların/ölçülerin bileşen matrisine tamamlanması; gerçek ekran computed-style ve görsel karşılaştırma; CSP/erişilebilirlik; DS-03/04 tüketici adaptasyonu; DS-07 güvenli izinli dinamik değer doğrulaması; PR incelemesi. Kapsam ve mevcut renkler korunur. Fabrika snapshot'ındaki gradient/motion gibi sabit değerlerin admin tarafından serbest CSS olarak girilmesine izin verilmez.
