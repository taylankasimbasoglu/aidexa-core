# DS-04 — Merkezi simge sözlüğü, tek sprite ve katalog (EXA-61 / KAR-014)

Durum: ilk dilim. Veri modeli, üretici, kalite kontrolleri ve V10 ortak `icon()` bağlantısı hazır. Görünüm değişmedi. Simge Kütüphanesi yönetim ekranı (yetki, kullanım yerleri, sürümleme, geri alma) DS-07 / EXA-64 ile kesiştiği için bu turda yapılmadı.

## Yapı

| Parça | Yol | Not |
|---|---|---|
| Manifest | `shared/design-system/icons/icons.manifest.json` | Setler, çıktı yolları, aynı çizim grupları, onaylı varsayılan anahtarlar |
| ui kaynakları | `shared/design-system/icons/src/ui/*.svg`, `aliases.json` | V10 çizgi simgeleri. EXA-61 öncesi `portal/portal.js` satır 3-5'ten birebir çıkarıldı (43 çizim, 19 takma ad). |
| art kaynakları | `portal/assets/*.svg` | 73 özgün renkli çizim. Dosyalar ve `/portal-v127/assets/...` eski yolları değişmedi; üretici yalnız okur. |
| Üretici | `shared/design-system/icons/build_icons.py` | `--check` yalnız doğrular |
| Sözlük | `shared/design-system/icons/dist/icon-dictionary.json` | Her anahtar: set, sembol, kaynak, SHA-256, eski yol |
| Sprite | `shared/design-system/icons/dist/aidexa-icons.svg` | Tek dosya. 43 ui ve 42 tekil art sembolü. |
| Katalog | `shared/design-system/icons/dist/icon-catalog.json` | Kullanım yerleri, 20 varsayılan kayıt, aynı çizim grupları, kullanılmayan simgeler |
| Çalışma zamanı | `portal/portal.js` `AIDX-ICONS` bölgesi | Ortak `icon()` bileşeninin `paths`/`aliases` sözlüğü ve `ICON_VERSION`. |

Dört çıktı tek çalıştırmada aynı sürüm kimliğini taşır. Bu kimlik, manifest ile tüm kaynak dosyaların özetinden türetilir. Yeni SVG eklemek için dosyayı `src/ui/` altına koyup `python3 shared/design-system/icons/build_icons.py` çalıştırmak yeterlidir. `tests/test_ds04_icons.py` geçici kopyada bunu gösterir: sözlük, sprite, katalog ve `portal.js` yeni sürümle birlikte güncellenir.

Menü, flyout, kart (KPI, uygulama kartı), panel başlığı, düğme (`btn`), görev satırı, arama ve bildirim sonuçları zaten tek `icon()` fonksiyonunu kullanıyordu. Artık bu fonksiyonun sözlüğü merkezden üretiliyor. `icon()` çerçevesi ve DOM çıktısı değişmedi.

## İnsan Kaynakları simgeleri (`ik` seti, EXA-121)

İnsan Kaynakları ve Benim Sayfam ekranlarındaki 24x24 çizgi simgeler ayrı `ik` setinde durur. Böylece `portal.js` büyümez, V10 görünümü değişmez.

- Kaynak: `shared/design-system/icons/src/ik/*.svg`. `ui` setinde aynısı olan çizim buraya eklenmez.
- Üretici: `python3 shared/design-system/icons/ik_icons.py` (`--check` yalnız doğrular).
- Çıktı: `dist/ik-icon-dictionary.json` (hangi simge hangi ekranda), `dist/ik-icons.svg` (sprite) ve bileşen kataloğundaki "İnsan Kaynakları simgeleri" bölümü.
- Aynı anlamdaki farklı çizimler numaralı adla durur (`trash-outline`, `trash-outline-2`). Ekranların görünümü değişmesin diye birleştirilmedi. Numarasız ad en çok kullanılan çizimdir; yeni ekranda o seçilir.
- Çizgi kalınlığı ekranda yerine göre verilir; sözlük çizimi tutar.
- Kapsam dışı: mobil ekranlar (Versiyon 3), kaldırılacak `*Ornek` ekranları, grafik, harita, rozet ve logo çizimleri.
- `tests/test_exa121_ik_simgeleri.py`: ekrana sözlükte olmayan simge eklenirse durdurur.

## Kontroller (üretim öncesi, hepsi testli)

