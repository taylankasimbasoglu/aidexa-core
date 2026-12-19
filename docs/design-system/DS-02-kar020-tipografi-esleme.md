# DS-02 · KAR-020 tipografi rol eşlemesi (CC-1 çıktıları)

Görev: EXA-59 · Karar: KAR-020 (EXA-57) · Kaynak: `8de1c90` · Doğrulama: güncel `main` (`2037cce`, ilk doğrulama `c3d3568`) · Veri: `typography-role-map.json`

Bu belge yalnız veri ve öneridir. Kaynak CSS/HTML/JS değişmedi. Satır eşlemesi ve aşağıdaki öneriler kullanıcı onayına sunulur.

## 1. Kaynak doğrulaması

- `8de1c90` üzerinde 14 kapsam dosyası (13 CSS + `live-home.html` `<style>` blokları) yeniden tarandı: **377 font-size kullanımı, 84 farklı değer**. TY v0.5 ile birebir eşleşti.
- Tür: px 310 (25 farklı), em 15 (11), clamp 49 (47), sıfır 3. Sabit aralık 8–34px. 12px: 75 kullanım (64 aktif, 11 referans).
- 377 satırın tamamı TY v0.4 bağ kimliğine (dosya + seçici + özellik + tekrar) ve TY v0.5 bağ sınıfına birebir bağlandı; ham değer farkı yok.
- Bağ sınıfı: edit-candidate 269, fluid-preserve 46, geometry-review 32, reference-locked 30.
- Güncel `main`: 377 kullanımın 377'i aynı değerde. `ui-kit.css` dosyasındaki 10 kullanım PR #54 (DS-03) ile 3 satır aşağı kaydı; konumları güncellendi, sütun ve değer aynı. `8de1c90` sonrası **11 yeni kullanım** var: `management.css` 9 (organizasyon ağacı, PR #33/#45) ve `ui-kit.css` 2 (PR #54: onay penceresi başlığı 17px, KPI değeri 28px). Bunlar 377 kapsamının dışında, ayrı listede (bkz. 7). DS-03 ikinci dilim (tablo ve form alanı, KAR-026 Fluent 2 ölçüleri) `ui-kit.css` içine 3 kullanım daha ekledi (dosya sonunda, mevcut konumlar kaymadı); ayrı listedeki toplam 14.
- Sütun 1 tabanlı karakter sırasıdır (bayt değil) ve değerin ilk karakterini gösterir.

## 2. Rol ve oran tablosu

Rol oranı = fabrika px / 13. Temel 13px'te rol boyutu fabrika değerine eşittir.

> **18.12.2026 kullanıcı kararı:** V10 gövde 14/20; önceki 13px/1,45 ve 'ilk yayında görünür değişiklik yok' hükmü bu kararla değişti. Sunucu doğrulayıcısında (`theme_validation.py`) temel 14px, gövde rolü 14px ve diğer rollerin px değeri aynıdır (oran = px / 14). Aşağıdaki tablo ve `typography-role-map.json` oranları 13 tabanlı tarihsel eşleme olarak kalır.

| Rol | Fabrika px | Oran | Dar set | Ağırlık önerisi | Satır yüksekliği önerisi | Açık bildirim (ağırlık / satır) |
|---|---:|---:|---|---|---|---|
| Gövde (`govde`) | 13 | 1 | tanımsız | 400 | 1,45 | 3 / 2 |
| Küçük/yardımcı (`kucuk`) | 11 | 0,846 | 0,80–0,90 | karar: 600 / 700 | 1,25 | 6 / 12 |
| Etiket (`etiket`) | 11 | 0,846 | 0,80–0,90 | karar: 600 / 700 | 1 | 18 / 1 |
| Düğme (`dugme`) | 13 | 1 | tanımsız | 700 | 1 | 2 / 3 |
| Tablo (`tablo`) | 12 | 0,923 | tanımsız | devralır | devralır | 0 / 0 |
| Kart başlığı (`kart_basligi`) | 16 | 1,231 | 1,2–2,0 | 700 | 1,16 | 4 / 5 |
| Bölüm başlığı (`bolum_basligi`) | 18 | 1,385 | 1,2–2,0 | 650 | 1,2 | 2 / 3 |
| Sayfa başlığı (`sayfa_basligi`) | 24 | 1,846 | 1,2–2,0 | 700 | 1,15 | 3 / 3 |
| KPI rakamı (`kpi`) | 24 | 1,846 | tanımsız | karar: 700 / 760 | karar: 1,1 / 1,3 | 5 / 9 |
| Menü (`menu`) | 13 | 1 | tanımsız | 600 | karar: 1,3 / 1,35 / 1,4 | 3 / 7 |

