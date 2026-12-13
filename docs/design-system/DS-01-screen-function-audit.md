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
