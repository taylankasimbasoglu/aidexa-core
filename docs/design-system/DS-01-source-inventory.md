# DS-01 / EXA-58 — Ortak tasarım kaynak envanteri

Kaynak: 5d64e0e8e5ef1b276ee31c4aaba02e9f7480c7f2. Linear: https://linear.app/taylankasimbasoglu/issue/EXA-58 . Referans: https://linear.app/taylankasimbasoglu/document/idexa-design-system-68235b57f426 .

## Kanıtlı statik bulgular
- Repo ağaç sonucu: 561 öğe, truncated=false.
- Portal ve Personel statik dizinindeki 15 HTML dosyası tek tek okundu; 13 dosyada ui-kit.css ve ui-kit.js birlikte referanslanıyor, 11 dosyada searchable-select.js referansı var. Bu sayılar gerçek çalışma veya bütün modül kapsamı değildir.
- portal/assets altında 73 SVG dosyası; ad ve blob SHA JSON envanterinde.
- Korunan PROTECTED-UI, V8/V10 referansları ve mevcut logo değiştirilmez.

| HTML | CSS kaynakları (dosya adı) | Ortak UI Kit | Aranabilir seçim |
|---|---|---|---|
| aidexa_people/static/calendar.html | management.css, ui-kit.css | Var | Var |
| aidexa_people/static/city.html | management.css, city.css, ui-kit.css | Var | Var |
| aidexa_people/static/content.html | management.css, ui-kit.css | Var | Var |
| aidexa_people/static/development.html | development.css, ui-kit.css | Var | Var |
| aidexa_people/static/feedback.html | development.css, feedback.css, ui-kit.css | Var | Var |
| aidexa_people/static/live-home.html | ui-kit.css | Var | Referans yok |
| aidexa_people/static/management.html | management.css, ui-kit.css | Var | Var |
| aidexa_people/static/releases.html | releases.css, ui-kit.css | Var | Referans yok |
| aidexa_people/static/retention.html | management.css, ui-kit.css | Var | Var |
| aidexa_people/static/self-leave.html | self-leave.css, ui-kit.css | Var | Var |
| aidexa_people/static/support.html | development.css, support.css, ui-kit.css | Var | Var |
| aidexa_people/static/training.html | training.css, ui-kit.css | Var | Var |
| portal/admin.html | ui.css, admin.css, ui-kit.css | Var | Var |
| portal/index.html | bootstrap.min.css, v10.css | Referans yok | Referans yok |
| portal/portal.html | portal.css | Referans yok | Referans yok |

## DS-02–06 için sonuç
1. V10, portal, admin ve Personel bağlamları ayrı token katmanları olarak ele alınır; kaynakta var olan renk/ölçüler korunur.
2. Ortak UI Kit ve AidexaSelect yeniden yazılmaz. Portal/index.html kendi V10 CSS ve portal.js kullanır. Sırf UI Kit referansı yok diye giriş veya portal ekranı değiştirilmez.
3. HTML referansının olmaması işlevin bulunmadığını kanıtlamaz. Dinamik bileşenler, JS yükleme ve şablonların tüm durumları daha sonra doğrulanır.
4. live-home.html gömülü stil içerir; bu tespit tek başına güvenlik açığı değildir. CSP, var olan davranış ve stil kapsamı incelemesi olmadan değiştirilmez.
5. SVG adları ve Git blob kimlikleri kayıtlı; görsel mükerrer, ölçü, lisans, gerçek kullanım ve erişilebilirlik DS-04 doğrulamasıdır.
6. DS-05 Sistem Yönetimi altında bileşen kataloğu; sentetik veri, mevcut ortak kod ve modül şablonu. DS-06 mevcut browser testlerini koruyarak genişletir.

## Kapanış kriterleri ve açık işler
- [x] GitHub ağacı ve statik ekran/asset referans matrisi
- [x] Korunacak referanslar ve mevcut ortak bileşenlerin kaynak envanteri
- [ ] Güncel katalog ile onaylı modül sınıflandırması eşlemesi
- [ ] Claude ile çalışan sürüm ve gerçek ekran farkları; canlı erişim gerektiren doğrulama
- [ ] Ekran/durum örnekleri, tasarım kullanım ve kapsam doğrulaması
- [ ] İnceleme/PR kabulü

Bu PR yalnız kaynak envanteridir. CSS/JS, runtime, test, menü, migration, canlı sunucu ve main değiştirilmemiştir. JSON programatik olarak oluşturuldu; gerçek tarayıcı ve regresyon testleri çalıştırılmadı. Açık DS-01 kriterleri korunur; sonraki token sözleşmesi yalnız bağımsız ve kanıtlı kaynak değerleriyle hazırlanabilir.