- **hatali-kaynak:** XML hatası, SVG kökü yok, ui çerçevesi farklı (viewBox/stroke), `script`/`foreignObject`/`style`/`image`, `on*` öznitelikleri, dış `href`, eksik viewBox ya da tanımsız iç başvuru.
- **yinelenen-anahtar:** büyük/küçük harf çakışması, JSON'da iki kez tanımlı anahtar ya da bir çizim anahtarıyla aynı takma ad.
- **ayni-cizim:** biçimden bağımsız kanonik ağaç karşılaştırması. ui setinde ikinci anahtar takma ad olmalıdır. art setinde manifestte tanımlı olmayan eş çizim kabul edilmez.
- **eksik-esleme:** katalog `icon` ya da `asset` alanı, `portal.js` içindeki sabit anahtarlar (`icon`, `btn`, `panel`, `kpis`, görevler, personel modülü), `data-icon`, eski yollar, kırık takma ad. Onaylı varsayılan listesi eskidiyse de hata verir.
- **id-cakismasi:** art simgesi içinde aynı id iki kez kullanılamaz. ui simgelerinde id hiç kullanılamaz, çünkü aynı sayfada tekrarlanırlar. Sprite'ta art id'leri `aidx-art-<anahtar>--<id>` biçimine kapsamlanır. Özgün 73 dosyanın tamamı aynı `b, d, w, r, g, skin` gradyan id'lerini kullanır.

## 20 varsayılan simge kaydı (yorum 0f1b769f)

V10 sözlüğünde 16 anahtarın çizimi yoktu (5 modül ve 15 uygulama kaydı). Bu kayıtlar bugün varsayılan `file` çizimiyle görünüyor. İzinsiz görünüm değişikliği yapılmadığı için varsayılan korundu. `tests/test_ds04_icons_browser.py` her kaydı sol menüde, flyout başlığında veya satırında ve uygulama kartında doğrular: çizim `file`, ölçü 18×18 ve `aria-hidden="true"`. Erişilebilir ad düğme veya bağlantının `title` değerinden gelir ve değişmedi.

| # | Tür | Kod | Kayıt | Anahtar | V10 bugün | Özgün art karşılığı | Sonuç |
|---|---|---|---|---|---|---|---|
| 1 | uygulama | MOD-03.02 | hane-analiz | `house` | ui/file | `house` = `icon-hane-analiz` (aynı çizim) | Korundu, onay bekliyor |
| 2 | uygulama | MOD-03.03 | karar-destek | `scale` | ui/file | `scale` = `icon-karar-destek` (aynı çizim) | Korundu, onay bekliyor |
| 3 | uygulama | MOD-03.05 | uluslararasi-ogrenci | `cap` | ui/file | `cap` ≠ `icon-uluslararasi-ogrenci` (farklı) | Korundu, onay bekliyor |
| 4 | uygulama | MOD-04.01 | giyim-yardimi | `measure` | ui/file | `measure` = `icon-giyim-yardimi` (aynı çizim) | Korundu, onay bekliyor |
| 5 | uygulama | MOD-05.01 | isg | `helmet` | ui/file | `helmet` = `icon-isg` (aynı çizim) | Korundu, onay bekliyor |
| 6 | uygulama | MOD-05.03 | kalite | `badge` | ui/file | `badge` = `icon-kalite` (aynı çizim) | Korundu, onay bekliyor |
| 7 | uygulama | MOD-05.04 | memnuniyet | `chat` | ui/file | `chat` = `icon-memnuniyet` (aynı çizim) | Korundu, onay bekliyor |
| 8 | modül | MOD-06 | kurumsal-bilgi-belge-ve-arsiv-yonetimi | `files` | ui/file | `files` = `icon-kurumsal-bilgi-...` (aynı çizim) | Korundu, onay bekliyor |
| 9 | uygulama | MOD-06.01 | belge-kocan | `doc` | ui/file | `doc` = `icon-belge-kocan` (aynı çizim) | Korundu, onay bekliyor |
| 10 | uygulama | MOD-06.03 | talimat-teblig | `notify` | ui/file | `notify` = `icon-talimat-teblig` (aynı çizim) | Korundu, onay bekliyor |
| 11 | modül | MOD-07 | idari-isler-ve-kurumsal-varlik-yonetimi | `bank` | ui/file | `bank` = `icon-idari-isler-...` (aynı çizim) | Korundu, onay bekliyor |
| 12 | uygulama | MOD-07.02 | demirbas | `desk` | ui/file | `desk` = `icon-demirbas` (aynı çizim) | Korundu, onay bekliyor |
| 13 | uygulama | MOD-07.03 | zimmet | `id` | ui/file | `id` = `icon-zimmet` (aynı çizim) | Korundu, onay bekliyor |
| 14 | modül | MOD-08 | afet-acil-durum-ve-saglik-operasyonlari | `alarm` | ui/file | `alarm` = `icon-afet-acil-...` (aynı çizim) | Korundu, onay bekliyor |
| 15 | uygulama | MOD-08.01 | afet | `alarm` | ui/file | `alarm` ≠ `icon-afet` (farklı) | Korundu, onay bekliyor |
| 16 | modül | MOD-09 | egitim-ve-kurumsal-yetkinlik-gelistirme | `cap` | ui/file | `cap` = `icon-egitim-ve-kurumsal-...` (aynı çizim) | Korundu, onay bekliyor |
| 17 | uygulama | MOD-09.01 | akademi | `cap` | ui/file | `cap` ≠ `icon-akademi` (farklı) | Korundu, onay bekliyor |
| 18 | modül | MOD-10 | mali-isler-bagis-ve-finansal-kontrol | `coins` | ui/file | `coins` = `icon-mali-isler-...` (aynı çizim) | Korundu, onay bekliyor |
| 19 | uygulama | MOD-10.02 | kumbara | `pig` | ui/file | `pig` = `icon-kumbara` (aynı çizim) | Korundu, onay bekliyor |
| 20 | uygulama | MOD-10.03 | fatura | `doc` | ui/file | `doc` ≠ `icon-fatura` (farklı) | Korundu, onay bekliyor |

