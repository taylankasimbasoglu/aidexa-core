# DS-01 / EXA-58 — Ekran ve bileşen kaynak denetimi

14.12.2026 — ChatGPT. Main ac056cd569c75b6c9f71daf2528b782a12e349bb. Yalnız kaynak denetimi; yeni karar, çalışma zamanı testi veya yayın değildir. KAR-001 sıralı kapanış kapısı geçerli.

## Kanıt ve yöntem
15 HTML ve 14 ana JS dosyasının blob kimlikleri 29/29 Git ağacı ile eşleşti. Üç JSON grubu HTML/JS literal markup, e/el/node/document.createElement sabit etiket çağrıları, olay ataması, fetch, disabled/hidden/aria ve id referansı işaretlerini saklar. Bunlar sözcüksel göstergelerdir; yorum, template, dinamik üretim, ortak yardımcı, olay delegasyonu, SSR nedeniyle yanlış pozitif/negatif olabilir. Sayı işlev veya çalışan bileşen sayısı değildir. Görsel-only veya eksik işlev tanısı, onaylı gereksinim ve gerçek yürütme kanıtı olmadan verilmez.

| Ekran | HTML buton | DOM buton çağrısı | Form H/DOM | Tablo H/DOM | Filtre H/JS | Pencere H/JS | Grafik H/JS | Olay işareti | ID referansı | Test adayı |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| calendar.html | 3 | 8 | 1/1 | 0/0 | 0/0 | 0/0 | 0/0 | 13 | 9/9 | 1 |
| city.html | 1 | 4 | 0/2 | 0/0 | 0/0 | 0/0 | 0/0 | 4 | 1/1 | 1 |
| content.html | 0 | 2 | 0/1 | 0/0 | 0/0 | 0/0 | 0/0 | 3 | 0/0 | 2 |
| development.html | 5 | 3 | 0/1 | 1/0 | 1/0 | 0/0 | 0/0 | 10 | 8/8 | 1 |
| feedback.html | 6 | 3 | 0/1 | 1/0 | 1/0 | 0/0 | 0/0 | 12 | 10/10 | 1 |
| live-home.html | 45 | 8 | 0/5 | 0/0 | 0/0 | 3/0 | 1/0 | 27 | 10/10 | 3 |
| management.html | 0 | 3 | 0/1 | 0/1 | 0/0 | 0/0 | 0/0 | 11 | 0/0 | 3 |
| releases.html | 2 | 8 | 0/1 | 1/0 | 0/0 | 0/0 | 0/0 | 10 | 2/3 | 1 |
| retention.html | 1 | 0 | 1/0 | 0/0 | 0/0 | 0/0 | 0/0 | 1 | 4/4 | 0 |
| self-leave.html | 2 | 1 | 1/0 | 1/0 | 0/0 | 0/0 | 0/0 | 4 | 6/6 | 0 |
| support.html | 4 | 2 | 0/1 | 1/0 | 1/0 | 0/0 | 0/0 | 10 | 8/8 | 1 |
| training.html | 0 | 9 | 0/4 | 0/2 | 0/0 | 0/0 | 0/0 | 19 | 0/1 | 1 |
| admin.html | 8 | 3 | 0/2 | 0/1 | 0/0 | 1/0 | 0/0 | 10 | 2/2 | 1 |
| index.html | 14 | 0 | 0/1 | 0/0 | 0/1 | 1/0 | 0/2 | 29 | 7/9 | 1 |
| portal.html | 1 | 0 | 1/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0 | 0/0 | 0 |

## Kalan kanıtlar
- 4 id için ana JS sabit dize referansı görülmedi; ikinci incelemede kaynak bağlantıları belirlendi: releases/training back normal href; portal globalSearch data-action=search; profileBtn data-profile. Dinamik çalışma henüz doğrulanmadı; bu dört kayıt eksik işlev olarak sınıflandırılmaz.
  - aidexa_people/static/releases.html: back
  - aidexa_people/static/training.html: back
  - portal/index.html: globalSearch, profileBtn
- 12/15 ekrana dosya adıyla test adayı eşlendi. Aday atanmayan ekranların dolaylı kapsaması kontrol edilmeli.
  - aidexa_people/static/retention.html
  - aidexa_people/static/self-leave.html
  - portal/portal.html
