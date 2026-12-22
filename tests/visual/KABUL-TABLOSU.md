# EXA-63 / DS-06 kabul tablosu

Bu tablo görsel regresyon taramasının durumunu gösterir. Durum: PASS (fark ≤ %0,1), FAIL (fark > %0,1), SKIP (temel görüntü yok) veya GÜNCELLENDİ (temel üretildi).

Temel görüntüler yalnız GitHub ortamında, karar numarasıyla üretilir (A-110 madde 6, 21.12.2026; EXA-63 karar 2328ba4b). Durum, main'in son push CI çalışmasından alınır.

Toplam görsel kayıt: 56 (ekran x genişlik x tema). Mevcut durum: **56 PASS, 0 FAIL, 0 SKIP** (main 2dd2910, GitHub çalışması 50889525343, 22.12.2026 bağımsız kabul incelemesinde doğrulandı).

**Tema kapsamı notu (22.12.2026):** `portal-night` (`data-theme="night"`) yalnız /admin ekranında görünümü değiştirir (portal/ui.css night jetonları). Diğer ekranlarda yalnız ui-kit grafik renklerini etkiler; bu ekranların gece görüntüleri açık temayla aynıdır. Gece satırları bu ekranlarda ayrı bir koyu tema kanıtı değildir.

**Açık bulgu (22.12.2026):** 390 px genişlikte menü açıkken (satır 15, 16, 23, 24) içerik yarım genişliğe sıkışıyor ve üst çubuk başlığın üstüne biniyor. Temel görüntü bu hali kaydediyor; canlıda doğrulanmadı. Kullanıcı kararı bekliyor.

