> **SALT OKUNUR KOPYA** — Düzenleme yalnız Linear'da yapılır. Bu dosyaya elle karar eklenmez.
> **Belge:** IDEXA Design System
> **Kaynak:** <https://linear.app/taylankasimbasoglu/document/idexa-design-system-68235b57f426>
> **Linear kimliği:** `0f6f9822-a387-40ae-b85a-6022fd51beb2`
> **Sürüm (Linear updatedAt):** `2026-12-15T17:33:58.413Z`
> **İçerik SHA-256:** `b1fe53cb1008387595664cbc8a1e039be10df1845bcfbb7cab6e07cf9c184f71` (yalnız bu üst bilgiden sonraki özgün içerik üzerinden)
> **Yetkili kaynak:** Linear

<!-- AIDEXA-GOVERNANCE-HEADER-END -->
# IDEXA Design System — CURRENT

Sürüm: 1.0 • 13.12.2026 • Ortak tasarım ve arayüz referansı
Belge adı kullanıcı talebindeki yazımla IDEXA Design System; ürünün mevcut AIDEXA CORE adı ve orijinal logosu değişmez. Bu doküman tüm AIDEXA modülleri, ChatGPT, Claude Code ve gerektiğinde Codex için ortak arayüz standardıdır. Onaylı tasarım kodu birincil görsel referanstır. Belge, mevcut tasarımı yeniden tasarlama yetkisi vermez.

## 1. GitHub'da mevcut tasarım altyapısı — doğrulanmış envanter

