# DS-02 / EXA-59 — Kalan token, marka ve gömülü renk envanteri + odak 3:1 denetimi

Claude Code kanalı, 18.12.2026. Kaynak: `main` 42b6704. Bu belge envanterdir; **hiçbir renk/görünüm değeri değiştirilmedi**, hiçbir tablodaki "öneri" karar değildir. Makine okunur karşılığı: `EXA-59-envanter.json`. Canlıya, sunucuya ve Linear'a dokunulmadı.

## 0. Özet

| Konu | Sonuç |
|---|---|
| factory-tokens.json | 132 token; 73 düzenlenebilir opak renk; **59 diğer** (bu belgede tablo 1) |
| 59 tokenın önerilen sınıfı | renk bileşeni düzenlenebilir olabilir: **13**; sabit (ölçü): **36**; karar gerekli: **10** |
| Giriş/marka renkleri | 4 token (`login/page-bg`, `text`, `brand`, `accent`) + 1 degrade (`button-bg`); logo renksel olarak yeşil değil (lacivert raster) |
| Doğrulayıcıdaki sabit literal | 23 satır (21 satır mevcut kod + 2 satır bu PR) |
| Koddaki token dışı durum/vurgu rengi | 186 kullanım, 123 farklı değer; token durumu: Evet 32 / Kısmen 27 / Yok 127 |
| Odak denetimi | `validateCandidate(..., {focus:"report"\|"enforce"})`; yeni testler dahil `node theme-color-validator.test.mjs` 191/191 geçti (mevcut 179 + 12 yeni) |
| Önemli bulgu | K-7 seçilebilir odak rengi `#8ab4ec` açık zeminlerde 3:1 altında (beyaz 2,14; `#f0f5fc` 1,95). Bu, ui-kit fabrika odak değeridir. |

## 1. 59 token envanteri (düzenlenebilir 73 renk dışında)

Sütunlar: bağlam, anahtar, değer, tür, içindeki renkler, kaynak (dosya · selector · özellik), önerilen sınıf (öneri), not. Merkezi karşılıklar: K-1 gövde 14px/20px, K-2 köşe 8px, K-3 odak halkası 3px, K-4 üst çubuk 58px, K-5 bildirim süresi 8s (`central-tokens.json`).

Dağılım — sınıf:

| Önerilen sınıf | Adet |
|---|---|
| karar gerekli | 10 |
| renk bileşeni düzenlenebilir olabilir | 13 |
| sabit (ölçü) | 36 |

Dağılım — tür:

| Tür | Adet |
|---|---|
| boşluk | 7 |
| degrade | 5 |
| diğer | 13 |
| gölge | 6 |
| köşe | 12 |
| motion | 4 |
| renk (giriş/marka, kilitli kapsam) | 4 |
| yazı | 7 |
| z-index | 1 |

| # | Bağlam | Anahtar | Değer | Tür | İçindeki renkler | Kaynak | Önerilen sınıf (öneri) | Not |
|---|---|---|---|---|---|---|---|---|
| 1 | v10 | sidebar-width | `248px` | diğer | - | portal/v10.css · `:root` · --nav | sabit (ölçü) | - |
| 2 | v10 | font | `13px/1.45 'Segoe UI',Arial,sans-serif` | yazı | - | portal/v10.css · `body` · font | karar gerekli | 13px/1.45 gövde yazısı; K-1 (14px/20px) ile farklı. Tipografi KAR-018/K3 (validateTypography) ile ilişkili. |
| 3 | v10 | sidebar-collapsed-width | `72px` | diğer | - | portal/v10.css · `.shell.collapsed` · --nav | sabit (ölçü) | - |
| 4 | v10 | sidebar-tablet-width | `220px` | diğer | - | portal/v10.css · `.shell` · --nav | sabit (ölçü) | - |
| 5 | v10 | sidebar-mobile-width | `64px` | diğer | - | portal/v10.css · `.shell` · --nav | sabit (ölçü) | - |
| 6 | v10 | sidebar-mobile-expanded-width | `218px` | diğer | - | portal/v10.css · `.shell.mobileExpanded` · --nav | sabit (ölçü) | - |
| 7 | v10 | topbar-height | `58px` | diğer | - | portal/v10.css · `.topbar` · height | sabit (ölçü) | K-4 topbar-height 58px ile uyumlu. |
| 8 | v10 | panel-radius | `8px` | köşe | - | portal/v10.css · `.panel` · border-radius | sabit (ölçü) | K-2 radius-default 8px ile uyumlu. |
| 9 | v10 | panel-shadow | `0 2px 6px #293f541f` | gölge | #293f54 (alfa 0x1f) | portal/v10.css · `.panel` · box-shadow | renk bileşeni düzenlenebilir olabilir | Gölge rengi alfa içerir; doğrulayıcı alfayı reddeder (opak renk + sabit alfa ayrı kural gerekir). Ofset/yayılım sabit. |
| 10 | v10 | flyout-radius | `10px` | köşe | - | portal/v10.css · `.module-flyout` · border-radius | sabit (ölçü) | K-2 (8px) ile farklı; merkezi tokena eşleme kararı ayrı. |
| 11 | v10 | flyout-z-index | `1050` | z-index | - | portal/v10.css · `.module-flyout` · z-index | sabit (ölçü) | - |
| 12 | portal-blue | panel-shadow | `0 7px 13px #183f7425,0 1px 2px #183f7420` | gölge | #183f74 (alfa 0x25), #183f74 (alfa 0x20) | portal/ui.css · `:root` · --shadow | renk bileşeni düzenlenebilir olabilir | Gölge rengi alfa içerir; doğrulayıcı alfayı reddeder (opak renk + sabit alfa ayrı kural gerekir). Ofset/yayılım sabit. |
| 13 | portal-blue | panel-radius | `15px` | köşe | - | portal/ui.css · `:root` · --radius | sabit (ölçü) | K-2 (8px) ile farklı; merkezi tokena eşleme kararı ayrı. |
| 14 | portal-blue | card-bg | `linear-gradient(145deg,#fff,#e7f2ff)` | degrade | #ffffff, #e7f2ff | portal/ui.css · `:root` · --card | renk bileşeni düzenlenebilir olabilir | Degrade durak renkleri opak; durak sayısı/açı sabit kalır. |
| 15 | portal-fluent-gray | panel-shadow | `0 5px 8px #263e5b29,0 1px 2px #263e5b19` | gölge | #263e5b (alfa 0x29), #263e5b (alfa 0x19) | portal/ui.css · `[data-theme=slate]` · --shadow | renk bileşeni düzenlenebilir olabilir | Gölge rengi alfa içerir; doğrulayıcı alfayı reddeder (opak renk + sabit alfa ayrı kural gerekir). Ofset/yayılım sabit. |
| 16 | portal-fluent-gray | panel-radius | `17px` | köşe | - | portal/ui.css · `[data-theme=slate]` · --radius | sabit (ölçü) | K-2 (8px) ile farklı; merkezi tokena eşleme kararı ayrı. |
| 17 | portal-fluent-gray | card-bg | `linear-gradient(145deg,#fbfdff 8%,#e6ecf3 100%)` | degrade | #fbfdff, #e6ecf3 | portal/ui.css · `[data-theme=slate]` · --card | renk bileşeni düzenlenebilir olabilir | Degrade durak renkleri opak; durak sayısı/açı sabit kalır. |
| 18 | portal-night | panel-shadow | `0 7px 16px #0005` | gölge | #000000 (alfa 0x55) | portal/ui.css · `[data-theme=night]` · --shadow | renk bileşeni düzenlenebilir olabilir | Gölge rengi alfa içerir; doğrulayıcı alfayı reddeder (opak renk + sabit alfa ayrı kural gerekir). Ofset/yayılım sabit. |
| 19 | portal-night | panel-radius | `15px` | köşe | - | portal/ui.css · `:root` · --radius | sabit (ölçü) | K-2 (8px) ile farklı; merkezi tokena eşleme kararı ayrı. |
| 20 | portal-night | card-bg | `linear-gradient(145deg,#233d59,#11283f)` | degrade | #233d59, #11283f | portal/ui.css · `[data-theme=night]` · --card | renk bileşeni düzenlenebilir olabilir | Degrade durak renkleri opak; durak sayısı/açı sabit kalır. |
| 21 | portal-violet | panel-shadow | `0 7px 15px #34256c22` | gölge | #34256c (alfa 0x22) | portal/ui.css · `[data-theme=violet]` · --shadow | renk bileşeni düzenlenebilir olabilir | Gölge rengi alfa içerir; doğrulayıcı alfayı reddeder (opak renk + sabit alfa ayrı kural gerekir). Ofset/yayılım sabit. |
| 22 | portal-violet | panel-radius | `15px` | köşe | - | portal/ui.css · `:root` · --radius | sabit (ölçü) | K-2 (8px) ile farklı; merkezi tokena eşleme kararı ayrı. |
| 23 | portal-violet | card-bg | `linear-gradient(145deg,#fff,#eeebfa)` | degrade | #ffffff, #eeebfa | portal/ui.css · `[data-theme=violet]` · --card | renk bileşeni düzenlenebilir olabilir | Degrade durak renkleri opak; durak sayısı/açı sabit kalır. |
| 24 | portal-common | font | `'Segoe UI',Arial,sans-serif` | yazı | - | portal/ui.css · `:root` · font-family | karar gerekli | Yazı ailesi; KAR-018/K3 font_family alanı (validateTypography) ile ilişkili, renk tokenı değil. |
| 25 | portal-common | button-radius | `10px` | köşe | - | portal/ui.css · `.btn` · border-radius | sabit (ölçü) | K-2 (8px) ile farklı; merkezi tokena eşleme kararı ayrı. |
| 26 | portal-common | button-motion | `transform .16s,box-shadow .16s` | motion | - | portal/ui.css · `.btn` · transition | sabit (ölçü) | - |
| 27 | portal-common | button-hover-transform | `translateY(-2px)` | motion | - | portal/ui.css · `.btn:hover,.tile:hover` · transform | sabit (ölçü) | - |
| 28 | portal-common | button-active-transform | `translateY(1px)` | motion | - | portal/ui.css · `.btn:active,.tile:active` · transform | sabit (ölçü) | - |
| 29 | ui-kit | icon-width | `16px` | diğer | - | aidexa_people/static/ui-kit.css · `.ui-ico` · width | sabit (ölçü) | - |
| 30 | ui-kit | icon-height | `16px` | diğer | - | aidexa_people/static/ui-kit.css · `.ui-ico` · height | sabit (ölçü) | - |
| 31 | ui-kit | icon-stroke-width | `2` | diğer | - | aidexa_people/static/ui-kit.css · `.ui-ico` · stroke-width | sabit (ölçü) | - |
| 32 | ui-kit | button-motion | `background-color .15s ease,border-color .15s ease,color .15s ease,box-shadow .15s ease` | motion | - | aidexa_people/static/ui-kit.css · `button.ui-btn,a.ui-btn` · transition | sabit (ölçü) | - |
| 33 | ui-kit | button-gap | `7px` | boşluk | - | aidexa_people/static/ui-kit.css · `button.ui-btn,a.ui-btn` · gap | sabit (ölçü) | - |
| 34 | ui-kit | back-radius | `8px` | köşe | - | aidexa_people/static/ui-kit.css · `.ui-back` · border-radius | sabit (ölçü) | K-2 radius-default 8px ile uyumlu. |
| 35 | ui-kit | back-padding | `8px 12px` | boşluk | - | aidexa_people/static/ui-kit.css · `.ui-back` · padding | sabit (ölçü) | - |
| 36 | login | page-bg | `#edf4f1` | renk (giriş/marka, kilitli kapsam) | #edf4f1 | portal/portal.css · `:root` · background | karar gerekli | Giriş/marka kapsamı validator RULES içinde kilitli (UNKNOWN_SCOPE); düzenlenebilirlik marka kararı ister. |
| 37 | login | text | `#183b35` | renk (giriş/marka, kilitli kapsam) | #183b35 | portal/portal.css · `:root` · color | karar gerekli | Giriş/marka kapsamı validator RULES içinde kilitli (UNKNOWN_SCOPE); düzenlenebilirlik marka kararı ister. |
| 38 | login | font | `system-ui, sans-serif` | yazı | - | portal/portal.css · `:root` · font-family | karar gerekli | Yazı ailesi; KAR-018/K3 font_family alanı (validateTypography) ile ilişkili, renk tokenı değil. |
| 39 | login | brand | `#087c65` | renk (giriş/marka, kilitli kapsam) | #087c65 | portal/portal.css · `.brand strong` · color | karar gerekli | Giriş/marka kapsamı validator RULES içinde kilitli (UNKNOWN_SCOPE); düzenlenebilirlik marka kararı ister. |
| 40 | login | accent | `#0cb387` | renk (giriş/marka, kilitli kapsam) | #0cb387 | portal/portal.css · `.login-icon` · color | karar gerekli | Giriş/marka kapsamı validator RULES içinde kilitli (UNKNOWN_SCOPE); düzenlenebilirlik marka kararı ister. |
| 41 | login | card-radius | `28px` | köşe | - | portal/portal.css · `.login` · border-radius | sabit (ölçü) | K-2 (8px) ile farklı; merkezi tokena eşleme kararı ayrı. |
| 42 | login | button-bg | `linear-gradient(145deg,#0cb387,#087c65)` | degrade | #0cb387, #087c65 | portal/portal.css · `.primary,button` · background | karar gerekli | Giriş butonu degradesi (marka kilitli). Kabul edilmiş öneri: başlangıç #0cb387→#098665 (uygulanmadı). Beyaz metin: başlangıç 2,69:1 (eşik altı). |
| 43 | login | button-radius | `12px` | köşe | - | portal/portal.css · `.primary,button` · border-radius | sabit (ölçü) | K-2 (8px) ile farklı; merkezi tokena eşleme kararı ayrı. |
| 44 | people-management | font | `system-ui,-apple-system,sans-serif` | yazı | - | aidexa_people/static/management.css · `:root` · font-family | karar gerekli | Yazı ailesi; KAR-018/K3 font_family alanı (validateTypography) ile ilişkili, renk tokenı değil. |
| 45 | people-management | font-size | `14px` | yazı | - | aidexa_people/static/management.css · `:root` · font-size | sabit (ölçü) | K-1 body-font-size 14px ile uyumlu. |
| 46 | people-management | card-radius | `14px` | köşe | - | aidexa_people/static/management.css · `.card` · border-radius | sabit (ölçü) | K-2 (8px) ile farklı; merkezi tokena eşleme kararı ayrı. |
| 47 | people-management | card-padding | `20px` | boşluk | - | aidexa_people/static/management.css · `.card` · padding | sabit (ölçü) | - |
| 48 | people-management | card-shadow | `0 4px 14px #34475d09` | gölge | #34475d (alfa 0x09) | aidexa_people/static/management.css · `.card` · box-shadow | renk bileşeni düzenlenebilir olabilir | Gölge rengi alfa içerir; doğrulayıcı alfayı reddeder (opak renk + sabit alfa ayrı kural gerekir). Ofset/yayılım sabit. |
| 49 | people-management | input-radius | `7px` | köşe | - | aidexa_people/static/management.css · `input,select` · border-radius | sabit (ölçü) | K-2 (8px) ile farklı; merkezi tokena eşleme kararı ayrı. |
| 50 | admin-layout | font-size | `14px` | yazı | - | portal/admin.css · `.adm` · font-size | sabit (ölçü) | K-1 body-font-size 14px ile uyumlu. |
| 51 | admin-layout | sidebar-padding | `18px 12px` | boşluk | - | portal/admin.css · `.adm-side` · padding | sabit (ölçü) | - |
| 52 | admin-layout | topbar-height | `70px` | diğer | - | portal/admin.css · `.adm-top` · height | karar gerekli | K-4 (58px) ile çelişir: admin düzeni 70px. |
| 53 | admin-layout | content-padding | `20px 26px` | boşluk | - | portal/admin.css · `.adm-content` · padding | sabit (ölçü) | - |
| 54 | admin-layout | panel-padding | `20px` | boşluk | - | portal/admin.css · `.adm-panel` · padding | sabit (ölçü) | - |
| 55 | people-table | table-cell-padding | `11px 8px` | boşluk | - | aidexa_people/static/management.css · `th,td` · padding | sabit (ölçü) | - |
| 56 | people-table | table-row-border | `1px solid #edf0f3` | diğer | #edf0f3 | aidexa_people/static/management.css · `th,td` · border-bottom | renk bileşeni düzenlenebilir olabilir | Kenarlık kalınlığı/stili sabit; yalnız renk bileşeni. |
| 57 | people-table | table-header-font-size | `12px` | yazı | - | aidexa_people/static/management.css · `th` · font-size | sabit (ölçü) | 12px; K-1 gövde 14px altında (başlık yazısı). |
| 58 | update-notice | notice-border | `1px solid #cbd4de` | diğer | #cbd4de | aidexa_people/static/update-notice.css · `.un-box` · border | renk bileşeni düzenlenebilir olabilir | Kenarlık kalınlığı/stili sabit; yalnız renk bileşeni. |
| 59 | update-notice | notice-button-border | `1px solid #cbd4de` | diğer | #cbd4de | aidexa_people/static/update-notice.css · `.un-box .un-btn` · border | renk bileşeni düzenlenebilir olabilir | Kenarlık kalınlığı/stili sabit; yalnız renk bileşeni. |

