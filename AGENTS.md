# AIDEXA CORE — Ortak ajan başlangıcı

## DEĞİŞTİRİLEMEZ KURAL — yalnız canlı sunucu (kullanıcı kararı, 17.12.2026)

1. İzole veya test konteyneri, ağı, veritabanı ya da ortamı olmayacak; yenisi kurulmaz ve önerilmez.
2. Sunucudaki tüm işlemler, testler ve kontroller yalnız gerçek canlı sunucuda yapılır.
3. Bu kuralı yalnız kullanıcı değiştirebilir. Bu depoda veya Linear'da izole/test ortamı isteyen eski ifadelerle çelişirse bu kural esastır.
4. GitHub CI testleri sürer; sunucuda ortam kurmaz.
5. Bu kural canlıda değişiklik izni değildir. Kurulum, migration, veri yazma/silme ve yeniden başlatma öncesinde yedek alınır ve geri dönüş yolu belirlenir; onay kuralı CLAUDE.md'deki 19.12.2026 nihai karardır (birleştirme ve canlıya alma otomatik; veri silen/geri dönüşsüz migration, canlı veri silme, Keycloak, Nginx ve alan adı/hosting değişiklikleri işleme özel kullanıcı onayı ister). Veri silen veya şema sıfırlayan otomatik testler canlı veritabanına yöneltilmez. Ekran görüntüsü ve raporlara gerçek kişisel veri girmez.

## DEĞİŞTİRİLEMEZ KURAL — önce Linear'a kayıt, sonra kodlama (kullanıcı kararı, 31.12.2026, A-291)

Hangi sohbette olursa olsun geçerlidir. Amaç: sohbet silinse bile işin tamamı, prototip dahil, Linear'dan geri alınabilsin.

1. **Kapı:** Kodlamaya veya sunucuya aktarıma geçmeden önce şu dört parça Linear'da olmalıdır:
   - **Kararlar:** güncel hâliyle, ilgili modülün tasarım dokümanındaki Karar günlüğünde ve Kontrol Listesi'nde.
   - **İş akışları:** adımlar, kim ne yapar, onaylar ve istisnalar; tasarım dokümanında.
   - **Tasarım dokümanı:** ekranlar, alanlar, kurallar, roller ve açık sorular; modül başına tek güncel belge.
   - **Prototip:** çalışan dosyanın kendisi (tek HTML veya kaynaklarıyla ZIP) ilgili EXA işine ek olarak yüklenir; yanına sürüm, tarih, SHA-256, claude.ai bağlantısı ve ekran görüntüleri yazılır. Yalnız bağlantı vermek yetmez.
2. **Denetim:** Yüklenen prototip Linear'dan geri indirilir ve SHA-256 değeri karşılaştırılır; belge yeniden okunur. Sonuç EXA işine "Kayıt kapısı: tamam" yorumuyla yazılır.
3. **Eksik varsa:** Kodlamaya geçilmez. Eksik parça önce tamamlanır; tamamlanamıyorsa ya da neyin güncel olduğu belli değilse kullanıcıya sorulur: "Şunlar Linear'da yok: … Şimdi işleyeyim mi?"
4. **Güncel tutma:** Karar veya prototip değişirse Linear kaydı aynı turda yenilenir. Kodlama bittiğinde canlıdaki hâlin prototipten farkları da yazılır.
5. **Küçük düzeltmeler:** Yeni ekran veya akış getirmeyen işlerde karar ve onaylanan görüntü yeterlidir; ayrı prototip istenmez.
6. Sır, parola, anahtar ve gerçek kişisel veri Linear'a da prototip dosyasına da yazılmaz.

## DEĞİŞTİRİLEMEZ KURAL — canlıya çıkış şartı (kullanıcı kararı, 01.01.2027, A-292)

Bir modül bittiğinde iki şart tamamlanmadan canlıya çıkmaz ("bu iki kural mutlaka uygulanacak"):

1. **Simgeler:** Modülün her yerindeki simge SVG'dir; emoji, yazı karakteri veya resim simge olarak kullanılmaz. Yeni simge kullanıcıya görüntüyle gösterilir, onaydan sonra `shared/design-system/icons/src/` altına eklenir ve modül simgeyi oradan alır.
2. **Kayıtlar:** Kararlar, kurallar, iş akışları, tasarım dokümanı ve güncel prototip Linear'dadır (A-291).

EXA işinde "Canlıya çıkış şartı: tamam" yorumu yoksa modülün PR'ı birleştirilmez ve kurulum metnine alınmaz.

Yeni modüle başlayan sohbet önce [AIDEXA — Yeni Modül Başlangıç Talimatı](https://linear.app/taylankasimbasoglu/document/aidexa-yeni-modul-baslangic-talimati-d5007c0a91a1) belgesini okur ve adımlarını sırayla uygular (A-293).

## DEĞİŞTİRİLEMEZ KURAL — prototip baştan Design System ile hazırlanır (kullanıcı kararı, 31.12.2026, KAR-056, KAR-057)

Bütün tasarım kuralları ve olmazsa olmazlar tek yerdedir: [AIDEXA Tasarım Kuralları Kitabı](https://linear.app/taylankasimbasoglu/document/aidexa-tasarim-kurallari-kitabi-c31fc34a0901) (KAR-060, 01.01.2027). Prototip veya ekran hazırlamadan önce okunur; yeni kural verildiği turda oraya da yazılır. Kitabın AIDEXA içindeki sayfası `aidexa_people/static/kurallar-kitabi.html` dosyasıdır; aynı kural oraya da eklenir, kapaktaki sayılar ve tarih güncellenir.

1. Her modülün prototipi, ilk ekranından itibaren Design System'deki renk, yazı, simge, düğme, menü, pencere ve form bilgileriyle hazırlanır. Kaynak: `shared/design-system/`, bileşen kataloğu ve Linear'daki "IDEXA Design System" belgesi.
2. Prototip canlıya alınmadan önce KAR-057'deki uyum listesinin her satırına göre denetlenir ve prototipte düzeltilir. Amaç: canlıya alındıktan sonra yeniden düzeltme yapılmaması.
3. Design System'de olmayan bileşen veya simge önce kullanıcıya görüntüyle sorulur, onaydan sonra kütüphaneye eklenir. Ekran kendi çizimini kullanmaz.
4. Sol menüdeki "Ayarlar ve Tanımlar" satırı bütün modüllerde kütüphanedeki `gear` simgesini (sekiz dişli çark, `shared/design-system/icons/src/ui/gear.svg`) kullanır.
5. Excel'den kayıt alan her ekran katalogdaki `ax-aktar` düzenini kullanır (kullanıcı kararı, 01.01.2027, KAR-058): "Şablondaki sütunlar", "Şablonu indir", "Doldurulan şablonu seç", "Örnek listeyle dene". Şablonun sütunları, açıklaması ve örnek satırı ekranın kendi alanlarına göre hazırlanır; ekrandaki sütunlar ile indirilen şablon aynı tanımdan gelir.
6. Köşeli düğme işlem yapar (Kaydet, Sil); oval kutu listeyi süzer veya durumu gösterir (kullanıcı kararı, 01.01.2027, KAR-059). Süzme için `ax-suz`, durum için `ax-rozet` kullanılır. Görevler modülünün seçim sekmelerinde GRV-K20 geçerlidir.
7. Uyum listesi kullanıcının onayladığı prototiple çelişirse kendiliğinden değiştirilmez; fark kullanıcıya sorulur.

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
