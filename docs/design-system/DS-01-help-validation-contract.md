# DS-01 — Alan yardımı ve form/sunucu kuralları karşılaştırması

14.12.2026 / ChatGPT. EXA-58. Kaynak main ac056cd569c75b6c9f71daf2528b782a12e349bb. Bu çalışma mevcut işlevlerin açıklamasını düzeltir; yeni izin iş kuralı veya yayın onayı değildir.

## Statik form kapsamı
15 HTML ekranında, label içinde tek görünür input/select/textarea bulunan statik kontrol adayları sözcüksel olarak tarandı. En yakın data-help-form ve UI Kit lookup sırasına göre 19/19 farklı alan sözlükle eşleşti. 18 native required bayrağı uyumlu; development/staff native required yok fakat development.js load/edit admin ve boş staff kontrolü yapar. Bu seçim toolbar kapsamındadır; native required farkı tek başına hata değildir. Tüm dinamik DOM, JS ve server-rendered alanları kapsamaz. Sözlüğün geri kalan 202 tanımının gerçek alan ve sunucu kuralı eşlemesi bu statik taramayla kapanmaz. Mevcut tam test_field_help_coverage_browser.py yeniden yazılmadı, bu turda çalıştırılmadı.

## Somut bulgular ve düzeltmeler
- retention: read/unread HTML 31–3650, required, native integer step; api.py retention_preview ve notification_retention.py run tamsayı sınırlarını uygular. Önizleme endpoint'i preview=True; batch 500. Okunan/okunmayan iki yardım metninde tamsayı, yalnız önizleme ve politika/veri değişmez açıklaması tamamlandı.
- self-leave: HTML days min=0.5,max=366,step=0.5. leave.py request_values başlangıcın geçmiş olmamasını, bitiş >= başlangıç, en fazla 365 gün farkı (dahil 366), pozitif tutar ve tarih aralığını aşmama şartlarını uygular. Başlangıç, bitiş ve gün sayısı yardım metinleri mevcut kuralları açıklayacak şekilde düzeltildi.
- **Açık iş kuralı farkı:** domain.amount en fazla iki ondalık basamağı kabul eder; request_values yarım günlük adımı zorlamaz. Örneğin aynı gün için 0.25 kaynak koşullarına göre doğrulamadan geçebilirken HTML bunu reddeder. Gerçek sunucuya istek yapılmadı. Kullanıcı/İK hangi hassasiyetin geçerli olduğunu doğrulamalı. Ortak amount değişikliği izin bakiyesi/İK onayı gibi başka işlemleri etkileyebilir; kural kendiliğinden değiştirilmez.
- leave-decision/charged: yönetim JS yalnız approve halinde etkin ve required; sözlük r=true ve açıklama yalnız onay sırasında der. Koşullu zorunluluk görsel etiketinin dinamik uyumu doğrulanacak; iş kuralı değiştirilmedi.

## Kaynak ve test kanıtı
field-help-texts.js sadece beş T açıklaması değişti; anahtar, örnek, r bayrağı ve çalışan işlev korunur. PR36 commit 884e254c, yeni blob 29a7252891eb0d8f6192528cbda7889dd3636bbf. Eski sözlük envanteri main kaynak anlık görüntüsü olarak geçerli; bu değişiklik yeni karar değildir.
Yeni test tests/test_help_validation_contract_browser.py commit 9bd9a803, blob 087ed9458d1e174ce29008d54a2f16750766b52a, yerel betikle eşleşti. Gerçek Chromium/Playwright: 5 alan yardım/required kontrolü + 2 form sınır grubu = 7/7 PASS; toplam 10 native number sınır girdisi başarılı. Özgün retention.html, self-leave.html, ui-kit.css, ui-kit.js Git blob kimlikleri doğrulandı. Düzeltilen sözlük bölümü UTF-16 uzunluk 866 / FNV-1a 0xc1775d eşleşti, AIDEXA_HELP_FRAGMENT izole modu kullanıldı. Tam sözlük modu depoda hazır ama çalıştırılmadı. Ağ kapalı, gerçek API/DB yok; sunucu kuralları kaynak karşılaştırmasıdır, backend yürütme testi değildir.

Kaynak doğrulama: api.py blob 69aa2a0602a61a3eb871669d8a1af5a920922eb6; leave.py f95ba47aef909bbd34fce41a52857f27accc5913; domain.py ba396b8262f83442ff90c2809c844c0e0cbdf9e4; notification_retention.py ca8acd044c6be7212f4c7e0e3da8ee5365fbaaa0.

## Kapanış
DS-01 2/6 kesin kabul. Dinamik form/sözlük mutabakatı, gerçek ekran ve bütünleşik test, 13 modül karar mutabakatı, PR kabulü açık. DS-02 ve bağımlı işler ilerletilmedi. Değişen yardım dosyası taslak dalda; main ve canlıya uygulanmadı.
