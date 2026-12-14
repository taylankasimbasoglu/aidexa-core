# DS-02 / EXA-59 — Güvenli renk adayı doğrulaması

ChatGPT geliştirme kanalı, 13.12.2026. KAR-002 / EXA-64 yönetici tema gereksinimi için bağımsız hazırlık. Onaylanmış yeni tasarım veya yayın yetkisi değildir.

- factory-tokens.json güvenilir, sunucu denetimli kaynak olmalıdır; istemciden gelen fabrika manifesti kullanılmaz.
- theme-color-validator.mjs, yalnız açıkça izin verilen yedi bağlam ve token adını kabul eder. Kullanıcı renkleri tam #RRGGBB; fabrika kısa hex değerleri normalize edilir. Keyfi CSS, URL, alfa, sayısal değer, getter, prototip/constructor ve bilinmeyen alan reddedilir. Girdi değiştirilmez, CSS uygulanmaz.
- Düz sRGB seçili metin çiftleri 4.5:1 eşiğine göre hesaplanır; eşik kararı yuvarlanmamış oranla verilir. Başarısız fabrika çiftleri bile değiştirilmez; yeni adayın bu çiftleri geçmesi gerekir.
- Geçerli aday bile eligibleForPublish=false döndürür. Bu kod tek başına yayın kapısı değildir. DS-07 sunucu tarafı RBAC, CSRF, kayıt/versiyon, tüm gerçek bileşenlerde kontrast, focus/disabled, gradyan, audit ve atomik yayın/geri alma ayrıca gerekli. Login/marka ve layout tokenları bu ilk izin listesinde kilitlidir; bu bir teknik güvenli hazırlık, nihai kapsam kısıtlaması kararı değildir.
- Node testi: node shared/design-system/theme-color-validator.test.mjs
- Aynı modül fonksiyonları ve test fonksiyonu V8 çalışma ortamında 21/21 geçti; Node CLI ve gerçek tarayıcı çalıştırılmadı. Kaynaklar aşağıdaki PR dalına eklenir.
- 24 fabrika düz renk çiftinde 1 eşik altı çift var. Gerçek kullanım tespiti yapılmadan mevcut renk otomatik değiştirilmez. Bulgular candidate-contrast-baseline.json dosyasında.
- DS-01 bağımlılığı, PR incelemesi ve gerçek ekran karşılaştırması açık. Main/canlı/import/HTML/JS/CSS çalışma akışı değişmez.
