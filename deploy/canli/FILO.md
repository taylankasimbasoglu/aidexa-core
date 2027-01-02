# Araç ve Filo: kurulum ve geri dönüş (EXA-144)

Sır, parola, sunucu adresi ve kişisel veri rapora yazılmaz. **Modülün kurulumdan sonra açılması onaylıdır (3. adım; kullanıcı kararı, 01.01.2027 20:28, FLO-K28). E-posta gönderimini açmak (4. adım) için kullanıcının ayrı onayı gerekir.**

## Neyi etkiler

- Veritabanına `filo_` ile başlayan yeni tablolar eklenir (`096_filo.sql`). Var olan tablo ve veri değişmez.
- **Girişsiz telefon formu (kullanıcı kararı, 31.12.2026):** `/filo?telefon=` oturum yokken giriş sayfası yerine telefon formunu açar. Personel bir kez kaydolur, filo sorumlusu İnsan Kaynakları kaydıyla eşleştirip onaylar. Onaylı telefon `__Host-aidexa-telefon` çereziyle tanınır (sunucuda yalnız özeti durur) ve yalnız görev formu, yakıt fişi, araç arızası, kaza bildirimi ve bunların fotoğrafını gönderir. Uçlar `/panel/people-v1/filo/telefon` altındadır; modül kapalıyken yoktur.
- `AIDEXA_FILO_ACIK=1` verilmedikçe `/filo` eski boş sayfayı gösterir, uçlar 404 döner.
- Nginx ve Keycloak değişmez. `/filo` canlıda zaten tanımlıdır; bütün menüler bu sayfanın içindedir. Panel, var olan `access-fleet-management` rolünü kullanır. Sürüş yetkisi pasif olmayan kaydı ya da açık filo işi olan personel rolsüz de yalnız sürücü ekranını açar.
- Zimmet Paneli'nde araca verilen demirbaş plakasıyla görünür. Araca yeni zimmet yalnız `/filo` ekranından yapılır.

## 1. Ön kontrol ve yedek

1. Zorunlu kontroller yeşil. `schema_migrations` içinde `096` ile başlayan kayıt yok; aynı numara `main`'de başka işe verildiyse önce numara değişir.
2. Fotoğraf ve belge için `AIDEXA_HASSAS_ANAHTAR_DOSYASI` kurulu ([HASSAS-ANAHTAR.md](HASSAS-ANAHTAR.md)). Yoksa modül çalışır, yalnız dosya eklenemez. **Var olan anahtar değiştirilmez.**
3. Rol düzeyi denetlenir: filo sorumlusu için `arac-kayitlari` 2, servis onaylayan için `bakim` 3 gerekir. **Yetki düzeni etkin değilse `access-fleet-management` rolünü taşıyan herkes hem filo sorumlusu hem onaylayan olur.** Bu rolü kimlerin taşıdığı açılıştan önce sayı olarak rapora yazılır, kullanıcı onaylar; kişi adı yazılmaz.
4. Portal veritabanının tam yedeği, çalışan imajın etiketi, ortam dosyası ve konteyner tanımı alınır.

## 2. Portal ve veritabanı (modül kapalı)

Portal imajı main commit'inden derlenir. `migrate.py` sahip hesabıyla bir kez çalışır; `Applied 096_filo.sql` ve `Migration transaction committed` yazmalı. **Migration yeni imajdan önce çalışır:** Zimmet Paneli, Benim Sayfam ve işten ayrılış, modül kapalıyken de `filo_` tablolarını okur. Portal yeni imajla başlar. Denetim: `/saglik` ve `/giris` 200, `/app/VERSION` = sha7, günlükte hata yok, menü eskisi gibi.

## 3. Modülü açma

2. adımın denetimleri geçince, 1. adımdaki rol denetimi de tamamsa ayrıca sorulmadan yapılır.

Portal ortamına `AIDEXA_FILO_ACIK=1` eklenir, konteyner aynı imajla **yeniden oluşturulur** (`docker restart` yetmez).

