# DS-03 / EXA-60 — Ortak bileşen kütüphanesi (ilk ve ikinci dilim)

Kaynak: main 1c8da74. Dal: `feat/exa-60-ds03-bilesenler`. Canlıya alma ayrı kullanıcı onayına bağlıdır.

## İlke
- `ui-kit.css`, `ui-kit.js` (AidexaUI) ve `searchable-select.js` (AidexaSelect) korunur. Mevcut API (`icon`, `ICONS`, `enhance`, `closeHelp`) ve A-28/A-29/A-31/A-32/A-33 davranışı değişmez.
- Yeni bileşenler yalnız açıkça kullanıldığında devreye girer: `data-ui="save|delete|cancel|approve|reject|export|refresh|filter"` veya `AidexaUI` fabrikaları. Mevcut ekranlarda görünür değişiklik yoktur.
- Renkler `:root` üzerindeki merkezi `--ui-*` değişkenlerinden okunur. Değerler mevcut fabrika görünümünden alınmıştır. Boyut ve yerleşim varsayılanları `:where()` ile sıfır özgüllüktedir; modülün kendi `.card`, `.metric`, `.pager` ve `button` kuralları önceliklidir.
- İstemci tarafı yetki kontrolü yalnız arayüz kolaylığıdır. Asıl yetki sunucudadır.

## Merkezi değişkenler (ui-kit.css)
Mevcut: `--ui-blue #3e6fa9`, `--ui-blue-hover #345d8f`, `--ui-line #cbd4de`, `--ui-text #34475d`, `--ui-focus #3c6da8` (18.12.2026 kararı; önceki `#8ab4ec`).
Yeni: `--ui-on-blue #fff`, `--ui-surface #fff`, `--ui-surface-hover #f0f5fc`, `--ui-line-strong #7a9ac2`, `--ui-muted #66778a`, `--ui-subtle-text #4a5d73`, `--ui-danger #9b4355`, `--ui-danger-line #e3b9c2`, `--ui-danger-bg #fbf1f3`, `--ui-danger-text #8a3347`, `--ui-shadow`, `--ui-backdrop`.
A-31 Ekle/Düzenle ve A-29 geri düğmesi/ekmek kırıntısı kurallarındaki sabit renkler aynı değerli değişkenlere bağlandı.

## AidexaUI API (yeni)
| Üye | Görev |
| --- | --- |
| `ACTIONS` | 8 eylem: Kaydet, Sil, Vazgeç, Onayla, Reddet, Dışa aktar, Yenile, Filtrele. Her biri Türkçe metin, SVG ikon ve varyant (primary, secondary, danger) taşır. Sil ve Reddet onay ister. |
| `button(kind, {label, onClick, onError, confirm, allowed, deniedMode, deniedReason, busyText, type})` | Eylem düğmesi. `onClick` çift gönderime karşı korunur. Hata `onError`'a, yoksa `aidexa-ui-error` olayına gider. |
| `splitButton({label, icon, onClick, items, menuLabel, onError, busyText, allowed, deniedMode, deniedReason})` | Bölünmüş düğme (EXA-120): sol parça ana işlem, sağdaki ok `role=menu` açar. `items`: `{label, icon, onClick, disabled}` veya `{group}`. Klavye: ok düğmesinde Aşağı/Yukarı açar; menüde oklar, Home, End gezinir; Esc kapatır ve odak oka döner; Tab kapatır. İki parça da `guard` ile çift gönderime karşı korunur. |
| `guard(el, fn, {busyText, busyTarget, lock})` | Çift gönderim koruması. İş sürerken ikinci çağrı yok sayılır; `aria-busy=true`, düğmeler devre dışı, sonra önceki hâle döner. |
| `bindForm(form, handler, {onError, busyText})` | Tarayıcı doğrulamasından sonra tek gönderim. Hata formdaki `role=alert` durum alanına yazılır. |
| `permit(el, allowed, {mode, reason})` | Yetki: varsayılan gizler; `mode:'disable'` ile devre dışı bırakır, nedeni `title` ve `aria-disabled` ile bildirir. Yetkisiz öğede `guard` çalışmaz. |
| `dialog({title, body, actions})` / `confirm({title, message, confirmText, cancelText, danger})` | Modal `<dialog>`. Esc ve Vazgeç iptal eder; odak pencerede kalır ve kapanınca geri döner. Tehlikeli eylemde varsayılan odak Vazgeç'tir. |
| `state(target, 'loading'|'empty'|'error'|'clear', {text, onRetry, region})` | Yükleniyor, boş ve hata durumları. Hata `role=alert` ve "Tekrar dene" düğmesi taşır; diğerleri `role=status`. |
| `pager({page, hasMore, total, onChange})` | Mevcut modüllerle aynı işaretleme (`.pager`: Önceki · Sayfa n · Sonraki). Sayfa değişimi korunur; `onChange` `false` dönerse sayfa değişmez. |
| `kpi({label, value, hint, cls})` | Gösterge kartı; varsayılan sınıf `metric ui-kpi` (Benim İzinlerim görünümü). |
| `TEXT` | Türkçe varsayılan metinler. |