- 5 mevcut test dosyası tam kaynak okundu. Bunlar pytest test_* fonksiyonu değil, main() üzerinden doğrudan çalışan Playwright betikleridir. Hiçbiri bu turda çalıştırılmadı.
  - tests/test_ui_standard_browser.py: 0 tanım, 48 assert işareti.
  - tests/test_searchable_select_browser.py: 0 tanım, 38 assert işareti.
  - tests/test_field_help_coverage_browser.py: 0 tanım, 5 assert işareti.
  - tests/test_portal_v10_browser.py: 0 tanım, 142 assert işareti.
  - tests/test_live_home_browser.py: 0 tanım, 20 assert işareti.
- portal/portal.html sunucu giriş formu olabilir; ana JS yokluğu kusur sayılmaz.
- Gerçek çalışan sürüm/ekran, 13 katalog yerleşimi, güncel karar tam metni ve PR kabulü açık. DS-01 2/6 kesin kabul; DS-02 ve sonraki bağımlı geliştirme bekler. Mevcut UI ve main değişmez.

## Kaynak grupları
- docs/design-system/screen-audit-01.json: 31e363274b813e54ec9e239eaee5803b6709a030
- docs/design-system/screen-audit-02.json: 8540e178bbcb8db7d049cb2f029f9fe1da446121
- docs/design-system/screen-audit-03.json: f259f6dd36e3d9d607259ea30d0b46c33c851671


## 14.12.2026 — Güncel test kapsamı ve kanıt (ChatGPT)

Önceki 12/15 isim eşlemesi ilk taramadır, güncel test envanteri screen-audit-index.json'dadır. test_self_leave_ui.py mevcut doğrudan talep/iptal/CSRF/version betiği (bu turda çalıştırılmadı); test_field_help_coverage_browser.py retention ve self-leave alan yardımı kapsamı; test_notification_retention.py ve test_retention_holds.py arka uç mock testleri; test_portal_denied_page.py 403/404/503 ve rol kontrolü kaynakları okundu, çalıştırılmadı. 15/15 ekran için en az bir ilgili test adayı (giriş şablonunda kısmi sunucu hata/ret kapsamı); bu tam test kapsamı değildir.

Yeni tests/test_retention_leave_state_browser.py: Git blob de889802522690ad5aa9732870ea5037338482fc yerel çalıştırılan betikle birebir. Orijinal 4 HTML/JS Git blob eşleşmesi kontrol edildi. Yerel Chromium/Playwright, sentetik fetch ve ağ engeli, dış script/link kaldırılıp ana JS yüklenerek 9/9 PASS: retention alt sınır geçersiz/no request, önizleme payload/CSRF, 500 sonrası tekrar, ilk 403 engeli, kapalı politika önizleme; self-leave doğrulanmamış bakiye, personel dışı, 403 sonrası eski kayıt/bakiye temizliği, 409 sürüm çakışması/CSRF. Gerçek imha veya sunucu isteği yok. CSS, ortak JS, gerçek API/DB ve SSO kabulü değildir.

portal/app.py kaynak incelemesi: anonim /giris -> /giris/baslat -> Keycloak authorize_redirect; servis hatası 503. portal.html içindeki login dalını gerçek giriş ekranı kabul etmek hatalı olur. Gerçek yönlendirme, OIDC/MFA ve sunucu kabulü açık. DS-01 kapanış kapısı değişmedi; 2/6 kesin kabul; DS-02 ve diğer bağımlı işlere geçilmedi.


## 14.12.2026 — Ortak UI Kit tarayıcı davranışı (ChatGPT)

Main ac056cd569c75b6c9f71daf2528b782a12e349bb. Yerel Chromium 144.0.7559.96 / Playwright. Mevcut tests/test_searchable_select_browser.py, blob 896417623a16810c96aca62b69ef4aa593efe7eb; searchable-select.js 202f050b9d19c4b8ec1d4bd72874046545820931; ui-kit.css 08366aea8b22c2e5b106a0d59110ddde2547b508. Git blobları birebir doğrulandı. Mevcut A-32 betiği değiştirilmeden python -u tests/test_searchable_select_browser.py ile exit 0 ve PASS: >8 otomatik, Türkçe arama/vurgu, klavye, Esc, gruplar, çoklu seçim, ekleme, ARIA ve native form değerleri. Sentetik fixture, gerçek API/yetki kabulü değildir.

