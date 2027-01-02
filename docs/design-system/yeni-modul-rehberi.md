# Yeni modül geliştirici rehberi (DS-05 / EXA-62)

Bu rehber, yeni bir AIDEXA modülünün başlangıç sayfasını nasıl kuracağınızı anlatır. Örnek sayfa: `aidexa_people/static/module-template.html`. Bileşenlerin canlı örneği: Tema ve Renk Yönetimi > "Bileşen kataloğu" (`/panel/people-v1/ui/design-catalog.html`).

## 1. Çerçeve kararı

- **Seçim (B, vanilla):** Şablon bugünkü `ui-kit.js` (AidexaUI) ve V10 tokenları ile kurulur. Derleme adımı, npm bağımlılığı ve imaj değişikliği yoktur.
- **Sapma:** KAR-024 D1 yeni modüllerde Fluent UI React v9 öngörür. Repoda henüz React/Fluent derleme hattı yok. Fluent pilotu (Personel ve Organizasyon) ayrı bir iş olarak açılır ve onaylanınca uygulanır. Bu sapma kullanıcı onayıyla alınmıştır.
- **Sayfa ayrımı (KAR-021):** Bir sayfa tamamen vanilla ya da tamamen React olur. Karışık kullanılmaz.

## 2. Dosya yapısı

Şablonun dosyaları, yeni modülün de izleyeceği düzendir:

| Dosya | İçerik |
| -- | -- |
| `module-template.html` | Sayfa iskeleti: sol menü, üst çubuk, ekranlar (rol paneli, liste, kayıt, detay, yetkisiz) |
| `module-template.js` | Sayfa davranışı: rota, durum seçimi, ui-kit bileşenleri. Ağ çağrısı yok |
| `module-template.css` | Modüle özgü stil. Yalnız token değişkenleri ve modül düzeni |
| `tests/test_module_template.py` | Statik kontroller (dosya, yetki listesi, yasak kalıplar, yazı boyutu, gövde fontu) |
| `tests/test_module_template_browser.py` | Tarayıcı kontrolleri (menü, durumlar, form, tablo, sayfalama) |

Yeni modülde dosyalar `aidexa_people/static/` altında modül adıyla açılır, `api.py` izin listesine (`asset not in (...)`) eklenir. Yeni bir public yol eklemek Nginx onayı gerektirir; bu yüzden şablon yalnız mevcut yönetici varlık yolundan açılır.

## 3. Token (renk, yazı, boşluk)

