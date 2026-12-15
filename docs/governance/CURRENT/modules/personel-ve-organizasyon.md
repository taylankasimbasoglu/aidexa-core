> **SALT OKUNUR KOPYA** — Düzenleme yalnız Linear'da yapılır. Bu dosyaya elle karar eklenmez.
> **Belge:** Personel ve İK — Tasarım Dokümanı
> **Kaynak:** <https://linear.app/taylankasimbasoglu/document/personel-ve-ik-tasarim-dokumani-0e7642624631>
> **Linear kimliği:** `a11a1a1c-de4c-48ca-8b41-877cde1d6a5e`
> **Sürüm (Linear updatedAt):** `2026-12-14T18:00:11.298Z`
> **İçerik SHA-256:** `3145536e7e1cc36ac1c3185b6ce08ad056de63b30424ee339cd89d73d32f0af6` (yalnız bu üst bilgiden sonraki özgün içerik üzerinden)
> **Yetkili kaynak:** Linear

<!-- AIDEXA-GOVERNANCE-HEADER-END -->
Bu belge personel kartı, İK ekranı, İSG sağlık takibi ve tehlike sınıfı kararlarını tutar. Her karar tarihli kayıt olarak Karar günlüğünde yer alır.

## Karar günlüğü

### A-56 · 13.12.2026 — Tehlike sınıfı (az tehlikeli / tehlikeli) birime veya personele elle atanır; işyeri NACE sınıfı resmî kayıt

**Kaynak soru:** Personelin yaptığı işlere göre tehlike sınıfı nerede tanımlansın? Taylan: "Tehlike sınıfı az tehlikeli ve tehlikeli olacak istediğim personeli veya birimi manuel atayacağımı söylemiştim" → "Elle atama + işyeri resmî sınıfı (Önerilen)".

**Karar:** Tehlike sınıfı iki değerlidir: az tehlikeli, tehlikeli. Sınıf birime veya tek personele elle atanır; kişiye yapılan atama birim atamasını geçersiz kılar. Periyot, test seti ve eğitim süresi personelin bu sınıfına göre hesaplanır; sınıfı atanmamış personelde hesap yapılmaz ve "tehlike sınıfı atanmadı" uyarısı görünür. İşyerinin NACE koduna göre resmî tehlike sınıfı İSG › Ayarlar ve Tanımlar'da işyeri tanımında ayrı alanda yalnız resmî kayıt (SGK, İSG-KATİP, denetim) için tutulur. Görev (meslek) tanımında yalnız göreve özel ek kurallar tutulur: ek testler, ek eğitimler ve araç kullanımı. Personel kartına "Araç kullanacak mı?" alanı eklenir. Bu alan görev tanımında varsayılan olarak gelir. Sınıfa bağlı periyot ve istenecek test seti otomatik belirlenir. Periyotlar: az tehlikeli 5 yılda bir, tehlikeli 3 yılda bir. Yalnız iki sınıf vardır. Gebe çalışanlar ve 18 yaş altı çalışanlar için süre 6 ayda bir olur. İşyeri hekimi süreyi gerekçesiyle kısaltabilir ve gerekçe alanı zorunludur. Tehlikeli sınıfta geçerli işe giriş raporu olmadan işe başlatma engellenir.

**Gerekçe:** İç kullanımda sınıf birime ve kişiye göre esnek atanır; resmî sınıf NACE ile ayrı tutulduğu için denetimde uyum korunur.

**Reddedilen:**

* Birim bazlı tanım: Aynı birimdeki farklı görevler farklı sınıflara girebilir.
* Kişi bazlı tanım: Yönetimi yavaştır ve tutarsızlık riski taşır.
* Görev bazlı tehlike sınıfı: 6331'de sınıf işyerinin NACE koduyla belirlenir.
* Tehlike sınıfının yalnız işyerinden gelmesi.
* Yalnız elle atama (işyeri resmî sınıfı tutulmadan).

**Şema (metin):**
Elle atama: Birim veya Personel (kişi öncelikli) → az tehlikeli | tehlikeli → İSG: periyot, yenileme tarihi, kalan süre
İşyeri (NACE) → resmî tehlike sınıfı (yalnız kayıt)
Görev tanımı → Ek testler / ek eğitimler + Araç kullanacak mı → Personel kartı (otomatik)

**Durum:** Tamamlandı

* Az tehlikeli 5 yıl ve tehlikeli 3 yıl Taylan tarafından teyit edildi (13.12.2026). Yalnız iki sınıf vardır: az tehlikeli, tehlikeli. Kaynak olarak hukuk bürosunun 2026 yayını kullanıldı, resmi metin henüz doğrulanmadı.
* Sınıf başına istenecek test seti İK ve İSG tarafından belirlenir (13.12.2026).

### A-57 · 13.12.2026 — Renk körlüğü ve görme keskinliği testi yılda bir istenir

**Kaynak soru:** Renk körlüğü ve görme keskinliği testi hangi personele istensin?

**Karar:** Renk körlüğü testi ve görme keskinliği testi yılda bir istenir. Bu testler şu iki gruba giren personel için zorunludur: (a) kurum aracı yetkisi olan personel, (b) görevi gereği araç kullanan personel. Bu testlerin periyodu tehlike sınıfı periyodundan bağımsızdır.

**Gerekçe:** Araç kullanan personelde görme yeterliliği trafik güvenliği için doğrudan gereklidir.

**Reddedilen:**

* Ehliyeti olan tüm personel: Ehliyeti olup araç kullanmayan personel için gereksiz bir test yükü oluşturur.

