> **SALT OKUNUR KOPYA** — Düzenleme yalnız Linear'da yapılır. Bu dosyaya elle karar eklenmez.
> **Belge:** Belge Koçan Yönetimi — Tasarım Dokümanı
> **Kaynak:** <https://linear.app/taylankasimbasoglu/document/belge-kocan-yonetimi-tasarim-dokumani-6d2ee063eab3>
> **Linear kimliği:** `030c2ed5-4cf6-41c9-b173-0c5b945c21df`
> **Sürüm (Linear updatedAt):** `2026-12-13T19:47:36.024Z`
> **İçerik SHA-256:** `fd0b628bd728a73598ea4a6293d6b37cf096205b3490e484bda4f57ec1b4c2fe` (yalnız bu üst bilgiden sonraki özgün içerik üzerinden)
> **Yetkili kaynak:** Linear

<!-- AIDEXA-GOVERNANCE-HEADER-END -->
> [!NOTE]
> Bağlantı: [Docs tasarım belgesi](<https://claude.ai/artifact/2iGom4AxLgCZ7oQCEh71Qg>)
> Bu belge modülün kararlarını ve kurallarını içerir. Ekran tasarımları daha sonra ayrıca kaydedilecektir. Kararlar sayfanın sonundaki "Karar günlüğü" bölümündedir.

**İşler:** [BKY-1 Belge Koçan Yönetimi modülü](<https://linear.app/taylankasimbasoglu/issue/BKY-1/belge-kocan-yonetimi-modulu>) · [BKY-2 Stok girişi ve koçanlar](<https://linear.app/taylankasimbasoglu/issue/BKY-2/stok-girisi-ve-kocanlar>) · [BKY-3 Talep ve onay](<https://linear.app/taylankasimbasoglu/issue/BKY-3/talep-ve-onay>) · [BKY-4 Transferler](<https://linear.app/taylankasimbasoglu/issue/BKY-4/transferler>) · [BKY-5 Kullanım, iptal, zayi ve çelişki](<https://linear.app/taylankasimbasoglu/issue/BKY-5/kullanim-iptal-zayi-ve-celiski>) · [BKY-6 Raporlar](<https://linear.app/taylankasimbasoglu/issue/BKY-6/raporlar>) · [BKY-7 Rol, kapsam ve yönetim](<https://linear.app/taylankasimbasoglu/issue/BKY-7/rol-kapsam-ve-yonetim>)

**Diğer belgeler:** [Karar ve Entegrasyon Kontrol Listesi — CURRENT](<https://linear.app/taylankasimbasoglu/document/karar-ve-entegrasyon-kontrol-listesi-current-b9c6dc373373>) · [Sohbet · Belge Koçan Yönetimi — İş Listesi](<https://linear.app/taylankasimbasoglu/document/sohbet-belge-kocan-yonetimi-is-listesi-cc60f4a0c425>)

## 1. Amaç ve kapsam

Belge Koçan Yönetimi modülü; derneğin basılı belgelerinin (makbuz, pusula, alındı ve teslim belgeleri) stoğa girişini, talebini, transferini, kullanımını, iptal ve zayi kayıtlarını ve raporlarını yönetir. Hangi belgenin, hangi koçanın, kimin sorumluluğunda ve nerede olduğu her adımda izlenir. Modül YOP ile bütünleşiktir: kullanıcı, rol, birim ve kullanım bilgisi YOP'tan gelir.

**Yönetilen altı belge**

| Belge | Sahibi (sorumlu müdürlük) | Kullanan birimler | Biçim | Sayım birimi |
| -- | -- | -- | -- | -- |
| Ayni Yardım Teslim Belgesi | Lojistik ve Dağıtım Müdürlüğü | Lojistik ve Dağıtım | A4 | Paket |
| Ayni Bağış Alındı Belgesi | Lojistik ve Dağıtım Müdürlüğü | Lojistik ve Dağıtım | A4 | Paket |
| Gider Pusulası | Muhasebe ve Finans Müdürlüğü | Muhasebe ve Finans, Lojistik ve Dağıtım | Cilt: 50 asıl + 50 koçan yaprağı | Koçan |
| Gider Makbuzu | Muhasebe ve Finans Müdürlüğü | Muhasebe ve Finans, Yardım Hizmetleri | Cilt: 50 asıl + 50 koçan yaprağı | Koçan |
| Gider Makbuzu A4 | Muhasebe ve Finans Müdürlüğü | Muhasebe ve Finans, Yardım Hizmetleri | A4 | Paket |
| Dernek Gelirleri Alındı Belgesi | Muhasebe ve Finans Müdürlüğü | Bağışçı İlişkileri | Cilt: 50 belge × 3 nüsha (bağışçı, işlem, koçan dibi; K-87) | Koçan |

**Genel akış.** İhtiyaç belirlenir, Yönetim Kurulu karar verir, belgeler matbaada bastırılır, Sayman sayar ve onaylar, belgeler ilgili müdürlüğün deposunda muhafaza edilir. Talep gelir, onaylanır ve transfer Belge Koçan Zimmet Transfer Tutanağı ile yapılır. Tutanak çıktığında stok sorumluluğu alan birimin sorumlusuna geçer. Zimmeti, belgeyi veren yetkili yapar: yapılar arası transferde gönderen yapının yetkilisi, yapı içinde depo sorumlusu (GM Belge Yöneticisi, Şube Belge Yöneticisi, Belge Sorumlusu) (K-40); İlgili müdürlük müdürü ve Şube birim müdürü depo sorumlusu değildir, onay ve izleme rolündedir. Ayrıntılar K-02 ve K-03'tedir.

**Depoda bekleyen belgelerin sorumluları.** Şube: Şube Belge Yöneticisi ve Şube birim müdürü (alt sorumlular: İdari İşler sorumlusu ve Şube Müdürü). Temsilcilik: Temsilci ve Belge Sorumlusu. Genel Merkez: Belge Yöneticisi veya İlgili müdürlük müdürü. Her belge sahibi müdürlüğün kendi Belge Yöneticisi vardır ve yalnız kendi müdürlüğünün belgelerini yönetir ve onaylar (K-48).

## 2. YOP girişi ve menü yapısı

* YOP sol menüsünde modül grupları arasında Lojistik Yönetimi'nin altında, Yardım Merkezi'nin üstünde tek "Belge Koçan Yönetimi" girişi vardır; alt menüsü ve oku yoktur.
* Basınca modül yeni sekmede kendi menüsüyle açılır ve role göre açılış ekranı (Genel Durum yetkisi olan rollerde Genel Durum, öteki rollerde Görevlerim) gelir. YOP sekmesi açık kalır; iki sayfada birlikte çalışılır.
* Modülde "YOP'a dön" bağlantısı yoktur. Ek giriş ve ayrı oturum yoktur; rol ve yetkiler YOP oturumundan gelir.
* Satırda yalnız belge koçanı simgesi bulunur; yeni sekme simgesi (↗) ve bekleyen iş rozeti yoktur.

## 3. Roller, kapsam ve Rol yetkileri

**12 rol.** Genel Merkez: GM Belge Yöneticisi, İlgili müdürlük müdürü, GM alt birim personeli, Denetmen (salt okunur), Admin (tam yetki). Şube: Şube Belge Yöneticisi, Şube birim müdürü, Şube Müdürü, Şube alt birim personeli. Temsilcilik: Belge Sorumlusu, Temsilci, Temsilcilik alt birim personeli.

**Üç katman kuralı.** (1) Ekran erişimi Rol yetkileri tablosundan gelir; tabloyu yalnız Admin değiştirir. (2) Kapsam kullanıcının YOP'taki yapı ve biriminden gelir: GM Belge Yöneticisi, İlgili müdürlük müdürü, Denetmen ve Admin tüm yapıları; şube rolleri yalnız kendi şubesini; temsilcilik rolleri yalnız kendi temsilciliğini; alt birim personeli yalnız kendi zimmetini görür. Kapsamı tek yapı olana birim filtresi sabit görünür (seçilemez). (3) Onay düğmesini Onay akışlarına göre yalnız sıradaki onaycı görür.

**Görevlerim ve Genel Durum.** Sol menüde Genel Durum en üstte, hemen altında Görevlerim durur; Genel Durum yetkisi olan rollerde modül açılınca Genel Durum, öteki rollerde Görevlerim açılır. İki ekran ayrıdır. Her rolün kendi Görevlerim ekranı vardır (12 rol, 12 ayrı pano). Görevlerim ekranları (12 pano; ortak ekran yoktur): GM Belge Yöneticisi, İlgili müdürlük müdürü, GM Alt birim personeli, Denetmen, Admin, Şube Belge Yöneticisi, Şube birim müdürü, Şube Müdürü, Şube Alt birim personeli, Belge Sorumlusu, Temsilci, Temsilcilik Alt birim personeli. Şube birim müdürünün Görevlerim ekranı İlgili müdürlük müdürü ekranının şube kapsamlı hâlidir (K-26, K-30). GM Belge Yöneticisi ve Şube Belge Yöneticisi'nin kapsamı roldendir (K-26). Görevlerim kişinin "bugün ne yapmam gerekiyor" ekranıdır; Genel Durum genel durum ve analiz ekranı olarak ayrıdır (K-30); Dikkat gerektirenler yalnız Görevlerim ekranının Dikkat sekmesindedir, Genel Durum'da ve başka hiçbir ekranda yer almaz (K-30). Görevlerim iki sekmedir: Görevlerim (Yapmam gerekenler ve Onayımı / işlemimi bekleyenler) ve Dikkat (Dikkat gerektirenler kartları); sekmelerin sağ üstünde toplam sayı rozeti yazar (K-30). Yapmam gerekenler ve Dikkat kutuları küçük ve eşit boyuttadır ve nötrdür (beyaz ve gri); renk yalnız durumu gösterir: iş yoksa kart ve halkalı grafik gri, bekleyen iş varsa rozet ve halka sarı, süresi geçen (24 saat bekleyen) iş ya da açık çelişki varsa rozet kırmızıdır; gecikme süresi Ayarlar'dan güncellenebilir (K-30). Denetmenin Görevlerim ekranı salt okunur izleme ekranıdır (K-31). Admin'in ayrı Görevlerim ekranı vardır (K-32). Her ekranda başlığın yanındaki "Yetkiler" düğmesi, seçili rolün o ekrandaki durumunu ve işlevleri kullanabilen rolleri gösterir (K-33).

**Rol × ekran tablosu** (Rol yetkileri ekranından; İşlem = ekranı kullanır ve işlem yapar, Görür = salt okunur, — = ekran yok). Tabloyu yalnız Admin düzenler; hücreye bastıkça İşlem, Görür, Yok olarak değişir. Görevlerim satırı ve Admin'in Rol yetkileri hücresi sabittir. Tanımlar, Ayarlar, Görünüm ve Rol yetkileri yalnız Admin rolündedir.

| Ekran | GM Belge Yöneticisi | İlgili müdürlük müdürü | GM alt birim personeli | Denetmen | Admin | Şube Belge Yöneticisi | Şube birim müdürü | Şube Müdürü | Şube alt birim personeli | Belge Sorumlusu | Temsilci | Temsilcilik alt birim personeli |
| -- | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- |
| Genel Durum | İşlem (tüm birimler, yalnız kendi müdürlüğünün belge türleri; K-59) | İşlem | — | Görür | İşlem | İşlem | İşlem | İşlem | — | İşlem | İşlem | — |
| Görevlerim | İşlem | İşlem | İşlem | Görür | İşlem | İşlem | İşlem | İşlem | İşlem | İşlem | İşlem | İşlem |
| **Talep** |  |  |  |  |  |  |  |  |  |  |  |  |
| Talep oluşturma yetkisi | İşlem | — | İşlem | — | — | İşlem | — | — | İşlem | İşlem | — | İşlem |
| Taleplerim / Talepler | İşlem | İşlem | İşlem | Görür | İşlem | İşlem | İşlem | İşlem | İşlem | İşlem | İşlem | İşlem |
| Gelen talepler (onay) | İşlem | İşlem | — | Görür | İşlem | İşlem | İşlem | İşlem | — | İşlem | İşlem | — |
| **Belge Stoğu** |  |  |  |  |  |  |  |  |  |  |  |  |
| Koçan Belge Listesi | İşlem | İşlem | — | Görür | İşlem | İşlem | İşlem | İşlem | — | İşlem | İşlem | — |
| Zimmetli | İşlem | İşlem | İşlem | Görür | İşlem | İşlem | İşlem | İşlem | İşlem | İşlem | İşlem | İşlem |
| Zimmetsiz | İşlem | İşlem | İşlem | Görür | İşlem | İşlem | İşlem | İşlem | İşlem | İşlem | İşlem | İşlem |
| **İşlemler** |  |  |  |  |  |  |  |  |  |  |  |  |
| Stok girişi | İşlem | İşlem | — | Görür | İşlem | İşlem | İşlem | — | — | — | — | — |
| Kullanımlar | İşlem | İşlem | İşlem | Görür | İşlem | İşlem | İşlem | İşlem | İşlem | İşlem | İşlem | İşlem |
| İade işlemleri | İşlem | İşlem | İşlem | Görür | İşlem | İşlem | İşlem | İşlem | İşlem | İşlem | İşlem | İşlem |
| **Transferler** |  |  |  |  |  |  |  |  |  |  |  |  |
| Gelen transferler · GM ve Şube | İşlem | İşlem (onay) | İşlem (yalnız iç transferler) | Görür | İşlem | İşlem | İşlem (onay) | İşlem (onay; Şube birim müdürü tanımsızsa) | İşlem (yalnız iç transferler) | — | — | — |
| Giden transferler · GM ve Şube | İşlem | İşlem | İşlem | Görür | İşlem | İşlem | İşlem | İşlem | İşlem | — | — | — |
| Gelen transferler · Temsilcilik | — | — | — | — | İşlem | — | — | — | — | İşlem | İşlem (onay) | İşlem (yalnız iç transferler) |
| Giden transferler · Temsilcilik | — | — | — | — | İşlem | — | — | — | — | İşlem | İşlem | İşlem |
| **Klasör İşlemleri** |  |  |  |  |  |  |  |  |  |  |  |  |
| Klasör İşlemleri | İşlem | Görür | Görür | Görür | Görür (Sırtlıklar: İşlem) | İşlem | Görür | Görür | Görür | İşlem | Görür | Görür |
| **Raporlar** |  |  |  |  |  |  |  |  |  |  |  |  |
| Birim bazlı stok | İşlem | İşlem | — | Görür | İşlem | İşlem | İşlem | İşlem | — | İşlem | İşlem | — |
| Koçan Takip Listesi | İşlem | İşlem | — | Görür | İşlem | İşlem | İşlem | İşlem | — | İşlem | İşlem | — |
| Stok girişleri | İşlem | İşlem | — | Görür | İşlem | İşlem | İşlem | İşlem | — | İşlem | İşlem | — |
| Stok çıkışları | İşlem | İşlem | — | Görür | İşlem | İşlem | İşlem | İşlem | — | İşlem | İşlem | — |
| Belge koçan kullanımı | İşlem | İşlem | — | Görür | İşlem | İşlem | İşlem | İşlem | — | İşlem | İşlem | — |
| İptal ve zayi raporu | İşlem | İşlem | — | Görür | İşlem | İşlem | İşlem | İşlem | — | İşlem | İşlem | — |
| Alınan zimmetler | İşlem | İşlem | — | Görür | İşlem | İşlem | İşlem | İşlem | — | İşlem | İşlem | — |
| İade edilen zimmetler | İşlem | İşlem | — | Görür | İşlem | İşlem | İşlem | İşlem | — | İşlem | İşlem | — |
| Zimmet tutanakları | Görür (yalnız taraf olduğu / kapsamındaki tutanaklar) | Görür (yalnız taraf olduğu / kapsamındaki tutanaklar) | Görür (yalnız taraf olduğu / kapsamındaki tutanaklar) | Görür (tümü) | Görür (tümü) | Görür (yalnız taraf olduğu / kapsamındaki tutanaklar) | Görür (yalnız taraf olduğu / kapsamındaki tutanaklar) | Görür (yalnız taraf olduğu / kapsamındaki tutanaklar) | Görür (yalnız taraf olduğu / kapsamındaki tutanaklar) | Görür (yalnız taraf olduğu / kapsamındaki tutanaklar) | Görür (yalnız taraf olduğu / kapsamındaki tutanaklar) | Görür (yalnız taraf olduğu / kapsamındaki tutanaklar) |
| Transfer raporu | İşlem | İşlem | — | Görür | İşlem | İşlem | İşlem | İşlem | — | İşlem | İşlem | — |
| Klasör raporu | Görür | Görür | Görür | Görür | Görür | Görür | Görür | Görür | Görür | Görür | Görür | Görür |
| Çelişki raporu | İşlem | İşlem | İşlem | Görür | İşlem | İşlem | İşlem | İşlem | İşlem | İşlem | İşlem | İşlem |
| **Ayarlar ve Tanımlar** |  |  |  |  |  |  |  |  |  |  |  |  |
| Tanımlar | — | — | — | — | İşlem | — | — | — | — | — | — | — |
| Rol yetkileri | — | — | — | — | İşlem | — | — | — | — | — | — | — |
| Ayarlar | — | — | — | — | İşlem | — | — | — | — | — | — | — |
| Görünüm | — | — | — | — | İşlem | — | — | — | — | — | — | — |
| Formlar | — | — | — | — | İşlem | — | — | — | — | — | — | — |

**Belge Stoğu > Zimmetli notu.** Herkes rolüne göre görür: alt birim kendi zimmetini, Belge Sorumlusu ve Şube Belge Yöneticisi verdiklerini, üst amirler tümünü.

**Talep oluşturma yetkisi notu.** Menü adı bu yetkiye bağlıdır: yetkisi olan rolde "Taleplerim" (talep açar, kendi taleplerini izler), yetkisi olmayan rolde "Talepler" (kapsamındaki tüm talepleri ve aşamalarını izler); Gelen talepler (onay) ayrı kalır (K-55).

## 4. Koçan kuralı ve stok girişi

* Koçan: 50 yaprak. Numaralar ...01 ile başlayıp ...50 ile, ya da ...51 ile başlayıp ...00 ile biter. Son = ilk + toplam × 50 − 1. Paket belgelerde adet 500'dür (Tanımlar'dan).
* Stok girişi ekranı: Yön.Kur. Kararı ve Karar Tarihi, yer seçimi (Genel Merkez veya Şube), belge satırları, Listele, Stoklara ekle.
* Her müdürlüğe ayrı Stok Giriş Zimmet Belgesi numarası verilir; stoklar Belge Stoğu > Zimmetli ve Zimmetsiz ekranlarına yansır.
* Koçan Belge Listesi: zimmet bilgisi ve zimmet durumuna göre süzme. Koçan durumları: Stokta, Aktif, Pasif, İptal, Zayi.
* Belge Stoğu > Zimmetli herkese rolüne göre açıktır (Şube Müdürü dahil; Denetmen salt okunur); Belge Stoğu > Zimmetli ekranında, iki sekme: Zimmette, İade edilen zimmetler (Zimmet iadeleri listesi; K-06, K-35). Koçan Belge Listesi ve Zimmetsiz de Belge Stoğu menüsündedir; Klasöre takılanlar Klasör İşlemleri (üst menü) ekranındadır (K-69).
* Barkod okuma bu modülün kapsamı dışındadır; matbaada basılan belgelerde barkod yoktur, belge ve koçan numaraları elle girilir (K-37).
* Kararlar: K-04, K-05, K-06, K-07, K-37.

## 5. Talep ve onay

* Yeni talep: çok belgeli talep; belgeler sorumlu müdürlüğe göre gruplanır, her müdürlük için ayrı talep oluşur (K-08). Şube talebinde "Talep nereden" seçilir (K-09).
* Onay zincirleri: GM talebi (Birim Talebi, Belge Yöneticisi, İlgili müdürlük müdürü); Şube talebi (Birim talebi, Şube Belge Yöneticisi, Şube birim müdürü — tanımlı değilse Şube Müdürü: 2 onay, sırayla; Şube Müdürü, Şube birim müdürü tanımlıyken izler; ardından Teslim ve Zimmet Transfer Tutanağı); Temsilcilik talebi (Birim Talebi, Belge Sorumlusu, Temsilci, GM Belge Yöneticisi, İlgili müdürlük müdürü).
* Taleplerim, Gelen talepler ve Talep detayı kuralları (K-10). Onaylar tamamlanınca talep Giden transferler ekranına düşer.
* Varsayılan onay akışları (işlem × yapı tablosu) K-49'dadır; belge sahibi her müdürlüğün kendi Belge Yöneticisi vardır (K-48). Talep oluşturma yetkisi ve menü adı K-55'tedir.

## 6. Transferler

* Gelen ve Giden transferler GM ve Şube için ortak, Temsilcilik için ayrıdır (K-11).
* Giden transferler: Dış transfer, İç transfer, Zimmet iade transferi sekmeleri. Zimmet iade transferi ve İade işlemleri K-35'tedir (K-12, K-13).
* Gelen transferler: dış gelen transfer iki onayla teslim alınır: depo sorumlusu sayar ve teslim alır (1. onay), Müdür / Şube birim müdürü / Temsilci 2. onayı verir; tutanak ve stok girişi 2. onayda olur (K-14); alt birim personeli dış gelen transferleri görmez, yalnız kendisine BY/BS'nin gönderdiği iç transferleri ve iç transfer iadelerini görür; kısmi kabul; eksikler aynı talebe bağlı yeni transferle gelir (K-14).
* Temsilcilik dış transferi: bir temsilcilik başka temsilcilikten veya şubeden belge isteyebilir ve onlara gönderebilir.
* Transfer kuralı (K-36): transfer onaylanmış bir talebe bağlı yapılır (iç transfer, zimmet iade transferi ve GM'nin talepsiz transferi hariç); liste onaylanmadan Transfer et açılmaz; onaylanan miktardan fazlası transfer edilemez; yalnız gönderen deposunda "Stokta" olan koçanlar transfer edilir; sorumluluk ve Belge Koçan Zimmet Transfer Tutanağı teslim alınınca geçer; eksik varsa kısmi kabul edilir; onaylanan miktardan az transfer edilirse talep "Kısmen transfer edildi" durumunda açık kalır.

## 7. Kullanım, iptal, zayi

* Kullanımlar YOP'tan otomatik çekilir; durumlar Kullanıldı, İptal edildi, Zayi edildi (K-15).
* Manuel kayıt (kullanım, iptal, zayi) Kullanım Ekle düğmesiyle girilir ve üç aşamalı onaya gider (K-16).
* Rol görünürlüğü ve kapsam K-17'dedir.
* Klasöre takılanlar: Ayni Yardım Teslim Belgesi ve Ayni Bağış Alındı Belgesi kullanılınca ilgili dosyaya / klasöre takılır; liste Kullanımlar kayıtlarından oluşur, kontrol edenler "Klasörde doğrulandı" işaretler (K-34); liste Klasör İşlemleri (üst menü) ekranının Klasördekiler sekmesindedir (K-69).

## 8. Çelişki

* Çelişki ara: yazım hataları ve tarih uyuşmazlığı (K-18).
* E-posta kuralları ve rol kapsamı (K-19).
* Varsayılan olarak her gün 18:00 otomatik tarama (saat ve sıklık Ayarlar'dan değiştirilir; K-80) ve "Çelişki raporu almalısınız" bildirimi (K-20).
* Düzeltme YOP ile iki yönlü eşitlenir (K-21). Çelişki raporu: Açık, E-posta gönderildi, Düzeltildi (K-22).

## 9. Raporlar

Genel Durum menünün en üstündedir, Raporlar altında değildir. Raporlar (12 rapor; gruplu menü: Stok, Kullanım, Zimmet ve iade, Transfer, Klasör, Denetim; K-73): Birim bazlı stok, Koçan Takip Listesi (K-75), Stok girişleri, Stok çıkışları, Belge koçan kullanımı, İptal ve zayi raporu, Alınan zimmetler, İade edilen zimmetler, Zimmet tutanakları, Transfer raporu, Klasör raporu, Çelişki raporu. Her rapor dışa aktarılır (K-23).

## 10. Ayarlar ve Tanımlar

**Onay akışları** (Tanımlar > Onay akışları; 10 akış; adımlarını yalnız Admin düzenler). Akışların adımları aşağıdadır; işlem × yapı varsayılan onay zincirleri K-49'dadır.

**1. GM talep**

* *Bölüm: Onay*

1. Adım: Birim talep kaydı açar — GM birimi
2. Karar: Belge Yöneticisi onaylar mı? — Önceki verilen belgeleri kontrol eder · Hayır dalı: Talep kapanır (Kapatma sebebi yazılır)
3. Karar: İlgili müdürlük müdürü onaylar mı? — Belgenin müdürlüğünün müdürü · Hayır dalı: Talep kapanır (Kapatma sebebi yazılır)

* *Bölüm: Onay sonrası · Transfer*

4. Adım: Belge koçan teslim edilir — Belge Yöneticisi → Birim Sorumlusu
5. Adım: Talep biten belgeler kayda işlenir — Belge Yöneticisi
6. Sonuç: Zimmet birim sorumlularına geçer

**2. Şube talep**

* *Bölüm: Onay*

1. Adım: Birim talep kaydı açar — Şube birimi
2. Karar: Şube Belge Yöneticisi onaylar mı? · Hayır dalı: Talep kapanır (Kapatma sebebi yazılır)
3. Karar: Şube birim müdürü onaylar mı? — Belgenin sorumlu müdürlüğüne göre şubedeki müdür; tanımlı değilse Şube Müdürü onaylar (Şube Müdürü, Şube birim müdürü tanımlıyken izler) · Hayır dalı: Talep kapanır (Kapatma sebebi yazılır)

* *Bölüm: Onay sonrası · Transfer*

4. Adım: Belge koçan teslim edilir — Şube Belge Yöneticisi → Birim Sorumlusu
5. Sonuç: Zimmet Transfer Tutanağı düzenlenir

**3. Temsilcilik talep**

* *Bölüm: Onay*

1. Adım: Birim talep eder — Lojistik, Bağışçı İlişkileri veya yardım alan sorumlusu
2. Karar: Belge Sorumlusu onaylar mı? · Hayır dalı: Talep kapanır (Kapatma sebebi yazılır)
3. Karar: Temsilci onaylar mı? · Hayır dalı: Talep kapanır (Kapatma sebebi yazılır)
4. Karar: GM Belge Yöneticisi kabul eder mi? · Hayır dalı: Talep kapanır (Kapatma sebebi yazılır)
5. Karar: İlgili müdürlük müdürü onaylar mı? — Belgenin müdürlüğünün müdürü · Hayır dalı: Talep kapanır (Kapatma sebebi yazılır)

* *Bölüm: Onay sonrası · Transfer*

6. Adım: Sevkiyat başlatılır — GM Belge Yöneticisi
7. Adım: Alıcının Gelen transferler ekranına düşer — Belge Sorumlusu sayar ve teslim alır (1. onay); Temsilci onaylar (2. onay; Görevlerim'de Teslim onayı); dış gelen transferi yalnız Belge Sorumlusu görür, alt birim görmez
8. Karar: Eksiksiz teslim alınır mı? — Belge Sorumlusu sayar · Hayır dalı: 8a · Kısmi kabul (Eksik bildirilir); 8b · Eksik sevk edilir (İlgili müdürlük müdürü ve temsilci onayı); 8c · Talep kapanır (Bildiren kişinin onayıyla)
9. Sonuç: Talep tamamlanır — 2. onayda Belge Koçan Zimmet Transfer Tutanağı yazdırılır, stok girişi yapılır, sorumluluk geçer

**4. GM stok alımı**

1. Adım: İhtiyaç talebi açılır — İlgili müdürlük
2. Adım: Yönetim Kurulu onaylar — Karar no ve tarihi
3. Adım: Matbaadan belgeler gelir — Matbaa teslim eder
4. Adım: Sayar, teslim alır ve onaylar — Sayman
5. Sonuç: Genel Merkez stoğuna alınır — Belge Yöneticisi veya İlgili müdürlük müdürü

**5. Şube stok alımı**

1. Adım: Şube ihtiyaç talebi açılır — Şube ilgili birim
2. Adım: Şube Yönetim Kurulu onaylar
3. Adım: Matbaadan belgeler gelir — Matbaa teslim eder
4. Adım: Sayar, teslim alır ve onaylar — Sayman
5. Sonuç: Şube stoğuna alınır — Şube Belge Yöneticisi (2 kişi)

**6. Kullanım / iptal / zayi**

* *Başlık: Temsilcilik* — Belge Sorumlusu kaydı kendisi girerse ilk onay adımı atlanır.

1. Adım: Kullanım / İptal / Zayi kaydı girilir — Alt birim (zimmetindeki belge için) veya Belge Sorumlusu
2. Karar: Belge Sorumlusu onaylar mı? · Hayır dalı: Kayıt reddedilir (Kaydı girene bildirim gider)
3. Karar: Temsilci onaylar mı? · Hayır dalı: Kayıt reddedilir (Kaydı girene bildirim gider)
4. Sonuç: Belge zimmetten ve stoktan düşer — Koçan Belge Listesi ve Kullanımlar güncellenir

* *Başlık: Şube* — Şube Belge Yöneticisi kaydı kendisi girerse ilk onay adımı atlanır.

5. Adım: Kullanım / İptal / Zayi kaydı girilir — Alt birim (zimmetindeki belge için) veya Şube Belge Yöneticisi
6. Karar: Şube Belge Yöneticisi onaylar mı? · Hayır dalı: Kayıt reddedilir (Kaydı girene bildirim gider)
7. Karar: Şube birim müdürü onaylar mı? — Tanımlı değilse Şube Müdürü onaylar (iki onay farklı kişilerde kalır); Şube Belge Yöneticisi 2. onayı vermez; Şube Müdürü, Şube birim müdürü tanımlıyken onay vermez, kayıtları izler · Hayır dalı: Kayıt reddedilir (Kaydı girene bildirim gider)
8. Sonuç: Belge zimmetten ve stoktan düşer — Koçan Belge Listesi ve Kullanımlar güncellenir

* *Başlık: Genel Merkez* — Belge Yöneticisi kaydı kendisi girerse ilk onay adımı atlanır. Belge sahibi müdürlüğün zinciri uygulanır; varsayılan zincirler K-49'dadır.

 9. Adım: Kullanım / İptal / Zayi kaydı girilir — Alt birim sorumlusu (zimmetindeki belge için) veya Belge Yöneticisi
10. Karar: Belge Yöneticisi onaylar mı? · Hayır dalı: Kayıt reddedilir (Kaydı girene bildirim gider)
11. Karar: İlgili müdürlük müdürü onaylar mı? · Hayır dalı: Kayıt reddedilir (Kaydı girene bildirim gider)
12. Sonuç: Belge zimmetten ve stoktan düşer — Koçan Belge Listesi ve Kullanımlar güncellenir

**7. Çelişki**

1. Otomatik: Varsayılan her gün 18:00 otomatik çelişki taraması (saat ve sıklık Ayarlar'dan değişir; K-80) — Sistem (Ayarlar > Onay ve kayıt kuralları)
2. Karar: Çelişki var mı? · Hayır dalı: İşlem yok (Rapor boş kalır)
3. Adım: Bildirim: "Çelişki raporu almalısınız" — Bildirim ayarlarındaki roller
4. Adım: Bildirime basılır — Kullanımlar ekranında Çelişki ara butonuna gelinir
5. Adım: Çelişki raporu alınır — Birim ve alt birim seçilir; kapsam role göre
6. Karar: Raporu alan alt birim sorumlusu mu? · Hayır dalı: E-posta gönderilir (Alıcılar K-19 kuralına göre)
7. Adım: Alt birim sorumlusu düzeltir — Kullanımlar listesinde kalem (Düzenle) ikonu veya YOP; e-posta gönderemez
8. Sonuç: Düzeltme otomatik eşitlenir — Buradaki düzeltme YOP'a, YOP'taki düzeltme buraya yansır
9. Sonuç: Çelişki raporu güncellenir — Tespit, e-posta ve düzeltme zamanları Raporlar > Çelişki raporunda

**8. GM/Şube giden transfer**

* *Bölüm: Hazırlık*

1. Adım: Onaylanan talep transfere düşer — Giden transferler listesi · GM talepsiz transferinde bu adım yoktur: GM Belge Yöneticisi veya İlgili müdürlük müdürü doğrudan hazırlar; Transfer sebebi zorunludur, kayıtta "Talepsiz (GM)" etiketi görünür
2. Adım: Koçan aralıkları hazırlanır — GM: Belge Yöneticisi / İlgili müdürlük müdürü · Şube: Şube BY / Şube birim müdürü / Şube Müdürü
3. Adım: Listele; koçan listesi kontrol paneli açılır, satırlar onaylanır — Tek tek ya da Tümünü onayla; tüm satırlar onaylanınca liste onaylı sayılır; Listeyi güncelle liste onayını kaldırır, yeniden onay gerekir
4. Adım: Özet kontrol edilir, Transfer et — Liste onaylanınca Transfer et açılır; onaylanan miktardan fazlası transfer edilemez · Durum: Gönderildi · Teslim bekleniyor

* *Bölüm: Teslim*

5. Adım: Alıcının Gelen transferler ekranına düşer — Temsilcilik: Belge Sorumlusu sayar ve teslim alır (1. onay), Temsilci onaylar (2. onay) · Şube: Şube Belge Yöneticisi sayar ve teslim alır (1. onay), Şube birim müdürü onaylar (2. onay; tanımlı değilse Şube Müdürü); onaycı Görevlerim'de Teslim onayı kartında görür; dış gelen transferi depo sorumlusu ve onaycı görür, alt birim görmez
6. Karar: Eksiksiz teslim alınır mı? — Alıcı yetkilisi sayar · Hayır dalı: Kısmi kabul (Eksik bildirilir); Eksikler yeni transferle gelir (Aynı talebe bağlı)
7. Sonuç: Stoğa girer, sorumluluk geçer — 2. onayda Belge Koçan Zimmet Transfer Tutanağı yazdırılır

**9. İç transfer**

* *Bölüm: Hazırlık*

1. Adım: Transfer hazırlanır — Gönderen yetkili · teslim alacak birim sorumlusu seçilir
2. Adım: Transfer et — Birim sorumlusunun Gelen transferler ekranına düşer

* *Bölüm: Teslim*

3. Karar: Birim sorumlusu eksiksiz teslim alır mı? — Belgeleri sayar · Hayır dalı: Kısmi kabul (Eksik bildirilir); Eksikler yeni transferle gelir (Aynı talebe bağlı)
4. Sonuç: Zimmet birim sorumlusuna geçer — Belge Koçan Zimmet Transfer Tutanağı yazdırılır

**10. Temsilcilik dış transfer**

* *Bölüm: Hazırlık*

1. Adım: Onaylanan talep transfere düşer — Temsilcilik dış transferi onaylanmış talebe bağlıdır
2. Adım: Transfer hazırlanır — Temsilci veya Belge Sorumlusu · alıcı: başka temsilcilik veya şube
3. Adım: Transfer et — Durum: Gönderildi · Teslim bekleniyor

* *Bölüm: Teslim*

4. Adım: Alıcının Gelen transferler ekranına düşer — Temsilcilik: Belge Sorumlusu sayar ve teslim alır (1. onay), Temsilci onaylar (2. onay) · Şube: Şube Belge Yöneticisi sayar ve teslim alır (1. onay), Şube birim müdürü onaylar (2. onay; tanımlı değilse Şube Müdürü); onaycı Görevlerim'de Teslim onayı kartında görür; dış gelen transferi depo sorumlusu ve onaycı görür, alt birim görmez
5. Karar: Eksiksiz teslim alınır mı? — Alıcı yetkilisi sayar · Hayır dalı: Kısmi kabul (Eksik bildirilir); Eksikler yeni transferle gelir (Aynı talebe bağlı)
6. Sonuç: Alıcının stoğuna girer — 2. onayda Belge Koçan Zimmet Transfer Tutanağı yazdırılır

**Bildirimler** (Ayarlar > Bildirimler): iş akışlarının işlemleri için Uygulama içi ve E-Posta kanalı ve bildirim alacak roller seçilir; Admin varsayılanları değiştirebilir. E-posta adresleri YOP personel kartından alınır. Bildirim varsayılanları onaylanmıştır (K-29): GM stok alımı ve Şube stok alımında yalnız "Belgeler GM stoğuna alındı" ve "Belgeler şube stoğuna alındı" bildirimi kalır; sistem dışı adımlar ve Sayman rolü bildirimlerden çıkmıştır; "Sayım ve denetim kaydı açıldı" bildirimi yoktur; "Stok asgari stoğa ulaştı" deponun yetkilisine gider; Transfer ve Klasöre takılanlar için 8 bildirim eklenmiştir; kullanım/iptal/zayi ve Çelişki gruplarında bildirim yalnız kaydın (çelişkinin) ait olduğu yapıdaki kişiye gider. Dış transferde bildirim alıcı yapının depo sorumlusuna gider; alt birim personeline dış transfer bildirimi gitmez; iç transferde bildirim alıcı birim sorumlusuna gider; iadede bildirim kaydın taraflarına (gönderen ve alıcı yapı) gider; diğer kayıtlarda yalnız kaydın yapısındaki kişiye. "Belgeler şube stoğuna alındı" ve "Stok asgari stoğa ulaştı" bildirimleri şubede Şube Belge Yöneticisi, Şube birim müdürü ve Şube Müdürüne gider. İade bildirimleri ve talep bildirimlerinin alıcı seçimi K-29'dadır.

**Kullanım durumları:** Kullanıldı, İptal edildi, Zayi edildi; renk ve tanım düzenlenebilir, yeni durum eklenebilir.

**Diğer ayarlar.** Stok ve uyarılar (asgari stok birim ve belge türü başına), Onay ve kayıt kuralları (gecikme süresi: varsayılan 24 saat), Numaralandırma (harf + GGAAYY + 4 haneli sıra), İade kuralları (son gönderim günü, boş belge iadesi, dönem yaklaşıyor gün sayısı), Raporlar (varsayılan dönem ve birim). Tanımlar: Belge türleri (sahibi müdürlük ve kullanan birimler alanlarıyla), Birimler, Alt birimler, Depolar, Roller ve kişiler, Koçan durumları, Talep türleri. Kararlar: K-27, K-28, K-29.

## 11. Açık sorular

Açık soru yoktur.

## Karar günlüğü

### K-01 · YOP sol menüsünde tek giriş ve yeni sekmede açılış

**01.12.2026 · YOP sol menüsünde tek giriş ve yeni sekmede açılış** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** YOP sol menüsünde, modül grupları arasında Lojistik Yönetimi'nin altında ve Yardım Merkezi'nin üstünde tek bir "Belge Koçan Yönetimi" girişi olur; alt menüsü ve oku yoktur. Satırda yalnız belge koçanı simgesi bulunur; yeni sekme simgesi (↗) ve bekleyen iş rozeti yoktur. Basınca modül yeni sekmede kendi menüsüyle açılır ve role göre açılış ekranı (Genel Durum yetkisi olan rollerde Genel Durum, öteki rollerde Görevlerim) gelir. YOP sekmesi açık kalır; iki sayfada birlikte çalışılır. Modülde "YOP'a dön" bağlantısı yoktur. Ek giriş ve ayrı oturum yoktur: rol ve yetkiler YOP oturumundan gelir. Modülün adı "Belge Koçan Yönetimi"dir.
**Gerekçe:** Modül, YOP'tan tek noktadan ve kendi menüsüyle açılır; rol ve yetki tek oturumdan gelir.
**Reddedilen:**

* Alt menülü veya oklu giriş.
* Satırda yeni sekme simgesi (↗) ve bekleyen iş rozeti.
* Modülde "YOP'a dön" bağlantısı.
* Ek giriş veya ayrı oturum.

**Şema:**

```
YOP sol menü: ... Lojistik Yönetimi
                  [belge koçanı simgesi] Belge Koçan Yönetimi  (tek giriş, alt menü/ok YOK)
                  Yardım Merkezi ...
        │ tıklanır
        ▼
 Yeni sekme: modül (kendi menüsü, role göre açılış ekranı (Genel Durum yetkisi olan rollerde Genel Durum, öteki rollerde Görevlerim))
 YOP sekmesi açık kalır · "YOP'a dön" YOK · ayrı oturum YOK
 Satırda yalnız belge koçanı simgesi: ↗ simgesi YOK · bekleyen iş rozeti YOK
```

### K-02 · Belgeler, sorumlu müdürlükler ve kullanan birimler

**01.12.2026 · Belgeler, sorumlu müdürlükler ve kullanan birimler** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Modülde altı belge yönetilir. Her belgenin sahibi (sorumlu müdürlük) ve kullanan birimleri şöyledir:

| Belge | Sahibi (sorumlu müdürlük) | Kullanan birimler | Biçim |
| -- | -- | -- | -- |
| Ayni Yardım Teslim Belgesi | Lojistik ve Dağıtım Müdürlüğü | Lojistik ve Dağıtım | A4, paket |
| Ayni Bağış Alındı Belgesi | Lojistik ve Dağıtım Müdürlüğü | Lojistik ve Dağıtım | A4, paket |
| Gider Pusulası | Muhasebe ve Finans Müdürlüğü | Muhasebe ve Finans, Lojistik ve Dağıtım | Cilt: 50 asıl + 50 koçan yaprağı |
| Gider Makbuzu | Muhasebe ve Finans Müdürlüğü | Muhasebe ve Finans, Yardım Hizmetleri | Cilt: 50 asıl + 50 koçan yaprağı |
| Gider Makbuzu A4 | Muhasebe ve Finans Müdürlüğü | Muhasebe ve Finans, Yardım Hizmetleri | A4, paket |
| Dernek Gelirleri Alındı Belgesi | Muhasebe ve Finans Müdürlüğü | Bağışçı İlişkileri | Cilt: 50 belge × 3 nüsha (bağışçı, işlem, koçan dibi; K-87) |

Belge sahibi müdürlüğün Belge Yöneticisi o belgeyi yönetir ve onaylar (K-48); kullanan birimler K-47'de tanımlıdır. Cilt belgeler koçan olarak, A4 belgeler paket olarak sayılır. Gider makbuzu ve gider pusulasında her yaprak iki nüshalıdır (asıl ve koçan nüshası); bir ciltte toplam 50 sayfa vardır. Paket belgelerin matbaa paketine göre yaprak sayısı değişir (örn. 500 veya 1000).

**Gerekçe:** Her belge türünün sorumlusu ve kullanıcısı baştan bellidir; stok, talep ve rapor bu tabloya göre çalışır.
**Reddedilen:** —
**Şema:**

```
Belge                     Sahibi      Kullanan birimler                       Biçim        Sayım
Ayni Yardım Teslim        Lojistik    Lojistik ve Dağıtım                    A4           Paket
Ayni Bağış Alındı         Lojistik    Lojistik ve Dağıtım                    A4           Paket
Gider Pusulası            Muhasebe    Muhasebe ve Finans, Lojistik ve Dağıtım  Cilt (50+50) Koçan
Gider Makbuzu             Muhasebe    Muhasebe ve Finans, Yardım Hizmetleri    Cilt (50+50) Koçan
Gider Makbuzu A4          Muhasebe    Muhasebe ve Finans, Yardım Hizmetleri    A4           Paket
Dernek Gelirleri Alındı   Muhasebe    Bağışçı İlişkileri                      Cilt (50×3)  Koçan
```

### K-03 · Basım, sayım, sorumluluk ve depo kuralları

**01.12.2026 · Basım, sayım, sorumluluk ve depo kuralları** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Genel Merkez veya Şube, yönetim kurulu kararıyla kendi ihtiyaç duydukları belgeleri matbaada bastırabilir. Süreç: ihtiyaç temin edilir, Yönetim Kurulu karar alır, matbaaya bastırılır, matbaadan gelen belgeler sayılır. Matbaadan gelen belgeleri teslim almaya yetkili kişi saymandır. Sayman tüm belgeleri onayladıktan sonra sorumluluk Lojistik ve Dağıtım Müdürlüğü ile Muhasebe ve Finans Müdürlüğüne geçer. Belgeler ilgili müdürlüğün deposunda muhafaza edilir. Müdürlükler belgeleri kendi iç birimlerinde ve bağlı dış lokasyonlarda kullanır; şubeler kendi bastırdıkları belgeleri kendi sorumluluklarında kullanır. GM müdürlükleri gerektiğinde belgeleri şubelere gönderebilir. Temsilcilikler GM'ye bağlı olduğu için belgeleri GM'nin ilgili müdürlüklerinden talep eder; talep sonucu belgeler talep eden temsilciliğe transfer edilir. Bu teslimatlarda tutanak düzenlenir; temsilcilik transferi onaylayarak belgeleri teslim alır, böylece hangi belgenin nerede olduğu izlenir.
Zimmeti, belgeyi veren yetkili yapar (K-40). GM kendi stoklarındaki belge ve koçanları kendi iç birimlerine, temsilciliklere ve talep olursa şubelere transfer eder; GM talep oluşturmadan da iç veya dış transfer yapabilir (K-36). Zimmet Transfer Tutanağı çıktığında belge ve koçanların stok sorumluluğu alan birimin belge sorumlusuna geçer. Transfer evrakının adı "Belge Koçan Zimmet Transfer Tutanağı"dır. İç birime teslimat belge zimmeti yerine geçer; tutanakla teslim alan kişi o birimin sorumlusudur. Her adımda "Kim yapar" bilgisi yazılır.
Depoda bekleyen (henüz kimseye kullanım için teslim edilmemiş) belgelerin sorumlusu: Şubede şube belge yöneticisi ve Şube birim müdürü (alt sorumlular: İdari İşler sorumlusu ve Şube Müdürü); Temsilcilikte temsilci ve belge sorumlusu; Genel Merkez'de belge yöneticisi veya İlgili müdürlük müdürü. Belge bir birime transfer edildiğinde sorumluluk transferi alan birimin sorumlusuna geçer.
Stok alımı: Genel Merkez'de talep, Yönetim Kurulu onayıyla belgelerin GM stoklarına alınmasını sağlar; aynı mantıkla şubede Şube Yönetim Kurulu onayıyla şube stoklarına alınır. GM stok alımı adımları: ihtiyaç talebi (ilgili müdürlük), Yönetim Kurulu onayı (karar no ve tarihi), matbaadan belgeler gelir, Sayman sayar-teslim alır-onaylar, GM stoğuna alınır (Belge Yöneticisi veya İlgili müdürlük müdürü). Şube stok alımı adımları: şube ihtiyaç talebi (şube ilgili birim), Şube Yönetim Kurulu onayı, matbaadan belgeler gelir, Sayman sayar-teslim alır-onaylar, şube stoğuna alınır (Şube Belge Yöneticisi, 2 kişi; departman sorumluları da belge yöneticisi olabilir: Lojistik Uzmanı, Mali İşler ve Finans Uzmanı).
**Gerekçe:** Belgenin nerede ve kimin sorumluluğunda olduğu her adımda izlenebilir kalır.
**Reddedilen:** —
**Şema:**

```
İhtiyaç → Yönetim Kurulu kararı → Matbaa baskı
   → Sayman sayar, teslim alır, onaylar
   → Müdürlüğün deposunda muhafaza (GM / Şube stoğu)
   → Talep gelir → Transfer
   → Belge Koçan Zimmet Transfer Tutanağı
   → Sorumluluk alan birimin sorumlusuna geçer
```

### K-04 · Koçan kuralı: 50 yaprak, numara hesabı ve uyarılar

**01.12.2026 · Koçan kuralı: 50 yaprak, numara hesabı ve uyarılar** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Her koçan 50 sayfadır ve ...01 ile başlayıp ...50 ile, ya da ...51 ile başlayıp ...00 ile biter (1. koçan 0001 - 0050, 2. koçan 0051 - 0100, ..., 21. koçan 1001 - 1050). Son koçan numarası aralıktaki son belgenin numarasıdır. Hesap: Son = ilk + toplam × 50 − 1; toplam = (son − ilk + 1) / 50. Adet, Tanımlar > Belge türleri'ndeki bir koçan veya paketteki belge sayısıdır (Cilt: 50; paket belgelerde 500, örnek P000001 - P000500 1. paket, P000501 - P001000 2. paket). Örnek: A100001 ve 2 koçan girilince A100001 - A100050 (1. koçan), A100051 - A100100 (2. koçan) oluşur; son koçan A100100'dür.
Sistem davranışı: İlk koçanın seri numarasına ne yazılırsa son koçanın seri numarasına otomatik o yazılır. İlk koçan numarası ve toplam koçan adedi yazılınca sistem son koçan numarasını hesaplar. Son koçan numarası yazılınca sistem toplam koçan adedini hesaplar. İlk koçan numarası bir koçan başlangıcı (...01 veya ...51) değilse uyarı verilir; son koçan numarası bir koçan bitiş numarası (...50 veya ...00) olmalıdır, değilse uyarı verilir. Yalnızca seri numarası yazılması kabul edilmez; seri no, sıra no ve son koçan veya toplam gerekir. Aralık tam koçan/paket sayısına denk gelmiyorsa ya da belgenin adedi Tanımlar'da girilmemişse uyarı verilir. Aynı belge türünde aynı seri ve sıra no ikinci kez girilemez; ilk koçan son koçandan büyük olamaz.
**Gerekçe:** Numaralar elle hesaplanmadan, hatasız ve tam koçan aralıklarıyla girilir.
**Reddedilen:** —
**Şema:**

```
Koçan = 50 yaprak
1. koçan: ...01 - ...50
2. koçan: ...51 - ...00
Son = ilk + toplam × 50 − 1
Toplam = (son − ilk + 1) / 50
Örnek: A100001 + 2 koçan
  → A100001-A100050, A100051-A100100 (son: A100100)
Uyarı: başlangıç ...01/...51 değilse; bitiş ...50/...00 değilse
```

### K-05 · Stok girişi ekranı: alan sırası, yer seçimi, Listele ve Stoklara ekle

**01.12.2026 · Stok girişi ekranı: alan sırası, yer seçimi, Listele ve Stoklara ekle** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Stok girişi ekranının ilk alanları Yön.Kur. Kararı ve Yön.Kur. Karar Tarihi olur (aynı satırda). Belge türlerinden hemen önce stok girişinin yapılacağı yer seçilir: Genel Merkez veya Şube; Şube seçilince hangi şube olduğu şube listesinden seçilir. Şubede akış Genel Merkezle aynıdır. Belge türü seçildiğinde "Toplam koçan sayısı" ya da "Toplam paket sayısı" bölümü otomatik değişir: Gider Makbuzu, Gider Pusulası ve Dernek Gelirleri Alındı Belgesi koçan grubundadır ("Toplam koçan sayısı"); diğer belgeler (Gider Makbuzu A4, Ayni Yardım Teslim Belgesi, Ayni Bağış Alındı Belgesi) paket olarak sayılır ("Toplam paket sayısı"). Aynı Yön.Kur. kararıyla birden fazla belge veya koçan gelmiş olabileceğinden tüm belge türleri panelde alt alta sıralanır; her belgenin karşısına ilk koçan ve son koçan (seri no ve sıra no), hemen yanına toplam koçan veya paket sayısı girilir. Toplam alanının yanındaki birim (koçan / paket) kutu içinde gösterilir.
Bilgi girilen belgeler listelenir: her belgenin koçanları alt alta aralık olarak ("A100001 - A100050 · 1 Cilt", "A100051 - A100100 · 2 Cilt"), hemen altında "Toplam Koçan / Cilt Sayısı: 2" (paket belgelerde "1 Paket" ve "Toplam Paket Sayısı"). Liste, belgelerin ekleneceği müdürlük deposuna göre gruplanır. Bilgiler eksikse sistem "Eksik bilgi girişi var" uyarısı verir, eksik satırı işaretler ve listelemez.
Liste incelendikten sonra stoklara ekleme yapılır; "Belgeler stoklara eklensin mi?" sorusu çıkar. Evet denirse belgeler ilgili müdürlüklerin stoklarına ve depolarına ayrı ayrı eklenir.
**Gerekçe:** Aynı karar kapsamındaki tüm belgeler tek ekranda, hatasız ve müdürlük bazında stoğa girer.
**Reddedilen:** —
**Şema:**

```
Yön.Kur. Kararı + Tarih
→ Yer: Genel Merkez | Şube (şube seçilir)
→ Belge satırları (ilk koçan, son koçan, toplam)
→ Belgeler listelenir (müdürlük deposuna göre gruplu)
→ Stoklara ekleme: "Belgeler stoklara eklensin mi?" sorusu
→ Evet: müdürlük stok ve depolarına ayrı ayrı
```

### K-06 · Stok Giriş Zimmet Belgesi ve Belge Stoğu > Zimmetli

**02.12.2026 · Stok Giriş Zimmet Belgesi ve Belge Stoğu > Zimmetli** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Stoklara ekleme onaylandığında her müdürlüğe ayrı bir Stok Giriş Zimmet Belgesi numarası verilir. Eklenen stoklar İlgili müdürlük müdürlerinin Belge Stoğu > Zimmetli ve Zimmetsiz ekranlarına yansır. Zimmetsiz stok belge sahibi müdürlüğün Belge Yöneticisinde kalır; Bağışçı İlişkileri ve Yardım Hizmetleri'nin kullandığı belgelerin zimmetsiz stoku Muhasebe ve Finans Belge Yöneticisindedir (K-48). Zimmetli stoklar Belge Stoğu > Zimmetli (sekmeler: Zimmette · İade edilen zimmetler), zimmetsiz stoklar Belge Stoğu > Zimmetsiz ekranındadır (K-69). Şube Müdürü stok girişi yapmaz. Belge Stoğu > Zimmetli ekranını herkes rolüne göre görür (Şube Müdürü dahil). Kapsam: Alt birim personeli kendi zimmetini; Belge Sorumlusu ve Şube Belge Yöneticisi kendi zimmetini (depo) ve alt birimlere zimmet olarak verdiklerini; Temsilci ve Şube Müdürü kendi yapısının tümünü (Belge Sorumlusu / Şube Belge Yöneticisindeki ve alt birimlerdeki zimmetler); Şube birim müdürü, İlgili müdürlük müdürüyle aynı kapsamda kendi şubesinin tümünü (şube depoları ve birimler); GM Belge Yöneticisi, İlgili müdürlük müdürü ve Admin GM depoları, GM birimleri, şubeler ve temsilcilikler; Denetmen tümünü salt okunur. "Kimde" seçimi role göre: alt birim yalnız "Zimmetim"; Belge Sorumlusu / Şube BY "Zimmetim (depo) · Alt birimlere verdiklerim · Tümü"; Temsilci / Şube Müdürü "Belge Sorumlusu (şubede Şube Belge Yöneticisi) · Alt birimler · Tümü"; Şube birim müdürü İlgili müdürlük müdürüyle aynı seçimi görür ("GM depoları · GM birimleri · Şubeler · Temsilcilikler · Tümü"), kapsamı yalnız kendi şubesiyle sınırlıdır; GM rolleri "GM depoları · GM birimleri · Şubeler · Temsilcilikler · Tümü". Gösterim hibrittir: her belge türü kendi satırında; koçanlı belgeler (Gider Makbuzu, Gider Pusulası, Dernek Gelirleri Alındı Belgesi) koçan (cilt) sayısı ve kalan yaprakla, paketli belgeler (Gider Makbuzu A4, Ayni Bağış Alındı Belgesi, Ayni Yardım Teslim Belgesi) paket ve kalan adetle; satır açılınca seri ve sıra aralıkları (koçan veya paket başına: aralık · cilt/paket · kalan · kimde · durum) görünür. Zimmetli ekranı tek ekran, iki sekme: Zimmette · İade edilen zimmetler (Zimmet iadeleri listesi burada; K-35).
**Gerekçe:** Her müdürlüğün stok sorumluluğu kendi belge numarasıyla ayrı izlenir; zimmet herkese rolüne göre görünür.
**Reddedilen:**

* Şube Müdürünün Zimmetteki stokları görmemesi.

**Şema:**

```
Stoklara ekle (Evet)
 ├─ Lojistik Müdürlüğü → Stok Giriş Zimmet Belgesi No (ayrı)
 └─ Mali Müdürlük      → Stok Giriş Zimmet Belgesi No (ayrı)
 → Belge Stoğu > Zimmetli ve Zimmetsiz ekranlarına yansır
Belge Stoğu > Zimmetli: herkes rolüne göre görür (Denetmen salt okunur)
 Kimde seçimi:
  Alt birim                 : Zimmetim
  Belge Sorumlusu / Şube BY : Zimmetim (depo) · Alt birimlere verdiklerim · Tümü
  Temsilci / Şube Müdürü    : Belge Sorumlusu (şubede Şube BY) · Alt birimler · Tümü
  Şube birim müdürü         : İlgili müdürlük müdürüyle aynı seçim (GM depoları · GM birimleri · Şubeler · Temsilcilikler · Tümü) · kapsam yalnız kendi şubesi
  GM rolleri                : GM depoları · GM birimleri · Şubeler · Temsilcilikler · Tümü
 Gösterim: belge türü başına satır
  koçanlı : koçan (cilt) sayısı + kalan yaprak
  paketli : paket + kalan adet
  satır açılınca: aralık · cilt/paket · kalan · kimde · durum
 Zimmetli sekmeleri: Zimmette · İade edilen zimmetler (Zimmet iadeleri listesi burada; K-35)
Şube Müdürü: Stok girişi YOK · Zimmetteki stokları GÖRÜR
Şube birim müdürü: Belge Stoğu > Zimmetli'de kendi şubesinin tümünü görür (İlgili müdürlük müdürü ile aynı yetki)
```

### K-07 · Koçan Belge Listesi ve koçan durumları

**01.12.2026 · Koçan Belge Listesi ve koçan durumları** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Koçan Belge Listesi'nde stoklara girişi yapılmış koçan ve paketler görünür. Zimmetlenenlerin karşısında zimmet bilgisi, zimmetlendiği yer (Genel Merkez, Şube veya Temsilcilik) ve birim yazar. Liste zimmet durumuna göre süzülür; çipler ve açılır süzgeçler rol kapsamına göre değişir (K-71). Koçan durumları: Stokta (henüz kimseye teslim edilmemiş, depoda duran belgeler), Aktif (kullanıma sunulmuş), Pasif (kullanılmış ve kullanımdan kalkmış), İptal (iptal edilen belgeler veya koçan içindeki yapraklar), Zayi (kayıp belgeler). İptal ve Zayi yalnızca Aktif durumdaki belge veya koçandan geçebilir. Kullanım bekleyen yaprak, aktif koçandaki toplam yaprak sayısı eksi kullanılan yaprak sayısıdır (örnek: 50 sayfalık koçanda 10 sayfa kullanıldıysa 40 sayfa kullanım bekler). Stokta bitme uyarısı, stok miktarı Ayarlar'da belge türü için tanımlanan asgari stok miktarına ulaştığında (eşit veya altında) verilir.
**Gerekçe:** Koçanın nerede ve hangi durumda olduğu tek listeden izlenir.
**Reddedilen:** —
**Şema:**

```
Stokta → Aktif → Pasif
          ├→ İptal   (yalnız Aktif'ten)
          └→ Zayi    (yalnız Aktif'ten)
Kullanım bekleyen = toplam yaprak − kullanılan yaprak
Uyarı: stok ≤ asgari stok (Ayarlar)
```

### K-08 · Yeni talep: çoklu belge ve müdürlüğe göre ayrı talepler

**01.12.2026 · Yeni talep: çoklu belge ve müdürlüğe göre ayrı talepler** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Bir talepte birden fazla belge istenebilir. Talep eden birim (üst çubuktaki Aktif birimden gelir ve salt okunur bilgi satırıdır; panelde birim seçim sekmeleri yoktur; Aktif birim değişince Şube/Temsilcilik adı, Talep nereden seçenekleri, talep eden alt birim listesi ona göre değişir; 12 rolde), talep eden alt birim, belge, talep birimi (belgeye göre Koçan veya Paket), miktar, talep edilen GM müdürlüğü (belgenin sorumlu müdürlüğü otomatik yazılır) ve gerekçe girilir. Belge listesi talep eden birimin kullandığı belgelerle sınırlıdır; alt birim yalnız seçilen birimin alt birimi olabilir (K-57). Seçilen belge, miktar ve gerekçe talep listesine eklenir; miktar girilmeden eklenmez, aynı belge iki kez eklenmez, listeden kaldırılabilir. Talep taslak olarak kaydedilebilir veya onaya gönderilir. Belgeler sorumlu müdürlüğe göre gruplanır; her müdürlük için ayrı bir talep oluşur ve o müdürlüğün onayına gider. Rollerde tanımlı kişi programı şifresiyle açtığında birim (şube veya temsilcilik) ve talep eden alt birim rolüne göre otomatik seçili gelir. Talep ekranı yalnız talep içindir; onay süreci burada gösterilmez. Onaya gönderilince "N talep onaya gönderildi. Onay durumunu Taleplerim ekranından takip edebilirsiniz. Onaylar tamamlanınca transfer başlar." bilgisi verilir. Talep tarihi kaydedilir.
**Gerekçe:** Birden fazla belge tek formla istenir, her müdürlük kendi belgesinin talebini ayrı onaylar.
**Reddedilen:** —
**Şema:**

```
Yeni talep: belge + miktar + gerekçe → talep listesine ekle
Taslak olarak kaydet | Onaya gönder
Belgeler müdürlüğe göre gruplanır
  Lojistik belgeleri → Talep 1 → İlgili müdürlük müdürü onayı
  Mali belgeler      → Talep 2 → İlgili müdürlük müdürü onayı
"N talep onaya gönderildi" bilgisi verilir
```

### K-09 · Şube talebinde Talep nereden seçimi

**01.12.2026 · Şube talebinde Talep nereden seçimi** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Şube talebinde "Talep nereden" seçilir. Şube deposu seçilirse talep şube içinde kalır (Şube Belge Yöneticisi, sonra Şube birim müdürü — tanımlı değilse Şube Müdürü) ve "Talep edilen GM müdürlüğü" alanı gizlenir. Genel Merkez seçilirse alan görünür ve talep belgenin GM müdürlüğünün onayına gider. Herhangi bir temsilcilik başka bir temsilcilikten veya şubeden belge isteyebilir ve onlara gönderebilir; şube de isteyebilir.
**Gerekçe:** Şube kendi deposundan veya Genel Merkezden ayrı akışla belge isteyebilir.
**Reddedilen:** —
**Şema:**

```
Şube talebi — Talep nereden?
 ├─ Şube deposu → Şube Belge Yöneticisi → Şube birim müdürü (tanımlı değilse Şube Müdürü)
 │               (GM müdürlüğü alanı gizli)
 └─ Genel Merkez → belgenin GM müdürlüğü onayı
                  (GM müdürlüğü alanı görünür)
```

### K-10 · Onay zincirleri, Taleplerim ve Gelen talepler

**01.12.2026 · Onay zincirleri, Taleplerim ve Gelen talepler** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Onay zincirleri (müdür aşaması İlgili müdürlük müdürüdür; belge sahibi müdürlüğün Belge Yöneticisi ve Müdürü onaylar, K-48; varsayılan zincirler K-49): GM talebi 3 aşama (Birim Talebi, Belge Yöneticisi, İlgili müdürlük müdürü); Şube talebi: Birim talebi → Şube Belge Yöneticisi → Şube birim müdürü, tanımlı değilse Şube Müdürü (2 onay, sırayla; Şube Müdürü, Şube birim müdürü tanımlıyken izler), ardından Teslim ve Zimmet Transfer Tutanağı; Temsilcilik talebi 5 aşama (Birim Talebi, Belge Sorumlusu, Temsilci, GM Belge Yöneticisi, İlgili müdürlük müdürü). Onay sonrası aşamalar (teslim, kayıt, zimmet, sevkiyat, sayım, eksik 9a-9c, tutanak) transfer tarafındadır. Onay verilmezse talep kapanır ve kapatma sebebi zorunludur.
Taleplerim: talep eden personel kendi taleplerini, bulunduğu aşamayı ve ilerlemeyi (tamamlanan aşama / toplam aşama) görür; talebin altında tek satır transfer durumu ve transfer kaydına bağlantı vardır (Bekliyor, Hazırlanıyor, Sevk edildi, Teslim alındı, Kısmi kabul); reddedilen talepte transfer satırı görünmez. Onay tamamlanınca aşama "Transfer" olur. Genel durumlar: Taslak, Onay aşamasında, Onaylandı, Kısmi kabul, Tamamlandı, Reddedildi. Taleplerim ve Talepler ekranlarında birim sekmesi yoktur: gösterilen onay zinciri, liste ve sayılar üst çubuktaki Aktif birime ve role göredir, Aktif birim değişince ekran anında yenilenir. Alt birim personeli yalnız kendi taleplerini; depo ve yönetici rolleri kendi yapısında kendilerinin açtığı ya da kendi biriminin taleplerini; Admin seçili yapının taleplerini görür; Denetmen salt okunur izler. İlke: Aktif birime ve role bağlı veri gösteren tüm ekranlar aynı şekilde davranır; yapıya göre ayrı sekme sunulmaz. Menü adı Talep oluşturma yetkisine bağlıdır (K-55).
Gelen talepler (Genel Merkez, Şube, Temsilcilik): talep eden birim ve alt birim görünür; durum, birim, alt birim, belge türü ve tarih aralığına göre süzülür. Onaylanan miktar onay sırasında düzenlenebilir. Onaylayanlar: Genel Merkezde Belge Yöneticisi, sonra İlgili müdürlük müdürü; Şubede Şube Belge Yöneticisi, sonra Şube birim müdürü (tanımlı değilse Şube Müdürü; Şube Müdürü, Şube birim müdürü tanımlıyken izler); Temsilcilikte Belge Sorumlusu, sonra Temsilci. Her adımda Onayla veya Reddet (red sebebi yazılır); herkes yalnız kendi onay adımını onaylar. Onaylar tamamlanınca talep Giden transferler listesine düşer. Talep detayında talebi geri çekme ve onaylama vardır; transfer geçişi onay tamamlanınca aktif olur.
**Gerekçe:** Talebin nerede beklediği ve kimin onayında olduğu her rolde aynı dille görünür.
**Reddedilen:** —
**Şema:**

```
GM        : Birim → Belge Yöneticisi → İlgili müdürlük müdürü → Transfer
Şube      : Birim → Şube Belge Yöneticisi → Şube birim müdürü (tanımlı değilse Şube Müdürü) → Teslim → Zimmet Transfer Tutanağı
Temsilcilik: Birim → Belge Sorumlusu → Temsilci → GM Belge Yöneticisi → İlgili müdürlük müdürü → Transfer
Her adım: [Onayla] [Reddet + sebep]   Hayır → Talep kapanır
Onay bitince → Giden transferler
```

### K-11 · Transfer menüsü ve ekran ayrımı

**01.12.2026 · Transfer menüsü ve ekran ayrımı** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Transferler ayrı bir menü grubudur: Gelen transferler ve Giden transferler. Genel Merkez ve Şubenin transfer ekranları ile Temsilciliğin transfer ekranları ayrıdır. Giden transferler (GM ve Şube) Genel Merkez ve Şubedeki roller için, Giden transferler (Temsilcilik) temsilcilikteki roller için görünür. Gelen transferlerde dış gelen transfer iki onayla teslim alınır: teslim alma işlemini (sayım) yalnız depo sorumlusu yapar (GM ve Şube: Belge Yöneticisi veya Şube Belge Yöneticisi; Temsilcilik: Belge Sorumlusu; 1. onay), 2. onayı Müdür / Şube birim müdürü / Temsilci verir ve transferi onay sırasında görür (Görevlerim'de Teslim onayı kartı); iç transferler kendisine BY/BS'nin gönderdiği birim sorumlusunda görünür. Gelen ve Giden transfer ekranlarında Tarih sütunu ve tarih aralığı filtresi, transfer özetinde Transfer tarihi, gelen transferde Teslim alma tarihi bulunur.
**Gerekçe:** GM/Şube ile temsilcilik transferlerinin işleyişi farklı olduğundan ekranlar ayrı tutulur.
**Reddedilen:** —
**Şema:**

```
Transferler
 ├─ GM ve Şube : Gelen | Giden  → GM + Şube rollerinin tümü
 └─ Temsilcilik: Gelen | Giden  → temsilcilik rollerinin tümü
```

### K-12 · Giden transferler (GM ve Şube): dış transfer, hazırlama ve onay

**01.12.2026 · Giden transferler (GM ve Şube): dış transfer, hazırlama ve onay** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Giden transfer türleri: Dış transfer, İç transfer, Zimmet iade transferi (ayrıntıları K-35'tedir). Onaylanan talepler transfer listesine düşer; talep edilen belgeler ve talep edilen miktar (kaç koçan / kaç paket) yalnız bilgi olarak görünür. Belge Yöneticisi veya İlgili müdürlük müdürü (şubede Şube BY, Şube birim müdürü veya Şube Müdürü) her belge için ilk koçan (seri ve sıra no), son koçan ve cilt/paket sayısını yazar; bilgiler stoktan otomatik gelse de güncellenebilir. Listele'ye basılınca koçan listesi kontrol paneli açılır; satırlar tek tek ya da "Tümünü onayla" ile onaylanır; tüm satırlar onaylanınca liste onaylı sayılır ve Transfer et açılır; "Listeyi güncelle" liste onayını kaldırır ve yeniden onay gerekir. Onaylanan miktardan fazlası transfer edilemez; onaylanan miktar sınırdır (onayda artırılan dahil; K-78). Liste onaylanınca özet çıkar: transfer edilecek birim, alt birim, belgeler ve miktarlar (cilt aralıklarıyla). Son adım Transfer et'tir; durum Gönderildi, teslim bekleniyor olur ve transfer alıcı birimin Gelen transferler listesine düşer. Tanımlar > Onay akışları'nda "GM/Şube giden transfer" akışı vardır. Transferlerde tarih alanları: transfer tarihi ve teslim alma tarihi.
**Gerekçe:** Transfer, yalnızca onaylanan miktar kadar ve koçan aralığı belli olarak yapılır.
**Reddedilen:** —
**Şema:**

```
Onaylanan talep → Giden transferler
→ Talebi aç (belge, talep edilen miktar)
→ Her belge: ilk koçan, son koçan, cilt/paket
→ [Listele] → koçan listesi kontrol paneli → satırlar tek tek ya da Tümünü onayla
→ Tüm satırlar onaylanınca liste onaylı sayılır → Transfer et açılır
→ [Listeyi güncelle] → liste onayı kalkar → yeniden onay
→ Özet (birim, alt birim, belgeler, cilt aralıkları)
→ Son adım: Transfer et; durum Gönderildi · Teslim bekleniyor
Sınır: onaylanan miktardan fazlası transfer edilemez (talep edilen miktar yalnız bilgi)
```

### K-13 · İç transfer paneli

**01.12.2026 · İç transfer paneli** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** İç transfer paneli, dış transferle aynı belge satırlarını kullanır; özette ayrıca teslim alacak birim sorumlusu seçilir. Son buton Transfer et'tir; transfer seçilen birim sorumlusunun Gelen transferler ekranına düşer. Birim sorumlusu belgeleri sayıp eksiksiz teslim alarak onaylayınca zimmet geçer ve zimmet tutanağı (Belge Koçan Zimmet Transfer Tutanağı) yazdırılır. Eksik varsa kısmi kabul edilir ve eksikler aynı talebe bağlı yeni transferle gelir. Tanımlar > Onay akışları'nda "İç transfer" akışı vardır.
**Gerekçe:** İç birime teslimat belge zimmeti yerine geçtiği için teslim alan sorumlu onaylar.
**Reddedilen:** —
**Şema:**

```
Transfer hazırlanır + teslim alacak birim sorumlusu seçilir
→ [Transfer et] → birim sorumlusunun Gelen transferler ekranı
→ Sorumlu sayar:
     eksiksiz → onay → zimmet geçer + tutanak yazdırılır
     eksik    → kısmi kabul → eksikler aynı talebe bağlı yeni transferle
```

### K-14 · Gelen transferler, teslim alma, kısmi kabul ve temsilcilik transferleri

**01.12.2026 · Gelen transferler, teslim alma, kısmi kabul ve temsilcilik transferleri** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Proje sahibi kararı (03.12.2026 22:54): "Bu ekranda gelen transferleri sadece temsilcilik belge sorumlusu görebilecek. Temsilcilik veya genel merkez alt birimleri kendilerine yönetici veya sorumluların gönderdikleri iç transferleri ve iç transfer iadelerini görebilirler." Gelen transferler: dış gelen transferler yalnız depo sorumlusunun ekranında listelenir; iç transferler kendisine gönderilen birim sorumlusunun ekranında listelenir; açılınca belgeler cilt aralıklarıyla görünür. Başka yapıdan gelen dış transfer (dış iade transferi dahil) iki onayla teslim alınır: depo sorumlusu sayar ve teslim alır (1. onay: GM'de ilgili müdürlüğün Belge Yöneticisi, şubede Şube Belge Yöneticisi, temsilcilikte Belge Sorumlusu); 2. onayı Müdür verir (GM'de ilgili müdürlük müdürü, şubede Şube birim müdürü — tanımlı değilse Şube Müdürü, temsilcilikte Temsilci). Teslim alma işlemini (sayım) yalnız depo sorumlusu yapar; onaycı transferi onay sırasında görür (Görevlerim'de "Teslim onayı" kartı, 2. onay). Alt birim personeli dış gelen transferleri görmez; yalnız kendisine BY/BS'nin gönderdiği iç transferleri ve iç transfer iadelerini görür; alt birime dış transfer bildirimi gitmez. Belge Koçan Zimmet Transfer Tutanağı ve stok girişi 2. onayda olur. Eksik varsa "Eksik var" ile bildirilir; talep kısmi kabul edilir. Şube Genel Merkezden talep ettiğinde de teslim aynı düzende yapılır.
Temsilcilik talebinde onay sonrası aşamalar alıcıya göre transfer ekranında görünür: Temsilcilik (Sevkiyat, Temsilci sevkiyat onayı, Belge Sorumlusu sayım, Talep tamamlanması; eksik teslimde 9a Kısmi kabul - eksik bildirilir, 9b Eksik sevk edilir - İlgili müdürlük müdürü ve temsilci onayı, 9c Talep kapanır - eksikliği bildirenin onayıyla), Şube (Teslim, Zimmet Transfer Tutanağı), İç birim (Teslim, Kayıt, Zimmet). Temsilcilik dış transferi onaylanmış talebe bağlıdır: onaylanan talep transfere düşer ve Temsilci veya Belge Sorumlusu transferi hazırlar; alıcı başka temsilcilik veya şubedir; Transfer et sonrası durum Gönderildi, teslim bekleniyor olur; alıcı stoğa girer ve tutanak yazdırılır. Eksik varsa kısmi kabul edilir ve eksikler aynı talebe bağlı yeni transferle gelir. Tanımlar > Onay akışları'nda "Temsilcilik dış transfer" akışı vardır.
**Gerekçe:** Teslim alan yetkili belgeleri sayar, Müdür / Temsilci ikinci onayla doğrular; eksikler kayıt altında ve aynı talebe bağlı kalır.
**Reddedilen:** —
**Şema:**

```
Gelen transfer → alıcı yetkilisi sayar
  eksiksiz → stoğa girer → Belge Koçan Zimmet Transfer Tutanağı
  eksik    → [Eksik var] → Kısmi kabul
             9a eksik bildirilir
             9b eksik sevk edilir (İlgili müdürlük müdürü + temsilci onayı)
             9c talep kapanır (bildirenin onayıyla)
Teslim alma (dış transfer): depo sorumlusu sayar ve teslim alır, 1. onay (GM: ilgili müdürlüğün Belge Yöneticisi · Şube: Şube Belge Yöneticisi · Temsilcilik: Belge Sorumlusu) → Müdür verir 2. onay (GM: ilgili müdürlük müdürü · Şube: Şube birim müdürü, tanımsızsa Şube Müdürü · Temsilcilik: Temsilci) → tutanak ve stok girişi 2. onayda
Alt birim personeli: dış gelen transferi görmez; yalnız BY/BS'nin gönderdiği iç transferleri ve iç transfer iadelerini görür
```

### K-15 · Kullanımlar: YOP'tan gelen kayıtlar, durumlar, kullanıcı ve kaynak

**01.12.2026 · Kullanımlar: YOP'tan gelen kayıtlar, durumlar, kullanıcı ve kaynak** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Sistemde kullanılan belgelerin listesi YOP'tan otomatik çekilir. Liste Genel Merkez, Şube ve Temsilcilik sekmelerinde ayrı ayrı görülür. Her kayıtta belge no, belge türü, kullanıldığı birim, kullanım tarihi, zimmetli ve belgenin bulunduğu koçan veya paket (seri ve sıra no) görünür. Birim, alt birim, belge, zimmetli ve dönem filtreleri ile belge veya koçan no araması vardır. YOP'tan gelen kullanımlar koçan durumlarını (Aktif'ten Pasif'e) ve Belge koçan kullanımı raporundaki sayıları otomatik günceller.
Kullanımlar listesinde yalnızca onayları bitmiş kayıtlar yer alır ve onay durumu gösterilmez; yalnızca Durum yazar: Kullanıldı, İptal edildi veya Zayi edildi. Liste duruma göre (Tümü, Kullanıldı, İptal edildi, Zayi edildi) süzülür. Onay bekleyen manuel kayıtlar ayrı "Onay bekleyen kayıtlar" sekmesinde görünür. Kullanım durumları Ayarlar > Kullanım durumları sekmesinde tanımlanır (renk ve tanım düzenlenebilir, + Durum Ekle ile yeni durum eklenir). Kullanıcı sütunu vardır: YOP kayıtlarında belgeyi kullanan kişi YOP'tan alınır; manuel kayıtta (kullanım, iptal, zayi) kaydı giren kişi yazar. Kaynak değerleri: YOP ve Manuel kayıt. YOP kullanım kaydından belge numarası ve kullanan gelmesi yeter; zimmetli, birim ve alt birim modüldeki zimmet kaydından türetilir; YOP bu alanları da gönderirse karşılaştırılır, fark çelişki olarak düşer (K-46). Belge numarası seri ve sıra no ayrı ya da tek alan olarak gelebilir (K-45).
**Gerekçe:** Kullanım bilgisi YOP'tan tek kaynaktan gelir; listede yalnızca kesinleşmiş kayıtlar görünür.
**Reddedilen:**

* Kullanımlar listesinde "Onay durumu" sütunu gösterilmesi.
* Kaynak değerinin "Elle kayıt" olarak adlandırılması (adı "Manuel kayıt" olarak kullanılır).

**Şema:**

```
YOP ──(otomatik)──► Kullanımlar (GM | Şube | Temsilcilik)
Durum: Kullanıldı | İptal edildi | Zayi edildi   (onay durumu YOK)
Kaynak: YOP | Manuel kayıt   Kullanıcı: YOP'tan / kaydı giren
Onay bekleyen manuel kayıtlar → ayrı sekme
Etki: Koçan Aktif→Pasif, Belge koçan kullanımı raporu
```

### K-16 · + Kullanım Ekle: manuel kayıt ve onay akışı

**01.12.2026 · + Kullanım Ekle: manuel kayıt ve onay akışı** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Kullanımların yanında + Kullanım Ekle butonu vardır: Kullanım, İptal veya Zayi seçilerek manuel kayıt girilir (belge türü, zimmetteki koçan, belge no, tarih, açıklama; iptal ve zayide açıklama zorunludur). İptal ve zayi YOP'a işlenmediği için bu yolla girilir; kayıtlar Birim bazlı stok raporunun Belge koçan envanteri sekmesinde ve Kullanımlarda yer alır, belgeler sıra numarasıyla izlenir. Kaydı alt birim (zimmetindeki belge için) veya belge sorumlusu / belge yöneticisi girebilir.
Onay akışı: Temsilcilikte Alt birim, Belge Sorumlusu, Temsilci; Şubede Alt birim, Şube Belge Yöneticisi, Şube birim müdürü (tanımlı değilse Şube Müdürü); Genel Merkezde Alt birim sorumlusu, Belge Yöneticisi, İlgili müdürlük müdürü. Kaydı belge sorumlusu / belge yöneticisi girerse ilk onay adımı atlanır. Şubede 2. onayı Şube birim müdürü verir; tanımlı değilse 2. onayı Şube Müdürü verir (iki onay farklı kişilerde kalır); Şube Belge Yöneticisi 2. onayı vermez; Şube Müdürü, Şube birim müdürü tanımlıyken onay vermez, kayıtları izler. Şube birim müdürü (tanımlı değilse Şube Müdürü) 2. onayı yalnız kullanım, iptal ve zayi kayıtlarında verir; şube içi iadeyi (alt birim → Şube Belge Yöneticisi) yalnız Şube Belge Yöneticisi onaylar (Şube birim müdürü ve Şube Müdürü onayı aranmaz). Reddedilirse kaydı girene bildirim gider. Son onaydan sonra belge zimmetten ve stoktan düşer; Koçan Belge Listesi ve Kullanımlar güncellenir.
Onay bekleyenler iki listeye ayrılır: Temsilcilikte "Belge Sorumlusu onayında" ve "Temsilci onayında"; Şubede "Şube Belge Yöneticisi onayında" ve "Şube birim müdürü onayında" (tanımlı değilse "Şube Müdürü onayında"); Genel Merkezde "Belge Yöneticisi onayında" ve "İlgili müdürlük müdürü onayında". Alt birimin girdiği kayıt ilk listeye düşer; alt birim kendi kaydını bu listede görür. İlk onaycı onaylayınca kayıt ikinci listeye geçer. Manuel kaydı doğrudan Belge Sorumlusu (şubede Şube Belge Yöneticisi, Genel Merkezde Belge Yöneticisi) girerse kayıt doğrudan ikinci listeye düşer. Onay butonları yalnızca o listenin onaycısında görünür. Akış Tanımlar > Onay akışları'nda "Kullanım / iptal / zayi" sekmesinde, bildirimleri Ayarlar > Bildirimler'de "Kullanım, iptal ve zayi kayıtları" grubundadır.
**Gerekçe:** İptal ve zayi YOP'a işlenmediğinden bu kayıtlar sistemde kontrollü onayla girilir.
**Reddedilen:** "Elle kayıt" adı (adı "Manuel kayıt" olarak kullanılır).
**Şema:**

```
+ Kullanım Ekle: Kullanım | İptal | Zayi (iptal/zayide açıklama zorunlu)
Temsilcilik: Alt birim → Belge Sorumlusu → Temsilci
Şube       : Alt birim → Şube Belge Yöneticisi → Şube birim müdürü (tanımlı değilse Şube Müdürü)
GM         : Alt birim sorumlusu → Belge Yöneticisi → İlgili müdürlük müdürü
Belge sorumlusu/yöneticisi girerse 1. onay atlanır
Son onay → belge zimmetten ve stoktan düşer
Red → kaydı girene bildirim
```

### K-17 · Kullanımlar rol görünürlüğü ve kapsam

**01.12.2026 · Kullanımlar rol görünürlüğü ve kapsam** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Temsilcilikte ekran Temsilci ve Belge Sorumlusunda görünür ve yalnızca temsilciliğe ait belgeler yer alır; şube veya Genel Merkez bilgisi yer almaz. Şubede Şube Belge Yöneticisi, Şube birim müdürü ve Şube Müdüründe görünür, yalnızca şubenin kayıtları yer alır. Genel Merkezde Belge Yöneticisi ve İlgili müdürlük müdüründe görünür ve tüm yapılar yer alır; Belge Yöneticisi yalnız kendi müdürlüğünün belge türlerini görür. Denetmen, İlgili müdürlük müdürüyle aynı görme yetkisiyle her şeyi salt okunur görür ve rapor alır. Her şeyi (tüm yapıları) görme yetkisi yalnızca İlgili müdürlük müdürü, GM Belge Yöneticisi, Denetmen ve Admin'dedir. Alt birim ekranında (Genel Merkez, şube ve temsilcilikte) yalnızca kendi zimmetindeki belgelerin kullanım, iptal ve zayi kayıtları ile kendi kayıtlarının onay listeleri görünür.
**Gerekçe:** Her rol yalnız kendi kapsamındaki kayıtları görür.
**Reddedilen:** —
**Şema:**

```
Tüm yapılar: GM Belge Yöneticisi (yalnız kendi müdürlüğünün belge türleri için) · İlgili müdürlük müdürü · Denetmen (salt okunur) · Admin
Şube rolleri      : yalnız kendi şubesi
Temsilcilik rolleri: yalnız kendi temsilciliği
Alt birim         : yalnız kendi zimmeti
```

### K-18 · Çelişki ara: yazım hataları ve tarih uyuşmazlığı

**01.12.2026 · Çelişki ara: yazım hataları ve tarih uyuşmazlığı** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Kullanımlar ekranındaki Çelişki ara butonu kayıtlardaki çelişkileri listeler. Yazım hataları: seri harfi küçük yazılmış (c101100 yerine C101100), seri harfi ile sıra no arasında boşluk var (C 101100), seri harfi hiç yazılmamış (101100); her birinde doğru yazım gösterilir. Tarih uyuşmazlığı: aynı belge ve seride sıra numarasına göre tarih sırası bozuksa listelenir (örnek: 1001 numaralı belge 01.01.2026, 1002 numaralı belge 03.01.2026, 1003 numaralı belge 02.01.2026 ise 1003 tarih uyuşmazlığıdır). Çelişki sonuçlarında da düzeltme için kalem (Düzenle) ikonu vardır.
**Gerekçe:** Hatalı kayıtlar kullanıcı tarafından aranmadan listelenir ve doğru yazımı gösterilir.
**Reddedilen:** —
**Şema:**

```
Çelişki ara → liste
 • Yazım: c101100 → C101100 · "C 101100" → C101100 · 101100 → seri harfi eksik
 • Tarih: 1001=01.01 · 1002=03.01 · 1003=02.01 → 1003 uyuşmazlık
Her satırda doğru yazım + kalem (Düzenle)
```

### K-19 · Çelişki raporu kapsamı ve e-posta kuralları

**01.12.2026 · Çelişki raporu kapsamı ve e-posta kuralları** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Kapsam: Genel Merkez kendi çelişkilerini ve tüm şube ve temsilciliklerin çelişkilerini görür; şube kendi çelişkilerini, temsilcilik kendi çelişkilerini görür. Rapor yapı, birim (Genel Merkezde müdürlük) ve alt birim seçilerek alınır. Gönderilmeden önce ekranda e-postanın kime gideceği gösterilir. E-posta adresi YOP personel kartından alınır.
Genel Merkez: kendi müdürlüğünü seçerse e-posta birim sorumlusu ile alt birim sorumlusuna gider. Şube: şube seçerse şubenin birim ve alt birim sorumlusuna gider; şubede kontrol Şube Müdüründedir: Şube Müdürü raporu alırsa ilgili Belge Yöneticisine ve onun alt birimindeki sorumluya e-posta gönderir; birim yöneticisi (Belge Yöneticisi) raporu kendisi alırsa yalnızca kendi biriminin çelişkilerini görür ve alt birimlerine e-posta gönderir. Temsilcilik: temsilcilik seçerse Belge Sorumlusuna ve zimmet kimin üzerindeyse o alt birim sorumlusuna otomatik gider; Temsilci raporu çekerse Belge Sorumlusuna ve alt birim sorumlusuna e-posta atabilir; Belge Sorumlusu raporu çekerse alt birim sorumlusuna e-posta atabilir. Alt birim sorumlusu raporu çekerse düzeltme yapar; e-posta gönder butonu yoktur. Alt birim sorumlusu her yapıda yalnızca kendi alt biriminin çelişkilerini görür. Bildirim Ayarlar > Bildirimler'de "Kullanım, iptal ve zayi kayıtları" grubundadır.
**Gerekçe:** Çelişkiyi doğru kişiye ulaştırmak ve her rolü kendi kapsamıyla sınırlamak.
**Reddedilen:** —
**Şema:**

```
Raporu alan            → e-posta alıcıları
GM (kendi müdürlüğü)    → birim sorumlusu + alt birim sorumlusu
Şube Müdürü             → ilgili Belge Yöneticisi + onun alt birim sorumlusu
Şube BY (kendi birimi)  → alt birimleri
Temsilci                → Belge Sorumlusu + alt birim sorumlusu
Belge Sorumlusu         → alt birim sorumlusu
Alt birim sorumlusu     → e-posta YOK, düzeltme yapar
Gönderimden önce alıcılar ekranda gösterilir
```

### K-20 · Otomatik çelişki taraması (varsayılan 18:00, Ayarlar'dan değişir; K-80) ve bildirim

**01.12.2026 · Otomatik çelişki taraması (varsayılan 18:00, Ayarlar'dan değişir; K-80) ve bildirim** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Sistem varsayılan olarak her gün 18:00'de (saat ve sıklık Ayarlar'dan değiştirilir; K-80) çelişki raporunu otomatik hazırlar ve "Çelişki raporu almalısınız" bildirimi gönderir (alıcılar bildirim ayarlarındaki roller). Çelişki yoksa işlem yapılmaz ve rapor boş kalır. Bildirim açılıp yazıya basılınca doğrudan Kullanımlar ekranındaki Çelişki ara butonuna gelinir. Ayar: Ayarlar > Onay ve kayıt kuralları > Otomatik çelişki taraması (aç/kapa, saat, sıklık; K-80). Akış Tanımlar > Onay akışları > Çelişki sekmesindedir; bildirimler Ayarlar > Bildirimler > Çelişki grubundadır (günlük rapor, role göre e-posta gönderimleri, çelişki düzeltildi).
**Gerekçe:** Çelişkiler kullanıcı beklemeden her gün otomatik taranır.
**Reddedilen:** —
**Şema:**

```
Varsayılan her gün 18:00 otomatik tarama (saat ve sıklık Ayarlar'dan değişir; K-80)
 ├─ çelişki yok → işlem yok (rapor boş)
 └─ çelişki var → bildirim "Çelişki raporu almalısınız"
                  → yazıya bas → Kullanımlar > [Çelişki ara]
Ayar: aç/kapa + saat + sıklık (Ayarlar > Onay ve kayıt kuralları)
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/575e168d-d481-4fdd-bb6e-7bcd9a28c678/c18017d1-6c80-437b-9550-9dfbe954a894?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC81NzVlMTY4ZC1kNDgxLTRmZGQtYmI2ZS03YmNkOWEyOGM2NzgvYzE4MDE3ZDEtNmM4MC00MzdiLTk1NTAtOWRmYmU5NTRhODk0IiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.8oZPe_2PF8wiZ__hpPCIUt4K6QjRsaCTpyRJxqq2djE","alt":"K-20.png"}}</linear-image>

### K-21 · Çelişki düzeltme ve YOP ile eşitleme

**01.12.2026 · Çelişki düzeltme ve YOP ile eşitleme** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Düzeltme YOP üzerinden ya da Kullanımlar listesinde belgenin sağındaki kalem (Düzenle) ikonuyla yapılır; Çelişki sonuçlarında da kalem vardır. Buradan yapılan düzeltme YOP'taki kayda otomatik yansır; YOP'ta yapılan düzeltme buraya otomatik gelir.
**Gerekçe:** Aynı kaydın iki sistemde farklı kalması önlenir.
**Reddedilen:** —
**Şema:**

```
Düzeltme: Kullanımlar (kalem) ⇄ YOP
Her iki yönde otomatik eşitlenir
```

### K-22 · Çelişki raporu (Raporlar)

**01.12.2026 · Çelişki raporu (Raporlar)** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Çelişki raporunda şunlar görünür: çelişkinin ne zaman tespit edildiği, e-postanın ne zaman ve kime gittiği, çelişkinin ne zaman, nereden (Kullanımlar veya YOP) ve kim tarafından düzeltildiği. Durumlar: Açık, E-posta gönderildi, Düzeltildi. Filtreler: yapı, durum, çelişki türü, tespit tarihi aralığı, birim, alt birim ve zimmetli. Kapsam role göredir: GM tümü, şube ve temsilcilik kendini, alt birim kendi alt birimini görür. Raporlar menüsünde Çelişki raporu bulunur.
**Gerekçe:** Çelişkinin tespitinden düzeltilmesine kadar tüm süreç izlenir.
**Reddedilen:** —
**Şema:**

```
Durum: Açık → E-posta gönderildi → Düzeltildi
Kayıt: tespit zamanı · e-posta (ne zaman, kime) · düzeltme (ne zaman, nereden, kim)
Filtre: yapı, durum, tür, tarih aralığı, birim, alt birim, zimmetli
```

### K-23 · Raporlar ve menü sırası

**01.12.2026 · Raporlar ve menü sırası** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Genel Durum Raporlar menüsünde değildir; menünün en üstünde, Görevlerim'in bir üstünde yer alır. Raporlar (gruplu menü; 12 rapor; K-73): Birim bazlı stok, Koçan Takip Listesi (K-75), Stok girişleri, Stok çıkışları, Belge koçan kullanımı, İptal ve zayi raporu, Alınan zimmetler, İade edilen zimmetler, Zimmet tutanakları, Transfer raporu, Klasör raporu, Çelişki raporu. Her rapor dışa aktarılabilir. Kurallar: Dikkat gerektirenler Genel Durum'da yer almaz, yalnız Görevlerim ekranının Dikkat sekmesindedir (K-30). Birim bazında stok seri ve sıra numarasına göre sıralanır; stokta, kullanımda, kullanılmış ve kullanım bekleyen yaprakları ve iptalleri gösterir. Belge ve koçan envanteri ayrı rapor değildir; içeriği Birim bazlı stok raporundadır (K-73). Belge koçan kullanımı: dönem, birim, belge ve koçan / seri no ile süzülür; koçan durumuna göre daraltılır (Tümü, Stokta, Aktif, Pasif, İptal, Zayi); toplam, kullanılan, kullanım bekleyen, iptal ve zayi yaprak sayılır. Stok girişleri Stok Giriş Zimmet Belgesi No ve Yön.Kur. kararıyla, stok çıkışları çıkış türü ve tutanak no ile, iade edilen ve alınan zimmetler tutanak no ile izlenir. Transfer raporu iç veya dış transfer, hedef birim ve hedef türüyle süzülür.
**Gerekçe:** Stok, transfer, kullanım ve zimmet hareketleri tek yerden raporlanır.
**Reddedilen:** —
**Şema:**

```
Menü: Genel Durum (en üstte, Görevlerim'in üstünde) · Raporlar (12 rapor, gruplu; K-73)
Raporlar grupları: Stok · Kullanım · Zimmet ve iade · Transfer · Klasör · Denetim (ayrıntı K-73)
Her raporda: [Dışa aktar] (sağ üst)
```

### K-24 · 12 rol, Admin rolü ve Rol yetkileri tablosu

**02.12.2026 · 12 rol, Admin rolü ve Rol yetkileri tablosu** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Modülde 12 rol vardır. Genel Merkez: Belge Yöneticisi (GM Belge Yöneticisi), İlgili müdürlük müdürü, Alt birim personeli, Denetmen (salt okunur), Admin. Şube: Şube Belge Yöneticisi, Şube birim müdürü, Şube Müdürü, Alt birim personeli. Temsilcilik: Belge Sorumlusu, Temsilci, Alt birim personeli. Genel Merkezde Belge Yöneticisi müdürlük başınadır: her belge sahibi müdürlüğün kendi Belge Yöneticisi vardır ve yalnız kendi müdürlüğünün belgelerini yönetir ve onaylar; Bağışçı İlişkileri ve Yardım Hizmetleri müdürlüklerinde Belge Yöneticisi yoktur (K-48). Müdürlüğün Belge Yöneticisi tüm yapıları (Genel Merkez, şubeler, temsilcilikler) görür ama yalnız kendi müdürlüğünün belge türleri için. Admin Genel Merkezde yeni bir roldür ve tüm ekranlarda tam yetkilidir (tam yetki). Denetmen tüm kayıt ve raporları görür, işlem yapmaz; salt okunur kalır. Hangi rolün hangi ekranı gördüğü Rol yetkileri tablosunda tanımlıdır (İşlem / Görür / yok); tablonun tüm hücreleri onaylanmıştır. Tabloyu yalnız Admin düzenler: hücreye bastıkça İşlem, Görür, Yok olarak değişir; Kaydet ile tüm ekranların menüsü hemen bu tabloya göre çalışır; Vazgeç ve Varsayılana dön vardır. Görevlerim satırı ve Admin'in Rol yetkileri hücresi sabittir. Tanımlar, Ayarlar, Görünüm ve Rol yetkileri yalnız Admin rolündedir. Belge Stoğu > Zimmetli ve Zimmetsiz artık tüm rollerde görünür (Denetmen "Görür", diğerleri "İşlem"); Şube Müdürü Stok girişi yapmaz ama Belge Stoğu > Zimmetli ve Zimmetsiz ekranlarını görür. Tam rol × ekran tablosu tasarım dokümanının 3. bölümündedir. Şube birim müdürü rolü K-39'dadır.
**Gerekçe:** Ekran erişimi tek bir tablodan yönetilir ve yalnız Admin değiştirebilir.
**Reddedilen:** —
**Şema:**

```
GM       : Belge Yöneticisi · İlgili müdürlük müdürü · Alt birim personeli · Denetmen (salt okunur) · Admin (tam yetki)
Şube     : Şube Belge Yöneticisi · Şube birim müdürü · Şube Müdürü · Alt birim personeli
Temsilcilik: Belge Sorumlusu · Temsilci · Alt birim personeli
Rol yetkileri tablosu: hücre = İşlem → Görür → Yok (yalnız Admin)
Tanımlar · Ayarlar · Görünüm · Rol yetkileri = yalnız Admin
```

### K-25 · Ekranda ne görüneceğini belirleyen üç katman

**01.12.2026 · Ekranda ne görüneceğini belirleyen üç katman** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Ekranda ne görüneceği üç katmanla belirlenir: (1) Ekran erişimi Rol yetkileri tablosundan gelir ve tabloyu yalnız Admin değiştirir; (2) kapsam kullanıcının YOP'taki yapı ve biriminden gelir: GM Belge Yöneticisi, İlgili müdürlük müdürü, Denetmen ve Admin tüm yapıları, şube rolleri yalnız kendi şubesini, temsilcilik rolleri yalnız kendi temsilciliğini, alt birim personeli yalnız kendi zimmetini görür; kapsamı tek yapı olana birim filtresi sabit görünür (seçilemez); (3) onay düğmesini Onay akışlarına göre yalnız sıradaki onaycı görür.
**Gerekçe:** Erişim, kapsam ve onay yetkisi birbirinden bağımsız ve izlenebilir tutulur.
**Reddedilen:** —
**Şema:**

```
Katman 1: Ekran erişimi  ← Rol yetkileri tablosu (yalnız Admin değiştirir)
Katman 2: Kapsam         ← YOP'taki yapı ve birim
Katman 3: Onay düğmesi   ← Onay akışları (yalnız sıradaki onaycı)
```

### K-26 · Görevlerim ekranları (12 ayrı pano)

**01.12.2026 · Görevlerim ekranları (12 ayrı pano)** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Her rol yalnız yetkili olduğu sayfaları ve işlemleri görür. Her rolün ayrı bir Görevlerim ekranı vardır; Görevlerim 12 rol için 12 ayrı panodur ve ortak ekran yoktur; rol seçilince o rolün Görevlerim ekranı görünür. Görevlerim ekranı rolün bekleyen işlerini gösterir (Genel Durum yetkisi olan rollerde modül Genel Durum ile açılır). GM Belge Yöneticisi tüm yapıları görür ama yalnız kendi müdürlüğünün belge türleri için, Şube Belge Yöneticisi yalnız kendi şubesini görür (kapsam roldendir). Şube Müdürünün kendi Görevlerim ekranı vardır (yalnız kendi şubesi). Şube birim müdürünün Görevlerim ekranı İlgili müdürlük müdürü ekranının şube kapsamlı hâlidir (yalnız kendi şubesi). Görevlerim ekranları (12 pano): GM Belge Yöneticisi, İlgili müdürlük müdürü, GM Alt birim personeli, Denetmen, Admin, Şube Belge Yöneticisi, Şube birim müdürü, Şube Müdürü, Şube Alt birim personeli, Belge Sorumlusu, Temsilci, Temsilcilik Alt birim personeli. Görevlerim dışındaki ekranlarda ekranı görme yetkisi olmayan rol için "Bu ekranı görüntüleme yetkiniz yok" boş durum ekranı gösterilir. Ekranların içeriği K-30, K-31 ve K-32'dedir.
**Gerekçe:** Her rolün bekleyen işi ve kapsamı farklıdır; Görevlerim her rol için ayrı panodur.
**Reddedilen:** —
**Şema:**

```
Görevlerim = 12 rol, 12 ayrı pano (ortak ekran yok) · rol seçilince o rolün Görevlerim ekranı görünür
 GM       : GM Belge Yöneticisi · İlgili müdürlük müdürü · GM Alt birim personeli · Denetmen · Admin
 Şube     : Şube Belge Yöneticisi · Şube birim müdürü · Şube Müdürü · Şube Alt birim personeli
 Temsilcilik: Belge Sorumlusu · Temsilci · Temsilcilik Alt birim personeli
Kapsam roldendir: GM Belge Yöneticisi tüm yapılar (yalnız kendi müdürlüğünün belge türleri) · Şube Belge Yöneticisi yalnız kendi şubesi
Şube birim müdürü ekranı = İlgili müdürlük müdürü ekranının şube kapsamlı hâli
```

### K-27 · Tanımlar: kurulum sırası, belge türleri, birimler, depolar, roller, koçan durumları

**01.12.2026 · Tanımlar: kurulum sırası, belge türleri, birimler, depolar, roller, koçan durumları** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Modül ilk kullanılacağında Tanımlar açılır. Kurulum sırası: 1 Belge türleri, 2 Birimler ve Alt birimler, 3 Depolar, 4 Roller ve kişiler, 5 Onay akışları, 6 Ayarlar. Stok girişinden önce tüm belge, makbuz ve koçan tanımları oluşturulur.
Belge türleri: altı belge; sorumlu müdürlük, biçim (Cilt / A4), sayım birimi (Koçan / Paket), nüsha ve içerik. Cilt belgeler koçan, diğerleri paket sayılır; Cilt: 50 asıl + 50 koçan yaprağı. Paket belgelerin üçünün de nüshası Asıl + Suret'tir: Gider Makbuzu A4, Ayni Yardım Teslim Belgesi, Ayni Bağış Alındı Belgesi. Altı belgenin hepsinde Adet vardır: koçan belgelerde bir koçandaki asıl yaprak sayısı (50), paket belgelerde bir paketteki belge sayısı (500); raporlar toplam belge sayısını bu adetle hesaplar. Cilt seçilirse sayım birimi Koçan, A4 seçilirse Paket olur. Belge türü tanımında "Kullanan birimler" alanı vardır; her belge için kullanan birimler K-47'ye göre tanımlanır.
Birimler ve Alt birimler: Tanımlar'da iki ayrı sekmedir (K-60). Genel Merkez, Şube ve Temsilcilik ayrı gruplardır; birim bilgileri (birim, birim tipi, üst birim, alt birim, depo) YOP'tan seçilir, elle yeni birim yazılmaz; birim tipi değer listesi YOP'tan aynen alınır (K-42).
Depolar: belgeler ilgili müdürlüğün deposunda muhafaza edilir; depo için yapı, birim (YOP'tan), depo adı, depo sorumlusu ve alt sorumlu tanımlanır. Depo sorumlusu kuralı: Genel Merkez'de belge sahibi müdürlüğün Belge Yöneticisi (belge yöneticisi olmayan müdürlükte depo tanımlanmaz, K-48); Şube'de Şube Belge Yöneticisi (alt sorumlular İdari İşler sorumlusu ve Şube Müdürü); Temsilcilik'te Belge Sorumlusu. İlgili müdürlük müdürü ve Şube birim müdürü depo sorumlusu değildir (K-40).
Roller ve kişiler: belge yöneticisi, İlgili müdürlük müdürü, sayman, şube belge yöneticisi (2 kişi), departman sorumlusu, İdari İşler sorumlusu, Şube Müdürü, Şube birim müdürü, temsilci, temsilcilik belge sorumlusu, birim sorumlusu; her role kişi veya rol grubu atanır. Roller YOP ile entegredir: burada eklenen rol YOP'a eklenir ve modülde bir kişiye yapılan rol ataması da YOP'a gönderilir (yalnız rol tanımı değil); YOP'ta eklenen rol burada görünür. YOP'a yazma, modüldeki tek YOP bağlantı katmanı üzerinden yapılır (K-41, K-43). Kurullar: Yönetim Kurulu ve Şube Yönetim Kurulu stok alımını onaylar.
Koçan durumları: Stokta, Aktif, Pasif, İptal, Zayi; yeni durum ve rengi eklenebilir; durumun adı, rengi, tanımı ve geçebileceği durumlar güncellenebilir. İptal ve Zayi yalnızca Aktif koçandan gelir. Talep türleri: Temsilcilik, Şube, Genel Merkez; Admin Ayarlar ve Tanımlar > Tanımlar > Talep türleri'nde ekler ve adını düzeltir (K-57).
**Gerekçe:** Modülün çalışması için gereken temel veriler tek ekrandan ve YOP ile uyumlu tanımlanır.
**Reddedilen:** —
**Şema:**

```
Kurulum sırası: 1 Belge türleri → 2 Birimler ve Alt birimler → 3 Depolar
 → 4 Roller ve kişiler → 5 Onay akışları → 6 Ayarlar
Birim/rol bilgisi YOP'tan seçilir, elle yeni birim yazılmaz
Rol: burada eklenen rol tanımı ve yapılan rol ataması YOP'a gider (YOP bağlantı katmanı), YOP'ta eklenen burada görünür
```

### K-28 · Onay akışları: 10 sekme ve yalnız Admin düzenler

**01.12.2026 · Onay akışları: 10 sekme ve yalnız Admin düzenler** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Tanımlar > Onay akışları'nda 10 akış ayrı sekmelerde iş süreci diyagramıyla gösterilir: GM talep, Şube talep, Temsilcilik talep, GM stok alımı, Şube stok alımı, Kullanım / iptal / zayi, Çelişki, GM/Şube giden transfer, İç transfer, Temsilcilik dış transfer. Diyagramda adım kutuları, Evet/Hayır karar kutuları, Hayır dalı (Talep kapanır, kapatma sebebi yazılır; temsilcilikte eksik teslimde 9a, 9b, 9c) ve "Onay" / "Onay sonrası · Transfer" bölümleri bulunur. Üç transfer akışı (GM/Şube giden transfer, İç transfer, Temsilcilik dış transfer) eklenmiştir: eksik varsa kısmi kabul edilir ve eksikler aynı talebe bağlı yeni transferle gelir. Onay akışlarının adımlarını yalnız Admin düzenler: adım ekler, siler, sırasını değiştirir, türünü (Adım, Karar, Sonuç, Bölüm, Otomatik, Başlık), adını, kim yaptığını ve kararın Hayır dalını yazar; şema değişikliği anında gösterir; adı boş adım veya Hayır dalı yazılmamış karar kaydedilmez. Akışların adımları tasarım dokümanının 10. bölümünde listelenmiştir.
**Gerekçe:** Akışlar kod değişmeden Admin tarafından güncellenebilir ve tutarlı kalır.
**Reddedilen:** —
**Şema:**

```
Onay akışları (Tanımlar): GM talep · Şube talep · Temsilcilik talep
 · GM stok alımı · Şube stok alımı · Kullanım/iptal/zayi · Çelişki
 · GM/Şube giden transfer · İç transfer · Temsilcilik dış transfer
Düzenleme (yalnız Admin): adım ekle/sil/sırala · tür · ad · kim yapar · Hayır dalı
Kaydedilmez: adı boş adım · Hayır dalı yazılmamış karar
```

### K-29 · Ayarlar: stok uyarıları, kurallar, numaralandırma, bildirimler, kullanım durumları

**02.12.2026 · Ayarlar: stok uyarıları, kurallar, numaralandırma, bildirimler, kullanım durumları** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Stok ve uyarılar: Asgari stok her birim ve belge türü için ayrı, Ayarlar ekranından elle girilir (tanımda değil); stokta bitiş uyarısı stok asgari stoğa ulaştığında (eşit veya altında) çıkar; uyarıyı alacak roller seçilir. Onay ve kayıt kuralları (iş akışından gelir, ayarla kapatılmaz): onay verilmezse talep kapanır ve kapatma sebebi zorunludur; kayıt liste onayından sonra aktif olur; stok alımı kurul kararıyla yapılır (karar no ve tarih zorunlu); sayman onayından sonra sorumluluk müdürlüklere geçer; temsilcilikte eksik teslimde kısmi kabul; teslimatlarda Belge Koçan Zimmet Transfer Tutanağı düzenlenir; Otomatik çelişki taraması (aç/kapa, saat, sıklık; K-80); gecikme süresi (varsayılan 24 saat; bir iş bu süre bekleyince gecikmiş sayılır, K-30). Numaralandırma (Ayarlar > Numaralandırma): numara kodlaması harf + işlem tarihi GGAAYY + yıl boyunca artan 4 haneli sıradır; yıl başında 0001'den başlar (örnek: T1206260001 = 12.06.2026 tarihli, yılın 1. transferi). Harfler: Transfer T, Transfer tutanağı Z, İade İ, Stok Giriş Zimmet Belgesi S, Talep R, İade tutanağı İZ. Admin harfleri Ayarlar > Numaralandırma'dan değiştirebilir; "Sonraki numara" ayarı kalır; "Yıl ile sıfırla" seçeneği yoktur. Kullanım kaydına numara verilmez; belge numarası ve (varsa) YOP kaydı yeterlidir. İade kuralları (Ayarlar > İade kuralları; Admin değiştirebilir): "İhtiyaç kalmayan boş belgeler iade edilebilir" ayarının varsayılanı Kapalıdır; yapıdan GM'ye aylık iadede son gönderim günü varsayılan olarak sonraki ayın 5'idir (geçerse Görevlerim'de gecikmiş, kırmızı görünür); "Dönem yaklaşıyor" bildirimi son gönderim gününden 3 gün önce gider (son gün 5 → ayın 2'si), gün sayısı Ayarlar'dan değiştirilebilir; diğer iade kuralı varsayılanları K-35'tedir. Ayarlar'daki aç/kapa anahtarları açıkken açık yeşil işaretli (#16A34A), kapalıyken nötr gridir. Seri ve sıra no kontrolü: aynı belge türünde aynı seri ve sıra no ikinci kez girilemez; ilk koçan son koçandan büyük olamaz. Bildirimler: iki kanal vardır, Uygulama içi ve E-Posta; her işlemde bildirim alacak roller seçilir; Admin varsayılanları değiştirebilir; e-posta adresleri YOP personel kartından alınır; stokta bitiş uyarısını alacak roller de burada seçilir. Bildirim varsayılanları onaylandı (grup grup onaylandı). GM talep (8 işlem), Şube talep (7 işlem) ve Temsilcilik talep (15 işlem) grupları tasarımdaki rol ve kanallarla varsayılandır. GM stok alımı ve Şube stok alımında yalnız "Belgeler GM stoğuna alındı" (Belge Yöneticisi ve İlgili müdürlük müdürü; uygulama içi açık, e-posta kapalı) ve "Belgeler şube stoğuna alındı" (Şube Belge Yöneticisi, Şube birim müdürü ve Şube Müdürü; uygulama içi açık, e-posta kapalı) bildirimi kalır; sistem dışı adımlar (İhtiyaç talebi açıldı, Yönetim Kurulu onayladı, Matbaadan geldi, Sayman saydı ve onayladı — her yapıda 4, toplam 8) ve "Sayman" rolü bildirimlerden çıkar. "Sayım ve denetim kaydı açıldı" bildirimi çıkar (K-31 ile kaldırılan özellik). "Stok asgari stoğa ulaştı" (uygulama içi + e-posta) deponun yetkilisine gider: GM deposu → Belge Yöneticisi ve İlgili müdürlük müdürü; Şube deposu → Şube Belge Yöneticisi, Şube birim müdürü ve Şube Müdürü; Temsilcilik → Belge Sorumlusu ve Temsilci. Kullanım/iptal/zayi (7) ve Çelişki (9) gruplarında birden çok yapının rolü yazılı olan bildirimler yalnız kaydın (çelişkinin) ait olduğu yapıdaki kişiye gider. Eklenen 8 bildirim: Transfer — (1) Transfer gönderildi, teslim bekleniyor → alıcı yetkilisi (uyg+e-posta); (2) Eksiksiz teslim alındı, tutanak çıktı → gönderen yetkili (uyg); (3) Kısmi kabul, eksik bildirildi → gönderen yetkili (uyg+e-posta); (4) Eksikler yeni transferle gönderildi → alıcı yetkilisi (uyg); (5) İç transfer gönderildi → birim sorumlusu (uyg+e-posta); (6) İç transfer teslim alındı → gönderen yetkili (uyg). Klasöre takılanlar — (7) Doğrulama bekleyen belge var → Belge Sorumlusu / Şube Belge Yöneticisi / GM Belge Yöneticisi, yalnız kaydın yapısındaki kişi (uyg); (8) Klasörde doğrulandı işaretlendi → kullanan alt birim (uyg). İade bildirimleri (varsayılan, Admin değiştirebilir): İade gönderildi → alıcı (uygulama içi); Teslim alındı → gönderen (uygulama içi); Kısmi kabul → gönderen (uygulama içi + e-posta); Dönem yaklaşıyor (3 gün kala) → Belge Sorumlusu / Şube Belge Yöneticisi (uygulama içi); Dönem gecikti → Belge Sorumlusu / Şube Belge Yöneticisi + Temsilci / Şube birim müdürü (tanımlı değilse Şube Müdürü) + GM Belge Yöneticisi (uygulama içi + e-posta). Bildirim alıcı kuralı: Dış transferde bildirim alıcı yapının depo sorumlusuna gider; alt birim personeline dış transfer bildirimi gitmez; iç transferde bildirim alıcı birim sorumlusuna gider; iadede bildirim kaydın taraflarına (gönderen ve alıcı yapı) gider; diğer kayıtlarda yalnız kaydın yapısındaki kişiye; GM Belge Yöneticisi iadenin alıcısı olduğu için "Dönem gecikti" bildirimini alır. Talep bildirimlerinin alıcıları bildirim ayarlarında belirlenir: Ayarlar > Bildirimler'de talep işlemleri için alıcı roller, onay zincirindeki başka yapının rolleri de dahil seçilebilir. Bildirimlerin arşive alınma süresi Ayarlar > Bildirimler'de Admin tarafından değiştirilir (varsayılan 12 ay; K-81). Raporlar: varsayılan dönem ve varsayılan birim. Kullanım durumları: Kullanıldı, İptal edildi, Zayi edildi (renk ve tanım düzenlenebilir, yeni durum eklenebilir).
**Gerekçe:** Uyarı, numaralandırma ve bildirim davranışı tek ekrandan yönetilir.
**Reddedilen:** —
**Şema:**

```
Ayarlar: Stok ve uyarılar · Onay ve kayıt kuralları (gecikme süresi: varsayılan 24 saat) · Numaralandırma (harf + GGAAYY + 4 haneli sıra; Sonraki numara kalır) · İade kuralları (son gönderim günü 5 · dönem yaklaşıyor 3 gün · boş belge iadesi Kapalı)
 · Bildirimler (işlem × Uygulama içi / E-Posta, rol seçimi; varsayılanlar onaylı)
 · Raporlar (varsayılan dönem, birim) · Kullanım durumları
Asgari stok: birim + belge türü başına, elle girilir
Uyarı: stok ≤ asgari stok
```

### K-30 · Görevlerim ekranı iş masasıdır, Genel Durum ayrıdır; kartlar nötr, renk yalnız durumu gösterir

**02.12.2026 · Görevlerim ekranı iş masasıdır, Genel Durum ayrıdır; kartlar nötr, renk yalnız durumu gösterir** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Görevlerim, kişinin "bugün ne yapmam gerekiyor" ekranıdır; Genel Durum genel durum ve analiz ekranı olarak ayrı kalır. Sol menüde Genel Durum en üstte, hemen altında Görevlerim durur; Genel Durum yetkisi olan rollerde modül açılınca Genel Durum, öteki rollerde Görevlerim açılır. Her rolün Görevlerim ekranı vardır (12 rol, 12 ayrı pano) ve aynı iskeletle iki sekmeden oluşur: Görevlerim ve Dikkat (başlığın altında iki kutulu sekme). Sekmelerin sağ üstünde bildirim rozeti gibi toplam sayı yazar: Görevlerim rozeti Yapmam gerekenler kartlarının toplamıdır, Dikkat rozeti Dikkat kartlarının toplamıdır; işlem tamamlandıkça sayı anında düşer, toplam 0 olunca rozet görünmez; rozet renkleri aşağıdaki renk kuralıdır. Görevlerim sekmesi: (1) Yapmam gerekenler — sayı kartları, tıklayınca ilgili listeye gider; (2) Onayımı / işlemimi bekleyenler — tek liste, Tür sütunuyla. Dikkat sekmesi: Dikkat gerektirenler — Yapmam gerekenler gibi yan yana kartlar: Asgari stok altı, Kısmi kabul, Çelişki ve rolünde varsa Uzun süre zimmetsiz bekleyen koçanlar; kart tıklanınca ilgili listeye o uyarıya göre süzülmüş gider; kartta sayı rozeti vardır, uzun ad kısaltılır ve tam açıklama ipucu olarak çıkar. Çelişki, Yapmam gerekenler'de değil Dikkat'tedir. Görevlerim ekranında Kısayollar bölümü yoktur (ekranlara menüden gidilir) ve Admin'in Yönetim bölümü yoktur. Aktif koçan ve toplam stok gibi genel sayılar Görevlerim'de yer almaz, yalnız Genel Durum'dadır; Dikkat gerektirenler ise yalnız Görevlerim ekranının Dikkat sekmesindedir, Genel Durum ve diğer tüm ekranlardan kalkmıştır (12 rol); kişiye ait onay bekleyen işler Genel Durum'da değil Görevlerim'dedir. Liste ve sayılar kişinin kapsamıyla sınırlıdır: GM Belge Yöneticisi tüm yapılar (yalnız kendi müdürlüğünün belge türleri için), şube kendi şubesi, temsilcilik kendisi, alt birim kendi zimmeti. Kutular küçük ve eşit boyuttadır, nötrdür (beyaz ve gri); renk yalnız durumu gösterir. Kutuda iş yoksa kart ve halkalı grafik gridir (sayı rozeti gri "0"). Bekleyen iş varsa rozet ve halka sarıdır. Süresi geçen (gecikmiş) ya da kritik iş ya da açık çelişki varsa rozet kırmızıdır. Bir iş 24 saat bekleyince gecikmiş sayılır; bu süre varsayılandır ve Ayarlar > Onay ve kayıt kuralları'ndan güncellenebilir. Tıklanabilir kartlar ve satırlar üzerine gelince etkileşim alır (T-12). Kısa adlar: Talep onayı, Kayıt onayı, Teslim al, Teslim onayı, Transfer hazırla, İade et, İade al, İade onayı, GM onayı, Taleplerim, Kayıtlarım; Denetmen'de İptal ve Zayi. Uzun açıklama kutunun üzerine gelince ipucu olarak çıkar. Role göre içerik (Görevlerim sekmesi | Dikkat sekmesi):

* Alt birim personeli (GM, Şube, Temsilcilik): Taleplerim · Teslim al (iç transferler) · Kayıtlarım (onay bekleyenler) · İade et (iade edilecek belgeler) | Dikkat: Çelişki (düzeltmem gerekenler; "Çelişki raporu almalısınız" 18:00 bildirimi).
* Belge Sorumlusu (Temsilcilik): Talep onayı (1. onay) · Kayıt onayı (kullanım/iptal/zayi, 1. onay) · Teslim al (dış gelen transferi sayar ve teslim alır, 1. onay) · Transfer hazırla (dış transfer) · İade et · İade al | Dikkat: Çelişki, asgari stok altı belgeler, kısmi kabul (eksik bildirimi).
* Temsilci: Talep onayı (2. onay) · Kayıt onayı (2. onay) · Teslim onayı (dış gelen transfer, 2. onay) · Transfer hazırla (dış transfer) · İade onayı (GM'ye gidecek aylık iadeler gönderimden önce) | Dikkat: Çelişki, asgari stok altı, kısmi kabul.
* Belge Yöneticisi (GM: tüm yapılar, yalnız kendi müdürlüğünün belge türleri için; Şube: kendi şubesi — aynı ekran): Talep onayı (1. onay) · Kayıt onayı (1. onay) · Transfer hazırla (onaylı talepler) · Teslim al (dış gelen transferi sayar ve teslim alır, 1. onay) · İade al · İade et | Dikkat: Çelişki, asgari stok altı, uzun süre zimmetsiz depoda bekleyen koçanlar, kısmi kabul edilen transferler.
* Şube Müdürü: Talep onayı (2. onay, Şube birim müdürü tanımlı değilse; kart her zaman görünür, iş yoksa gri) · Kayıt onayı (2. onay, Şube birim müdürü tanımlı değilse; kart her zaman görünür, iş yoksa gri) · Teslim onayı (dış gelen transfer, 2. onay, Şube birim müdürü tanımlı değilse; kart her zaman görünür, iş yoksa gri) · Transfer hazırla (dış transfer) · İade onayı (Şube birim müdürü tanımlı değilse; GM'ye gidecek aylık iadeler gönderimden önce) | Dikkat: Çelişki (şube), asgari stok altı, kısmi kabul.
* Şube birim müdürü (Şube): Talep onayı (2. onay; Şube Belge Yöneticisi'nden sonra) · Kayıt onayı (2. onay) · Teslim onayı (dış gelen transfer, 2. onay) · İade onayı (GM'ye gidecek aylık iadeler gönderimden önce) · Transfer hazırla (dış transfer) | Dikkat: Çelişki (şube), asgari stok altı, zimmetsiz bekleyen koçanlar, kısmi kabul.
* İlgili müdürlük müdürü (GM): Talep onayı (2. onay) · GM onayı (temsilcilik taleplerinde) · Kayıt onayı (2. onay) · Teslim onayı (dış gelen transfer, 2. onay) | Dikkat: Çelişki, asgari stok altı, zimmetsiz bekleyen koçanlar, kısmi kabul.
* Denetmen: K-31. Admin: K-32.

**Gerekçe:** Kişi açılışta yapacağı işi görür; genel analiz Genel Durum'da tekrar edilmeden kalır. Durum renkleri (kırmızı/yeşil/sarı) yalnız durum bildirir (Anayasa kuralı).
**Reddedilen:**

* Görevlerim kalksın, modül Genel Durum ile açılsın.
* Görevlerim ile Genel Durum'u tek ekranda birleştirmek.
* Durum dışı ayrı renkler (mavi, mor, camgöbeği...).
* Mevcut renkleri kural istisnası olarak tutmak.
* Yalnız sayının renkli olması.
* Yalnız "sayı>0 ise sarı" kuralı.
* Görevlerim adı yerine "İşler ve Görevler".
* Kısayollar bölümünün ve Admin Yönetim bölümünün kalması.

**Şema:**

```
Görevlerim (her rol, aynı iskelet; kapsam kişiye göre; Genel Durum menünün en üstünde, yetkisi olanda ilk açılan)
 Sekme Görevlerim [toplam rozeti]
  1. Yapmam gerekenler      → sayı kartları, tıklayınca ilgili liste
     kutular küçük, eşit ve nötr (beyaz/gri) · renk yalnız durumu gösterir · uzun açıklama ipucu
     iş yok → kart ve halka gri · bekleyen iş → rozet ve halka sarı
     gecikmiş iş (24 saat bekleyen; Ayarlar > Onay ve kayıt kuralları) → rozet kırmızı
     Talep onayı · Kayıt onayı · Teslim al (1. onay) · Teslim onayı (2. onay) · Transfer hazırla · İade et · İade al · İade onayı · GM onayı · Taleplerim · Kayıtlarım · Denetmen: İptal, Zayi
  2. Onayımı/işlemimi bekleyenler → tek liste, Tür sütunu
 Sekme Dikkat [toplam rozeti]
  Dikkat gerektirenler      → yan yana kartlar: Asgari stok altı · Kısmi kabul · Çelişki · (rolünde varsa) Uzun süre zimmetsiz bekleyen koçanlar
                              tıklayınca süzülmüş liste · sayı rozeti: 0 gri, var sarı, kritik kırmızı
 Kısayollar YOK · Admin Yönetim bölümü YOK
Genel sayılar (aktif koçan, toplam stok) → yalnız Genel Durum
Kişiye ait onay bekleyen işler → Görevlerim
```

### K-31 · Denetmen Görevlerim'i salt okunur izleme ekranıdır

**02.12.2026 · Denetmen Görevlerim'i salt okunur izleme ekranıdır** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Denetmen Görevlerim'inde onay verme ve kayıt açma yoktur. İzleme kutuları (Görevlerim sekmesi): İptal · Zayi; kutular nötrdür (beyaz ve gri), renk yalnız durum rozetindedir (uzun açıklama — bu dönem iptal edilenler, bu dönem zayi edilenler — ipucu olarak çıkar). Dikkat sekmesi: Çelişki (açık çelişki varsa rozet kırmızı), asgari stok altı, uzun süre zimmetsiz bekleyen koçanlar. Kısayollar bölümü yoktur. Kapsam tüm yapılardır.
**Gerekçe:** Denetmen her ekranda salt okunurdur (K-24).
**Reddedilen:** Denetmen İptal ve Zayi için onay adımına eklensin.
**Şema:**

```
Denetmen Görevlerim (salt okunur, tüm yapılar)
 Sekme Görevlerim: kutular İptal · Zayi (kutular gri; renk yalnız durum rozetinde) (uzun açıklama ipucu: bu dönem iptal edilenler · bu dönem zayi edilenler)
 Sekme Dikkat    : Çelişki (açık çelişki kırmızı) · asgari stok altı · uzun süre zimmetsiz bekleyen koçanlar
 Kısayollar YOK
 Onay YOK · kayıt açma YOK
```

### K-32 · Admin'in ayrı Görevlerim ekranı

**01.12.2026 · Admin'in ayrı Görevlerim ekranı** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Admin, İlgili müdürlük müdürünün Görevlerim ekranını değil kendi ekranını kullanır. İçerik: İlgili müdürlük müdürünün kartları, listesi ve uyarıları; Yönetim bölümü ve kısayollar yoktur (Rol yetkileri, Onay akışları, Tanımlar, Ayarlar ve Görünüm'e menüden gidilir).
**Gerekçe:** Admin, İlgili müdürlük müdürünün kartlarını kendi ekranında görür; yönetim ekranlarına menüden gidilir.
**Reddedilen:** Admin, İlgili müdürlük müdürünün ekranını kullanmaya devam etsin.
**Şema:**

```
Admin Görevlerim
 İlgili müdürlük müdürü kartları + liste + uyarılar
 Yönetim bölümü YOK · Kısayollar YOK (Rol yetkileri · Onay akışları · Tanımlar · Ayarlar · Görünüm menüden)
```

### K-33 · Her ekranda "Yetkiler" bilgisi

**01.12.2026 · Her ekranda "Yetkiler" bilgisi** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Her ekranda başlığın yanında "Yetkiler" düğmesi bulunur; basınca açılan pencerede: seçili rolün bu ekrandaki durumu (İşlem yapabilir / Yalnız görür / Bu ekranı göremez); ekranı İşlem yapabilen, Yalnız gören (salt okunur) ve Göremeyen (yetkisi yok) roller; ekrandaki işlevler ve her işlevi kullanabilen roller ("Siz kullanabilirsiniz / kullanamazsınız"), listede olmayan rollerin o işlevi göremediği. İşlevli ekranlar: Kullanımlar (+ Kullanım Ekle; 1. onay; 2. onay; Çelişki ara ve rapor; Çelişki e-postası; kalemle düzeltme), Gelen talepler (1. onay; 2. onay; temsilcilik talebinde GM kabul ve onayı), Talep oluşturma yetkisi (talep açma), Gelen transferler GM ve Şube (şubeye gelen dış transferi teslim alma yalnız depo sorumlusu; iç transferi teslim alma birim sorumlusu), Gelen transferler Temsilcilik (temsilciliğe gelen dış transferi teslim alma yalnız Belge Sorumlusu; iç transferi teslim alma birim sorumlusu), Çelişki raporu (rapor alma; e-posta gönderme), Rol yetkileri ve Tanımlar (Admin düzenlemesi). Bilgi Rol yetkileri tablosundan anlık gelir; Admin tabloyu değiştirince pencere de güncellenir.
**Gerekçe:** Kullanıcı ve yönetici bir ekranı kimin ne ölçüde kullanabildiğini ekrandan görür.
**Reddedilen:** —
**Şema:**

```
Ekran başlığı  [Yetkiler]
 → Seçili rolün durumu: İşlem yapabilir | Yalnız görür | Bu ekranı göremez
 → Ekranı: İşlem yapabilen · Yalnız gören · Göremeyen roller
 → İşlevler ve kullanabilen roller ("Siz kullanabilirsiniz / kullanamazsınız")
Kaynak: Rol yetkileri tablosu (anlık); Admin değiştirince güncellenir
```

### K-34 · Klasöre takılanlar

**02.12.2026 · Klasöre takılanlar** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Ayni Yardım Teslim Belgesi ve Ayni Bağış Alındı Belgesi kullanılınca ilgili dosyaya / klasöre takılır. Liste bu modülün Kullanımlar ekranındaki kayıtlardan oluşur (YOP'tan gelenler ve manuel kayıtlar). Sütunlar: belge no, belge türü, kullanım tarihi, kullanan, kaynak, klasör durumu, klasör (K-64). Alt birim personeli yalnız kendi kullandıklarını görür ve hangilerinin kullanıldığını ve klasörde olduğunu bilir; Belge Sorumlusu (şubede Şube Belge Yöneticisi, GM'de GM Belge Yöneticisi) ve Admin, zimmet alt birimde olsa bile kontrol amacıyla görür ve kontrol ettiklerini tek tek ya da "Tümünü seç" ile seçip "Klasörde doğrulandı" olarak işaretler; üst amirler ve Denetmen görür. Durumlar: Klasörde · Klasörde doğrulandı. Liste Klasör İşlemleri (üst menü) ekranının "Klasördekiler" sekmesindedir (K-69).
**Gerekçe:** Kullanılan ayni belgelerin klasörde olduğu hem personel hem sorumlu tarafından izlenir.
**Reddedilen:** —
**Şema:**

```
Kullanımlar (YOP + manuel) → Ayni Yardım Teslim / Ayni Bağış Alındı kullanıldı
 → Klasör İşlemleri (üst menü) > Klasördekiler listesi (K-69)
 Sütunlar: belge no · belge türü · kullanım tarihi · kullanan · kaynak · klasör durumu · klasör (K-64)
 Alt birim personeli        : yalnız kendi kullandıkları (kullanıldı + klasörde bilgisi)
 Belge Sorumlusu (şubede Şube BY, GM'de GM BY) + Admin : kontrol için görür
   → tek tek ya da "Tümünü seç" → "Klasörde doğrulandı"
 Üst amirler · Denetmen     : görür
 Durum: Klasörde → Klasörde doğrulandı
```

### K-35 · Zimmet iadeleri ve İade işlemleri

**02.12.2026 · Zimmet iadeleri ve İade işlemleri** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Gider Pusulası, Gider Makbuzu, Gider Makbuzu A4 ve Dernek Gelirleri Alındı Belgesi kullanıldıktan sonra "Zimmet iadeleri" listesinde görünür; liste Kullanımlar'dan bilgi alır. Her satırda seçim kutusu ve durum vardır; tek tek ya da "Tümünü seç" ile seçilir. Kullanılan belgenin durumu "Zimmet iadesi bekleniyor"dur. Temsilcilik bu belgeleri aylık olarak GM Belge Yöneticisine gönderir; arşiv Genel Merkezde tutulur. Yapı dışına giden iade (GM'ye ya da belgeyi veren başka yapıya) Temsilci / Şube birim müdürü (tanımlı değilse Şube Müdürü) onayıyla gönderilince durum "GM'ye gönderildi · Yolda" olur; alıcı GM değilse (ör. dış transferle alınmış belgenin başka şube veya temsilcilik yapısına iadesi) durum adı "İade gönderildi · Yolda" olur; "GM'ye gönderildi · Yolda" yalnız alıcı GM iken kullanılır. Yapı içi iadeyi yalnız zimmeti veren depo sorumlusu onaylar (GM ve şubede müdürlüğün Belge Yöneticisi — Bağışçı İlişkileri ve Yardım Hizmetleri gibi Belge Yöneticisi olmayan birimde zimmeti veren belge sahibi müdürlüğün Belge Yöneticisi, ör. Muhasebe ve Finans Belge Yöneticisi —, temsilcilikte Belge Sorumlusu); Müdür / Temsilci onayı yoktur, zimmet bu onayla düşer ve durum "İade teslimi tamamlandı" olur. "Yolda" durumu yoktur: gönderilen iade, onaylanana kadar "Zimmet iadesi bekleniyor" durumunda kalır. Aylık gönderim Genel Merkeze ulaşıp GM Belge Yöneticisi sayıp onaylayınca durum "İade teslimi tamamlandı" olur ve belgeler GM Belge Yöneticisinin zimmetine geçer. Şubede zimmet iadesi şubenin Genel Merkezden aldığı belgeler için yapılır; şube içi iade de yapılır; yalnız Şube Belge Yöneticisi onaylar. Zimmet iadeleri listesi, Belge Stoğu > Zimmetli ekranının "İade edilen zimmetler" sekmesindedir; Raporlar menüsündeki aynı adlı "İade edilen zimmetler" raporu ayrıdır. Durum: Tamamlandı.
İade ilkesi (proje sahibi): Her kimden zimmet verilirse verilsin, en son kullanıcı üzerindeki zimmeti bir üst kullanıcısına iade eder; bir üst kullanıcının da bir üstü varsa o da zimmetini iade eder; iade hem zimmetten hem stoktan düşürür. "Aldıklarımızı geri iade ederiz." Örnek: Temsilciliğe gelen belge/koçanlar temsilcilik Belge Sorumlusu onayıyla onun zimmetine geçer; Belge Sorumlusu alt birimlere verir; alt birimler kullandıklarını kendilerine zimmet edene iade eder. Muhasebe ve Finans Müdürlüğü belgelerini (Gider Makbuzu, Gider Makbuzu A4, Gider Pusulası, Dernek Gelirleri Alındı Belgesi) temsilcilik Belge Sorumluları her ay GM Belge Yöneticisine teslim eder; bu teslim zimmet ve transferle (zimmet iade transferi) yapılır. GM'de alt birimler kullandıkları bütün evrakı kendilerine zimmet veren Belge Yöneticisine zimmet iade transferiyle teslim eder. Şube GM'den, başka şubeden veya temsilcilikten belge talep edip aldıysa, ayarlara göre iadesi gerekiyorsa zincir böyle devam eder. Temsilcilik şubeden veya başka temsilcilikten aldığı belgeler, verenlere teslim edilmesi gereken belgeyse zimmet iadesiyle teslim edilir. Lojistik ve Dağıtım Müdürlüğü belgeleri GM'den alındıysa şube ve temsilcilikler kendileri arşivler; Mali işler belgeleri GM'den alındıysa ayarlarda ayarlandığı şekilde GM'ye iade edilir. Şube içindeki alt birimler bir üst sorumlularına (o da gerekiyorsa bir üstüne) iade eder.
İade edilenler: öncelikli olarak kullanılan ve iptal edilen belgeler. Ayarlar'da "İhtiyaç kalmayan boş belgeler iade edilebilir" seçeneği olur; seçenek aktifse boş (kullanılmamış) belgeler de iade edilebilir. Bu ayarın varsayılanı Kapalıdır; Admin açabilir.
İade birimi ve zamanı: dönem sonunda (ay sonu) o dönemde kullanılan yapraklar iade edilir (koçan bitmiş olsun olmasın); ayrıca koçan bittiğinde koçan (dipleriyle) iade edilir. Yaprak iadesi ve koçan iadesi aynı işlemde birlikte seçilebilir; yapraklar ve biten koçanlar tek işlemde iade edilir (K-65).
Lojistik belgeleri (Ayni Yardım Teslim, Ayni Bağış Alındı): şube/temsilcilik içinde alt birimden Belge Sorumlusuna / Şube Belge Yöneticisine iade edilir, arşiv orada biter; Klasöre takılanlar (K-34) doğrulaması ayrıca sürer.
Aylık iade dönemi: yapıdan GM'ye aylık iadede son gönderim günü sonraki ayın 5'idir (Ayarlar'dan değiştirilebilir); geçerse Görevlerim'de gecikmiş (kırmızı) görünür.
Yapı içi iade (alt birim → Belge Sorumlusu / Belge Yöneticisi): istediği zaman, en geç dönem sonunda.
İade teslim alımı: transferle aynıdır; alıcı sayar; eksik varsa kısmi kabul eder ve eksik bildirilir; eksikler aynı iadeye bağlı yeni iadeyle gelir; tutanak teslim alınınca çıkar.
Ayarlar > İade kuralları varsayılanları (Admin değiştirebilir): Mali belgeler GM'den alındıysa → GM Belge Yöneticisine kadar, aylık; Lojistik belgeleri GM'den alındıysa → yapı içinde biter; şube/temsilcilikten alınan belgeler → belgenin sorumlu müdürlüğüne göre (Mali belgeler veren yapıya iade edilir, o yapı kendi kuralına göre iletir; Lojistik belgeleri alan yapıda arşivlenir).
İade rolleri: zimmet sahibi yapar, yönetici onaylar. Alt birim → Belge Sorumlusu / Şube Belge Yöneticisine iade gönderir, onlar teslim alır. GM'ye aylık iadeyi Belge Sorumlusu / Şube Belge Yöneticisi hazırlar; Temsilci / Şube birim müdürü (tanımlı değilse Şube Müdürü) gönderimden önce onaylar. Bu onay yalnız yapı dışına (GM'ye ya da belgeyi veren başka yapıya) giden iadelerde aranır; yapı içi iadeleri (alt birim → Belge Sorumlusu / Şube Belge Yöneticisi) ve Lojistik arşiv iadelerini yalnız zimmeti veren depo sorumlusu onaylar (Müdür / Temsilci onayı aranmaz). Temsilci / Şube birim müdürü (tanımlı değilse Şube Müdürü) yapı dışına giden iadeyi reddederse iade hazırlayana (Belge Sorumlusu / Şube Belge Yöneticisi) düzeltme için geri döner; ret sebebi zorunludur; düzeltilip yeniden onaya gönderilir; dönem süresi işlemeye devam eder.
Zimmet iadesinde gönderen düğmenin adı "İade gönder"dir. Zimmet vermeyi ve yapı içi iadeyi yalnız Belge Yöneticisi (şubede Şube Belge Yöneticisi) ve Belge Sorumlusu yapar; İlgili müdürlük müdürü ve Şube birim müdürü depo sorumlusu değildir (onay ve izleme rolündedir), Görevlerim ekranlarında "İade al" kartı yoktur. Admin iade işlemlerinde "İşlem" yetkisine sahiptir: tam yetki gereği iade gönderebilir ve teslim alabilir; Rol yetkileri tablosunda Admin × İade işlemleri = İşlem.
İade bildirimleri (varsayılan, Admin değiştirebilir): İade gönderildi → alıcı (uygulama içi); Teslim alındı → gönderen (uygulama içi); Kısmi kabul → gönderen (uygulama içi + e-posta); Dönem yaklaşıyor (3 gün kala) → Belge Sorumlusu / Şube Belge Yöneticisi (uygulama içi); Dönem gecikti → Belge Sorumlusu / Şube Belge Yöneticisi + Temsilci / Şube birim müdürü (tanımlı değilse Şube Müdürü) + GM Belge Yöneticisi (uygulama içi + e-posta). "Dönem yaklaşıyor" bildirimi son gönderim gününden 3 gün önce gider (son gün 5 → ayın 2'si); gün sayısı Ayarlar'dan değiştirilebilir. Dış transferde bildirim alıcı yapının depo sorumlusuna gider; alt birim personeline dış transfer bildirimi gitmez; iç transferde bildirim alıcı birim sorumlusuna gider; iadede bildirim kaydın taraflarına (gönderen ve alıcı yapı) gider; GM Belge Yöneticisi iadenin alıcısı olduğu için "Dönem gecikti" bildirimini alır.
**Gerekçe:** Fiziksel teslim GM'de sayılmadan sorumluluk GM'ye geçmez; yolda kayıpta sorumluluk belirsiz kalmaz.
**Reddedilen:**

* Belge Sorumlusu onayıyla zimmetin hemen GM Belge Yöneticisine geçmesi.
* Gider Makbuzu A4'ün klasöre takılanlarda olması.

**Şema:**

```
İade ilkesi    : en son kullanıcı → bir üst kullanıcısına iade eder → o da bir üstüne (varsa)
                 iade zimmetten ve stoktan düşürür
İade edilenler : kullanılan + iptal edilen belgeler
                 boş belge: Ayarlar "İhtiyaç kalmayan boş belgeler iade edilebilir" (varsayılan Kapalı)
Zaman          : dönem sonu (ay sonu) yapraklar · koçan bitince koçan (dipleriyle) · yaprak ve koçan iadesi aynı işlemde birlikte seçilebilir (K-65)
Yapı içi       : alt birim → Belge Sorumlusu / Şube Belge Yöneticisi · istediği zaman, en geç dönem sonu · yalnız zimmeti veren depo sorumlusu onaylar (Müdür / Temsilci onayı yok)
Yapı dışı (GM'ye / veren yapıya):
  Belge Sorumlusu / Şube BY hazırlar → Temsilci / Şube birim müdürü (tanımlı değilse Şube Müdürü) onaylar → gönderilir
  ret → hazırlayana döner (ret sebebi zorunlu) → düzeltilir → yeniden onay · dönem süresi işler
Aylık iade     : son gönderim günü sonraki ayın 5'i (Ayarlar) · geçerse Görevlerim'de kırmızı
Lojistik belge : yapı içinde arşivlenir (Klasöre takılanlar doğrulaması K-34 sürer)
Varsayılanlar  : Mali (GM'den alındıysa) → GM Belge Yöneticisine, aylık
                 Lojistik (GM'den alındıysa) → yapı içinde biter
                 şube/temsilcilikten alınan → sorumlu müdürlüğe göre
Teslim alma    : alıcı sayar → eksiksiz: tutanak çıkar · eksik: kısmi kabul → eksikler aynı iadeye bağlı yeni iadeyle
Düğme          : İade gönder
Roller         : zimmet sahibi yapar, yönetici onaylar · Admin: İşlem (gönderir, teslim alır)
Zimmet verme ve yapı içi iade: yalnız Belge Yöneticisi / Şube BY / Belge Sorumlusu · İlgili müdürlük müdürü ve Şube birim müdürü: onay ve izleme (İade al kartı yok)
Bildirim       : İade gönderildi → alıcı · Teslim alındı → gönderen · Kısmi kabul → gönderen (+e-posta)
                 Dönem yaklaşıyor (3 gün kala) → Belge Sorumlusu / Şube BY
                 Dönem gecikti → Belge Sorumlusu / Şube BY + Temsilci / Şube birim müdürü (tanımlı değilse Şube Müdürü) + GM Belge Yöneticisi (+e-posta)
Zimmet iadeleri listesi: Kullanımlar'dan beslenir · satırda seçim kutusu + durum · tek tek ya da "Tümünü seç"
Durumlar       : Zimmet iadesi bekleniyor → GM'ye gönderildi · Yolda (yalnız yapı dışına giden iadede; alıcı GM değilse "İade gönderildi · Yolda") → İade teslimi tamamlandı
                 yapı içi iade: Zimmet iadesi bekleniyor → İade teslimi tamamlandı (Yolda yok)
Durum          : Tamamlandı
Arşiv          : Genel Merkezde · iade teslim edilince belgeler GM Belge Yöneticisinin zimmetine geçer
Sekme          : Belge Stoğu > Zimmetli > İade edilen zimmetler (Raporlar'daki aynı adlı rapor ayrıdır)
Şube içi iade  : yapılır · yalnız Şube BY onaylar
```

### K-36 · Transfer kuralı

**02.12.2026 · Transfer kuralı** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Transfer, aşağıdaki istisnalar dışında onaylanmış bir talebe bağlı yapılır; önce talep gelmesi gerekir. GM/Şube dış transferi ve Temsilcilik dış transferi onaylanmış talebe bağlıdır (Temsilcilik dış transferi akışı talep adımını içerir; §10 Akış 10, K-14); depodan kendi alt birimine zimmet (iç transfer) talepsiz yapılabilir, alt birim isterse talep açar; zimmet iade transferi talepsizdir. GM talep oluşturmadan da iç veya dış transfer yapabilme hakkına sahiptir. GM kendi stoklarındaki belge ve koçanları kendi iç birimlerine, temsilciliklere ve talep olursa şubelere transfer eder. "Şubelerde başka şubelere veya temsilciliklere, temsilciliklerde başka temsilciliklere veya şubelere ihtiyaç olursa dış transfer yapabilirler." (proje sahibi); bu dış transfer onaylanmış talebe bağlıdır.
Transferi gönderen düğmenin adı "Transfer et"tir (bütün transfer türlerinde); zimmet iadesinde "İade gönder". Transfer edilecek birim seçilir: İç birim, Temsilcilik veya Şube. Belge türü ve transfer edilen koçan aralığı girilir: ilk koçan ve son koçan için seri no ve sıra no; koçan grubundaki belgelerde "Toplam koçan sayısı", paket grubundakilerde "Paket sayısı" girilir. Listele butonuna basılınca koçan listesi kontrol paneli açılır; satırlar tek tek ya da "Tümünü onayla" ile onaylanır; tüm satırlar onaylanınca liste onaylı sayılır ve Transfer et açılır; "Listeyi güncelle" liste onayını kaldırır ve yeniden onay gerekir. Yalnızca gönderen birimin deposunda "Stokta" durumundaki koçanlar transfer edilebilir; aralıkta Aktif, Pasif, İptal veya Zayi bir koçan varsa liste onaylanamaz.
Transferde üst sınır onaylanan miktardır: onaylanan miktardan fazlası transfer edilemez (onaylanan miktar sınırdır (onayda artırılan dahil; K-78); talep edilen miktar yalnız bilgi olarak görünür). Onaylanan miktardan az transfer edilirse talep "Kısmen transfer edildi" durumunda açık kalır; kalan miktar aynı talebe bağlı yeni transferle gönderilir ya da yetkili kalanı sebep yazarak kapatır.
GM'nin talepsiz transferinde miktar üst sınırı yoktur; yalnız "Stokta" koçan kuralı geçerlidir; "Transfer sebebi" alanı zorunludur ve kayıtta "Talepsiz (GM)" etiketi görünür. GM'nin talepsiz transferini GM Belge Yöneticisi ve İlgili müdürlük müdürü yapar; Admin de tam yetkiyle yapabilir. GM alt birim personeli ve Denetmen yapamaz.
Şube ve temsilcilik dış transferini depo sorumlusu hazırlar, yönetici de yapabilir: şubede Şube Belge Yöneticisi, Şube birim müdürü veya Şube Müdürü; temsilcilikte Belge Sorumlusu veya Temsilci. Bu rollerin Görevlerim ekranına "Transfer hazırla" kartı eklenir.
Alıcı birimin depo sorumlusu dış transferi sayar ve teslim alır (1. onay), Müdür / Şube birim müdürü / Temsilci 2. onayı verir (K-14); iç transferi birim sorumlusu teslim alır; teslim alma tamamlanana kadar koçanlar gönderen birimin sorumluluğunda kalır. Belge Koçan Zimmet Transfer Tutanağı teslim alma tamamlanınca (dış transferde teslim alma tamamlanınca) çıkar (dış transferde 2. onayda; Transfer et'e basılınca DEĞİL) ve sorumluluk o an geçer. Teslim alan sayım yapar; eksik yoksa talep tamamlanır ve stok sorumluluğu alıcıya geçer; eksik varsa bildirilir ve talep kısmi kabul edilir (temsilcilikte 9a); eksik tamamlanınca aynı talebe bağlı yeni transferle sevk edilir (9b); talep eksikliği bildiren kişinin onayıyla kapanır (9c). Transfer edilen koçanlar alıcı birimin stoğuna "Stokta" olarak girer; birim sorumlusuna zimmetlenip kullanıma sunulunca "Aktif" olur.
**Gerekçe:** Koçanın yeri ve sorumlusu her an tek ve doğru olsun.
**Reddedilen:**

* Tutanağın Transfer et'te düzenlenmesi.
* Tutanağın Transfer et'te taslak, teslimde kesin olması.

**Şema:**

```
Onaylanmış talep (önce talep) → Transfer
  talepsiz: iç transfer (depodan kendi alt birimine) · zimmet iade transferi · GM (iç veya dış)
GM stoğu → iç birim · temsilcilik · şube (talep olursa)
Şube/Temsilcilik: ihtiyaç olursa başka şube/temsilcilik (dış transfer, onaylı talebe bağlı)
Hazırlayan (şube/temsilcilik dış transfer): Şube BY · Şube birim müdürü · Şube Müdürü / Belge Sorumlusu · Temsilci
  Görevlerim'de "Transfer hazırla" kartı
Birim seç: İç birim | Temsilcilik | Şube
Belge türü + koçan aralığı: ilk/son koçan (seri no, sıra no)
  koçan grubu → Toplam koçan sayısı · paket grubu → Paket sayısı
[Listele] → koçan listesi kontrol paneli → satırlar tek tek ya da Tümünü onayla
  tüm satırlar onaylanınca liste onaylı sayılır → [Transfer et] açılır
[Listeyi güncelle] → liste onayı kalkar → yeniden onay
Yalnız gönderen deposunda "Stokta" olanlar
  aralıkta Aktif/Pasif/İptal/Zayi varsa liste onaylanamaz
Üst sınır: onaylanan miktar (talep edilen miktar yalnız bilgi)
  onaylanandan az → talep "Kısmen transfer edildi" · açık
     → kalan: aynı talebe bağlı yeni transfer ya da yetkili sebep yazarak kapatır
Talepsiz GM transferi: sınır yok · yalnız "Stokta" · "Transfer sebebi" zorunlu · "Talepsiz (GM)" etiketi
  yapanlar: GM Belge Yöneticisi · İlgili müdürlük müdürü · Admin (GM alt birim personeli ve Denetmen yapamaz)
Gönderildi → sorumluluk gönderen birimde
Alıcı teslim alır (dış transferde 1. onay, ardından Müdür / Şube birim müdürü / Temsilci 2. onay) → Belge Koçan Zimmet Transfer Tutanağı çıkar → sorumluluk alıcıya geçer
Sayım: eksiksiz → talep tamamlanır, stok sorumluluğu alıcıda
        eksik → bildirilir → kısmi kabul (9a)
               → aynı talebe bağlı yeni transferle sevk (9b)
               → talep kapanır (9c, bildirenin onayıyla)
Alıcı stoğunda "Stokta" → birim sorumlusuna zimmetlenip kullanıma sunulunca "Aktif"
```

### K-37 · Barkod okuma kapsam dışı

**02.12.2026 · Barkod okuma kapsam dışı** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Barkod okuma bu modülün kapsamından çıkarıldı; matbaada basılan belgelerde barkod yok; belge ve koçan numaraları elle girilir.
**Gerekçe:** Matbaada basılan belgelerde barkod yoktur.
**Reddedilen:**

* Stok girişi, transfer, kullanım, arama, klasör ve iade ekranlarında okutma.

**Şema:**

```
Barkod okuma: KAPSAM DIŞI
Matbaada basılan belgelerde barkod yok
Belge ve koçan numaraları: elle giriş
Okutma YOK: stok girişi · transfer · kullanım · arama · klasör · iade
```

### K-38 · Rol adı tekleştirme

**02.12.2026 · Rol adı tekleştirme** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Rolün tek adı "İlgili müdürlük müdürü"dür. Tasarım dokümanında, onay akışlarında (§10), bildirimlerde ve K kararlarında geçen "GM müdürü", "GM müdürlük müdürü", "Müdür" (bu rolü kastettiği yerlerde) "İlgili müdürlük müdürü" yapılır. Şube Müdürü ayrı roldur, DEĞİŞMEZ.
**Gerekçe:** Aynı rol her yerde tek adla anılır.
**Reddedilen:** —
**Şema:**

```
GM müdürü · GM müdürlük müdürü · Müdür (bu rolü kastediyorsa)
   → İlgili müdürlük müdürü   (tek ad)
Şube Müdürü → ayrı rol, DEĞİŞMEZ
```

### K-39 · Şube birim müdürü (12. rol)

**02.12.2026 · Şube birim müdürü (12. rol)** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** "Şubenin ilgili müdürü" ile "Şube Müdürü" farklıdır; şubede müdürlük müdürleri de vardır (proje sahibi). Modüle 12. rol eklenir (Şube): "Şube birim müdürü" — şubedeki müdürlük müdürü (belgenin sorumlu müdürlüğüne göre şubedeki müdür). "Şubenin ilgili müdürü" ifadesi bu rolü kastettiği yerlerde "Şube birim müdürü" yazılır; Şube Müdürü ayrı roldür. Yetkileri: Rol yetkileri tablosunda GM "İlgili müdürlük müdürü" sütununun aynısıdır (Stok girişi, Belge Stoğu > Zimmetli ve Zimmetsiz, Gelen talepler, transferler, raporlar vb.); kapsamı kendi şubesidir; Admin sonradan değiştirebilir. Rol yetkileri tablosuna "Şube birim müdürü" sütunu eklenir (tasarım dokümanı §3; rol sayısı 12). Şube birim müdürü depo sorumlusu değildir: zimmet vermez, iade almaz; onay ve izleme rolündedir, Görevlerim ekranında "İade al" kartı yoktur. Talep onay zincirindeki yeri K-10'da, kullanım/iptal/zayi 2. onayındaki yeri K-16'dadır. Şubede GM kuralları geçerlidir: GM'deki Belge Yöneticisi karşılığı Şube Belge Yöneticisi (ilgili birimin), Müdür karşılığı Şube birim müdürüdür; tanımlı değilse Şube Müdürü (K-49).
**Gerekçe:** Şubede Şube Müdüründen ayrı müdürlük müdürleri de vardır.
**Reddedilen:** —
**Şema:**

```
Şube: Şube Belge Yöneticisi · Şube birim müdürü (12. rol) · Şube Müdürü · Alt birim personeli
Şube birim müdürü = şubedeki müdürlük müdürü (belgenin sorumlu müdürlüğüne göre) · Şube Müdürü'nden ayrı rol
Yetkiler: Rol yetkileri tablosunda GM "İlgili müdürlük müdürü" sütununun aynısı · kapsam: kendi şubesi · Admin sonradan değiştirebilir
Onay ve izleme rolü: zimmet vermez · iade almaz · "İade al" kartı yok
```

### K-40 · Zimmeti veren yetkili yapar

**02.12.2026 · Zimmeti veren yetkili yapar** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Zimmeti, belgeyi veren yetkili yapar: yapılar arası transferde gönderen yapının yetkilisi, yapı içinde depo sorumlusu (GM Belge Yöneticisi, Şube Belge Yöneticisi, Belge Sorumlusu); zimmet vermeyi ve yapı içi iadeyi yalnız bu roller yapar. İlgili müdürlük müdürü ve Şube birim müdürü depo sorumlusu değildir; onay ve izleme rolündedir.
**Gerekçe:** —
**Reddedilen:** —
**Şema:**

```
Zimmeti belgeyi veren yetkili yapar
 yapılar arası transfer → gönderen yapının yetkilisi
 yapı içinde           → depo sorumlusu: GM Belge Yöneticisi · Şube Belge Yöneticisi · Belge Sorumlusu
 İlgili müdürlük müdürü · Şube birim müdürü → depo sorumlusu değil (onay ve izleme)
```

---

---

### K-41 · Rol ataması YOP'a da gönderilir

**03.12.2026 · Rol ataması YOP'a da gönderilir** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Modülde bir kişiye yapılan rol ataması YOP'a da gönderilir (yalnız rol tanımı değil). YOP'un yazma kabul etmesi YOP bağlantı katmanı üzerinden yapılır (K-43); K-27 buna göre genişler.
**Gerekçe:** —
**Reddedilen:** Hayır, yalnız rol tanımı gider
**Şema:**

```
Modül → YOP : rol tanımı + kişiye yapılan rol ataması
YOP → Modül : YOP'ta eklenen rol burada görünür
Yazma       : YOP bağlantı katmanı üzerinden (K-43)
```

---

### K-42 · Birim türü listesi AIDEXA Ortak Tanımlar'dan alınır

**13.12.2026 · Birim türü kaynağı** *(Sunucu düzeni sohbeti; kaynak soru (çelişki): "Birim türlerinin asıl kaynağı neresi olsun?" → "AIDEXA Ortak Tanımlar asıl kaynak; YOP ve Belge Koçan buradan okur"; A-20, A-25)*
**Karar:** Birim türü listesi (Kurul, Genel Merkez, Genel Müdürlük, Koordinatörlük, Direktörlük, Müdürlük, Merkez, Birim, Temsilcilik, Şube) AIDEXA Core'da YÖNETİM › Ortak Tanımlar › Birim türleri ekranında tutulur ve yönetilir (A-25). Belge Koçan Yönetimi ve YOP bu listeyi AIDEXA'dan okur; kendi birim türü listesini tutmaz ve kopyalamaz. Birimler ve üst birim bağları da AIDEXA Personel ve Organizasyon'dan okunur (A-20 kuralı: birden çok modülün kullandığı tanım tek yerde).
**Gerekçe:** Ortak tanım tek kaynakta tutulur; modüller arasında tutarsızlık olmaz.
**Reddedilen:**

* Birim tipi değer listesinin YOP'tan alınması.

**Şema:**

```
AIDEXA YÖNETİM › Ortak Tanımlar › Birim türleri (asıl kaynak)
        │ okur                │ okur
  Belge Koçan Yönetimi        YOP
```

---

### K-43 · Tek YOP bağlantı katmanı

**03.12.2026 · Tek YOP bağlantı katmanı** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Modülde tek bir YOP bağlantı katmanı olur. Okuma (kişi, birim, rol, kullanım kaydı) ve yazma (rol tanımı ve rol ataması) bu katmandan geçer. Sunumda örnek veriyle çalışır; gerçek yöntem (API, veritabanı görünümü ya da olay) BT devralırken bu katmana takılır. Eşitleme sıklığı Celery ile çalışır ve Ayarlar'dan değiştirilir.
**Gerekçe:** —
**Reddedilen:** YOP API; veritabanı görünümü; YOP BT'den öğrenilip sonra karar
**Şema:**

```
YOP bağlantı katmanı (tek)
 Okuma : kişi · birim · rol · kullanım kaydı
 Yazma : rol tanımı · rol ataması
 Sunumda örnek veri · BT devralırken gerçek yöntem (API / veritabanı görünümü / olay) takılır
 Eşitleme sıklığı: Celery · Ayarlar'dan değişir
```

---

### K-44 · YOP kimlik sütunları text kalır

**03.12.2026 · YOP kimlik sütunları text kalır** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** YOP kimlik sütunları (`yop_id` vb.) text türünde kalır.
**Gerekçe:** —
**Reddedilen:** YOP'tan öğrenilip sonra karar
**Şema:**

```
YOP kimlik sütunları (yop_id vb.): text
```

---

### K-45 · Belge numarası iki biçimde kabul edilir

**03.12.2026 · Belge numarası iki biçimde kabul edilir** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Bağlantı katmanı belge numarasını iki biçimde de kabul eder: seri ve sıra no ayrı gelirse doğrudan alınır, tek alan gelirse katman seri ve sıra no'ya ayırır.
**Gerekçe:** —
**Reddedilen:** Yalnız tek alan; yalnız ayrı alanlar
**Şema:**

```
Belge numarası: seri + sıra no ayrı → doğrudan alınır
                tek alan         → katman seri ve sıra no'ya ayırır
```

---

### K-46 · YOP kullanım kaydında zorunlu alanlar ve karşılaştırma

**03.12.2026 · YOP kullanım kaydında zorunlu alanlar ve karşılaştırma** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** YOP kullanım kaydından belge numarası ve kullanan gelmesi yeter; zimmetli, birim ve alt birim modüldeki zimmet kaydından türetilir. YOP bu alanları da gönderirse karşılaştırılır, fark çelişki olarak düşer.
**Gerekçe:** —
**Reddedilen:** Dört alanın da YOP'tan gelmesi
**Şema:**

```
YOP kullanım kaydı: belge numarası + kullanan yeter
Zimmetli · birim · alt birim → modüldeki zimmet kaydından türetilir
YOP bunları da gönderirse karşılaştırılır → fark çelişki olarak düşer
```

---

### K-47 · Belge–birim kullanımı

**03.12.2026 · Belge–birim kullanımı** *(Belge Koçan Yönetimi sohbeti; soru: hangi birimler hangi belgeleri kullanıyor)*
**Karar:** Talimat: "Hangi birimler hangi belgeleri kullanıyorlar — Tanımlarda veya ayarlarda varsa güncelleyelim, yoksa ekleyelim." Kullanım: Lojistik ve Dağıtım birimi Ayni Bağış Alındı Belgesi, Ayni Yardım Teslim Belgesi ve Gider Pusulasını; Yardım Hizmetleri birimi Gider Makbuzu ve Gider Makbuzu A4'ü; Bağışçı İlişkileri birimi Dernek Gelirleri Alındı Belgesi'ni; Muhasebe ve Finans birimi Gider Makbuzu, Gider Pusulası ve Gider Makbuzu A4'ü kullanır. Belge sahibi (sorumlu müdürlük) ile kullanan birim ayrı kavramlardır; her belgenin sahibi ve kullanan birimleri K-02 tablosundadır. Tanımlar > Belge türleri'ne "Kullanan birimler" alanı eklenir (yoksa); tuvalde bu tablo gösterilir.
**Gerekçe:** Her belgenin sahibi ve kullanıcısı tanımlarda açık tutulur.
**Reddedilen:** —
**Şema:**

```
Kullanan birim            → Belgeler
Lojistik ve Dağıtım       : Ayni Bağış Alındı · Ayni Yardım Teslim · Gider Pusulası
Yardım Hizmetleri        : Gider Makbuzu · Gider Makbuzu A4
Bağışçı İlişkileri       : Dernek Gelirleri Alındı Belgesi
Muhasebe ve Finans        : Gider Makbuzu · Gider Pusulası · Gider Makbuzu A4
Tanımlar > Belge türleri: "Kullanan birimler" alanı (belge sahibi ayrı: K-02)
```

---

### K-48 · Müdürlük başına Belge Yöneticisi

**03.12.2026 · Müdürlük başına Belge Yöneticisi** *(Belge Koçan Yönetimi sohbeti; çelişki sorusu 4)*
**Karar:** Belge sahibi her müdürlüğün kendi Belge Yöneticisi vardır ve yalnız kendi müdürlüğünün belgelerini yönetir ve onaylar. Genel Merkezde: Muhasebe ve Finans Müdürlüğünün Belge Yöneticisi Gider Makbuzu, Gider Makbuzu A4, Gider Pusulası ve Dernek Gelirleri Alındı Belgesi'ni; Lojistik ve Dağıtım Müdürlüğünün Belge Yöneticisi Ayni Bağış Alındı Belgesi ve Ayni Yardım Teslim Belgesi'ni yönetir ve onaylar. Talimat: "Bağışçı İlişkileri Müdürlüğünde belge yöneticisi olmayabilir. alt birimler talep edip müdürleri onaylayınca koçanlar ilgili personellerde kalacak zaten. stoklu olarak beklemez. Bu müdürlüğe ait belgeler yani zimmetsiz olanlar Muhasebe ve finans yöneticisinde kalıyor." Buna göre Bağışçı İlişkileri müdürlüğünde Belge Yöneticisi ve depo yoktur; onaylanan talep Muhasebe ve Finans Belge Yöneticisinden doğrudan personele iç transfer (zimmet) olur; zimmetsiz stok belge sahibi müdürlüğün, yani Muhasebe ve Finans'ın Belge Yöneticisinde kalır. Tek bir GM Belge Yöneticisi varsayımı yoktur.
**Gerekçe:** Her müdürlük kendi belgesinin stokundan ve onayından sorumludur.
**Reddedilen:** —
**Şema:**

```
Belge sahibi müdürlük = kendi Belge Yöneticisi (yalnız kendi müdürlüğünün belgelerini yönetir ve onaylar)
Muhasebe ve Finans BY : Gider Makbuzu · Gider Makbuzu A4 · Gider Pusulası · Dernek Gelirleri Alındı
Lojistik ve Dağıtım BY : Ayni Bağış Alındı · Ayni Yardım Teslim
Bağışçı İlişkileri : BY YOK · depo YOK · talep onaylanınca Muhasebe BY'den personele iç transfer (zimmet)
Zimmetsiz stok : belge sahibi müdürlüğün BY'sinde (Muhasebe ve Finans BY)
```

---

### K-49 · Varsayılan onay akışları (işlem × yapı)

**03.12.2026 · Varsayılan onay akışları (işlem × yapı)** *(Belge Koçan Yönetimi sohbeti; dikte ve çelişki kararları)*
**Karar:** Varsayılan onay akışları Tanımlar > Onay akışları'nda aşağıdaki gibi tanımlıdır (Admin düzenler, K-28). Genel kural: kullanan birimin onayı → belge sahibi müdürlüğün Belge Yöneticisi → sahibi müdürlüğün Müdürü; istisnalar tablodadır. Şubede GM kuralları geçerlidir: GM'deki "Yönetici" = Şube Belge Yöneticisi (ilgili birimin), "Müdür" = Şube birim müdürü; Şube birim müdürü tanımlı değilse Şube Müdürü; Şube Müdürü, Şube birim müdürü tanımlıyken izler.

| İşlem | GM Muhasebe ve Finans | GM Lojistik ve Dağıtım | GM Bağışçı İlişkileri / Yardım Hizmetleri | Temsilcilik | Şube |
| -- | -- | -- | -- | -- | -- |
| Talep (alt birim açar) | BY → Müdür | BY → Müdür | Birim Müdürü → Muhasebe BY → Muhasebe Müdürü, sonra iç transferle personele zimmet | Belge Sorumlusu → Temsilci | Şube BY → Şube birim müdürü (tanımsızsa Şube Müdürü) |
| Talep (BY / Belge Sorumlusu açar) | Müdür | Müdür | — | Temsilci → GM sahip müdürlük BY → Müdür | Şube birim müdürü (tanımsızsa Şube Müdürü) → GM sahip müdürlük BY → Müdür |
| Talep başka şubeden / temsilcilikten (K-83) | — | — | — | Temsilci → veren birimin depo sorumlusu (Şube BY / Belge Sorumlusu) → veren birimin yöneticisi | Şube birim müdürü (tanımsızsa Şube Müdürü) → veren birimin depo sorumlusu (Şube BY / Belge Sorumlusu) → veren birimin yöneticisi |
| Stok girişi | BY → Müdür | BY → Müdür | — | — | Şube BY → Şube birim müdürü |
| Dış transfer giderse | BY → Müdür | BY → Müdür | — | Belge Sorumlusu → Temsilci (K-82) | GM gibi |
| Dış transfer gelirse (teslim alma; dış iade transferi dahil) | BY sayar ve teslim alır (1. onay) → Müdür (2. onay); tutanak ve stok 2. onayda | aynı | — | Belge Sorumlusu sayar ve teslim alır (1. onay) → Temsilci (2. onay) | Şube BY sayar ve teslim alır (1. onay) → Şube birim müdürü (2. onay; tanımsızsa Şube Müdürü) |
| Dış iade gönderme | İşlemi BY yapar, son onay Müdür | İşlemi BY yapar, son onay Müdür | — | Belge Sorumlusu açar → Temsilci → alan birimin BY'si → onun Müdürü | GM gibi |
| İade GM'ye giderken (yapı → GM) | — | — | — | Temsilci → GM sahip müdürlük BY → GM Müdürü | Şube birim müdürü → GM sahip müdürlük BY → GM Müdürü |
| İç transfer giderse (zimmet verme) | yalnız BY yapar, onay yok | yalnız BY yapar, onay yok | Muhasebe BY doğrudan personele (talep onayından sonra) | yalnız Belge Sorumlusu | yalnız Şube BY |
| Yapı içi zimmet iadesi | yalnız BY onaylar | yalnız BY onaylar | yalnız Muhasebe BY | yalnız Belge Sorumlusu | yalnız Şube BY |
| İptal / zayi | BY → Müdür | BY → Müdür; belge Muhasebe'ninse ardından Muhasebe BY → Muhasebe Müdürü | Birim Müdürü → Muhasebe BY → Muhasebe Müdürü | Belge Sorumlusu → Temsilci | GM gibi |
| Diğer birimlerin süreci Lojistik belgesine dokunursa | — | Sondan: Lojistik BY → Lojistik Müdürü | — | — | — |

Dış transfer gelirse (teslim alma) için tablo K-14'ü, yapı içi zimmet iadesi K-35'i, iptal ve zayi K-16, K-51, K-52 ve K-53'ü uygular.
**Gerekçe:** Onay zinciri belge sahibi müdürlüğün Belge Yöneticisinde ve Müdüründe toplanır.
**Reddedilen:** —
**Şema:**

```
Genel kural: kullanan birimin onayı → belge sahibi müdürlük BY → sahibi müdürlük Müdürü
Şube = GM kuralları (Yönetici = Şube BY · Müdür = Şube birim müdürü, tanımsızsa Şube Müdürü)
Talep         : GM Muhasebe/Lojistik BY→Müdür · Bağışçı/Yardım Birim Müdürü→Muh. BY→Muh. Müdürü + iç transferle zimmet · Temsilcilik BS→Temsilci · Şube ŞBY→Şube birim müdürü
Talep (BY/BS açar): GM Müdür · Temsilci→GM sahip BY→Müdür · Şube birim müdürü→GM sahip BY→Müdür
Stok girişi    : BY→Müdür (GM) · Şube BY→Şube birim müdürü
Dış transfer gelirse: BY/BS sayar ve teslim alır (1. onay) → Müdür / Şube birim müdürü / Temsilci (2. onay) · tutanak ve stok 2. onayda
Dış iade gönderme : GM işlemi BY yapar, son onay Müdür · Temsilcilik BS açar→Temsilci→alan BY→Müdür
Yapı→GM iade   : Temsilci/Şube birim müdürü→GM sahip BY→GM Müdürü
İç transfer giderse (zimmet verme): yalnız BY/BS/Şube BY · onay yok
Yapı içi zimmet iadesi: yalnız BY/BS/Şube BY onaylar
İptal / zayi   : BY→Müdür · belge Muhasebe'ninse + Muh. BY→Muh. Müdürü · Birim Müdürü→Muh. BY→Muh. Müdürü · Temsilcilik BS→Temsilci
```

---

### K-50 · GM yapısı ve Lojistik alt birimleri

**03.12.2026 · GM yapısı ve Lojistik alt birimleri** *(Belge Koçan Yönetimi sohbeti; çelişki sorusu 6)*
**Karar:** Genel Merkez Lojistik ve Dağıtım Müdürlüğünün alt birimleri: Ayni Yardım Kayıt, Sabit Mağaza, Esenler Mağaza ve Geçici Mağaza (Geçici Mağaza için kişi atanmadı). Şube ve temsilciliklerde örnek yapı listesi aynen kalır (K-56). Genel Merkez müdürlükleri: Muhasebe ve Finans (Müdür, Belge Yöneticisi, alt birim personeli); Lojistik ve Dağıtım (Müdür, Belge Yöneticisi, alt birimler); Bağışçı İlişkileri (Müdür; uzman ve uzman yardımcıları talep açabilir ve alt birim personelidir; Belge Yöneticisi ve depo yok); Yardım Hizmetleri (Bağışçı İlişkileri gibi, K-51). Kişi–rol atamaları tuvalin örnek verisidir; gerçek sistemde YOP'tan gelir.
**Gerekçe:** —
**Reddedilen:** —
**Şema:**

```
GM Lojistik ve Dağıtım alt birimleri: Ayni Yardım Kayıt · Sabit Mağaza · Esenler Mağaza · Geçici Mağaza (kişi atanmadı)
Şube ve temsilcilik: örnek yapı listesi aynen (K-56)
GM müdürlükleri: Muhasebe ve Finans (Müdür, BY, alt birim) · Lojistik ve Dağıtım (Müdür, BY, alt birimler)
                Bağışçı İlişkileri (Müdür, uzman ve uzman yardımcıları; BY/depo YOK) · Yardım Hizmetleri (K-51)
Kişi–rol: tuval örnek verisi · gerçek sistemde YOP'tan
```

---

### K-51 · Yardım Hizmetleri Müdürlüğü Bağışçı İlişkileri gibi işler

**03.12.2026 · Yardım Hizmetleri Müdürlüğü Bağışçı İlişkileri gibi işler** *(Belge Koçan Yönetimi sohbeti; eksik soru 1)*
**Karar:** GM Yardım Hizmetleri Müdürlüğü Bağışçı İlişkileri gibi işler: Belge Yöneticisi ve depo yoktur; talep Yardım Hizmetleri Müdürü → Muhasebe Yöneticisi (Belge Yöneticisi) → Muhasebe Müdürü akışıyla onaylanır, sonra iç transferle personele zimmet verilir; iptal ve zayi aynı zincirle onaylanır; yapı içi iade yalnız Muhasebe Belge Yöneticisinin onayıyla yapılır. Kişi adları sonra verilecek.
**Gerekçe:** Yardım Hizmetleri, kullandığı belgelerin sahibi Muhasebe ve Finans'a bağlıdır (K-47, K-48).
**Reddedilen:** —
**Şema:**

```
Yardım Hizmetleri Müdürlüğü (BY ve depo YOK)
 Talep        : Yardım Hizmetleri Müdürü → Muhasebe Yöneticisi (BY) → Muhasebe Müdürü → iç transferle personele zimmet
 İptal / zayi : aynı zincir
 Yapı içi iade: yalnız Muhasebe BY onaylar
 Kişi adları sonra verilecek
```

---

### K-52 · Muhasebe ve Finans iptal/zayi ve dış iade onayı

**03.12.2026 · Muhasebe ve Finans iptal/zayi ve dış iade onayı** *(Belge Koçan Yönetimi sohbeti; eksik soru 2)*
**Karar:** Muhasebe ve Finans kendi belgelerinde Lojistik ve Dağıtım ile aynı kurala uyar: iptal ve zayi Muhasebe Yöneticisi (Belge Yöneticisi) → Muhasebe Müdürü akışıyla onaylanır; dış iade gönderme işlemini Belge Yöneticisi yapar, son onay Müdürdedir. Lojistik ve Dağıtım Müdürlüğünde iptal ve zayi Belge Yöneticisi → Müdür onayıyla yapılır; belge Muhasebe ve Finans'a aitse bu onaylardan sonra Muhasebe Belge Yöneticisi → Muhasebe Müdürü de onaylar.
**Gerekçe:** Belge sahibi müdürlük kendi belgesinin iptal, zayi ve iadesinde son söz sahibidir.
**Reddedilen:** —
**Şema:**

```
Muhasebe ve Finans (kendi belgeleri): iptal/zayi BY → Müdür · dış iade gönderme: işlemi BY yapar, son onay Müdür
Lojistik ve Dağıtım: iptal/zayi BY → Müdür · belge Muhasebe'ninse + Muhasebe BY → Muhasebe Müdürü
```

---

### K-53 · Temsilcilikte kullanım, iptal ve zayi onayı

**03.12.2026 · Temsilcilikte kullanım, iptal ve zayi onayı** *(Belge Koçan Yönetimi sohbeti; eksik soru 3)*
**Karar:** Temsilcilikte kullanım, iptal ve zayi kaydı onayı mevcut kuralla kalır: Belge Sorumlusu → Temsilci (K-16).
**Gerekçe:** —
**Reddedilen:** —
**Şema:**

```
Temsilcilik kullanım / iptal / zayi: Belge Sorumlusu → Temsilci (K-16 ile aynı)
```

---

### K-54 · İptal edilen belgeler dış iade onay listesinde

**03.12.2026 · İptal edilen belgeler dış iade onay listesinde** *(Belge Koçan Yönetimi sohbeti; eksik soru 3'e ek)*
**Karar:** Talimat: "iptal edilen belgelerde zaten eğer GM'ye iade ediliyorsa dış transfer onay sırasında gönderilen belgeler listesinde olacak". Temsilcilik veya şubede iptal edilen belgeler GM'ye iade edilirken dış iade transferinin onay ekranındaki "gönderilen belgeler" listesinde iptal durumuyla (görünür biçimde) yer alır; GM sahip müdürlük Belge Yöneticisi ve Müdürü iptalleri bu onay sırasında görür. İptal için ayrıca GM onayı aranmaz.
**Gerekçe:** İptaller ayrı bir süreç yerine aynı iade onayında görülür.
**Reddedilen:** —
**Şema:**

```
Yapı (temsilcilik/şube) → GM dış iade transferi
 "gönderilen belgeler" listesi: iptal edilenler iptal durumuyla yer alır
 GM sahip müdürlük BY ve Müdürü iptalleri bu onayda görür · iptal için ayrı GM onayı YOK
```

---

### K-55 · Talep oluşturma yetkisi ve Taleplerim / Talepler menü adı

**03.12.2026 · Talep oluşturma yetkisi ve Taleplerim / Talepler menü adı** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Rol yetkileri tablosundaki "Yeni talep" satırı "Talep oluşturma yetkisi" olur. Menü adı bu yetkiye bağlıdır: yetkisi olan rolde "Taleplerim" (talep açar, kendi taleplerini izler), yetkisi olmayan rolde "Talepler" (kapsamındaki tüm talepleri ve aşamalarını izler). Talimat: "Belge yöneticisi rolünün birebir aynısı birim müdürlerinde olmasın. Talep oluşturma yetkisini ayrıca verelim. Bunu alan bir şube müdürü veya temsilci olursa o zaman taleplerim olarak görsün." Varsayılan: talep oluşturabilir (Taleplerim) — GM Belge Yöneticisi, Şube Belge Yöneticisi, Belge Sorumlusu ve GM, Şube, Temsilcilik alt birim personeli; talep oluşturamaz (Talepler) — İlgili müdürlük müdürü, Şube birim müdürü, Şube Müdürü, Temsilci, Denetmen, Admin (Admin'in diğer tüm yetkileri korunur; tam yetki bu satırda istisnadır). Admin bir role talep oluşturma yetkisi verirse o rolde menü kendiliğinden "Taleplerim" olur (Rol yetkileri düzenleme ekranında gösterilir). Birim müdürlerinin yetkileri Belge Yöneticisinin kopyası değildir. "Talepler" (izleme: tüm talepler ve aşama) ile "Gelen talepler" (işlem: yalnız benim onayımı bekleyenler) ikisi de kalır.
**Gerekçe:** Talep açmayan müdür ve temsilci talepleri izler; açabilen rol kendi taleplerini yönetir.
**Reddedilen:** —
**Şema:**

```
Rol yetkileri: "Yeni talep" → "Talep oluşturma yetkisi"
 Yetkisi var  → menü "Taleplerim" : GM BY · Şube BY · Belge Sorumlusu · 3 alt birim personeli
 Yetkisi yok  → menü "Talepler"   : İlgili müdürlük müdürü · Şube birim müdürü · Şube Müdürü · Temsilci · Denetmen · Admin
 Admin yetki verirse menü kendiliğinden "Taleplerim" · Talepler (izleme) ve Gelen talepler (işlem) ayrı kalır
```

---

### K-56 · Örnek birimler ve alt birimler

**03.12.2026 · Örnek birimler ve alt birimler** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Yapılar: Genel Merkez; Şubeler İstanbul Şube ve Ankara Şube; Temsilcilikler Akdeniz Temsilciliği ve Bursa Temsilciliği. Birimler (her yapıda): Yardım Hizmetleri; Bağışçı İlişkileri; Muhasebe ve Finans; Lojistik ve Dağıtım — alt birimler Sabit Mağaza ve Geçici Mağaza (Genel Merkezde ayrıca Esenler Mağaza ve Ayni Yardım Kayıt, K-50). Tanımlar'da "YOP'tan gelen birimler ve alt birimler" bölümü salt okunurdur (gerçek sistemde YOP'tan gelir); bu liste tuvalin örnek verisidir ve tüm ekranlarda "Örnek Şube" gibi adlar yerine bu adlar kullanılır. Aktif birim listesi: Genel Merkez, İstanbul Şube, Ankara Şube, Akdeniz Temsilciliği, Bursa Temsilciliği. Önerilen varsayılan: Şube rollerinin yapısı İstanbul Şube, Temsilcilik rollerinin yapısı Akdeniz Temsilciliği, alt birim personeli örneği Lojistik ve Dağıtım › Sabit Mağaza. "Mali ve Finans", "Muhasebe ve Finans" ve "Mali İşler ve Finans" aynı birimdir; her yerde "Mali İşler ve Finans" ("Mali İşler ve Finans Müdürlüğü") yazılır (13.12.2026; kurum örgüt şeması, A-26; kaynak soru: "Bu birimin adı ne olsun?" → "Mali İşler ve Finans Müdürlüğü"). Bu belgedeki diğer "Muhasebe ve Finans" geçişleri aynı birimi gösterir. Yazım: "Bağışçı İlişkileri".
**Gerekçe:** —
**Reddedilen:** —
**Şema:**

```
Yapılar: Genel Merkez · İstanbul Şube · Ankara Şube · Akdeniz Temsilciliği · Bursa Temsilciliği
Birimler (her yapıda): Yardım Hizmetleri · Bağışçı İlişkileri · Muhasebe ve Finans · Lojistik ve Dağıtım
Lojistik ve Dağıtım alt birimleri: Sabit Mağaza · Geçici Mağaza (GM'de ayrıca Esenler Mağaza, Ayni Yardım Kayıt)
Tanımlar: YOP'tan gelen, salt okunur · örnek veri
Varsayılan: Şube rolleri İstanbul Şube · Temsilcilik rolleri Akdeniz Temsilciliği
```

---

### K-57 · Talep listelerinde birim–alt birim–belge tutarlılığı ve Talep türleri

**03.12.2026 · Talep listelerinde birim–alt birim–belge tutarlılığı ve Talep türleri** *(Belge Koçan Yönetimi sohbeti)*
**Karar:** Talimat: "İlk talep eden hangi birimse orada görünebilir." Talep eden birim talebi ilk açan yapı/birim olarak kalır. Talep listelerinde alt birim yalnız gösterilen birimin gerçek alt birimi olabilir: Sabit Mağaza, Geçici Mağaza, Esenler Mağaza ve Ayni Yardım Kayıt yalnız Lojistik ve Dağıtım'ın alt birimleridir (K-50, K-56); alt birimi olmayan birimde (Yardım Hizmetleri, Bağışçı İlişkileri, Muhasebe ve Finans) talep eden alt birim, o yapıda talep edilen belgeyi kullanan birimdir (belge sahibi ve kullanan birimler tablosuna göre); belge birden çok birim tarafından kullanılıyorsa talebi açanın birimi yazılır; "—" kullanılmaz. Talep edilen belge talep eden birimin kullandığı belgelerden olur (K-47); Yeni talepte belge listesi birime göre süzülür. Talep türü değerleri "Temsilcilik", "Şube" ve "Genel Merkez"dir; talimat: "Temsilcilik Şube Genel Merkez Yazılmalı". Bu değerler Ayarlar ve Tanımlar > Tanımlar > Talep türleri'nde tanımlanır; Admin ekler ve adını düzeltir (Admin'in düzenlediği adlar veritabanında tutulur, T-17).
**Gerekçe:** Talep listesinde olmayan birim–alt birim ve birim–belge eşleşmeleri görünmez.
**Reddedilen:** "Temsilcilikten", "Şubeden", "İç birimden" değerleri.
**Şema:**

```
Talep eden birim: talebi ilk açan yapı/birim (ör. Akdeniz Temsilciliği + Sabit Mağaza)
Alt birim: talep eden alt birim, talep edilen belgeyi kullanan birimdir (belge sahibi ve kullanan birimler tablosuna göre) · alt birimi olmayan birimde de kullanan birim yazılır · birden çok kullanan birim varsa talebi açanın birimi · "—" kullanılmaz
Belge: talep eden birimin kullandığı belgeler (K-47) · Yeni talepte belge listesi birime göre süzülür
Talep türü: Temsilcilik · Şube · Genel Merkez · Ayarlar ve Tanımlar > Tanımlar > Talep türleri (Admin ekler, düzeltir)
```

### K-58 · Arayüz terimi: Birim ve Alt birim

**03.12.2026 · Arayüz terimi: Birim ve Alt birim** *(Belge Koçan Yönetimi sohbeti; tuval düzeltme notu TD-25)*
**Karar:** Arayüzde "Yapı" yerine "Birim" yazılır (Genel Merkez, İstanbul Şube, Akdeniz Temsilciliği gibi). İkinci düzey "Alt birim" olur (müdürlük/birim: Yardım Hizmetleri, Muhasebe ve Finans, Lojistik ve Dağıtım; mağazalar "Lojistik ve Dağıtım › Sabit Mağaza" biçiminde). Üst çubuktaki "Aktif yapı" "Aktif birim" olur. Terim tüm ekranlarda, menülerde, rol seçicide, süzgeçlerde, tablo sütunlarında, bildirimlerde ve İngilizce dil dosyasında (Unit / Sub-unit), 12 rolde geçerlidir. Belgede iç kavram anlatımında "yapı" sözcüğü kalabilir; arayüz etiketi olarak her yerde yeni terim yazılır. Süzgeç çubuğu hizası ve "Hızlı seç" konumu T-12'dedir. Talimat (proje sahibi, 03.12.2026 23:02): "tüm sistemde yapı yerine Birim yazacak".
**Gerekçe:** Proje sahibinin kullanımı: "Talep eden birim Akdeniz Temsilciliği, alt birim Sabit Mağaza".
**Reddedilen:** —
**Şema:**

```
Arayüz etiketi : Yapı → Birim (Genel Merkez · İstanbul Şube · Akdeniz Temsilciliği …)
İkinci düzey   : Birim (müdürlük) → Alt birim (Yardım Hizmetleri · Muhasebe ve Finans · Lojistik ve Dağıtım › Sabit Mağaza …)
Üst çubuk      : Aktif yapı → Aktif birim
Dil dosyası    : Unit / Sub-unit · tüm ekranlar, menüler, rol seçici, süzgeçler, bildirimler · 12 rol
```

### K-59 · Genel Durum yeniden tasarımı (03.12.2026)

**03.12.2026 · Genel Durum yeniden tasarımı** *(Belge Koçan Yönetimi sohbeti; kaynak soru: tuval düzeltme notu TD-27, ek 23:08 ve Soru 1–5)*
**Karar:**

* Genel Durum Temsilcilik, Şube ve Genel Merkez'de aynı iskeletle, rol kapsamına göre daraltılarak gösterilir. Yalnız durum gösterir; iş listesi/"Dikkat gerektirenler" içermez (E83).
* Filtre çubuğu: Birim · Alt birim · Belge türü · Dönem (TD-25 kuralı: iki ayrı tarih alanı, elle yazılabilir, Hızlı seç Bitiş'in hizasında). Varsayılan dönem her zaman aktif dönem. Kapsam dışı birimler filtre listesinde hiç yer almaz; tek birime bağlı rollerde birim filtresi sabit görünür (E44).
* 8 bölüm: (1) Özet kartları: Toplam stok · Kullanılan · Elde kalan · İptal · Zayi; (2) Stok nerede: birim → alt birim → kişi/depo; durumlar depoda / zimmette / transferde (yolda) / iade sürecinde; yatay yığılmış çubuk, tıklayınca alt kırılım; (3) Koçan durumu: tamamlanan / kullanımı devam eden / hiç açılmamış + koçan bazında doluluk (ör. 32/50 yaprak); (4) Kullanım trendi çizgi grafiği: seçili dönemde günlük/haftalık, en yoğun aralık işaretli; (5) İptal ve zayi: belge türüne ve koçana göre + kullanılana oranı; (6) Belge türü tablosu: tür · stok · kullanılan · kalan · asgari stok eşiği · tahmini kalan gün · durum rozeti; başlıklarda arama/filtre; (7) Hareket özeti: stok girişi · iç transfer · dış transfer · iade (yaprak iadesi / koçan iadesi ayrı); (8) Birim karşılaştırması: GM'de şube ve temsilcilikler kullanım, iptal oranı, stok gün sayısına göre sıralanır; GM'de ek stok dağılımı Merkez depo / Şubelerde / Temsilciliklerde / Yolda; Şube ve Temsilcilikte yalnız kendi alt birimleri arasında.
* Yaprak (koçanlı) ve adet (paketli) aynı toplamda birleştirilmez; belge türü seçilmediğinde kartlar ölçü birimi başına ayrı satır gösterir.
* Önceki dönem karşılaştırması: özet kartlarında ▲/▼ fark yüzdesi; trend grafiğinde önceki dönem kesik çizgi.
* Tahmini kalan gün: son 30 günün ortalama kullanımına göre belge türü bazında; asgari stok eşiğinin altına inecekse amber rozet.
* Her kart/çubuk/çizgi noktası tıklanınca aynı kapsamla filtreli listeye iner. "Son güncelleme: SS:DD" damgası. Bölüm bazında Excel/PDF dışa aktarım. Her bölüm için boş durum metni.
* Rol × bölüm: Admin, Denetmen (salt okuma): tüm bölümler, tam kapsam. GM Belge Yöneticisi: tüm bölümler, tüm birimler, yalnız kendi müdürlüğünün belge türleri (K-48); kişi adları kendi müdürlüğünün belgeleriyle ilgili kişiler. GM İlgili Müdürlük Müdürü: tüm bölümler, yalnız kendi müdürlüğünün belgeleri; kişi adları kendi müdürlüğü. Şube Müdürü: kendi şubesi; karşılaştırma alt birimler; kişi adları kendi şubesi. Şube Birim Müdürü: kendi birimi; karşılaştırma yok; kişi adları kendi personeli. Şube Belge Yöneticisi: kendi şubesi; karşılaştırma alt birimler; kişi adları kendi şubesi. Temsilcilik Belge Sorumlusu: kendi temsilciliği; karşılaştırma alt birimler; kişi adları kendi temsilciliği. Temsilci: kendi temsilciliği; karşılaştırma alt birimler; kişi adları kendi temsilciliği. Alt birim personeli (GM Birim Personeli, Şube Alt Birim, Temsilcilik Alt Birim): Genel Durum menüsü yok (zimmeti Görevlerim'de).
* Güvenlik kuralları: (1) kapsam sunucuda RLS ile, toplamlar sunucuda yalnız kapsam verisinden; (2) yetkisiz bölüm hiç çizilmez, "gizli/yetkiniz yok" yazısı yok; (3) toplamlar yalnız kendi kapsamının toplamı, karşılaştırmada başka birim rakamı yok; (4) kişi adları yalnız o birimi yöneten rollere, diğerlerinde "Alt birim: X · N kişi" özeti; (5) listeye inme aynı kapsamla, URL değiştirilse de kapsam dışı kayıt dönmez; (6) kapsam dışı birim filtrede yok; (7) dışa aktarım kim/hangi kapsam ile kayda geçer.
* Grafik renkleri: Anayasa §6'ya istisna — yalnız grafiklerde kullanılan 6 renklik veri paleti: #2E86C1 · #D55E00 · #009E73 · #CC79A7 · #B8860B · #9A6FC8 (04.12.2026 onaylandı); açık/koyu temada kontrast testli, renk körü dostu. Durum renkleri (kırmızı/yeşil/amber) yalnız durum için. #5477A2 kuralı arayüzde aynen sürer.

**Gerekçe:** Yöneticiler sistemin özetini kendi kapsamında, sızıntısız ve karşılaştırmalı görmeli.
**Reddedilen:**

* Çekirdek 5 bölümlü görünüm.
* Karşılaştırmasız paket.
* Tek renkli ya da durum renkli grafikler.
* Karşılaştırmasız görünüm.
* Stok tahmininin ayrı kart olması ya da hiç olmaması.

**Şema:**

```
Genel Durum (Temsilcilik · Şube · Genel Merkez; aynı iskelet, rol kapsamına göre daralır; yalnız durum, iş listesi ve Dikkat gerektirenler YOK)
 Filtre çubuğu : Birim · Alt birim · Belge türü · Dönem (iki ayrı tarih alanı + Hızlı seç Bitiş'in hizasında) · varsayılan dönem = aktif dönem
 1 Özet kartları        : Toplam stok · Kullanılan · Elde kalan · İptal · Zayi (▲/▼ önceki dönem farkı %)
 2 Stok nerede          : birim → alt birim → kişi/depo · depoda / zimmette / transferde (yolda) / iade sürecinde · yatay yığılmış çubuk
 3 Koçan durumu         : tamamlanan / kullanımı devam eden / hiç açılmamış · koçan bazında doluluk (ör. 32/50 yaprak)
 4 Kullanım trendi      : çizgi grafiği, günlük/haftalık · en yoğun aralık işaretli · önceki dönem kesik çizgi
 5 İptal ve zayi        : belge türüne ve koçana göre · kullanılana oranı
 6 Belge türü tablosu   : tür · stok · kullanılan · kalan · asgari stok eşiği · tahmini kalan gün (son 30 gün ortalaması; eşik altı = amber rozet) · durum rozeti
 7 Hareket özeti        : stok girişi · iç transfer · dış transfer · iade (yaprak iadesi / koçan iadesi ayrı)
 8 Birim karşılaştırması: GM = şube ve temsilcilikler (kullanım, iptal oranı, stok gün sayısı) + Merkez depo / Şubelerde / Temsilciliklerde / Yolda · Şube ve Temsilcilik = yalnız kendi alt birimleri
 Yaprak ve adet aynı toplamda birleştirilmez (belge türü seçilmediyse ölçü birimi başına ayrı satır)
 Kart/çubuk/çizgi noktası tık → aynı kapsamla filtreli liste · "Son güncelleme: SS:DD" · bölüm bazında Excel/PDF · her bölüm için boş durum metni

Rol × bölüm
 Rol                                   | Bölümler | Kapsam                               | 8. Karşılaştırma   | Kişi adları
 Admin                                 | 1–8      | tam                                  | tam                | tümü
 Denetmen (salt okuma)                 | 1–8      | tam                                  | tam                | tümü
 GM Belge Yöneticisi                   | 1–8      | tüm birimler, yalnız kendi müdürlüğünün belge türleri (K-48) | tam | kendi müdürlüğünün belgeleriyle ilgili kişiler
 GM İlgili Müdürlük Müdürü            | 1–8      | yalnız kendi müdürlüğünün belgeleri  | tam                | kendi müdürlüğü
 Şube Müdürü                           | 1–8      | kendi şubesi                         | alt birimler       | kendi şubesi
 Şube Birim Müdürü                     | 1–7      | kendi birimi                         | YOK                | kendi personeli
 Şube Belge Yöneticisi                 | 1–8      | kendi şubesi                         | alt birimler       | kendi şubesi
 Temsilcilik Belge Sorumlusu            | 1–8      | kendi temsilciliği                   | alt birimler       | kendi temsilciliği
 Temsilci                              | 1–8      | kendi temsilciliği                   | alt birimler       | kendi temsilciliği
 Alt birim personeli (GM Birim Personeli, Şube Alt Birim, Temsilcilik Alt Birim) | Genel Durum menüsü YOK (zimmet → Görevlerim)
 Yetkisiz bölüm çizilmez ("gizli/yetkiniz yok" yazısı yok) · diğer rollerde kişi adı yerine "Alt birim: X · N kişi"

Güvenlik: RLS ile sunucuda kapsam · toplamlar yalnız kapsam verisinden · karşılaştırmada başka birim rakamı yok · listeye inme aynı kapsamla (URL değişse de kapsam dışı kayıt dönmez) · kapsam dışı birim filtrede yok · dışa aktarım kim/hangi kapsam ile kayda geçer
Grafik renkleri: yalnız grafiklerde 6 renklik veri paleti: #2E86C1 · #D55E00 · #009E73 · #CC79A7 · #B8860B · #9A6FC8 (04.12.2026 onaylandı; Anayasa §6 istisnası; açık/koyu kontrast testli, renk körü dostu) · durum renkleri yalnız durum için · #5477A2 kuralı arayüzde aynen sürer
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/cdcf0730-7f70-4bfd-a6b5-a9ea3d0abf4e/01714852-604c-49e7-b407-0ba42ecd2201?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC9jZGNmMDczMC03ZjcwLTRiZmQtYTZiNS1hOWVhM2QwYWJmNGUvMDE3MTQ4NTItNjA0Yy00OWU3LWI0MDctMGJhNDJlY2QyMjAxIiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.AwiJxHcF1YoJvIvjgPt8D4imiFs1waauuNMFA25arq0","alt":"K-59.png"}}</linear-image>

---

### K-60 · Tanımlar ekranı birim adları (03.12.2026)

**03.12.2026 · Tanımlar ekranı birim adları** *(Belge Koçan Yönetimi sohbeti; kaynak soru: TD-25 sonrası açık konu)*
**Karar:** Tanımlar ekranında iki ayrı sekme olur: "Birimler" (temsilcilik, şube, genel merkez düzeyi; "Birim ekle") ve "Alt birimler" (ikinci düzey; "Alt birim ekle"). "Birimler" sekmesi yalnız birinci düzeyi gösterir. "Birim ekle" ve "Alt birim ekle" elle yazım açmaz; YOP'taki kayıtlardan seçim penceresi açar (K-27 YOP kuralı aynen sürer). Birim ekle penceresinde yalnız Birim; Alt birim ekle penceresinde Alt birim, Alt birim tipi, Üst birim ve Depo alanları bulunur.
**Gerekçe:** Terimler TD-25 (E82) ile tüm sistemde birebir uyumlu olur.
**Reddedilen:**

* Tek sekmede ağaç görünümü.
* Adların olduğu gibi kalması.

**Şema:**

```
Tanımlar
 ├─ Birimler      : temsilcilik · şube · genel merkez düzeyi · [Birim ekle] → YOP kayıtlarından seçim penceresi (alan: yalnız Birim)
 └─ Alt birimler  : ikinci düzey · [Alt birim ekle] → YOP kayıtlarından seçim penceresi (alanlar: Alt birim · Alt birim tipi · Üst birim · Depo)
Elle yazım YOK (K-27 YOP kuralı aynen sürer)
"Birimler" sekmesi: yalnız birinci düzey
Tek sekmede ağaç görünümü YOK
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/9ca2c2f7-789a-4c84-8377-3104f4e1ec6b/7112fc50-01a2-485d-ba38-33105ef6fe00?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC85Y2EyYzJmNy03ODlhLTRjODQtODM3Ny0zMTA0ZjRlMWVjNmIvNzExMmZjNTAtMDFhMi00ODVkLWJhMzgtMzMxMDVlZjZmZTAwIiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.oy6pZ3VBUbX3m0MwnQ9DlQX58QGUj6Hl3JnNCQt3m0A","alt":"K-60.png"}}</linear-image>

---

### K-61 · Yeni talep formu: birim alanı ve açılır listeler (03.12.2026)

**03.12.2026 · Yeni talep formu: birim alanı ve açılır listeler** *(Belge Koçan Yönetimi sohbeti; kaynak soru: tuval düzeltme notu TD-28)*
**Karar:**

* Tüm sistemde "Talep eden yapı" alanı yoktur; tek bir salt okunur alan bulunur; etiketi birim türüdür: Temsilcilikte "Temsilcilik", Şubede "Şube", Genel Merkezde "Genel Merkez". Değeri üst çubuktaki Aktif birimden otomatik gelir (ör. Akdeniz Temsilciliği); formda değiştirilemez. Alt bilgi: "Üst çubuktaki Aktif birimden gelir."
* Ayrı "Temsilcilik seçin" açılır alanı yoktur (birim Aktif birimden belli).
* Üst çubuktaki "Aktif yapı" etiketi "Aktif birim" olur (E82 ile aynı).
* Tüm açılır seçim alanları (Talep eden birim, Talep edilen belge ve sistemdeki diğer tüm seçimler; GM, Şube, Temsilcilik farkı olmadan): oka ya da alana tıklanınca seçenekler aşağı doğru alt alta liste olarak açılır; tıklanarak seçilir; fare tekerleği değeri değiştirmez, yalnız açık listeyi kaydırır; klavyeyle (↑/↓, Enter, Esc) gezilir; 7'den fazla seçenekte listenin üstünde arama kutusu olur.
* Gerekçe alanında görünen "\[object Object\]" hatası giderilir; alan boş başlar, yer tutucu metni gösterir.

**Gerekçe:** Birim, rol ve unvandan belli; aynı bilginin iki alanda sorulması çelişki yaratıyordu. Açılır listeler öngörülebilir ve tutarlı çalışmalı.
**Reddedilen:** —
**Şema:**

```
Yeni talep formu
 Birim alanı : tek, salt okunur · etiket = birim türü (Temsilcilik / Şube / Genel Merkez) · değer = üst çubuktaki Aktif birim (ör. Akdeniz Temsilciliği)
               alt bilgi: "Üst çubuktaki Aktif birimden gelir." · formda değiştirilemez
 "Talep eden yapı" alanı ve ayrı "Temsilcilik seçin" açılır alanı yoktur (tüm sistem)
 Üst çubuk : Aktif yapı → Aktif birim
Tüm açılır seçim alanları (GM, Şube, Temsilcilik farkı yok)
 açılma : ok ya da alana tık → seçenekler aşağı doğru alt alta liste · tıklayarak seçilir
 fare tekerleği : değeri değiştirmez, yalnız açık listeyi kaydırır
 klavye : ↑/↓ gezinme · Enter seç · Esc kapat
 7'den fazla seçenek → listenin üstünde arama kutusu
Gerekçe alanı: "[object Object]" hatası giderilir · boş başlar · yer tutucu metni gösterir
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/b329d8b1-7cd2-44de-b34a-48774b5285bd/6292a765-24ac-4e58-82a0-db3018d2a42b?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC9iMzI5ZDhiMS03Y2QyLTQ0ZGUtYjM0YS00ODc3NGI1Mjg1YmQvNjI5MmE3NjUtMjRhYy00ZTU4LTgyYTAtZGIzMDE4ZDJhNDJiIiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.1FHOZa0MgHjsQ0cDCZheCu9C-Ka4qwBJteILXC1qcJg","alt":"K-61.png"}}</linear-image>

---

### K-62 · Talep ekranlarından "Onay süreçleri" panelinin kaldırılması (03.12.2026)

**03.12.2026 · Talep ekranlarından "Onay süreçleri" panelinin kaldırılması** *(Belge Koçan Yönetimi sohbeti; kaynak soru: tuval düzeltme notu TD-29)*
**Karar:** Taleplerim / Talepler / Gelen talepler ekranlarının üstündeki "Onay süreçleri" paneli (talep türü çipi, belge seçici ve 1–5 adım şeridi) hiçbir rolde bulunmaz. Onay akışları ekranda başvuru bilgisi olarak gösterilmez; Kapsam ve Tasarım belgelerindeki onay akışı tablosunda kayıtlı olur. Tablo satırı açıldığında görünen, o talebe ait "Onay zinciri" (gerçekleşen adımlar ve durum rozetleri) yerinde kalır.
**Gerekçe:** Genel akış bilgisi belge içeriğidir; ekranda yalnız ilgili talebin gerçek durumu gösterilir.
**Reddedilen:** —
**Şema:**

```
Taleplerim / Talepler / Gelen talepler (tüm roller)
 "Onay süreçleri" paneli (talep türü çipi · belge seçici · 1–5 adım şeridi): yok
 Onay akışları : ekranda başvuru bilgisi YOK · kayıt yeri = Kapsam ve Tasarım belgelerindeki onay akışı tablosu
 Tablo satırı açılınca: o talebe ait "Onay zinciri" (gerçekleşen adımlar + durum rozetleri) → YERINDE KALIR
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/45f1056f-5968-4458-bc2d-c63dcfafeaa0/d1ca0462-61bf-4560-812e-36a8d373087a?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC80NWYxMDU2Zi01OTY4LTQ0NTgtYmMyZC1jNjNkY2ZhZmVhYTAvZDFjYTA0NjItNjFiZi00NTYwLTgxMmUtMzZhOGQzNzMwODdhIiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.3hGjder5XgbM0jSQ8Pr3hONRymfOo5ARLNUZOJQI-iI","alt":"K-62.png"}}</linear-image>

---

### K-63 · Tablolarda sayfalama (03.12.2026)

**03.12.2026 · Tablolarda sayfalama** *(Belge Koçan Yönetimi sohbeti; kaynak soru: tuval düzeltme notu TD-30)*
**Karar:** Sistemdeki tüm tablosal listelerde (12 rol, GM/Şube/Temsilcilik farkı olmadan) tablonun altında sayfalama çubuğu bulunur. Sol: "Toplam N kayıt · X–Y gösteriliyor". Sağ alt: "Sayfa başına" seçimi (20 / 50 / 100, varsayılan 20) ve ‹ 1 2 3 … › sayfa numaraları; etkin sayfa birincil renkle gösterilir; çok sayfada ilk, son ve etkin sayfanın çevresi gösterilir, aradakiler "…" olur. 20 ve altı kayıtta sayfa numaraları ve sayfa başına seçimi gösterilmez, yalnız "Toplam N kayıt" yazar. Arama, filtre ya da sıralama değişince 1. sayfaya dönülür. Tablonun sağ üstünde sayaç yoktur; sayfa bilgisi alttaki çubuktadır.
**Gerekçe:** Uzun listelerde tutarlı, öngörülebilir gezinme ve kayıt sayısının açık gösterimi.
**Reddedilen:**

* Sabit 20 kayıtlı sade numaralar.
* Önceki/Sonraki ve sayfaya git kutusu.

**Şema:**

```
Tablo
 └─ alt çubuk (tüm tablosal listeler · 12 rol · GM/Şube/Temsilcilik farkı yok)
    Sol : Toplam N kayıt · X–Y gösteriliyor
    Sağ : Sayfa başına [20 ▾] (20 / 50 / 100 · varsayılan 20)   ‹  [1]  2  3  …  9  ›
           etkin sayfa = birincil renk · çok sayfada: ilk, son ve etkin sayfanın çevresi, aradakiler "…"
   ≤20 kayıt : yalnız "Toplam N kayıt" (sayfa numaraları ve sayfa başına seçimi YOK)
Arama / filtre / sıralama değişince → 1. sayfa
Tablonun sağ üstünde sayaç yok (sayfa bilgisi alt çubukta)
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/6c94fa37-6ac6-4623-96fe-3ed835e59a14/f6c8eefe-882d-4ad2-87aa-bebb00449dc8?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC82Yzk0ZmEzNy02YWM2LTQ2MjMtOTZmZS0zZWQ4MzVlNTlhMTQvZjZjOGVlZmUtODgyZC00YWQyLTg3YWEtYmViYjAwNDQ5ZGM4IiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.usSjDCyrzqFL1u1GEFS-D5yql4VoSVbUsAINlyWcz7M","alt":"K-63.png"}}</linear-image>

---

### K-64 · Klasör sırtlığı ve klasör numarası (03.12.2026)

**03.12.2026 · Klasör sırtlığı ve klasör numarası** *(Belge Koçan Yönetimi sohbeti; kaynak soru: tuval düzeltme notu TD-31 ve Soru 1–4)*
**Karar:**

* Klasör kaydı: Sırtlık adı (ör. "Ayni Yardım Teslim Belgeleri") + kısa ad + klasör no + bir ya da daha çok belge aralığı. Klasör, birime aittir.
* Kısa ad: sırtlık adının kelime baş harfleri, büyük harf (ör. "AYTB"); Tanımlar'da otomatik üretilir, düzenlenebilir. Aynı birimde iki sırtlığın kısa adı aynı olamaz; çakışmada uyarı verilir ve kısa ad düzenlenir.
* Tablolarda gösterim: Belge listelerinde (Kullanımlar, Klasöre takılanlar ve klasör durumu gösteren tüm tablolar, 12 rol) "Klasör durumu" sütununun hemen yanında "Klasör" sütunu: kısa ad + "-" + klasör no tam (ör. "AYTB-1"). Üzerine gelince tam sırtlık adı ve klasör no görünür ("Ayni Yardım Teslim Belgeleri · Klasör 1"). Klasöre takılmamış belgede "—".
* Klasör paneli (Klasör durumu "Klasörde" olan belgelerde ve Klasöre takma ekranında açılır): hangi belge aralığının hangi klasörde olduğunu listeler; iki yolla tanım yapılır:
  * (a) Elle: aynı panelde birden çok satır; her satırda belge aralığı (başlangıç–bitiş belge no) + sırtlık adı + klasör no.
  * (b) Otomatik plan: belge türü + başlangıç belge no + klasör başına yaprak (ör. 220) + başlangıç klasör no (ör. 1) + klasör adedi + sırtlık adı girilir; sistem aralıkları ve numaraları sırayla üretir (AYTB-1: 1–220, AYTB-2: 221–440 …); önizlemede satırlar düzeltilebilir; "Onayla" ile hepsi oluşturulur.
* Panelden yazılan yeni sırtlık adı otomatik olarak Tanımlar'daki sırtlık listesine eklenir. Sırtlık adları Tanımlar'dan da yazılabilir.
* Belge, klasör durumu "Klasörde" olduğunda belge no'suna göre ait olduğu aralığın klasörüne otomatik bağlanır.
* Kurallar: Bir klasörde yalnız tek belge türü olur; birden çok aralık olabilir. Aynı belge iki klasörde olamaz; çakışan aralık reddedilir. Seri harfi olan belge türlerinde aralık "seri + başlangıç–bitiş sıra no" olarak girilir ve çakışma birim + belge türü + seri içinde aranır; serisiz türlerde seri alanı boş kalır. Klasör no aynı birimde aynı sırtlık altında tekrar edemez. Klasör başına yaprak sınırı aşılırsa uyarı verilir, kayıt engellenmez.
* Yetki: Paneli ve Tanımlar'daki sırtlık listesini klasöre takma yetkisi olanlar kullanır: GM Belge Yöneticisi, Şube Belge Yöneticisi, Temsilcilik Belge Sorumlusu — yalnız kendi birimi için. Tanımlar'da sırtlık listesine ayrıca Admin yazabilir. Diğer roller yalnız görür (kendi kapsamında).

**Gerekçe:** Fiziksel belgenin hangi sırtlık ve klasör numarasında olduğu sistemden bulunabilmeli.
**Reddedilen:**

* Karma belge türlü klasör.
* Yaprak sınırının kaydı engellemesi.
* Otomatik kesme ya da ayrı kısa ad yazımı yerine baş harf dışı kısaltmalar.
* Yalnız Admin/GM BY yetkisi.
* Alt birim personeline tanım yetkisi.

**Şema:**

```
Klasör paneli (Klasör durumu "Klasörde" olan belgelerde · Klasöre takma ekranında açılır)
 Sekmeler : [Elle] [Otomatik plan]
 Elle     : satır = Seri (seri harfi olan türlerde; serisizde boş) · belge aralığı (başlangıç–bitiş belge no) · Sırtlık adı · Klasör no   [+ Satır ekle]
            ör. 1–220 · Ayni Yardım Teslim Belgeleri · 1
 Otomatik plan : Belge türü · Başlangıç belge no · Klasör başına yaprak (ör. 220) · Başlangıç klasör no (ör. 1) · Klasör adedi · Sırtlık adı
   Önizleme (satırlar düzeltilebilir):
     AYTB-1 : 1–220
     AYTB-2 : 221–440
     AYTB-3 : 441–660   …
   [Onayla] → tüm klasörler oluşturulur
 Yeni sırtlık adı → otomatik Tanımlar > sırtlık listesine eklenir (Tanımlar'dan da yazılabilir)
 Kısa ad : sırtlık adının kelime baş harfleri, büyük harf (AYTB) · otomatik üretilir, düzenlenebilir · aynı birimde çakışma → uyarı + düzenleme
 Kurallar : klasörde tek belge türü · birden çok aralık olabilir · çakışan aralık reddedilir · klasör no aynı birimde aynı sırtlık altında tekrar edemez
            yaprak sınırı aşılırsa uyarı, kayıt engellenmez · klasör durumu "Klasörde" olunca belge no'suna göre aralığın klasörüne otomatik bağlanır
 Yetki    : GM Belge Yöneticisi · Şube Belge Yöneticisi · Temsilcilik Belge Sorumlusu (yalnız kendi birimi) · Tanımlar sırtlık listesine ayrıca Admin · diğer roller yalnız görür

Tablo sütunları (Kullanımlar · Klasöre takılanlar · klasör durumu gösteren tüm tablolar · 12 rol)
 ... | Klasör durumu | Klasör | ...
 Klasör : kısa ad + "-" + klasör no tam (ör. AYTB-1) · üzerine gelince "Ayni Yardım Teslim Belgeleri · Klasör 1" · klasöre takılmamışta "—"
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/8370c9a0-b009-4533-a8bc-029f731d7f91/c3fef7f9-2042-4704-bf0a-b2687bae7a7d?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC84MzcwYzlhMC1iMDA5LTQ1MzMtYThiYy0wMjlmNzMxZDdmOTEvYzNmZWY3ZjktMjA0Mi00NzA0LWJmMGEtYjI2ODdiYWU3YTdkIiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.NAVEyEp1j7irCHuAXSjwjMuwr9GHpaVXAks0YSJeSIs","alt":"K-64.png"}}</linear-image>

---

### K-65 · Birlikte iade, onaya sunma önizlemesi ve zimmet tutanak kalıbı (03.12.2026)

**03.12.2026 · Birlikte iade, onaya sunma önizlemesi ve zimmet tutanak kalıbı** *(Belge Koçan Yönetimi sohbeti; kaynak soru: tuval düzeltme notu TD-32 ve seçenek A)*
**Karar:**

* İade edeceklerim ekranında iade türü olarak "Yaprak iadesi" ve "Koçan iadesi" aynı işlemde birlikte seçilebilir; yapraklar ve biten koçanlar tek işlemde iade edilir.
* "Onaya sun" denildiğinde önizleme açılır. Düzen (A · iki bölümlü liste):
  * Üst bilgi: işlem no, tarih, iade türü (Yaprak / Koçan / Yaprak + Koçan), gönderen birim, alıcı, durum.
  * 1 · Belge / Koçan Yaprakları: belge türü · aralık · adet · tür (Kullanılan / İptal edilen / Kullanılmamış); altında "Toplam N yaprak" (paketli belgeler "adet" olarak bu bölümde yer alır, yaprakla toplanmaz).
  * 2 · Koçanlar (koçan eklendiyse): belge türü · koçan no · aralık · yaprak · durum; altında "Toplam N koçan".
  * Yaprak ve koçan toplamları birleştirilmez.
* Onaya bu düzende gider; onaycılar aynı önizlemeyi görür.
* Seçilen kalemlerin alıcıları farklıysa (ör. GM Belge Yöneticisi ve belgeyi veren şube) önizleme alıcı başına ayrı bölüm olarak gösterilir; her alıcı için ayrı iade işlemi ve ayrı tutanak oluşur.
* Zimmet tutanak formu: onaylar tamamlanınca çıkarılan tutanak bu önizleme düzenini referans alır; ek olarak onay zinciri (unvan + tarih) ve imza alanları (Teslim eden · Onaylayan · Teslim alan) bulunur; A4 PDF olarak alınır.
* Kalıp: zimmet ve transferlere ait tüm işlemlerin formları (form listesi K-76'dadır) aynı kalıbı kullanır: üst bilgi + 1 · Belge / Koçan Yaprakları + 2 · Koçanlar + onay zinciri + imza alanları. Forma özgü alanlar yalnız üst bilgide farklılaşır.

**Gerekçe:** Önizleme, onay ve tutanak aynı düzende olunca teslim edilen belge ile kayıt birebir eşleşir.
**Reddedilen:**

* Belge türüne göre gruplu düzen.
* Tek tablo bölüm satırlı düzen.

**Şema:**

```
A düzeni — önizleme (Onaya sun) · onaycılar aynı önizlemeyi görür · onaylar bitince tutanak (A4 PDF) aynı düzeni referans alır
 ÜST BİLGİ : işlem no · tarih · iade türü (Yaprak / Koçan / Yaprak + Koçan) · gönderen birim · alıcı · durum
 1 · Belge / Koçan Yaprakları
    belge türü · aralık · adet · tür (Kullanılan / İptal edilen / Kullanılmamış)
    Toplam N yaprak   (paketli belgeler "adet" olarak burada, yaprakla toplanmaz)
 2 · Koçanlar  (koçan eklendiyse)
    belge türü · koçan no · aralık · yaprak · durum
    Toplam N koçan
    (yaprak ve koçan toplamları birleştirilmez)
 ONAY ZİNCİRİ : unvan + tarih (tutanakta)
 İMZA ALANLARI : Teslim eden · Onaylayan · Teslim alan (tutanakta)
Alıcılar farklıysa → alıcı başına ayrı bölüm · her alıcı için ayrı iade işlemi ve ayrı tutanak
İade edeceklerim: Yaprak iadesi + Koçan iadesi aynı işlemde birlikte seçilebilir ("ayrı ayrı" kuralı kalktı)
Kalıp: zimmet ve transferlere ait tüm işlem formları (form listesi K-76)
  = üst bilgi + 1 · Belge / Koçan Yaprakları + 2 · Koçanlar + onay zinciri + imza alanları · forma özgü alanlar yalnız üst bilgide
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/db6a675b-46c2-49cf-81cf-1539142ff818/c8edc526-74bb-4827-a41f-ffd7b8515e3c?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC9kYjZhNjc1Yi00NmMyLTQ5Y2YtODFjZi0xNTM5MTQyZmY4MTgvYzhlZGM1MjYtNzRiYi00ODI3LWE0MWYtZmZkN2I4NTE1ZTNjIiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.NsGa57SJwd_9VwH3mx4wZf6R4mVWb0ToFpy0R9ZKKCg","alt":"K-65.png"}}</linear-image>

---

### K-66 · İade edeceklerim: "Kullanılmamış" görünümü (03.12.2026)

**03.12.2026 · İade edeceklerim: "Kullanılmamış" görünümü** *(Belge Koçan Yönetimi sohbeti; kaynak soru: tuval düzeltme notu TD-33)*
**Karar:**

* "Ayar önizlemesi: boş belgeler iade edilebilir" düğmesinin adı "Kullanılmamış" olur.
* Düğmeye basılınca liste yalnız kullanılmamış belgeleri gösterir; kullanılan ve iptal edilen kalemler bu görünümde hiç yer almaz. İki ayrı bölüm olur ve her biri ayrı seçilebilir (bölüm başında "Tümünü seç", satırda onay kutusu):
  * Kullanılmamış koçanlar: belge türü · koçan no · aralık · yaprak · kime iade edilir.
  * Kullanılmamış paketler: belge türü · paket no · aralık · adet · kime iade edilir.
* Varsayılan görünümde (Yaprak iadesi / Koçan iadesi) kullanılmamış (boş) kalemler listelenmez; yalnız kullanılan ve iptal edilenler gelir.
* "Kullanılmamış" düğmesi yalnız Ayarlar'daki "İhtiyaç kalmayan boş belgeler iade edilebilir" ayarı açıksa görünür.
* Kullanılmamış görünümünde seçilen kalemler aynı iade işlemine eklenir; önizlemede (E90) kullanılmamış koçanlar "2 · Koçanlar" bölümünde durum "Kullanılmamış", kullanılmamış paketler "1 · Belge / Koçan Yaprakları" bölümünde tür "Kullanılmamış" olarak (adet birimiyle) yer alır.

**Gerekçe:** Boş belge iadesi ayrı bir karardır; kullanılan ve iptal edilenlerle karışmadan, koçan ve paket ayrı seçilmelidir.
**Reddedilen:** —
**Şema:**

```
İade edeceklerim
 Varsayılan görünüm (Yaprak iadesi / Koçan iadesi): yalnız kullanılan + iptal edilen · kullanılmamış (boş) kalem YOK
 [Kullanılmamış] · yalnız Ayarlar > "İhtiyaç kalmayan boş belgeler iade edilebilir" AÇIKSA görünür
  Kullanılmamış görünümü: yalnız kullanılmamış belgeler (kullanılan ve iptal edilen YOK)
  ┌ Kullanılmamış koçanlar            [ ] Tümünü seç
  │   [ ] belge türü · koçan no · aralık · yaprak · kime iade edilir
  ├ Kullanılmamış paketler            [ ] Tümünü seç
  │   [ ] belge türü · paket no · aralık · adet · kime iade edilir
  └ her bölüm ayrı seçilebilir
 Seçilenler aynı iade işlemine eklenir → önizleme (E90):
  kullanılmamış koçan  → "2 · Koçanlar" bölümü, durum "Kullanılmamış"
  kullanılmamış paket → "1 · Belge / Koçan Yaprakları" bölümü, tür "Kullanılmamış" (adet birimiyle)
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/7f4f2941-8054-49a1-ab83-4967cdc7ef7b/b3397b88-70e3-49ef-bb56-585e08213c38?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC83ZjRmMjk0MS04MDU0LTQ5YTEtYWI4My00OTY3Y2RjN2VmN2IvYjMzOTdiODgtNzBlMy00OWVmLWJiNTYtNTg1ZTA4MjEzYzM4IiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.F2WKFZO50Afa4RJkdu0VWzyo-bM26K7SBXyvxMm-2nY","alt":"K-66.png"}}</linear-image>

---

### K-67 · Sayfa içi sekmeler kutulu ve efektli (03.12.2026)

**03.12.2026 · Sayfa içi sekmeler kutulu ve efektli** *(Belge Koçan Yönetimi sohbeti; kaynak soru: tuval düzeltme notu TD-34)*
**Karar:** Sistemdeki tüm sayfa içi sekme şeritleri (ör. İade işlemleri: İade edeceklerim · Bana gelen iadeler · Dönemlik iade · Geçmiş; ve alt çizgili sekme kullanan diğer tüm ekranlar, 12 rol) alt çizgi yerine kutulu sekme olur: her sekme kenarlıklı kutu, etkin sekme dolu zemin, diğerleri beyaz zemin; üzerine gelince TD-2/TD-3 üzerine gelme etkisi (zemin ve kenarlık tonu değişir, imleç el). Görünüm "Talep onayı / GM onayı" sekmeleriyle aynıdır. Alt çizgili sekme biçimi sistemde kalmaz.
**Gerekçe:** Sekmeler tüm ekranlarda aynı görünür ve tıklanabilir olduğu belli olur.
**Reddedilen:** —
**Şema:**

```
Sayfa içi sekme şeridi (tüm ekranlar, 12 rol)
 ┌──────────────────┐ ┌───────────────────┐ ┌─────────────────┐ ┌─────────┐
 │ İade edeceklerim │ │ Bana gelen iadeler│ │ Dönemlik iade   │ │ Geçmiş  │
 └──────────────────┘ └───────────────────┘ └─────────────────┘ └─────────┘
  etkin sekme: dolu zemin · diğerleri: beyaz zemin, kenarlıklı kutu
 Üzerine gelince: zemin ve kenarlık tonu değişir, imleç el (TD-2/TD-3)
 Görünüm "Talep onayı / GM onayı" sekmeleriyle aynı
 Alt çizgili sekme: YOK
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/cd6f3a7d-d0e2-4333-b042-f4ccf7ddcb3c/e5f66083-3143-43d8-a87e-4db845238b6c?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC9jZDZmM2E3ZC1kMGUyLTQzMzMtYjA0Mi1mNGNjZjdkZGNiM2MvZTVmNjYwODMtMzE0My00M2Q4LWE4N2UtNGRiODQ1MjM4YjZjIiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9._M7WQKG8D5m6uPaNM1DpwreKSTUJ2TMej_Y0JeMcPvw","alt":"K-67.png"}}</linear-image>

---

### K-68 · İade işlemleri üst bölümü korunur (03.12.2026)

**03.12.2026 · İade işlemleri üst bölümü korunur** *(Belge Koçan Yönetimi sohbeti; kaynak soru: tuval düzeltme notu TD-35)*
**Karar:** İade işlemleri ekranının üst bölümü (başlık, "İade et · adım ekranları" ve "İade teslim alma · adım ekranları" düğmeleri, rol · kapsam · yetki bilgi çipleri) yerinde kalır; K-65–K-67 uygulanırken kaldırılmaz ya da taşınmaz.
**Gerekçe:** Adım ekranlarına geçiş ve rol kapsamı bilgisi bu bölümde.
**Reddedilen:** —
**Şema:**

```
İade işlemleri ekranı
 ÜST BÖLÜM (yerinde kalır; K-65–K-67 uygulanırken kaldırılmaz ya da taşınmaz)
  başlık
  [ İade et · adım ekranları ]  [ İade teslim alma · adım ekranları ]
  rol · kapsam · yetki bilgi çipleri
 ALT BÖLÜM: ekranın diğer içeriği (K-65 – K-67 düzenleri burada uygulanır)
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/4b287561-8acc-46b2-a998-1af8731232fe/1c03678f-0fbd-4b37-b4a6-4410ac6212c0?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC80YjI4NzU2MS04YWNjLTQ2YjItYTk5OC0xYWY4NzMxMjMyZmUvMWMwMzY3OGYtMGZiZC00YjM3LWI0YTYtNDQxMGFjNjIxMmMwIiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.KBUGBH9zskTsmEBatYrI6q7jP4S3dOfd26vG3tOpzos","alt":"K-68.png"}}</linear-image>

---

### K-69 · Sol menü: Belge Stoğu menüsü ve Klasör İşlemleri (03.12.2026)

**03.12.2026 · Sol menü: Belge Stoğu menüsü ve Klasör İşlemleri** *(Belge Koçan Yönetimi sohbeti; kaynak soru: tuval düzeltme notu TD-36, Soru 1–2 ve ek talimat)*
**Karar:**

* Sol menü sırası: Genel Durum · Görevlerim · Talep · Belge Stoğu · İşlemler · Transferler · Klasör İşlemleri · Raporlar (rolün yetkisi olmayan menü hiç çizilmez).
* "Belge Stoğu" menüsü İşlemler'in hemen üstündedir; alt maddeleri ve sırası: Koçan Belge Listesi · Zimmetli · Zimmetsiz. (Ekranın adı her yerde "Koçan Belge Listesi"dir.) Bu ekranlar İşlemler'den çıkar (işlem değil, görüntüleme ekranlarıdır).
  * Zimmetli: zimmete verilmiş stoklar; "İade edilen zimmetler" bu ekranda ikinci kutulu sekme olarak kalır.
  * Zimmetsiz: henüz zimmetlenmemiş stoklar. (Koçan Belge Listesi'ndeki zimmet filtre çipleri kalır; rol kapsamına göre çip seti K-71'dedir.)
* İşlemler menüsü alt maddeleri ve sırası: (Stok girişi — yalnız yetkili rollerde, ilk madde) · Kullanımlar · İade işlemleri.
* "Klasör İşlemleri" ayrı üst menüdür, Raporlar'ın hemen üstündedir. Tıklanınca tek ekran açılır; üç kutulu sekme (K-67): "Klasöre tak" (klasör paneli: Elle / Otomatik plan, K-64), "Klasördekiler" (klasöre takılan belgelerin listesi, K-34), "Klasörler ve sırtlıklar" (Tanımlar'daki sırtlık listesiyle aynı veri, Tanımlar'da da kalır).
* Yetki: menü maddeleri mevcut rol yetkilerine göre görünür. Klasör İşlemleri K-64 yetkisine göre: tüm sekmelerde yazma GM Belge Yöneticisi, Şube Belge Yöneticisi, Temsilcilik Belge Sorumlusu (kendi birimi için); Admin yalnız "Klasörler ve sırtlıklar" sekmesinde yazar, diğer sekmelerde görür; diğer roller K-34'teki görme yetkisine göre yalnız görür. 12 rol.

**Gerekçe:** Görüntüleme ekranları işlem ekranlarından ayrılır; klasör işleri kendi menüsünde toplanır.
**Reddedilen:**

* Menü adının "Stoklar" olması.
* Stoklar'ın İşlemler'in altında olması.
* Klasör işlemlerinin İşlemler altında olması.
* Klasör işlemlerinin üç ayrı menü maddesi olması.
* Sırtlıkların yalnız Tanımlar'da yönetilmesi.

**Şema:**

```
Sol menü (rolün yetkisi olmayan menü hiç çizilmez)
 Genel Durum
 Görevlerim
 Talep
 Belge Stoğu                   (İşlemler'in hemen üstünde)
  ├─ Koçan Belge Listesi
  ├─ Zimmetli                 (sekmeler: Zimmette · İade edilen zimmetler)
  └─ Zimmetsiz
 İşlemler
  ├─ Stok girişi (yalnız yetkili rollerde; ilk madde)
  ├─ Kullanımlar
  └─ İade işlemleri
 Transferler
 Klasör İşlemleri             (ayrı üst menü; Raporlar'ın hemen üstünde)
 Raporlar

Klasör İşlemleri (tek ekran · üç kutulu sekme, K-67)
 [Klasöre tak]  [Klasördekiler]  [Klasörler ve sırtlıklar]
 Klasöre tak             : klasör paneli (Elle / Otomatik plan, K-64)
 Klasördekiler           : klasöre takılan belgeler (K-34)
 Klasörler ve sırtlıklar : Tanımlar'daki sırtlık listesiyle aynı veri (Tanımlar'da da kalır)
 Yetki: tüm sekmelerde yazma GM Belge Yöneticisi · Şube Belge Yöneticisi · Temsilcilik Belge Sorumlusu (kendi birimi) · Admin yalnız "Klasörler ve sırtlıklar" sekmesinde yazar, diğerlerinde görür · diğer roller K-34'teki görme yetkisine göre yalnız görür · 12 rol
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/a998457e-983c-45b3-a3b8-ab3d9be3ffb7/41144ea9-8682-4349-a1d5-da7a4f502d87?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC9hOTk4NDU3ZS05ODNjLTQ1YjMtYTNiOC1hYjNkOWJlM2ZmYjcvNDExNDRlYTktODY4Mi00MzQ5LWExZDUtZGE3YTRmNTAyZDg3IiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.1xVD2uJMRYktJdquXgmthxVs43rW5bzF35iMJIlOBXk","alt":"K-69.png"}}</linear-image>

---

### K-70 · Çip ve filtre düğmelerinde üzerine gelince renk değişimi (03.12.2026)

**03.12.2026 · Çip ve filtre düğmelerinde üzerine gelince renk değişimi** *(Belge Koçan Yönetimi sohbeti; kaynak soru: tuval düzeltme notu TD-37)*
**Karar:** Sistemdeki tüm çip / hap biçimli filtre ve durum düğmeleri (ör. Tümü · Zimmetlenmedi · Zimmet: Genel Merkez · Zimmet: Şube · Zimmet: Temsilcilik; Taslak · Onay aşamasında … durum çipleri; segment düğmeleri; 12 rol) üzerine gelindiğinde zemin rengi değişir: seçili olmayan çip beyazdan #EEF1F6 zemine ve #9CA3AF kenarlığa geçer (koyu temada #1F2937 → #273244, kenarlık #4B5563); seçili çip koyu zeminde kalır, üzerine gelince bir ton açılır (#374151 → #4B5563; koyu temada #D1D5DB → #E5E7EB). İmleç el olur; geçiş 150 ms. Mevcut TD-3 üzerine gelme etkisine eklenir, onu değiştirmez.
**Gerekçe:** Tıklanabilir çiplerin etkileşimi diğer düğmelerle aynı netlikte hissedilir.
**Reddedilen:** —
**Şema:**

```
Çip / hap filtre ve durum düğmeleri · segment düğmeleri (12 rol) · üzerine gelince: imleç el · geçiş 150 ms · TD-3 etkisine eklenir
 Durum                 Açık tema                          Koyu tema
 Seçili değil          zemin beyaz → #EEF1F6              zemin #1F2937 → #273244
                       kenarlık → #9CA3AF                 kenarlık → #4B5563
 Seçili (koyu zemin)   zemin #374151 → #4B5563            zemin #D1D5DB → #E5E7EB
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/03de8c8f-ee43-4506-b939-c90fac9cebfb/ca276ca4-21b0-4fc0-94ee-34a5838748b6?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC8wM2RlOGM4Zi1lZTQzLTQ1MDYtYjkzOS1jOTBmYWM5Y2ViZmIvY2EyNzZjYTQtMjFiMC00ZmMwLTk0ZWUtMzRhNTgzODc0OGI2IiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.ID7AKU-Dr-oTFPni45Xx64v6wTqGYw01eqhbqwRQLjk","alt":"K-70.png"}}</linear-image>

---

### K-71 · Koçan Belge Listesi zimmet çipleri rol kapsamına göre (03.12.2026)

**03.12.2026 · Koçan Belge Listesi zimmet çipleri rol kapsamına göre** *(Belge Koçan Yönetimi sohbeti; kaynak soru: tuval düzeltme notu TD-38)*
**Karar:**

* GM rolleri (Admin, Denetmen, GM Belge Yöneticisi, GM İlgili Müdürlük Müdürü): Tümü · Zimmetlenmedi · Zimmet: Genel Merkez · Zimmet: Şube · Zimmet: Temsilcilik. (İlgili Müdürlük Müdürü yalnız kendi müdürlüğünün belgelerini görür.)
* Şube ve Temsilcilik rolleri: Tümü · Zimmetlenmedi · Zimmetli; yanında "Alt birim" açılır süzgeçi (yalnız kendi biriminin alt birimleri).
* Kapsam dışı birim türü çipi hiçbir rolde görünmez.
* Çipler ve açılır süzgeçler tabloyu gerçekten süzer; süzgeç değişince 1. sayfaya dönülür (K-63). Belge ve Depo açılır alanları K-61 ortak seçim bileşeniyle çalışır.

**Gerekçe:** Rol yalnız kendi kapsamını görür; kapsam dışı birim türü seçeneği anlamsızdır.
**Reddedilen:**

* Çiplerin kalkıp yalnız açılır süzgeç olması.
* Tüm rollerde aynı 5 çip.

**Şema:**

```
Koçan Belge Listesi · zimmet çipleri
 GM rolleri (Admin · Denetmen · GM Belge Yöneticisi · GM İlgili Müdürlük Müdürü)
   [Tümü] [Zimmetlenmedi] [Zimmet: Genel Merkez] [Zimmet: Şube] [Zimmet: Temsilcilik]
   İlgili Müdürlük Müdürü: yalnız kendi müdürlüğünün belgeleri
 Şube ve Temsilcilik rolleri
   [Tümü] [Zimmetlenmedi] [Zimmetli]   Alt birim [▾]  (yalnız kendi biriminin alt birimleri)
 Kapsam dışı birim türü çipi: hiçbir rolde YOK
 Çip / açılır süzgeç değişince: tablo süzlür · 1. sayfaya dönülür (K-63) · Belge ve Depo açılır alanları: K-61 ortak seçim bileşeni
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/d4e3520f-f79f-4bd8-9dc6-fdb1785fc624/c12c90fb-4a81-48f9-8ede-1fe2286acd07?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC9kNGUzNTIwZi1mNzlmLTRiZDgtOWRjNi1mZGIxNzg1ZmM2MjQvYzEyYzkwZmItNGE4MS00OGY5LThlZGUtMWZlMjI4NmFjZDA3IiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.6kkd2LeiDpQ8iqDzpXlNPeiOXRFwXkBuj9WvxRjdECU","alt":"K-71.png"}}</linear-image>

---

### K-72 · Sütun süzgecinde "Kapat" düğmesi (03.12.2026)

**03.12.2026 · Sütun süzgecinde "Kapat" düğmesi** *(Belge Koçan Yönetimi sohbeti; kaynak soru: tuval düzeltme notu TD-39)*
**Karar:** Tüm tablolardaki sütun süzgeci pencerelerinde (12 rol) alt düğme sırası: Temizle · Kapat · Uygula. "Kapat" ikincil düğmedir; basılınca pencere hemen kapanır, pencerede yapılan ama uygulanmayan seçimler atılır, mevcut süzgeç olduğu gibi kalır. Esc tuşu ve pencere dışına tıklama da "Kapat" ile aynı davranır. Düğmelerde TD-3/K-70 üzerine gelme etkisi vardır.
**Gerekçe:** Süzgeç penceresinden değişiklik yapmadan tek tıkla çıkılabilmeli.
**Reddedilen:** —
**Şema:**

```
Sütun süzgeci penceresi (tüm tablolar, 12 rol)
  [ Temizle ]   [ Kapat ]   [ Uygula ]
 Kapat (ikincil düğme): pencere hemen kapanır · uygulanmayan seçimler atılır · mevcut süzgeç olduğu gibi kalır
 Esc · pencere dışına tıklama = Kapat ile aynı
 Üzerine gelme: TD-3/K-70 etkisi
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/10a34be9-532c-4c0b-bf70-f1ceacec4a3f/7cbd632b-b398-4a30-a84c-698d93530841?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC8xMGEzNGJlOS01MzJjLTRjMGItYmY3MC1mMWNlYWNlYzRhM2YvN2NiZDYzMmItYjM5OC00YTMwLWE4NGMtNjk4ZDkzNTMwODQxIiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.t8vzehHE9KZaiNFp4JsE2S0vxQ09AlSCzbnitD9n5Pk","alt":"K-72.png"}}</linear-image>

---

### K-73 · Raporlar menüsü: gruplu düzen, ikonlar, birleşik Birim bazlı stok, yeni raporlar (04.12.2026)

**04.12.2026 · Raporlar menüsü: gruplu düzen, ikonlar, birleşik Birim bazlı stok, yeni raporlar** *(Belge Koçan Yönetimi sohbeti; kaynak soru: tuval düzeltme notu TD-40, seçenek A ve ek)*
**Karar:**

* Raporlar alt menüsünde aynı işleme ait raporlar alt alta, her grubun üstünde küçük, tıklanamayan grup başlığı:
  * Stok: Birim bazlı stok · Koçan Takip Listesi (K-75) · Stok girişleri · Stok çıkışları
  * Kullanım: Belge koçan kullanımı · İptal ve zayi raporu (yeni)
  * Zimmet ve iade: Alınan zimmetler · İade edilen zimmetler · Zimmet tutanakları (yeni)
  * Transfer: Transfer raporu
  * Klasör: Klasör raporu (yeni)
  * Denetim: Çelişki raporu
* Birim bazlı stok raporu; belge ve koçan envanteri ayrı rapor değildir, bu raporun sekmesidir:
  * Birim seçimi: "Tüm birimler" ya da bir veya birden çok birim seçilebilir (rol kapsamındaki birimler). Diğer süzgeçler: Alt birim · Belge türü · Dönem (TD-25 kuralı) · Yön (iç / dış).
  * Sekme 1 · Belge türü özeti: Stoğa giriş · Transfer · Depoda zimmetsiz · Stokta · Aktif · Pasif · İptal · Zayi · Kullanılmış yaprak · Kullanım bekleyen yaprak · Anlık stok · Asgari stok; toplam satırı. Birden çok birim ya da Tüm birimler seçiliyse tablo birim → belge türü kırılımlı gösterilir, birim ara toplamları ve genel toplam vardır. Yaprak ve adet aynı toplamda birleşmez.
  * Sekme 2 · Belge koçan envanteri: düzeni K-74'tedir.
  * Satıra tıklayınca ilgili belgenin Koçan Belge Listesi o süzgeçle açılır.
* Taşma engellenir: alt menü maddeleri diğer menülerle aynı girintiden başlar (ikon + metin), uzun adlar menü genişliğini aşmaz, alt satıra kayar; hiçbir madde ikonsuz ya da kaymış hizada kalmaz.
* Her raporun kendine ait ayrı ikonu olur; aynı ikon iki raporda kullanılmaz.
* Yeni raporlar:
  * İptal ve zayi raporu: belge türüne ve koçana göre iptal ve zayi kayıtları, kullanılana oranı (K-59 bölüm 5'in ayrıntısı); dönem ve birim süzgeçli.
  * Zimmet tutanakları: onaylanmış tüm zimmet ve transfer tutanaklarının listesi ve PDF arşivi (K-65); form türü, işlem no, tarih, gönderen, alıcı ile süzülür.
  * Klasör raporu: hangi belge aralığının hangi sırtlık ve klasörde olduğu, klasör doluluk (yaprak / sınır) (K-64).
* Görme yetkisi rol kapsamına göredir (K-59 güvenlik kuralları). İptal ve zayi raporu: Belge koçan kullanımı raporunu görenler. Zimmet tutanakları: işlemin tarafları, onaycıları, kapsam yöneticileri, Admin ve Denetmen. Klasör raporu: Klasör İşlemleri'ni görenler. Yetkisiz rapor menüde hiç çizilmez; bir grubun görünen raporu yoksa grup başlığı da çizilmez.

**Gerekçe:** Raporlar işleme göre bulunur, aynı rakam iki raporda tekrar etmez, menü taşmaz.
**Reddedilen:**

* Başlıksız sıralı liste.
* Tek sayfalık rapor merkezi.
* Birim bazlı stok ve Envanter'in ayrı kalması.

**Şema:**

```
Raporlar (alt menü; her raporun ayrı ikonu; maddeler aynı girintiden başlar, uzun ad alt satıra kayar)
 Stok              (grup başlığı, tıklanamaz)
   Birim bazlı stok · Koçan Takip Listesi (K-75) · Stok girişleri · Stok çıkışları
 Kullanım
   Belge koçan kullanımı · İptal ve zayi raporu (yeni)
 Zimmet ve iade
   Alınan zimmetler · İade edilen zimmetler · Zimmet tutanakları (yeni)
 Transfer
   Transfer raporu
 Klasör
   Klasör raporu (yeni)
 Denetim
   Çelişki raporu
 Yetkisiz rapor çizilmez · görünen raporu olmayan grubun başlığı çizilmez

Birim bazlı stok ("Belge ve koçan envanteri" bu rapora katıldı)
 Süzgeçler: Birim [Tüm birimler · bir veya birden çok birim] · Alt birim · Belge türü · Dönem (TD-25 kuralı) · Yön (iç / dış)
 [Belge türü özeti]  [Belge koçan envanteri]
 Sekme 1: Stoğa giriş · Transfer · Depoda zimmetsiz · Stokta · Aktif · Pasif · İptal · Zayi · Kullanılmış yaprak · Kullanım bekleyen yaprak · Anlık stok · Asgari stok · toplam satırı
          birden çok birim / Tüm birimler: birim → belge türü kırılımı · birim ara toplamları · genel toplam · yaprak ve adet aynı toplamda birleşmez
 Sekme 2: Belge koçan envanteri · düzeni K-74'te
 Satıra tıklayınca: ilgili belgenin Koçan Belge Listesi o süzgeçle açılır
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/7ebf7054-bcda-47e3-8304-a2b3b03336e7/5f2d8431-9dc7-4fc1-9024-f263d2b0f917?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC83ZWJmNzA1NC1iY2RhLTQ3ZTMtODMwNC1hMmIzYjAzMzM2ZTcvNWYyZDg0MzEtOWRjNy00ZmMxLTkwMjQtZjI2M2QyYjBmOTE3IiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.7jWNb1yHEAuj9gBwBm1wcSfRVg-4BBANEYkPQZaK67E","alt":"K-73.png"}}</linear-image>

---

### K-74 · Belge koçan envanteri düzeni (04.12.2026)

**04.12.2026 · Belge koçan envanteri düzeni** *(Belge Koçan Yönetimi sohbeti; kaynak soru: tuval düzeltme notu TD-41, Excel örneği ve cevap)*
**Karar:**

* Yeri: Raporlar > Stok > Birim bazlı stok raporunun 2. sekmesi "Belge koçan envanteri". Ayrı bir envanter raporu yoktur (K-73).
* Belge türü başına ayrı tablo; tablo başlığı "Belge Koçan Envanter Raporu – <belge türü>" (ör. Gider Makbuzu).
* Birim seçimi (K-73: tek birim, birden çok birim ya da Tüm birimler): seçilen birimlerin hepsi aynı rapor dökümünde, aynı belge türü tablosu içinde satır olarak yer alır; ilk sütun Birim'dir (tek birim seçiliyse sütun başlığında birim adı yazar, ör. AKDENİZ TEMSİLCİLİĞİ). Birden çok birimde birim ara toplamları ve tablo genel toplamı vardır.
* Satır: teslim alınan her parti (aynı birime aynı işlemle teslim edilen koçan aralığı).
* Sütunlar üç renkli grupta:
  * Teslim alınan (mavi zemin): Birim · Teslim alınan koçan miktarı · Teslim alınan yaprak · Koçan başlangıç–bitiş seri sıra no
  * Kullanılan (turuncu zemin): Kullanılan yaprak · İptal edilen yaprak · Zayi yaprak · Kullanılan başlangıç–bitiş seri sıra no
  * Kullanıma hazır (yeşil zemin): Kullanıma hazır yaprak adedi · Kullanıma hazır başlangıç–bitiş seri sıra no
* Hesap: tüm sayılar ve aralıklar kullanım, iptal ve zayi kayıtlarından sistemce hesaplanır, elle girilmez. Kullanıma hazır = teslim alınan − kullanılan − iptal − zayi. Kullanım atlamalıysa aralık hücresinde birden çok aralık virgülle yazılır (ör. "A103751–A103800, A103811–A103826").
* Grup renkleri yalnız bu tablonun sütun gruplarında kullanılan açık zemin tonlarıdır (K-59 grafik paleti istisnası gibi rapor tablosu istisnası); açık/koyu temada kontrast testli. Excel ve PDF dışa aktarımı aynı düzeni ve renkleri korur.

**Gerekçe:** Kurumun kullandığı envanter düzeni birebir sistemde üretilir; aralıklar ve sayılar kayıtlardan hesaplandığı için tutarlı olur.
**Reddedilen:**

* Envanterin ayrı rapor olarak geri gelmesi.
* Birimlere göre ayrı tablolar.

**Şema:**

```
Raporlar > Stok > Birim bazlı stok > 2. sekme "Belge koçan envanteri"
Belge türü başına ayrı tablo: "Belge Koçan Envanter Raporu – Gider Makbuzu"
Satır = teslim alınan her parti · birden çok birimde: birim ara toplamları + tablo genel toplamı

 Sütun grupları:
 [ TESLİM ALINAN (mavi) ]                                   [ KULLANILAN (turuncu) ]                                        [ KULLANIMA HAZIR (yeşil) ]
 Birim | Koçan miktarı | Yaprak | Koçan başlangıç–bitiş seri sıra no | Kullanılan yaprak | İptal yaprak | Zayi yaprak | Kullanılan başlangıç–bitiş seri sıra no | Hazır yaprak | Hazır başlangıç–bitiş seri sıra no

 Örnek satır (tutarlı):
 AKDENİZ TEMSİLCİLİĞİ | 5 | 250 | A103751–A104000 | 76 | 0 | 0 | A103751–A103826 | 174 | A103827–A104000
   hazır = 250 − 76 − 0 − 0 = 174

Hesap: tüm sayılar ve aralıklar kullanım, iptal ve zayi kayıtlarından sistemce · elle girilmez
Atlamalı kullanımda aralık hücresinde birden çok aralık virgülle: "A103751–A103800, A103811–A103826"
Grup renkleri: yalnız bu tablonun açık zemin tonları (rapor tablosu istisnası) · açık/koyu temada kontrast testli · Excel ve PDF dışa aktarımı aynı düzen ve renkler
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/d3739f5f-d26c-4ede-8b6d-a4a4a41ddfa5/ea8dce85-1a36-45a0-8b4e-719719786e66?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC9kMzczOWY1Zi1kMjZjLTRlZGUtOGI2ZC1hNGE0YTQxZGRmYTUvZWE4ZGNlODUtMWEzNi00NWEwLThiNGUtNzE5NzE5Nzg2ZTY2IiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9._T4hBkPHqaJm00wcPcOHtE_cN1eLWHCYdd_EVViQAOY","alt":"K-74.png"}}</linear-image>

---

### K-75 · Koçan Takip Listesi (04.12.2026)

**04.12.2026 · Koçan Takip Listesi** *(Belge Koçan Yönetimi sohbeti; kaynak soru: tuval düzeltme notu TD-42, Excel örneği ve cevap)*
**Karar:**

* Raporlar > Stok grubunda "Koçan Takip Listesi" bulunur; ayrı bir "Koçan durumu" raporu yoktur, koçan durumuna giden bağlantılar bu raporu açar.
* Belge türüne göre alınır: Belge türü seçimi zorunludur; rapor başlığı "<Belge türü> Takip Listesi" (ör. "Gider Makbuzu Takip Listesi"). Diğer süzgeçler: Birim (K-73 birim seçimi: tek, çoklu, Tüm birimler) · Alt birim · Durum.
* Satır: bir koçan (paketli türlerde bir paket). Sütunlar: [S.No](<http://S.No>) · Başlangıç seri sıra no · Bitiş seri sıra no · Açılmamış (Stokta) · Aktif (Kullanımda) · Pasif (Kullanılmış). Koçanın durumu ilgili sütunda "X" ile işaretlenir; satırda yalnız bir sütun işaretli olur. Birden çok birim seçiliyse Birim sütunu eklenir ve satırlar birim → seri sıra no sırasıyla dizilir.
* Durum sütunları açık zemin tonlarıyla ayrılır: Açılmamış sarı, Aktif yeşil, Pasif turuncu (K-74 rapor tablosu istisnası ile aynı kural; açık/koyu tema kontrast testli). Seri harfi her satırda yazılır.
* Altta sayım satırı: Açılmamış N · Aktif N · Pasif N · Toplam N koçan.
* Durumlar kayıtlardan hesaplanır, elle işaretlenmez. Excel ve PDF dışa aktarımı aynı düzeni ve renkleri korur; satıra tıklayınca koçanın Koçan Belge Listesi kaydı açılır.
* Görme yetkisi: Rol yetkileri tablosuna (K-24) ve rol kapsamına göre.

**Gerekçe:** Kurumun kullandığı takip listesi düzeni sistemde üretilir; aynı koçan durumu iki raporda tekrar etmez.
**Reddedilen:**

* Koçan durumu ile ayrı ayrı iki rapor.
* Belge Stoğu menüsünde ayrı madde.

**Şema:**

```
Raporlar > Stok > Koçan Takip Listesi (ayrı "Koçan durumu" raporu yok)
Belge türü seçimi zorunlu · başlık: "<Belge türü> Takip Listesi" (ör. "Gider Makbuzu Takip Listesi")
Süzgeçler: Birim (tek · çoklu · Tüm birimler) · Alt birim · Durum

 S.No | Başlangıç seri sıra no | Bitiş seri sıra no | Açılmamış (Stokta, sarı) | Aktif (Kullanımda, yeşil) | Pasif (Kullanılmış, turuncu)
 1 · A099801 · A099850 · — · — · X
 2 · A101951 · A102000 · X · — · —
 3 · A103751 · A103800 · — · X · —
 Sayım: Açılmamış 1 · Aktif 1 · Pasif 1 · Toplam 3 koçan

Satır = bir koçan (paketli türlerde bir paket) · satırda yalnız bir sütun işaretli
Birden çok birim: Birim sütunu eklenir · sıra: birim → seri sıra no
Durumlar kayıtlardan hesaplanır · elle işaretlenmez
Durum sütun tonları: açık zemin (rapor tablosu istisnası, K-74) · açık/koyu temada kontrast testli · Excel ve PDF aynı düzen ve renkler
Satıra tıklayınca: koçanın Koçan Belge Listesi kaydı açılır
Görme yetkisi: Rol yetkileri tablosu (K-24) · rol kapsamına göre
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/56b0a5cf-2a3a-441a-b286-9ae5707fbc43/31128d58-5f2a-4730-86bd-b01134bf6398?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC81NmIwYTVjZi0yYTNhLTQ0MWEtYjI4Ni05YWU1NzA3ZmJjNDMvMzExMjhkNTgtNWYyYS00NzMwLTg2YmQtYjAxMTM0YmY2Mzk4IiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.H-jBGJjc_CHbFFILAUTis8GbncZFaD5twdlqjxZcSmE","alt":"K-75.png"}}</linear-image>

---

### K-76 · Çıktı belgeleri ve çıktı düğmeleri: Önizle · Yazdır · PDF · Excel (04.12.2026)

**04.12.2026 · Çıktı belgeleri ve çıktı düğmeleri: Önizle · Yazdır · PDF · Excel** *(Belge Koçan Yönetimi sohbeti; kaynak soru: tuval düzeltme notu TD-43 ve seçenek A)*
**Karar:**

* İşlem belgeleri: Her zimmet / transfer işleminin kendi yazdırılabilir belgesi (tutanağı) tasarlanır; hepsi K-65 ortak kalıbını kullanır (üst bilgi + 1 · Belge / Koçan Yaprakları + 2 · Koçanlar + onay zinciri + imza alanları), forma özgü alanlar üst bilgide. Belgeler: Stok giriş zimmet belgesi · Zimmet verme · İç transfer · Dış transfer · Teslim alma · İç transfer iadesi · Yaprak / koçan iadesi · Dönemlik iade. Her belgenin belge no'su işlem no'sudur.
* Çıktı düğmeleri: İşlem detay ekranlarında ve her raporda sayfa başlığının sağında, simge + yazılı dört ikincil düğme: Önizle (göz) · Yazdır (yazıcı) · PDF (pdf dosyası) · Excel (tablo dosyası). Tüm ekranlarda aynı yer, sıra ve simgeler; 12 rol.
* İşlemlerde: son onay tamamlanana kadar yalnız "Önizle" görünür ve önizlemede belgenin üzerinde "TASLAK – onaylanmadı" filigranı bulunur; son onaydan sonra dört düğme de görünür, filigran kalkar. Yazdır / PDF / Excel düğmeleri onaydan önce hiç çizilmez.
* Raporlarda: dört düğme her zaman görünür; çıktı ekrandaki süzgeç, sıralama ve sekmeye göre alınır; rapor başlığı, süzgeç özeti, alınma tarihi-saati ve alan kişinin unvanı çıktının üst bilgisinde yazar.
* Önizleme penceresi: A4 sayfa görünümü (rapora göre dikey / yatay), sayfa gezinme, yakınlaştırma; pencerenin üstünde Yazdır · PDF · Excel · Kapat düğmeleri. Önizleme, yazdırma ve PDF aynı şablondan üretilir; Excel aynı sütun düzenini ve (K-74/K-75 gibi) renk gruplarını korur.
* Yetki: çıktıyı ekranı görebilen rol alır, yalnız kendi kapsamındaki veriyle (K-59 kuralları). Her çıktı alımı denetim izine yazılır (kim, ne zaman, hangi belge/rapor, hangi süzgeç).

**Gerekçe:** Onaylanan işlemin belgesi ve her rapor aynı yerden, aynı düzenle önizlenir, yazdırılır ve dışa aktarılır.
**Reddedilen:**

* Tek "Çıktı al" açılır menüsü.
* Yalnız simgeli düğmeler.

**Şema:**

```
ÇIKTI ÇUBUĞU (işlem detay ekranları ve her rapor · sayfa başlığının sağında · aynı yer, sıra ve simgeler · 12 rol)
 [ göz Önizle ] [ yazıcı Yazdır ] [ pdf PDF ] [ tablo Excel ]   (simge + yazılı · dört ikincil düğme)
İşlemde  : son onaya kadar yalnız [ Önizle ] · son onaydan sonra dört düğme · Yazdır / PDF / Excel onaydan önce çizilmez
Raporda  : dört düğme her zaman · çıktı = ekrandaki süzgeç + sıralama + sekme

ÖNİZLEME PENCERESİ
 +----------------------------------------------------------------------+
 | Önizleme                    [ Yazdır ] [ PDF ] [ Excel ] [ Kapat ]     |
 +----------------------------------------------------------------------+
 |  A4 sayfa görünümü (rapora göre dikey / yatay)                        |
 |  İşlemde onaydan önce: "TASLAK – onaylanmadı" filigranı belgenin üzerinde |
 |  Üst bilgi (raporda: rapor başlığı · süzgeç özeti · alınma tarihi-saati · |
 |  alan kişinin unvanı)                                                |
 |  ... belge / rapor içeriği ...                                        |
 +----------------------------------------------------------------------+
 |  [ ‹ ]  Sayfa 1 / N  [ › ]                    [ − ]  %100  [ + ]       |
 +----------------------------------------------------------------------+

İşlem belgeleri (K-65 ortak kalıbı: üst bilgi + 1 · Belge / Koçan Yaprakları + 2 · Koçanlar + onay zinciri + imza alanları)
 Stok giriş zimmet belgesi · Zimmet verme · İç transfer · Dış transfer · Teslim alma · İç transfer iadesi · Yaprak / koçan iadesi · Dönemlik iade
 Belge no = işlem no · forma özgü alanlar yalnız üst bilgide
Önizleme, yazdırma ve PDF aynı şablondan · Excel aynı sütun düzeni + renk grupları (K-74/K-75 gibi)
Yetki: çıktıyı ekranı görebilen rol alır · yalnız kendi kapsamındaki veri (K-59) · her çıktı alımı denetim izine: kim · ne zaman · hangi belge/rapor · hangi süzgeç
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/5e4f8102-af58-47c2-a10a-09668b11e4ef/2d62ce34-44a3-4fb5-994c-44080a8b53ec?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC81ZTRmODEwMi1hZjU4LTQ3YzItYTEwYS0wOTY2OGIxMWU0ZWYvMmQ2MmNlMzQtNDRhMy00ZmI1LTk5NGMtNDQwODBhOGI1M2VjIiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.5Ewy8OH-JiB39ePjfnGd0Ho8dHCJWfKQrNkrVSWIWp0","alt":"K-76.png"}}</linear-image>

---

### K-77 · Çıktılarda kurum logosu ve tarih-saat (04.12.2026)

**04.12.2026 · Çıktılarda kurum logosu ve tarih-saat** *(Belge Koçan Yönetimi sohbeti; kaynak soru: proje sahibinin çıktı notu)*
**Karar:**

* Tüm çıktılarda (K-76: 8 işlem belgesi ve tüm raporlar; önizleme, yazdırma, PDF ve Excel) üst bilgide sol üstte Deniz Feneri Derneği logosu bulunur.
* Logo, Ayarlar > Kurum bilgileri > Kurum logosu alanına Admin tarafından yüklenen dosyadan gelir (SVG ya da PNG); tüm çıktılar bu tek dosyayı kullanır. Logo dosyası kurumdan beklenir (bekleyen kalem).
* Tüm çıktılarda alınma tarihi ve saati yazar (GG.AA.YYYY SS:DD, yerel saat): raporlarda üst bilgide "Rapor tarihi", işlem belgelerinde üst bilgide "Belge çıktı tarihi" (işlem tarihi ve onay tarihleri ayrıca yer alır); her sayfanın altında "Sayfa N / M · <tarih-saat>".

**Gerekçe:** Çıktılar kurum kimliğini taşır ve hangi ana ait olduğu her sayfada belli olur.
**Reddedilen:** —
**Şema:**

```
ÇIKTI ÜST BİLGİSİ (8 işlem belgesi + tüm raporlar · önizleme, yazdırma, PDF, Excel)
 +----------------------------------------------------------+
 | [Deniz Feneri Derneği logosu]   <rapor / belge başlığı>   |
 |                                 Rapor tarihi: GG.AA.YYYY SS:DD      (raporlarda)
 |                                 Belge çıktı tarihi: GG.AA.YYYY SS:DD  (işlem belgelerinde; işlem ve onay tarihleri ayrıca)
 |  ... içerik ...                                          |
 | Sayfa N / M · GG.AA.YYYY SS:DD            (her sayfanın altında)
 +----------------------------------------------------------+
Logo: Ayarlar > Kurum bilgileri > Kurum logosu (Admin yükler · SVG ya da PNG) · tüm çıktılar bu tek dosyayı kullanır
Logo dosyası kurumdan beklenir (bekleyen kalem)
Tarih-saat: GG.AA.YYYY SS:DD · yerel saat
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/73483c4f-dc2d-40ae-8955-b22f6392d9e4/45a00013-75b5-4cc8-9476-047bd1babcef?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC83MzQ4M2M0Zi1kYzJkLTQwYWUtODk1NS1iMjJmNjM5MmQ5ZTQvNDVhMDAwMTMtNzViNS00Y2M4LTk0NzYtMDQ3YmQxYmFiY2VmIiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.opCrwGf-_7fEEWS8MLAmR8ljy5x5Q4YQ3-Nt4W-pLSs","alt":"K-77.png"}}</linear-image>

---

### K-78 · Onayda talep miktarı artırılabilir (04.12.2026)

**04.12.2026 · Onayda talep miktarı artırılabilir** *(Belge Koçan Yönetimi sohbeti; kaynak soru: ER gözden geçirme Adım 2 — "Onaylayan kişi miktarı azaltabilir ve arttırabilir." Koşul sorusuna cevap: "C · Artırabilir, koşulsuz")*
**Karar:**

* Talep onayında onaylayan kişi kalem miktarını azaltabilir ve artırabilir; artırmada koşul, gerekçe ya da üst sınır yoktur.
* Onaylanan miktar talep edilen miktarı geçebilir. ER'de bky_request_item tablosunda yalnız `approved_quantity >= 0` kısıtı vardır; `approved_quantity <= quantity` kısıtı yoktur.
* Transferde üst sınır onaylanan miktardır (E2 aynen); artırılan miktar da bu sınıra dahildir.

**Gerekçe:** Onaycı ihtiyacı talep edenden daha iyi görebilir; miktar onayda iki yönde düzeltilebilir.
**Reddedilen:**

* Artırmada gerekçe zorunlu (A).
* Depodaki stok kadar artırma (B).
* Yalnız azaltma.

**Şema:**

```
TALEP ONAYINDA MİKTAR (E104)
 Talep eden kalem miktarını girer          : quantity
 Onaylayan kişi kalem miktarını             : azaltabilir ve artırabilir (koşul, gerekçe ya da üst sınır YOK)
 Kayıt                                     : approved_quantity
 Kısıt                                     : approved_quantity >= 0   (approved_quantity <= quantity KALKTI)
 Transfer üst sınırı                       : onaylanan miktar (E2) · artırılan miktar da bu sınıra dahildir
 Onaylanan miktar talep edileni geçebilir (üst sınır yok)
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/50ff0655-cc21-4c9f-adf0-7246e47e953f/7ce6c186-a320-430b-ab62-fb806d481515?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC81MGZmMDY1NS1jYzIxLTRjOWYtYWRmMC03MjQ2ZTQ3ZTk1M2YvN2NlNmMxODYtYTMyMC00MzBiLWFiNjItZmI4MDZkNDgxNTE1IiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.3Sgc5IiazBhSMgbFPaYDBdoiJUm3HERm9UErYjvoyqA","alt":"K-78.png"}}</linear-image>

---

### K-79 · Birden çok birimde görevli personel: Aktif birim seçici (04.12.2026)

**04.12.2026 · Birden çok birimde görevli personel: Aktif birim seçici** *(Belge Koçan Yönetimi sohbeti; kaynak soru: ER gözden geçirme Adım 2 — "Bir birim yalnız kullandığı belge türlerini talep edebilir. Fakat birden fazla birimde ortak çalışma yapan personel için bu kurala yeni bir kural yazmamız gerekli." Cevap: "A · Aktif birim seçiciyle")*
**Karar:**

* "Bir birim yalnız kullandığı belge türlerini talep edebilir" kuralı aynen kalır.
* Birden çok birimde rol ataması olan personelde üst çubuktaki Aktif birim seçici açılır liste olur; listede yalnız kişinin rol ataması olan birimler (bky_person_role.org_unit_id) bulunur. Tek birimde rolü olan personelde seçici sabit kalır (E29 aynen).
* Talep, seçili Aktif birim adına açılır; Yeni talep formundaki Birim alanı Aktif birimden gelir ve salt okunurdur (E86 aynen); belge türü listesi o birimin kullandığı belgelerden gelir.
* Seçilen birim tüm ekranlarda geçerlidir (listeler, Görevlerim, zimmet ve kullanım kayıtları o birim kapsamında görünür).
* ER: yeni tablo gerekmez; birden çok birim, bky_person_role kayıtlarından türetilir. bky_person.org_unit_id görev yeri olarak kalır ve seçicinin başlangıç değeridir.

**Gerekçe:** E86 ve üst çubuk kuralı bozulmadan, birden çok birimde çalışan kişi doğru birim adına talep açar.
**Reddedilen:**

* Talep formunda birim seçimi (B; E86 değişirdi).
* Tüm birimlerin belgelerinin tek listede birleşmesi (C).

**Şema:**

```
ÜST ÇUBUK AKTİF BİRİM SEÇİCİ (E105)
 Tek birimde rolü olan personel            : seçici sabit (E29 aynen)
 Birden çok birimde rol ataması olan personel : seçici açılır liste
     liste = yalnız kişinin rol ataması olan birimler (bky_person_role.org_unit_id)
     başlangıç değeri = bky_person.org_unit_id (görev yeri)
 Talep                                     : seçili Aktif birim adına açılır
 Yeni talep > Birim alanı                  : Aktif birimden gelir, salt okunur (E86 aynen)
 Belge türü listesi                        : o birimin kullandığı belgeler
 Seçilen birim                             : tüm ekranlarda geçerli (listeler, Görevlerim, zimmet ve kullanım kayıtları)
 Kural                                     : "Bir birim yalnız kullandığı belge türlerini talep edebilir" aynen kalır
 ER                                        : yeni tablo yok · birimler bky_person_role kayıtlarından türetilir
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/c6ffc3bf-dfe8-4cc9-b26b-c5b60b36eb30/b9dff02b-eb94-4401-b54b-c3fb9931d0ef?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC9jNmZmYzNiZi1kZmU4LTRjYzktYjI2Yi1jNWI2MGIzNmViMzAvYjlkZmYwMmItZWI5NC00NDAxLWI1NGItYzNmYjk5MzFkMGVmIiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9._kGtFDpbYvGxUb5Irclk0s9kG_D6pPmmdB8T_dhJ_A0","alt":"K-79.png"}}</linear-image>

---

### K-80 · Çelişki tarama saati ve sıklığı Ayarlar'dan değiştirilir (04.12.2026)

**04.12.2026 · Çelişki tarama saati ve sıklığı Ayarlar'dan değiştirilir** *(Belge Koçan Yönetimi sohbeti; kaynak soru: ER gözden geçirme Adım 4 — "Sistem her gün saat 18:00'de tarama yapar. Yazım hatalarını (küçük harf, boşluk, eksik seri harfi) ve tarih uyuşmazlıklarını bulur, admin bu süreyi veya saati ayarlardan değiştirebilir.")*
**Karar:**

* Çelişki taraması varsayılan olarak her gün saat 18:00'de çalışır; yazım hatalarını (küçük harf, boşluk, eksik seri harfi) ve tarih uyuşmazlıklarını bulur (K-18, K-20 aynen).
* Admin tarama saatini ve tarama sıklığını (süresini) Ayarlar'dan değiştirebilir; değişiklik bir sonraki taramadan geçerli olur ve denetim izine yazılır.
* ER: bky_setting'e iki anahtar eklenir: conflict_scan_time (varsayılan 18:00) ve conflict_scan_interval (varsayılan her gün); Celery zamanlayıcısı bu değerleri okur. Yeni tablo yoktur.

**Gerekçe:** Tarama zamanı kurumun çalışma düzenine göre ayarlanabilir.
**Reddedilen:**

* Sabit tarama saati ve sıklığı.

**Şema:**

```
ÇELİŞKİ TARAMASI AYARI (E106)
 Varsayılan        : her gün saat 18:00 (K-18, K-20 aynen)
 Kapsam            : yazım hataları (küçük harf, boşluk, eksik seri harfi) ve tarih uyuşmazlıkları
 Değiştiren        : Admin · Ayarlar'dan tarama saati ve tarama sıklığı (süresi)
 Geçerlilik        : bir sonraki taramadan itibaren · değişiklik denetim izine yazılır
 ER                : bky_setting · conflict_scan_time (varsayılan 18:00)
                     bky_setting · conflict_scan_interval (varsayılan her gün)
                     Celery zamanlayıcısı bu değerleri okur · yeni tablo yok
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/661eab3a-a201-4d7f-8862-3861fd21a9f8/9df677c7-a4ec-4e7d-bba1-2ac0d0afa01d?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC82NjFlYWIzYS1hMjAxLTRkN2YtODg2Mi0zODYxZmQyMWE5ZjgvOWRmNjc3YzctYTRlYy00ZTdkLWJiYTEtMmFjMGQwYWZhMDFkIiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.J1FHMhOWDy7dY0_3NkbwUO0hxL0Qy5nsA8fqYjEAsdg","alt":"K-80.png"}}</linear-image>

---

### K-81 · Bildirim arşiv süresi Ayarlar'dan değiştirilir (04.12.2026)

**04.12.2026 · Bildirim arşiv süresi Ayarlar'dan değiştirilir** *(Belge Koçan Yönetimi sohbeti; kaynak soru: ER gözden geçirme Adım 5 — "Bildirimler silinmez, 12 ay sonra arşive alınır. (bu ayar admin tarafından değiştirilebilir.")*
**Karar:**

* Bildirimler silinmez; varsayılan olarak 12 ay sonra arşive alınır (AS-40 aynen).
* Arşive alma süresini Admin Ayarlar'dan değiştirebilir; değişiklik denetim izine yazılır.
* ER: bky_setting'e notification_archive_months anahtarı eklenir (varsayılan 12). Yeni tablo yoktur.

**Gerekçe:** Bildirimlerin ne kadar süre açık listede kalacağı kurumun ihtiyacına göre ayarlanır.
**Reddedilen:**

* Sabit 12 ay.

**Şema:**

```
BİLDİRİM ARŞİV SÜRESİ (E107)
 Bildirimler       : silinmez · varsayılan olarak 12 ay sonra arşive alınır (AS-40 aynen)
 Değiştiren        : Admin · Ayarlar'dan arşive alma süresi
 Denetim           : değişiklik denetim izine yazılır
 ER                : bky_setting · notification_archive_months (varsayılan 12) · yeni tablo yok
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/67c09cac-d31e-4ca7-a371-1c17ee83d783/8b5689f4-fb4f-44a7-85cc-bff0f5d0e857?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC82N2MwOWNhYy1kMzFlLTRjYTctYTM3MS0xYzE3ZWU4M2Q3ODMvOGI1Njg5ZjQtZmI0Zi00NGE3LTg1Y2MtYmZmMGY1ZDBlODU3IiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.cUW_OQiPAALXaimzBzUwQgNXd0k3FaiT0eVUeTU03FQ","alt":"K-81.png"}}</linear-image>

---

### K-82 · Temsilcilikten dış transfer gönderme onayı (05.12.2026)

**05.12.2026 · Temsilcilikten dış transfer gönderme onayı** *(Belge Koçan Yönetimi sohbeti; kaynak soru: transfer şemaları, Eksik kural 1 — "Temsilcilik başka bir şubeye ya da temsilciliğe dış transfer gönderirken onay zinciri ne olsun?" Cevap: "Belge Sorumlusu → Temsilci")*
**Karar:**

* Temsilcilik başka bir şubeye ya da temsilciliğe dış transfer gönderirken Belge Sorumlusu transferi hazırlar, Temsilci onaylar ve "Transfer et" ile gönderir.
* K-49 "Varsayılan onay akışları" tablosunda Temsilcilik × "Dış transfer giderse": Belge Sorumlusu → Temsilci.
* Hazırlama yetkisi E20 aynen; alıcı tarafta teslim alma K-14 / E66 aynen (alıcının depo sorumlusu sayar, 1. onay; yöneticisi 2. onay).
* ER: yeni tablo yok; varsayılan onay akışı tanımına eklenir; Admin akışı Tanımlar'dan değiştirebilir (K-28).

**Gerekçe:** GM ve şubedeki "depo sorumlusu hazırlar, yönetici onaylar" deseniyle aynı.
**Reddedilen:**

* Yalnız Belge Sorumlusu (onaysız gönderim).

**Şema:**

```
TEMSİLCİLİKTEN DIŞ TRANSFER GÖNDERME (E109)
 Ne zaman          : temsilcilik başka bir şubeye ya da temsilciliğe dış transfer gönderir
 Hazırlar          : Belge Sorumlusu (E20 aynen)
 Onaylar           : Temsilci → Transfer et
 Tablo             : Temsilcilik × "Dış transfer giderse" = Belge Sorumlusu → Temsilci
 Alıcı             : depo sorumlusu sayar (1. onay) → yöneticisi 2. onay (E66 aynen)
 ER                : yeni tablo yok · varsayılan onay akışına eklenir (Admin değiştirebilir, K-28)
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/a993d95a-e342-4a9e-9f3c-7214057bdf56/e7efdfff-4308-4c5a-ba6d-276517240f92?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC9hOTkzZDk1YS1lMzQyLTRhOWUtOWYzYy03MjE0MDU3YmRmNTYvZTdlZmRmZmYtNDMwOC00YzVhLWJhNmQtMjc2NTE3MjQwZjkyIiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.1XDyTw_SJ0_YqiECYztyv3zJm35MgF84tjHTM67bpuA","alt":"K-82.png"}}</linear-image>

---

### K-83 · Şube ve temsilcilik arası talep onay zinciri (05.12.2026)

**05.12.2026 · Şube ve temsilcilik arası talep onay zinciri** *(Belge Koçan Yönetimi sohbeti; kaynak soru: transfer şemaları, Eksik kural 2 — "Şube ya da temsilcilik başka bir şubeden veya temsilcilikten belge talep ettiğinde talep hangi onaylardan geçsin?" Cevap: "Talep eden yönetici → veren depo sorumlusu → veren yönetici")*
**Karar:**

* Şube ya da temsilcilik başka bir şubeden veya temsilcilikten belge talep ettiğinde talep şu sırayla onaylanır: talep eden birimin yöneticisi (Temsilci; şubede Şube birim müdürü, tanımsızsa Şube Müdürü) → veren birimin depo sorumlusu (Şube Belge Yöneticisi / Belge Sorumlusu) → veren birimin yöneticisi (Şube birim müdürü, tanımsızsa Şube Müdürü / Temsilci).
* Talebi, GM'den talepte olduğu gibi talep eden birimin depo sorumlusu açar (Şube Belge Yöneticisi / Belge Sorumlusu).
* Onaydan sonra veren birim dış transferi gönderir: şubede Şube Belge Yöneticisi → Şube birim müdürü; temsilcilikte Belge Sorumlusu → Temsilci (K-82). Alıcı K-14 / E66 ile teslim alır. Onayda miktar azaltılabilir ya da artırılabilir (K-78 aynen).
* K-49 "Varsayılan onay akışları" tablosuna "Talep başka şubeden / temsilcilikten" satırı eklenir.
* ER: yeni tablo yok; varsayılan onay akışı tanımına eklenir; Admin Tanımlar'dan değiştirebilir (K-28).

**Gerekçe:** GM'den talep deseniyle aynı: önce talep eden yönetici, sonra veren birimin depo sorumlusu ve yöneticisi.
**Reddedilen:**

* Talep eden yönetici → veren yönetici (veren depo sorumlusu onayı olmadan).

**Şema:**

```
ŞUBE VE TEMSİLCİLİK ARASI TALEP (E110)
 Talebi açar       : talep eden birimin depo sorumlusu (Şube Belge Yöneticisi / Belge Sorumlusu)
 1. onay           : talep eden birimin yöneticisi
                     (Temsilci · Şube birim müdürü, tanımsızsa Şube Müdürü)
 2. onay           : veren birimin depo sorumlusu (Şube Belge Yöneticisi / Belge Sorumlusu)
 Son onay          : veren birimin yöneticisi
                     (Şube birim müdürü, tanımsızsa Şube Müdürü · Temsilci)
 Miktar            : onayda azaltılabilir ya da artırılabilir (E104 aynen)
 Sonra             : veren birim dış transferi gönderir
                     şube: Şube Belge Yöneticisi → Şube birim müdürü
                     temsilcilik: Belge Sorumlusu → Temsilci (E109)
                     alıcı E66 ile teslim alır
 Tablo             : yeni satır "Talep başka şubeden / temsilcilikten"
 ER                : yeni tablo yok · varsayılan onay akışına eklenir (Admin değiştirebilir, K-28)
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/e4c793ad-5984-4b3c-beee-1c9466d76934/f1dcd90d-3bb2-4f25-b4bf-8a02a7182668?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC9lNGM3OTNhZC01OTg0LTRiM2MtYmVlZS0xYzk0NjZkNzY5MzQvZjFkY2Q5MGQtM2JiMi00ZjI1LWI0YmYtOGEwMmE3MTgyNjY4IiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.Oorw5aMy9532LSH4UnqRu0AwvpzhPH183diAzYur-hw","alt":"K-83.png"}}</linear-image>

---

### K-84 · Kapsam Dokümanının başında onay ve transfer senaryo şemaları (05.12.2026)

**05.12.2026 · Kapsam Dokümanının başında onay ve transfer senaryo şemaları** *(Belge Koçan Yönetimi sohbeti; kaynak: "sayfanın en başında onay akış diyaframı olarak temsilcilik şube ve genel merkez olarak tasarla. renkli olsun. önce bana göster onayladığımda Proje Kapsam Dökümanına eklersin"; "Bs değil Belge Sorumlusu olarak açalım. BY de belge yöneticisi olarak açalım ... senaryolu olarak göster"; "İÇ transfer dış transfer dış transfer iade iç transfer iade hepsini detaylandır". Cevaplar: "Onaylıyorum, ekle"; Çelişki: "Onaylı kural kalsın"; transfer şemaları: "Doğru, ekle"; onuncu şema: "Doğru, ekle")*
**Karar:**

* Kapsam Dokümanının en başına Genel Merkez, Şube ve Temsilcilik ayrı renkte gösterilen senaryo şemaları eklenir: (1) GM stok girişi ve talepsiz iç transfer; (2) GM alt birimin talebi; (3) Temsilcilik alt birimin talebi, stokta var ya da yok; (4) Şube stok girişi ve talepsiz iç transfer; (5) Şube alt birimin talebi, stokta var ya da yok; (6) İç transfer (zimmet verme); (7) İç transfer iadesi; (8) GM'den şube veya temsilciliğe dış transfer; (9) Şube veya temsilcilikten GM'ye dış transfer iadesi; (10) Şube ve temsilcilik arasında dış transfer ve iadesi (K-82, K-83).
* Şemalarda rol adları kısaltmasız yazılır (Belge Sorumlusu, Belge Yöneticisi).
* Şemalar onaylı kurallara göre çizilir: alt birimin talebi ve birimin GM'den talebi iki ayrı taleptir; Temsilci ve Şube birim müdürü onayı korunur.

**Gerekçe:** Onay ve transfer akışı belgeyi açan kişiye ilk bakışta görünür.
**Reddedilen:**

* Üç sütunlu özet şema ("Değişiklik var").
* BS / BY kısaltmaları.
* Alt birim talebinden GM onayına giden tek talep zinciri.

**Şema:**

```
KAPSAM DOKÜMANININ BAŞINDA SENARYO ŞEMALARI (E111)
 Yer               : Kapsam Dokümanının en başı · GM, Şube, Temsilcilik ayrı renkte
 Şemalar           : 1 GM stok girişi ve talepsiz iç transfer
                     2 GM alt birimin talebi
                     3 Temsilcilik alt birimin talebi (stokta var / yok)
                     4 Şube stok girişi ve talepsiz iç transfer
                     5 Şube alt birimin talebi (stokta var / yok)
                     6 İç transfer (zimmet verme)
                     7 İç transfer iadesi
                     8 GM'den şube veya temsilciliğe dış transfer
                     9 Şube veya temsilcilikten GM'ye dış transfer iadesi
                    10 Şube ve temsilcilik arası dış transfer ve iadesi
 Yazım             : rol adları kısaltmasız (Belge Sorumlusu, Belge Yöneticisi)
 Kural             : alt birim talebi ve GM'den talep iki ayrı talep · Temsilci ve
                     Şube birim müdürü onayı korunur (onaylı kural)
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/95647445-183e-4b49-836f-712450d26315/0dd95df4-6c36-482e-b897-f87a0eb44363?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC85NTY0NzQ0NS0xODNlLTRiNDktODM2Zi03MTI0NTBkMjYzMTUvMGRkOTVkZjQtNmMzNi00ODJlLWI4OTctZjg3YTBlYjQ0MzYzIiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.eKtpZ0JLimaRNAVZ8UVLks1UPHMubcEPPxHClXLnYZ4","alt":"K-84.png"}}</linear-image>

---

### K-85 · Mali belgeler: kurum teyidi (06.12.2026)

**06.12.2026 · Mali belgeler: kurum teyidi** *(Belge Koçan Yönetimi sohbeti; kaynak: kurumdan beklenen "Mali belgeler" ifadesinin teyidi. Proje sahibi: "Mali belgeler : Gider Makbuzu, Gider Pusulası Gider Makbuzu A4 Dernek gelirleri alındı belgesi")*
**Karar:**

* "Mali belgeler" şu dört belgedir: Gider Makbuzu, Gider Pusulası, Gider Makbuzu A4, Dernek Gelirleri Alındı Belgesi. Dördünün sahibi Muhasebe ve Finans Müdürlüğüdür (K-02 aynen).
* "Mali belgeler" ifadesinin geçtiği her yer (talep gruplama K-08, iade kuralları K-35 ve metinler) bu dört belgeyi kapsar; Lojistik belgeleri Ayni Yardım Teslim Belgesi ve Ayni Bağış Alındı Belgesidir.
* "Mali belgeler" ifadesi için kurum teyidi bekleyen kayıt kapanır. "Mali İşler ve Finans Uzmanı" unvanı için teyit beklenmeye devam eder.

**Gerekçe:** Kurum teyidi; K-02'deki belge sahipliğiyle aynı.
**Reddedilen:** —
**Şema:**

```
MALİ BELGELER (kurum teyidi, 06.12.2026)
 Mali belgeler     : Gider Makbuzu · Gider Pusulası · Gider Makbuzu A4 · Dernek Gelirleri Alındı Belgesi
 Sahibi            : Muhasebe ve Finans Müdürlüğü (K-02 aynen)
 Kullanıldığı yer  : talep gruplama (K-08) · iade kuralları (K-35) · metinlerde "Mali belgeler"
 Lojistik belgeleri: Ayni Yardım Teslim Belgesi · Ayni Bağış Alındı Belgesi
 Açık kalan        : "Mali İşler ve Finans Uzmanı" unvanı (kurum teyidi bekleniyor)
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/890ce332-4105-4c40-a29e-35e6f15aaeb3/cf293b96-e657-4db4-b969-36af74ef83c9?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC84OTBjZTMzMi00MTA1LTRjNDAtYTI5ZS0zNWU2ZjE1YWFlYjMvY2YyOTNiOTYtZTY1Ny00ZGI0LWI5NjktMzZhZjc0ZWY4M2M5IiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.QZNVRSpsM1uhntYNugh6Ye2QjqgmxOXphB_hTRbqlUQ","alt":"K-85.png"}}</linear-image>

---

### K-86 · Tuvalde örnek kişi adları: Japon adı ve unvan (06.12.2026)

**06.12.2026 · Tuvalde örnek kişi adları: Japon adı ve unvan** *(Belge Koçan Yönetimi sohbeti; kaynak: "Yardım Hizmetleri Müdürlüğü ve Lojistik Geçici Mağaza personeli : bunlara kvkk na göre sorun olmaması için hepsine japon ismi soyisimi ver" ve "Tüm isimleri bence farklı yapalım. tek tek uğraşmayalım. daha önce yazılanları da Japanca olarak yapalım mı . Ama isimlerin yanında ünvan da yazılmalı ki bilinebilsin"; sorular: ad listesi → "Onaylıyorum, uygula"; görünüm → "Ad üstte, unvan alt satırda gri"; kişi sayısı → "Müdür + 2 uzman; Geçici Mağaza 2 kişi"; zamanlama → "K-82/K-83 tuval işiyle birlikte, şimdi")*
**Karar:**

* KVKK nedeniyle tuvaldeki tüm örnek kişiler Japon adı ve soyadı taşır; daha önce yazılan Türkçe adlar da değişir. Tuvalde gerçek kişi adı kalmaz.
* Her adın yanında unvan yazılır: ad üst satırda, unvan alt satırda küçük gri yazıyla. Unvan rol ve birim adından oluşur; yeni unvan uydurulmaz; kurum teyidi bekleyen "Mali İşler ve Finans Uzmanı" kullanılmaz.
* Kişiler: 1 Haruto Tanaka — Muhasebe ve Finans Belge Yöneticisi; 2 Kenji Watanabe — Lojistik ve Dağıtım Belge Yöneticisi; 3 Hiroshi Yamamoto — Muhasebe ve Finans Müdürü; 4 Takeshi Nakamura — Lojistik ve Dağıtım Müdürü; 5 Daiki Kobayashi — Bağışçı İlişkileri Müdürü; 6 Sota Suzuki — Muhasebe ve Finans Personeli; 7 Yui Sato — Lojistik ve Dağıtım · Sabit Mağaza Personeli; 8 Aoi Ito — Alt Birim Personeli (Akdeniz Temsilciliği Sabit Mağaza · İstanbul Şube Yardım Hizmetleri; K-79); 9 Ryo Kato — Yardım Hizmetleri Müdürü; 10 Mei Yoshida — Yardım Hizmetleri Uzmanı; 11 Riku Yamada — Yardım Hizmetleri Uzmanı; 12 Hana Sasaki — Lojistik ve Dağıtım · Geçici Mağaza Personeli; 13 Yuto Matsumoto — Lojistik ve Dağıtım · Geçici Mağaza Personeli; 14 Sakura Inoue — İstanbul Şube · Sabit Mağaza Personeli; 15 Ren Kimura — Akdeniz Temsilciliği · Sabit Mağaza Personeli; 16 Akira Hayashi — Denetmen; 17 Naoki Shimizu — Admin; 18 Emi Yamaguchi — İstanbul Şube Belge Yöneticisi; 19 Kazuki Mori — İstanbul Şube Müdürü; 20 Yuna Ikeda — İstanbul Şube Birim Müdürü; 21 Kaito Hashimoto — Akdeniz Temsilciliği Belge Sorumlusu; 22 Rina Ishikawa — Akdeniz Temsilcisi; 23 Takumi Ogawa — Bağışçı İlişkileri Uzmanı.
* Tuvalde Yui Sato her yerde Lojistik ve Dağıtım · Sabit Mağaza personelidir (K-56 varsayılanı); Çelişki raporundaki "Muhasebe ve Finans Müdürlüğü birim sorumlusu" ifadesi buna göre düzeltilir. "Örnek sorumlu 3" ve "Örnek sorumlu 4" yerine 14 ve 15 yazılır.
* Adlar ve kurum logosu (K-77) tuvale K-82 / K-83 tuval işiyle aynı yayında işlenir. Gerçek sistemde kişi–rol atamaları YOP'tan gelir (K-50 aynen).

**Gerekçe:** KVKK: tuvalde gerçek kişi adı bulunmaz; unvan adı tanımayan okuyucuya rolü gösterir.
**Reddedilen:**

* Adı proje sahibinin tek tek vermesi.
* Yalnız iki gruba Japon adı verilmesi (Türkçe ve Japonca adların karışık kalması).
* Ad ve unvanın tek satırda yazılması.

**Şema:**

```
ÖRNEK KİŞİ ADLARI (tuval örnek verisi · KVKK)
 Kural        : tuvaldeki tüm örnek kişiler Japon adı-soyadı taşır; gerçek kişi adı kalmaz
 Unvan        : adın altında küçük gri satır (rol + birim; yeni unvan uydurulmaz)
 Kişiler (23) : 1 Haruto Tanaka · 2 Kenji Watanabe · 3 Hiroshi Yamamoto · 4 Takeshi Nakamura · 5 Daiki Kobayashi
                6 Sota Suzuki · 7 Yui Sato · 8 Aoi Ito · 9 Ryo Kato · 10 Mei Yoshida · 11 Riku Yamada
                12 Hana Sasaki · 13 Yuto Matsumoto · 14 Sakura Inoue · 15 Ren Kimura · 16 Akira Hayashi
                17 Naoki Shimizu · 18 Emi Yamaguchi · 19 Kazuki Mori · 20 Yuna Ikeda · 21 Kaito Hashimoto
                22 Rina Ishikawa · 23 Takumi Ogawa (unvanlar Karar maddesinde)
 Tuvale işleme: K-82 / K-83 tuval işi ve kurum logosu (K-77) ile aynı yayında
 Gerçek sistem: kişi–rol atamaları YOP'tan gelir (K-50 aynen)
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/b9d7448b-4a4f-44e1-9a6e-802c76f50f00/835d262f-446d-4ab9-8850-440f53238341?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC9iOWQ3NDQ4Yi00YTRmLTQ0ZTEtOWE2ZS04MDJjNzZmNTBmMDAvODM1ZDI2MmYtNDQ2ZC00YWI5LTg4NTAtNDQwZjUzMjM4MzQxIiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.zYRE11lTQJbwk5u4zwofD_Dpao-_PsfO8vZyu9qT_T8","alt":"K-86.png"}}</linear-image>

---

### K-87 · Dernek Gelirleri Alındı Belgesi: 3 nüsha (06.12.2026)

**06.12.2026 · Dernek Gelirleri Alındı Belgesi: 3 nüsha** *(Belge Koçan Yönetimi sohbeti; kaynak: "1 güncelleme: Dernek Gelirleri Alındı Belgesi 3 nüsha. birisi müşteriye verilen, ikinci nüsha kopartılarak işlem gören 3. nüshası koçan dibi."; sorular: çelişki → "Evet, 3 nüsha olarak güncelle"; cilt → "50 belge (3 nüshayla 150 sayfa)"; 2. nüsha → "Muhasebe ve Finans'a gönderilir"; iade → "Koçan dibi (3. nüsha) koçanla iade edilir")*
**Karar:**

* Dernek Gelirleri Alındı Belgesi üç nüshalıdır: 1. nüsha bağışçıya (müşteriye) verilir; 2. nüsha koparılır, işlem görür ve Muhasebe ve Finans'a gönderilir; 3. nüsha koçan dibidir, koçanda kalır.
* Bir ciltte 50 belge vardır (3 nüshayla 150 sayfa); numara aralığı 50'şerdir; sayım birimi Koçandır.
* Koçan bitince koçan dibi (3. nüsha) koçanla birlikte iade edilir; iade işleyişi K-35 aynen.
* K-02 tablosunda bu belgenin biçimi "Cilt: 50 belge × 3 nüsha" olarak düzeltildi. Sahibi (Muhasebe ve Finans Müdürlüğü) ve kullanan birim (Bağışçı İlişkileri) değişmez.
* Tuvalde bu belgenin biçim ve yaprak bilgisi bu kurala göre düzeltilir.

**Gerekçe:** Belgenin gerçek baskı biçimi (proje sahibi bilgisi).
**Reddedilen:**

* K-02'deki 2 nüsha (50 asıl + 50 koçan yaprağı) kaydının korunması.

**Şema:**

```
DERNEK GELİRLERİ ALINDI BELGESİ: 3 NÜSHA
 Cilt          : 50 belge × 3 nüsha = 150 sayfa · numara aralığı 50'şer · sayım birimi Koçan
 1. nüsha      : bağışçıya verilir
 2. nüsha      : koparılır, işlem görür → Muhasebe ve Finans'a gönderilir
 3. nüsha      : koçan dibi · koçanda kalır
 Koçan bitince : koçan dibi (3. nüsha) koçanla birlikte iade edilir (K-35 iade işleyişi aynen)
 Değişmeyen    : sahibi Muhasebe ve Finans Müdürlüğü · kullanan Bağışçı İlişkileri (K-02)
 Tuval         : Dernek Gelirleri Alındı Belgesi biçim ve yaprak bilgisi bu kurala göre düzeltilir
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/35f23897-9015-4c6c-b32b-75791430eae9/61e6e408-7d7b-476c-aceb-6cc69b6c2703?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC8zNWYyMzg5Ny05MDE1LTRjNmMtYjMyYi03NTc5MTQzMGVhZTkvNjFlNmU0MDgtN2Q3Yi00NzZjLWFjZWItNmNjNjliNmMyNzAzIiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.rMXxtAKQlpCBbcxqYs_FyFORXecOUpzOYrm3bEd8PlM","alt":"K-87.png"}}</linear-image>

---

### K-88 · Ayarlar ve Tanımlar > Formlar: çıktı belgelerinin tasarımı (06.12.2026)

**06.12.2026 · Ayarlar ve Tanımlar > Formlar: çıktı belgelerinin tasarımı** *(Belge Koçan Yönetimi sohbeti; kaynak: "yeni bir fonksiyon : Ayarlar menüsü altında olacak. Önizleme yaptığım tüm belgelerin yani çıktısını alabileceğim tüm belgelerin tasarımını dayapabileceğim menü hazırla . formlar olarak adlandır. hangileri varsa alt alta sıralansın. istediğimi seçerek tarasmı yapabileyim. üzerindeki veriler istediğim şekilde hareket ettirebileyim. +Ekle butonu olsun. form üzerine ilave bi veri koymak isteğimde seçenekler arasından alabileyim ve tarasmıa eklenebilsin." ve "modülde kullanılacak yanı yazıcıdan çıkartılabilecek tüm formların tasarımlarını Ayarlar ve Tanımlar bölümüne kolayalım. formlar diye bir menü olsun. üzreinde istediğimiz değişikliği yapabileceğimiz şekilde olacak. sürükle bırak şeklinde .ayrıca istediğimiz veriyi ekleyebilceğimiz bir ekle butonu olsun."; sorular: kapsam → "8 işlem belgesi, Klasör sırtlığı, Rapor üst ve alt bilgisi, Her raporun tam tasarımı, Ayrıca önizleme butonları olsun. istedğimde nasıl göründüğüne bakabileyim . esc ile önizlemeyi kapatabileyim"; yetki → "Yalnız Admin"; sürüm → "Her kayıt yeni sürüm"; Ekle → "Veri alanları, Sabit metin, Logo ve görsel, İmza alanı, çizgi ve kutu"; zorunlu alan → "Taşınır, boyutlanır; silinemez"; yer → "Ayrı menü olsun"; ek özellik → "Sayfa ayarı, Yazı biçimi ayarı, Mevcut özellikler yeterli")*
**Karar:**

* "Formlar", sol menüde Ayarlar ve Tanımlar grubunda, TASARIM başlığı altında ayrı bir menü maddesi ve ayrı ekrandır (K-90). Ayarlar ekranında Formlar sekmesi yoktur.
* Çıktısı alınabilen ve önizlenebilen tüm belgeler alt alta listelenir: 8 işlem belgesi (Stok giriş zimmet belgesi, Zimmet verme, İç transfer, Dış transfer, Teslim alma, İç transfer iadesi, Yaprak / koçan iadesi, Dönemlik iade; K-76), Klasör sırtlığı (K-64), Rapor üst ve alt bilgisi (tüm rapor çıktılarında ortak) ve her rapor ayrı form olarak.
* Sayfa ayarı: her form için kağıt boyu (A4 veya A5) ve yön (dikey veya yatay) seçilir; tasarım alanı ve önizleme seçilen sayfaya göre görünür.
* Listeden seçilen formun tasarımı sayfa görünümünde yapılır: form üzerindeki veriler sürüklenerek istenen yere taşınır ve sağ alt köşeden boyutlandırılır. Seçili alan için yazı biçimi (yazı boyutu, kalın, italik, hizalama: sol, orta, sağ), konum ve boyut, metin, gizle ve sil ayarları vardır.
* "+ Ekle" düğmesiyle forma seçenekler arasından ilave veri eklenir: veri alanları (o forma ait sistem alanları: belge no, tarih, birim, depo, kişi, unvan, miktar, açıklama vb.), sabit metin, logo ve görsel, imza alanı, çizgi ve kutu.
* Zorunlu alanlar (belge no, tarih, imza alanları, onay zinciri, belge / koçan tabloları) taşınır ve boyutlanır, silinemez; kilit simgesiyle işaretlenir.
* Önizle düğmesiyle form istenildiği anda basılı görünümüyle görülür; önizleme Esc ile kapanır.
* Formlar ekranını yalnız Admin görür ve formları yalnız Admin tasarlar.
* Her kayıt yeni sürüm açar; basılmış belgeler basıldıkları sürümle açılır; "Varsayılana dön" düğmesi vardır; değişiklik denetim izine yazılır.

**Gerekçe:** Çıktı belgelerinin düzeni kod değişikliği olmadan kurumun ihtiyacına göre ayarlanır; resmi tutanakların eski sürümleri ve zorunlu alanları korunur.
**Reddedilen:**

* Formların Ayarlar ekranında sekme olarak kalması.
* Formların hem Ayarlar sekmesinde hem ayrı menüde olması.
* Admin ve GM Belge Yöneticisinin birlikte tasarlaması.
* Tek tasarım (değişikliğin eski belgelere de uygulanması).
* Her alanın silinebilmesi.

**Şema:**

```
AYARLAR VE TANIMLAR > FORMLAR (sol menüde ayrı madde · Ayarlar'ın altında · yalnız Admin görür ve tasarlar)
 Liste (alt alta)  : 8 işlem belgesi (Stok giriş zimmet belgesi · Zimmet verme · İç transfer · Dış transfer ·
                     Teslim alma · İç transfer iadesi · Yaprak / koçan iadesi · Dönemlik iade)
                     Klasör sırtlığı · Rapor üst ve alt bilgisi (tüm raporlarda ortak) · her rapor ayrı form
 Sayfa             : kağıt A4 / A5 · yön dikey / yatay (her form için ayrı)
 Tasarım alanı     : alanlar sürüklenerek taşınır, sağ alt köşeden boyutlandırılır
 Seçili alan       : yazı boyutu · kalın · italik · hizalama (sol, orta, sağ) · konum ve boyut · metin · gizle · sil
 + Ekle            : veri alanı (o formun sistem alanları) · sabit metin · logo / görsel · imza alanı · çizgi · kutu
 Zorunlu alanlar   : belge no · tarih · imza alanları · onay zinciri · belge / koçan tabloları
                     → taşınır, boyutlanır; silinemez (kilit simgesi)
 Önizle            : istenildiği anda basılı görünüm · Esc ile kapanır
 Kaydet            : her kayıt yeni sürüm · basılmış belgeler kendi sürümüyle açılır · Varsayılana dön · denetim izi
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/df2bfb4c-3e99-4ca9-87ba-7dea02918bda/f6cee3c9-a7d3-4b1a-9616-4b4b53591ad1?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC9kZjJiZmI0Yy0zZTk5LTRjYTktODdiYS03ZGVhMDI5MThiZGEvZjZjZWUzYzktYTdkMy00YjFhLTk2MTYtNGI0YjUzNTkxYWQxIiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.b9Lu0-19YDdDfmW-wYWNvokn5Xv7mZ2fEkUstl17Ha8","alt":"K-88.png"}}</linear-image>

---

### K-89 · Rol seçici üst çubukta, aktif birimin yanında (06.12.2026)

**06.12.2026 · Rol seçici üst çubukta, aktif birimin yanında** *(Belge Koçan Yönetimi sohbeti; kaynak: proje sahibinin üst çubuk görseli (Ara · Rol: Admin · Akdeniz Temsilciliği · Dönem · 2026) ve "Rol seçimlerini bu şekilde seçelim Yani roller genel durum üzerinde değil hemen aktif birimin yanında olsun")*
**Karar:**

* Rol seçici üst çubukta, aktif birim seçicinin hemen solunda durur; sıra: Ara · Rol · Aktif birim · Dönem · tema · bildirim. Düğmede "Rol:" ve rol adı yazar; üzerine gelince kişinin adı görünür.
* Açılır listede roller Genel Merkez, Şube ve Temsilcilik gruplarında sıralanır; her rolün yanında örnek kişi adı (K-86) ve seçili rolde ✓ bulunur.
* Rol seçilince ekran o rolde görünüyorsa aynı ekranda kalınır, görünmüyorsa rolün Görevlerim ekranına gidilir.
* Sol menüde rol seçici yoktur; Rol seçici üst çubuktadır (T-13 üst çubuk öğeleri).

**Gerekçe:** Rol ve aktif birim birlikte değişen bağlam bilgisidir; yan yana durmaları hangi rol ve birimle çalışıldığını tek bakışta gösterir.
**Reddedilen:**

* Rol seçicinin sol menüde Genel Durum'un üstünde kalması.

**Şema:**

```
ÜST ÇUBUK (her ekranda · 12 rol)
 [≡] [ Ara (Ctrl+K) ] [ Rol: Admin ▾ ] [ Aktif birim: Akdeniz Temsilciliği ▾ ] [ Dönem ▾ ] [tema] [zil]
 Rol seçici   : aktif birimin hemen solunda · "Rol:" + rol adı · üzerine gelince kişinin adı
 Açılır liste : Genel Merkez · Şube · Temsilcilik grupları · her rolün yanında örnek kişi adı (K-86) · seçili rolde ✓
 Seçince      : ekran o rolde görünüyorsa aynı ekranda kalınır, görünmüyorsa rolün Görevlerim ekranına gidilir
 Sol menü     : rol seçici yok
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/01fb7a61-e811-46c9-8085-5d3bf0ccf130/8167f07d-7a89-4339-a61a-f18972323348?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC8wMWZiN2E2MS1lODExLTQ2YzktODA4NS01ZDNiZjBjY2YxMzAvODE2N2YwN2QtN2E4OS00MzM5LWE2MWEtZjE4OTcyMzIzMzQ4IiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.OSgv5s0v-_TRQuNZeKw9o53mR8xgrwZVJRs_KoWO5_M","alt":"K-89.png"}}</linear-image>

---

### K-90 · Ayarlar ve Tanımlar menü grubu: ad ve başlıklı düzen (06.12.2026)

**06.12.2026 · Ayarlar ve Tanımlar menü grubu: ad ve başlıklı düzen** *(Belge Koçan Yönetimi sohbeti; kaynak: "tanımlar ve ayarlar menü ismi Ayarlar ve Tanımlar olarak değişecek." ve görselle "ayarlar ve tanımlar menüsü bu düzende olsun."; soru: görseldeki "Dönem ve saklama" ve "Etiket tasarımı" BKY'de yok, düzen nasıl uygulansın → "Başlıklı düzen, BKY ekranları")*
**Karar:**

* Sol menüdeki "Tanımlar ve ayarlar" grubunun adı "Ayarlar ve Tanımlar" olur (İngilizce: Settings and definitions). Grup ikonu dişli çarktır. Ad; sol menüde, tuval başlıklarında, Rol yetkileri tablosunda ve belgelerdeki anışlarda kullanılır.
* Grup içinde küçük, gri, büyük harfli alt başlıklar vardır; alt başlıklar tıklanmaz. Düzen: TANIMLAR → Tanımlar, Rol yetkileri; AYARLAR → Ayarlar, Görünüm; TASARIM → Formlar (K-88).
* Maddeler BKY'nin mevcut ekranlarıdır; görseldeki "Dönem ve saklama" ve "Etiket tasarımı" gibi BKY'de olmayan ekranlar eklenmez.
* Ayarlar ve Tanımlar grubu ve içindeki tüm ekranlar (Tanımlar, Rol yetkileri, Ayarlar, Görünüm, Formlar) yalnız Admin rolünde görünür; Denetmen dahil diğer rollerde grup başlığı da görünmez, ekran doğrudan açılırsa "Bu ekranı görüntüleme yetkiniz yok" çıkar (K-24 aynen). Talimat: "Evet denetmen ayarlar bölümünde işi yok. Ayarlar ve Tanımlar bölümü sadece admine ait olarak görünebilir."

**Gerekçe:** Grup adı ayarları öne alır; başlıklar tanım, ayar ve tasarım ekranlarını ayırarak menüyü okunur yapar.
**Reddedilen:**

* Tanımlar ve Ayarlar sekmelerinin sol menüde ayrı maddelere bölünmesi.
* Görseldeki altı maddenin birebir kurulması ("Dönem ve saklama", "Etiket tasarımı" yeni ekran).
* Görselin başka modüle ait sayılıp BKY menüsünün değiştirilmemesi.

**Şema:**

```
SOL MENÜ GRUBU · AYARLAR VE TANIMLAR (yalnız Admin)
 Ad : Ayarlar ve Tanımlar (İngilizce: Settings and definitions)
 Grup ikonu : dişli çark

 ⚙ Ayarlar ve Tanımlar
     TANIMLAR   ─ Tanımlar
                ─ Rol yetkileri
     AYARLAR    ─ Ayarlar
                ─ Görünüm
     TASARIM    ─ Formlar

 Alt başlıklar: küçük, gri, büyük harf · tıklanmaz · yalnız BKY'nin mevcut ekranları (yeni ekran yok)
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/2839bae1-51b7-474e-a967-4dd578577a32/794ea345-df64-4f6a-be0c-3d7537e5e762?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC8yODM5YmFlMS01MWI3LTQ3NGUtYTk2Ny00ZGQ1Nzg1NzdhMzIvNzk0ZWEzNDUtZGY2NC00ZjZhLWJlMGMtM2Q3NTM3ZTVlNzYyIiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.VELbSUOLLOSghxH6Y3uhbE_uaobVOMwcKjYUy3vWmzI","alt":"K-90.png"}}</linear-image>

### K-91 · YOP giriş ekranında sol menü pasif, Modülü aç ile aktif menü (07.12.2026)

**07.12.2026 · YOP giriş ekranında sol menü pasif, Modülü aç ile aktif menü** *(Belge Koçan Yönetimi sohbeti; kaynak soru: "Soldaki menüler pasif olacak. Modülü Aç dediğimiz de aktif olacak şekilde olamaz mı ?" ve ardından "Prototipin açılış sayfasında (YOP'taki modül giriş ekranı) soldaki Belge Koçan Yönetimi menüleri pasif olacak. 'Modülü aç'a basınca ne olsun?" → "Yeni sekmede aktif menüyle aç")*
**Karar:** Prototipin açılış sayfası olan YOP giriş ekranında (YOP sekmesi) soldaki Belge Koçan Yönetimi menüleri pasiftir: yazı ve simgeler gri (#9CA3AF; koyu temada #6B7280), menü maddeleri tıklanamaz, sağ tık, Ctrl+tık ve orta tuş çalışmaz, menü grupları açılmaz; üzerine gelince ipucu çıkar: "Menüler modül açılınca kullanılır. Önce Modülü aç düğmesine basın." (İngilizcede "Menus become available when the module opens. Click Open module first."). Menü daraltma düğmesi çalışır. "Modülü aç" düğmesi modülü K-01'deki gibi yeni tarayıcı sekmesinde, rolün açılış ekranıyla açar; orada sol menü aktiftir. YOP giriş ekranı pasif kalır. K-01 değişmez.
**Gerekçe:** Modül açılmadan modül menülerinin kullanılabilir görünmesi, YOP'ta tek giriş ve yeni sekmede açılış kuralıyla (K-01) çelişen bir izlenim veriyordu.
**Reddedilen:**

* Modülü aç'a basınca aynı sayfada menülerin aktifleşmesi (yeni sekme açılmadan; K-01 ile çelişir).

**Şema:**

```
PROTOTİP · YOP GİRİŞ EKRANI (YOP sekmesi)
 Sol menü (Belge Koçan Yönetimi menüleri): PASİF
   gri yazı ve simge (#9CA3AF; koyu temada #6B7280) · tıklanamaz · sağ tık / Ctrl+tık / orta tuş çalışmaz
   gruplar açılmaz · üzerine gelince ipucu: "Menüler modül açılınca kullanılır. Önce Modülü aç düğmesine basın."
 [ Modülü aç ]
        │
        ▼
 YENİ SEKME: Belge Koçan Yönetimi (K-01 aynen)
   rolün açılış ekranı · sol menü AKTİF · YOP sekmesi açık kalır
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/eb044b60-27f9-4c7c-ae92-362724636835/18502105-724e-4646-908b-b414d4dbadca?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC9lYjA0NGI2MC0yN2Y5LTRjN2MtYWU5Mi0zNjI3MjQ2MzY4MzUvMTg1MDIxMDUtNzI0ZS00NjQ2LTkwOGItYjQxNGQ0ZGJhZGNhIiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.maCWJco421hZdumiyMopdPxclC7qEGJmHodwenH66hk","alt":"K-91.png"}}</linear-image>

### K-92 · Dikkat kartları: büyük kart, ilk 3 kayıt ve Tümünü gör (07.12.2026)

**07.12.2026 · Dikkat kartları: büyük kart, ilk 3 kayıt ve Tümünü gör** *(Belge Koçan Yönetimi sohbeti; kaynak soru: "burada mesela Asgari stok Altı yazıyor 2 tane de bildirimi var. İşte bunları biraz büyütüp altlarında neler olduğunu da gösteremez miyiz ?" → "Kartta ilk 3 kayıt + Tümünü gör"; kapsam: "Tüm rollerin başlangıç ekranı")*
**Karar:** Görevlerim ekranının Dikkat sekmesindeki "Dikkat gerektirenler" kartları 12 rolün tümünde büyütülür (kart genişliği en az 300 px). Kart başlığında halka grafik, sayı, kart adı ve sayı rozeti durur; altında en fazla 3 kayıt satırı listelenir (kayıt adı, ikinci satırda birim/belge türü/açıklama, sağda stok–asgari, durum ya da tarih). Satıra, başlığa ya da "Tümünü gör" bağlantısına basınca ilgili liste o uyarıya göre süzülmüş açılır; 3'ten fazla kayıt varsa bağlantı "Tümünü gör (N)" olur. Kayıt yoksa "Bekleyen kayıt yok." yazar. Kart sayısı listelenen kayıt sayısına ve ilgili rapora eşittir. Renk kuralları K-30'daki gibidir.
**Gerekçe:** Kullanıcı karttaki sayının arkasındaki kayıtları ayrı ekrana gitmeden görür.
**Reddedilen:**

* Karta basınca altında tüm kayıtların listesinin açılması.
* Kartta tüm kayıtların kaydırmalı listesi.

**Şema:**

```
GÖREVLERİM › DİKKAT SEKMESİ (12 rol)
┌─ ◔ 5  Asgari stok altı ─────────── (5) ┐
│  Gider Makbuzu A4      Stok 1 / asgari 2 │
│  Genel Merkez                            │
│  Ayni Bağış Alındı B.  Stok 0 / asgari 1 │
│  Dernek Gelirleri A.B. Stok 0 / asgari 1 │
│                    Tümünü gör (5) →      │
└──────────────────────────────────────────┘
en fazla 3 satır · tıklayınca süzülmüş liste · sayı = kayıt sayısı
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/fc223297-54ed-403a-9d62-2c1a517cef99/6e661673-77d4-4f2e-8293-3dbf2525c7ba?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC9mYzIyMzI5Ny01NGVkLTQwM2EtOWQ2Mi0yYzFhNTE3Y2VmOTkvNmU2NjE2NzMtNzdkNC00ZjJlLTgyOTMtM2RiZjI1MjVjN2JhIiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.M0_NTddnabietEf3WScojK7U5CMRAQWHtOKQ5jHqSRg","alt":"K-92.png"}}</linear-image>

### K-93 · Genel Durum yönetici panosu (07.12.2026)

**07.12.2026 · Genel Durum yönetici panosu** *(Belge Koçan Yönetimi sohbeti; kaynak: "Genel Durum hiç iyi görünmüyor. burasını oldukça profesyonel hale getirmemiz gerekli"; "neden daha çarpıcı daha bilgilendirici ve yana doğru gitmeyen grafikler göstermiyorsun ? ... tüm birimlerin ne durumda olduğunu tüm bitim genelinde günlük haftalık veya aylık belge kullanımları da olmalı. nerede ne kdar stok var onu da gösteriyor olmalı"; "bu ekrana baktığımızda modülün amacına göre herşeyi görebilmek gerekli"; seçim: "Hepsi, bu sırayla")*
**Karar:** Genel Durum ekranı yönetici panosu olarak yeniden tasarlanır; 12 rolde her rol kendi kapsamını görür (K-59 kapsam ve RLS kuralları sürer), Denetmen salt okunurdur. Grafikler dikey sütun, halka ve çizgi grafiklerdir; yatay çubuk grafik kullanılmaz. Üstte Günlük / Haftalık / Aylık seçimi vardır. Sıra: özet göstergeler (Toplam stok, Kullanılan, Elde kalan, Ortalama stok gün, Dikkat; önceki döneme göre artış/azalış); birim durum kartları (Normal / İzlenmeli / Kritik, stok, kullanım, stok gün, uyarılar); birimlere göre belge kullanımı (yığılmış sütun, seçilen dönem türüne göre); birimlere göre stok yeri (Depoda, Zimmette, Yolda, İade sürecinde); belge türüne göre elde kalan stok ve asgari stok çizgisi; ardından 1 Belge yaşam döngüsü, 2 Talepler ve onaylar, 3 Zimmet ve iade, 4 Transfer durumu, 5 İptal ve zayi oranı (birimlere göre), 6 Klasörleme, 7 Stok tükenme tahmini (son 30 gün hızıyla; 60 günlük güvenlik sınırı çizgisi), 8 Birim × belge türü stok gün ısı haritası, 9 Çelişkiler (Açık, E-posta gitti, Düzeltildi), 10 Son hareketler. Grafik öğesine basınca ilgili liste süzülmüş açılır. Renkler T-07 grafik veri paletinden; durum renkleri yalnız durum için. Mevcut ayrıntı tabloları panonun altında "Ayrıntılar" bölümünde kalır.
**Gerekçe:** Üst yönetim modülün amacına göre tüm birimlerin durumunu, kullanımı ve stok yerini tek ekranda görür.
**Reddedilen:**

* A · Yönetici panosu (küçük kutular, yatay çubuklar).
* B · Sekmeli düzen.
* C · Birim kartları düzeni.
* D · Yoğun yönetici panosu, E · Analitik + son hareketler, F · Yalnız ısı haritası (ayrı seçenek olarak).

**Şema:**

```
GENEL DURUM · YÖNETİCİ PANOSU (12 rol, kendi kapsamı; Denetmen salt okunur)
 Günlük | Haftalık | Aylık
 Özet: Toplam stok · Kullanılan · Elde kalan · Ort. stok gün · Dikkat
 Birim kartları: Normal / İzlenmeli / Kritik
 Dikey grafikler: kullanım (birimlere göre) · stok yeri · belge türü stok + asgari
 1 Yaşam döngüsü  2 Talep/onay  3 Zimmet/iade  4 Transfer  5 İptal/zayi
 6 Klasörleme  7 Tükenme tahmini  8 Isı haritası  9 Çelişkiler  10 Son hareketler
 Ayrıntılar: mevcut tablolar
```

<linear-image>{"type":"image","attrs":{"src":"https://uploads.linear.app/cf99ad20-43e3-494d-9546-4852aa65549d/1582c05d-aad4-4a6f-be87-c209b14194b5/4add6f53-e28a-490f-83ce-d073bd47df3b?signature=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJwYXRoIjoiL2NmOTlhZDIwLTQzZTMtNDk0ZC05NTQ2LTQ4NTJhYTY1NTQ5ZC8xNTgyYzA1ZC1hYWQ0LTRhNmYtYmU4Ny1jMjA5YjE0MTk0YjUvNGFkZDZmNTMtZTI4YS00OTBmLTgzY2UtZDA3M2JkNDdkZjNiIiwiaWF0IjoxNzk3MjcyNjQwLCJleHAiOjE3OTcyNzI5NDB9.7q1qBlD8NHBvmNNxQQvlv_Tqy9Mb1uX_fn324BPEsvg","alt":"K-93.png"}}</linear-image>