Yeni tests/test_ui_kit_isolated_states_browser.py, commit 5cf76e76, blob 1470367bed63257023f14f61d93d943911c07424, yerel çalıştırılan kodla birebir. Orijinal ui-kit.js blob 1d802c61d057844c37bc9e29516b8baa96c0deed ve ui-kit.css yukarıdaki SHA. 1280 ve 390 px, her birinde 3 davranış grubu, 6/6 PASS, exit 0: A-28 içerik/ARIA/tek açık/ESC odağı/dış tıklama; A-29 breadcrumb/back, A-31 SVG ikon/idempotence, dinamik alan ve cleanup; modal içi tooltip ve Escape. İlk route tabanlı test yerel ağ politikası ERR_BLOCKED_BY_ADMINISTRATOR ile engellendi. set_content ve yerel script/style ile ağ engelli fixture kullanıldı. İlk mobil deneme zaman sınırında kesildi; sentetik form alanlarına ek yerleşim boşluğu ve 4 saniyelik işlem timeout eklenerek her iki genişlikte tekrar başarı elde edildi. Üretim kodu değiştirilmedi. Bu test sentetik yardım sözlüğü kullanır; tam field-help-texts.js sözlüğü, sıkışık gerçek mobil formlar, CSP, ortak helper'ların tüm sayfalardaki birlikte davranışı, portal sidebar/flyout/menü ve gerçek sunucu kabulü değildir. Mevcut daha kapsamlı test_ui_standard_browser.py, test_field_help_coverage_browser.py, test_portal_v10_browser.py ve test_live_home_browser.py bu turda çalıştırılmadı.

Kapanış 2/6 kesin kabul, DS-01 açık. 13 modül yerleşimi, gerçek ekran/karar mutabakatı, bütünleşik bileşen kabulü ve PR incelemesi bekliyor. Main ve mevcut UI/JS, deploy, canlı değişmedi. DS-02'ye geçilmedi.


## 14.12.2026 — Portal menü ve tam yardım sözlüğü kaynak denetimi (ChatGPT)

Yerel Chromium 144.0.7559.96 / Playwright; test_portal_menu_isolated_browser.py commit 7f31a73d, blob c669da28bb759263c5fc8cf23b9d910db741af44 yerel betikle eşleşti. Main portal/portal.js blob a8c5154e3e8844eda4eedab88d40b903433c0bd7, satır 91,105,106–141 parçaları yerelde UTF-16 uzunluğu ve FNV-1a 32-bit transfer kontrolü ile eşleşti. AIDEXA_EXCERPT_DIR modu çalıştı; depo modu tüm kaynak blobu eşleşmesini zorunlu kılar, henüz çalıştırılmadı. 1280/390 px, her birinde beş davranış grubu, 10/10 PASS: hover/tek flyout/alt menü kapatma, klavye/Home/End/Esc ve bölüm genişletme, adlandırılmış modül sekmesine açma çağrısı, dış tıklama ve sidebar toggle, profil menüsü/sentetik yetki görünümü/çıkış iptali, Ctrl+K ve Türkçe arama/boş sonuç. Testte sentetik CSS/DOM, izinli katalog/context, icon/modal/routing/window.open adaptörleri var; pointer event ve doğrudan toggle çağrıları kullanıldı. Tam portal görseli, gerçek olay delegasyonu, gerçek navigasyon/çıkış, CSP/SSO/DB ve tam yetki kabulü değildir.

A-28 field-help-texts.js blob d62a2079ea86319dbddf415a1b8a674b6821a0c2: tüm tanımlar sınırlandırılmış kaynak parser ile incelendi; kaynak kod çalıştırılmadı. 38 grup, 221 alan, 221 dolu açıklama, 124 zorunlu, 97 isteğe bağlı, 81 örnek, 15 home-settings döngü alanı, 0 eksik zorunluluk bayrağı ve 0 alan override. Ayrıntı field-help-dictionary-audit.json (9352cafa). Gerçek ekran alanlarının sözlükle eşleştirilmesi, sunucu kuralları ve tam field-help-coverage betiği açık.

DS-01 2/6 kesin kabul; 13 modül yerleşimi, güncel karar metinleri, Claude gerçek ekran/sürüm kanıtı, bütünleşik kabul ve PR incelemesi açık. Kaynakların özgün CSS/JS/HTML, main, canlı ve DS-02 değişmedi.