**Şema (metin):**
Kurum aracı yetkisi VEYA görevi gereği araç kullanma → Renk körlüğü testi + Görme keskinliği testi → Yılda bir

**Durum:** Tamamlandı

* Kural olarak uygulanır. Mevzuat teyidi beklenmez (kullanıcı kararı, 13.12.2026).

### A-58 · 13.12.2026 — İSG ve İK kayıtları kendi ekibi tarafından girilir, rol ve vekalet sistemi kurulur

**Kaynak soru:** İSG ile ilgili her şey İSG'den, İK ile ilgili her şey İK'dan girilecek. İK veya İSG yetkisi verilirse o kişi ekranı açıp bilgi girebilecek. Vekalet verilmişse de aynı şekilde girebilecek. Bu nedenle İK ve vekalet sistemi yapılacak.

**Karar:**

* İstisna: kontrol çizelgelerinde (A-45) veriyi İSG sorumlusu girer, son kontrol ve onayı İK verir.
* İSG kayıtları (sağlık muayene ve testlerin tarihleri ve sonucu — ölçüm değeri girilmez, periyodik takip, İSG eğitimi, aksiyon, kaza, KKD, kurul, Ek-2) İSG rolündeki kullanıcılar tarafından girilir.
* İK kayıtları (kimlik, görev, birim, tehlike sınıfı, araç, işe giriş, personel kartı) İK rolündeki kullanıcılar tarafından girilir.
* Bir kullanıcının İK veya İSG yetkisi tanımlanırsa, ilgili ekranı açıp kayıt girebilir.
* Vekalet (14.12.2026): Bir kişi, başka bir kişiye vekaleten atanabilir. Vekaleten atanan kişi, vekaleten atandığı görevin yetkilerini vekalet bitene kadar kullanır. Başlangıç ve bitiş tarihi zorunludur. Süre dolduğunda vekalet kendiliğinden sona erer. Vekalet her an iptal edilebilir.
* Vekalet yalnız admin dışı personel için geçerlidir. Yönetici (portal-admin) yetkileri vekalete devredilmez (14.12.2026).
* Vekil tarafından yapılan her kayıt, vekil olarak yapıldığı bilgisiyle, vekil eden kişinin adına bağlanarak izlenir.
* Vekil, aldığı yetkiyi başka birine devredemez.
* Vekalet sağlık kayıtlarını kapsamaz. Sağlık kayıtları (tarihler, muayene sonucu, açık rızayla kan grubu) yalnız İK, İSG sorumlusu ve personelin kendisi tarafından görülür; birim yöneticisi yalnız durum rengini görür (İSG Modülü — Tasarım Dokümanı, A-53).
* İSG uzmanı ve işyeri hekimi sisteme girmez; İSG kayıtlarını kurumdaki İSG sorumlusu girer.

**Gerekçe:** Modül sorumluluğu net olmalı. Ancak izin, hastalık veya görev değişikliği gibi durumlarda kayıtların aksamadan sürmesi gerekir. Vekalet bu ihtiyacı, izlenebilir ve süreli bir yetki ile karşılar.

**Reddedilen:**

* Süresiz genel yetki: Sorumluluk ve izlenebilirlik kaybolur.
* Vekil yetkisinin devredilebilmesi: Yetki zinciri kontrolden çıkar.

**Şema (metin):**
Rol (İK / İSG sorumlusu / Yönetici / Personel; İSG uzmanı ve işyeri hekimi sisteme girmez) → İlgili ekran ve kayıtlar
Vekil eden → Vekalet (başlangıç, bitiş) → Vekil, vekaleten atandığı görevin yetkileriyle → Kayıt (vekil olarak işaretli)

**Durum:** Tamamlandı

### A-59 · 13.12.2026 — Kurum aracı yetkisi personel kartında ayrı bölümde gösterilir

**Kaynak soru:** Kurum aracı alanları için migration onayı ve personel kartı düzeni.

**Karar:**

* Personel kartına “Kurum aracı yetkisi” için ayrı bir bölüm eklenir.
* Bu bölümde ehliyet sınıfları ve alınış tarihleri, SRC belgesi (sınıf, alınış, geçerlilik ve kalan süre) ve psikoteknik (tarih, geçerlilik, sonuç) görünür.
* Yetki durumu aktif veya pasif olarak gösterilir.
* Araç kullanacak mi bilgisi görev tanımından varsayılan olarak gelir.
* Ehliyet numarası sisteme girilmez.

**Durum:** Tamamlandı

* Aktif/pasif durumu otomatik, İK elle değiştirebilir (13.12.2026).
* Migration 035 Taylan tarafından onaylandı (14.12.2026); GitHub PR 39, taylankasimbasoglu/aidexa-core main'e alındı. Migration 035 sunucuda henüz uygulanmadı (Taylan uygular). Arayüz ve API sonraki adım.

### A-60 · 13.12.2026 — Kurum aracı yetki durumu otomatik, aile bilgileri İK'da

**Kaynak soru:** Kurum aracı yetki durumu nasıl belirlensin? Aile bilgileri için hangi düzen uygulansın?

**Karar:**

* Kurum aracı yetki durumu otomatik hesaplanır. Ehliyet, SRC ve psikoteknik geçerliyse yetki aktif olur. Süre dolunca pasife düşer. İK gerektiğinde durumu elle değiştirebilir.
* Aile bilgileri İK tarafından girilir ve İK tarafından görülür. Kapsam: anne, baba, kardeş ve akrabalar; doğum günü, ölüm tarihi gibi bilgiler dahil.
* Personel özel günler bölümüne ekleme yapabilir.
* İK tarafından girilen aile kayıtları otomatik olarak personel kartındaki özel günler bölümüne aktarılır.