| # | Ekran | Yol | Genişlik (px) | Tema | Durum | Fark oranı |
|---|---|---|---|---|---|---|
| 1 | panel | `/panel` | 1440 | acik | PASS | ≤ %0,1 |
| 2 | panel | `/panel` | 1440 | portal-night | PASS | ≤ %0,1 |
| 3 | panel | `/panel` | 1150 | acik | PASS | ≤ %0,1 |
| 4 | panel | `/panel` | 1150 | portal-night | PASS | ≤ %0,1 |
| 5 | panel | `/panel` | 768 | acik | PASS | ≤ %0,1 |
| 6 | panel | `/panel` | 768 | portal-night | PASS | ≤ %0,1 |
| 7 | panel | `/panel` | 390 | acik | PASS | ≤ %0,1 |
| 8 | panel | `/panel` | 390 | portal-night | PASS | ≤ %0,1 |
| 9 | panel-daraltilmis | `/panel` | 1440 | acik | PASS | ≤ %0,1 |
| 10 | panel-daraltilmis | `/panel` | 1440 | portal-night | PASS | ≤ %0,1 |
| 11 | panel-daraltilmis | `/panel` | 1150 | acik | PASS | ≤ %0,1 |
| 12 | panel-daraltilmis | `/panel` | 1150 | portal-night | PASS | ≤ %0,1 |
| 13 | panel-daraltilmis | `/panel` | 768 | acik | PASS | ≤ %0,1 |
| 14 | panel-daraltilmis | `/panel` | 768 | portal-night | PASS | ≤ %0,1 |
| 15 | panel-daraltilmis | `/panel` | 390 | acik | PASS | ≤ %0,1 |
| 16 | panel-daraltilmis | `/panel` | 390 | portal-night | PASS | ≤ %0,1 |
| 17 | panel-flyout | `/panel` | 1440 | acik | PASS | ≤ %0,1 |
| 18 | panel-flyout | `/panel` | 1440 | portal-night | PASS | ≤ %0,1 |
| 19 | panel-flyout | `/panel` | 1150 | acik | PASS | ≤ %0,1 |
| 20 | panel-flyout | `/panel` | 1150 | portal-night | PASS | ≤ %0,1 |
| 21 | panel-flyout | `/panel` | 768 | acik | PASS | ≤ %0,1 |
| 22 | panel-flyout | `/panel` | 768 | portal-night | PASS | ≤ %0,1 |
| 23 | panel-flyout | `/panel` | 390 | acik | PASS | ≤ %0,1 |
| 24 | panel-flyout | `/panel` | 390 | portal-night | PASS | ≤ %0,1 |
| 25 | admin | `/admin` | 1440 | acik | PASS | ≤ %0,1 |
| 26 | admin | `/admin` | 1440 | portal-night | PASS | ≤ %0,1 |
| 27 | admin | `/admin` | 1150 | acik | PASS | ≤ %0,1 |
| 28 | admin | `/admin` | 1150 | portal-night | PASS | ≤ %0,1 |
| 29 | admin | `/admin` | 768 | acik | PASS | ≤ %0,1 |
| 30 | admin | `/admin` | 768 | portal-night | PASS | ≤ %0,1 |
| 31 | admin | `/admin` | 390 | acik | PASS | ≤ %0,1 |
| 32 | admin | `/admin` | 390 | portal-night | PASS | ≤ %0,1 |
| 33 | bilesen-katalogu | `/panel/people-v1/ui/design-catalog.html` | 1440 | acik | PASS | ≤ %0,1 |
| 34 | bilesen-katalogu | `/panel/people-v1/ui/design-catalog.html` | 1440 | portal-night | PASS | ≤ %0,1 |
| 35 | bilesen-katalogu | `/panel/people-v1/ui/design-catalog.html` | 1150 | acik | PASS | ≤ %0,1 |
| 36 | bilesen-katalogu | `/panel/people-v1/ui/design-catalog.html` | 1150 | portal-night | PASS | ≤ %0,1 |
| 37 | bilesen-katalogu | `/panel/people-v1/ui/design-catalog.html` | 768 | acik | PASS | ≤ %0,1 |
| 38 | bilesen-katalogu | `/panel/people-v1/ui/design-catalog.html` | 768 | portal-night | PASS | ≤ %0,1 |
| 39 | bilesen-katalogu | `/panel/people-v1/ui/design-catalog.html` | 390 | acik | PASS | ≤ %0,1 |
| 40 | bilesen-katalogu | `/panel/people-v1/ui/design-catalog.html` | 390 | portal-night | PASS | ≤ %0,1 |
| 41 | tasarim-yonetimi | `/panel/people-v1/admin/theme-ui` | 1440 | acik | PASS | ≤ %0,1 |
| 42 | tasarim-yonetimi | `/panel/people-v1/admin/theme-ui` | 1440 | portal-night | PASS | ≤ %0,1 |
| 43 | tasarim-yonetimi | `/panel/people-v1/admin/theme-ui` | 1150 | acik | PASS | ≤ %0,1 |
| 44 | tasarim-yonetimi | `/panel/people-v1/admin/theme-ui` | 1150 | portal-night | PASS | ≤ %0,1 |
| 45 | tasarim-yonetimi | `/panel/people-v1/admin/theme-ui` | 768 | acik | PASS | ≤ %0,1 |
| 46 | tasarim-yonetimi | `/panel/people-v1/admin/theme-ui` | 768 | portal-night | PASS | ≤ %0,1 |
| 47 | tasarim-yonetimi | `/panel/people-v1/admin/theme-ui` | 390 | acik | PASS | ≤ %0,1 |
| 48 | tasarim-yonetimi | `/panel/people-v1/admin/theme-ui` | 390 | portal-night | PASS | ≤ %0,1 |
| 49 | personel | `/panel/people-v1/admin/ui` | 1440 | acik | PASS | ≤ %0,1 |
| 50 | personel | `/panel/people-v1/admin/ui` | 1440 | portal-night | PASS | ≤ %0,1 |
| 51 | personel | `/panel/people-v1/admin/ui` | 1150 | acik | PASS | ≤ %0,1 |
| 52 | personel | `/panel/people-v1/admin/ui` | 1150 | portal-night | PASS | ≤ %0,1 |
| 53 | personel | `/panel/people-v1/admin/ui` | 768 | acik | PASS | ≤ %0,1 |
| 54 | personel | `/panel/people-v1/admin/ui` | 768 | portal-night | PASS | ≤ %0,1 |
| 55 | personel | `/panel/people-v1/admin/ui` | 390 | acik | PASS | ≤ %0,1 |
| 56 | personel | `/panel/people-v1/admin/ui` | 390 | portal-night | PASS | ≤ %0,1 |

## Klavye akışı (tests/test_ds06_keyboard_browser.py)

| Kontrol | Durum |
|---|---|
| Odak halkası | PASS |
| Enter modül sayfasını açar (EXA-61 kararı cd52fe0f; eski "Enter ile flyout açılır" satırının yerine) | PASS |
| Aşağı ok flyout içine geçer | PASS |
| Escape ile kapanır | PASS |
| Sağ ok ile flyout açılır (EXA-61, PR #109) | PASS |
| Sol ok ile kapanır | PASS |

Klavye durumları GitHub CI'da (tests/test_ds06_keyboard_browser.py) PASS. Ayrıca canlıda doğrulandı: ArrowRight, ArrowDown, Escape (21.12.2026, EXA-57 yorum 6c70933d).

## EXA-64 negatif birim testleri (tests/test_ds64_theme_negative.py)

| Kontrol | Durum |
|---|---|
| Sağlam taslak yayınlanabilir | PASS |
| Geçersiz HEX yayını engeller | PASS |
| 4,5:1 altı renk yayını engeller | PASS |

403, 404 (anahtar kapalı), geri alma ve logo 413 kontrolleri birim testlerindedir ve bu tabloya dahil değildir.
