# EXA-63 / DS-06 kabul tablosu

Bu tablo görsel regresyon taramasının durumunu gösterir. Durum: PASS (fark ≤ %0,1), FAIL (fark > %0,1), SKIP (temel görüntü yok) veya GÜNCELLENDİ (temel üretildi).

Temel görüntüler yalnız GitHub ortamında, karar numarasıyla üretilir (A-110 madde 6, 21.12.2026; EXA-63 karar 2328ba4b). Durum, main'in son push CI çalışmasından alınır.

Toplam görsel kayıt: 28 (ekran x genişlik; KAR-031 ile koyu temalar kaldırıldı, yalnız açık tema). Mevcut durum: 16 PASS, 12 GÜNCELLENDİ (admin, personel, tasarim-yonetimi; GitHub çalışması 51157528822, karar KAR-031), 0 FAIL, 0 SKIP. Durum, PR #135 birleştikten sonra main push CI çalışmasıyla doğrulanır. PR #136 (bileşen kataloğu) ile 4 satır daha GÜNCELLENDİ: önceki katalog temeli sayfa stili sunulmadan alınmıştı (stilsiz); görsel test artık design-catalog.css dosyasını da sunar.

**Tema kapsamı (KAR-031, 22.12.2026):** Gece, Slate ve Violet temaları kaldırıldı; `portal-night` satırları ve temel görüntüleri silindi. Tarama yalnız açık temayla yapılır.

**Açık bulgu (22.12.2026):** 390 px genişlikte menü açıkken (satır 8, 12) içerik yarım genişliğe sıkışıyor ve üst çubuk başlığın üstüne biniyor. Temel görüntü bu hali kaydediyor; canlıda doğrulanmadı. Kullanıcı kararı bekliyor.

| # | Ekran | Yol | Genişlik (px) | Tema | Durum | Fark oranı |
|---|---|---|---|---|---|---|
| 1 | panel | `/panel` | 1440 | acik | GÜNCELLENDİ (KAR-033, PR #147) | — |
| 2 | panel | `/panel` | 1150 | acik | GÜNCELLENDİ (KAR-033, PR #147) | — |
| 3 | panel | `/panel` | 768 | acik | GÜNCELLENDİ (KAR-033, PR #147) | — |
| 4 | panel | `/panel` | 390 | acik | GÜNCELLENDİ (KAR-033, PR #147) | — |
| 5 | panel-daraltilmis | `/panel` | 1440 | acik | GÜNCELLENDİ (KAR-033, PR #147) | — |
| 6 | panel-daraltilmis | `/panel` | 1150 | acik | GÜNCELLENDİ (KAR-033, PR #147) | — |
| 7 | panel-daraltilmis | `/panel` | 768 | acik | GÜNCELLENDİ (KAR-033, PR #147) | — |
| 8 | panel-daraltilmis | `/panel` | 390 | acik | GÜNCELLENDİ (KAR-033, PR #147) | — |
| 9 | panel-flyout | `/panel` | 1440 | acik | GÜNCELLENDİ (KAR-033, PR #147) | — |
| 10 | panel-flyout | `/panel` | 1150 | acik | GÜNCELLENDİ (KAR-033, PR #147) | — |
| 11 | panel-flyout | `/panel` | 768 | acik | GÜNCELLENDİ (KAR-033, PR #147) | — |
| 12 | panel-flyout | `/panel` | 390 | acik | GÜNCELLENDİ (KAR-033, PR #147) | — |
| 13 | admin | `/admin` | 1440 | acik | GÜNCELLENDİ (KAR-031, PR #135) | — |
| 14 | admin | `/admin` | 1150 | acik | GÜNCELLENDİ (KAR-031, PR #135) | — |
| 15 | admin | `/admin` | 768 | acik | GÜNCELLENDİ (KAR-031, PR #135) | — |
| 16 | admin | `/admin` | 390 | acik | GÜNCELLENDİ (KAR-031, PR #135) | — |
| 17 | bilesen-katalogu | `/panel/people-v1/ui/design-catalog.html` | 1440 | acik | GÜNCELLENDİ (EXA-100, PR #136) | — |
| 18 | bilesen-katalogu | `/panel/people-v1/ui/design-catalog.html` | 1150 | acik | GÜNCELLENDİ (EXA-100, PR #136) | — |
| 19 | bilesen-katalogu | `/panel/people-v1/ui/design-catalog.html` | 768 | acik | GÜNCELLENDİ (EXA-100, PR #136) | — |
| 20 | bilesen-katalogu | `/panel/people-v1/ui/design-catalog.html` | 390 | acik | GÜNCELLENDİ (EXA-100, PR #136) | — |
| 21 | tasarim-yonetimi | `/panel/people-v1/admin/theme-ui` | 1440 | acik | GÜNCELLENDİ (KAR-031, PR #135) | — |
| 22 | tasarim-yonetimi | `/panel/people-v1/admin/theme-ui` | 1150 | acik | GÜNCELLENDİ (KAR-031, PR #135) | — |
| 23 | tasarim-yonetimi | `/panel/people-v1/admin/theme-ui` | 768 | acik | GÜNCELLENDİ (KAR-031, PR #135) | — |
| 24 | tasarim-yonetimi | `/panel/people-v1/admin/theme-ui` | 390 | acik | GÜNCELLENDİ (KAR-031, PR #135) | — |
| 25 | personel | `/panel/people-v1/admin/ui` | 1440 | acik | GÜNCELLENDİ (KAR-031, PR #135) | — |
| 26 | personel | `/panel/people-v1/admin/ui` | 1150 | acik | GÜNCELLENDİ (KAR-031, PR #135) | — |
| 27 | personel | `/panel/people-v1/admin/ui` | 768 | acik | GÜNCELLENDİ (KAR-031, PR #135) | — |
| 28 | personel | `/panel/people-v1/admin/ui` | 390 | acik | GÜNCELLENDİ (KAR-031, PR #135) | — |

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
