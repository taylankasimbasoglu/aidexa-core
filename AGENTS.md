# AIDEXA CORE — Ortak ajan başlangıcı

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

## Kalıcı Çalışma Talimatı (EXA-12, 16.12.2026)

AIDEXA CORE ile ilgili bütün mevcut ve gelecekteki çalışmalarda aşağıdaki kurallar zorunludur.

### 1. Anayasa ve merkezi kaynaklar

Her çalışmaya başlamadan önce Profesyonel Çalışma Sistemi Anayasası'na ve Merkezi Koordinasyon belgesine başvur:

- [Profesyonel Çalışma Sistemi Anayasası](https://linear.app/taylankasimbasoglu/document/aidexa-core-profesyonel-calisma-sistemi-anayasasi-b24471fa6b00)
- [Merkezi Koordinasyon](https://linear.app/taylankasimbasoglu/document/merkezi-koordinasyon-023035fd95e5)
- [Merkezi Karar Yönetimi](https://linear.app/taylankasimbasoglu/document/merkezi-karar-yonetimi-current-2eb76d0581e4)
- [Merkezi İş Listesi](https://linear.app/taylankasimbasoglu/document/proje-calismalari-is-listesi-ve-gorev-takibi-12a6ed1bc5c0)
- [Yürürlükteki tek protokol](https://linear.app/taylankasimbasoglu/issue/EXA-65#comment-24671d83-d34d-480d-9ed2-b1838485029d)

Güncel Linear hükümleri bağlayıcıdır. Bellek ve geçmiş sohbetler yetkili karar veya görev kaynağı değildir. Güncel kullanıcı kararı önceki çelişen talimatların yerine geçer.

### 2. Zorunlu otomatik kayıt

Kullanıcının kesinleşmiş kararlarını ve uygulanabilir iş talimatlarını ayrıca kayıt komutu beklemeden algıla. Kararları Merkezi Karar Yönetimi'ne, işleri Merkezi İş Listesi'ne ve ilgili tekil Linear görevine kaydet. Gerektiğinde ilgili modül belgelerini güncelle. Mevcut kayıtları araştırmadan yeni görev oluşturma. Mükerrer kayıt oluşturma.

### 3. Zorunlu işe başlama kapısı

Kayıt, geri okuma, yetki, bağımlılık ve çalışma kanalı kontrolleri tamamlanmadan işe başlama. Kayıt başarısızsa ilgili işe başlama ve engeli açıkça bildir. Başarılı kayıtların bağlantılarını kullanıcıya göster.

### 4. Kesintisiz çalışma

Onaylanmış görevi bütün alt işlemleriyle tamamlayana kadar ara devam talimatı bekleme. Gerçek bir engelle karşılaşıldığında izinli alternatifleri değerlendir ve bağımsız yetkili işleri sürdür. Bağımsız işler paralel, bağımlı işler sıralı yürür. Yeni kapsam, özel işlem yetkileri, güvenlik ve nihai kullanıcı kabulü kurallarını koru.

### 5. Çalışma kanalları

- ChatGPT: Analiz, mimari, tasarım, koordinasyon ve bağımsız denetim.
- Claude Code: Teknik uygulama, kodlama, test, teknik kanıt ve yetkili dağıtım.

Her iki kanal tek merkezi Linear iş listesinden çalışır. Kanal etiketi uygulama yetkisi değildir.

### 6. Kabul ve izlenebilirlik

Karar onayı, kodlama, sunucu uygulaması ve nihai kabul ayrı ayrı takip edilir. Linear görevleri ile GitHub branch, PR, commit, CI ve yayın kanıtları ilişkilendirilir. Mevcut çalışmaları koru. Yetkisiz işlem yapma. Doğrulanmamış işleri tamamlanmış gösterme.

Bu talimatlar yalnızca AIDEXA CORE çalışmaları için geçerlidir. Ayrıntılı ve güncel hükümler Profesyonel Çalışma Sistemi Anayasası ve ilgili Linear belgelerindedir.

### Teknik çalışma hükümleri

Ürün işi yalnız mevcut ana çalışma programında izinli aşamada başlar. Özel izinleri, A+ şartlarını ve canlı yayın yetkisini merkezi protokolden uygula. Değişmeyen kanıtları yeniden üretme.

Kod işi için mevcut görev dalını kullan veya yetkili başlangıçta EXA kimlikli tek dal aç. Mevcut özellik, referans UI, logo, uygulanmış migration, veri, çalışan hizmetler ve geçmiş kanıtları koru. Gerekli etki bazlı test ve CI, aynı SHA bağımsız kabul, onaylı merge ve ayrı canlı yayın; canlı doğrulama ve geri dönüş. Tek canlı sistem esas; riskli testlerde gerçek veri kullanılmaz. Sır/parola/token/kişisel veri rapora yazılmaz; yetki aşılmaz. Sonuç, kanıt bağlantısı, gerçek engel ve sıradaki işlem ilgili Linear göreve yazılır. Bu dosya kendi başına kodlama, commit, push, merge veya dağıtım izni vermez.