## Türkçe metinler (KAR-021)
- Uygulanan: siz hitabı; düğmelerde kısa emir kipi; cümle biçimi büyük harf; kaydetmeden çıkma "Vazgeç".
- Geri alınamaz işlem onayı: başlık "[Öğe] silinsin mi?" (`confirm:{item:'Unvan'}` → "Unvan silinsin mi?"; öğe verilmezse "Kayıt silinsin mi?"), açıklama "Bu işlem geri alınamaz.", düğmeler "Vazgeç" ve "Sil". "Tamam" düğmesi yok.
- Varsayılan hata metni "Ne oldu + ne yapılmalı" kalıbında: "İşlem tamamlanamadı. Bağlantınızı kontrol edip tekrar deneyin." Hata `role=alert`, diğer durumlar `role=status` (polite). Dekoratif ikonlar `aria-hidden`.
- Karar bekliyor (geçici metin; `ACTIONS[k].pending` ve `AidexaUI.PENDING` ile işaretli): Onayla, Reddet, Dışa aktar, Yenile, Filtrele düğmeleri; reddetme onay başlığı; yükleniyor, boş liste, devre dışı (yetki), tekrar dene, işleniyor metinleri; genel onay başlığı ve düğmesi; ağ/yetki/doğrulama/sunucu hata cümleleri. Bu maddeler kapanmadan ilgili bileşen tamamlanmış sayılmaz.
- Zorunlu alan "*" işareti ve "Yalnız * işaretli alanlar zorunludur." notu ikinci dilimde (form alanı) eklendi.

## Test
- `tests/test_ui_kit_components_browser.py`: gerçek dosyalar, CSP altında; eylemler, çift gönderim, onay penceresi (klavye), yetki, form, durumlar, sayfalama, KPI, fabrika değişkenleri ve A-31 korunumu.
- Mevcut tüm tarayıcı testleri yerelde PASS. Modül ekranlarında eski ve yeni ui-kit ile tam sayfa ekran görüntüsü karşılaştırması: belirleyici sayfalarda fark yok.

## İkinci dilim: tablo ve form alanı
Dal: `feat/exa-60-ds03-tablo-form` (main fcdebce üzerinden). Ölçüler KAR-026 (Fluent 2). İlkeler aynıdır: yalnız `AidexaUI.table` / `AidexaUI.field` ile oluşturulan öğeler etkilenir (`.ui-table`, `.ui-field`, `.ui-required-note`, `.ui-sr-only` sınıfları). Sınıfsız mevcut tablo, etiket ve girişler değişmez. Boyut/yerleşim varsayılanları `:where()` ile sıfır özgüllüktedir; modülün `table`, `th`, `td`, `label`, `input` kuralları önceliklidir. Yalnız bileşenin kendi parçaları (sıralama düğmesi sıfırlaması, sayısal hizalama, alan içindeki aranabilir seçim düğmesinin 32px ölçüsü, hata sınırı, odak halkası) sınıf özgüllüğü taşır.