Özel çizim eklendiğinde anahtar `default_fallbacks.keys` listesinden çıkarılmalıdır. Çıkarılmazsa üretici hata verir.

## Bulgular

- 73 art dosyasının 31 çifti bayt düzeyinde aynıdır. Kısa ad (`house.svg`) ile katalog `asset` adı (`icon-hane-analiz.svg`) aynı çizimdir. Sprite her çizimi bir kez taşır; ikinci anahtar `same_drawing_as` ile aynı sembole bağlanır. Böylece 73 dosyadan 42 tekil çizim çıkar.
- `aliases` içindeki kendine işaret eden `search: 'search'` kaydı etkisizdi ve kaldırıldı. `icon('search')` çıktısı değişmedi.
- Hiçbir yerde kullanılmayan 6 ui çizimi (`alert`, `award`, `briefcase`, `edit`, `refresh`, `sort`) ve 14 takma ad katalogda listelenir. Silinmediler.
- Sprite sayfaya satır içi gömülecekse kök `display:none` ile gizlenmemelidir. Gizlenirse art sembollerindeki gradyanlar çizilmez (Chromium'da doğrulandı). Bunun yerine `width="0" height="0" style="position:absolute"` kullanılmalıdır.
- V10 bugün `asset` alanındaki renkli çizimleri göstermez. Yalnız `admin.html` `/portal-v127/assets/shield.svg` eski yolunu kullanır.

## Tarayıcı kanıtı

- `tests/test_ds04_icons_browser.py` üç şeyi doğrular: her anahtarın `icon()` çıktısı EXA-61 öncesiyle birebir aynıdır; 20 varsayılan kayıt korunur; sprite'taki 43 ui ve 42 art sembolü satır içi ya da özgün dosyayla aynı konumda piksel piksel aynı çizilir.
- `shared/design-system/icons/tools/compare_v10_render.py` main `portal.js` ile dal `portal.js`'i aynı sentetik bağlamda 59 senaryoda karşılaştırır. Bağlam: tüm yetkiler ve yönetici; 1600 ve 390 px. Senaryolar: ana sayfa, 10 flyout, 10 modül sayfası, 29 uygulama, daraltılmış menü, bölüm açma, Esc, dış tıklama, Ctrl+K arama ve 4 mobil durum. Her senaryoda DOM, simge konumu, ölçüsü, çizgi kalınlığı, rengi ve erişilebilir adı, erişilebilirlik ağacı ve bölge pikselleri (sidebar, flyout, üst çubuk, içerik) karşılaştırılır.
