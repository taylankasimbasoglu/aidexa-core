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


## 14.12.2026 — Dinamik yardım ve CI devamı

- [Kabul #134](https://github.com/taylankasimbasoglu/aidexa-core/actions/runs/49168763583): PostgreSQL/birim paketi 439 test (55 skip, OK); portal imajı/duman testi başarılı. 7 tarayıcı betiği geçti; eski `ui-kit.js` blob sabitlemesi yüzünden 8. betik durdu. 678c0fb commit'inde yalnız manuel fragment doğrulamasına SHA sabitlemesi bırakıldı; depo testinde güncel kaynak çalıştırılır. [Kabul #135](https://github.com/taylankasimbasoglu/aidexa-core/actions/runs/49169166586) kayıt anında sürüyor.
- 678c0fb: kurumsal içerik haber, yardım bedeli ve günlük mesaj formları `content.validate` ile uyumlu alan sınırları; sabit bedelde 0,01–1.000.000.000/iki ondalık, serbest tutarda alan devre dışı ve payload null. Yerel Chromium 144.0.7559.96: 1280 ve 390 pikselde 3'er grup, 6/6 PASS. Tam `content.js` blob e6b0ebf; yardım parçaları UTF-16/FNV (2180,3044312884) ve (3936,2146756582); sentetik DOM/API, tam CSS/CSP kabulü değil. Yeni depo tarayıcı betiği ve management CSS/searchable select regresyonu CI'da çalıştırılacak.
- Koşullu yardım: eğitim tamamlama ve doğrulama kaynağı, destek mesajı/yönlendirme, eğitim oturumu yer/sertifika, şehir fotoğrafı yayın başlık/kaynak/dosya; mevcut backend kurallarına göre opt-in durum etiketi ve native zorunluluk. Ek testler mevcut kapsam betiklerine işlendi; tam kabul henüz doğrulanmadı. Eğitim saatinin UI 0,25 adımı ve backend iki ondalık kabulü ayrıca kayda alındı; izin günü gibi mevcut hassasiyet değiştirilmedi.
- DS-01 3/6; Claude teslimi tamam. 33 katalog sahiplik kararı, tam dinamik yardım/ekran kapsamı ve nihai PR kabulü açık. Main/canlı değişmedi.


## 14.12.2026 — Güncel kabul ve form mutabakatı

- #135 ve #136 başarı: 439 test, 55 skip, 384 başarılı; 31 tarayıcı betiği. #137 ve #139 takvim senaryosu/CSP hatası; a6454257 ile test düzeltilmiş, #140 PostgreSQL kabulü geçmiş ve tarayıcı akışı sosyal personel yeni kayıt testinde durmuş. İK sosyal test başarılı. Sentetik `set_content` sayfası HTTPS UUID bağlamını garanti etmez; mevcut diğer testlerdeki gibi yalnız fixture içinde UUID fallback eklendi. Üretim UUID üretimi değiştirilmedi. Tam CI doğrulaması bekleniyor.
- 616752fa: takvim tarih/hedef sözleşmesi 13/13 kaynak fonksiyon testi; fe4d7229: anket ve özel gün 21/21; a6454257: yaşam haberi 8/8; 1b33c101: sürüm notu 17/17; 103602d5: portal yönetimi 19/19. Kaynak fonksiyon testleri tam tarayıcı kabulü değildir.
- /admin: admin_backend.py mevcut 3–64 ASCII kullanıcı adı, 254 karakter ad/soyad/e-posta, 16–128 parola ve kontrol karakteri kuralları form ile eşlendi; uygulama/rol sayıları mevcut katalogdan. MFA/rol güvenliği, API ve OPS-07 değişmedi. Gerçek kullanıcı verisi veya hesap yazması yok. Tam aday kabulü açık.
- Güncel sözlük 38 grup / 223 alan (kaynak çalıştırma sayımı, eski statik tarama baseline korunur). DS-01 3/6; kalan katalog 33, hassasiyet kararları, bütünleşik kabul ve PR incelemesi.
- Çalışma ilkesi (kullanıcı onayı): Önce mevcut kaynak, mevcut kurumsal karar, mevcut veri yapısı ve testler incelenecek; yalnızca doğrulanmış eksiklikler üzerinde değişiklik yapılacak.

- Sıralı kabul ilkesi (kullanıcı onayı): Aktif işlem yeşile dönmeden bir sonraki işleme geçilmeyecek. Yeşil yalnız geliştirme, gerekli testler ve kabul doğrulandığında verilir. Sarı/kırmızı aktif işte kalınır; yeni bağımlı geliştirme açılmaz. Aktif sıra: Yaşam Haberleri regresyon kabulü → Portal Yönetimi tam tarayıcı kabulü → izin günü hassasiyet kuralı → eğitim saati hassasiyet kuralı. Bekleyen kabul, tamamlanmış kabul değildir.


## 14.12.2026 — İzin günü hassasiyeti / sıralı kabul

- #144 ve #146 bütünleşik kabulü başarılı: 439 test, 55 skip, 384 başarılı ve 32 tarayıcı betiği. Yaşam Haberleri ve Portal Yönetimi aday kabulü tamamlandı. #146, izin günü değişikliğinden önceki adaydır.
- Kullanıcı onayı: yeni personel taleplerinde 0,5 günlük adımlar; İK onayı ve izin bakiyesi iki ondalık olarak korunur. 57634d05 `request_values` Decimal modulo kontrolü; ortak `domain.amount`, `decision_values`, DB numeric(7,2), geçmiş kayıtlar ve UI değişmedi. İki mevcut test genişletildi.
- Bağımsız yerel yeniden doğrulama: tests/test_leave.py Git blob c47460ea471e2341b69a65168ca400415380bb95, ilgili domain/leave/uuid kaynak parçaları FNV-1a/UTF-16 uzunluk eşleşmesi, 18/18 unittest PASS; geçersiz talep store.tx açmaz (Mock). Tam depo/gerçek DB testi değildir.
- Yerel Chromium 144.0.7559.96: özgün self-leave.html (8aaaa41e8f77ad0c7a25c4c21d02a7686951f0e5) ve self-leave.js (a6c6cd79f2e69fa9c474dcb769417bf11fa90f47) Git blob birebir doğrulandı. Dış CSS/script kaldırılmış, mock fetch, ağ engelli; 1280 ve 390 pikselde 2'şer grup, 4/4 PASS: 0,75/1,25/2,01 geçersiz no-write, 0,5/1/1,5/366 native valid, 1,5 gönderim, iptal, CSRF/version. Tam CSS/CSP/HTTP/PostgreSQL kabulü değildir.
- 57634d05 için commit Actions runs=0 ve check-runs=0; son dal CI #146 (önceki aday). Mevcut workflow pull_request veya main push ile tetikleniyor; workflow_dispatch mevcut değil. Bağlı araçta yeni workflow dispatch yok. Eski SHA testini tekrar çalıştırmak kabul kanıtı olmaz. Bu nedenle izin işi sarı ve eğitim saati başlatılmadı; yeni aday CI kanıtı bekleniyor. Main/canlı değişmedi, otomasyon duraklatılmış durumda.


## 14.12.2026 — İzin günü nihai kabulü ve eğitim saati hassasiyeti

- İzin günü: #155 SHA d07b8bd9, acceptance ve portal-image success; 454 test / 399 başarılı / 55 skip, 32 tarayıcı betiği PASS. Yarım gün ve İK iki ondalık testleri, geçersiz talep no-write, CSRF/version, talep/iptal doğrulandı. Sıra 03 yeşil. Güncel main 9831ef50 ile aday birleştirme çakışması giderildi; main değişmedi.
- Sıra 04: Kullanıcı 15 dakikalık standardı onayladı. Mevcut training.js oturum ve katılım min/step 0,25 saat; training_sessions.hours_value iki ondalık, migration 032 numeric(6,2), learning_record dakika tam sayı. Yalnız hours_value Decimal modulo kontrolü eklenir. Pozitif 0,25 saat katları, üst sınır 1000; katılmadı sıfır, kısmen zorunlu, katılım toplamı aşamaz; mevcut kurallar korunur. Doğrudan gelişim kaydı dakika hassasiyeti, geçmiş satırlar, şema, API yetkileri, rapor ve dönüşüm değişmez. Eski 0,25 katı olmayan oturumlar salt okumada aynen kalır; yeniden kaydetmede yeni kural geçerlidir (mevcut UI zaten bu değerleri kabul etmiyordu). Kurumsal Linear belgelerinin tam içeriği erişilebilir değil; kullanıcı onayı esas alındı. Birim, PostgreSQL ve browser testleri genişletildi; yeni kabul sonucu bekleniyor. Sıra 04 sarı, sıra 05 başlamadı.


## 14.12.2026 — Eğitim saati nihai kabulü ve bütünleşik regresyon kapsamı

- #156 SHA bcf1c30f: iki iş success; 457 test, 402 PASS, 55 skip; 32/32 browser betiği. test_quarter_hour_increments, test_session_and_participant_precision, test_quarter_hour_transfer_and_rejection gerçek PostgreSQL PASS; eğitim browser, izin, sosyal, portal PASS. Sıra 04 yeşil.
- Sıra 05 kapsam denetimi: 55 skip tamamı eksik flask_session/authlib/cachelib; admin_reverify 16, mfa_policy 8, portal_logout 6, portal_people_mount 9, portal_token_refresh 16. Mevcut acceptance/Dockerfile.browser yalnız kök requirements, Flask, playwright kuruyordu; portal/requirements.txt pinleri eklenir, pip check ve açık import preflight eklenir. Üretim bağımlılıkları, uygulama, güvenlik politikası, test beklentileri, test komutları değişmez. Tam kapsam yeniden kabulü bekleniyor; atlanan testler başarılı sayılmaz. Node20 checkout uyarısı ayrı teknik borç, mevcut kapsam dışında. Sıra 05 sarı, katalog başlamadı.


## 14.12.2026 — Sıra 05 nihai regresyon kabulü

#157 SHA 1e47e6c2: 457/457 test PASS, 0 skip, 32/32 bağımsız tarayıcı betiği, portal-image success. Önceki 55 test bağımlılık eklemesiyle yürütüldü. ResourceWarning ve checkout Node20 deprecation ayrı teknik borç; gerçek SSO/canlı kabulü değildir. Sıra 05 yeşil; sıra 06 katalog karar paketi aktif. Personel ve Organizasyon işlev geliştirmesi Claude, ortak DS ChatGPT. Main/canlı değişmedi.