- Gövde: 400 ve 1,45 V10 `body{font:13px/1.45 …}` fabrika değerinden gelir (tarihsel; 18.12.2026'dan beri `font:14px/20px …`).
- Diğer roller: rolün kullanımlarıyla aynı kural bloğundaki açık `font-weight` / `line-height` bildirimlerinin en sık değeri. Bu bildirimler TY v0.6 matrisleriyle aynıdır (font-weight 101/102 aynı dosyalarda; tek fark kapsam dışı `feedback.css`).
- Açık bildirim azsa değer devralınır. Eşitlikte "karar" yazılı; kullanıcı seçer. Tablo rolünde açık bildirim yok (devralır).
- KPI için dar set KAR-020'de tanımlı değil; açık soru.

## 3. Rol bazında özet

Sapmalı = sabit px değeri rol fabrika değerinden farklı olan kullanım. Sapma oranı = mevcut px / rol fabrika px. clamp kullanımları min/max için ayrı oran saklar; em kullanımları ebeveyne bağlı olduğundan göreli çarpan olarak kalır.

| Rol | Kullanım | Değer dağılımı | px sapmalı | clamp | em |
|---|---:|---|---:|---:|---:|
| Gövde | 16 | 11px×1, 12px×6, 13px×2, 14px×4, 16px×1, 17px×1 | 13 | 1 | 0 |
| Küçük/yardımcı | 84 | 8px×2, 9px×5, 10px×15, 11px×28, 12px×15, 13px×5 | 42 | 6 | 8 |
| Etiket | 46 | 8px×1, 9px×1, 10px×13, 11px×17, 12px×6, 13px×4 | 25 | 2 | 2 |
| Düğme | 14 | 11px×4, 12px×6, 13px×1, 15px×1, 22px×1 | 12 | 1 | 0 |
| Tablo | 11 | 10px×1, 11px×2, 12px×7, 13px×1 | 4 | 0 | 0 |
| Kart başlığı | 15 | 12px×4, 13px×1, 14px×3, 15px×3 | 11 | 4 | 0 |
| Bölüm başlığı | 20 | 15px×1, 17px×2, 18px×6, 21px×2, 23px×1, 26px×1 | 7 | 7 | 0 |
| Sayfa başlığı | 15 | 19px×1, 23px×2, 24px×3, 25px×2 | 5 | 7 | 0 |
| KPI rakamı | 25 | 12px×2, 14px×1, 15px×1, 16px×1, 18px×1, 19px×1, 21px×2, 23px×2, 24px×1, 26px×1, 28px×3, 29px×2, 30px×1, 34px×1 | 19 | 5 | 0 |
| Menü | 24 | 11px×2, 11,5px×2, 12px×12, 13px×5 | 16 | 3 | 0 |
| **Belirsiz** | 104 | tek tek sorulacak (bkz. 4) | | | |
| Davranış (0) | 3 | `0` — role bağlanmaz, korunur (K3 behavior) | | | |
| **Toplam** | 377 | | 154 | | |

Eşleme kuralı: TY v0.4 semantik anahtarı ve seçicideki ipuçları (caption/small, label/status/pill, button/.btn, th/td/table, card/tile başlık, h1/.pagehead, h2/section, metric/stats value, nav/menu/flyout vb.). Tek rol çıkarsa eşlenir; hiç ipucu yoksa ya da iki rol çakışırsa satır **belirsiz** kalır. Sayısal yakınlık kullanılmadı.

## 4. Belirsiz satırlar (104)

Aynı aday çifti ve gerekçeyi paylaşan satırlar gruplandı. Her satır JSON'da `aday_roller` ve `gerekce` alanlarıyla ayrıca vardır.

| No | Konum | Seçici | Değer | Aday 1 / Aday 2 | Gerekçe |
|---|---|---|---|---|---|
| 1 | `aidexa_people/static/live-home.html:2:1296` | `.brand strong` | `21px` | sayfa_basligi / kart_basligi | Marka adı yazısı; logo geometrisine bağlı (geometry-review), başlık rolü gibi görünür. |
| 64 | `aidexa_people/static/live-home.html:2:13295` | `.brand strong` @(max-width:720px) | `16px` | sayfa_basligi / kart_basligi | 〃 |
| 88 | `aidexa_people/static/live-home.html:8:444` | `.top .brand strong` @(max-width:850px) | `16px` | sayfa_basligi / kart_basligi | 〃 |
| 119 | `portal/v10.css:1:1036` | `.brand b` | `16px` | sayfa_basligi / kart_basligi | 〃 |
| 160 | `portal/ui.css:5:2291` | `.brand strong` | `clamp(16px,1.6vw,26px)` | sayfa_basligi / kart_basligi | 〃 |
| 170 | `portal/ui.css:16:189` | `.brand strong` @(max-height:700px) and (min-width:1100px) | `17px` | sayfa_basligi / kart_basligi | 〃 |
| 183 | `portal/ui.css:63:67` | `.brand strong` @(min-width:1100px) and (min-height:600px) | `clamp(16px,1.55vw,26px)` | sayfa_basligi / kart_basligi | 〃 |
| 276 | `portal/portal.css:24:13` | `.brand strong` | `27px` | sayfa_basligi / kart_basligi | 〃 |
| 348 | `ui/workspace.css:1:1036` | `.brand b` | `16px` | sayfa_basligi / kart_basligi | 〃 |
| 3 | `aidexa_people/static/live-home.html:2:1503` | `.demo` | `10px` | etiket / kucuk | Rozet, baş harf veya grup etiketi. |
| 4 | `aidexa_people/static/live-home.html:2:1928` | `.avatar` | `12px` | etiket / kucuk | 〃 |
| 129 | `portal/v10.css:1:4338` | `.demo` | `11px` | etiket / kucuk | 〃 |
| 297 | `aidexa_people/static/ui-kit.css:66:155` | `.ss-chip` | `13px` | etiket / kucuk | 〃 |
| 299 | `aidexa_people/static/ui-kit.css:73:41` | `.ss-group` | `11px` | etiket / kucuk | 〃 |
| 358 | `ui/workspace.css:1:4044` | `.demo` | `11px` | etiket / kucuk | 〃 |
| 7 | `aidexa_people/static/live-home.html:2:2462` | `.intro h2` | `clamp(23px,2.35vw,35px)` | sayfa_basligi / bolum_basligi | Sayfanın ana karşılama/üst çubuk başlığı; seçici h2 ama işlevi sayfa başlığı olabilir. |
| 62 | `aidexa_people/static/live-home.html:2:13079` | `.intro h2` @(max-width:1100px) | `27px` | sayfa_basligi / bolum_basligi | 〃 |
| 66 | `aidexa_people/static/live-home.html:2:13687` | `.intro h2` @(max-width:720px) | `25px` | sayfa_basligi / bolum_basligi | 〃 |
| 75 | `aidexa_people/static/live-home.html:6:1981` | `.intro h2` | `clamp(22px,2.15vw,32px)` | sayfa_basligi / bolum_basligi | 〃 |
| 125 | `portal/v10.css:1:3461` | `.topbar b` | `13px` | sayfa_basligi / bolum_basligi | 〃 |
| 166 | `portal/ui.css:5:8108` | `.topbar h2` @(max-width:650px) | `17px` | sayfa_basligi / bolum_basligi | 〃 |
| 187 | `portal/ui.css:67:23` | `.topbar h2` @(min-width:1100px) and (min-height:600px) | `clamp(19px,1.85vw,31px)` | sayfa_basligi / bolum_basligi | 〃 |
| 289 | `portal/admin.css:1:747` | `.adm-top strong` | `21px` | sayfa_basligi / bolum_basligi | 〃 |
| 354 | `ui/workspace.css:1:3167` | `.topbar b` | `13px` | sayfa_basligi / bolum_basligi | 〃 |
| 14 | `aidexa_people/static/live-home.html:2:3996` | `.textbtn span` | `16px` | dugme / kucuk | Metin düğmesi içindeki ok/işaret. |
| 15 | `aidexa_people/static/live-home.html:2:4598` | `.glass` | `11px` | dugme / etiket | Cam yüzeyli düğme/rozet ya da okundu bağlantısı. |
| 100 | `aidexa_people/static/live-home.html:14:1171` | `.officialRead` | `11px` | dugme / etiket | 〃 |
| 17 | `aidexa_people/static/live-home.html:2:4794` | `.photoBottom strong` | `20px` | kart_basligi / govde | Kart/satır içi alt başlık; kalın gövde metni de olabilir. |
| 24 | `aidexa_people/static/live-home.html:2:6002` | `.tenureMessage b` | `18px` | kart_basligi / govde | 〃 |
| 29 | `aidexa_people/static/live-home.html:2:6488` | `.medalArea strong` | `16px` | kart_basligi / govde | 〃 |
| 35 | `aidexa_people/static/live-home.html:2:7454` | `.familyNote b` | `12px` | kart_basligi / govde | 〃 |
| 37 | `aidexa_people/static/live-home.html:2:7747` | `.rowitem b` | `12px` | kart_basligi / govde | 〃 |
| 42 | `aidexa_people/static/live-home.html:2:8465` | `.compact .rowitem b` | `11px` | kart_basligi / govde | 〃 |
| 91 | `aidexa_people/static/live-home.html:12:2049` | `.colleagueColumns h4` | `12px` | kart_basligi / govde | 〃 |
| 92 | `aidexa_people/static/live-home.html:12:2422` | `.lifeRow b` | `13px` | kart_basligi / govde | 〃 |
| 107 | `aidexa_people/static/live-home.html:16:1903` | `.priceLineName b` | `12px` | kart_basligi / govde | 〃 |
| 200 | `portal/ui.css:85:418` | `.app-row h3` @(min-width:1100px) and (min-height:600px) | `clamp(12px,1.02vw,17px)` | kart_basligi / govde | 〃 |
| 211 | `portal/ui.css:97:712` | `.detail.dense .app-row h3` @(min-width:1100px) and (min-height:600px) | `12px` | kart_basligi / govde | 〃 |
| 218 | `portal/ui.css:104:480` | `.detail-body .app-row h3` @(min-width:1100px) and (min-height:600px) | `clamp(11px,.92vw,16px)` | kart_basligi / govde | 〃 |
| 220 | `portal/ui.css:106:398` | `.detail.dense .detail-body .app-row h3` @(min-width:1100px) and (max-height:760px) | `11px` | kart_basligi / govde | 〃 |
| 252 | `portal/ui.css:115:676` | `.app-tab strong` | `clamp(12px,1.1vw,16px)` | kart_basligi / govde | 〃 |
| 18 | `aidexa_people/static/live-home.html:2:4881` | `.slideButtons button` | `19px` | dugme / menu | Hem düğme hem gezinme öğesi olarak çalışıyor. |
| 51 | `aidexa_people/static/live-home.html:2:10666` | `.tabs button` | `11px` | dugme / menu | 〃 |
| 117 | `aidexa_people/static/live-home.html:54:1053` | `.profileMenu button` | `13px` | dugme / menu | 〃 |
| 152 | `portal/v10.css:13:345` | `.profileMenu button` | `13px` | dugme / menu | 〃 |
| 178 | `portal/ui.css:56:265` | `.view-switch .btn` | `1.18em` | dugme / menu | 〃 |
| 33 | `aidexa_people/static/live-home.html:2:7251` | `.metric` | `11px` | kpi / kucuk | Rakam içeren küçük ölçüm alanı. |
| 43 | `aidexa_people/static/live-home.html:2:8520` | `.compact .rowitem .number` | `11px` | kpi / kucuk | 〃 |
| 194 | `portal/ui.css:77:271` | `.count>div` @(min-width:1100px) and (min-height:600px) | `clamp(12px,1.12vw,19px)` | kpi / kucuk | 〃 |
| 45 | `aidexa_people/static/live-home.html:2:9188` | `.appitem` | `12px` | govde / menu | Uygulama listesi öğesi; bağlantı gibi davranıyor. |
| 52 | `aidexa_people/static/live-home.html:2:10929` | `.switchRow b` | `13px` | govde / kart_basligi | Ayar satırının kalın başlığı. |
| 68 | `aidexa_people/static/live-home.html:4:53` | `.adminTop` | `11px` | kucuk / menu | Yönetici üst çubuğu yazısı. |
| 69 | `aidexa_people/static/live-home.html:4:279` | `.adminTop` @(max-width:720px) | `10px` | kucuk / menu | 〃 |
| 70 | `aidexa_people/static/live-home.html:6:435` | `.navCaption` | `10px` | menu / kucuk | Menü içindeki yardımcı yazı (alt yazı, alt bilgi, ayırıcı). |
| 73 | `aidexa_people/static/live-home.html:6:1321` | `.navFoot` | `12px` | menu / kucuk | 〃 |
| 74 | `aidexa_people/static/live-home.html:6:1367` | `.navFoot small` | `10px` | menu / kucuk | 〃 |
| 112 | `aidexa_people/static/live-home.html:28:576` | `.navProfile small` | `11px` | menu / kucuk | 〃 |
| 113 | `aidexa_people/static/live-home.html:28:702` | `.navProfile small+small` | `10px` | menu / kucuk | 〃 |
| 146 | `portal/v10.css:6:729` | `.fly-head small` | `11px` | menu / kucuk | 〃 |
| 341 | `aidexa_people/static/training.css:5:116` | `#tabs .sep` | `12px` | menu / kucuk | 〃 |
| 375 | `ui/workspace.css:6:618` | `.fly-head small` | `11px` | menu / kucuk | 〃 |
| 72 | `aidexa_people/static/live-home.html:6:1150` | `.navCount` | `10px` | menu / etiket | Menüdeki sayaç ya da grup etiketi. |
| 121 | `portal/v10.css:1:1684` | `.navlabel` | `10px` | menu / etiket | 〃 |
| 350 | `ui/workspace.css:1:1476` | `.navlabel` | `10px` | menu / etiket | 〃 |
| 77 | `aidexa_people/static/live-home.html:6:2971` | `.badgeChoice small,.badgeChoice span` | `10px` | kucuk / etiket | Kısa durum/tarih/rozet yazısı. |
| 94 | `aidexa_people/static/live-home.html:12:2598` | `.lifeDate` | `12px` | kucuk / etiket | 〃 |
| 106 | `aidexa_people/static/live-home.html:16:1313` | `.dailyReview` | `10px` | kucuk / etiket | 〃 |
| 228 | `portal/ui.css:109:2409` | `.module-mini-bar` | `8px` | kucuk / etiket | 〃 |
| 114 | `aidexa_people/static/live-home.html:29:310` | `.top .profile b` | `13px` | menu / govde | Üst çubuk/menüdeki profil adı veya alanı. |
| 124 | `portal/v10.css:1:2645` | `.staff b` | `12px` | menu / govde | 〃 |
| 167 | `portal/ui.css:5:8132` | `.profile` @(max-width:650px) | `12px` | menu / govde | 〃 |
| 188 | `portal/ui.css:69:21` | `.profile` @(min-width:1100px) and (min-height:600px) | `clamp(11px,.9vw,15px)` | menu / govde | 〃 |
| 353 | `ui/workspace.css:1:2437` | `.staff b` | `12px` | menu / govde | 〃 |
| 143 | `portal/v10.css:1:9542` | `.filtermeta` | `11px` | tablo / kucuk | Tablo içindeki yardımcı/ek bilgi yazısı. |
| 344 | `aidexa_people/static/training.css:11:290` | `td small` | `12px` | tablo / kucuk | 〃 |
| 372 | `ui/workspace.css:1:9248` | `.filtermeta` | `11px` | tablo / kucuk | 〃 |
| 144 | `portal/v10.css:1:9587` | `.sectionline` | `12px` | bolum_basligi / etiket | Bölüm ayırıcı çizgideki kısa yazı. |
| 373 | `ui/workspace.css:1:9293` | `.sectionline` | `12px` | bolum_basligi / etiket | 〃 |
| 157 | `portal/ui.css:5:549` | `h3` | `clamp(13px,1.05vw,17px)` | kart_basligi / bolum_basligi | h3 alt başlık; kart içinde de bölüm içinde de kullanılıyor. |
| 339 | `aidexa_people/static/training.css:1:394` | `h3` | `15px` | kart_basligi / bolum_basligi | 〃 |
| 163 | `portal/ui.css:5:5336` | `.tile .grip` | `18px` | kart_basligi / dugme | Uygulama kutusundaki simge karakteri (tutamak/ok/yıldız); glif boyutu. |
| 173 | `portal/ui.css:27:51` | `.tile.selected .grip::after` | `14px` | kart_basligi / dugme | 〃 |
| 180 | `portal/ui.css:57:410` | `.tile-arrow` | `1.25em` | kart_basligi / dugme | 〃 |
| 272 | `portal/ui.css:117:1013` | `.favorite-toggle` | `20px` | kart_basligi / dugme | 〃 |
| 275 | `portal/ui.css:121:182` | `.locked-group .tile-arrow` | `14px` | kart_basligi / dugme | 〃 |
| 165 | `portal/ui.css:5:5989` | `.tip` | `.85em` | govde / kucuk | Bilgi/uyarı kutusu metni. |
| 202 | `portal/ui.css:86:122` | `.tip` @(min-width:1100px) and (min-height:600px) | `clamp(10px,.83vw,14px)` | govde / kucuk | 〃 |
| 250 | `portal/ui.css:115:171` | `.app-notice` | `12px` | govde / kucuk | 〃 |
| 264 | `portal/ui.css:115:3112` | `.app-notice` @(min-width:1100px) and (max-height:760px) | `11px` | govde / kucuk | 〃 |
| 270 | `portal/ui.css:115:4098` | `.app-notice` @(max-width:650px) | `11px` | govde / kucuk | 〃 |
| 315 | `aidexa_people/static/update-notice.css:11:134` | `.un-box .un-warn` | `13px` | govde / kucuk | 〃 |
| 179 | `portal/ui.css:56:470` | `.toolbar #editBtn::before` | `1.2em` | dugme / kucuk | Simge karakteri (::before/ikon); glif boyutu. |
| 238 | `portal/ui.css:111:1084` | `.mini-feature-symbol` | `18px` | dugme / kucuk | 〃 |
| 251 | `portal/ui.css:115:222` | `.app-notice-icon` | `19px` | dugme / kucuk | 〃 |
| 213 | `portal/ui.css:101:483` | `.collapsed #collapseBtn` | `18px` | menu / dugme | Menüdeki simge karakteri/açma-kapama düğmesi; glif boyutu. |
| 271 | `portal/ui.css:117:338` | `#quickBtn::before` | `1.15em` | menu / dugme | 〃 |
| 274 | `portal/ui.css:117:1490` | `.collapsed #quickBtn::before` | `20px` | menu / dugme | 〃 |
| 287 | `portal/admin.css:1:383` | `.adm-side .nav span` | `20px` | menu / dugme | 〃 |
| 237 | `portal/ui.css:111:607` | `.mini-title` | `clamp(10px,.95vw,15px)` | kart_basligi / etiket | Mini önizleme kartının başlığı. |
| 239 | `portal/ui.css:111:1504` | `.module-grid[data-count='6'] .mini-title` | `10px` | kart_basligi / etiket | 〃 |
| 241 | `portal/ui.css:111:2245` | `.module-mini-features .mini-feature` @(max-width:1099px) | `11px` | kucuk / govde | Modül özellik listesindeki yazı/rakam. |
| 243 | `portal/ui.css:111:2754` | `.module-grid[data-count='6'] .mini-feature b` @(min-width:1100px) and (max-height:760px) | `9px` | kucuk / govde | 〃 |
| 259 | `portal/ui.css:115:2080` | `.app-table-controls strong` | `13px` | tablo / kart_basligi | Tablo denetim alanının başlığı. |
| 310 | `aidexa_people/static/management.css:3:199` | `td p` | `13px` | tablo / govde | Tablo hücresi içindeki paragraf. |

## 5. İstisnalar

- **12px altı sabit: 126** = 113 aktif + 13 referansa kilitli. Dağılım: 8px 4, 9px 7, 10px 40, 11px 73, 11,5px 2. Fabrika değerinde korunur, yönetim ekranında uyarıyla gösterilir.
- **clamp min < 12px: 16** (ayrı sayıldı; fluid-preserve, 126'ya dahil değil).
- **32px üstü sabit: 1** — `34px`.
- Bilgi: clamp max > 32px: 10 (fluid-preserve, büyük ekranda bugün de 32px'i aşıyor).

12px altı sabit kullanımlar dosya ve değere göre (konumlar JSON `exceptions` listesinde):

| Dosya | 8px | 9px | 10px | 11px | 11,5px | Toplam | Bağ sınıfı |
|---|---:|---:|---:|---:|---:|---:|---|
| `aidexa_people/static/live-home.html` | 2 | 4 | 19 | 27 |  | 52 | aktif |
| `portal/v10.css` |  |  | 6 | 9 | 1 | 16 | aktif |
| `portal/ui.css` | 2 | 3 | 11 | 15 |  | 31 | aktif |
| `portal/portal.css` |  |  |  | 1 |  | 1 | aktif |
| `portal/admin.css` |  |  |  | 2 |  | 2 | aktif |
| `aidexa_people/static/ui-kit.css` |  |  |  | 3 |  | 3 | aktif |
| `aidexa_people/static/management.css` |  |  |  | 1 |  | 1 | aktif |
| `aidexa_people/static/update-notice.css` |  |  |  | 1 |  | 1 | aktif |
| `aidexa_people/static/releases.css` |  |  |  | 4 |  | 4 | aktif |
| `aidexa_people/static/training.css` |  |  |  | 2 |  | 2 | aktif |
| `ui/workspace.css` |  |  | 4 | 8 | 1 | 13 | reference-locked |

clamp min < 12px ve 32px üstü kullanımlar:

| No | Konum | Seçici | Değer | Rol | İstisna |
|---|---|---|---|---|---|
| 168 | `portal/ui.css:10:67` | `.nav-group .nav` | `clamp(11px,.85vw,14px)` | menu | clamp_min_12px_alti |
| 184 | `portal/ui.css:63:114` | `.brand small` | `clamp(10px,1vw,17px)` | kucuk | clamp_min_12px_alti |
| 186 | `portal/ui.css:65:28` | `.nav-group .nav` | `clamp(11px,.88vw,15px)` | menu | clamp_min_12px_alti |
| 188 | `portal/ui.css:69:21` | `.profile` | `clamp(11px,.9vw,15px)` | belirsiz | clamp_min_12px_alti |
| 190 | `portal/ui.css:74:55` | `.hero p` | `clamp(11px,1.08vw,18px)` | kucuk | clamp_min_12px_alti |
| 191 | `portal/ui.css:76:62` | `.hero-meta` | `clamp(10px,.87vw,14.5px)` | kucuk | clamp_min_12px_alti |
| 196 | `portal/ui.css:79:185` | `.toolbar .btn` | `clamp(10px,.8vw,14px)` | dugme | clamp_min_12px_alti |
| 198 | `portal/ui.css:84:31` | `.tile-footer .pill` | `clamp(9px,.75vw,12.5px)` | etiket | clamp_min_12px_alti |
| 201 | `portal/ui.css:85:512` | `.app-row .status` | `clamp(9px,.7vw,12px)` | etiket | clamp_min_12px_alti |
| 202 | `portal/ui.css:86:122` | `.tip` | `clamp(10px,.83vw,14px)` | belirsiz | clamp_min_12px_alti |
| 203 | `portal/ui.css:89:67` | `.hero p` | `clamp(11px,.95vw,16px)` | kucuk | clamp_min_12px_alti |
| 209 | `portal/ui.css:97:132` | `.tile h3` | `clamp(11px,.96vw,16px)` | kart_basligi | clamp_min_12px_alti |
| 216 | `portal/ui.css:104:368` | `.detail-body .app-row p` | `clamp(10px,.75vw,13px)` | kucuk | clamp_min_12px_alti |
| 218 | `portal/ui.css:104:480` | `.detail-body .app-row h3` | `clamp(11px,.92vw,16px)` | belirsiz | clamp_min_12px_alti |
| 227 | `portal/ui.css:109:1985` | `.module-card-copy p` | `clamp(11px,.85vw,14px)` | kucuk | clamp_min_12px_alti |
| 237 | `portal/ui.css:111:607` | `.mini-title` | `clamp(10px,.95vw,15px)` | belirsiz | clamp_min_12px_alti |
| 279 | `portal/portal.css:82:42` | `.counter strong` | `34px` | kpi | 32px_ustu_sabit |

## 6. 32px sınırı etkisi

Rol boyutu = temel × oran ≤ 32px. Alan boyutu = rol boyutu × sapma oranı; bu nedenle sapması 1'den büyük alanlar 32px'i rol sınırından önce aşar.

| Rol | Rolün 32px olduğu temel | En büyük sabit alan | Sapma | Alanın 32px olduğu temel |
|---|---:|---|---:|---:|
| Gövde | 32 px | 17 px (no 83) | 1,308 | 24,47 px |
| Küçük/yardımcı | 37,82 px | 13 px (no 90) | 1,182 | 32 px |
| Etiket | 37,82 px | 13 px (no 281) | 1,182 | 32 px |
| Düğme | 32 px | 22 px (no 12) | 1,692 | 18,91 px |
| Tablo | 34,67 px | 13 px (no 291) | 1,083 | 32 px |
| Kart başlığı | 26 px | 15 px (no 10) | 0,938 | 27,73 px |
| Bölüm başlığı | 23,11 px | 26 px (no 86) | 1,444 | 16 px |
| Sayfa başlığı | 17,33 px | 25 px (no 304) | 1,042 | 16,64 px |
| KPI rakamı | 17,33 px | 34 px (no 279) | 1,417 | 12,23 px |
| Menü | 32 px | 13 px (no 71) | 1 | 32 px |

- Sayfa başlığı ve KPI (oran 1,846) temel 17,33px üstünde 32px sınırına takılır; bu, temel boyutun pratik üst sınırını belirler.
- KPI'daki 34px alan (no 279) temel 13px'te bile 32px üstündedir; istisna listesinde.
- Açık soru: 32px sınırı yalnız rol boyutuna mı, alan boyutuna (rol × sapma) da mı uygulanacak?

## 7. Güncel main'de eklenen kullanımlar (377 dışı)

| Konum | Seçici | Değer |
|---|---|---|
| `aidexa_people/static/management.css:28:26` | `.org-box small` | `12px` |
| `aidexa_people/static/management.css:29:99` | `.org-boxp` | `12.5px` |
| `aidexa_people/static/management.css:32:133` | `.org-mh` | `13px` |
| `aidexa_people/static/management.css:37:42` | `.org-chip` | `12px` |
| `aidexa_people/static/management.css:39:148` | `.org-pp` | `12.5px` |
| `aidexa_people/static/management.css:41:80` | `.org-pt small` | `11.5px` |
| `aidexa_people/static/management.css:42:165` | `.org-av` | `11px` |
| `aidexa_people/static/management.css:44:53` | `.org-subname` | `12px` |
| `aidexa_people/static/management.css:45:35` | `.org-meta` | `12px` |
| `aidexa_people/static/ui-kit.css:111:25` | `.ui-dialog h2` | `17px` |
| `aidexa_people/static/ui-kit.css:129:56` | `:where(.ui-kpi) :where(strong)` | `28px` |
| `aidexa_people/static/ui-kit.css:162:71` | `:where(.ui-table table)` | `var(--ui-font-size-300)` (14px) |
| `aidexa_people/static/ui-kit.css:181:106` | `:where(.ui-field)` | `var(--ui-font-size-300)` (14px) |
| `aidexa_people/static/ui-kit.css:192:71` | `:where(.ui-hint,.ui-field-error,.ui-required-note)` | `var(--ui-font-size-200)` (12px) |

`11.5px` (`.org-pt small`) ve `11px` (`.org-av`) 12px altıdır; KAR-020'deki 126'ya dahil değildir. Ayrı karar gerekir.

## 8. Doğrulama

`tests/test_kar020_typography_role_map.py` (veritabanı gerekmez): her kullanımın güncel kaynakta belirtilen satır/sütunda aynı ham değerle bulunduğu, kapsam dosyalarında başka font-size bildirimi olmadığı, sayımlar, istisnalar, rol oranları/sınırları ve temel 13px'te rol px × sapma = mevcut px eşitliği (kesirli, tam eşitlik).