Not: "renk bileşeni düzenlenebilir olabilir" gölge/degrade/kenarlık içindeki opak renk durakları içindir; ofset, yayılım, açı, durak sayısı sabit kalır. Gölge alfası ve degrade için mevcut doğrulayıcı alfayı/CSS'i reddeder; bu tokenlar düzenlenebilir olursa ayrı kural (opak renk + sabit alfa) gerekir. Giriş renkleri validator `RULES` içinde yoktur (`UNKNOWN_SCOPE`), kilitlidir.

## 2. Giriş / marka renkleri

Kapsam: `portal/portal.css` + `portal/portal.html` (giriş görünümü `view == "login"`, `portal/portal.html:36-56`). Giriş butonu `portal/portal.html:52` `<a class="primary" href="/giris/baslat">`. Aşağıdaki oranlar `contrastRatio` ile hesaplandı (WCAG 2.x).

### login/page-bg = `#edf4f1`

| Dosya:satır:sütun | Selector | Özellik | Kullanım |
|---|---|---|---|
| portal/portal.css:4:15 | `:root` | background | Giriş ve tüm portal.html görünümlerinin sayfa zemini |

| Çift | Oran | Sonuç |
|---|---|---|
| #183b35 metin / #edf4f1 | 10.96:1 | - |
| #087c65 marka / #edf4f1 | 4.61:1 | - |

Zemin; tek başına eşik yok.

### login/text = `#183b35`

| Dosya:satır:sütun | Selector | Özellik | Kullanım |
|---|---|---|---|
| portal/portal.css:3:10 | `:root` | color | Giriş ve portal.html varsayılan metin rengi |

| Çift | Oran | Sonuç |
|---|---|---|
| #183b35 / #edf4f1 | 10.96:1 | - |
| #183b35 / #ffffff | 12.24:1 | - |

Geçer (4,5 ve 7 üstü).

### login/brand = `#087c65`