**Gerekçe:** İK'nın aile bilgilerini tek yerden yönetmesi tercih edilmiştir.

**Durum:** Tamamlandı

### A-61 · 13.12.2026 — Aile kayıtları kayıt sahibine de görünür, personel ayarlardan yönetir

**Kaynak soru:** Gizlilik kuralı çelişkisinin onayı. İK zaten tüm personel bilgilerini tutmaktadır.

**Karar:**

* Aile kayıtları, kayıt sahibinin “Benim Sayfam” alanında görünür.
* Personel İK'nın girdiği aile kayıtlarını personel kartından kaldıramaz. Profil ayarlarında “Benim Sayfam” da görünmesin seçeneği bulunur.
* Aile bilgileri İK tarafından görülür (A-60).

**Gerekçe:** İK'da bu bilgiler zaten bulunduğu için personelin kendi verisini görmesi şeffaflık sağlar.

**Durum:** Tamamlandı

### A-62 · 13.12.2026 — Kurum aracı yetkisi üç durumlu olur, hatırlatma 30/7/0 gündür

**Kaynak soru:** “Süre yaklaşıyor” durumu eklensin mi? Bildirim süresi İSG'deki 7 gün varsayılanıyla aynı olsun mu?

**Karar:**

* Kurum aracı yetkisi üç durumdan birini alır: aktif, süre yaklaşıyor, pasif.
* Aktif: Gerekli belgelerin tümü geçerlidir.
* Süre yaklaşıyor: Belgelerden biri bildirim süresine ulaştığında yetki aktif kalır. Kartta uyarı görünür.
* Pasif: Gerekli belgelerden en az biri yoktur ya da süresi dolmuştur. Kartta nedeni gösterilir.
* Hatırlatma İSG ile aynıdır: "süre yaklaşıyor" 30 gün kala başlar; 7 gün kala ve süre dolunca yeniden hatırlatılır; gün sayıları Ayarlar'dan değiştirilebilir.
* İK, yetki durumunu elle değiştirebilir. Her elle değişiklikte gerekçe zorunludur.

**Gerekçe:** Süresi dolmadan önce yenileme yapılabilmesi için erken uyarı gerekir.

**Durum:** Tamamlandı

* Yetkiye bağlı belgeler: ehliyet, SRC ve psikoteknik. Kullanıcı onayı (13.12.2026).

### A-63 · 13.12.2026 — Dernek araçlarını kullanan herkes için ehliyet, SRC ve psikoteknik varsayılan olarak gereklidir

**Kaynak soru:** Yetkiye bağlı belgeler hangileri? Ehliyet, SRC ve psikoteknik her durumda gerekli mi?

**Karar:**

* Derneğin araçlarını kullanacak herkes için ehliyet, SRC ve psikoteknik gereklidir. Bu varsayılan değerdir.
* Personel kartında her belgenin yanında “Gerekli” ve “Gerekli değil” seçeneği bulunur.
* Bu seçenek personel kartından düzeltilebilir ve güncellenebilir.
* Kurum aracı yetki durumu yalnızca “Gerekli” olarak işaretlenmiş belgelere bakılarak hesaplanır.

**Gerekçe:** Dernek araçları için tek bir güvenli varsayılan belirlenmiştir. Gerekli değil olan durumlar kişi bazlı olarak düzeltilebilir.

**Durum:** Tamamlandı

* Migration 035 onaylandı ve main'e alındı (14.12.2026, PR 39).

### A-64 · 13.12.2026 — Ehliyet tarihleri zorunlu ve İK tarafından girilir

**Kaynak soru:** Ehliyet geçerlilik tarihi boş bırakılırsa kurum aracı yetki durumu nasıl hesaplansın?

**Karar:**

* Ehliyet geçerlilik tarihi zorunlu alandır. Tarih girilmeden ehliyet kaydı kaydedilemez.
* Zorunlu alan kart üzerinde kırmızı \* işaretiyle gösterilir.
* İK, ehliyet alınış ve geçerlilik tarihlerini girer ve düzeltir. Personel bu tarihleri giremez ve düzeltemez.
* Personel kartına ait hiçbir bilgiyi silemez.

**Gerekçe:** Tarih boş bırakılırsa kurum aracı yetki durumu hesaplanamaz.

**Reddedilen:**

* Tarih boşsa süre kontrolü yapılmaz ve yetki aktif sayılır: Geçerlilik tarihi zorunlu olduğu için bu durum oluşmaz.
* Tarih boşsa yetki pasif sayılır: Zorunluluk kuralı bu durumu doğrudan önler.

**Şema (metin):**
Ehliyet kaydı → Geçerlilik tarihi (zorunlu, kırmızı \*) → Kaydet → Yetki durumu hesabı (geçerlilik tarihi dolu)
İK: tarihleri girer ve düzeltir

**Durum:** Tamamlandı

* Migration 035 onaylandı ve main'e alındı (14.12.2026, PR 39).

### A-65 · 14.12.2026 — Birim tanımında şehir bölümü; personelin şehir görselleri birimin şehrinden gelir

**Kaynak soru:** Birimlere şehir atayan bir İK ekranı olmalı. Personel ve Organizasyon'da birim tanımı sırasında şehir için bölüm eklensin.

**Karar:**

* Birim tanımında "Şehir" bölümü bulunur. Birimin şehri İK tarafından atanır.
* Personelin şehir fotoğrafları, kart biriminin şehrinden seçilir (Şehir Görselleri ve Slayt — Tasarım Dokümanı).
* Birimin şehri boşsa personel için kurumsal varsayılan görsel gösterilir.