### API
| Üye | Görev |
| --- | --- |
| `table({caption, captionHidden, columns, rows, empty, sort, onSort, rowKey, cls})` | Gerçek `<table>`; `<caption>` zorunlu (`captionHidden:true` → görsel olarak gizli, `ui-sr-only`). Başlıklar `<th scope="col">`. Sarmal `div.ui-table` yatay kaydırır; içerik taşınca `tabindex=0`, `role=region` ve `aria-labelledby`=caption alır (klavyeyle kaydırılır), taşma yoksa sekme sırasına girmez (ResizeObserver). Dönen sarmalda `update({rows, sort, caption})`, `state(kind, opts)`, `getState()`, `table`. |
| `columns[]` | `{key, label, align:'start'|'center'|'end', numeric, actions, format(value,row), sortable, sortValue(row)}`. `numeric` → sağa yaslı, `tabular-nums`. `actions` → mevcut `col-actions` kuralları; içerik `.actions` kabına konur. `format` metin, düğüm veya dizi döndürebilir. |
| Sıralama | `sortable` sütunda başlık içinde düğme (`data-ui="sort"`, A-31 metin taramasına girmez). Etkin sütunda `aria-sort="ascending|descending"`; diğerlerinde yok. Enter/Space ile çalışır, odak düğmede kalır (başlık yeniden çizilmez). `onSort({key,dir})` verilirse sıralama ona devredilir (sunucu tarafı): dizi dönerse yeni satırlar, `false` dönerse değişmez; iş sürerken tablo `aria-busy`, sıralama düğmeleri devre dışı (çift tıklama yok sayılır). `onSort` yoksa istemcide sıralanır: Türkçe harf sırası (`Intl.Collator('tr',{numeric:true})`), sayılar sayısal, boş değerler her yönde sonda, eşitlikte ilk sıra korunur. |
| Durumlar | Satır yoksa tek satırda (`td colspan`) `AidexaUI.state` boş durumu: `empty` metni ya da `TEXT.empty`. `t.state('loading'|'error'|'empty'|'clear', {text,onRetry})` aynı satırı kullanır; yükleniyor `aria-busy`, hata `role=alert` + "Tekrar dene". |
| `rowKey` | Alan adı ya da işlev; `tr[data-key]`. |
| `field({label, name, type, required, help, helpKey, hint, error, options, value, checked, placeholder, searchable, id, attrs})` | Türler: `text`, `number`, `date`, `email`, `search`, `textarea`, `select`, `checkbox`. `<label for>` denetimin `id`'sine bağlıdır; etiket içeriği tek kapta (`.ui-label-head`) olduğundan modüllerin `label{display:grid}` kuralında "*" ayrı satıra düşmez. `required` → `required` özniteliği + görünür `*` (`aria-hidden`). `hint` → `.ui-hint`, `aria-describedby`. `attrs` ek öznitelikler (`min`, `max`, `maxlength`, `autocomplete`, `inputmode` …). Onay kutusunda denetim etiketten öncedir. Dönen sarmalda `control`. |
| `select` seçenekleri | `options`: `{value,label,disabled}`, `[value,label]` ya da metin; `placeholder` → boş değerli ilk seçenek (metni çağıran verir). `searchable:true` → AidexaSelect (A-32) ile aranabilir; görünür düğme etiket metniyle adlandırılır, hata/açıklama görünür düğmeye de yazılır (`aria-invalid`, `aria-describedby`). |
| A-28 yardım | `helpKey:'form.alan'` (A-28 sözlüğü `AIDEXA_FIELD_HELP`; nokta yoksa `body[data-help-form]`) ya da `help:{t,e,r}`/metin verilirse etikete mevcut "?" düğmesi ve açılır penceresi eklenir (aynı `fh-*` işaretleme ve davranış; ad yalnız etiket metni, `aria-labelledby`). Açılır pencere alan sarmalının içindedir; alanla birlikte kaldırılır. Sözlük kaydı olsa bile `helpKey` verilmeden yardım eklenmez (otomatik A-28 taraması yalnız denetimi saran etiketlere uygulanır, değişmedi). |
| `fieldError(alanVeyaDenetim, ileti)` / `clearFieldError(…)` | İleti → `.ui-field-error` görünür, `aria-invalid=true`, hata kimliği `aria-describedby`'a eklenir (ipucundan sonra); boş ileti temizler. Kullanıcı değeri değiştirince hata kalkar (tarayıcı doğrulama hatası yalnız alan geçerli olunca). |
| `fieldErrors(form, {ad: ileti})` / `clearFieldErrors(form)` | Birden çok alan hatası (ör. sunucu doğrulaması); belge sırasında ilk hatalı alan odak alır. |
| `requiredNote(form)` | "Yalnız * işaretli alanlar zorunludur." notunu formun başına bir kez ekler (`TEXT.requiredNote`). |
| `bindForm` (genişletildi) | Mevcut davranış korunur (tek gönderim, `aria-busy`, meşgul metni, genel hata alanı). Ek: `.ui-field` denetimlerinde tarayıcı balonu yerine alanın yanında hata yazılır ve ilk geçersiz alan odak alır (zorunlu boş alan: `TEXT.required`; biçim hataları tarayıcının kendi iletisi). Diğer denetimlerde tarayıcı doğrulaması değişmez. Her yeni gönderimde önceki alan hataları temizlenir. `handler` `fields:{ad:ileti}` taşıyan hata fırlatırsa alanlara yazılır, ilk hatalı alan odak alır; hatanın iletisi yoksa genel "bağlantı" hatası gösterilmez. |

