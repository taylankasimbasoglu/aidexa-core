# EXA-71 — Minimal değişiklik sözleşmesi

**Durum:** 18.12.2026 kullanıcı kararlarıyla güncellendi (bölüm 7 açık maddeleri kapatıldı). Kod bu belgede yoktur. Canlıya alma kararı 18.12.2026 23:13'te onaylandı; yürütücü sunucudaki Claude'dur ve yedek ve geri dönüş planıyla yapılır. Karar kayıtları EXA-71 yorumlarındadır.
**Tarih:** 18.12.2026
**Kaynak tabanı:** `origin/main` · commit `e6e8e51` (PR #62 ve #63 dahil)
**Bağlı görevler:** EXA-71 (bu sözleşme), EXA-59 (DS-02 token ve kontrast raporu), EXA-70 (kabul kaydı; bağlantı adındaki "izole kabul ortamı" ifadesi DEĞİŞTİRİLEMEZ KURAL ile çelişir, izole ortam kurulmaz, bkz. bölüm 6), EXA-72 (onaylı kontrast düzeltmesi)
**Kapsam notu:** Bu belge karar kaydı değildir. Kararların yetkili kaynağı Linear'dır; burada yalnız repodaki kayıtlı kararların uygulanacak değerlere nasıl çevrileceği tanımlanır.

---

## 1. Amaç ve kapsam

**Amaç:** Kayıtlı kararlardan doğan değişikliklerin en küçük kümesini tek yerde tanımlamak, eski ve yeni değeri kaynağıyla birlikte göstermek ve uygulamadan önce açık kalan kararları işaretlemek.

**Kapsam içi:**
- KAR-007 (kontrast düzeltmesi) kararının V10 seçicilerine uygulanacak değerleri.
- `shared/design-system/central-tokens.json` içindeki K-1 ila K-5 değerlerinin, uygulanmadan önceki durumlarıyla karşılaştırılması.
- Kontrast sözleşmesi ve test/geri dönüş tanımı.

**Kapsam dışı:**
- Yeni renk, yeni tema, yeni palet, yeni efekt. Bunlar bu sözleşmede yoktur.
- Kod, CSS veya HTML değişikliği. Bu belge yalnız tanım içerir.
- Canlı sunucu, tarayıcı ve Linear işlemleri.

**Kaynak öncelik sırası:** Kullanıcının bu konudaki açık kararı, sonra KAR-007 (Linear'daki CURRENT kopyası, `docs/governance/CURRENT/idexa-design-system.md`), sonra `central-tokens.json`, sonra KAR-018 kaynakları (`typography-menu-policy.json`, `module-color-roles.json`).

---

## 2. Korunan öğeler

Kaynak: `PROTECTED-UI.md` ve `docs/governance/CURRENT/idexa-design-system.md` bölüm 2.

| Öğe | Korunan kaynak |
| -- | -- |
| V8 Benim Sayfam | `reference/AIDEXA-Benim-Sayfam-V8.html`, `ui/Benim-Sayfam-V8-original.html` |
| V10 Çalışma Sayfam | `reference/work-template.html`, `ui/work-template.html`, `ui/AIDEXA-V10-Logo-*.html` |
| AIDEXA logosu | `ui/assets/logo.png`, SHA-256 `fd1133b4d1a9daf61df40ed309735c845b5a8823da31214ce33ff0157967946e` |
| Sol menü ve flyout | Dar menü, ikonun sağındaki flyout, ESC ve dış tıklamayla kapanma |
| Filtre ve liste | Filtre, listeleme, sayfalama, kayıt formu, dashboard |
| Menü yapısı | 10 grup, 29 uygulama, 87 bölüm |
| Login ve yetkiler | Mevcut giriş ve yetki davranışı |
| Testler | Mevcut test davranış doğrulamaları silinmez |

**Not:** KAR-007 K1, PR #63 ile "A-14 kapsamındaki tüm renkler" olarak genişledi (kullanıcı kararı, 18.12.2026). Bölüm 3'deki renk listesi ise yalnız V10 seçicilerini kapsar. Bu farkın kararı bölüm 7'de açık kalemdir.

---

## 3. Değişiklik tablosu

Yalnız kararla desteklenen satırlar yer alır. "Eski değer" sütunu repodaki gerçek kaynak değerdir. Repoda doğrulanamayan hiçbir değer yazılmamıştır.

**Bölüm A: KAR-007, V10 seçicileri (`portal/v10.css`).** Bu satırlar KAR-007 madde 3 ile desteklenir.

| Dosya | Seçici/anahtar | Özellik | Eski değer | Yeni değer | Bağlam | Karar kaynağı |
| -- | -- | -- | -- | -- | -- | -- |
| `portal/v10.css` | `:root` (`--sub`) | İkincil metin rengi | `#68768a` | `#44546A` | V10 ikincil metin. Statik oran 7,06–7,71 (bölüm 4) | KAR-007 madde 3 |
| `portal/v10.css` | `.navlabel` | Metin rengi (`color`) | `#8390a1` | `#44546A` | V10 menü başlığı. Boyut ve aralık değişmez | KAR-007 madde 3 |
| `portal/v10.css` | `footer` | Metin rengi (`color`) | `#7a8797` | `#44546A` | V10 alt bilgi. Kenarlık ve boyut değişmez | KAR-007 madde 3 |
| `portal/v10.css` | `.searchbox` | Metin rengi (`color`) | `#67758a` | `#44546A` | Arama kutusu metni. Zemin `#f8fafc` değişmez | KAR-007 madde 3 |
| `portal/v10.css` | `.searchbox kbd` | Metin rengi (`color`) | `#627083` | `#34475D` | Klavye kısayol etiketi. Zemin `#edf1f5` değişmez | KAR-007 madde 3 |
| `portal/v10.css` | `button:focus-visible, a:focus-visible` | Odak göstergesi (`outline`) | `3px solid #8ab4ec` | `3px solid #3c6da8` | Genel odak. Statik oran 4,87–5,32 (bölüm 4). Kalınlık ve ofset değişmez | KAR-007 madde 3 (odak); varsayılan rengin kaynağı bölüm 7, madde 5 |
| `portal/v10.css` | `.btn.btn-add:focus-visible, .btn.btn-edit:focus-visible` | Odak göstergesi (`outline`) | `3px solid #8ab4ec` | `3px solid #3c6da8` | Ekle ve düzenle düğmelerinin odağı. Ofset ve düğme yapısı değişmez | KAR-007 madde 3 (odak); bölüm 7, madde 5 |

**Bölüm B: Merkezi tokenlar K-1 ila K-5 (`shared/design-system/central-tokens.json`, PR #62).** Bu değerler dosyanın `scope_note` alanına göre mevcut sayfalara bağlanmamıştır. Aşağıdaki satırlar yalnız "uygulanırsa ne değişir" bilgisini verir. Hiçbiri bu sözleşme kapsamında uygulanmaz.

| Dosya | Seçici/anahtar | Özellik | Eski değer | Yeni değer | Bağlam | Karar kaynağı |
| -- | -- | -- | -- | -- | -- | -- |
| `shared/design-system/central-tokens.json` | K-1 `body-font-size`, `body-line-height` | Gövde metni | V10: `13px / 1.45` (`factory-tokens.json` v10 `font`, `portal/v10.css` `body`). KAR-018 fabrika değeri de `13px / 1.45` (`typography-menu-policy.json`) | `14px / 20px` | Merkezi token, bağlanmadı. KAR-018 ve IDEXA DS bölüm 3 ile çelişiyor. Bölüm 7, madde 1 | K-1 (PR #62) |
| `shared/design-system/central-tokens.json` | K-2 `radius-default` | Köşe yarıçapı | Tek varsayılan yok. V10 `.panel` `8px`; `portal-blue` `15px`; `portal-fluent-gray` `17px` (`factory-tokens.json`) | `8px` | Merkezi token. Tasarım sistemi varsayılanı 8px; portal temaları kendi değerini korur. Bölüm 7, madde 4 | K-2 (PR #62) |
| `shared/design-system/central-tokens.json` | K-3 `focus-ring-width` | Odak halkası kalınlığı | V10 `outline` `3px` (`portal/v10.css`) | `3px` | Değer aynıdır. Yalnız odak rengi bölüm A'da değişir | K-3 (PR #62) |
| `shared/design-system/central-tokens.json` | K-4 `topbar-height` | Üst çubuk yüksekliği | V10 `.topbar` `58px` (`portal/v10.css`). Yönetim ekranı `.adm-top` `70px` (`portal/admin.css`). V8 `.top` `70px` (`ui/Benim-Sayfam-V8-original.html`) | `58px` | V10 ile aynı; yönetim ekranı ve V8 farklı. Karar: yalnız üst satır 58px; personel sayfalarında gezinme satırı ayrı bileşen. Bölüm 7, madde 2 | K-4 (PR #62) |
| `shared/design-system/central-tokens.json` | K-5 `notification-duration` | Geçici bildirim süresi | Repoda eşleşen süre sabiti bulunamadı (`aidexa_people/static/update-notice.js` ve `portal/*.js` incelendi) | `8s` | Yalnız tasarım sistemi kararı; canlı ekranlarda değişiklik yok. Bölüm 7, madde 3 | K-5 (PR #62) |

**Bölüm 3 sonrası kontrol:** Bölüm A'da 7 satır, bölüm B'de 5 satır var. Toplam veri satırı sayısı 12'dir.

---

## 4. Kontrast sözleşmesi

**Kurallar:**

| Metin türü | Minimum | Kurum hedefi | Kaynak |
| -- | -- | -- | -- |
| Normal metin | 4,5:1 (AA) | 7:1 | KAR-007 madde 1 (K2); `module-color-roles.json` `contrast_policy` |
| Odak göstergesi ve gerekli metin dışı öğeler | 3:1 | — | KAR-007 madde 1 |
| Büyük metin | 3:1 | 4,5:1 | KAR-007 madde 1 |

**Yayın kuralı:** Minimumun altı yayını engeller (`block-publish`). Minimum ile hedef arasında kalan değer kayıtlı istisna gerektirir (`warn-registered-exception`). Bu kurallar `module-color-roles.json` içindeki `contrast_policy` ile aynıdır.

**Statik hesap ve DOM ölçümü ayrıdır.** Aşağıdaki oranlar, repodaki değerlerden WCAG formülüyle hesaplanmıştır. Gerçek sayfadaki hesaplanmış renk ve zemin değerleri DOM ölçümüyle doğrulanmadıkça **ölçüm bekliyor** sayılır.

| Değer | Kullanım | Zemin ve statik oran | Statik durum | DOM ölçümü |
| -- | -- | -- | -- | -- |
| `#44546A` | Bölüm A satır 1–4 | `#FFFFFF` 7,71 · `#F3F5F7` 7,06 · `#F4F6F9` 7,13 · `#F8FAFC` 7,37 | 7:1 hedefini sağlar | Bekliyor |
| `#34475D` | Bölüm A satır 5 | `#EDF1F5` 8,39 | 7:1 hedefini sağlar | Bekliyor |
| `#3C6DA8` | Bölüm A satır 6–7 (odak) | `#FFFFFF` 5,32 · `#F3F5F7` 4,87 | 3:1 odak eşiğini sağlar. 7:1 hedefi odak için zorunlu değildir | Bekliyor |
| `#8AB4EC` (eski odak, referans) | Bölüm A satır 6–7 öncesi | `#FFFFFF` 2,14 · `#F3F5F7` 1,96 | 3:1 altında. Değişikliğin gerekçesi budur | Ölçüm gerekmez; statik sonuç yeterli |

**Canlı salt okunur DOM ölçümü (8 sayfa, EXA-70 yorumu 30203b16, 18.12.2026):** K-1 gövde metni, K-2 yarıçap, K-3 odak, K-4 üst çubuk ve K-7 odak rengi ölçüldü. Hiçbir sayfa dört hedefi birden tutmuyor. K-4 58px yalnız `/panel` sayfasında tutuldu; diğer yedi sayfada yükseklik 70px ile 124px arasında. Metin kontrastı 4,5:1 altında kalan sayfalar: `/panel` (3,25 / 4,27 / 4,47), `me/home-ui` (3,9 / 3,52), `me/releases-ui` (4,2). Diğer beş sayfada 4,5:1 altı metin çifti bulunmadı. SVG ikonsuz buton oranı düşük; kural: her butonda SVG ikon.

**Ölçüm bekleyen kapsam:**
- V10 seçicilerinin gerçek DOM'daki hesaplanmış renk ve zemin değerleri (EXA-72 kabul kanıtı).
- UI Kit, eğitim, şehir yönetimi ve giriş ekranları. Bunlar renk benzerliği nedeniyle değişmez ve ayrı gerçek DOM ölçümü ile onay gerektirir (KAR-007 madde 4; EXA-70).
- `module-color-roles.json` içindeki 8 `measure-required` satırı. Bu sözleşmenin kapsamı dışındadır (bölüm 7, madde 9).

---

## 5. Dokunulmayacaklar

| Alan | Kaynak | Neden |
| -- | -- | -- |
| UI Kit ve ortak bileşenler | `aidexa_people/static/ui-kit.css`, `ui-kit.js` | KAR-007 madde 4. Odak `#8ab4ec` burada kalır. **18.12.2026 23:42 kararıyla değişti:** `--ui-focus` `#3c6da8` (bölüm 8) |
| Eğitim | `aidexa_people/static/training.css` | KAR-007 madde 4. Ayrı ölçüm ve onay gerekir |
| Şehir yönetimi | `aidexa_people/static/city.css` | KAR-007 madde 4. Ayrı ölçüm ve onay gerekir |
| Giriş ekranı | `portal/portal.css` (login kapsamı) | KAR-007 madde 4. Ayrı ölçüm ve onay gerekir |
| Logo | `ui/assets/logo.png` ve SHA-256 değeri | PROTECTED-UI |
| Yerleşim, boyut, yazı tipi | V10 menü genişlikleri (248/72/220/64/218 px), gövde `13px / 1.45` (K-1 kararı: ekranlarda değişmez; **18.12.2026 23:42 kararıyla değişti:** V10 gövde `14px / 20px`, bölüm 8), panel ve buton boyutları | KAR-007 madde 1 (K1); bölüm 7, madde 1 |
| Referans kaynak | `ui/workspace.css` | KAR-007 madde 4 |
| Tarihsel fabrika sözlüğü | `shared/design-system/factory-tokens.json`, `module-color-roles.json` | Snapshot olarak korunur. Düzeltme yeni onaylı sürüm olarak eklenir (KAR-007 madde 4) |
| Mevcut testler | `tests/test_ui_standard_browser.py` ve diğerleri | Zayıflatılmaz, silinmez, skip eklenmez |

---

## 6. Test ve geri dönüş planı

Bu bölüm yalnız tanımdır. Hiçbir test bu belge kapsamında çalıştırılmaz.

**Ortam kuralı:** `AGENTS.md` ve `CLAUDE.md` uyarınca izole veya test ortamı kurulmaz ve önerilmez. Testler GitHub CI'da, canlı sunucu işlemleri ise kullanıcının işleme özel onayıyla canlı sunucuda yapılır.

**Test kümesi:**
1. **Statik doğrulama (CI):** Bölüm 4 oranları ve bölüm A değerleri yeniden hesaplanır. Mevcut `tests/test_ui_standard_browser.py` çalışır ve geçmelidir. Yeni test gerekiyorsa ayrı iş olarak açılır.
2. **Regresyon (CI):** Menü, flyout, ESC ve dış tıklama, filtre, liste, sayfalama, kayıt formu, login ve yetki testleri değişmeden geçer.
3. **DOM kontrast ölçümü (canlı, onaylı):** V10 seçicileri için hesaplanmış renk ve zemin ölçülür. Hedef: normal metin 4,5:1 ve kurum hedefi 7:1; odak 3:1. Ölçüm sayfasında kişisel veri, gerçek kayıt veya ekran görüntüsü kullanılmaz.
4. **Odak görünürlüğü:** Klavye ile gezinmede odak halkası 3px ve 3:1 eşiğinin üstündedir.

**Birleştirme kuralı:** Tek amaçlı PR. CI yeşil olmadan birleştirme yapılmaz. Bu PR marka ve ikon kapsamına dokunduğu için kullanıcı onayı olmadan birleştirilmez. Birleştirme ve canlı yayın ayrı kullanıcı onayı gerektirir (KAR-007 madde 5).

**Geri dönüş planı:**
- Değişiklik tek PR ve tek değişiklik kümesi olarak tanımlanır. Geri dönüş `git revert` ile yapılır. Force push, rebase veya stash kullanılmaz.
- Canlıda uygulamadan önce mevcut `portal/v10.css` yedeklenir ve yedek yolu kayda geçer.
- Canlıda geri dönüş, bölüm A'daki eski değerlerin geri yazılmasıdır. Bu işlem ayrı kullanıcı onayı gerektirir.
- Geri dönüş tetikleyicileri: menü, flyout veya filtre bozulması; odak göstergesinin 3:1 altına düşmesi; mevcut testlerin başarısız olması.

---

## 7. Açık karar kalemleri

Her kalem için karar gerekip gerekmediği belirtilmiştir. Bu bölüm, kullanıcı karar verene kadar uygulamayı bloke eder.

1. **K-1 gövde metni (KARAR ALINDI, 18.12.2026):** Kaynakta `14px / 20px`, ekranlarda `13px / 1.45` kalır. Kullanıcı seçimi: "Kaynakta 14/20, ekranlarda 13/1.45 kalsın (Önerilen)". Kayıt: EXA-71 yorumu 5d094510. Sözleşme değeri: merkezi token 14/20, uygulanan ekran değeri 13/1.45 (değişmez).
2. **K-4 üst çubuk (KARAR ALINDI; CANLI UYGULAMA 23:13 KARARINDA ONAYLI):** Kullanıcı kararı "Tüm ekranlar 58px olsun". Kaynak token `58px` olarak kalır. Canlı V8 "Benim Sayfam" ve yönetim ekranlarındaki `70px` değeri A-14 kuralı ("onaylı arayüzler aynen") nedeniyle değişmez. Canlı V8 "Benim Sayfam" ve yönetim ekranı (70px) için A-14 çelişkisi, 23:13 kararında A-14'e eklenen istisna satırıyla kapatıldı. İstisna yalnız ölçü ve renk düzeltmelerini kapsar; yeniden tasarım yoktur. Personel sayfaları için kapsam kararı (EXA-71 yorumu b3c93554): yalnız üst satır 58px; iki satırlı başlıklarda gezinme satırı (~21px) ayrı bileşen sayılır. Kayıtlar: a86eac36, b3c93554.
3. **K-5 bildirim süresi (KARAR ALINDI, 18.12.2026):** `8s` yalnız tasarım sistemi kararıdır. Canlı ekranlarda değişiklik yapılmaz. Kayıt: EXA-71 yorumu c03f33c2.
4. **K-2 varsayılan yarıçap (KARAR ALINDI, 18.12.2026):** Tasarım sistemi varsayılanı `8px`. Portal temaları (`15px`, `17px`) kendi değerini korur. Mevcut temalar değişmez. Kayıt: EXA-71 yorumu c03f33c2.
5. **Odak rengi (KARAR ALINDI, 18.12.2026):** `#8AB4EC` seçilebilir seçenek olarak KAR-007 metnine eklenir. Varsayılan `#3C6DA8` kalır. Kontrast ölçümü sonrası doğrulanır. Kayıt: EXA-71 yorumu c03f33c2.
6. **K1 kapsamı (KARAR ALINDI, 18.12.2026):** Kullanıcı seçimi: "Tüm PROTECTED-UI renkleri kapsamlı". K1 kapsamı PR #63 ile yazılan biçimde kalır: V8 ve diğer korunan renkler dahil. Bu kapsam canlı renk değişikliği anlamına gelmez; her canlı değişiklik ayrı kullanıcı onayı ister (K-6 ve K-9 kararları).
7. **K-6 ila K-9 (KAYNAK BULUNDU, 18.12.2026):** Kaynak Linear'daki IDEXA Design System belgesidir, repoda değildir. K-6: Faz 0 kapsamı, her canlı değişiklik ayrı kullanıcı onayı ister. K-7: Odak rengi `#3C6DA8` varsayılan, `#8AB4EC` yönetici tarafından seçilebilir (KAR-024); her seçenek 4,5:1 ve 3:1 ile doğrulanır. K-8: `#44546A` kapsam dışı; yalnız onaylı renk rolü olarak kullanılır. K-9: KAR-006 canlı değişiklik için kullanıcı onayıyla sınırlanır. Bu sözleşme bu kararları olduğu gibi kullanır.
8. **DOM ölçümü ve kabul (KISMEN ÖLÇÜLDÜ):** 8 sayfa canlı ölçüldü (EXA-70 yorumu 30203b16). UI Kit, eğitim, şehir ve giriş ekranlarının ayrı ölçümü ve onayı bekliyor (EXA-70, EXA-72).
9. **KAR-018 modül satırları (ÖLÇÜM BEKLİYOR, bu sözleşme dışı):** `module-color-roles.json` içinde 8 `measure-required` satırı ve 15 kayıtlı kontrast istisnası var. Bu satırlar bu sözleşmenin kapsamı dışındadır ve ayrı bir karar gerektirir.

10. **Kontrast düzeltmeleri (ÖNERİ KABUL EDİLDİ; CANLIYA ALMA 23:13 KARARINDA ONAYLI):** Kullanıcı marka önerisini kabul etti: portal-blue zemin `#0079d2` (4,50), portal-fluent zemin `#0077d7` (4,55), portal-night zemin `#007bc5` (4,53), portal-violet zemin `#8659ea` (4,53), giriş butonu başlangıç rengi `#098665` (4,56; gradyanın açık ucu ayrıca kontrol edilir), tablo başlığı metni `#617285` (4,52). Canlı uygulama ayrı onay ister.
    Fabrika kümesindeki beş ek çift (karar: aynı yaklaşımla öneri): v10 text-muted `#68768a` → `#647184` (4,53); portal-blue accent metin `#086bdf` → `#0865d3` (4,54); portal-fluent accent metin `#006ee8` → `#0063d1` (4,51); portal-night accent `#1876d9` koyu zeminde (`#07182a`) → `#1f80e6` (4,51); portal-night accent `#1876d9` (`#152d47`) → `#4596ea` (4,54). Kod bu PR'da ayrı dalda hazırlanır; canlı uygulama sunucudaki Claude tarafından, yedek ve geri dönüş planıyla yapılır. Kayıt: EXA-71 yorumu 5b098038 ve 23:13 kararı c4f21579.
11. **K-2 simge butonları (KARAR ALINDI, 18.12.2026):** Seçim "B · Hepsi 8px (Önerilen)". Satır içi simge butonları dahil tüm butonlar 8px. Avatar ve durum noktası kapsam dışıdır. Reddedilen: A (yuvarlak simge istisnası). Kayıt: EXA-71 yorumu b110afb4.
12. **KAR-018 sınır satırları (KARAR ALINDI, 18.12.2026):** "Kabul: yalnız sınır gerekli yerlerde (Önerilen)." 8 modül sınır satırı için `#cbd4de`–`#ccd5df` yerine `#526781`, yalnız sınır gereken alanlarda. Kaynak: `shared/design-system/module-color-roles.json`, state `measure-required`. Canlı uygulama aynı sunucu kararına bağlıdır. Kayıt: EXA-71 yorumu a756ae03.
13. **Uygulama kapsamı (KARAR ALINDI, 18.12.2026 23:13):** Personel sayfaları (İzinlerim, Kişisel Gelişim, Destek, Sizi Dinliyoruz, Yenilikler ve yönetim Yenilikler): satır yüksekliği 20px, buton köşesi 8px, tek odak rengi (K-7), ana buton `#315F97`, Yenilikler metin kontrastı düzeltilir; ikonsuz butonlara SVG ikon eklenir. Kabul edilen 6 marka çifti, 5 ek kontrast çifti ve 8 sınır rengi uygulanır. V10 `/panel` ve V8 Benim Sayfam da aynı düzeltmeleri alır. A-14'e istisna satırı eklendi; istisna yalnız ölçü ve renk düzeltmelerini kapsar. Kayıt: EXA-71 yorumu c4f21579.

---

## 8. Karar kayıtları

| Referans | Kaynak | Bu belgedeki kullanım |
| -- | -- | -- |
| KAR-007 K1 | `docs/governance/CURRENT/idexa-design-system.md` (güncel `e6e8e51` sürümü) | Kapsam: "A-14 kapsamındaki tüm renkler" (18.12.2026). Bölüm 3 renk listesi yalnız V10'dur |
| KAR-007 K2 | Aynı dosya | AA 4,5:1 zorunlu, kurum hedefi 7:1, odak 3:1, büyük metin 3:1 (bölüm 4) |
| KAR-007 madde 3 | Aynı dosya | Bölüm A renk değerleri (`#44546A`, `#34475D`, `#3C6DA8`) |
| KAR-007 madde 4 | Aynı dosya | Dokunulmayacak alanlar (bölüm 5) |
| KAR-007 madde 5 | Aynı dosya | Tek amaçlı PR, birleştirme ve yayın için ayrı onay (bölüm 6) |
| K-1 ila K-5 | `shared/design-system/central-tokens.json` (PR #62, `4032f0a`) | Bölüm B değerleri, uygulanmayan merkezi tokenlar |
| K-6 ila K-9 | Linear'daki IDEXA Design System belgesi (kaynak bulundu, 18.12.2026; EXA-71 yorumu 5b098038) | Bölüm 7, madde 7 |
| KAR-018 | `shared/design-system/typography-menu-policy.json`, `module-color-roles.json` | Gövde metni çelişkisi (bölüm 7, madde 1) ve kontrast politikası (bölüm 4) |
| PROTECTED-UI | `PROTECTED-UI.md` | Korunan öğeler (bölüm 2) |

**Bu belge karar kaydı değildir.** Karar kaydı için Linear'daki Merkezi Karar Yönetimi ve ilgili modül belgesi kullanılır. Bu taslak Linear'a yazılmamıştır.

---

## 8. 18.12.2026 23:42 kullanıcı kararları (PR: `ds/odak-v10-yazi-portal-night`)

Bu bölüm yukarıdaki önceki hükümlerin (bölüm 5 ve bölüm 7 madde 1, 2, 5) yerine geçer. Çelişen eski satırlar tarihsel kayıttır.

| # | Karar | Eski | Yeni |
| -- | -- | -- | -- |
| 1 | Açık zeminde tek odak kuralı | `#8ab4ec` odak, Bootstrap gölge odağı (`0.25rem rgba(13,110,253,.25)`), V8 `live-home` `#8ba6c8` ve 2px `#b3cbe4` ikinci kural, `management.css` gölge odağı, `ui.css` 2px `#3273bd` | `3px solid #3C6DA8` (outline). `#8AB4EC` yalnız koyu zeminde kalabilir |
| 2 | V10 gövde | `13px / 1,45` ve "ilk yayında görünür değişiklik yok" | `14px / 20px` (satır yüksekliği 20px). Diğer rol boyutları değişmez |
| 3 | portal-night vurgu metni | Vurgu metni `--accent` (`#1876d9`) | Ayrı değişken `--portal-accent-text` = `#4596EA`; düğme zemini `--accent` `#1876d9` kalır |
| 4 | K-4 üst çubuk | Yönetim `.adm-top` `70px` | `58px` (iki satırlı başlıkta yalnız üst satır 58px; dar ekranda `min-height: 58px`) |

**Kontrast (WCAG):** `#3C6DA8` odak: `#FFFFFF` 5,32 · `#F3F5F7` 4,87 · `#F2F8FF` 4,98. `#4596EA` metin: `#07182A` 5,80 · `#152D47` 4,54 · `#11283F` 4,86 · kart gradyanının açık ucu `#233D59` 3,61 (4,5 altında, açık risk).

**Korunanlar:** `ui/*` ve `reference/*` baseline HTML dosyaları ve `ui/vendor/bootstrap.min.css` değişmedi (PROTECTED-UI). Bootstrap gölge odağı `portal/v10.css` içindeki geçersiz kılma bloğuyla kaldırıldı. Giriş ekranı odağı (`portal/portal.css`, `#0cb387`) ve portal temalarının `--focus` değerleri bu PR kapsamı dışıdır.
