# Arşiv Yönetimi: kurulum ve geri dönüş (EXA-151)

Sır, parola, sunucu adresi ve kişisel veri rapora yazılmaz. **Modülü `/arsiv` adresinde açma onayını kullanıcı 01.01.2027'de verdi (ARS-K42).** Keycloak, Nginx ya da veri silme gerektiren bir iş çıkarsa durulur, ayrı onay istenir.

## Neyi etkiler

- Veritabanına `arsiv_` ile başlayan yeni tablolar eklenir (`099_arsiv.sql`). Var olan tablo ve veri değişmez. Yalnız belge türü ve "Klasör" tanımı hazır gelir; kişi, depo, raf ya da belge yazılmaz.
- `AIDEXA_ARSIV_ACIK=1` verilmedikçe `/arsiv` eski boş sayfayı gösterir, `/panel/people-v1/arsiv` uçları 404 döner.
- Nginx ve Keycloak değişmez. `/arsiv` canlıda zaten tanımlıdır (01.01.2027'de girişsiz istek `/giris` adresine yönlendi). Bütün ekranlar bu sayfanın içindedir. Panel, var olan `access-corporate-archive` rolünü kullanır.
- Kişi, birim, unvan, izin ve vekâlet İnsan Kaynakları kayıtlarından okunur, oraya yazılmaz.
- Ana sayfa bildirimlerine "Arşiv Yönetimi" grubu eklenir. E-posta gönderilmez.
- Belge Koçan Yönetimi'ne bağlı değildir. Seriler `Excel'den aktar` ya da `Elle seri ekle` ile girilir.

## 1. Ön kontrol ve yedek

1. Zorunlu kontroller yeşil. `schema_migrations` içinde `099` ile başlayan kayıt yok; aynı numara `main`'de başka işe verildiyse önce numara değişir.
2. Portal yöneticisi modülde kendiliğinden Admin'dir; diğer arşiv rollerini o verir. `access-corporate-archive` rolünü kaç kişinin taşıdığı sayı olarak rapora yazılır, kişi adı yazılmaz. Modülde rolü olmayan kişi kayıt göremez.
3. Portal veritabanının tam yedeği, çalışan imajın etiketi, ortam dosyası ve konteyner tanımı alınır.

## 2. Portal ve veritabanı (modül kapalı)

Portal imajı main commit'inden derlenir. `migrate.py` sahip hesabıyla bir kez çalışır; `Applied 099_arsiv.sql` ve `Migration transaction committed` yazmalı. Portal yeni imajla başlar. Denetim: `/saglik` ve `/giris` 200, `/app/VERSION` = sha7, günlükte hata yok, menü eskisi gibi.

## 3. Modülü açma

Portal ortamına `AIDEXA_ARSIV_ACIK=1` eklenir, konteyner aynı imajla **yeniden oluşturulur** (`docker restart` yetmez).

| Kontrol | Beklenen |
| -- | -- |
| `/arsiv`, giriş yapmadan | `/giris` adresine yönlenir |
| `/panel/people-v1/arsiv`, giriş yapmadan | 401; 404 ise modül açılmamıştır |
| `access-corporate-archive` rolü olan portal yöneticisiyle `/arsiv` | Arşiv Yönetimi, Genel Durum; kayıt yok |
| Rolü olmayan kişiyle `/arsiv` | 403 |
| `/arsiv/arsiv-kayitlari`, `/arsiv/siniflandirma`, `/arsiv/arama` | Yeni modül; eski sayfa hiçbirinde görünmez |

Canlıya deneme kaydı yazılmaz. İlk iş: `Ayarlar ve Tanımlar › Kullanıcılar ve birimler` ekranında arşiv rolleri verilir, `Depo, oda ve raf tanımları` ve `Belge türleri ve kapasite` doldurulur. Saklama süreleri kurumdan gelince `Dönem ve saklama` ekranına girilir; süresi olmayan tür imha listesine düşmez.

Kontroller geçince **Neler Yeni** kaydı `/yenilikler/yonetim` ekranından yayımlanır. Yönetim hesabı gerektiği için kullanıcı yayımlar ya da ana sohbet onun oturumunda yapar.

## Geri dönüş

1. **Modülü kapat:** `AIDEXA_ARSIV_ACIK` kaldırılır, konteyner aynı imajla yeniden oluşturulur. Kayıtlar durur. Çoğu sorunda bu yeter.
2. **Portal:** önceki imaj etiketiyle başlatılır; eski sürüm `arsiv_` tablolarını okumaz.
3. **Veritabanı:** yeni tablolar yerinde bırakılır. Tabloları silmek ya da yedekten dönmek yalnız kullanıcının ayrı onayıyla yapılır.