A-28 içindeki "?" düğmesi oluşturma kodu `helpButton()` yardımcısına ayrıldı; `addHelp` çıktısı ve davranışı aynıdır.

### Yeni merkezi değişkenler
Renk (mevcut fabrika görünümü, management.css):

| Değişken | Değer | Kaynak |
| --- | --- | --- |
| `--ui-row-line` | `#edf0f3` | `th,td` alt çizgisi (dekoratif ayraç) |
| `--ui-field-bg` | `#fbfcfd` | `input,select` zemini |
| `--ui-field-text` | `#25384d` | `input,select` metni |

Diğer renkler mevcut değişkenlerden: başlık hücresi `--ui-muted`, ipucu ve zorunlu notu `--ui-subtle-text`, `*` ve hata metni/sınırı `--ui-danger`, sıralama simgesi `--ui-blue`, alan sınırı `--ui-line`, tablo zemini `--ui-surface`, odak `--ui-focus` (3px). Tablo zemini `--ui-surface` olduğundan başlık rengi gri sayfa zemininde de beyaz üzerinde okunur.

### Fluent 2 ölçüleri (KAR-026)
Ortak bileşenlerin ölçüleri Fluent 2 (Fluent UI React v9) tokenlarından alınır. Renkler (KAR-018/023/024), odak rengi (temaya göre) ve yazı ailesi değişmez. Değişkenler yeni bloktadır (`ui-kit.css` sonu, ilk `:root` bloğu ve mevcut satırlar değişmedi).

| `--ui-*` | Değer | Fluent tokenı |
| --- | --- | --- |
| `--ui-font-size-200` / `--ui-line-height-200` | 12px / 16px | `fontSizeBase200` / `lineHeightBase200` (küçük, Caption1) |
| `--ui-font-size-300` / `--ui-line-height-300` | 14px / 20px | `fontSizeBase300` / `lineHeightBase300` (gövde, etiket, düğme, tablo, menü) |
| `--ui-font-size-400` / `--ui-line-height-400` | 16px / 22px | `fontSizeBase400` / `lineHeightBase400` (kart başlığı) |
| `--ui-font-size-500` / `--ui-line-height-500` | 20px / 28px | `fontSizeBase500` / `lineHeightBase500` (bölüm başlığı) |
| `--ui-font-size-600` / `--ui-line-height-600` | 24px / 32px | `fontSizeBase600` / `lineHeightBase600` (sayfa başlığı) |
| `--ui-font-size-700` / `--ui-line-height-700` | 28px / 36px | `fontSizeBase700` / `lineHeightBase700` (KPI) |
| `--ui-weight-regular` / `--ui-weight-semibold` | 400 / 600 | `fontWeightRegular` / `fontWeightSemibold` |
| `--ui-space-xxs` … `--ui-space-xxxl` | 2, 4, 6, 8, 10, 12, 16, 20, 24, 32px | `spacingHorizontalXXS`, `XS`, `SNudge`, `S`, `MNudge`, `M`, `L`, `XL`, `XXL`, `XXXL` (`--ui-space-s-nudge`, `--ui-space-m-nudge`) |
| `--ui-radius-s` / `-m` / `-l` / `-xl` | 2 / 4 / 6 / 8px | `borderRadiusSmall` / `Medium` / `Large` / `XLarge` (giriş ve düğme 4px, kart ve pencere 8px) |
| `--ui-control-s` / `-m` / `-l` | 24 / 32 / 40px | Button/Input `size` small / medium / large (bileşenler medium 32px kullanır) |
| `--ui-shadow-2` … `--ui-shadow-64` | Fluent açık tema değerleri | `shadow2`, `shadow4`, `shadow8`, `shadow16`, `shadow28`, `shadow64` |
| `--ui-row-height` | 44px | DataGrid orta satır yüksekliği |

