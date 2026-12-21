# AIDEXA CORE — Ortak ajan başlangıcı

## DEĞİŞTİRİLEMEZ KURAL — yalnız canlı sunucu (kullanıcı kararı, 17.12.2026)

1. İzole veya test konteyneri, ağı, veritabanı ya da ortamı olmayacak; yenisi kurulmaz ve önerilmez.
2. Sunucudaki tüm işlemler, testler ve kontroller yalnız gerçek canlı sunucuda yapılır.
3. Bu kuralı yalnız kullanıcı değiştirebilir. Bu depoda veya Linear'da izole/test ortamı isteyen eski ifadelerle çelişirse bu kural esastır.
4. GitHub CI testleri sürer; sunucuda ortam kurmaz.
5. Bu kural canlıda değişiklik izni değildir. Kurulum, migration, veri yazma/silme ve yeniden başlatma öncesinde yedek alınır ve geri dönüş yolu belirlenir; onay kuralı CLAUDE.md'deki 19.12.2026 nihai karardır (birleştirme ve canlıya alma otomatik; veri silen/geri dönüşsüz migration, canlı veri silme, Keycloak, Nginx ve alan adı/hosting değişiklikleri işleme özel kullanıcı onayı ister). Veri silen veya şema sıfırlayan otomatik testler canlı veritabanına yöneltilmez. Ekran görüntüsü ve raporlara gerçek kişisel veri girmez.

## Zorunlu başlangıç mekanizması (EXA-65 / 11, 16.12.2026)

Bu bölüm her oturumun ilk adımıdır ve aşağıdaki genel başlangıç hükümlerinden önce gelir.

1. Öncelik sırası: (a) kullanıcının bu oturumdaki açık talimatı; (b) Merkezi İş Listesinde aktif işaretli kayıt ve bağlı EXA görevi; (c) Claude Code kanalındaki açık, bağımlılığı tamam ve onaylı görev; (d) sohbet geçmişi yalnızca başvuru kaynağıdır, görev kaynağı olamaz.
2. Geçersiz kural: her sohbetin kendi iş listesini tutması (04.11.2026 kuralı) geçersizdir. Tek iş listesi Merkezi İş Listesi'dir ve AIDEXA CORE işleri tek EXA görev kayıtlarında izlenir.
3. "Devam", "kaldığımız yerden", "tamam" gibi görev kimliği içermeyen komutlar tek başına görev değildir. Aktif EXA kimliği, kanal ve sıradaki tek adım belirlenip oturum başında yazılır. Birden fazla aday varsa kullanıcıya tek soru sorulur; seçim olmadan başka işe geçilmez.
4. Belge veya görev listesindeki güncelleme zamanı, liste konumu ve son sohbet öncelik sinyali değildir.
5. Kanal, yetki ve bağımlılık kontrolü: görevin kanal etiketi, sorumlu rolü, bağımlılığı ve yetkisi doğrulanmadan iş başlatılmaz. Kanal etiketi uygulama yetkisi değildir. Başka kanalın etiketli görevi Claude Code tarafından başlatılmaz; yalnız okunur ve devir notu olarak raporlanır.
6. Başlangıç çıktısında zorunlu satırlar: aktif EXA; kaynak (belge adı ve güncelleme zamanı); kanal; sıradaki tek adım; engel ve onay.
7. Kaynak okunamazsa, yetki belirsizse veya görev kimliği doğrulanamazsa iş yapılmaz; durum ilgili Linear göreve ve kullanıcıya bildirilir.

Bu bölüm kendi başına kodlama, commit, push, merge, sunucu veya ürün geliştirme izni vermez.

### Genel başlangıç

Her AIDEXA oturumunda önce [Merkezi Koordinasyon](https://linear.app/taylankasimbasoglu/document/merkezi-koordinasyon-023035fd95e5), [yürürlükteki tek protokol](https://linear.app/taylankasimbasoglu/issue/EXA-65#comment-24671d83-d34d-480d-9ed2-b1838485029d), [Merkezi Karar Yönetimi](https://linear.app/taylankasimbasoglu/document/merkezi-karar-yonetimi-current-2eb76d0581e4), [Merkezi İş Listesi](https://linear.app/taylankasimbasoglu/document/proje-calismalari-is-listesi-ve-gorev-takibi-12a6ed1bc5c0) ve ilgili görevin güncel kaynak, kapsam, kanal, bağımlılık, izin ve son devir bilgilerini kontrol et. Güncel kullanıcı kararı önceki çelişen talimatların yerine geçer; doğrulanamayan ilgili engeli bildir. Değişmeyen kanıtları yeniden üretme.

Kullanıcının kesin kararını ve uygulanabilir talebini aynı turda ilgili merkezi belge ve tekil Linear göreviyle eşleştir; kaydı doğrula, bağlantıyı ver, başarısız kaydı gizleme. Tek merkezi görev listesi ve Claude Code kanalı kullanılır. Claude analiz/tasarım/teknik uygulama/test/yetkili yayın. Bağımsız kabul: işi yapmamış ayrı bir Claude denetçisi. Nihai karar ve yayın yetkisi kullanıcıda. Kanal etiketi uygulama yetkisi değildir. Bağımsız işler paralel, bağımlı işler sıralı. Kullanıcı onaylı kapsamda çalış; özel izinleri, A+ şartlarını ve canlı yayın yetkisini merkezi protokolden uygula. Ürün işi yalnız mevcut ana çalışma programında izinli aşamada başlar.

Kod işi için mevcut görev dalını kullan veya yetkili başlangıçta EXA kimlikli tek dal aç. Mevcut özellik, referans UI, logo, uygulanmış migration, veri, çalışan hizmetler ve geçmiş kanıtları koru. Gerekli etki bazlı test ve CI, aynı SHA bağımsız kabul, CLAUDE.md 19.12.2026 nihai kararına göre otomatik merge (testler GitHub'da otomatik çalışır, yeşil PR'ı ana sohbet birleştirir, canlıya almayı sunucudaki Claude yapar; A-110 madde 6, 21.12.2026) ve otomatik canlı yayın; canlı doğrulama ve geri dönüş. Tek canlı sistem esas; riskli testlerde gerçek veri kullanılmaz. Sır/parola/token/kişisel veri rapora yazılmaz; yetki aşılmaz. Sonuç, kanıt bağlantısı, gerçek engel ve sıradaki işlem ilgili Linear göreve yazılır. Bu dosya kendi başına kodlama, commit, push, merge veya dağıtım izni vermez.
