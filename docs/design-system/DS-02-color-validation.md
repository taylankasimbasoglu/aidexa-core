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

## Odak 3:1 yayın engeli ve durum tokenları (EXA-59, kullanıcı kararı 18.12.2026 23:44)

- Tema adayında odak göstergesi (`focus`, ui-kit ve dört portal kapsamı) zeminlerine karşı 3:1 (metin olarak kullanılırsa 4,5:1) sağlamazsa aday yayınlanamaz. `validateCandidate` odak denetimini varsayılan olarak `enforce` çalıştırır: `LOW_FOCUS_CONTRAST` hatası, `ok=false`. Yalnız açık `{focus:"report"}` seçeneği engellemez (yalnız `focusChecks`). Her sonuçta `focusChecks` bulunur (odak tokenı olmayan kapsamda boş liste). `eligibleForPublish` doğrulayıcıda yine daima `false`; yayın kapısı `theme.py` `_require_publishable` içinde `ok` değerine bağlıdır, diğer DS-07 koşulları (RBAC, dört göz, içerik özeti, sürüm) değişmedi.
- Python `theme_validation.validate_candidate` aynı davranışı verir; `FOCUS_RULES` JS dosyasından (JSON biçimli, `RULES` gibi) ayrıştırılır, bozuksa fail-closed. Taslak kaydı `LOW_FOCUS_CONTRAST` ile yapılabilir (`LOW_CONTRAST` gibi), yayın engellenir.
- Bulgu: ui-kit fabrika odağı `#8ab4ec` (K-7 seçilebilir) beyazda 2,14:1 ve `#f0f5fc` üzerinde 1,95:1 olduğundan, odak alanını geçersiz kılmayan her ui-kit adayı yayın engelini alır. Fabrika değeri bu PR'da değiştirilmedi (kullanıcı kararı bekler; öneri: K-7 varsayılanı `#3c6da8`).
- Merkezi durum tokenları K-8 (`central-tokens.json`): başarı, uyarı, hata, bilgi için `-text`, `-bg`, `-border`; metin kendi zemininde ve beyazda 4,5:1 üstü. Tanım: `aidexa_people/static/ui-kit.css` ve `portal/portal.css` `:root`; seçiciler `var(--aidx-<durum>-<parça>,<aynı değer>)` ile bağlıdır. Tek kaynak ile CSS eşitliği `tests/test_exa59_status_login_tokens.py` ile denetlenir.