Uygulanan yerler:
- Tablo (DataGrid görünümü): satır 44px, hücre dolgusu `0 8px`, 1px alt çizgi, dikey ortalı; gövde 14/20, başlık 14/20 600; başlık-caption arası 8px; işlem düğmeleri arası 6px.
- Form alanı (Field, orta): etiket üstte 14/20 400, etiket-denetim arası 4px; giriş/seçim/aranabilir seçim 32px yükseklik, 4px köşe, yatay dolgu 10px; metin alanı en az 64px; zorunlu `*` `--ui-danger`; ipucu, hata ve zorunlu notu Caption1 12/16 400; alanlar arası 16px.
- Kart, KPI, sayfa ve bölüm başlığı değişkenleri tanımlıdır, ancak bu dilimde kullanılmaz (kart/KPI yeniden biçimlendirme karar bekliyor; ilk dilim bileşenleri değişmedi).
- Bu ölçüler yalnız `:where()` varsayılanlarıdır: modül CSS'i aynı öğeye kural koyarsa (ör. management.css `input{padding:10px}`, `label{font-size:13px}`) modül geçerlidir. Modüller ortak bileşene taşınırken bu kurallar kaldırılınca Fluent ölçüleri devreye girer.
- KAR-020 tipografi eşlemesi: 3 yeni `font-size` kullanımı (`var(--ui-font-size-300)` ×2, `var(--ui-font-size-200)`) `typography-role-map.json` → `main_yeni_kullanimlar` listesine eklendi (377 kapsamı dışında).

### Kontrast (WCAG 2.1, hesaplanan)
| Çift | Oran | Eşik |
| --- | --- | --- |
| Başlık hücresi `#66778a` / `#fff` | 4,59:1 | 4,5 ✓ |
| Hücre metni `#34475d` / `#fff` | 9,52:1 | 4,5 ✓ |
| Alan metni `#25384d` / `#fbfcfd` | 11,67:1 | 4,5 ✓ |
| İpucu ve not `#4a5d73` / `#fff` (gri `#f3f5f7` zeminde 6,1:1) | 6,76:1 | 4,5 ✓ |
| `*` ve hata metni `#9b4355` / `#fff` | 6,31:1 | 4,5 ✓ |
| Hatalı alan sınırı `#9b4355` / `#fbfcfd` | 6,14:1 | 3 ✓ |
| Sıralama simgesi ve üzerine gelme `#3e6fa9` / `#fff` | 5,18:1 | 3 (simge) / 4,5 ✓ |
| Odak halkası `--ui-focus-strong #3c6da8` / `#fff` (yalnız tablo ve form alanı) | 5,32:1 | 3 ✓ |
| Alan alt sınırı `--ui-field-line-strong #66778a` / `#fbfcfd` | 4,47:1 | 3 ✓ |
| Alan üst/yan sınırları `#cbd4de` / `#fbfcfd` | 1,46:1 | süs (Fluent `colorNeutralStroke1` gibi; erişilebilir sınır alt kenardır) |

Kontrast kararları (17.12.2026, CC-1):
- Odak rengi KAR-024'e göre açık temada `#3c6da8`dır. Tablo ve form alanı bunu yeni `--ui-focus-strong` değişkeniyle kullanır. Mevcut ekranların `--ui-focus #8ab4ec` değeri (2,14:1) bu PR'da değişmez; modül ekranları ortak bileşene taşındıkça KAR-026'ya göre ekran görüntüsü kanıtıyla değişir. Gece temasında odak `#8ab4ec` olur (KAR-024; tema bağlantısı DS-07 ile).
- Alan sınırı KAR-026'ya göre Fluent 2 Input deseniyle çözülür: üst ve yan kenar açık çizgi, alt kenar erişilebilir koyu çizgi (`colorNeutralStrokeAccessible` karşılığı `--ui-field-line-strong #66778a`; mevcut `--ui-muted` değeri, yeni renk eklenmedi).

