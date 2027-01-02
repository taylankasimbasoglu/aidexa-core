# Dokümantasyon Yönetimi: kurulum ve geri dönüş (EXA-16, 1. aşama)

Sır, parola, sunucu adresi ve kişisel veri rapora yazılmaz. Bu sürüm oda, dolap, klasör, yetki ve talep ekranlarını getirir; doküman yükleme yoktur. **Bu sürümde yalnız 1. ve 2. adım yapılır; modül kapalı kalır. 3. adım (açma), sonraki aşamalar bitip kullanıcı EXA-16'da modülü açma onayını yazınca yapılır. A-292'nin "Canlıya çıkış şartı: tamam" yorumu birleştirme ve kapalı kurulum içindir, açma onayı değildir.** Keycloak, Nginx ya da veri silme gerektiren bir iş çıkarsa durulur, ayrı onay istenir.

## Neyi etkiler

- Veritabanına `dokumantasyon_` ile başlayan yeni tablolar eklenir (`103_dokumantasyon.sql`). Var olan tablo ve veri değişmez. Yalnız 16 doküman tipi hazır gelir; kişi, oda, dolap ya da yetki yazılmaz.
- `AIDEXA_DOKUMANTASYON_ACIK=1` verilmedikçe Kalite'nin sayfaları ve menüsü eskisi gibi kalır, `/panel/people-v1/dokumantasyon` uçları 404 döner.
- Açılınca `/kalite` ve alt adresleri bu modülü gösterir, `/dokumantasyon` (MOD-06.04) `/kalite/dokumanlar` adresine yönlenir ve menüden kalkar (DOC-K20). Kalite'nin "Süreçler" ve "Denetimler" boş sayfaları menüde görünmez.
- İnsan Kaynakları'ndaki bugünkü Doküman Yönetimi ekranı ve dosyaları değişmez; taşıma sonraki aşamadadır (DOC-K29).
- Nginx ve Keycloak değişmez. Sayfa, var olan `access-quality-management` rolünü kullanır. Bu rolü olmayan kişi talep ve onay işini `/benim-sayfam?ekran=dokumanlar` adresinde yapar, kütüphaneyi görmez.
- Kişi, birim, yönetici, izin ve vekâlet İnsan Kaynakları kayıtlarından okunur, oraya yazılmaz.
- Bildirim ziline "Dokümantasyon Yönetimi" grubu eklenir. E-posta gönderilmez.

## 1. Ön kontrol ve yedek

1. Zorunlu kontroller yeşil. `schema_migrations` içinde `103` ile başlayan kayıt yok; aynı numara `main`'de başka işe verildiyse önce numara değişir.
2. İnsan Kaynakları'nda Genel Müdürlük biriminin yöneticisi tanımlı mı bakılır; değilse talepler genel müdür adımında bekler. Sonuç "var/yok" olarak yazılır, kişi adı yazılmaz.
3. Portal veritabanının tam yedeği, çalışan imajın etiketi, ortam dosyası ve konteyner tanımı alınır.

## 2. Portal ve veritabanı (modül kapalı)

Portal imajı main commit'inden derlenir. `migrate.py` sahip hesabıyla bir kez çalışır; `Applied 103_dokumantasyon.sql` ve `Migration transaction committed` yazmalı. Portal yeni imajla başlar. Denetim: `/saglik` ve `/giris` 200, `/app/VERSION` = sha7, günlükte hata yok, Kalite menüsü eskisi gibi.

## 3. Modülü açma

Portal ortamına `AIDEXA_DOKUMANTASYON_ACIK=1` eklenir, konteyner aynı imajla **yeniden oluşturulur** (`docker restart` yetmez).

| Kontrol | Beklenen |
| -- | -- |
| `/kalite/dokumanlar`, giriş yapmadan | `/giris` adresine yönlenir |
| `/panel/people-v1/dokumantasyon`, giriş yapmadan | 401; 404 ise modül açılmamıştır |
| `access-quality-management` rolü olan portal yöneticisiyle `/kalite/dokumanlar` | Dokümantasyon Yönetimi, Genel Durum; kayıt yok |
| Kalite rolü olmayan kişiyle `/kalite/dokumanlar` | 403 |
| `/dokumantasyon` | `/kalite/dokumanlar` adresine yönlenir |
| `/benim-sayfam` | Eskisi gibi |

Canlıya deneme kaydı yazılmaz. İlk iş: portal yöneticisi `Ayarlar ve Tanımlar › Görevliler ve onay vekilleri` sekmesinde doküman yöneticisini seçer; odaları ve dolapları o açar, yetkileri birim yöneticileri verir. **Doküman yöneticisinin ve dolap yetkisi verilen yöneticilerin `access-quality-management` rolü olmalıdır;** yoksa sayfa 403 verir. Rol ekleme Keycloak işidir, kullanıcıya ayrıca sorulur. Doküman yöneticisi izindeyken oda ve dolabı portal yöneticisi açar.

## Geri dönüş

1. **Modülü kapat:** `AIDEXA_DOKUMANTASYON_ACIK` kaldırılır, konteyner aynı imajla yeniden oluşturulur. Kayıtlar durur. Çoğu sorunda bu yeter.
2. **Portal:** önceki imaj etiketiyle başlatılır; eski sürüm `dokumantasyon_` tablolarını okumaz.
3. **Veritabanı:** yeni tablolar yerinde bırakılır. Tabloları silmek ya da yedekten dönmek yalnız kullanıcının ayrı onayıyla yapılır.