**Gerekçe:** Personelin görsel seçimi birimin sabit konumuna bağlanır. Konum tespiti (IP) kullanılmaz.

**Reddedilen:**

* IP ile konum tespiti: Yanlış şehir ve kişisel veri riski.
* Şehri personel kartında elle girmek: Her personel için tekrar iş çıkarır; birim tek yerde tanımlanır.

**Şema (metin):**
Personel ve Organizasyon → Birim tanımı → Şehir (İK atar) → Personel kartı birimi → Şehir görselleri (birimin şehri; boşsa kurumsal varsayılan)

**Durum:** Kapsam onaylandı — ayrıntılar açık (1 bekleyen)

* Backend: GitHub PR 38, taylankasimbasoglu/aidexa-core — 14.12.2026 main'e alındı (migration 034). Birim şehri/tehlike sınıfı, personel tehlike sınıfı ve araç kullanımı, unvan araç varsayılanı, İK aile kayıtları ve bildirim süreleri (30/7/0) arayüzüyle birlikte uygulandı. Migration 034 sunucuda henüz uygulanmadı (Taylan uygular).

### A-72 · 14.12.2026 — Görev yetkileri uygulama içinde tutulur; vekalet öncesi rol tasarımı konuşulur

**Kaynak soru:** Kodda yalnız portal-access ve portal-admin rolleri var; İK ve İSG ekranları portal-admin ile açılıyor. Admin yetkisi vekalete devredilmediği için (A-58) devredilecek görev yetkisi yok. İK, İSG sorumlusu, birim yöneticisi gibi görev yetkileri nerede tutulsun? Taylan: "Önce rol tasarımını konuşalım" + "Uygulama içinde (Önerilen)".

**Karar:**

* Görev yetkileri (İK, İSG sorumlusu, birim yöneticisi vb.) AIDEXA veritabanında, uygulama içinde tutulur. Keycloak realm ayarlarına dokunulmaz.
* Vekalet (A-58) bu görev yetkilerini devreder.
* Vekalet kodu yazılmadan önce rol tasarımı ayrı olarak konuşulur: hangi görev yetkisi hangi ekranı açar, hangi kaydı girer.

**Gerekçe:** Yetkiler kurum içi görevlere göre esnek atanmalı; Keycloak realm değişikliği proje kuralı gereği yasak.

**Reddedilen:**

* Keycloak'ta yeni roller: Realm ayarı değişir, proje kuralına aykırı.

**Şema (metin):**
Admin → Görev yetkisi ataması (uygulama içi: İK / İSG sorumlusu / birim yöneticisi …) → Personel → Vekalet (başlangıç–bitiş) → Vekil aynı görev yetkisini kullanır

**Durum:** Kapsam onaylandı — ayrıntılar açık (1 bekleyen)

* Rol tasarımı: görev yetkileri listesi ve her yetkinin açtığı ekranlar/kayıtlar Taylan ile konuşulacak.

### A-73 · 14.12.2026 — İnsan Kaynakları ve İdari İşler iki ayrı müdürlük, ikisini aynı müdür yönetir

**Kaynak soru:** Resmî şemada İnsan Kaynakları Müdürlüğü ile İdari İşler Müdürlüğü ayrı birimler; kayıtta tek müdür var: "İnsan Kaynakları ve İdari İşler Müdürü". Sistemde nasıl kuralım? Taylan: "İki ayrı müdürlük, ikisini de aynı müdür yönetir. olacak."

**Karar:**

* İnsan Kaynakları Müdürlüğü ve İdari İşler Müdürlüğü, resmî organizasyon şemasına uygun olarak, Yönetim Hizmetleri Direktörlüğüne bağlı iki ayrı müdürlük olarak tanımlanır.
* İki müdürlüğün birim yöneticisi aynı kişidir; unvanı "İnsan Kaynakları ve İdari İşler Müdürü"dür.
* Çalışanların dağılımı (Taylan: "ik ikaya diğerleri idari işlere"): İnsan Kaynakları Yöneticisi İnsan Kaynakları Müdürlüğüne bağlanır. Diğer tüm çalışanlar (İdari İşler Yöneticisi, Satın Alma Yöneticisi, Satın Alma Uzman Yardımcısı, Kalite Yönetim Sistemi Uzman Yardımcısı, Halkla İlişkiler Uzman Yardımcısı, Destek Hizmetleri Personeli) İdari İşler Müdürlüğüne bağlanır.

**Gerekçe:** Sistem resmî şemayla aynı kalır; yönetici değişirse yalnız birim yöneticisi güncellenir.

**Reddedilen:**

* Tek birleşik müdürlük: Resmî şemayla çelişir.

**Şema (metin):**
Yönetim Hizmetleri Direktörlüğü → İnsan Kaynakları Müdürlüğü + İdari İşler Müdürlüğü → ikisinin yöneticisi: İnsan Kaynakları ve İdari İşler Müdürü (aynı kişi)
İK Müdürlüğü ← İnsan Kaynakları Yöneticisi · İdari İşler Müdürlüğü ← diğer tüm çalışanlar

**Durum:** Tamamlandı

### A-74 · 14.12.2026 — Her Uzman Yardımcısı unvanının Uzman karşılığı da tanımlı olur

**Kaynak soru:** Muhasebe, Satın Alma, Kalite Yönetim Sistemi ve Halkla İlişkiler için Uzman Yardımcısı var ama Uzman unvanı yok. Bu dördü için Uzman unvanı da tanımlansın mı? Taylan: "hayır. uzman yardımcısı olduğu zaman uzmanda olacak şekilde tanımlayalım"