- Renkler CSS değişkenleri olarak tanımlanır (`:root`). Doğrudan renk kodu sayfa içinde tekrar edilmez.
- Gövde yazı tipi V10 ile aynıdır: `font:14px/20px 'Segoe UI',Arial,sans-serif`. Test, bunu `portal/v10.css` ile karşılaştırır.
- **Metin boyutu en az 12px.** Yeni modüllerde hiçbir rol 12px'in altına inmez (KAR-024 D3). Mevcut ekranlardaki 11px istisnası yeni modüllere taşınmaz.
- Birincil renk `#315F97`. Odak göstergesi `#3C6DA8`, 3px kalınlıkta (KAR-024 D2, D8).
- Canlı renkler (KAR-036): prototipten alınan ekranlarda ana renk ve odak `#1D63ED`, ana yazı `#0B0F14`, açıklama yazısı `#39424E`, sayfa zemini beyaz, sol menü `#F7F8F9`. Referans `shared/design-system/central-tokens.json` · KAR-036; aynı liste "Bileşen kataloğu" ekranında "Canlı renkler" başlığındadır.
- Yeni düğme (KAR-041): "Bileşen kataloğu" ekranına kendi bölümüyle eklenir; bölümde "Özellikler" ve "Nasıl çalışır" başlıkları zorunludur (`data-dugme`). Eksikse `tests/test_kar041_dugme_bilgisi.py` durdurur.
- İnsan Kaynakları bileşenleri (KAR-050): düğme, sekme, rozet, süzme, form, kart, tablo ve pencere `bilesenler.css` ve `bilesenler.js` dosyalarındadır; kopyalanacak kodu "Bileşen kataloğu" ekranındadır. Dosyadaki bir bölüm değişirse katalogdaki kod da değiştirilir; `tests/test_kar041_dugme_bilgisi.py` denetler.
- Canlı grafikler (KAR-061): gösterge kartı, çubuk ve halka grafik bütün modüllerde ortak örnekten kullanılır, modül kendi grafik biçimini yazmaz. Üçü `bilesenler.css` içindedir (`ax-gosterge`, `ax-cubuklar`, `ax-halka`); renk sırası `--ui-canli-1…7`, kalan dilimler `--ui-canli-diger`. Renkli simgeler `renkli-simge.js` dosyasındadır: `AidexaRenkliSimge.svg('arsiv-koli')`. Doküman türleri, oda ve dağıtım için `dokuman-*` simgeleri vardır (KAR-063). Bina parçaları (kapı, pencere, yangın tüpü, güvenlik kamerası ve benzeri) için 22 `tesis-*` simgesi vardır (TES-K15).
- Yeni gelen prototipin renkleri otomatik çevrilir (KAR-037): `python shared/design-system/renk_cevir.py --yaz DOSYA...`. Sonra modülün klasörü bu betikteki `KAPSAM` listesine eklenir; eski renk kalırsa `tests/test_kar036_canli_renkler.py` GitHub kontrolünü durdurur.
- Gece temasında odak `#8AB4EC` olur (KAR-024). Şablon şimdilik açık temayla çalışır.
- Kenarlık ve yüzey: zemin `#F3F5F7`, kart `#FFFFFF`, kenarlık `#DFE5EC`. Ana metin `#243348`, ikincil metin `#44546A`.
- Kart ve düğme köşe yarıçapı 8px (KAR-024 bileşen tablosu).

- Sabit logo (KAR-051): her modül sayfası `/portal-v127/marka/marka.css` ve `marka.js` dosyalarını yükler; sol menünün ilk öğesi `.brand` olur (`<div class="brand"><span class="brandmark"><img></span><div><b>AIDEXA <span>CORE</span></b><small>Modül adı</small></div></div>`). "Anlamı ?", "Ana Sayfaya dön" ve logodan ana sayfaya geçiş kendiliğinden gelir; modül kendi logosunu çizmez.
- Üst şerit simgeleri (KAR-052): üst şeridi `.sh-top .sh-actions` olan modülde Yenilikler, Kullanım kılavuzu ve Görev ekle kendiliğinden gelir; modül kendi simgesini çizmez. Kılavuzu olan modül adresini `portal/marka/kilavuz.json` dosyasına ekler.
- Tarih kutusu (KAR-042): İnsan Kaynakları ekranlarında `<input type="date">` yazmak yeterlidir, ortak seçici kendiliğinden gelir. Başlangıç kutusuna `data-aralik="bas"`, bitiş kutusuna `data-aralik="bit"` yazılır.
- Menü daraltma düğmesi (KAR-039) AIDEXA'ya özel köşeli kalptir: `portal/insan_kaynaklari/menu.css` ve `menu.js`. Yeni alınan prototip aynı düğmeyi kullanır; başka daraltma düğmesi çizilmez. Çalışan örnek "Bileşen kataloğu" ekranındadır.

## 4. Simge