Kaynak tabanı: [5d64e0e8e5ef1b276ee31c4aaba02e9f7480c7f2](<https://github.com/taylankasimbasoglu/aidexa-core/commit/5d64e0e8e5ef1b276ee31c4aaba02e9f7480c7f2>). GitHub main kaynak ağacı 561 öğe, eksiksiz ağaç sonucu; portal/assets içinde 73 SVG dosyası. Bu sayılar anlık kaynak envanteridir, bütün modüllerde kullanıldığının veya canlıda çalıştığının kanıtı değildir.

| Kaynak | Mevcut işlev |
| -- | -- |
| [PROTECTED-UI.md](<https://github.com/taylankasimbasoglu/aidexa-core/blob/main/PROTECTED-UI.md>) | V8 Benim Sayfam, V10 Çalışma Sayfam, orijinal logo, flyout/filtre/liste ve eski işlevlerin korunması |
| [reference/AIDEXA-Benim-Sayfam-V8.html](<https://github.com/taylankasimbasoglu/aidexa-core/blob/main/reference/AIDEXA-Benim-Sayfam-V8.html>), [reference/work-template.html](<https://github.com/taylankasimbasoglu/aidexa-core/blob/main/reference/work-template.html>) | Korunan referans HTML; örnek içerik canlı veri değildir |
| [ui/work-template.html](<https://github.com/taylankasimbasoglu/aidexa-core/blob/main/ui/work-template.html>), [ui/workspace.css](<https://github.com/taylankasimbasoglu/aidexa-core/blob/main/ui/workspace.css>) | Tarihsel çalışma şablonu; farklı sürüm ölçüleri V10 ile karıştırılmamalı |
| [portal/v10.css](<https://github.com/taylankasimbasoglu/aidexa-core/blob/main/portal/v10.css>) | Çalışma alanı, menü, flyout, üst bar, KPI, panel, form, tablo, buton, responsive |
| [portal/ui.css](<https://github.com/taylankasimbasoglu/aidexa-core/blob/main/portal/ui.css>) | Ana portal kartları, temalar, gradient, 3D/gölge ve etkileşim |
| [portal/portal.css](<https://github.com/taylankasimbasoglu/aidexa-core/blob/main/portal/portal.css>), [portal/admin.css](<https://github.com/taylankasimbasoglu/aidexa-core/blob/main/portal/admin.css>) | Portal giriş/marka ve yönetim ekranlarına ait ayrı görünüm |
| [ui-kit.css](<https://github.com/taylankasimbasoglu/aidexa-core/blob/main/aidexa_people/static/ui-kit.css>), [ui-kit.js](<https://github.com/taylankasimbasoglu/aidexa-core/blob/main/aidexa_people/static/ui-kit.js>) | A-28, A-29, A-31, A-32 ortak bileşenleri; AidexaUI, ikon, geri, breadcrumb, yardım |
| [field-help-texts.js](<https://github.com/taylankasimbasoglu/aidexa-core/blob/main/aidexa_people/static/field-help-texts.js>), [searchable-select.js](<https://github.com/taylankasimbasoglu/aidexa-core/blob/main/aidexa_people/static/searchable-select.js>) | Alan açıklamaları ve AidexaSelect; mevcut veri giriş davranışını korur |
| [update-notice.css](<https://github.com/taylankasimbasoglu/aidexa-core/blob/main/aidexa_people/static/update-notice.css>), [update-notice.js](<https://github.com/taylankasimbasoglu/aidexa-core/blob/main/aidexa_people/static/update-notice.js>) | A-33 sürüm/yenilik duyurusu |
| [portal/portal.js](<https://github.com/taylankasimbasoglu/aidexa-core/blob/main/portal/portal.js>), [portal/catalog.json](<https://github.com/taylankasimbasoglu/aidexa-core/blob/main/portal/catalog.json>) | Menü/katalog ve SVG çizim kaynakları |
| [portal/assets](<https://github.com/taylankasimbasoglu/aidexa-core/tree/main/portal/assets>), [ui/assets/logo.png](<https://github.com/taylankasimbasoglu/aidexa-core/blob/main/ui/assets/logo.png>) | Modül SVG kütüphanesi ve korunan logo |
| [test_ui_standard_browser.py](<https://github.com/taylankasimbasoglu/aidexa-core/blob/main/tests/test_ui_standard_browser.py>) | Playwright, gerçek HTML/CSS/JS ve sentetik fetch; gerçek HTTP/DB kabulü değildir. |

## 2. Korunan görünüm ve marka

V8 Benim Sayfam, V10 Çalışma Sayfam ve gerçek AIDEXA logosu korunur. PROTECTED-UI.md'de logo SHA-256 fd1133b4d1a9daf61df40ed309735c845b5a8823da31214ce33ff0157967946e olarak kayıtlıdır (bu incelemede binary yeniden hash edilmedi). Login/yetki değişmez. Demo şablon gerçek veriye bağlanmadan canlı işlev sayılmaz. Mevcut katalogda eski 10 grup bulunuyor; güncel A/B/C/D/E sınıflandırmasına geçiş kullanıcı onayıyla ayrı iş, sessiz yeniden adlandırma yok.

## 3. V10 doğrulanmış renk ve tipografi

| Rol | Değer |
| -- | -- |
| Zemin / kart / kenarlık | #F3F5F7 / #FFFFFF / #DFE5EC |
| Ana metin / ikincil metin | #243348 / #68768A |
| Tema mavisi / açık mavi | #3C6DA8 / #E7EFF9 |
| Birincil buton / hover | #3E6FA9 / #345D8F |
| Düzenle metni / kenarlığı | #34475D / #CBD4DE |
| Düzenle hover zemin / kenarlık | #F0F5FC / #7A9AC2 |
| Focus | #8AB4EC (3 px, 2 px offset) |
| Menü aktif zemin / yazı | #DFEAFB / #285B95 |
| Flyout seçili zemin / yazı | #E5EDF8 / #315F94 |
| Başarılı durum | #E7F2EB zemin, #326B4C yazı |
| Bekleyen durum | #FFF0DA zemin, #915D19 yazı |
| Kapalı durum | #ECEEF1 zemin, #667082 yazı |
| Okunmamış bildirim | #9B5465 |
| Tipografi | Segoe UI, Arial, sans-serif; gövde 13px/1.45, sayfa başlığı 23px, form/tablo 12px, küçük metin 11px |

Ayrı ekran bağlamları: portal/portal.css yeşil marka #087C65, #0CB387; portal/ui.css varsayılan mavi tema #086BDF/#139BFF, slate, night, violet temaları ve onaylı Fluent Gri slate geçersiz kılmaları (accent #006EE8/#1597FF, side #263241, background #E0E6EC, surface #F7F9FC). Bunlar V10 iş ekranı paletiyle zorla birleştirilmez. Her token ekran bağlamı ile kaydedilir; tek global renk seçimi henüz onaylı değil.

## 4. Menü ve çalışma alanı

V10 sidebar geniş 248px, dar 72px; <=1150px geniş 220px; <=760px dar 64px, mobil geniş 218px. Üst bar 58px, içerik 20px padding (mobil 12px), max 1800px. Menü satırı min 38px, radius 7px; sidebar sticky ve ayrı kaydırma. A-20 Ayarlar/Yönetim alt sabit bölüm; profil korunur. A-16 ikon sağında sabit konumlu flyout, tek açık, fareyle açılış/ayrılış, ESC/dış tıklama; flyout/navigation animasyonu kapalı. Çalışma alanı yerleşimi, filtre ve listeyi bozmadan menü aç/kapat. Mobil dokunma ve klavye davranışlarının gerçek tarayıcı kabulü ayrıca doğrulanır. Grup → uygulama → alt bölüm ve yetkili görünürlük. Menüde görünürlük yetkilendirme yerine geçmez.

## 5. Buton, efekt, ikon

A-31 Ekle/Yeni: mavi dolgu #3E6FA9, beyaz artı SVG; hover #345D8F. Düzenle: beyaz, #CBD4DE kenarlık, #34475D metin, mavi kalem SVG; hover #F0F5FC/#7A9AC2. ui-btn/btn-add/btn-edit; 150ms renk/kenarlık geçişi, focus outline, metin tek satır. Tablo işlem sütunu kırılmaz. Disabled işlem yapılmaz; reduced-motion geçişi kapatır. V10 operasyon butonlarına ana portal kartlarının hareketli 3D efekti otomatik uygulanmaz. Portal ui.css kart/buton hover translateY(-2px), active translateY(1px), 160ms; ekran bağlamına ait.
SVG: portal.js viewBox 0 0 24 24, currentColor, fill none, stroke 1.65, round cap/join; ui-kit.js plus/pencil/back, .ui-ico 16px stroke 2. Genel V10 ikon 18px, alt menü 16px, buton 15px; renkli modül SVG'leri portal/assets. Bu iki ikon çizim türünü ayrı tut; ikon adı, kaynak, kullanım ve erişilebilir ad kütüphanesine bağla. Kullanıcıya görünür işlev ikonları metin/aria-label ile açıklanır; dekoratif ikon aria-hidden. Orijinal SVG kütüphanesi öncelikli; tekrar çizim, emoji/harf ikonu kullanımı yeni standart olarak kabul edilmez.

## 6. Ortak bileşenler — kaynakta mevcut

* A-28 alan yardımı: label yanında ? 20px, açıklama/örnek/zorunlu veya isteğe bağlı; tek açık popover, ESC/dış tıklama, klavye ve odak dönüşü. field-help-texts.js merkezi metin.
* A-29 geri düğmesi ve breadcrumb: başlığın solunda, ana sayfada gereksiz geri yok, aria-current, aynı kaynak yolu. AidexaUI body data-crumb-module/-url ile Personel dışı bağlamı destekler.
* A-32 aranabilir select: 8'den fazla seçenek veya data-searchable; Türkçe harf duyarlı arama, optgroup, klavye, çoklu seçim çipleri; yerel select gerçek değer kaynağı, data-ss-addable yalnız yetkili ekleme adaptörüyle. ARIA listbox/combobox.
* Kart/panel: V10 panel ve KPI radius 8px, ince kenarlık, hafif gölge. Dört KPI sütunu, mobil iki; responsive chart ve form grid. Tablo sabit başlık, zebra, hover, işlem sütunu, sıralama, sayfalama, boş durum. Filtreler ve arama korunur.
* A-33 Yenilikler: sağ alt 20px/18px, yatay düz dikdörtgen açık gri #EEF1F5, 0 radius/gölge, max 560px; koyu başlık, ayrı yeni/güncellendi/düzeltildi türleri, uygun buton ve odak. Duyuru dağıtım değildir.
* Modal/yardım/notification, rapor ve grafik erişilebilirliği mevcut komponentleri korur; tamamlayıcı standartlar aşağıdaki geliştirme işidir.

## 7. Eksiklik ve güncelleme analizi — öneri, onaylanmış yeni görsel karar değil

1. DS-01 Kaynak ve ekran matrisi: farklı portal/V10/admin/personel stil bağlamlarını, her modülün tükettiği CSS/JS ve korunan prototipleri tek envantere bağla; güncel katalog ile eski 10 grup/29 uygulama/87 bölüm ilişkisini doğrula. Canlı ekran ve kaynak farkını Claude ile tespit et.
2. DS-02 Design tokens: mevcut değerleri anlamlı adlar, tipografi, ölçü, spacing, radius, shadow, z-index ve motion tokenları olarak versiyonla; bağlam bazlı tema. Hex değerleri toplu değiştirme. Başarı/uyarı/hata/bilgi kontrastı ve tema davranışı ölçülmeden uygunluk ilan etme.
3. DS-03 Ortak bileşen kütüphanesi: ui-kit ve AidexaSelect tekrar kullanılabilir kapsamda paketle. Ekle/düzenle/geri mevcut; kaydet, sil, iptal, onay, reddet, dışa aktar, yenile, filtrele, yükleniyor/disabled/boş/hata gibi eksik veya modül bazında farklılaşan durumları envanterle ve onaya sun. Ortak form/tablo/modal/toast/filtre/sayfalama/kart/KPI/graph örnekleri; API hatası ve çift gönderim kontrolü. Mevcut davranışları koru.
4. DS-04 SVG ve navigasyon standardı: 73 SVG için ad/anahtar/bağlam/ölçü/erişilebilir ad ve lisans/kaynak envanteri; mevcut çizimi koru, eksik ve mükerrerleri ayır. V10 sidebar/flyout, responsive, odak ve filtre korunması için ortak shell sözleşmesi.
5. DS-05 Görsel bileşen kataloğu ve modül şablonu: GitHub içinde gerçek CSS/JS ile çalışan örnek sayfa; tüm onaylı temalar, buton durumları, form, menü, tablo, kart, grafik, bildirim, boş/hata ekranı. Türkçe, orijinal logo, sentetik veri. Yeni modül başlangıç şablonu ve kullanım rehberi. Figma/Storybook yeni zorunlu bağımlılık değildir.
6. DS-06 Tasarım kalite kapısı: mevcut Playwright testi korunur ve kapsam genişletilir; masaüstü/mobil, klavye, reduced-motion, kontrast, taşma, sidebar açıldığında çalışma alanı/filtre korunumu, gerçek işlev ve yetki negatif testleri, görsel regresyon. Eski fonksiyonlar silinmez. Ölçüm ve kabul kanıtı olmadan yeşil yok.

İlk inceleme CSS/JS ve kaynak ağacı temellidir; tüm modül ekranlarını çalıştırıp karşılaştırmadım. Bu nedenle eksik olduğu kesinleşmeyen bileşenler "envanter ve doğrulama gerekli" olarak değerlendirilir. Gerçek sunucu, responsive görsel ve kontrast ölçümleri henüz yapılmadı.

## 8. Yeni modül geliştirme kontrol listesi

- [ ] Güncel doküman, PROTECTED-UI, V8/V10 ve modül tasarım kararı okundu.
- [ ] Var olan bileşenler/tokens/ikonlar kullanıldı, yeni yerel stil gerekçesi kaydedildi.
- [ ] Türkçe menü/etiketler, gerçek logo ve mevcut navigasyon korundu.
- [ ] Tüm buton durumları, form hatası, loading/empty, filtre, sayfalama ve responsive ele alındı.
- [ ] Erişilebilirlik ve sunucu tarafı yetki kontrolü doğrulandı.
- [ ] Mevcut testler korunarak yeni test/ekran görüntüsü kanıtı PR'a bağlandı.
- [ ] Tasarım farkı kullanıcıya gösterildi, yeni görsel kural onaylanıp bu belgeye işlendi.
- [ ] REL kontrollü yayın süreci ile dağıtım/aktivasyon ayrı.

## 9. Yönetim ve revizyon

ChatGPT ortak tasarım ve kaynak geliştirme koordinasyonu; Claude gerçek tarayıcı/sunucu kabulü ve entegrasyon; Codex gerektiğinde bağımsız inceleme. Kullanıcı onaylı tasarımın sahibi. Yeni modül kendine özel palette, sidebar, ikon, buton üretmez; gerekli istisna bu belgede tarih/kapsam/karar ile kayıtlı olur. Tasarım belgesi ile GitHub çalışan kodu birlikte güncellenir. Güncel Linear görevleri Proje Çalışmaları İş Listesi ve Görev Takibi belgesinden bulunur. Bu belge tek başına kaynak kod veya canlı değişiklik değildir.

Revizyon 1.0: 13.12.2026 — mevcut kaynak envanteri ve A-16/20/28/29/31/32/33 standardı bir araya getirildi; altı geliştirme önerisi oluşturuldu. Yeni palet ve efekt seçimi yapılmadı.

## Ek — Uygulama iş kayıtları

[DS ana paket EXA-57](<https://linear.app/taylankasimbasoglu/issue/EXA-57>) ve [DS-01 EXA-58](<https://linear.app/taylankasimbasoglu/issue/EXA-58>), [DS-02 EXA-59](<https://linear.app/taylankasimbasoglu/issue/EXA-59>), [DS-03 EXA-60](<https://linear.app/taylankasimbasoglu/issue/EXA-60>), [DS-04 EXA-61](<https://linear.app/taylankasimbasoglu/issue/EXA-61>), [DS-05 EXA-62](<https://linear.app/taylankasimbasoglu/issue/EXA-62>), [DS-06 EXA-63](<https://linear.app/taylankasimbasoglu/issue/EXA-63>) oluşturuldu. Önerilen iş kanalı ve kabul kriterleri issue açıklamasında; güncel durum oradan okunur. [Merkezi iş listesi](<https://linear.app/taylankasimbasoglu/document/proje-calismalari-is-listesi-ve-gorev-takibi-12a6ed1bc5c0>) ve [Merkezi Koordinasyon](<https://linear.app/taylankasimbasoglu/document/merkezi-koordinasyon-023035fd95e5>) ortak giriş noktalarıdır.

## Kullanıcı önceliği ve kapsam — 13.12.2026

DS ilk geliştirme önceliğidir. DS-05 kapsamında Sistem Yönetimi altında Tasarım Standartları ve Bileşen Kütüphanesi, etkileşimli renk/tema ve token örnekleri, normal/hover/focus/active/disabled/loading butonları, SVG galerisi, sidebar/flyout, form alanları, grafikler, tablo/filtre, kart, modal, bildirim ve hata/boş durumları, kaynak kod örnekleri ve yeni modül şablonu hazırlanacaktır. Katalog yalnız sentetik veri ve yetkili erişim; üretim kaydı yazmaz. Mevcut kodlanmış ve onaylı görünümler korunur. Yeni renk/efekt örnekleri tasarım önerisi olup ayrıca onaylanır. İş kaydı: [https://linear.app/taylankasimbasoglu/issue/EXA-62](<https://linear.app/taylankasimbasoglu/issue/EXA-62>).

## KAR-001 — 13.12.2026 · Onaylı ortak karar yönetimi

Kullanıcı kararı: onaylanan kararın ayrıntısı tek yetkili ilgili modül tasarım veya konuya ait CURRENT belgesinde; özeti, karar kodu ve kaynak/issue bağlantısı [Merkezi Karar Yönetimi — CURRENT](<https://linear.app/taylankasimbasoglu/document/merkezi-karar-yonetimi-current-2eb76d0581e4>) içinde tutulur. Yalnız yürürlükteki kararlar ve kimlikleri korunur; geçersiz karar içerikleri, eski karar satırları ve yenilendi notları kaldırılır. Öneri, karar onayı ve uygulama ayrı statülerdir. Modüller arası karar tek asıl kaynağa bağlanır. Her oturumda dört ortak belge ve ilgili modül kararı okunur. Geçmiş karar uzlaştırması: [GOV-01](<https://linear.app/taylankasimbasoglu/issue/EXA-65>).

## KAR-002 — Yönetici kontrollü tema ve renk yönetimi

Onaylanan gereksinim: Yetkili admin uygulama içinden tema ve renk sistemini değiştirebilmeli; renk değişikliği için kod güncellemesi veya yeni yazılım sürümü gerekmemeli. Mevcut fabrika temaları korunur. DS-07 / [EXA-64](<https://linear.app/taylankasimbasoglu/issue/EXA-64>). Teknik önizleme, taslak, RBAC, token doğrulaması, kontrast, atomik yayın, audit ve geri dönüş önerileri issue'da tanımlanmıştır; ayrıntılar teknik tasarım ve kabulde kesinleşir. Mevcut görünüm henüz değiştirilmedi.

### KAR-002 — Güncel renk kapsamı

Kullanıcı onayı: 13.12.2026, ChatGPT görüşmesi; sınıf DS; kayda geçiren ChatGPT. İlk 35 düzenlenebilir renk alanı nihai kapsam değildir. Mevcut ve yeni modüllerin tema, renk ve bileşen kapsamındaki uygun renk alanları envanterlenip güvenli düzenleme kapsamına alınmalı; bileşik renk/gradient/gölge gibi değerler keyfi CSS yerine tipli bileşenlerle ele alınmalıdır. Korumalı marka/logo, işlevsel ve erişilebilirlik sınırları korunur. Kapsam ve kabul tamamlanmadan bağımlı DS görevine geçilmez. İlgili <issue id="b7cfb304-4ec2-4011-8c71-1ee1342b54c9" label="EXA-59" href="https://linear.app/taylankasimbasoglu/issue/EXA-59/ds-02-merkezi-tasarim-tokenlari-ve-tema-standardi" /> ve <issue id="4c64db13-6c6d-4cf6-a4d3-bf11fc22d3d4" label="EXA-64" href="https://linear.app/taylankasimbasoglu/issue/EXA-64/ds-07-yonetici-kontrollu-merkezi-tema-ve-renk-yonetimi" />. Bu karar mevcut renklerin değiştirilmesi veya canlı yayın onayı değildir.

## KAR-003 — Sabit üst çubuk, sol menü ve sayfa başlık kartı (tüm sistem)

**14.12.2026 · Kaydırmada sabit alanlar** *(Claude sohbeti; kullanıcı talimatı Merkezi Yönetim Paneli ekran görüntüsüyle: "bu bölge sabit kalmalı. aşağı insek bile ayrıca sol menü de sabit kalmalı"; kaynak sorular: "Sayfa aşağı kaydırılınca hangi alanlar sabit kalsın?" → "Üst başlık çubuğu + sol menü" ve "Ek olarak sayfa başlık kartı da"; "Bu kural nerede geçerli olsun?" → "Tüm sistemde"; "Bunu tasarım kurallarına da ekle")* — **Onaylandı**
**Karar:**

1. Tüm sistemde (Merkezi Yönetim Paneli, Çalışma Sayfam, Benim Sayfam, personel ve tüm modül ekranları) sayfa aşağı kaydırıldığında şu alanlar yerinde sabit kalır:
   * Üst başlık çubuğu (sayfa adı, kullanıcı adı, Yenile / Çıkış gibi üst eylemler),
   * Sol menü (kendi içinde ayrı kayar; içerik kayarken yerinden oynamaz),
   * Sayfa başlık kartı (ör. "Kurumsal erişim yönetimi" kartı).
2. Yalnız bu alanların altındaki içerik kayar.
3. Mevcut onaylı görünüm (V8/V10, renkler, menü daraltma A-16, flyout) değişmez; yalnız kaydırma davranışı eklenir. Dar ekranda (mobil) davranış DS-04 kapsamında kullanıcıya gösterilerek kesinleşir.

**Gerekçe:** Uzun sayfalarda gezinme, kullanıcı ve sayfa bağlamı her an görünür kalır.
**Reddedilen:**

* Yalnız Merkezi Yönetim Paneli'nde uygulanması.

**Şema:**

```
┌ sol menü (sabit) ┬ üst başlık çubuğu (sabit)          ┐
│                  ├ sayfa başlık kartı (sabit)           ┤
│                  │ ↕ içerik (yalnız bu bölüm kayar)  │
└──────────────────┴──────────────────────────────────┘
```

**Karar kaydı (KAR-001):**

* Ana sınıf: DS
* Kararın alındığı kanal: Claude (Sunucu düzeni sohbeti; canlı Merkezi Yönetim Paneli kabulü sırasında)
* Kullanıcı onayının verildiği kanal ve tarih: Claude sohbeti, 14.12.2026 00:33 (seçenekli soru + talimat)
* Kaynak referansı: <issue id="deea4f0e-570e-4946-85f5-29713a5faf66" label="EXA-61" href="https://linear.app/taylankasimbasoglu/issue/EXA-61/ds-04-svg-ikon-sidebar-ve-flyout-ortak-standardi" />, <issue id="f560895a-be88-4fd9-bcfb-d88b9ca7d269" label="EXA-67" href="https://linear.app/taylankasimbasoglu/issue/EXA-67/ops-07-canlida-yonetici-ayarlar-admin-acilmasi" />; doğrulanmış sohbet bağlantısı yok
* Kayda geçiren kanal: Claude
* Geliştirme sorumlusu: DS kanalı (önerilen ChatGPT, DS-04 / <issue id="deea4f0e-570e-4946-85f5-29713a5faf66" label="EXA-61" href="https://linear.app/taylankasimbasoglu/issue/EXA-61/ds-04-svg-ikon-sidebar-ve-flyout-ortak-standardi" />); canlı kabul Claude
* Etkilenen modüller: tüm modüller, Merkezi Yönetim Paneli, Çalışma Sayfam, Benim Sayfam
* İlgili Linear görevleri: <issue id="deea4f0e-570e-4946-85f5-29713a5faf66" label="EXA-61" href="https://linear.app/taylankasimbasoglu/issue/EXA-61/ds-04-svg-ikon-sidebar-ve-flyout-ortak-standardi" />, <issue id="f560895a-be88-4fd9-bcfb-d88b9ca7d269" label="EXA-67" href="https://linear.app/taylankasimbasoglu/issue/EXA-67/ops-07-canlida-yonetici-ayarlar-admin-acilmasi" />

## KAR-004 — Yönetim Paneli kullanıcı ve yetki formları: tam sayfa, geniş (yatay) düzen

**14.12.2026 · Yatay form düzeni** *(Claude sohbeti; kullanıcı talimatı "Yeni kullanıcı" penceresi ekran görüntüsüyle: "burasıda yatay olsun."; kaynak soru: "Yönetim Paneli'ndeki kullanıcı ve yetki pencereleri nasıl yatay olsun?" → "a+b" yani geniş düzen + tam sayfa)* — **Onaylandı**
**Karar:**

1. Merkezi Yönetim Paneli'ndeki kullanıcı ve yetki formları (Yeni kullanıcı, kullanıcı düzenle, uygulama yetkileri) dar pencere yerine tam sayfa olarak açılır; sabit üst çubuk ve sol menü (KAR-003) görünür kalır.
2. Form geniş (yatay) düzenlenir: Kullanıcı adı, Ad, Soyad ve E-posta tek sırada yan yana durur (dar ekranda alt alta iner).
3. Uygulama izinlerinde grup başlığı satırı tam kaplar; o gruba ait uygulama kartları başlığın altında 3–4 sütun yan yana dizilir. Grup başlıkları kartların arasına karışmaz.
4. Düğmeler mevcut standarda göredir (SVG ikonlu, proje mavisi, hover/odak efekti; A-31).

**Gerekçe:** Uzun izin listesi tek bakışta okunur; dar pencerede bozulan grup düzeni düzelir.
**Reddedilen:**

* Yalnız izin listesinin düzeltilmesi (pencere dar kalır).

**Şema:**

```
[ sabit üst çubuk ]
[menü] | Kullanıcı adı | Ad | Soyad | E-posta |
        | ── Küresel Araştırma ve Kaynak Geliştirme ────── |
        | [□ uygulama] [□ uygulama] [□ uygulama]        |
        | ── Sosyal Yardım Hizmetleri ─────────────────── |
        | [□] [□] [□] [□]                               |
```

**Karar kaydı (KAR-001):**

* Ana sınıf: DS
* Kararın alındığı kanal: Claude (canlı Merkezi Yönetim Paneli kabulü sırasında)
* Kullanıcı onayının verildiği kanal ve tarih: Claude sohbeti, 14.12.2026 00:36 (seçenekli soru)
* Kaynak referansı: <issue id="ded2f21f-405a-4e8c-8abe-c8c62685d1c4" label="EXA-11" href="https://linear.app/taylankasimbasoglu/issue/EXA-11/rel-10-sistem-yonetimi-arayuzu-ve-bildirimler" />; doğrulanmış sohbet bağlantısı yok
* Kayda geçiren kanal: Claude
* Geliştirme sorumlusu: kesinleşmedi (önerilen: REL-10 / <issue id="ded2f21f-405a-4e8c-8abe-c8c62685d1c4" label="EXA-11" href="https://linear.app/taylankasimbasoglu/issue/EXA-11/rel-10-sistem-yonetimi-arayuzu-ve-bildirimler" /> kanalı ChatGPT; canlı kabul Claude)
* Etkilenen modüller: Merkezi Yönetim Paneli
* İlgili Linear görevleri: <issue id="ded2f21f-405a-4e8c-8abe-c8c62685d1c4" label="EXA-11" href="https://linear.app/taylankasimbasoglu/issue/EXA-11/rel-10-sistem-yonetimi-arayuzu-ve-bildirimler" />

## KAR-005 · 14.12.2026 — Organizasyon şemasında her koordinatörlük (direktörlük) farklı renkte

**Kaynak soru:** Taylan: "her bir koordinatörlük farklı renkte olacak."

**Karar:** Organizasyon şemasında her koordinatörlük (direktörlük) ve ona bağlı müdürlük, birim ve kişi kartları kendi rengindedir; şemada renk açıklaması bulunur. Mevcut renkler: Kaynak Geliştirme ve İletişim mor, Uluslararası İlişkiler mavi, Yardım ve Afet mercan, Yönetim Hizmetleri yeşil, Rehberlik ve Denetim pembe, Şube ve Temsilcilikler amber, üst yönetim (Genel Başkan, Genel Müdür) beyaz.

**Gerekçe:** Kişinin hangi koordinatörlüğe bağlı olduğu bakışta anlaşılır.

**Şema (metin):**
Koordinatörlük → kendi renk ailesi → müdürlük / birim / kişi kartları aynı renkte · açıklama kutusu

**Durum:** Tamamlandı. Karar kaynağı: Claude; onay: Claude sohbeti 14.12.2026; kayda geçiren: Claude. Uygulama: Organizasyon şeması tasarım tuvali ([claude.ai](<http://claude.ai>) artifact).

## KAR-006 bağlantısı · 14.12.2026

IDEXA Design System tamamlanmadan sunucuya yazılım aktarılmaz; Personel ve Organizasyon ve diğer tüm modüller IDEXA Design System üzerinden yapılır. Asıl kayıt: [Merkezi Koordinasyon](<https://linear.app/taylankasimbasoglu/document/merkezi-koordinasyon-023035fd95e5>) · KAR-006.

## 15.12.2026 — Tasarım ve uygulama yetkisi

[Merkezi Koordinasyon](<https://linear.app/taylankasimbasoglu/document/merkezi-koordinasyon-023035fd95e5>) bağlayıcı görev sahipliği standardı uygulanır. ChatGPT teknik tasarım ve bağımsız kabul; Claude onaylı uygulama ve test kanıtı. Onaysız tasarım/kod değişikliği veya görev devri yok. DS kabul edilmeden modül geliştirmeye geçilmez; mevcut DS kararları ve kabul kriterleri korunur.

## KAR-007 · 15.12.2026 — V10 kontrast düzeltmesi: 7:1 kurumsal hedef, mevcut paletten renkler (K1 + K2)

**Kaynak soru:** "V10'daki kontrast hataları için hangi seçenek uygulansın? (Bu seçim PROTECTED-UI/A-14 için yalnız ölçülmüş V10 seçicilerine sınırlı istisna olur.)" → **"B · 7:1 hedef (Önerilen)"** — **Onaylandı**

**Karar:**

1. **K2 — Hedef:** Normal metinde AA 4,5:1 zorunlu alt sınırdır; AIDEXA kurumsal hedefi 7:1'dir. Odak göstergesi ve gerekli metin dışı öğeler en az 3:1. Büyük metin en az 3:1 (hedef 4,5:1).
2. **K1 — V10 istisnası:** PROTECTED-UI / A-14 koruması sürer; yalnız gerçek DOM'da ölçülmüş V10 kontrast hataları için sınırlı istisna verilir. Yerleşim, boyut, yazı tipi, logo ve diğer renkler değişmez.
3. **Renkler (yalnız mevcut V10 paletinden):**
   * İkincil metin (`--sub`), menü başlığı (`.navlabel`), alt bilgi (`footer`), arama kutusu metni (`.searchbox`): **#44546A** (#FFFFFF 7,71 · #F3F5F7 7,06 · #F4F6F9 7,13 · #F8FAFC 7,37).
   * Klavye kısayol etiketi (`.searchbox kbd`, zemin #EDF1F5): **#34475D** (8,39).
   * V10 odak göstergesi (#8AB4EC yerine): **#3C6DA8** (#FFFFFF 5,32 · #F3F5F7 4,87).
4. UI Kit, eğitim, şehir yönetimi ve giriş ekranları yalnız renk benzerliği nedeniyle değiştirilmez; bunlar ayrı gerçek DOM ölçümü ve onay gerektirir (<issue id="ea7ed108-f98f-4e2c-9a26-d79e58f32217" label="EXA-70" href="https://linear.app/taylankasimbasoglu/issue/EXA-70/ds-02-kab-02-izole-kabul-ortami-ve-eksik-br-kanitlari" />). Tarihsel fabrika renk sözlüğü (snapshot) korunur; düzeltme yeni onaylı sürüm olarak eklenir. `ui/workspace.css` referans kaynak olarak dokunulmaz.
5. Uygulama tek amaçlı PR ile yapılır (<issue id="f28f7a46-d8f5-45df-b1a1-483f3a77e1a3" label="EXA-72" href="https://linear.app/taylankasimbasoglu/issue/EXA-72/ds-02-kab-04-onayli-kontrast-duzeltme-pri-ve-regresyon-kabulu" />); mevcut testler zayıflatılmaz; birleştirme ve dağıtım ayrıca onay gerektirir. KAR-006 geçerlidir.

**Gerekçe:** Gerçek DOM'da AA altı metin ve 3:1 altı odak göstergesi ölçüldü (<issue id="b7cfb304-4ec2-4011-8c71-1ee1342b54c9" label="EXA-59" href="https://linear.app/taylankasimbasoglu/issue/EXA-59/ds-02-merkezi-tasarim-tokenlari-ve-tema-standardi" /> v0.23); mevcut paletten renklerle 7:1 hedefi sağlanır.
**Reddedilen:**

* A · Değişmesin (BR11 FAIL açık kalır).
* C · Yalnız AA (#53647B; 7:1 hedefini karşılamaz).

**Şema:**

```
Ölçülmüş V10 seçicileri  ──►  yeni renk        ──►  oran (zemin)
--sub, .navlabel, footer,   #44546A              7,06–7,71
.searchbox metni
.searchbox kbd             #34475D              8,39 (#EDF1F5)
odak göstergesi (#8AB4EC)  #3C6DA8              4,87–5,32 (≥3)
UI Kit / eğitim / şehir / giriş ── DEĞİŞMEZ (ayrı ölçüm + onay)
```

**Karar kaydı (KAR-001):** Ana sınıf DS (etiket: KOR — PROTECTED-UI istisnası) · Kararın alındığı kanal: Claude sohbeti (ChatGPT önerisi: #44546A / #34475D / #3C6DA8) · Kullanıcı onayı: Claude sohbeti, 15.12.2026 20:33 (seçenekli soru + görsel) · Kaynak referansı: [EXA-59 v0.23 raporu](<https://linear.app/taylankasimbasoglu/issue/EXA-59#comment-db7fc77f-fd23-4b69-92b9-db7347513c0b>), [EXA-71](<https://linear.app/taylankasimbasoglu/issue/EXA-71>) · Kayda geçiren: Claude · Etkilenen: V10 Çalışma Sayfam (portal/v10.css), fabrika token sözlüğü ve köprüler (yeni sürüm) · İlgili görevler: [EXA-71](<https://linear.app/taylankasimbasoglu/issue/EXA-71>), [EXA-72](<https://linear.app/taylankasimbasoglu/issue/EXA-72>)