**Karar:**

* Unvan kataloğunda bir "… Uzman Yardımcısı" unvanı olduğunda aynı alanın "… Uzmanı" unvanı da tanımlı olur. Kural tek tek unvanlara değil, tüm kataloğa uygulanır.
* Yeni bir Uzman Yardımcısı unvanı eklendiğinde Uzman karşılığı yoksa kendiliğinden eklenir.
* Mevcut eksik karşılıklar eklenir (Taylan'ın onayladığı liste, 14.12.2026): Kalite Yönetim Sistemi Uzmanı, Muhasebe Uzmanı, Muhasebe ve Finans Uzmanı, Satın Alma Uzmanı, Sosyal Medya Uzmanı, Yetim İlişkileri Uzmanı.
* "Grafik Uzman Yardımcısı"nın Uzman karşılığı mevcut "Grafik Tasarım Uzmanı" unvanıdır; yeni Grafik Uzmanı unvanı açılmaz.

**Gerekçe:** Uzman Yardımcısı terfi ederek Uzman olur; karşılık unvan her zaman hazır bulunmalı.

**Reddedilen:**

* Yalnız dört unvan için tek seferlik ekleme.

**Şema (metin):**
Unvan kataloğu: "X Uzman Yardımcısı" eklenir → "X Uzmanı" yoksa kendiliğinden eklenir (aynı unvan grubunda)

**Durum:** Tamamlandı

### A-75 · 14.12.2026 — Lokasyonlar: Genel Merkez (İstanbul), Şube (Ankara) ve temsilcilikler

**Kaynak soru:** Kayıtlarda "Genel Merkez Geverhan", "Genel Merkez Esenler Aşevi", "Genel Merkez Esenler Mağaza", "Ankara Şube Ulus Giyim Mağazası" gibi ayrı yerler geçiyor; lokasyon listesi nasıl olsun? Taylan: "Lokasyonlar: Genel Merkez ( İstanbul ) Şube Ankara ve Diğer temsilcilikler"

**Karar:**

* Lokasyonlar üç türdür: Genel Merkez (İstanbul), Şube (Ankara) ve temsilcilikler.
* Kayıtlardaki temsilcilikler: Akdeniz, Doğu Anadolu, Ege, Güneydoğu Anadolu, Kastamonu, Kocaeli.
* Geverhan, Esenler Aşevi, Esenler Mağaza ve Ulus Giyim Mağazası ayrı lokasyon değildir.
* Esenler Aşevi, Yardım ve Afet Direktörlüğüne bağlı bir alt birimdir; başında İşletme Müdürü vardır.
* Geverhan, Esenler Mağaza ve Ulus Giyim Mağazası sistemde gösterilmez (Taylan: "gevherhanı sil. onları unut"). Bu yerlerde çalışan personel bağlı olduğu birime bağlanır.

**Gerekçe:** Kurumun konum yapısı Genel Merkez, şube ve temsilciliklerden oluşur.

**Reddedilen:**

* Her bina ve mağazayı ayrı lokasyon tanımlamak.

**Şema (metin):**
Lokasyon: Genel Merkez (İstanbul) · Şube (Ankara) · Temsilcilikler (Akdeniz, Doğu Anadolu, Ege, Güneydoğu Anadolu, Kastamonu, Kocaeli)
Yardım ve Afet Direktörlüğü → Esenler Aşevi (alt birim, İşletme Müdürü)

**Durum:** Tamamlandı

### A-76 · 14.12.2026 — Personel kartında pasaport ölçüsünde fotoğraf; organizasyon şemasında avatar

**Kaynak soru:** Organizasyon şeması kartlarında avatar olsun mu? Taylan: "resimlerde avatar olsun." · "istediğimiz zaman değiştirecebileeğiz. Personele Kartına eklyeceğiz resmi Pasaport resmi ölçülerinde olacak şekilde"

**Karar:**

* Personel kartına fotoğraf eklenir. Fotoğraf resmî pasaport fotoğrafı ölçüsündedir: 50 × 60 mm (en × boy, 5:6 oranı; Türkiye biyometrik pasaport ve kimlik kartı ölçüsü).
* Fotoğraf istenildiği zaman değiştirilebilir.
* Organizasyon şemasındaki kişi kartlarında bu fotoğraf avatar olarak görünür.
* Fotoğrafı yalnız İK yükler ve değiştirir (Taylan, 14.12.2026: "Fotoğraf: yalnız İK yükler; yoksa baş harfli avatar").
* Fotoğrafı olmayan personelde adının ve soyadının baş harfleriyle avatar görünür.
* Japon isimli personel kartları (A-77) için avatar görselleri Claude tarafından hazırlanır ve 50×60 mm oranında personel fotoğrafı olarak sisteme eklenir (Taylan: "Fotoğrafları avatar olarak ayarlacaktın ve sisteme ekleyecektik"). Gerçek kişi fotoğrafı kullanılmaz.

**Gerekçe:** Tek fotoğraf hem personel kartında hem organizasyon şemasında kullanılır; resmî ölçü belgelerde de kullanılabilir.

**Şema (metin):**
Personel kartı → Fotoğraf (50×60 mm, 5:6) → değiştirilebilir → Organizasyon şeması kişi kartında avatar

**Durum:** Tamamlandı

* A-36 buna göre güncellendi (Taylan onayı, 14.12.2026: "Evet, yalnız İK yüklesin").

### A-77 · 14.12.2026 — Japon isimli personel kartları: içerik ve numaralandırma kuralları

**Kaynak soru:** Örnek personel kartları nasıl doldurulsun? Taylan: "Personel kartlarını bu isim soyisimlere göre ve diğer tüm bilgileri 20 yaş ve üzeri çalışanlar bazılarını 1 yıllık bazılarını 6 aylık bazılarını 5 ıl ve ğzeri bazılarını 10 yıl ile 15 yıl arasına işe girmiş şekilde sisteme ekleyelim. dahili numaraları bulundukları şehirlere göre mesela antalya 0701 olarak temsilciye ver. sonra diğerlerine. Kurumsal hat olarak hepsine 0642 00100201 olarak ilk numarayı koordinatörlerde olacakmış gibi. doğum tarihlerini işe giriş tarihlerinden itibaren 20 yıl öncesine yaz." · "personel kartında olması gereken büyün bilgileri sen doldur"; seçenekli sorular: yer → "Canlı olsun: A-34 ve A-68'i güncelle"; şehirler → "Erzurum (25) ve Gaziantep (27)"; TC → "Açıkça geçersiz test numarası"; dahili → "Genel Merkez 5 haneli: 34001…"

**Karar:**

* Organizasyon şemasındaki kişiler, şemadaki Japon isim-soyisimleriyle personel kartı olarak canlı sisteme eklenir. Kartın A-36'daki tüm alanları uydurma bilgiyle doldurulur.
* Tümü 20 yaş ve üzeridir. İşe giriş tarihleri dağıtılır: bazıları 6 ay, bazıları 1 yıl, bazıları 5 yıl ve üzeri, bazıları 10–15 yıl önce.
* Doğum tarihi = işe giriş tarihinden 20 yıl önce.
* Dahili numara, bulunulan şehrin plaka kodu + sıra numarasıdır; ilk numara lokasyonun başındaki kişiye (temsilci / şube müdürü / genel müdür), sonra diğerlerine verilir. Temsilcilik ve şube 4 haneli (Akdeniz/Antalya: temsilci 0701, sonra 0702…; Ankara Şube 0601…). Genel Merkez (İstanbul) 5 haneli: 34001…
* Şehirler: Genel Merkez İstanbul (34), Ankara Şube (06), Akdeniz Antalya (07), Ege İzmir (35), Doğu Anadolu Erzurum (25), Güneydoğu Anadolu Gaziantep (27), Kastamonu (37), Kocaeli (41).
* Kurumsal hat herkese verilir; 0642 00100201'den başlayarak sırayla artar, ilk numaralar koordinatörlere (direktörler) verilir.
* TC Kimlik No alanına açıkça geçersiz test numarası yazılır (gerçek kişiyle çakışmaz).
* Sicil numarası yer kodları (A-24): Genel Müdürlük 0034, temsilcilikler 34 + plaka (Akdeniz 3407, Ege 3435, Doğu Anadolu 3425, Güneydoğu Anadolu 3427, Kastamonu 3437, Kocaeli 3441), Ankara Şube 0006 (Taylan: "0006").
* Akdeniz Temsilciliği'ndeki Yardım Hizmetleri Uzmanı kadrosu için Taylan'ın gerçek kaydı kullanılır; o kadroya Japon isimli kart açılmaz ve Taylan'ın mevcut bilgileri değiştirilmez (Taylan: "Gerçek kaydım kullanılsın").
* Kayıtlar normal kayıttır; demo işareti yoktur, test veya demo ortamı yoktur (Taylan: "test veya demo yok. herşey canlıya gidecek" · "Tamamen normal kayıt, işaret yok"). Gerçek personel girildiğinde İK bu kartları elle düzeltir veya pasifleştirir (A-34).

**Gerekçe:** Ekranlar ve organizasyon yapısı gerçekçi hacimde veriyle gösterilir; gerçek kişisel veri kullanılmaz.

**Reddedilen:**

* Verinin yalnız izole test veritabanında tutulması.
* Kayıtların demo olarak işaretlenip gerçek personelden önce silinmesi.
* Tüm lokasyonlarda 5 haneli dahili.

**Şema (metin):**
Demo kişi (Japon isim) → Personel kartı (A-36 alanları, uydurma) → doğum = işe giriş − 20 yıl · dahili = plaka + sıra (GM 34001…) · kurumsal hat 0642 00100201… (önce koordinatörler) · TC = geçersiz test no · canlıda normal kayıt (işaretsiz) → gerçek personel gelince İK düzeltir/pasifleştirir

**Durum:** Tamamlandı

### A-78 · 14.12.2026 — Fonksiyonel bağlılık: şube ve temsilcilik personeli Genel Merkez'deki ilgili müdürlüğe fonksiyonel bağlıdır; şemada fonksiyona göre kurum geneli görünüm

**Kaynak soru:** Taylan: "ayrıca fonkisyonel bağlılık işlemi var. Lojistik ve Dağıtım ile ilgili tüm alt birimler genel merkez Lojistik ve dağıtım müdürlüğünde ayrıca yapılacak ve ayrıca diğer müdürlüklerde de aynı şekillde. Organizasyon şemasında seçeklerden tüm kurumda Lojistik ve Dağıtım ile ilgii personeller ayrıca görünebilecek. İdari işler seçilince g. müdürlük şube ve temsilciiklerde ki personellerde aynı şekilde"

**Karar:**

* Personelin hiyerarşik bağlılığının (bulunduğu şube / temsilcilik / müdürlük) yanında fonksiyonel bağlılığı da tutulur.
* Lojistik ve Dağıtım ile ilgili tüm personel ve alt birimler, nerede olursa olsun, Genel Merkez Lojistik ve Dağıtım Müdürlüğüne fonksiyonel olarak bağlıdır. Diğer müdürlükler için de aynı kural geçerlidir (örn. İdari İşler, Bağışçı İlişkileri, Yardım Hizmetleri).
* Organizasyon şemasında bir seçim (müdürlük / fonksiyon) bulunur. Seçilen fonksiyonun Genel Müdürlük, şube ve temsilciliklerdeki tüm personeli kurum genelinde ayrıca görüntülenir (örn. "Lojistik ve Dağıtım" seçilince tüm kurumdaki lojistik personeli; "İdari İşler" seçilince Genel Müdürlük, şube ve temsilciliklerdeki idari işler personeli).

**Gerekçe:** Şube ve temsilcilik personeli günlük işte yerel yöneticiye, mesleki konularda Genel Merkez'deki ilgili müdürlüğe bağlı çalışır.

**Şema (metin):**
Personel → hiyerarşik: Şube/Temsilcilik/Müdürlük · fonksiyonel: GM ilgili müdürlük
Organizasyon şeması → \[Fonksiyon seç ▾\] → GM + Şube + Temsilcilikler'deki ilgili personel

**Unvan → fonksiyonel müdürlük eşlemesi (Taylan onayı, 14.12.2026: "Tablo onaylandı · İletişim ve Kayıt: bulunduğu ekibe göre (şube/temsilcilikte Bağışçı İlişkileri) · Çağrı Merkezi: Yardım Hizmetleri · Halkla İlişkiler: Kurumsal İletişim"):**

* Lojistik ve Dağıtım: Lojistik ve Dağıtım Yöneticisi, Uzmanı, Uzman Yardımcısı, Personeli; Ulus İrtibat Yöneticisi.
* İdari İşler: İdari İşler Yöneticisi; İdari İşler Kıdemli Uzmanı; Satın Alma Yöneticisi, Uzman Yardımcısı; Kalite Yönetim Sistemi Uzman Yardımcısı; Destek Hizmetleri Personeli; (şube) İnsan Kaynakları ve İdari İşler Yöneticisi.
* İnsan Kaynakları: İnsan Kaynakları Yöneticisi; (şube) İnsan Kaynakları ve İdari İşler Yöneticisi (iki görünümde de çıkar).
* Bağışçı İlişkileri: Bağışçı İlişkileri Yöneticisi, Uzmanı, Uzman Yardımcısı; Ayni Bağış Yöneticisi; Bağış Kayıt ve İletişim Uzmanı, Uzman Yardımcısı; Yetim Birimi Yöneticisi; Yetim İlişkileri Uzman Yardımcısı.
* Kurumsal İletişim: Kurumsal İletişim Uzmanı, Uzman Yardımcısı; Sosyal Medya Kıdemli Uzmanı, Uzman Yardımcısı; Grafik Tasarım Uzmanı; Grafik Uzman Yardımcısı; Dijital Medya ve Analiz Uzmanı; Kamera Kurgu Uzmanı; Halkla İlişkiler Uzmanı, Uzman Yardımcısı.
* Proje ve Etkinlikler: Proje ve Etkinlikler Uzmanı, Uzman Yardımcısı, Personeli; Gönüllü İlişkileri Yöneticisi.
* Yardım Hizmetleri: Yardım Hizmetleri Yöneticisi, Uzmanı, Uzman Yardımcısı; Sosyal Hizmet Uzmanı; Sosyal İnceleme Uzmanı; Sosyal Yardım Kayıt Uzmanı; Çağrı Merkezi Personeli.
* Mali İşler ve Finans: Muhasebe ve Finans Yöneticisi; Muhasebe Uzman Yardımcısı; Muhasebe ve Finans Uzman Yardımcısı.
* Uluslararası Faaliyetler: Uluslararası İlişkiler Yöneticisi, Uzmanı, Personeli; Uluslararası Faaliyetler Kıdemli Uzmanı, Uzmanı, Uzman Yardımcısı, Personeli; Uluslararası İlişkiler Operasyon Yöneticisi.
* Kaynak Geliştirme ve İletişim Direktörlüğü (müdürlük değil): Kaynak Geliştirme Kıdemli Uzmanı.
* İletişim ve Kayıt Uzmanı, Uzman Yardımcısı, Personeli: bulunduğu ekibe göre (Genel Merkez'de çalıştığı müdürlük; şube ve temsilcilikte Bağışçı İlişkileri).

**Durum:** Tamamlandı

### A-79 · 14.12.2026 — Organizasyon yapısı netleştirmeleri: Kurumsal Bağışçı İletişim Müdürlüğü, Akdeniz Temsilciliği, Proje ve Etkinlikler Müdürlüğü, Yetim Birimi, Gönüllü kaydı

**Kaynak soru:** Organizasyon açık soruları. Kalan soru cevapları: "1) Yetim Birimi: Bağışçı İlişkileri Müdürlüğü'ne bağlı · 2) Kocaeli uzmanı: birimi Kocaeli Temsilciliği · 3) Şube ekipleri: şubenin alt birimleri · 4) Şube Müdürü: Şube Yönetim Kurulu Başkanı'na bağlı · 5) Muhasebe: iki ayrı unvan kalsın". Taylan: "Kurumsal Bağışçı İletişim Müdürlüğü şemaya eklenecek · Temsilciliğin adı Akdeniz · Gönüllü kaydı şemadan çıkarılacak · Müdürlüğün adı Proje ve Etkinlikler · Yetim ayrı bir birim."

**Karar:**

* Kurumsal Bağışçı İletişim Müdürlüğü organizasyon şemasına eklenir; Kaynak Geliştirme ve İletişim Direktörlüğüne bağlıdır.
* Temsilciliğin adı Akdeniz Temsilciliğidir (şehri Antalya, A-77).
* Gönüllü kaydı organizasyon şemasından çıkarılır.
* Müdürlüğün adı Proje ve Etkinlikler Müdürlüğüdür.
* Yetim, ayrı bir birimdir (Yetim Birimi) ve Bağışçı İlişkileri Müdürlüğüne bağlıdır.
* Kocaeli Temsilcisi'ne bağlı Lojistik ve Dağıtım Uzmanının birimi Kocaeli Temsilciliğidir.
* Ankara Şube içindeki ekipler (Yardım Hizmetleri, Lojistik ve Dağıtım, Bağışçı İlişkileri, İK ve İdari İşler, Muhasebe ve Finans, Uluslararası İlişkiler, Ulus İrtibat, Yetim) şubenin alt birimleridir; başlarında ilgili Yönetici bulunur.
* Şube Müdürü, Şube Yönetim Kurulu Başkanı'na bağlıdır.
* "Muhasebe Uzman Yardımcısı" ve "Muhasebe ve Finans Uzman Yardımcısı" iki ayrı unvan olarak kalır.

**Gerekçe:** Sistem kurumun fiilî yapısına ve kullanılan adlara uyar.

**Şema (metin):**
Kaynak Geliştirme ve İletişim Direktörlüğü → Bağışçı İlişkileri · Kurumsal İletişim · Proje ve Etkinlikler · Kurumsal Bağışçı İletişim · Yetim Birimi (ayrı birim)
Şube ve Temsilcilikler → Akdeniz Temsilciliği (Antalya) · Kocaeli Temsilciliği
Şube Yönetim Kurulu Başkanı → Şube Müdürü → Şube alt birimleri (her birinin Yöneticisi)
Bağışçı İlişkileri Müdürlüğü → Yetim Birimi

**Durum:** Tamamlandı

### A-80 · 14.12.2026 — Üst yönetim bağlılıkları: Şube Başkanları, Rehberlik ve Denetim Koordinatörü ve Genel Müdür Genel Başkan'a; diğer herkes Genel Müdür'e bağlı; denetim personeli İç Denetçi

**Kaynak soru:** Taylan: "Rehberlik ve Denetim Koordinatörü Genel Başkana Bağlı , bu birimin personeli de İç Denetçi Rehberlik ve Denetim Koordinatörlüğü"

**Karar:**

* Rehberlik ve Denetim Koordinatörlüğünün başında Rehberlik ve Denetim Koordinatörü bulunur ve Genel Başkan'a bağlıdır.
* Genel Başkan'a doğrudan bağlı olanlar: Şube Başkanları, Rehberlik ve Denetim Koordinatörü, Genel Müdür (Taylan: "Şube başkanları ve Rehberlik ve denetim koor genel başkana bağlı. Genel Müdürde Genel Başkana bağlı diğer herkes genel müdüre bağlı").
* Diğer herkes Genel Müdür'e bağlıdır. Şube hattı ayrıdır: Şube Yönetim Kurulu Başkanı = Şube Başkanı (Taylan: "Şube YK Başkanı Demek Şube Başkanı demektir."); Genel Başkan → Şube Başkanı → Şube Müdürü → şube alt birimleri (A-79). Temsilcilikler Genel Müdür'e bağlıdır. Şube personelinin Genel Merkez müdürlüklerine fonksiyonel bağlılığı A-78'e göredir.
* Yeni unvan: Genel Başkan. Genel Başkan, Yönetim Kurulu Başkanıdır (Taylan: "Genel Başkan, Yönetim Kurulu Başkanı").
* Rehberlik ve Denetim Koordinatörlüğünde 1 İç Denetçi vardır (Taylan: "1").
* Birimin personelinin unvanı İç Denetçidir.
* Yeni unvanlar: Rehberlik ve Denetim Koordinatörü, İç Denetçi.

**Gerekçe:** İç denetim, Genel Müdürlükten bağımsız olarak üst yönetime bağlı çalışır.

**Şema (metin):**
Genel Başkan (= YK Başkanı) → Şube Başkanı (= Şube YK Başkanı) → Şube Müdürü → şube alt birimleri
                         → Rehberlik ve Denetim Koordinatörü → İç Denetçi (1)
                         → Genel Müdür → direktörlükler, temsilcilikler, diğer herkes

**Durum:** Tamamlandı

## Açık konular

* Migration 034 ve 035 sunucuda uygulanacak (Taylan uygular); ardından sunucu eşitleme kontrolü.
* Rol tasarımı (A-72): görev yetkileri listesi ve açtıkları ekranlar; vekalet kodu bunu bekliyor.

## KAR-001 — 13.12.2026 · Onaylı ortak karar yönetimi

Kullanıcı kararı: onaylanan kararın ayrıntısı tek yetkili ilgili modül tasarım veya konuya ait CURRENT belgesinde; özeti, karar kodu ve kaynak/issue bağlantısı [Merkezi Karar Yönetimi — CURRENT](<https://linear.app/taylankasimbasoglu/document/merkezi-karar-yonetimi-current-2eb76d0581e4>) içinde tutulur. Yalnız yürürlükteki kararlar ve kimlikleri korunur; geçersiz karar içerikleri, eski karar satırları ve yenilendi notları kaldırılır. Öneri, karar onayı ve uygulama ayrı statülerdir. Modüller arası karar tek asıl kaynağa bağlanır. Her oturumda dört ortak belge ve ilgili modül kararı okunur. Geçmiş karar uzlaştırması: [GOV-01](<https://linear.app/taylankasimbasoglu/issue/EXA-65>).