### Türkçe metinler (KAR-021)
- Uygulanan (kararlı): `TEXT.requiredNote` "Yalnız * işaretli alanlar zorunludur."
- Karar bekliyor (`PENDING` listesinde): `TEXT.required` "Bu alan zorunludur." (zorunlu alan boş bırakılınca alanın yanındaki ileti).
- Tablo yeni metin eklemez: boş/yükleniyor/hata/tekrar dene ilk dilimdeki `TEXT` değerleridir (onlar da karar bekliyor). Tablo başlığı, sütun adları, boş durum metni ve seçim yer tutucusu çağıran modülden gelir.

### Test
- `tests/test_ui_kit_table_form_browser.py` (gerçek dosyalar, CSP altında): Fluent ölçüleri (44px satır, 0 8px hücre, 14/20 ve 600 başlık; 14/20 400 etiket, 4px aralık, 32px ve 4px köşe denetim, 12/16 ipucu/hata/not), caption/scope, Türkçe ve sayısal sıralama (Enter/Space, `aria-sort`, odak), sunucu tarafı sıralama (meşgul, çift tıklama, `false`), kaydırma bölgesi (sekme sırası, gizli caption ile ad, ok tuşuyla kaydırma, taşma bitince çıkış), boş/yükleniyor/hata/temizle, işlem sütunu; etiket bağı ve erişilebilir ad, `*` ve not, ipucu/hata `aria-describedby`, `aria-invalid`, gönderimde ilk geçersiz alana odak (AidexaSelect dahil), biçim hatası, sunucu alan hataları, çift gönderim, A-28 "?" yardımı (Esc, odak dönüşü), onay kutusu, odak halkası, kontrast hesapları; sınıfsız tablo/etiketin ve otomatik A-28 yardımının değişmediği.
- Yerel sonuç: 36 tarayıcı testi modülü (yeni test dahil) ve `tests/test_self_leave_ui.py` PASS. `python -m unittest discover -s tests`: 515 test, 0 FAIL; 13 ERROR ve 174 SKIP main ile birebir aynı (yerel ortamda eksik PIL/psycopg/PostgreSQL bağımlılıkları; bu değişiklikten bağımsız).
- Görünür değişiklik yok kanıtı: tüm tarayıcı testlerinin ekran görüntüleri ve kapanış anındaki her sayfa tam sayfa olarak eski (main) ve yeni ui-kit ile alındı (43 görüntü). 29'u bayt bayt aynı; farklı 14 görüntünün hepsi main'in iki ayrı çalıştırması arasında da değişen bölgelerdir (saat/zaman metni, imleç, odak animasyonu). Belirleyici farkı olan iki görüntü üçer kez yeniden çalıştırıldı: yeni sürümün her görüntüsü main çalıştırmalarından biriyle piksel piksel aynı.

## Kalan (sonraki dilimler)
- Modüllerin kendi düğme, onay (`window.confirm`), sayfalama, durum, tablo ve form kodlarının ortak bileşene taşınması (modül modül, ekran görüntüsü eşitliğiyle).
- Kart/KPI yeniden biçimlendirme (karar bekliyor; Fluent ölçü değişkenleri hazır) ve grafik bileşeni (palet kodlaması bekleniyor).
- İlk dilim bileşenlerinin (düğme, onay penceresi, sayfalama, KPI) Fluent ölçülerine geçirilmesi (32px düğme, 4px/8px köşe; bu PR'da değişmedi).
- Mevcut ekranlardaki `--ui-focus #8ab4ec` (2,14:1) ve alan sınırları: modül taşımasıyla `--ui-focus-strong` ve Fluent alt kenarına geçer (KAR-024/026).
- KAR-021 bekleyen metinler (`PENDING`) kapanınca yalnız `TEXT`/`ACTIONS` tabloları güncellenir.
- `--ui-*` değişkenlerinin `--aidx-*` tokenlarına bağlanması (CC-1 token dosyaları ve KAR-018 kararıyla birlikte).
