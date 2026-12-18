# DS-03 / EXA-60 — Ortak bileşen kütüphanesi (ilk dilim)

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
- Zorunlu alan "*" işareti ve "Yalnız * işaretli alanlar zorunludur." notu bu dilimde yok (form alanı bileşeniyle birlikte gelecek).

## Test
- `tests/test_ui_kit_components_browser.py`: gerçek dosyalar, CSP altında; eylemler, çift gönderim, onay penceresi (klavye), yetki, form, durumlar, sayfalama, KPI, fabrika değişkenleri ve A-31 korunumu.
- Mevcut tüm tarayıcı testleri yerelde PASS. Modül ekranlarında eski ve yeni ui-kit ile tam sayfa ekran görüntüsü karşılaştırması: belirleyici sayfalarda fark yok.

## Kalan (sonraki dilimler)
- Modüllerin kendi düğme, onay (`window.confirm`), sayfalama ve durum kodlarının ortak bileşene taşınması (modül modül, ekran görüntüsü eşitliğiyle).
- Tablo, form alanı, kart ve grafik için ortak bileşenler.
- `--ui-*` değişkenlerinin `--aidx-*` tokenlarına bağlanması (CC-1 token dosyaları ve KAR-018 kararıyla birlikte).