| Kontrol | Beklenen |
| -- | -- |
| `/filo`, giriş yapmadan | `/giris/baslat?next=/filo` adresine yönlenir, girişten sonra `/filo` açılır |
| `access-fleet-management` rolü olan kişiyle `/filo` | Araç ve Filo ekranı, araç listesi boş |
| Rolü ve sürüş yetkisi olmayan kişiyle `/filo` | 403 |
| `/filo?telefon=`, giriş yapmadan | Telefon kayıt formu; `/panel/people-v1/filo/telefon` 200. Nginx geçirmezse değişiklik için kullanıcıdan ayrı onay istenir |
| `/portal-v127/filo/uygulama.webmanifest`, `simge-192.png`, `simge-512.png`, giriş yapmadan | 200; telefonun ana ekranına eklenen simge formu uygulama gibi açar (FLO-K30) |
| Tek telefon formu (FLO-K31) | `migrate.py` çıktısında `Applied 102_filo_ariza_firma.sql`; onaylı telefonda Kilometre, Yakıt alımı ve Araç arızası işaretlenir, Bina Tesis bölümü görünür ama basılamaz. Migration yalnız servis kaydındaki firma zorunluluğunu servise teslime kadar kaldırır, veri değiştirmez; önceki imaja dönülürse geri almak gerekmez |
| `/filo/arac-kayitlari`, `/filo/bakim`, `/filo/gider` | Yeni modül; eski sayfa hiçbirinde görünmez |

Canlıya deneme aracı yazılmaz. İlk iş: `Ayarlar ve Tanımlar › Hatırlatmalar` ekranında filo sorumlusu ve servis onaylayan seçilir. İlk kayıtlar `Excel'den aktar › Şablonu indir` ile girilebilir.

Kontroller geçince **Neler Yeni** kaydı `/yenilikler/yonetim` ekranından yayımlanır. Metin Linear'da EXA-148'dedir; yönetim hesabı gerektiği için kullanıcı yayımlar ya da ana sohbet onun oturumunda yapar.

## 4. E-posta

Gönderici adresini kullanıcı belirler. Parola yalnız sunucudaki dosyaya yazılır (izin `400` veya `600`), sohbete, depoya ya da Linear'a yazılmaz.

| Değişken | Anlamı |
| -- | -- |
| `AIDEXA_FILO_EPOSTA_ACIK` | `1` olunca e-posta gider |
| `AIDEXA_EPOSTA_SUNUCU`, `AIDEXA_EPOSTA_PORT` | SMTP sunucusu; 587 (STARTTLS) veya 465 (TLS) |
| `AIDEXA_EPOSTA_KULLANICI`, `AIDEXA_EPOSTA_GONDEREN` | Oturum adı ve gönderici adresi |
| `AIDEXA_EPOSTA_PAROLA_DOSYASI` | Parola dosyasının konteyner içindeki yolu |

Portal konteynerinin bu sunucuya dışarı çıkışı olmalıdır. Hatırlatmayı portal kendisi üretir (her gün 08.00'den sonra); ayrı zamanlayıcı gerekmez. E-posta kapalıyken panel bildirimleri çalışır. Alıcılar İnsan Kaynakları'ndaki iş e-postalarıdır.

## Geri dönüş

1. **Modülü kapat:** `AIDEXA_FILO_ACIK` kaldırılır, konteyner aynı imajla yeniden oluşturulur. Kayıtlar durur. Çoğu sorunda bu yeter.
2. **Portal:** önceki imaj etiketiyle başlatılır. Araca demirbaş verildiyse eski Zimmet Paneli o kaydı kişisiz gösterir ve değiştiremeyebilir; bu nedenle önce 1. adım denenir.
3. **Veritabanı:** yeni tablolar yerinde bırakılır. Tabloları silmek ya da yedekten dönmek yalnız kullanıcının ayrı onayıyla yapılır.
