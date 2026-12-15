> **SALT OKUNUR KOPYA** — Düzenleme yalnız Linear'da yapılır. Bu dosyaya elle karar eklenmez.
> **Belge:** Belge Koçan Yönetimi — Linear Çalışma ve Kaynak Politikası — CURRENT
> **Kaynak:** <https://linear.app/taylankasimbasoglu/document/belge-kocan-yonetimi-linear-calisma-ve-kaynak-politikasi-current-4e55ef8c5975>
> **Linear kimliği:** `42f957af-9931-4f30-8643-a00934c9b735`
> **Sürüm (Linear updatedAt):** `2026-12-03T20:20:42.227Z`
> **İçerik SHA-256:** `de675f0535171acf87392b1c1932ca7616c3ce81a097acb4e06b162eed466fb1` (yalnız bu üst bilgiden sonraki özgün içerik üzerinden)
> **Yetkili kaynak:** Linear

<!-- AIDEXA-GOVERNANCE-HEADER-END -->
# Linear Çalışma ve Kaynak Politikası — CURRENT

Son güncelleme: <linear-date date="2026-12-03">2026-12-03</linear-date>. Bu belge Belge Koçan Yönetimi (BKY) takımındaki Linear çalışmalarında güncel kuralların tek kaynağıdır. Karar ve Linear işlerinden önce okunur.

## 1. Linear'ın amacı

* Linear kararları ve şartnameleri tutar, sohbet dökümlerini tutmaz.
* Her modülün tek bir güncel tasarım belgesi vardır. Her iş için bir issue açılır. Kararlar tarihli olarak karar günlüğüne yazılır.
* Kişi adı yazılmaz, yalnızca unvan kullanılır.

## 2. Karar yakalama

* Sohbette bir karar verildiğinde aynı turda Linear'daki ilgili karar alanına yazılır. Onay ("gönder") beklenmez.
* Karar metni kullanıcının ifadesiyle yazılır. Koşullar, istisnalar, sıra, sayılar ve kapsam korunur, özetlenmez.
* Yazımdan sonra kısa bir kontrol listesi gösterilir: karar no, başlık, hedef belge, yazılan bölüm.
* Yanlış, eksik ya da eski karar kayıtları silinir ve değişiklik izi tutulmaz. Her kayıtta yalnızca güncel karar bulunur.
* Bir karar yenilendiğinde silinen kayıt ve yerine gelen kayıt yalnız sohbette gösterilir (eski → yeni). Linear'a eski sürüm yazılmaz.
* Hedef belge bilinmiyorsa tahmin edilmez, kullanıcıya sorulur.
* Karar mevcut bir kararla, politikayla ya da önceki bir talimatla çelişiyorsa kontrol listesinde hemen "Çelişki" satırı gösterilir ve kullanıcı onayı beklenir.
* Sohbet sonunda açık kararlar yalnız kontrol amaçlı "Linear'a gidecekler" olarak listelenir.

## 3. Karar kaydı biçimi

* Tarihli başlık ve kaynak soru.
* **Karar:** Ajanların uygulayabileceği ayrıntıda, yapılacak işin tam tarifi.
* **Gerekçe:** Tek satır.
* **Reddedilen:** Reddedilen seçenekler, her biri tek satır.
* **Şema:** Karar görseli, metin olarak ve mümkünse PNG olarak.
* Seçenek tabloları ve sohbetteki tartışma yazılmaz.
* Modül kararları modülün tasarım belgesine yazılır. Teknik kararlar "Teknik Kararlar — CURRENT" belgesine yazılır. Her karar ayrıca "Kontrol Listesi"ne tek satırla eklenir.

## 4. Yazma ve denetim standardı

* Yazımı bir yazıcı ajan yapar, ardından bağımsız bir denetçi ajan denetler.
* Yazıcı ajan:
  * Yazmadan önce her belgeyi baştan sona okur, kesilen kısımları yeniden okur.
  * Tek bir kaynak dosyadan yazar.
  * Hedef belgeyi kimliğiyle (ID) bulur, tahmin etmez.
  * Yazdıktan sonra yeniden okur ve eski bölümlerin bozulmadığını doğrular.
  * Kaldığı yerden devam edebilmek için ilerlemeyi işaretler.
* Denetçi ajan Linear'ı kaynakla madde madde karşılaştırır. Farklar kullanıcıya raporlanır.
* Belge ve issue kalıcı olarak silinmez, yalnız arşivlenir ya da iptal edilir. Tekrarlayan (çift) issue'larda bilgi kalan issue'ya aktarılır, bağlantılar düzeltilir, çift kaydı kullanıcı kendisi siler. Karar kayıtlarının eski sürümleri §2'ye göre silinir.
* PNG şema yüklenemezse metin şema yine de yazılır, eksik PNG raporlanır.

## 5. İki aşamalı karar durumu

* Ekip dışından bilgi bekleyen kararlar "Kapsam onaylandı — ayrıntılar açık (N bekleyen)" olarak kaydedilir.
* Açık maddeler kapanana kadar tasarım belgesi ve kod yazılmaz. Maddeler kapanınca karar "Tamamlandı" olur.
* Böyle bir karar tamamen kapanmış gibi gösterilmez.

## 6. Sohbet iş listesi

* Her çalışma sohbetinin kendi "Sohbet · <sohbet adı> — İş Listesi" belgesi vardır.
* Sohbet başında yalnız o sohbetin listesi okunur ve oradan devam edilir. Liste yoksa oluşturulur.
* Liste yalnız iş maddelerini tutar:
  * sıralı açık maddeler,
  * kurumdan beklenenler,
  * son 10 tamamlanan iş,
  * son güncelleme zamanı.
* Kararlar numarayla anılır, karar metni karar günlüğünde yer alır.
* Liste güncellemesi tek yazım ve yeniden okumayla yapılır, yazıcı ve denetçi ajan gerekmez.
* Liste her önemli adımda ve sohbet uzadığında "gönder" beklenmeden güncellenir.
* Açık maddeler, karar soruları ve kararlar yalnız yerel çalışma dosyalarında tutulmaz.

## 7. Issue ve iş durumu

* Yeni issue açmadan önce aynı işin var olup olmadığı kontrol edilir.
* Ücretsiz plandaki 250 issue sınırı takip edilir. Sınıra yaklaşıldığında yeni issue açılmadan önce uyarı verilir.
* PR birleştirildikten sonra issue'nun ölçütleri karşılandıysa issue onay beklenmeden "Canlıda" durumuna taşınır.

## 8. Ajan kullanımı

* Ajan modelleri maliyete göre seçilir. Gerektirmeyen işlerde üst düzey model kullanılmaz.
* Aynı anda tek iş yürütülür. Yeni iş, süren iş bitene kadar sırada bekler.