# Belge Koçan Yönetimi: kurulum ve geri dönüş (EXA-114)

Sır, parola, sunucu adresi ve kişisel veri rapora yazılmaz. **Beş aşamanın hepsi yazıldı (kullanıcı kararı, 02.01.2027: tek seferde). Modül, ekranlar onaylanınca kullanıcının yeni onayıyla açılır (K-98).** O güne kadar `AIDEXA_BELGE_KOCAN_VERI_ACIK` ortama eklenmez. Keycloak, Nginx ya da veri silme gerektiren bir iş çıkarsa durulur, ayrı onay istenir.

## Neyi etkiler

- Veritabanına `bky_` ile başlayan yeni tablolar eklenir (`101_belge_kocan.sql`). Var olan tablo ve veri değişmez. Yalnız altı belge türü hazır gelir; kişi, depo, rol ya da koçan yazılmaz.
- `AIDEXA_BELGE_KOCAN_VERI_ACIK=1` verilmedikçe `/belge-kocan` bugünkü gibi davranır, `/panel/people-v1/belge-kocan` uçları 404 döner, ana sayfaya bildirim gelmez.
- `AIDEXA_BELGE_KOCAN_ACIK` örnek verili prototipin eski anahtarıdır; canlıda kapalı kalır. İki anahtar birlikte açıksa gerçek kayıtlı ekranlar geçerlidir.
- Saatlik hatırlatma işi (`aidexa_people.calendar_worker`, var olan zamanlayıcı) anahtar açıkken geciken onayları, iade gününü ve günlük çelişki taramasını da yapar; yeni zamanlayıcı kurulmaz. E-posta gönderilmez (K-99).
- Nginx ve Keycloak değişmez. Panel, var olan `access-serial-document-control` rolünü kullanır.
- Kişi, birim ve sicil İnsan Kaynakları kayıtlarından okunur, oraya yazılmaz.
- Arşiv Yönetimi'nin Excel, pencere ve arama kodu ortak dosyalara (`xlsx.js`, `soru.js`, `arama.js`) ayrıldı; Arşiv ekranları aynı davranır.

## Kurulum (modül kapalı)

1. `schema_migrations` içinde `101` ile başlayan kayıt yok. Portal veritabanının tam yedeği, çalışan imajın etiketi, ortam dosyası ve konteyner tanımı alınır.
2. Portal imajı main commit'inden derlenir. `migrate.py` sahip hesabıyla bir kez çalışır; `Applied 101_belge_kocan.sql` ve `Migration transaction committed` yazmalı. Portal yeni imajla başlar.
3. Denetim: `/saglik` ve `/giris` 200, `/app/VERSION` = sha7, günlükte hata yok; `/panel/people-v1/belge-kocan` girişsiz 404; `/arsiv` girişsiz `/giris` adresine yönlenir.

## Açma (ayrı onayla)

Ortama `AIDEXA_BELGE_KOCAN_VERI_ACIK=1` eklenir, konteyner aynı imajla **yeniden oluşturulur**. `/belge-kocan` girişsiz `/giris` adresine yönlenir, `/panel/people-v1/belge-kocan` girişsiz 401 döner. Portal yöneticisi kendiliğinden Admin'dir; ilk iş `Tanımlar` ekranında belge sahipleri, depolar ve roller girilir, sonra eldeki koçanlar `Excel'den aktar` ile alınır. Canlıya deneme kaydı yazılmaz.

## Geri dönüş

Anahtar kaldırılır, konteyner yeniden oluşturulur; kayıtlar durur. Gerekirse önceki imaj başlatılır; eski sürüm `bky_` tablolarını okumaz. Tablo silmek ya da yedekten dönmek yalnız kullanıcının ayrı onayıyla yapılır.