- Tek simge kaynağı KAR-014'tür: `aidx-icons.js` içindeki ortak sözlük (`window.AIDX_ICONS.icon(ad)`).
- Geri al simgesi (KAR-064): ok ucu yayın ucuna bağlıdır; `ik/undo-2` kullanılır.
- Sözlükte olmayan simge eklenmez; yeni simge gerekiyorsa KAR-014 kapsamında önce sözlüğe eklenir.
- İnsan Kaynakları ekranlarında `ik` seti kullanılır (`shared/design-system/icons/src/ik`); yeni çizim eklendikten sonra `python3 shared/design-system/icons/ik_icons.py` çalıştırılır.
- Fluent simge paketi eklenmez (KAR-024 D4).
- **Her düğmede simge vardır**, metinli düğmeler dahil (Düzenle, Kaydet, Vazgeç, Kayıt ekle). `AidexaUI.button(tür)` kullanılan türe göre simge koyar.
- **Bilinen boşluk:** `ui-kit` sözlüğünde `edit` ve `add` türleri yoktur. Şablonda Düzenle düğmesi `save` türüyle (kaydet simgesi) kurulmuştur. Doğru simgeler için sözlüğe `edit` ve `add` eklenmesi DS-03/04 alanında ayrı onay ister.

## 5. Düğme standardı

- Birincil (Kaydet, gönder) düğmesi proje mavisidir (`#315F97`), siyah değildir.
- Her düğmenin görünür durumları vardır: normal, hover, pressed (active), focus (3px halka), disabled, loading.
- **Silme ve reddetme onay ister.** `AidexaUI.button('delete')` onayı kendisi açar.
- **Çift gönderim korunur.** Gönder düğmesi istek sürerken pasiftir. Her istek benzersiz bir anahtar taşır; sunucu aynı anahtarı ikinci kez işlemez (şablonda anahtar üretilir, sunucu tarafı modül geliştiricisinin işidir).

## 6. Dört zorunlu durum (KAR-024 D7)

Her liste, detay ve form ekranında bu dört durum vardır:

| Durum | Nasıl gösterilir |
| -- | -- |
| Yükleniyor | `AidexaUI.state(alan, 'loading')`: iskelet görünüm, düğmeler pasif |
| Boş | `AidexaUI.state(alan, 'empty')`: kısa açıklama ve tek eylem |
| Hata | `AidexaUI.state(alan, 'error', { onRetry })`: Türkçe mesaj ve "Tekrar dene" |
| Yetkisiz | **Ayrı ekran.** Tabloda gizlemek yetmez. Yetki sunucuda denetlenir; arayüz yalnız gizler |

Düzen sırası: **liste → filtre → detay → form.** Şablondaki rol paneli ilk ekrandır; menünün ilk maddesidir.

## 7. Menü ve adresler

- Sol menü: rol paneli ilk madde, sonra modül ekranları.
- Kısa adresler A-69 kuralına göre yazılır (`/modul-adi/liste`, `/modul-adi/kayit`, `/modul-adi/detay`). Şablondaki adresler gösterim içindir; gerçek yönlendirme modülün portal kabuğuna bağlanmasıyla yapılır.
- Sistem Yönetimi menüsüne yeni madde eklemek menü onayı gerektirir.

## 8. Test kuralları

- **Sentetik veri:** Örnek kayıtlar gerçek kişi değildir. Gerçek kişisel veri, gerçek üretim yazma işlemi ve gerçek log içeriği kullanılmaz.
- **Ağ çağrısı yok:** Modül betiği `fetch(`, `XMLHttpRequest`, `sendBeacon`, `eval(` ve `innerHTML` kullanmaz. Statik test bunları arar.
- **Yazı boyutu:** CSS'te en az 12px kuralı denetlenir.
- **Gövde fontu:** V10 gövde kuralı ile birebir denetlenir.
- **Tarayıcı testi:** CSP altında, yalnız yerel dosyalarla çalışır; menü, durumlar, form, tablo sıralama ve sayfalama kontrol edilir.
- Test silinmez, atlanmaz, gevşetilmez.

## 9. Kabul ve sınırlar

- Kabul için PR'a bağlı canlı tarayıcı kanıtı ve kullanıcı onayı gerekir (KAR-024 D8). İzole veya test ortamı yoktur.
- Şablon gerçek portal kabuğuna (`portal/portal.js`, `catalog.json`) bağlı değildir. Bağlantı ayrı bir iş olarak açılır; kabuk değişiklikleri canlı onayı gerektirir.
- Fluent pilotu bu rehberin kapsamı dışındadır.