| Dosya:satır:sütun | Selector | Özellik | Kullanım |
|---|---|---|---|
| portal/portal.css:26:9 | `.brand strong` | color | Başlık "AIDEXA" yazısı (beyaz üst çubuk) |
| portal/portal.css:29:25 | `.logo` | color | Logo kutusu rengi; logo <img> PNG olduğundan görsel etkisi yok |
| portal/portal.css:48:9 | `.eyebrow` | color | Giriş kartı üst etiketi "MERKEZİ ERİŞİM SİSTEMİ" |
| portal/portal.css:59:45 | `.primary,button` | background (degrade bitişi) | Giriş ve tüm düğmelerin degrade bitişi |
| portal/portal.css:82:53 | `.counter strong` | color | Sayaç değeri |
| portal/portal.css:112:45 ; 113:42 | `.icon` | background bitişi ; box-shadow (#087c6533) | Kategori ikon kutusu |
| portal/portal.css:117:39 | `.category-count` | color | Kategori sayısı yazısı |

| Çift | Oran | Sonuç |
|---|---|---|
| beyaz metin / #087c65 (düğme) | 5.15:1 | - |
| #087c65 / #ffffff (başlık, sayaç) | 5.15:1 | - |
| #087c65 / #f5fbf8 (eyebrow, kart sonu) | 4.91:1 | - |
| #087c65 / #e7f6ef (kategori sayısı, kart sonu) | 4.61:1 | - |
| #087c65 / #edf4f1 | 4.61:1 | - |

Tüm metin kullanımları 4,5:1 üstü; 7:1 hedefi altında.

### login/accent = `#0cb387`

| Dosya:satır:sütun | Selector | Özellik | Kullanım |
|---|---|---|---|
| portal/portal.css:46:31 | `.login-icon` | color (SVG stroke) | Giriş kartı kalkan simgesi |
| portal/portal.css:59:37 | `.primary,button` | background (degrade başlangıcı) | Giriş ("Güvenli Giriş Yap") ve tüm düğmelerin degrade başlangıcı; beyaz metin (portal.css:60) |
| portal/portal.css:149:21 | `a/button/summary :focus-visible` | outline 3px | Odak halkası |

| Çift | Oran | Sonuç |
|---|---|---|
| beyaz metin / #0cb387 (düğme başlangıcı) | 2.69:1 | 4,5 altında |
| #0cb387 simge / #f5fbf8 kart | 2.56:1 | non-text 3 altında |
| #0cb387 odak halkası / #edf4f1 zemin | 2.41:1 | non-text 3 altında |
| #0cb387 odak halkası / #ffffff | 2.69:1 | non-text 3 altında |

Kabul edilmiş öneri (UYGULANMADI, yalnız not): giriş butonu başlangıcı #0cb387 -> #098665; beyaz metin oranı 4.56:1 (4,5 üstü). Odak halkası #0cb387 de 3:1 altında; K-7 odak rengiyle ilişkisi karar bekler.

### İlgili ek renkler (4 tokenın dışında, aynı dosyada)

| Değer | Yer | Selector | Anlam | Kontrast / token |
|---|---|---|---|---|
| `linear-gradient(145deg,#0cb387,#087c65)` | portal/portal.css:59 | `.primary,button` | login/button-bg: giriş butonu ve portal.css kapsamındaki tüm <button> (ör. "Çıkış Yap") | beyaz metin: başlangıç 2.69:1 (düşük), bitiş 5.15:1; degrade üzerinde en kötü nokta başlangıçtır |
| `#35d7a9 (+ #087c65)` | portal/portal.css:112:37 | `.icon` | Kategori ikon kutusu degrade başlangıcı (beyaz ikon) | beyaz / #35d7a9 = 1.83:1 (non-text 3 altında); factory'de token yok |
| `#076a56` | portal/portal.css:113:22 | `.icon` | İkon kutusu alt gölgesi | gölge; eşik yok; factory'de token yok |
| `#657c74` | portal/portal.css:55,68 | `p ; .login small` | Giriş kartı açıklama ve küçük metin | #657c74 / #ffffff = 4.48:1 (4,5 altında, kenarda); ek bulgu |
| `#647e76` | portal/portal.css:28 | `.brand small` | Başlık alt yazısı "Kurumsal Uygulama Platformu" | #647e76 / #ffffff = 4.39:1 (4,5 altında); ek bulgu |

### Logo ve tema dosyaları

| Dosya | Kullanım | Bulgu |
|---|---|---|
| portal/aidexa-logo.png | portal/portal.html:16 başlıkta <img class="logo"> | 256x256 raster; baskın renkler lacivert/siyah/mavi tonları (ör. yaklaşık #081838, #183858, #284868). Yeşil içermez; yeşil giriş paleti (#0cb387/#087c65) logodan türemiş değildir. SVG fill yok. |
| portal/favicon.png, apple-touch-icon.png, favicon.ico | portal/portal.html:7-9 | Aynı lacivert palet. Logo PROTECTED-UI.md korumasındadır; değiştirilmez. |
| portal/assets/*.svg (simge seti) | Kategori simgeleri | SVG dosyalarında sabit #RRGGBB fill/stroke bulunmadı. |
| Keycloak giriş teması | - | Repoda yok: deploy/keycloak/ altında yalnız aidexa-test-mfa.md var; tema/ftl/css dosyası bulunmadı. Sunucudaki Keycloak teması bu envantere dahil değildir (kontrol edilemedi). |

Kabul edilmiş öneri (yalnız not, uygulanmadı): giriş butonu başlangıç rengi `#0cb387` -> `#098665` (beyaz metin 4,56:1). Bitiş `#087c65` 5,15:1 kalır; degradenin en düşük noktası 4,56:1 olur.

## 3. Koda gömülü renkler

### 3A. `theme-color-validator.mjs` sabit literalleri

Bu literaller `RULES` içindeki çiftlerde token adı yerine doğrudan #RRGGBB olarak yazılıdır; fabrika manifesti değişse bile sabit kalırlar. Python sunucu doğrulayıcısı (`aidexa_people/theme_validation.py`) kuralları bu dosyadan ayrıştırır, yani aynı literalleri kullanır.

| Dosya:satır | Değer | Bağlam | Anlam | Karşılık gelen token var mı |
|---|---|---|---|---|
| theme-color-validator.mjs:39 | `#364459` | v10 çifti #364459 / sidebar-bg | Sol menü düğmesi yazısı (portal/v10.css:1 .appbutton color:#364459) | Yok (v10 scope'ta menü yazı tokenı yok; yalnız menu-active-text var) |
| theme-color-validator.mjs:72 | `#ffffff` | ui-kit çifti text / #ffffff | ui-kit yüzey zemini (--ui-surface #fff, ui-kit.css:5) | Kısmen: kodda --ui-surface; ui-kit scope factory'de yüzey tokenı yok (v10/surface #fff değer olarak eşleşir) |
| theme-color-validator.mjs:76 | `#f0f5fc` | ui-kit çifti text / #f0f5fc | ui-kit üzerine gelince yüzey (--ui-surface-hover, ui-kit.css:5) | Kısmen: kodda --ui-surface-hover; factory'de yok |
| theme-color-validator.mjs:123 | `#f2f7ff` | portal-blue çifti #f2f7ff / sidebar-bg | Portal kenar çubuğu yazı rengi (portal/ui.css:5 .sidebar color:#f2f7ff) | Yok (kenar çubuğu yazı tokenı yok) |
| theme-color-validator.mjs:127 | `#f2f7ff` | portal-blue çifti #f2f7ff / sidebar-gradient-end | Portal kenar çubuğu yazı rengi (portal/ui.css:5 .sidebar color:#f2f7ff) | Yok (kenar çubuğu yazı tokenı yok) |
| theme-color-validator.mjs:171 | `#f2f7ff` | portal-fluent-gray çifti #f2f7ff / sidebar-bg | Portal kenar çubuğu yazı rengi (portal/ui.css:5 .sidebar color:#f2f7ff) | Yok (kenar çubuğu yazı tokenı yok) |
| theme-color-validator.mjs:175 | `#f2f7ff` | portal-fluent-gray çifti #f2f7ff / sidebar-gradient-end | Portal kenar çubuğu yazı rengi (portal/ui.css:5 .sidebar color:#f2f7ff) | Yok (kenar çubuğu yazı tokenı yok) |
| theme-color-validator.mjs:219 | `#f2f7ff` | portal-night çifti #f2f7ff / sidebar-bg | Portal kenar çubuğu yazı rengi (portal/ui.css:5 .sidebar color:#f2f7ff) | Yok (kenar çubuğu yazı tokenı yok) |
| theme-color-validator.mjs:223 | `#f2f7ff` | portal-night çifti #f2f7ff / sidebar-gradient-end | Portal kenar çubuğu yazı rengi (portal/ui.css:5 .sidebar color:#f2f7ff) | Yok (kenar çubuğu yazı tokenı yok) |
| theme-color-validator.mjs:267 | `#f2f7ff` | portal-violet çifti #f2f7ff / sidebar-bg | Portal kenar çubuğu yazı rengi (portal/ui.css:5 .sidebar color:#f2f7ff) | Yok (kenar çubuğu yazı tokenı yok) |
| theme-color-validator.mjs:271 | `#f2f7ff` | portal-violet çifti #f2f7ff / sidebar-gradient-end | Portal kenar çubuğu yazı rengi (portal/ui.css:5 .sidebar color:#f2f7ff) | Yok (kenar çubuğu yazı tokenı yok) |
| theme-color-validator.mjs:131 | `#ffffff` | portal-blue çifti #ffffff / accent | Vurgu zemini üstündeki beyaz yazı (portal/ui.css:5 .nav.active color:white) | Yok ("accent üstü yazı" tokenı yok) |
| theme-color-validator.mjs:135 | `#ffffff` | portal-blue çifti #ffffff / accent-secondary | Vurgu zemini üstündeki beyaz yazı (portal/ui.css:5 .nav.active color:white) | Yok ("accent üstü yazı" tokenı yok) |
| theme-color-validator.mjs:179 | `#ffffff` | portal-fluent-gray çifti #ffffff / accent | Vurgu zemini üstündeki beyaz yazı (portal/ui.css:5 .nav.active color:white) | Yok ("accent üstü yazı" tokenı yok) |
| theme-color-validator.mjs:183 | `#ffffff` | portal-fluent-gray çifti #ffffff / accent-secondary | Vurgu zemini üstündeki beyaz yazı (portal/ui.css:5 .nav.active color:white) | Yok ("accent üstü yazı" tokenı yok) |
| theme-color-validator.mjs:227 | `#ffffff` | portal-night çifti #ffffff / accent | Vurgu zemini üstündeki beyaz yazı (portal/ui.css:5 .nav.active color:white) | Yok ("accent üstü yazı" tokenı yok) |
| theme-color-validator.mjs:231 | `#ffffff` | portal-night çifti #ffffff / accent-secondary | Vurgu zemini üstündeki beyaz yazı (portal/ui.css:5 .nav.active color:white) | Yok ("accent üstü yazı" tokenı yok) |
| theme-color-validator.mjs:275 | `#ffffff` | portal-violet çifti #ffffff / accent | Vurgu zemini üstündeki beyaz yazı (portal/ui.css:5 .nav.active color:white) | Yok ("accent üstü yazı" tokenı yok) |
| theme-color-validator.mjs:279 | `#ffffff` | portal-violet çifti #ffffff / accent-secondary | Vurgu zemini üstündeki beyaz yazı (portal/ui.css:5 .nav.active color:white) | Yok ("accent üstü yazı" tokenı yok) |
| theme-color-validator.mjs:291 | `#ffffff` | people-table çifti table-header-color / #ffffff | Tablo zemini beyaz | Evet (değer eşleşmesi): v10/surface #fff |
| theme-color-validator.mjs:295 | `#f3f5f7` | people-table çifti table-header-color / #f3f5f7 | Sayfa zemini | Evet: people-management/page-bg ve v10/page-bg #f3f5f7 |
| theme-color-validator.mjs:359 | `#3c6da8 ; #8ab4ec` | K7_FOCUS (bu PR ile eklendi) | K-7 referans odak renkleri (varsayılan / seçilebilir) | Kısmen: #3c6da8 = v10/accent ve update-notice/notice-link; #8ab4ec = ui-kit/focus |
| theme-color-validator.mjs:362 | `#ffffff ; #f0f5fc` | FOCUS_RULES ui-kit zeminleri (bu PR ile eklendi) | ui-kit sayfa/üstüne gelme zemini; mevcut çiftlerle aynı literaller | Kısmen (yukarıdaki 72/76 ile aynı) |

Özet: 7 farklı literal (#364459, #ffffff, #f0f5fc, #f2f7ff, #f3f5f7 + K-7 için #3c6da8, #8ab4ec). #364459 ve #f2f7ff için factory tokenı yoktur; çiftler, gerçek CSS değeri değişirse sessizce eskir.

### 3B. portal/ ve aidexa_people/static altındaki token dışı durum / vurgu renkleri

Yöntem: `portal/*.{css,js,html}` ve `aidexa_people/static/*.{css,js,html}` içindeki tüm #hex değerleri tarandı (910 kullanım); durum/bildirim/rozet/etiket seçicileri ve uyarı-hata-başarı tonları süzüldü. Sınıflama (anlam) seçici adından otomatik yapıldı; kullanım yeri tam doğrulanmadı. Satır:sütun, küçültülmüş (minified) dosyalarda satır 1-2 olabilir. "Token": **Evet** = aynı hex bir factory tokenında var (değer eşleşmesi, anlam eşleşmesi değil); **Kısmen** = kodda CSS değişkeni var ama factory'de yok; **Yok**. `rgb()/hsl()` biçimi bulunmadı; JS içinde yalnız `live-home.js` rozet renkleri var.

| Kategori | Kullanım |
|---|---|
| başarı | 14 |
| bildirim | 30 |
| bilgi | 38 |
| dekoratif | 35 |
| hata | 17 |
| kategori paleti | 18 |
| rozet/sayaç | 13 |
| uyarı | 21 |

| Dosya:satır:sütun | Değer | Seçici · özellik | Kategori / anlam | Token |
|---|---|---|---|---|
| aidexa_people/static/development.css:1:1479 | `#315f97` | `#notice` · color | bildirim — Bildirim / toast yüzeyi | Yok |
| aidexa_people/static/feedback.css:1:536 | `#f3f5f7` | `#editor .notice` · background | bildirim — Bildirim / toast yüzeyi | Evet (değer eşleşmesi): v10/page-bg, people-management/page-bg |
| aidexa_people/static/feedback.css:1:566 | `#466c9d` | `#editor .notice` · border-left | bildirim — Bildirim / toast yüzeyi | Kısmen: kodda CSS değişkeni aidexa_people/static/live-home.html:2 --blue; factory'de yok |
| aidexa_people/static/feedback.css:1:747 | `#eaf0f7` | `.tag` · background | bilgi — Bilgi / nötr durum rozeti veya etiketi | Yok |
| aidexa_people/static/feedback.css:1:761 | `#315b8b` | `.tag` · color | bilgi — Bilgi / nötr durum rozeti veya etiketi | Yok |
| aidexa_people/static/live-home.html:2:1530 | `#687486` | `.demo` · color | uyarı — Uyarı / bekleyen / planlanan / güncellendi | Yok |
| aidexa_people/static/live-home.html:2:1575 | `#d9dfe6` | `.demo` · border | uyarı — Uyarı / bekleyen / planlanan / güncellendi | Yok |
| aidexa_people/static/live-home.html:2:3480 | `#96723d` | `.gold` · color | dekoratif — Canlı ana sayfa vurgu / kutlama / hizmet yılı rengi | Yok |
| aidexa_people/static/live-home.html:2:3499 | `#f2eadb` | `.gold` · background | dekoratif — Canlı ana sayfa vurgu / kutlama / hizmet yılı rengi | Yok |
| aidexa_people/static/live-home.html:2:3519 | `#9b5465` | `.rose` · color | dekoratif — Canlı ana sayfa vurgu / kutlama / hizmet yılı rengi | Yok |
| aidexa_people/static/live-home.html:2:3559 | `#536c84` | `.slate` · color | bilgi — Bilgi / nötr durum rozeti veya etiketi | Yok |
| aidexa_people/static/live-home.html:2:3578 | `#e8edf2` | `.slate` · background | bilgi — Bilgi / nötr durum rozeti veya etiketi | Yok |
| aidexa_people/static/live-home.html:2:4987 | `#a88a50` | `.weatherIcon` · color | dekoratif — Canlı ana sayfa vurgu / kutlama / hizmet yılı rengi | Yok |
| aidexa_people/static/live-home.html:2:6248 | `#eadaba` | `.medal` · background | dekoratif — Canlı ana sayfa vurgu / kutlama / hizmet yılı rengi | Yok |
| aidexa_people/static/live-home.html:2:6275 | `#be9a59` | `.medal` · border | dekoratif — Canlı ana sayfa vurgu / kutlama / hizmet yılı rengi | Yok |
| aidexa_people/static/live-home.html:2:6341 | `#8d6933` | `.medal` · color | dekoratif — Canlı ana sayfa vurgu / kutlama / hizmet yılı rengi | Yok |
| aidexa_people/static/live-home.html:2:6677 | `#ad854c` | `.progress i` · background | dekoratif — Canlı ana sayfa vurgu / kutlama / hizmet yılı rengi | Yok |
| aidexa_people/static/live-home.html:2:7885 | `#9b5465` | `.rowitem .number` · color | dekoratif — Canlı ana sayfa vurgu / kutlama / hizmet yılı rengi | Yok |
| aidexa_people/static/live-home.html:2:8089 | `#9b5465` | `.rowicon` · color | dekoratif — Canlı ana sayfa vurgu / kutlama / hizmet yılı rengi | Yok |
| aidexa_people/static/live-home.html:2:8694 | `#e4cbd5` | `.celebration` · border | dekoratif — Canlı ana sayfa vurgu / kutlama / hizmet yılı rengi | Yok |
| aidexa_people/static/live-home.html:2:8759 | `#783f51` | `.celebration` · color | dekoratif — Canlı ana sayfa vurgu / kutlama / hizmet yılı rengi | Yok |
| aidexa_people/static/live-home.html:2:12012 | `#9b5465` | `.danger` · color | hata — Hata / tehlike / acil | Yok |
| aidexa_people/static/live-home.html:2:12429 | `#34475d` | `#toast` · background | bildirim — Bildirim / toast yüzeyi | Evet (değer eşleşmesi): ui-kit/text, people-management/text, update-notice/notice-button-text |
| aidexa_people/static/live-home.html:6:957 | `#b4844d` | `.navDot` · background | rozet/sayaç — Bildirim sayacı / yeni rozeti | Yok |
| aidexa_people/static/live-home.html:6:1201 | `#b4844d` | `.navCount` · background | rozet/sayaç — Bildirim sayacı / yeni rozeti | Yok |
| aidexa_people/static/live-home.html:6:2163 | `#e8c784` | `.tenure .cardTitle h3` · color | dekoratif — Canlı ana sayfa vurgu / kutlama / hizmet yılı rengi | Yok |
| aidexa_people/static/live-home.html:6:2500 | `#e8c784` | `.tenure .tile` · color | dekoratif — Canlı ana sayfa vurgu / kutlama / hizmet yılı rengi | Yok |
| aidexa_people/static/live-home.html:6:2698 | `#dfe4e8` | `.badgeChoice` · border | rozet/sayaç — Hizmet rozeti seçimi kartı (kazanılmış=altın) | Yok |
| aidexa_people/static/live-home.html:6:2833 | `#faf7f0` | `.badgeChoice.earned` · background | rozet/sayaç — Hizmet rozeti seçimi kartı (kazanılmış=altın) | Yok |
| aidexa_people/static/live-home.html:6:2854 | `#e4d6b8` | `.badgeChoice.earned` · border-color | rozet/sayaç — Hizmet rozeti seçimi kartı (kazanılmış=altın) | Yok |
| aidexa_people/static/live-home.html:6:2982 | `#697687` | `.badgeChoice small,.badgeChoice span` · color | rozet/sayaç — Hizmet rozeti seçimi kartı (kazanılmış=altın) | Yok |
| aidexa_people/static/live-home.html:6:3390 | `#a95d72` | `.wedding .familyDays` · color | dekoratif — Canlı ana sayfa vurgu / kutlama / hizmet yılı rengi | Yok |
| aidexa_people/static/live-home.html:6:3487 | `#9b5465` | `.familyLine .rowicon` · color | dekoratif — Canlı ana sayfa vurgu / kutlama / hizmet yılı rengi | Kısmen: kodda CSS değişkeni aidexa_people/static/live-home.html:2 --rose; factory'de yok |
| aidexa_people/static/live-home.html:6:4165 | `#e9eff6` | `.requestStatus` · background | bilgi — Bilgi / nötr durum rozeti veya etiketi | Yok |
| aidexa_people/static/live-home.html:6:4282 | `#466c9d` | `.requestRow.unread` · border-left | bilgi — Bilgi / nötr durum rozeti veya etiketi | Kısmen: kodda CSS değişkeni aidexa_people/static/live-home.html:2 --blue; factory'de yok |
| aidexa_people/static/live-home.html:6:4630 | `#f4ead6` | `.specialIcon` · background | dekoratif — Canlı ana sayfa vurgu / kutlama / hizmet yılı rengi | Yok |
| aidexa_people/static/live-home.html:6:4644 | `#ad854c` | `.specialIcon` · color | dekoratif — Canlı ana sayfa vurgu / kutlama / hizmet yılı rengi | Kısmen: kodda CSS değişkeni aidexa_people/static/live-home.html:2 --gold; factory'de yok |
| aidexa_people/static/live-home.html:6:4818 | `#ad854c` | `.specialDialog .eyebrow` · color | dekoratif — Canlı ana sayfa vurgu / kutlama / hizmet yılı rengi | Kısmen: kodda CSS değişkeni aidexa_people/static/live-home.html:2 --gold; factory'de yok |
| aidexa_people/static/live-home.html:6:4953 | `#f1f3f6` | `.specialMessage` · background | bilgi — Bilgi / nötr durum rozeti veya etiketi | Yok |
| aidexa_people/static/live-home.html:6:5112 | `#e4d2b0` | `.celebration` · border | dekoratif — Canlı ana sayfa vurgu / kutlama / hizmet yılı rengi | Yok |
| aidexa_people/static/live-home.html:6:5126 | `#74592d` | `.celebration` · color | dekoratif — Canlı ana sayfa vurgu / kutlama / hizmet yılı rengi | Yok |
| aidexa_people/static/live-home.html:12:3130 | `#9b5465` | `.familyLine .rowicon` · color | dekoratif — Canlı ana sayfa vurgu / kutlama / hizmet yılı rengi | Kısmen: kodda CSS değişkeni aidexa_people/static/live-home.html:2 --rose; factory'de yok |
| aidexa_people/static/live-home.html:12:3178 | `#f8e3e8` | `.familyLine.wedding .rowicon` · background | dekoratif — Canlı ana sayfa vurgu / kutlama / hizmet yılı rengi | Yok |
| aidexa_people/static/live-home.html:12:3207 | `#9b5465` | `.navCount` · background | rozet/sayaç — Bildirim sayacı / yeni rozeti | Kısmen: kodda CSS değişkeni aidexa_people/static/live-home.html:2 --rose; factory'de yok |
| aidexa_people/static/live-home.html:14:1533 | `#e8edf3` | `.aidCategory,.aidState` · background | bilgi — Bilgi / nötr durum rozeti veya etiketi | Yok |
| aidexa_people/static/live-home.html:14:1547 | `#536a85` | `.aidCategory,.aidState` · color | bilgi — Bilgi / nötr durum rozeti veya etiketi | Yok |
| aidexa_people/static/live-home.html:14:1600 | `#f4e8dc` | `.aidState.stale` · background | uyarı — Uyarı / bekleyen / planlanan / güncellendi | Yok |
| aidexa_people/static/live-home.html:14:1614 | `#865a32` | `.aidState.stale` · color | uyarı — Uyarı / bekleyen / planlanan / güncellendi | Yok |
| aidexa_people/static/live-home.html:16:861 | `#ad854c` | `.dailyCard` · border-left | dekoratif — Canlı ana sayfa vurgu / kutlama / hizmet yılı rengi | Kısmen: kodda CSS değişkeni aidexa_people/static/live-home.html:2 --gold; factory'de yok |
| aidexa_people/static/live-home.html:16:1111 | `#80613d` | `.dailyKind` · color | dekoratif — Canlı ana sayfa vurgu / kutlama / hizmet yılı rengi | Yok |
| aidexa_people/static/live-home.html:54:505 | `#64748b` | `.livePending` · color | bilgi — Bilgi / nötr durum rozeti veya etiketi | Yok |
| aidexa_people/static/live-home.js:7:23 | `#8d98a5` | `const medalColors=` · - | dekoratif — Hizmet yılı rozet şeridi rengi (medalColors) | Yok |
| aidexa_people/static/live-home.js:7:35 | `#b77f55` | `const medalColors=` · - | dekoratif — Hizmet yılı rozet şeridi rengi (medalColors) | Yok |
| aidexa_people/static/live-home.js:7:47 | `#8d9ba9` | `const medalColors=` · - | dekoratif — Hizmet yılı rozet şeridi rengi (medalColors) | Yok |
| aidexa_people/static/live-home.js:7:59 | `#b99a50` | `const medalColors=` · - | dekoratif — Hizmet yılı rozet şeridi rengi (medalColors) | Yok |
| aidexa_people/static/live-home.js:7:72 | `#268c96` | `const medalColors=` · - | dekoratif — Hizmet yılı rozet şeridi rengi (medalColors) | Yok |
| aidexa_people/static/live-home.js:7:85 | `#4678b1` | `const medalColors=` · - | dekoratif — Hizmet yılı rozet şeridi rengi (medalColors) | Yok |
| aidexa_people/static/live-home.js:7:98 | `#9274b0` | `const medalColors=` · - | dekoratif — Hizmet yılı rozet şeridi rengi (medalColors) | Yok |
| aidexa_people/static/live-home.js:8:321 | `#f7f7f7` | `` · - | dekoratif — Hizmet yılı rozet şeridi rengi (medalColors) | Yok |
| aidexa_people/static/live-home.js:28:450 | `#466c9d` | `` · - | dekoratif — Hizmet yılı rozet şeridi rengi (medalColors) | Kısmen: kodda CSS değişkeni aidexa_people/static/live-home.html:2 --blue; factory'de yok |
| aidexa_people/static/live-home.js:28:533 | `#e1e6ec` | `` · - | dekoratif — Hizmet yılı rozet şeridi rengi (medalColors) | Yok |
| aidexa_people/static/management.css:1:1962 | `#36577c` | `#notice` · color | bildirim — Bildirim / toast yüzeyi | Yok |
| aidexa_people/static/management.css:1:1990 | `#9b4355` | `#notice.error` · color | hata — Hata / tehlike / acil | Kısmen: kodda CSS değişkeni aidexa_people/static/ui-kit.css:6 --ui-danger; factory'de yok |
| aidexa_people/static/management.css:4:92 | `#9b4355` | `.error` · color | hata — Hata / tehlike / acil | Kısmen: kodda CSS değişkeni aidexa_people/static/ui-kit.css:6 --ui-danger; factory'de yok |
| aidexa_people/static/management.css:37:111 | `#ffffff` | `.org-chip` · background | bilgi — Bilgi / nötr durum rozeti veya etiketi | Evet (değer eşleşmesi): v10/surface, v10/sidebar-bg, portal-blue/card-bg |
| aidexa_people/static/management.css:37:133 | `#dfe5ec` | `.org-chip` · border | bilgi — Bilgi / nötr durum rozeti veya etiketi | Evet (değer eşleşmesi): v10/border |
| aidexa_people/static/management.css:37:147 | `#34475d` | `.org-chip` · color | bilgi — Bilgi / nötr durum rozeti veya etiketi | Evet (değer eşleşmesi): ui-kit/text, people-management/text, update-notice/notice-button-text |
| aidexa_people/static/management.css:38:29 | `#243348` | `.org-chip.org-hd` · background | bilgi — Bilgi / nötr durum rozeti veya etiketi | Evet (değer eşleşmesi): v10/text, update-notice/notice-text, update-notice/notice-title |
| aidexa_people/static/management.css:38:50 | `#243348` | `.org-chip.org-hd` · border-color | bilgi — Bilgi / nötr durum rozeti veya etiketi | Evet (değer eşleşmesi): v10/text, update-notice/notice-text, update-notice/notice-title |
| aidexa_people/static/management.css:38:64 | `#ffffff` | `.org-chip.org-hd` · color | bilgi — Bilgi / nötr durum rozeti veya etiketi | Evet (değer eşleşmesi): v10/surface, v10/sidebar-bg, portal-blue/card-bg |
| aidexa_people/static/management.css:48:20 | `#e6e8fb` | `.org-p0` · background | kategori paleti — Organizasyon kartı birim paleti (P0-P5); durum rengi değil | Yok |
| aidexa_people/static/management.css:48:41 | `#b9bdf0` | `.org-p0` · border-color | kategori paleti — Organizasyon kartı birim paleti (P0-P5); durum rengi değil | Yok |
| aidexa_people/static/management.css:48:77 | `#f4f5fe` | `.org-card.org-p0` · background | kategori paleti — Organizasyon kartı birim paleti (P0-P5); durum rengi değil | Yok |
| aidexa_people/static/management.css:49:20 | `#fde4ea` | `.org-p1` · background | kategori paleti — Organizasyon kartı birim paleti (P0-P5); durum rengi değil | Yok |
| aidexa_people/static/management.css:49:41 | `#f2b5c5` | `.org-p1` · border-color | kategori paleti — Organizasyon kartı birim paleti (P0-P5); durum rengi değil | Yok |
| aidexa_people/static/management.css:49:77 | `#fff5f8` | `.org-card.org-p1` · background | kategori paleti — Organizasyon kartı birim paleti (P0-P5); durum rengi değil | Yok |
| aidexa_people/static/management.css:50:20 | `#ddf5ef` | `.org-p2` · background | kategori paleti — Organizasyon kartı birim paleti (P0-P5); durum rengi değil | Yok |
| aidexa_people/static/management.css:50:41 | `#9fdcca` | `.org-p2` · border-color | kategori paleti — Organizasyon kartı birim paleti (P0-P5); durum rengi değil | Yok |
| aidexa_people/static/management.css:50:77 | `#f2fbf8` | `.org-card.org-p2` · background | kategori paleti — Organizasyon kartı birim paleti (P0-P5); durum rengi değil | Yok |
| aidexa_people/static/management.css:51:20 | `#e3f0fb` | `.org-p3` · background | kategori paleti — Organizasyon kartı birim paleti (P0-P5); durum rengi değil | Yok |
| aidexa_people/static/management.css:51:41 | `#a9cdee` | `.org-p3` · border-color | kategori paleti — Organizasyon kartı birim paleti (P0-P5); durum rengi değil | Yok |
| aidexa_people/static/management.css:51:77 | `#f3f8fd` | `.org-card.org-p3` · background | kategori paleti — Organizasyon kartı birim paleti (P0-P5); durum rengi değil | Yok |
| aidexa_people/static/management.css:52:20 | `#fcefd8` | `.org-p4` · background | kategori paleti — Organizasyon kartı birim paleti (P0-P5); durum rengi değil | Yok |
| aidexa_people/static/management.css:52:41 | `#efcf95` | `.org-p4` · border-color | kategori paleti — Organizasyon kartı birim paleti (P0-P5); durum rengi değil | Yok |
| aidexa_people/static/management.css:52:77 | `#fffaf0` | `.org-card.org-p4` · background | kategori paleti — Organizasyon kartı birim paleti (P0-P5); durum rengi değil | Yok |
| aidexa_people/static/management.css:53:20 | `#e4f3dd` | `.org-p5` · background | kategori paleti — Organizasyon kartı birim paleti (P0-P5); durum rengi değil | Yok |
| aidexa_people/static/management.css:53:41 | `#a9d39a` | `.org-p5` · border-color | kategori paleti — Organizasyon kartı birim paleti (P0-P5); durum rengi değil | Yok |
| aidexa_people/static/management.css:53:77 | `#f5fbf2` | `.org-card.org-p5` · background | kategori paleti — Organizasyon kartı birim paleti (P0-P5); durum rengi değil | Yok |
| aidexa_people/static/releases.css:6:129 | `#9b5465` | `.badge-new` · background | rozet/sayaç — Bildirim sayacı / yeni rozeti | Kısmen: kodda CSS değişkeni aidexa_people/static/live-home.html:2 --rose; factory'de yok |
| aidexa_people/static/releases.css:6:143 | `#ffffff` | `.badge-new` · color | rozet/sayaç — Bildirim sayacı / yeni rozeti | Evet (değer eşleşmesi): v10/surface, v10/sidebar-bg, portal-blue/card-bg |
| aidexa_people/static/releases.css:8:135 | `#f3ecdd` | `.kind.guncellendi` · background | uyarı — Uyarı / bekleyen / planlanan / güncellendi | Yok |
| aidexa_people/static/releases.css:8:149 | `#8a5d13` | `.kind.guncellendi` · color | uyarı — Uyarı / bekleyen / planlanan / güncellendi | Yok |
| aidexa_people/static/releases.css:8:185 | `#e6f2ea` | `.kind.duzeltildi` · background | başarı — Başarı / tamamlandı / yayında | Yok |
| aidexa_people/static/releases.css:8:199 | `#2c6a43` | `.kind.duzeltildi` · color | başarı — Başarı / tamamlandı / yayında | Yok |
| aidexa_people/static/releases.css:10:129 | `#e6f2ea` | `.state[data-s=published]` · background | başarı — Başarı / tamamlandı / yayında | Yok |
| aidexa_people/static/releases.css:10:143 | `#2c6a43` | `.state[data-s=published]` · color | başarı — Başarı / tamamlandı / yayında | Yok |
| aidexa_people/static/releases.css:10:187 | `#f3ecdd` | `.state[data-s=scheduled]` · background | uyarı — Uyarı / bekleyen / planlanan / güncellendi | Yok |
| aidexa_people/static/releases.css:10:201 | `#8a5d13` | `.state[data-s=scheduled]` · color | uyarı — Uyarı / bekleyen / planlanan / güncellendi | Yok |
| aidexa_people/static/releases.css:14:104 | `#7d3446` | `#notice` · color | bildirim — Bildirim / toast yüzeyi | Yok |
| aidexa_people/static/self-leave.css:1:1291 | `#52647b` | `#notice` · color | bildirim — Bildirim / toast yüzeyi | Yok |
| aidexa_people/static/self-leave.css:1:1319 | `#a22c42` | `#notice.error` · color | hata — Hata / tehlike / acil | Yok |
| aidexa_people/static/support.css:1:423 | `#e9eff7` | `.support-tag` · background | bilgi — Bilgi / nötr durum rozeti veya etiketi | Yok |
| aidexa_people/static/support.css:1:437 | `#315b8b` | `.support-tag` · color | bilgi — Bilgi / nötr durum rozeti veya etiketi | Yok |
| aidexa_people/static/support.css:1:499 | `#972f35` | `.support-tag[data-state=urgent]` · color | hata — Hata / tehlike / acil | Yok |
| aidexa_people/static/support.css:1:518 | `#fbe9e9` | `.support-tag[data-state=urgent]` · background | hata — Hata / tehlike / acil | Yok |
| aidexa_people/static/support.css:1:598 | `#24623c` | `.support-tag[data-state=resolved],.support-tag[data-state=closed]` · color | başarı — Başarı / tamamlandı / yayında | Yok |
| aidexa_people/static/support.css:1:617 | `#e5f3e9` | `.support-tag[data-state=resolved],.support-tag[data-state=closed]` · background | başarı — Başarı / tamamlandı / yayında | Yok |
| aidexa_people/static/support.css:1:664 | `#8a5918` | `.support-tag[data-state=waiting]` · color | uyarı — Uyarı / bekleyen / planlanan / güncellendi | Yok |
| aidexa_people/static/support.css:1:683 | `#fff2d9` | `.support-tag[data-state=waiting]` · background | uyarı — Uyarı / bekleyen / planlanan / güncellendi | Yok |
| aidexa_people/static/training.css:3:107 | `#9b4355` | `button.danger` · color | hata — Hata / tehlike / acil | Kısmen: kodda CSS değişkeni aidexa_people/static/ui-kit.css:6 --ui-danger; factory'de yok |
| aidexa_people/static/training.css:3:128 | `#e3b9c2` | `button.danger` · border-color | hata — Hata / tehlike / acil | Kısmen: kodda CSS değişkeni aidexa_people/static/ui-kit.css:6 --ui-danger-line; factory'de yok |
| aidexa_people/static/training.css:14:67 | `#36577c` | `#notice` · color | bildirim — Bildirim / toast yüzeyi | Yok |
| aidexa_people/static/training.css:14:102 | `#9b4355` | `#notice.error,.error` · color | hata — Hata / tehlike / acil | Kısmen: kodda CSS değişkeni aidexa_people/static/ui-kit.css:6 --ui-danger; factory'de yok |
| aidexa_people/static/training.css:14:120 | `#2d6a4f` | `.ok` · color | başarı — Başarı / tamamlandı / yayında | Yok |
| aidexa_people/static/ui-kit.css:48:142 | `#4a5d73` | `.fh-pop .fh-req` · color | bilgi — İsteğe bağlı alan etiketi (nötr) | Kısmen: kodda CSS değişkeni aidexa_people/static/ui-kit.css:5 --ui-subtle-text; factory'de yok |
| aidexa_people/static/ui-kit.css:48:161 | `#f3f5f7` | `.fh-pop .fh-req` · background | bilgi — İsteğe bağlı alan etiketi (nötr) | Evet (değer eşleşmesi): v10/page-bg, people-management/page-bg |
| aidexa_people/static/ui-kit.css:49:43 | `#8a3347` | `.fh-pop .fh-req[data-required=true]` · color | hata — Zorunlu alan etiketi | Kısmen: kodda CSS değişkeni aidexa_people/static/ui-kit.css:6 --ui-danger-text; factory'de yok |
| aidexa_people/static/ui-kit.css:49:64 | `#e3b9c2` | `.fh-pop .fh-req[data-required=true]` · border-color | hata — Zorunlu alan etiketi | Kısmen: kodda CSS değişkeni aidexa_people/static/ui-kit.css:6 --ui-danger-line; factory'de yok |
| aidexa_people/static/ui-kit.css:49:83 | `#fbf1f3` | `.fh-pop .fh-req[data-required=true]` · background | hata — Zorunlu alan etiketi | Kısmen: kodda CSS değişkeni aidexa_people/static/ui-kit.css:6 --ui-danger-bg; factory'de yok |
| aidexa_people/static/ui-kit.css:59:43 | `#9b4355` | `button.ss-trigger.ss-invalid` · border-color | hata — Hata / tehlike / acil | Kısmen: kodda CSS değişkeni aidexa_people/static/ui-kit.css:6 --ui-danger; factory'de yok |
| aidexa_people/static/ui-kit.css:66:68 | `#e7eff9` | `.ss-chip` · background | bilgi — Bilgi / nötr durum rozeti veya etiketi | Evet (değer eşleşmesi): v10/accent-subtle |
| aidexa_people/static/ui-kit.css:66:93 | `#b9cde6` | `.ss-chip` · border | bilgi — Bilgi / nötr durum rozeti veya etiketi | Yok |
| aidexa_people/static/ui-kit.css:66:182 | `#25384d` | `.ss-chip` · color | bilgi — Bilgi / nötr durum rozeti veya etiketi | Yok |
| aidexa_people/static/ui-kit.css:67:129 | `#4a5d73` | `button.ss-chip-x` · color | bilgi — Bilgi / nötr durum rozeti veya etiketi | Kısmen: kodda CSS değişkeni aidexa_people/static/ui-kit.css:5 --ui-subtle-text; factory'de yok |
| aidexa_people/static/ui-kit.css:68:35 | `#c9dbf1` | `button.ss-chip-x:hover` · background | bilgi — Bilgi / nötr durum rozeti veya etiketi | Yok |
| aidexa_people/static/ui-kit.css:68:49 | `#25384d` | `button.ss-chip-x:hover` · color | bilgi — Bilgi / nötr durum rozeti veya etiketi | Yok |
| aidexa_people/static/ui-kit.css:80:21 | `#fff0b3` | `.ss-mark` · background | bilgi — Bilgi / nötr durum rozeti veya etiketi | Yok |
| aidexa_people/static/ui-kit.css:81:33 | `#66778a` | `.ss-status` · color | bilgi — Bilgi / nötr durum rozeti veya etiketi | Kısmen: kodda CSS değişkeni aidexa_people/static/ui-kit.css:5 --ui-muted; factory'de yok |
| aidexa_people/static/ui-kit.css:85:28 | `#9b4355` | `.ss-addpanel .ss-err` · color | hata — Hata / tehlike / acil | Kısmen: kodda CSS değişkeni aidexa_people/static/ui-kit.css:6 --ui-danger; factory'de yok |
| aidexa_people/static/update-notice.css:2:129 | `#eef1f5` | `.un-box` · background | bildirim — Bildirim / toast yüzeyi | Evet (değer eşleşmesi): update-notice/notice-bg |
| aidexa_people/static/update-notice.css:2:143 | `#243348` | `.un-box` · color | bildirim — Bildirim / toast yüzeyi | Evet (değer eşleşmesi): v10/text, update-notice/notice-text, update-notice/notice-title |
| aidexa_people/static/update-notice.css:2:168 | `#cbd4de` | `.un-box` · border | bildirim — Bildirim / toast yüzeyi | Evet (değer eşleşmesi): ui-kit/border, update-notice/notice-border, update-notice/notice-button-border |
| aidexa_people/static/update-notice.css:3:71 | `#243348` | `.un-box .un-title` · color | bildirim — Bildirim / toast yüzeyi | Evet (değer eşleşmesi): v10/text, update-notice/notice-text, update-notice/notice-title |
| aidexa_people/static/update-notice.css:4:38 | `#5b6b7f` | `.un-box .un-sub` · color | bildirim — Bildirim / toast yüzeyi | Evet (değer eşleşmesi): update-notice/notice-muted, update-notice/notice-more |
| aidexa_people/static/update-notice.css:7:95 | `#e7eff9` | `.un-box .un-kind` · background | bildirim — Bildirim / toast yüzeyi | Evet (değer eşleşmesi): v10/accent-subtle |
| aidexa_people/static/update-notice.css:7:109 | `#285b95` | `.un-box .un-kind` · color | bildirim — Bildirim / toast yüzeyi | Evet (değer eşleşmesi): v10/menu-active-text |
| aidexa_people/static/update-notice.css:8:36 | `#f3ecdd` | `.un-box .un-guncellendi` · background | uyarı — Uyarı / bekleyen / planlanan / güncellendi | Yok |
| aidexa_people/static/update-notice.css:8:50 | `#8a5d13` | `.un-box .un-guncellendi` · color | uyarı — Uyarı / bekleyen / planlanan / güncellendi | Yok |
| aidexa_people/static/update-notice.css:9:35 | `#e6f2ea` | `.un-box .un-duzeltildi` · background | başarı — Başarı / tamamlandı / yayında | Yok |
| aidexa_people/static/update-notice.css:9:49 | `#2c6a43` | `.un-box .un-duzeltildi` · color | başarı — Başarı / tamamlandı / yayında | Yok |
| aidexa_people/static/update-notice.css:10:39 | `#5b6b7f` | `.un-box .un-more` · color | bildirim — Bildirim / toast yüzeyi | Evet (değer eşleşmesi): update-notice/notice-muted, update-notice/notice-more |
| aidexa_people/static/update-notice.css:11:59 | `#fbf1f3` | `.un-box .un-warn` · background | hata — Hata / tehlike / acil | Kısmen: kodda CSS değişkeni aidexa_people/static/ui-kit.css:6 --ui-danger-bg; factory'de yok |
| aidexa_people/static/update-notice.css:11:84 | `#e6c4cc` | `.un-box .un-warn` · border | hata — Hata / tehlike / acil | Yok |
| aidexa_people/static/update-notice.css:11:116 | `#7d3446` | `.un-box .un-warn` · color | hata — Hata / tehlike / acil | Yok |
| aidexa_people/static/update-notice.css:13:63 | `#3c6da8` | `.un-box .un-link` · color | bildirim — Bildirim / toast yüzeyi | Evet (değer eşleşmesi): v10/accent, update-notice/notice-link |
| aidexa_people/static/update-notice.css:14:80 | `#3c6da8` | `.un-box .un-link:focus-visible,.un-box .un-btn:focus-visible` · outline | bildirim — Bildirim / toast yüzeyi | Evet (değer eşleşmesi): v10/accent, update-notice/notice-link |
| aidexa_people/static/update-notice.css:16:34 | `#cbd4de` | `.un-box .un-btn` · border | bildirim — Bildirim / toast yüzeyi | Evet (değer eşleşmesi): ui-kit/border, update-notice/notice-border, update-notice/notice-button-border |
| aidexa_people/static/update-notice.css:16:132 | `#ffffff` | `.un-box .un-btn` · background | bildirim — Bildirim / toast yüzeyi | Evet (değer eşleşmesi): v10/surface, v10/sidebar-bg, portal-blue/card-bg |
| aidexa_people/static/update-notice.css:16:143 | `#34475d` | `.un-box .un-btn` · color | bildirim — Bildirim / toast yüzeyi | Evet (değer eşleşmesi): ui-kit/text, people-management/text, update-notice/notice-button-text |
| aidexa_people/static/update-notice.css:17:49 | `#f0f5fc` | `.un-box .un-btn:hover:not(:disabled)` · background | bildirim — Bildirim / toast yüzeyi | Kısmen: kodda CSS değişkeni aidexa_people/static/ui-kit.css:5 --ui-surface-hover; factory'de yok |
| aidexa_people/static/update-notice.css:17:70 | `#7a9ac2` | `.un-box .un-btn:hover:not(:disabled)` · border-color | bildirim — Bildirim / toast yüzeyi | Kısmen: kodda CSS değişkeni aidexa_people/static/ui-kit.css:5 --ui-line-strong; factory'de yok |
| aidexa_people/static/update-notice.css:18:32 | `#243348` | `.un-box .un-primary` · background | bildirim — Bildirim / toast yüzeyi | Evet (değer eşleşmesi): v10/text, update-notice/notice-text, update-notice/notice-title |
| aidexa_people/static/update-notice.css:18:53 | `#243348` | `.un-box .un-primary` · border-color | bildirim — Bildirim / toast yüzeyi | Evet (değer eşleşmesi): v10/text, update-notice/notice-text, update-notice/notice-title |
| aidexa_people/static/update-notice.css:18:67 | `#ffffff` | `.un-box .un-primary` · color | bildirim — Bildirim / toast yüzeyi | Evet (değer eşleşmesi): v10/surface, v10/sidebar-bg, portal-blue/card-bg |
| aidexa_people/static/update-notice.css:19:53 | `#1b2635` | `.un-box .un-primary:hover:not(:disabled)` · background | bildirim — Bildirim / toast yüzeyi | Evet (değer eşleşmesi): update-notice/notice-primary-hover-bg, update-notice/notice-primary-hover-border |
| aidexa_people/static/update-notice.css:19:74 | `#1b2635` | `.un-box .un-primary:hover:not(:disabled)` · border-color | bildirim — Bildirim / toast yüzeyi | Evet (değer eşleşmesi): update-notice/notice-primary-hover-bg, update-notice/notice-primary-hover-border |
| portal/admin.css:1:2072 | `#ffffff` | `.adm-message` · background | bildirim — Bildirim / toast yüzeyi | Evet (değer eşleşmesi): v10/surface, v10/sidebar-bg, portal-blue/card-bg |
| portal/admin.css:2:425 | `#b26a00` | `.adm-warn` · border-left | uyarı — Uyarı / bekleyen / planlanan / güncellendi | Yok |
| portal/portal.css:136:9 | `#806324` | `.status` · color | bilgi — Bilgi / nötr durum rozeti veya etiketi | Yok |
| portal/portal.css:137:14 | `#fff5dd` | `.status` · background | bilgi — Bilgi / nötr durum rozeti veya etiketi | Yok |
| portal/ui.css:121:39 | `#64748b` | `.locked-app .status` · color | bilgi — Bilgi / nötr durum rozeti veya etiketi | Yok |
| portal/v10.css:1:4258 | `#845c20` | `.demo` · color | uyarı — Uyarı / bekleyen / planlanan / güncellendi | Yok |
| portal/v10.css:1:4277 | `#fff5e1` | `.demo` · background | uyarı — Uyarı / bekleyen / planlanan / güncellendi | Yok |
| portal/v10.css:1:4302 | `#f1dfbd` | `.demo` · border | uyarı — Uyarı / bekleyen / planlanan / güncellendi | Yok |
| portal/v10.css:1:5987 | `#f9edd9` | `.count` · background | rozet/sayaç — Sayaç rozeti (amber) | Yok |
| portal/v10.css:1:6001 | `#93621f` | `.count` · color | rozet/sayaç — Sayaç rozeti (amber) | Yok |
| portal/v10.css:1:7984 | `#e4eefb` | `.status` · background | bilgi — Bilgi / nötr durum rozeti veya etiketi | Yok |
| portal/v10.css:1:7998 | `#2b5f9d` | `.status` · color | bilgi — Bilgi / nötr durum rozeti veya etiketi | Yok |
| portal/v10.css:1:8061 | `#e7f2eb` | `.status.done` · background | başarı — Başarı / tamamlandı / yayında | Yok |
| portal/v10.css:1:8075 | `#326b4c` | `.status.done` · color | başarı — Başarı / tamamlandı / yayında | Yok |
| portal/v10.css:1:8110 | `#fff0da` | `.status.pending` · background | uyarı — Uyarı / bekleyen / planlanan / güncellendi | Yok |
| portal/v10.css:1:8124 | `#915d19` | `.status.pending` · color | uyarı — Uyarı / bekleyen / planlanan / güncellendi | Yok |
| portal/v10.css:1:8158 | `#eceef1` | `.status.closed` · background | bilgi — Bilgi / nötr durum rozeti veya etiketi | Yok |
| portal/v10.css:1:8172 | `#667082` | `.status.closed` · color | bilgi — Bilgi / nötr durum rozeti veya etiketi | Yok |
| portal/v10.css:1:9083 | `#34475d` | `#notice` · background | bildirim — Bildirim / toast yüzeyi | Evet (değer eşleşmesi): ui-kit/text, people-management/text, update-notice/notice-button-text |
| portal/v10.css:12:60 | `#845c20` | `.statuspill` · color | uyarı — Uyarı / bekleyen / planlanan / güncellendi | Yok |
| portal/v10.css:12:79 | `#fff5e1` | `.statuspill` · background | uyarı — Uyarı / bekleyen / planlanan / güncellendi | Yok |
| portal/v10.css:12:104 | `#f1dfbd` | `.statuspill` · border | uyarı — Uyarı / bekleyen / planlanan / güncellendi | Yok |
| portal/v10.css:12:225 | `#2b5f9d` | `.statuspill[data-state=in_development]` · color | bilgi — Bilgi / nötr durum rozeti veya etiketi | Yok |
| portal/v10.css:12:244 | `#e4eefb` | `.statuspill[data-state=in_development]` · background | bilgi — Bilgi / nötr durum rozeti veya etiketi | Yok |
| portal/v10.css:12:265 | `#c8dbf1` | `.statuspill[data-state=in_development]` · border-color | bilgi — Bilgi / nötr durum rozeti veya etiketi | Yok |
| portal/v10.css:12:316 | `#326b4c` | `.statuspill[data-state=review_ready]` · color | başarı — Başarı / tamamlandı / yayında | Yok |
| portal/v10.css:12:335 | `#e7f2eb` | `.statuspill[data-state=review_ready]` · background | başarı — Başarı / tamamlandı / yayında | Yok |
| portal/v10.css:12:356 | `#c6e0d2` | `.statuspill[data-state=review_ready]` · border-color | başarı — Başarı / tamamlandı / yayında | Yok |
| portal/v10.css:12:801 | `#9b5465` | `.bellcount` · background | rozet/sayaç — Bildirim sayacı / yeni rozeti | Kısmen: kodda CSS değişkeni aidexa_people/static/live-home.html:2 --rose; factory'de yok |
| portal/v10.css:12:815 | `#ffffff` | `.bellcount` · color | rozet/sayaç — Bildirim sayacı / yeni rozeti | Evet (değer eşleşmesi): v10/surface, v10/sidebar-bg, portal-blue/card-bg |

## 4. Odak denetimi (K-7) — `theme-color-validator.mjs`

Eklenen API (mevcut imza ve çıktı şekli bozulmadı; 4. parametre isteğe bağlı):

- `validateCandidate(factory, scope, overrides, options)`; `options.focus === "report"` sonuca `focusChecks` ekler (engellemez); `"enforce"` ek olarak başarısız kontrolleri `LOW_FOCUS_CONTRAST` hatası yapar (`ok:false`). Seçenek verilmezse sonuç, önceki sürümle birebir aynıdır. Python sunucu paritesi bu yüzden korunur (`tests/test_theme_validator_parity_browser.py` 116/116, `tests/test_theme_validation_unit.py` 19 test geçti).
- Eşikler: odak göstergesi (non-text) >= 3:1 (`FOCUS_NON_TEXT_MINIMUM`); odak rengi metin olarak kullanılan zeminler (`FOCUS_RULES[scope].textOn`) 4,5:1. Metin kullanımı şu an bulunamadı, liste boş; mekanizma testlidir (`focusContrastChecks(..., asText=true)`).
- `FOCUS_RULES`: ui-kit zeminleri `#ffffff`, `#f0f5fc`; portal-* zeminleri `page-bg`, `surface` (adayın kendi zemin renkleri kullanılır). `K7_FOCUS` = `{default:#3c6da8, selectable:#8ab4ec}` referans sabitleri.
- Yayın yetkisi değişmedi: `eligibleForPublish` her durumda `false`. Python tarafı `enforce` kuralını henüz uygulamıyor (karar bekler).

Fabrika odak değerleri (bugünkü durum):

| Bağlam | Odak | Zemin | Oran | Eşik | Sonuç |
|---|---|---|---|---|---|
| ui-kit | `#8ab4ec` | `#ffffff` | 2.1384:1 | 3:1 | GEÇMEZ |
| ui-kit | `#8ab4ec` | `#f0f5fc` | 1.9522:1 | 3:1 | GEÇMEZ |
| portal-blue | `#087bff` | `#dcebf9` | 3.2708:1 | 3:1 | GEÇER |
| portal-blue | `#087bff` | `#f2f8ff` | 3.7156:1 | 3:1 | GEÇER |
| portal-fluent-gray | `#087bff` | `#e0e6ec` | 3.1583:1 | 3:1 | GEÇER |
| portal-fluent-gray | `#087bff` | `#f7f9fc` | 3.7656:1 | 3:1 | GEÇER |
| portal-night | `#087bff` | `#07182a` | 4.5072:1 | 3:1 | GEÇER |
| portal-night | `#087bff` | `#152d47` | 3.5292:1 | 3:1 | GEÇER |
| portal-violet | `#087bff` | `#eae7f5` | 3.2619:1 | 3:1 | GEÇER |
| portal-violet | `#087bff` | `#faf8ff` | 3.7704:1 | 3:1 | GEÇER |

K-7 değerleri (varsayılan `#3c6da8`, seçilebilir `#8ab4ec`) her bağlamın zeminine karşı:

| Bağlam | K-7 | Zemin | Oran | Sonuç |
|---|---|---|---|---|
| ui-kit | default `#3c6da8` | `#ffffff` | 5.3232:1 | GEÇER |
| ui-kit | default `#3c6da8` | `#f0f5fc` | 4.8597:1 | GEÇER |
| ui-kit | selectable `#8ab4ec` | `#ffffff` | 2.1384:1 | GEÇMEZ |
| ui-kit | selectable `#8ab4ec` | `#f0f5fc` | 1.9522:1 | GEÇMEZ |
| portal-blue | default `#3c6da8` | `#dcebf9` | 4.3839:1 | GEÇER |
| portal-blue | default `#3c6da8` | `#f2f8ff` | 4.9801:1 | GEÇER |
| portal-blue | selectable `#8ab4ec` | `#dcebf9` | 1.7611:1 | GEÇMEZ |
| portal-blue | selectable `#8ab4ec` | `#f2f8ff` | 2.0006:1 | GEÇMEZ |
| portal-fluent-gray | default `#3c6da8` | `#e0e6ec` | 4.233:1 | GEÇER |
| portal-fluent-gray | default `#3c6da8` | `#f7f9fc` | 5.0471:1 | GEÇER |
| portal-fluent-gray | selectable `#8ab4ec` | `#e0e6ec` | 1.7005:1 | GEÇMEZ |
| portal-fluent-gray | selectable `#8ab4ec` | `#f7f9fc` | 2.0275:1 | GEÇMEZ |
| portal-night | default `#3c6da8` | `#07182a` | 3.3628:1 | GEÇER |
| portal-night | default `#3c6da8` | `#152d47` | 2.6331:1 | GEÇMEZ |
| portal-night | selectable `#8ab4ec` | `#07182a` | 8.3712:1 | GEÇER |
| portal-night | selectable `#8ab4ec` | `#152d47` | 6.5547:1 | GEÇER |
| portal-violet | default `#3c6da8` | `#eae7f5` | 4.3719:1 | GEÇER |
| portal-violet | default `#3c6da8` | `#faf8ff` | 5.0534:1 | GEÇER |
| portal-violet | selectable `#8ab4ec` | `#eae7f5` | 1.7563:1 | GEÇMEZ |
| portal-violet | selectable `#8ab4ec` | `#faf8ff` | 2.03:1 | GEÇMEZ |

Yorum: `#3c6da8` açık zeminlerde (ui-kit, portal-blue/fluent-gray/violet) 3:1 üstündedir ve koyu temada (portal-night yüzey) altındadır. `#8ab4ec` yalnız koyu zeminlerde geçer; açık ui-kit zeminlerinde geçmez. Odak halkasının bitişik dolgu rengine (ör. ui-kit düğme `#3e6fa9`) karşı kontrastı bu denetime dahil değildir (karar listesinde).

Test sonucu: `node shared/design-system/theme-color-validator.test.mjs` -> **191/191 geçti** (mevcut testler değişmeden geçti; 12 yeni odak testi eklendi). Yeni testler: eşik sabiti, K-7 varsayılan geçer, K-7 seçilebilir beyazda <3 (bulgu), metin kullanımı 4,5, varsayılan modda sonuç şekli değişmez, report modu engellemez, enforce modu engeller, enforce K-7 varsayılanı geçer, portal fabrikaları 3:1, düşük portal adayı enforce'ta engellenir, odak tokenı olmayan kapsam, seçenek taklidi (dizi) yok sayılır.

## 5. Açık kararlar (kullanıcı kararı gerekli)

1. **Yayın engeli kuralı:** Odak (non-text) 3:1 başarısızlığı yayını engellesin mi, yalnız uyarı mı? Engelleyecekse Python sunucu doğrulayıcısı (`theme_validation.py`) ve parite vektörleri (`tests/fixtures/design-system/theme-validator-vectors.json`) aynı PR'da güncellenir; ayrıca "kapsamlı gerçek bileşen kontrolü" (DS-07) ile ilişkisi netleşmelidir. Şu an varsayılan: engellemez.
2. **K-7 seçilebilir `#8ab4ec`:** Açık zeminlerde 3:1 altında (beyaz 2,14). Seçeneklerden biri: yalnız koyu zeminlerde seçilebilir; ya da seçilebilir değeri açık zeminler için koyulaştırmak; ya da seçilebilir kümeyi zemine göre filtrelemek. ui-kit fabrika odağı (`--ui-focus #8ab4ec`) bugün 3:1 altında; renk düzeltmesi ayrı PR (ds/canli-olcum-duzeltmeleri) işidir, burada değiştirilmedi.
3. **Odak zemin listesi:** Hangi zeminler zorunlu? Şimdi: ui-kit `#fff`, `#f0f5fc`; portal-* `page-bg`, `surface`. Kenar çubuğu zemini, düğme dolgusu ve degrade üstü odak eklensin mi? Not: `#087bff` portal odak halkası koyu portal kenar çubuklarında 3,3-4,7:1 aralığında.
4. **Odak rengi metin olarak kullanımı:** Şu an bulunamadı (`textOn` boş). Gelecekte metin olarak kullanılacaksa 4,5:1 kuralı için kullanım yeri tanımlanmalı.
5. **Giriş/marka kapsamı:** 4 renk tokenı + `button-bg` düzenlenebilir olacak mı, kilitli mi kalacak? Kabul edilmiş #0cb387→#098665 önerisi ne zaman uygulanacak? Giriş odak halkası `#0cb387` (portal.css:149) 3:1 altında (2,41-2,69): K-7 odak rengine bağlanacak mı? Beyaz üst başlıkta `.brand small` (#647e76, 4,39:1) ve `p`/`.login small` (#657c74, 4,48:1) 4,5:1 altında.
6. **Keycloak giriş teması:** Repoda yok. Sunucudaki tema envantere dahil edilecek mi? (Sunucu işi; bu görevde dokunulmadı.)
7. **Giriş renk paleti ile logo:** Giriş yeşil paleti, lacivert logodan ve mavi portal paletinden farklı. Marka yeşili mi, mavi mi esas alınacak? (Marka kararı.)
8. **Gölge ve degrade tokenları:** 13 renk-içeren token için opak renk + sabit alfa / degrade durağı kuralı tanımlanacak mı? Doğrulayıcı alfayı ve CSS'i bilerek reddeder.
9. **Tipografi tokenları:** `v10/font` (13px/1.45) K-1 (14px/20px) ile çelişir; `font` aileleri KAR-018/K3 ile ilişkili. Hangisi merkezi kaynak?
10. **Çelişen ölçüler:** `admin-layout/topbar-height` 70px, K-4 58px ile çelişir. Köşe yarıçapları (7, 10, 12, 14, 15, 17, 28px) K-2 8px ile farklı; birleştirme kararı gerekli mi?
11. **Durum renkleri (3B):** Uyarı/hata/başarı/bilgi için merkezi durum tokenları tanımlanacak mı? Tablo 3B'de 123 farklı değer var; çoğunun factory tokenı yok. Aynı anlam için en az iki farklı hata kırmızısı (#9b4355, #972f35, #a22c42, #7d3446, #8a3347, #9b5465) kullanılıyor.
12. **Doğrulayıcı sabit literalleri:** #364459 ve #f2f7ff için factory tokenı eklenecek mi (menü/kenar çubuğu yazısı)? Aksi halde çiftler CSS ile sessizce ayrışabilir.
13. **Dekoratif paletler:** live-home altın/gül/rozet ve organizasyon P0-P5 paleti durum rengi değildir; düzenleme kapsamı dışında mı kalacak?

## 6. Sınırlar

- Statik tarama: seçici bağlamı regex ile çıkarıldı; çalışma zamanında hesaplanan veya Python içinde üretilen renkler (`aidexa_people/*.py`, `portal/*.py`: #hex bulunmadı) ve `ui/`, `reference/` korumalı dosyalar dahil değildir.
- Satır numaraları `main` 42b6704 üzerindedir; küçültülmüş CSS dosyalarında tek satırda birçok kural olduğundan sütun verilmiştir.
- Kontrast hesapları düz sRGB, saydamsız zemin varsayımıyla; degrade ve alfa üstü zeminler yaklaşık uç noktalarla verildi.
