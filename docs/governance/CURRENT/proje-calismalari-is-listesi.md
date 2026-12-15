> **SALT OKUNUR KOPYA** — Düzenleme yalnız Linear'da yapılır. Bu dosyaya elle karar eklenmez.
> **Belge:** Proje Çalışmaları İş Listesi ve Görev Takibi
> **Kaynak:** <https://linear.app/taylankasimbasoglu/document/proje-calismalari-is-listesi-ve-gorev-takibi-12a6ed1bc5c0>
> **Linear kimliği:** `9708ca19-7cab-43a6-8689-8fefce9ee687`
> **Sürüm (Linear updatedAt):** `2026-12-15T17:30:14.107Z`
> **İçerik SHA-256:** `bf6b51f4c945c2240e0685a9592ad2073be76052d58d34a51fa51de875e8409f` (yalnız bu üst bilgiden sonraki özgün içerik üzerinden)
> **Yetkili kaynak:** Linear

<!-- AIDEXA-GOVERNANCE-HEADER-END -->
# Proje Çalışmaları İş Listesi ve Görev Takibi — CURRENT

Sürüm 1.0 • 13.12.2026 • AIDEXA Core merkezi çalışma indeksi
Bu belge, proje boyunca yapılması istenen tüm işlerin ortak giriş noktasıdır. ChatGPT ve Claude her oturum başında burayı, Merkezi Koordinasyon'u, ilgili tasarım/karar dokümanını ve seçilen Linear görevini okur. Kullanıcı öncelik ve yayın onayı sahibidir. Bu belge görev durumlarını ayrı ayrı yeniden tutmaz: tek geçerli güncel durum, bağlı Linear issue kaydıdır. Aşağıdaki liste bağlantılı envanterdir; görev başlıkları ilk kayıt anındaki başlıklardır. Aktif durum, sorumlu ve bağımlılık issue'dan okunur.

## 1. Ortak başvuru kaynakları

* [Merkezi Koordinasyon](<https://linear.app/taylankasimbasoglu/document/merkezi-koordinasyon-023035fd95e5>): iş bölümü, süreç, kaynak önceliği, devir ve kabul.
* [IDEXA Design System](<https://linear.app/taylankasimbasoglu/document/idexa-design-system-68235b57f426>): ortak UI, mevcut tasarım kodu, onaylı referans, geliştirme ihtiyaçları.
* [AIDEXA Core — Altyapı ve Sunucu Kararları — CURRENT](<https://linear.app/taylankasimbasoglu/document/aidexa-core-altyapi-ve-sunucu-kararlari-current-a7d4fa7dfea2>): mimari kararlar.
* [Sohbet · AIDEXA Sunucu Düzeni — İş Listesi](<https://linear.app/taylankasimbasoglu/document/sohbet-aidexa-sunucu-duzeni-is-listesi-0d9816715c5a>): Claude'un mevcut operasyonel iş listesi; OPS kapsamı ile uzlaştırılır, silinmez.
* [Personel ve İK — Tasarım Dokümanı](<https://linear.app/taylankasimbasoglu/document/personel-ve-ik-tasarim-dokumani-0e7642624631>), [İSG Modülü — Tasarım Dokümanı](<https://linear.app/taylankasimbasoglu/document/isg-modulu-tasarim-dokumani-ecc2d875897d>): ilgili modül kararları.
* [AIDEXA Core projesi](<https://linear.app/taylankasimbasoglu/project/aidexa-core-19407ea94bef>): canlı görev listesi, filtreler, durumlar.
* [GitHub ana kaynak](<https://github.com/taylankasimbasoglu/aidexa-core>): gerçek kod/PR/test kanıtı.
  Diğer çalışma alanı projeleri kendi özgün iş listelerini korur: [Arşiv Yönetimi](<https://linear.app/taylankasimbasoglu/project/arsiv-yonetimi-7d4d65c1c1db>), [Belge Koçan Yönetimi](<https://linear.app/taylankasimbasoglu/project/belge-kocan-yonetimi-3873b65cf0c2>). Ortak altyapı ile bağlantılı görevler ilişkilendirilir. Bu belgenin ilk kapsamı AIDEXA Core; diğer projelerin görevleri bu sayıya katılmadı.

## 2. İş kabul ve kayıt protokolü

1. Her kullanıcı isteği/kararı için önce bu belge, mevcut Linear issue ve ilgili modül/karar belgeleri kontrol edilir. Var olan görev güncellenir; aynı iş yeniden açılmaz. Yeni istek gerekliyse ana paket/alt issue olarak kaydedilir, bu indekse link eklenir.
2. Her işte zorunlu: iş ID ve başlığı; kullanıcı kararı ve tarih; amaç/kapsam; mevcut kod/korunacak fonksiyonlar; alt görevler, bağımlılık, öncelik; önerilen çalışma kanalı (ChatGPT/Claude/ortak/uzman), gerekçe, gerçek sorumlu varsa Linear assignee; kabul kriterleri, PR/commit ve test kanıtı; blokaj, sonraki adım, dağıtım/aktivasyon durumu.
3. Önerilen kanal gerçek ajan ataması değildir. ChatGPT ve Claude kendi oturumlarında görevi alır, issue'ya çalışma kanalı ve başlangıç kaydı yazar; aynı iş/dosyalar eş zamanlı sahiplenilmez. Gerçek bir Linear kullanıcısı veya yetkili agent olmadan assignee uydurulmaz.
4. Görevin durumu issue'da değişir. Done yalnız kanıtlı kabul; ayrı kod/teknik test/gerçek sunucu kabulü/yayın/aktivasyon bilgisi. Hata veya eksik kanıt gizlenmez. İlerleme yüzdesi yalnız sayılabilir kabul maddesinden.
5. Öncelik ve bağımlılıklar issue'da kaydedilir; bağımsız iş varsa paralel, bağlı iş sırayla. Kullanıcı kararları önceliklidir. Öneri yeni bir kurumsal karar veya canlı yayın onayı değildir.
6. Her oturum sonunda issue'ya teslim ve sonraki adım eklenir. Yeni issue/ana paket açılırsa indeksteki bağlantı listesi güncellenir; durumlar tekrar kopyalanmaz. Otomatik eşitleme kurulmadı; düzenli yeniden okuma ve gerektiğinde mutabakat gerekir.
7. Sonuçlar sır/kişisel veri içermez. Üretim değişiklikleri REL/OPS ve kullanıcı onayına tabidir.

## 3. Önerilen başlangıç sırası ve paralel iş kanalları

* Claude: OPS-01 <issue id="f5cd4635-1697-4a94-bde2-ae1a6a1399f9" label="EXA-24" href="https://linear.app/taylankasimbasoglu/issue/EXA-24/ops-01-gercek-sunucu-ve-test-hesaplarinin-salt-okunur-envanteri" /> gerçek sunucu/test envanteri → güvenli OPS geçişi, mevcut sunucu iş listesiyle uzlaştırma. Test ortamı ve test kullanıcıları yalnız kabul/bağımlılık/yedek ve gerekli onaylardan sonra kaldırılır.
* ChatGPT: REL-01 <issue id="c0a1ce03-f77a-4d38-8aac-0410b4867ec7" label="EXA-2" href="https://linear.app/taylankasimbasoglu/issue/EXA-2/rel-01-mevcut-dagitim-envanteri-ve-tek-kaynak-mimarisi" /> kaynak ADR ve taslak PR <pull-request id="57d6d3c1-0fbf-4eb4-b822-da384a0173a1" label="taylankasimbasoglu/AidexeCore#34" href="https://linear.app/taylankasimbasoglu/review/fixaidx-216-storages-ayari-ile-whitenoise-manifest-depolamasi-08ba2c0b92af" /> mevcut; OPS kanıtı ve inceleme beklenirken REL-02 <issue id="57ab537f-4eaf-46cc-9c8a-447b09f992a9" label="EXA-3" href="https://linear.app/taylankasimbasoglu/issue/EXA-3/rel-02-surum-kutuphanesi-manifest-ve-bagimlilik-modeli" />'ün bağımsız manifest/bağımlılık çekirdeği güvenle hazırlanabilir. REL-01 resmi kapanış bağımlılığı korunur. Sonraki REL işlerinde gerçek ortam doğrulaması Claude ile.
* Tasarım paralel referans işi: DS-01/02 envanter/token sözleşmesi, ardından ortak bileşen ve katalog. REL-10 ve yeni modüller DS kütüphanesini tekrar yazmaz. Görsel değişiklikler kullanıcı onayı olmadan uygulanmaz. REL-02 temel backend işiyle bağımsız çalışma olabilir; yeni ajan otomatik başlatılmaz.
* INT veri sahipliği/API ve SEC güvenlik altyapısı ortak önkoşullardır; LEG/DOC/WFL/NTF/AUD/RPT bağımlılıklarına göre ilerler. PCU bunların tüketicisidir; A01 Personel ve Organizasyon altında, İSG/Filo çift yönlü entegrasyonu. Uzman onayı ve gerçek sunucu kabulü gerekli işlerde ortak çalışma.
* Codex: kota nedeniyle ana kanal değil, yalnız ihtiyaç ve kullanıcının mevcut limiti dahilinde karmaşık inceleme/regresyon.

## 4. Bağlantılı iş envanteri

13.12.2026 tarihli Linear sorgusunda 63 kayıt: 12 ana paket ve 51 alt görev. Anlık durum özeti: Todo 62, In Progress 1. Bu sayım tarihli anlık görüntüdür, canlı ilerleme göstergesi değildir. Gerçek Linear assignee atanmış kabul edilmez; aşağıdaki kanallar öneridir.

### OPS — Tek Canlı Sistem Modeline Geçiş ve Kalıcı Test Ortamının Kapatılması

Ana iş: [EXA-23](<https://linear.app/taylankasimbasoglu/issue/EXA-23/ops-tek-canli-sistem-modeline-gecis-ve-kalici-test-ortaminin>) • Önerilen kanal: Claude • Alt iş: 8

| İş | Alt görev | Önerilen çalışma kanalı |
| -- | -- | -- |
| [EXA-24](<https://linear.app/taylankasimbasoglu/issue/EXA-24/ops-01-gercek-sunucu-ve-test-hesaplarinin-salt-okunur-envanteri>) | OPS-01 — Gerçek sunucu ve test hesaplarının salt okunur envanteri | Claude |
| [EXA-25](<https://linear.app/taylankasimbasoglu/issue/EXA-25/ops-02-canliya-alinacak-mevcut-surumun-kabul-engelleri>) | OPS-02 — Canlıya alınacak mevcut sürümün kabul engelleri | Claude |
| [EXA-26](<https://linear.app/taylankasimbasoglu/issue/EXA-26/ops-03-otomatik-test-dagitimini-kontrollu-dondurma-ve-yayin-guvenligi>) | OPS-03 — Otomatik test dağıtımını kontrollü dondurma ve yayın güvenliği | Claude |
| [EXA-27](<https://linear.app/taylankasimbasoglu/issue/EXA-27/ops-04-onayli-surumun-kontrollu-canliya-alinmasi>) | OPS-04 — Onaylı sürümün kontrollü canlıya alınması | Claude |
| [EXA-28](<https://linear.app/taylankasimbasoglu/issue/EXA-28/ops-05-kalici-test-ortami-ve-test-kullanicilarinin-guvenli>) | OPS-05 — Kalıcı test ortamı ve test kullanıcılarının güvenli kaldırılması | Claude |
| [EXA-29](<https://linear.app/taylankasimbasoglu/issue/EXA-29/ops-06-tek-canli-isletim-ve-degisiklik-yayin-standardi>) | OPS-06 — Tek canlı işletim ve değişiklik yayın standardı | Claude |
| [EXA-67](<https://linear.app/taylankasimbasoglu/issue/EXA-67>) | OPS-07 — Canlıda Yönetici Ayarlar (/admin) açılması | Claude |
| [EXA-68](<https://linear.app/taylankasimbasoglu/issue/EXA-68>) | OPS-08 — Canlıda arka plan işçileri (hava, takvim, içerik; 3.4) | Claude |

### REL — AIDEXA Merkezi Sürüm, Güncelleme, Dağıtım ve Özellik Yönetim Sistemi

Ana iş: [EXA-1](<https://linear.app/taylankasimbasoglu/issue/EXA-1/rel-aidexa-merkezi-surum-guncelleme-dagitim-ve-ozellik-yonetim-sistemi>) • Önerilen kanal: ChatGPT • Alt iş: 12

| İş | Alt görev | Önerilen çalışma kanalı |
| -- | -- | -- |
| [EXA-2](<https://linear.app/taylankasimbasoglu/issue/EXA-2/rel-01-mevcut-dagitim-envanteri-ve-tek-kaynak-mimarisi>) | REL-01 — Mevcut dağıtım envanteri ve tek kaynak mimarisi | ChatGPT + Claude (kanıt/entegrasyon) |
| [EXA-3](<https://linear.app/taylankasimbasoglu/issue/EXA-3/rel-02-surum-kutuphanesi-manifest-ve-bagimlilik-modeli>) | REL-02 — Sürüm kütüphanesi, manifest ve bağımlılık modeli | ChatGPT |
| [EXA-4](<https://linear.app/taylankasimbasoglu/issue/EXA-4/rel-03-ci-izole-kabul-ve-yayin-kapilari>) | REL-03 — CI, izole kabul ve yayın kapıları | ChatGPT |
| [EXA-5](<https://linear.app/taylankasimbasoglu/issue/EXA-5/rel-04-yayin-onayi-zamanlama-ve-bakim-penceresi>) | REL-04 — Yayın onayı, zamanlama ve bakım penceresi | ChatGPT |
| [EXA-6](<https://linear.app/taylankasimbasoglu/issue/EXA-6/rel-05-guvenli-dagitim-yurutucusu-ve-test-otomasyonu-gecisi>) | REL-05 — Güvenli dağıtım yürütücüsü ve test otomasyonu geçişi | ChatGPT kod; Claude sunucu kabulü |
| [EXA-7](<https://linear.app/taylankasimbasoglu/issue/EXA-7/rel-06-merkezi-ozellik-yonetimi-ve-kademeli-aktivasyon>) | REL-06 — Merkezi özellik yönetimi ve kademeli aktivasyon | ChatGPT |
| [EXA-8](<https://linear.app/taylankasimbasoglu/issue/EXA-8/rel-07-sistem-saglik-ve-dagitim-dogrulama-merkezi>) | REL-07 — Sistem sağlık ve dağıtım doğrulama merkezi | ChatGPT |
| [EXA-9](<https://linear.app/taylankasimbasoglu/issue/EXA-9/rel-08-yedekleme-guvenli-migration-ve-geri-donus>) | REL-08 — Yedekleme, güvenli migration ve geri dönüş | ChatGPT kod; Claude sunucu kabulü |
| [EXA-10](<https://linear.app/taylankasimbasoglu/issue/EXA-10/rel-09-guvenlik-rol-ayrimi-ve-denetim-izi>) | REL-09 — Güvenlik, rol ayrımı ve denetim izi | ChatGPT |
| [EXA-11](<https://linear.app/taylankasimbasoglu/issue/EXA-11/rel-10-sistem-yonetimi-arayuzu-ve-bildirimler>) | REL-10 — Sistem Yönetimi arayüzü ve bildirimler | ChatGPT |
| [EXA-12](<https://linear.app/taylankasimbasoglu/issue/EXA-12/rel-11-github-ve-linear-izlenebilirlik-entegrasyonu>) | REL-11 — GitHub ve Linear izlenebilirlik entegrasyonu | ChatGPT |
| [EXA-13](<https://linear.app/taylankasimbasoglu/issue/EXA-13/rel-12-butunlesik-kabul-operasyon-rehberi-ve-kontrollu-devreye-alma>) | REL-12 — Bütünleşik kabul, operasyon rehberi ve kontrollü devreye alma | ChatGPT + Claude (kanıt/entegrasyon) |

### DS — IDEXA Design System ve Ortak Arayüz Bileşenleri

Ana iş: [EXA-57](<https://linear.app/taylankasimbasoglu/issue/EXA-57/ds-idexa-design-system-ve-ortak-arayuz-bilesenleri>) • Önerilen kanal: ChatGPT • Alt iş: 6

| İş | Alt görev | Önerilen çalışma kanalı |
| -- | -- | -- |
| [EXA-58](<https://linear.app/taylankasimbasoglu/issue/EXA-58/ds-01-tasarim-kaynak-ve-ekran-envanteri>) | DS-01 — Tasarım kaynak ve ekran envanteri | ChatGPT + Claude (kanıt/entegrasyon) |
| [EXA-59](<https://linear.app/taylankasimbasoglu/issue/EXA-59/ds-02-merkezi-tasarim-tokenlari-ve-tema-standardi>) | DS-02 — Merkezi tasarım tokenları ve tema standardı | ChatGPT |
| [EXA-60](<https://linear.app/taylankasimbasoglu/issue/EXA-60/ds-03-ortak-cssjs-bilesen-kutuphanesi>) | DS-03 — Ortak CSS/JS bileşen kütüphanesi | ChatGPT |
| [EXA-61](<https://linear.app/taylankasimbasoglu/issue/EXA-61/ds-04-svg-ikon-sidebar-ve-flyout-ortak-standardi>) | DS-04 — SVG ikon, sidebar ve flyout ortak standardı | ChatGPT |
| [EXA-62](<https://linear.app/taylankasimbasoglu/issue/EXA-62/ds-05-calisan-bilesen-katalogu-ve-yeni-modul-sablonu>) | DS-05 — Çalışan bileşen kataloğu ve yeni modül şablonu | ChatGPT |
| [EXA-63](<https://linear.app/taylankasimbasoglu/issue/EXA-63/ds-06-tasarim-kabulu-erisilebilirlik-ve-gorsel-regresyon>) | DS-06 — Tasarım kabulü, erişilebilirlik ve görsel regresyon | ChatGPT + Claude (kanıt/entegrasyon) |

### INT — Merkezi Veri ve Entegrasyon Altyapısı

Ana iş: [EXA-14](<https://linear.app/taylankasimbasoglu/issue/EXA-14/int-merkezi-veri-ve-entegrasyon-altyapisi>) • Önerilen kanal: ChatGPT • Alt iş: 4

| İş | Alt görev | Önerilen çalışma kanalı |
| -- | -- | -- |
| [EXA-30](<https://linear.app/taylankasimbasoglu/issue/EXA-30/int-01-envanter-v2-ve-gercek-kaynak-eslestirmesi>) | INT-01 — Envanter V2 ve gerçek kaynak eşleştirmesi | ChatGPT + Claude (kanıt/entegrasyon) |
| [EXA-31](<https://linear.app/taylankasimbasoglu/issue/EXA-31/int-02-ana-veri-ve-veri-sahipligi-sozlesmeleri>) | INT-02 — Ana veri ve veri sahipliği sözleşmeleri | ChatGPT |
| [EXA-32](<https://linear.app/taylankasimbasoglu/issue/EXA-32/int-03-ortak-api-ve-olay-iletisim-motoru>) | INT-03 — Ortak API ve olay iletişim motoru | ChatGPT |
| [EXA-33](<https://linear.app/taylankasimbasoglu/issue/EXA-33/int-04-senkronizasyon-ve-c02-entegrasyon-merkezi>) | INT-04 — Senkronizasyon ve C02 entegrasyon merkezi | ChatGPT |

### SEC — Merkezi Güvenlik, Kimlik, Yetki ve KVKK Veri Koruma

Ana iş: [EXA-17](<https://linear.app/taylankasimbasoglu/issue/EXA-17/sec-merkezi-guvenlik-kimlik-yetki-ve-kvkk-veri-koruma>) • Önerilen kanal: ChatGPT • Alt iş: 3

| İş | Alt görev | Önerilen çalışma kanalı |
| -- | -- | -- |
| [EXA-40](<https://linear.app/taylankasimbasoglu/issue/EXA-40/sec-01-d05-kimlik-rol-ve-kapsam-politikalari>) | SEC-01 — D05 kimlik, rol ve kapsam politikaları | ChatGPT |
| [EXA-41](<https://linear.app/taylankasimbasoglu/issue/EXA-41/sec-02-kvkk-isleme-envanteri-ve-yasam-dongusu>) | SEC-02 — KVKK işleme envanteri ve yaşam döngüsü | ChatGPT; hukuk/kurum uzmanı onayı |
| [EXA-42](<https://linear.app/taylankasimbasoglu/issue/EXA-42/sec-03-bilgi-guvenligi-ve-ozel-nitelikli-veri-kontrolleri>) | SEC-03 — Bilgi güvenliği ve özel nitelikli veri kontrolleri | ChatGPT |

### LEG — Merkezi Mevzuat ve Resmî Kaynak Yönetimi

Ana iş: [EXA-15](<https://linear.app/taylankasimbasoglu/issue/EXA-15/leg-merkezi-mevzuat-ve-resmi-kaynak-yonetimi>) • Önerilen kanal: ChatGPT • Alt iş: 3

| İş | Alt görev | Önerilen çalışma kanalı |
| -- | -- | -- |
| [EXA-34](<https://linear.app/taylankasimbasoglu/issue/EXA-34/leg-01-resmi-kaynak-ve-mevzuat-kutuphanesi>) | LEG-01 — Resmî kaynak ve mevzuat kütüphanesi | ChatGPT; hukuk/kurum uzmanı onayı |
| [EXA-35](<https://linear.app/taylankasimbasoglu/issue/EXA-35/leg-02-resmi-kaynak-tarama-ve-degisiklik-tespiti>) | LEG-02 — Resmî kaynak tarama ve değişiklik tespiti | ChatGPT |
| [EXA-36](<https://linear.app/taylankasimbasoglu/issue/EXA-36/leg-03-etki-analizi-uzman-onayi-ve-modullere-aktarim>) | LEG-03 — Etki analizi, uzman onayı ve modüllere aktarım | ChatGPT; hukuk/kurum uzmanı onayı |

### DOC — Merkezi Belge, Şablon, İmza ve Tebliğ Yönetimi

Ana iş: [EXA-16](<https://linear.app/taylankasimbasoglu/issue/EXA-16/doc-merkezi-belge-sablon-imza-ve-teblig-yonetimi>) • Önerilen kanal: ChatGPT • Alt iş: 3

| İş | Alt görev | Önerilen çalışma kanalı |
| -- | -- | -- |
| [EXA-37](<https://linear.app/taylankasimbasoglu/issue/EXA-37/doc-01-d03-guvenli-dosya-ve-sablon-altyapisi>) | DOC-01 — D03 güvenli dosya ve şablon altyapısı | ChatGPT |
| [EXA-38](<https://linear.app/taylankasimbasoglu/issue/EXA-38/doc-02-b01c03-teblig-onay-ve-imza-is-akisi>) | DOC-02 — B01/C03 tebliğ, onay ve imza iş akışı | ChatGPT |
| [EXA-39](<https://linear.app/taylankasimbasoglu/issue/EXA-39/doc-03-belge-kutuphanesi-toplu-islemler-ve-modul-adaptorleri>) | DOC-03 — Belge kütüphanesi, toplu işlemler ve modül adaptörleri | ChatGPT |

### WFL — Merkezi İş Akışı, Akıllı Kural, Yükümlülük ve Otomasyon

Ana iş: [EXA-18](<https://linear.app/taylankasimbasoglu/issue/EXA-18/wfl-merkezi-is-akisi-akilli-kural-yukumluluk-ve-otomasyon>) • Önerilen kanal: ChatGPT • Alt iş: 3

| İş | Alt görev | Önerilen çalışma kanalı |
| -- | -- | -- |
| [EXA-43](<https://linear.app/taylankasimbasoglu/issue/EXA-43/wfl-01-d01-ortak-is-akisi-ve-onay-motoru>) | WFL-01 — D01 ortak iş akışı ve onay motoru | ChatGPT |
| [EXA-44](<https://linear.app/taylankasimbasoglu/issue/EXA-44/wfl-02-akilli-kural-ve-yukumluluk-motoru>) | WFL-02 — Akıllı kural ve yükümlülük motoru | ChatGPT |
| [EXA-45](<https://linear.app/taylankasimbasoglu/issue/EXA-45/wfl-03-otomasyon-zamanlama-ve-d06-takvim>) | WFL-03 — Otomasyon, zamanlama ve D06 takvim | ChatGPT |

### NTF — Merkezi Bildirim ve İletişim Yönetimi

Ana iş: [EXA-19](<https://linear.app/taylankasimbasoglu/issue/EXA-19/ntf-merkezi-bildirim-ve-iletisim-yonetimi>) • Önerilen kanal: ChatGPT • Alt iş: 2

| İş | Alt görev | Önerilen çalışma kanalı |
| -- | -- | -- |
| [EXA-46](<https://linear.app/taylankasimbasoglu/issue/EXA-46/ntf-01-d02-ortak-bildirim-api-ve-kanal-altyapisi>) | NTF-01 — D02 ortak bildirim API ve kanal altyapısı | ChatGPT |
| [EXA-47](<https://linear.app/taylankasimbasoglu/issue/EXA-47/ntf-02-hatirlatma-yonlendirme-ve-bildirim-merkezi>) | NTF-02 — Hatırlatma, yönlendirme ve bildirim merkezi | ChatGPT |

### AUD — Merkezi Risk, Denetim ve Düzeltici Faaliyet

Ana iş: [EXA-20](<https://linear.app/taylankasimbasoglu/issue/EXA-20/aud-merkezi-risk-denetim-ve-duzeltici-faaliyet>) • Önerilen kanal: ChatGPT • Alt iş: 2

| İş | Alt görev | Önerilen çalışma kanalı |
| -- | -- | -- |
| [EXA-48](<https://linear.app/taylankasimbasoglu/issue/EXA-48/aud-01-d04-ortak-islem-izi-ve-kanit-yonetimi>) | AUD-01 — D04 ortak işlem izi ve kanıt yönetimi | ChatGPT |
| [EXA-49](<https://linear.app/taylankasimbasoglu/issue/EXA-49/aud-02-risk-denetim-ve-duzeltici-faaliyet-merkezi>) | AUD-02 — Risk, denetim ve düzeltici faaliyet merkezi | ChatGPT |

### RPT — Merkezi Raporlama, Analitik ve Yönetim Panelleri

Ana iş: [EXA-21](<https://linear.app/taylankasimbasoglu/issue/EXA-21/rpt-merkezi-raporlama-analitik-ve-yonetim-panelleri>) • Önerilen kanal: ChatGPT • Alt iş: 2

| İş | Alt görev | Önerilen çalışma kanalı |
| -- | -- | -- |
| [EXA-50](<https://linear.app/taylankasimbasoglu/issue/EXA-50/rpt-01-c04-ortak-veri-ve-kpi-sozlesmeleri>) | RPT-01 — C04 ortak veri ve KPI sözleşmeleri | ChatGPT |
| [EXA-51](<https://linear.app/taylankasimbasoglu/issue/EXA-51/rpt-02-yonetim-panelleri-ve-guvenli-rapor-ciktilari>) | RPT-02 — Yönetim panelleri ve güvenli rapor çıktıları | ChatGPT |

### PCU — Personel ve Kurumsal Uyum Alt Modülü

Ana iş: [EXA-22](<https://linear.app/taylankasimbasoglu/issue/EXA-22/pcu-personel-ve-kurumsal-uyum-alt-modulu>) • Önerilen kanal: ChatGPT • Alt iş: 5

| İş | Alt görev | Önerilen çalışma kanalı |
| -- | -- | -- |
| [EXA-52](<https://linear.app/taylankasimbasoglu/issue/EXA-52/pcu-01-personel-uyum-dosyasi-ve-belge-envanteri>) | PCU-01 — Personel uyum dosyası ve belge envanteri | ChatGPT; hukuk/kurum uzmanı onayı |
| [EXA-53](<https://linear.app/taylankasimbasoglu/issue/EXA-53/pcu-02-aydinlatma-acik-riza-taahhut-ve-teblig-islemleri>) | PCU-02 — Aydınlatma, açık rıza, taahhüt ve tebliğ işlemleri | ChatGPT; hukuk/kurum uzmanı onayı |
| [EXA-54](<https://linear.app/taylankasimbasoglu/issue/EXA-54/pcu-03-isg-saglik-gozetimi-ve-filo-cift-yonlu-entegrasyonu>) | PCU-03 — İSG sağlık gözetimi ve Filo çift yönlü entegrasyonu | ChatGPT + Claude (kanıt/entegrasyon) |
| [EXA-55](<https://linear.app/taylankasimbasoglu/issue/EXA-55/pcu-04-personel-yasam-dongusu-egitim-risk-ve-uyum-gorevleri>) | PCU-04 — Personel yaşam döngüsü, eğitim, risk ve uyum görevleri | ChatGPT |
| [EXA-56](<https://linear.app/taylankasimbasoglu/issue/EXA-56/pcu-05-uyum-kontrol-merkezi-raporlar-ve-butunlesik-kabul>) | PCU-05 — Uyum kontrol merkezi, raporlar ve bütünleşik kabul | ChatGPT + Claude (kanıt/entegrasyon) |

## 5. Yeni iş giriş şablonu

* Kullanıcı kararı / tarih / kaynak sohbet veya belge
* İş başlığı, amaç, kapsam ve kapsam dışı
* Mevcut ilgili iş kodu / yeni issue bağlantısı
* Önerilen çalışma kanalı ve gerekçe; bağımlılıklar, öncelik
* Kabul kriterleri ve korunacak fonksiyonlar
* Açık karar/engel, kaynak kod/PR, test ve devir
* İlgili CURRENT dokümanında karar referansı
  Kullanıcıdan gelen istek ön değerlendirmede kaybolmaz; henüz karar verilmemiş öneri "karar bekliyor" olarak issue/backlog veya belgeye not edilir, tamamlandı gösterilmez.

## 6. Revizyon günlüğü

13.12.2026 — V1.0: Merkezi Koordinasyon ve IDEXA Design System bağlantıları, OPS/REL/INT/LEG/DOC/SEC/WFL/NTF/AUD/RPT/PCU/DS görev indeksi ve çalışma kanalı önerileri oluşturuldu. Mevcut sunucu iş listesi ve modül belgeleri korundu. Yeni görev ve kararlar bu referanslardan takip edilir; sohbet hafızasına bağımlılık azaltılır.

## Öncelik güncellemesi — 13.12.2026

Kullanıcı kararı: ChatGPT kanalında DS (<issue id="73e73429-9632-4c4b-80d4-90e06b8e2227" label="EXA-57" href="https://linear.app/taylankasimbasoglu/issue/EXA-57/ds-idexa-design-system-ve-ortak-arayuz-bilesenleri" />) ilk geliştirme önceliğidir; önce DS-01 (<issue id="cd9f76fa-d79e-4568-9960-aabd0fda70f7" label="EXA-58" href="https://linear.app/taylankasimbasoglu/issue/EXA-58/ds-01-tasarim-kaynak-ve-ekran-envanteri" />). Claude OPS görevlerini sürdürür. REL-01/02 açık durumları korunur; aynı dosyalarda paralel çakışma yok. DS-05 (<issue id="904bc9f2-ba94-43ce-8880-03d39af0e581" label="EXA-62" href="https://linear.app/taylankasimbasoglu/issue/EXA-62/ds-05-calisan-bilesen-katalogu-ve-yeni-modul-sablonu" />) kapsamına Sistem Yönetimi > Tasarım Standartları ve Bileşen Kütüphanesi, tüm ortak bileşenlerin gerçek CSS/JS ile etkileşimli kataloğu, SVG galerisi, kullanım kodu ve yeni modül şablonu dahil edildi. Ayrı mükerrer görev açılmadı. Her çalışma raporu bu belgenin tam adı/bağlantısı, aktif paket ve kanıtlı alt görev ilerlemesiyle başlar. Güncel durum bağlı issue'lardan okunur; belgeye manuel ikinci durum tablosu tutulmaz.

## KAR-001 — 13.12.2026 · Onaylı ortak karar yönetimi

Kullanıcı kararı: onaylanan kararın ayrıntısı tek yetkili ilgili modül tasarım veya konuya ait CURRENT belgesinde; özeti, karar kodu ve kaynak/issue bağlantısı [Merkezi Karar Yönetimi — CURRENT](<https://linear.app/taylankasimbasoglu/document/merkezi-karar-yonetimi-current-2eb76d0581e4>) içinde tutulur. Yalnız yürürlükteki kararlar ve kimlikleri korunur; geçersiz karar içerikleri, eski karar satırları ve yenilendi notları kaldırılır. Öneri, karar onayı ve uygulama ayrı statülerdir. Modüller arası karar tek asıl kaynağa bağlanır. Her oturumda dört ortak belge ve ilgili modül kararı okunur. Geçmiş karar uzlaştırması: [GOV-01](<https://linear.app/taylankasimbasoglu/issue/EXA-65>).

## Yeni iş kayıtları — 13.12.2026

* [EXA-65 GOV-01](<https://linear.app/taylankasimbasoglu/issue/EXA-65>): Merkezi karar yönetimi, mevcut karar envanterinin uzlaştırılması ve ortak çalışma standardı. Önerilen çalışma kanalı ChatGPT + Claude; kullanıcı onayı ile çelişki çözümü. Bağımsız proje yönetim işi, yazılım modülü değil.
* [EXA-64 DS-07](<https://linear.app/taylankasimbasoglu/issue/EXA-64>): Yönetici kontrollü merkezi tema ve renk yönetimi, <issue id="73e73429-9632-4c4b-80d4-90e06b8e2227" label="EXA-57" href="https://linear.app/taylankasimbasoglu/issue/EXA-57/ds-idexa-design-system-ve-ortak-arayuz-bilesenleri" /> alt görevi. Önerilen kanal ChatGPT, Claude teknik kabul. KAR-002.
  DS ana geliştirme önceliği değişmedi; güncel durum issue üzerinden okunur.

## GOV-01 — Onaylı karar sınıflandırma standardı

KAR-001 kapsamına GEN/DS/MOD/INT/ALT/KOR karar sınıfları, tek asıl kayıt yeri belirleme algoritması ve zorunlu kayıt kontrolü eklendi. Asıl kaynak [Merkezi Karar Yönetimi — CURRENT](<https://linear.app/taylankasimbasoglu/document/merkezi-karar-yonetimi-current-2eb76d0581e4>) V1.2. Mevcut [EXA-65 GOV-01](<https://linear.app/taylankasimbasoglu/issue/EXA-65>) kapsamında uygulanır; yeni mükerrer görev yok. Önerilen kanal ChatGPT ve Claude ortak çalışma; kullanıcı onayıyla kapsam belirsizliği çözülür. Gerçek bir modül kararında iki kanallı kayıt ve bağlantı doğrulaması kabul maddesidir.

### GOV-01 — Karar kaynağı doğrulaması

Kullanıcı onayıyla KAR-001 kapsamındaki karar fişine kararın alındığı çalışma kanalı, onay kanalı/tarihi, kaynak referansı ve kayda geçiren kanal eklendi. Mevcut <issue id="a81a44ac-82e3-4424-8c15-49aea0f9d2dc" label="EXA-65" href="https://linear.app/taylankasimbasoglu/issue/EXA-65/gov-01-merkezi-karar-yonetimi-gecmis-karar-envanteri-ve-ortak-calisma" /> görevi üzerinden yürürlükteki kararlar için kaynak alanları doğrulanacak; yeni mükerrer iş açılmayacak. Yetkili standart [Merkezi Karar Yönetimi — CURRENT](<https://linear.app/taylankasimbasoglu/document/merkezi-karar-yonetimi-current-2eb76d0581e4>) V1.3.

KAR-001 sıralı tamamlama kapısı: önceki tüm eksik geliştirmeler ve kabul açıkları mevcut görevleri üzerinden tamamlanır. DS önceliğinde [EXA-58](<https://linear.app/taylankasimbasoglu/issue/EXA-58>) kapanmadan <issue id="b7cfb304-4ec2-4011-8c71-1ee1342b54c9" label="EXA-59" href="https://linear.app/taylankasimbasoglu/issue/EXA-59/ds-02-merkezi-tasarim-tokenlari-ve-tema-standardi" /> kabulü ve sonraki bağımlı görevler ilerletilmez. Durum kaynağı Linear issue; bu indeks ikinci durum tablosu tutmaz.

## Claude çalışma kaydı — OPS / canlıya geçiş (13–14.12.2026)

Bu bölüm, Claude'un yaptığı işlerin ChatGPT ve diğer kanallar tarafından görülmesi içindir. Kanıt ve ayrıntı ilgili issue yorumlarındadır; güncel durum issue'dan okunur.

**Canlı durum (14.12.2026 00:17):** `www.aidexacore.org.tr` → `aidexa/portal:1.4.0` (imaj `sha256:767af590…`, commit `ac056cd`; testte sağlık kontrolünden geçen aynı imaj). GitHub main = sunucu kaynağı = `ac056cd`, sunucuda elle değişiklik yok. Geri dönüş: 1.3.7 ve ayar yedekleri.

**Yapılanlar:**

* [EXA-24](<https://linear.app/taylankasimbasoglu/issue/EXA-24>) OPS-01 Done: salt okunur sunucu envanteri, kaynak-sahiplik matrisi, test hesapları tekil kimlikle, silme aday listesi; PR 35 birleşti.
* [EXA-27](<https://linear.app/taylankasimbasoglu/issue/EXA-27>) OPS-04 In Review: şifreli canlı yedek ve geçici konteynerde geri yükleme denemesi; 1.4.0 imajı; canlı personel veritabanı `aidexa_people` (33 migration iki kez); canlı Keycloak'ta 12 rol grubu, `view-users`, MFA (acr/LoA) yalnız `aidexa-portal` istemcisine; portal 1.4.0; Nginx eki `aidexa-portal-v14.conf` (`/panel/people-v1/`, `/portal-v127/`, `/giris/yeniden-dogrula`). Kullanıcı `taylan` giriş + MFA + Benim Sayfam doğrulandı. Done için eksik: işçiler (<issue id="9a317bd9-4e68-4833-ab95-d9261b7d839d" label="EXA-68" href="https://linear.app/taylankasimbasoglu/issue/EXA-68/ops-08-canlida-arka-plan-iscileri-hava-takvim-icerik-34" />), canlı işlev kontrolü.
* [EXA-9](<https://linear.app/taylankasimbasoglu/issue/EXA-9>) REL-08: yedekleme işlerinin tamamı bu görevde koordine edilir; kapasite ölçümü ve politika önerisi (değerlendirmede) yazıldı.
* Kararlar (ayrıntı: Altyapı ve Sunucu Kararları — CURRENT; indeks: Merkezi Karar Yönetimi): A-67 canlı yedek (sunucuda şifreli + günlük otomatik aktarım Taylan'ın bilgisayarına; açık anahtar sunucuda), A-68 canlı personel veritabanının yeri, A-69 adres çubuğunda daima kısa Türkçe adres ([EXA-66](<https://linear.app/taylankasimbasoglu/issue/EXA-66>), 1.4.1), A-34 güncellemesi (Personel ve Organizasyon + İSG kodlanıp canlıya alınmadan `taylan` dışında gerçek personel eklenmez), A-66 sırası (güvenlik maddeleri canlıya geçişten sonra en geç 1 gün içinde).
* 14.12.2026 00:24 — [EXA-67](<https://linear.app/taylankasimbasoglu/issue/EXA-67>): canlı Nginx'te `/admin` 403'ü kaldırıldı, `/portal-admin-v128/` portala yönlendirildi (yedekli, `nginx -t` geçti); oturumsuz erişim 401. 00:32 — canlı `aidexa-portal` istemcisinin kapsam rollerine `portal-admin` eklendi; `taylan` MFA ile `/admin` Merkezi Yönetim Paneli'ni açtı (29 uygulama, 30 rol Keycloak'tan). Kalan: Nginx eklerinin depoya alınması.
* 14.12.2026 00:33 — Yeni ortak tasarım kararı **KAR-003 (DS)**: tüm sistemde üst başlık çubuğu, sol menü ve sayfa başlık kartı kaydırmada sabit kalır ([IDEXA Design System](<https://linear.app/taylankasimbasoglu/document/idexa-design-system-68235b57f426>) KAR-003; uygulama [EXA-61](<https://linear.app/taylankasimbasoglu/issue/EXA-61>) DS-04, önerilen kanal ChatGPT, canlı kabul Claude).
* 14.12.2026 00:36 — **KAR-004 (DS)**: Yönetim Paneli kullanıcı/yetki formları tam sayfa ve geniş düzende (dört alan yan yana; izinlerde grup başlığı + 3–4 sütun kart). **A-70 (GEN)**: personel giriş hesabını yalnız yönetici, Yönetim Paneli "Yeni kullanıcı" ekranında **personel kaydını seçerek** açar; ad/soyad/e-posta karttan gelir (elle yazılmaz), hesap karta otomatik bağlanır; kartta "Kullanıcı seç" yalnız önceden açılmış hesaplar için (A-23 güncellendi; A-34 metni A-70'e uyumlandı; 3.25 "karttan Yeni hesap aç" işi düştü). Uygulama [EXA-11](<https://linear.app/taylankasimbasoglu/issue/EXA-11>) REL-10 (bugünkü panel formu alanları elle istiyor; personel seçimi + otomatik bağlama eklenecek).
* 14.12.2026 00:42 — **A-71 (GEN)**: kullanıcı türleri Personel / Gönüllü / Bağışçı / Dış Kullanıcı; her hesap tek tür grubunda (`tur-personel`, `tur-gonullu`, `tur-bagisci`, `tur-dis-kullanici`); panelde tür sütunu/filtresi, Yeni kullanıcı: önce tür sonra kayıt; gönüllü/bağışçı/dış kullanıcı hesapları kendi modülleri gelince kendi kayıtlarından açılır. **ChatGPT için:** gönüllü, bağışçı ve dış kullanıcı modül tasarımları bu tür yapısını kullanır (INT/SEC ile uzlaştırılmalı).
* 14.12.2026 00:50 — [EXA-58](<https://linear.app/taylankasimbasoglu/issue/EXA-58>) DS-01 kapanış devri (ChatGPT için):
  * **Katalog mutabakatı (PR 36, 39 alt bölüm):** 6 alt bölüm yürürlükteki kararlarla kesinleşti. MOD-05.01 İSG için A-39, A-45 ve A-48; MOD-09.01 Akademi için A-30 ve A-37.
  * **Kesin grup düzeltmesi:** İSG katalogda Uyum ve Kalite grubunda duruyor. A-39 İSG'yi İdari İşler grubuna koyuyor ve Uyum ve Kalite'de kalmasını açıkça reddediyor; katalog bu karara göre düzeltilmeli.
  * **Açık kalanlar:** 33 alt bölüm.
  * **Sürüm kanıtı:** Canlı konteynerdeki 21 arayüz dosyası `ac056cd` ile bayt bayt aynı (21/21 OK, 0 FAILED). PR 36 tabanı `5d64e0e` ile de arayüz farkı yok.
  * **Bulgular:** V10 `index.html` ortak `ui-kit` kütüphanesini yüklemiyor. Yönetim Paneli ve personel ekranlarında sabit üst çubuk ve sol menü yok; KAR-003 bu ekranlar için açık. Ayrıntı <issue id="cd9f76fa-d79e-4568-9960-aabd0fda70f7" label="EXA-58" href="https://linear.app/taylankasimbasoglu/issue/EXA-58/ds-01-tasarim-kaynak-ve-ekran-envanteri" /> yorumlarında ve PR 36 yorumunda.
* 15.12.2026 00:10–01:20 — **DS kapsamında Claude kayıtları (ayrıntı issue yorumlarında):**
  * PR42 (kabul imajına portal bağımlılıkları; 55 atlanan test kapandı) ve PR41 (ONAY-DS-007, 3 katalog adı) birleşti; main ve test sunucusu `8de1c90`, sunucuda elle değişiklik yok.
  * [EXA-58](<https://linear.app/taylankasimbasoglu/issue/EXA-58>) DS-01: canlıya dokunmadan izole aday kabulü — duman testi geçti, DB kabulü 448 test OK, sentetik SSO/rol 16/16 PASS. Karar **A-81 (ALT)**: kabul aynı sunucuda izole ortamda, sentetik realm, 4 sentetik rol; Admin MFA kabulü ertelendi. DS-01 nihai kabulü kullanıcıda.
  * [EXA-59](<https://linear.app/taylankasimbasoglu/issue/EXA-59>) DS-02: v0.23 FARK ve KABUL raporu (yalnız denetim). Test sitesi = main `8de1c90`; baseline `8f1f718` sonrası renk kaynakları değişmedi; BR matrisi: 0 PASS, 10 PARTIAL, 1 FAIL (BR11 kontrast, gerçek DOM), 3 BLOCKED (BR08/10/14), 1 NOT-IMPLEMENTED (BR15). Kullanıcı kararları K1–K4 ve ChatGPT bağımsız denetimi bekleniyor; uygulama yok.
  * **Not (KAR-001 sıralı kapı):** <issue id="cd9f76fa-d79e-4568-9960-aabd0fda70f7" label="EXA-58" href="https://linear.app/taylankasimbasoglu/issue/EXA-58/ds-01-tasarim-kaynak-ve-ekran-envanteri" /> kapanmadığı için <issue id="b7cfb304-4ec2-4011-8c71-1ee1342b54c9" label="EXA-59" href="https://linear.app/taylankasimbasoglu/issue/EXA-59/ds-02-merkezi-tasarim-tokenlari-ve-tema-standardi" /> kabulü ilerletilmedi; v0.23 yalnız salt okunur denetimdir. **Not (KAR-006):** izole kabul kapsayıcıları DS-01 kabulü içindir, yazılım aktarımı değildir; kullanıcı yorumu bekleniyor.

**Sıradaki (Claude):** [EXA-67](<https://linear.app/taylankasimbasoglu/issue/EXA-67>) tarayıcı kabulü → [EXA-68](<https://linear.app/taylankasimbasoglu/issue/EXA-68>) arka plan işçileri → güvenlik maddeleri (5.1, 5.2, 5.3, 5.9, 5.11) → otomatik yedek (<issue id="a87d269b-d489-4361-8944-21fc545e03e1" label="EXA-9" href="https://linear.app/taylankasimbasoglu/issue/EXA-9/rel-08-yedekleme-guvenli-migration-ve-geri-donus" />) → <issue id="10dab6aa-ce73-41a2-9bb5-ca5687658c5a" label="EXA-66" href="https://linear.app/taylankasimbasoglu/issue/EXA-66/gen-kullanici-sayfalarina-turkce-kisa-adresler-141" /> → EXA-26/EXA-28 test ortamının kaldırılması.

**ChatGPT için not:** Gerçek personel eklenmesi, Personel ve Organizasyon (3.27 personel kartı 10 bölüm, 3.29 STK İK ekranı) ve İSG (3.30+) geliştirmelerinin canlıya alınmasına bağlıdır (A-34 madde 7); bu geliştirmeler PCU ([EXA-22](<https://linear.app/taylankasimbasoglu/issue/EXA-22>)) kapsamıyla uzlaştırılmalıdır. Canlı yapılandırma (Nginx eki, canlı compose) henüz depoya alınmadı (A-04).

## DS-02 — Erişilebilirlik ve kabul eksiklerinin takibi (15.12.2026)

[EXA-59 — Kabul iş sıralaması ve alt görevler](<https://linear.app/taylankasimbasoglu/issue/EXA-59#comment-f8868da9-4a37-4c71-8bfc-b56907afb1b3>). <issue id="cb97a335-34ff-44bd-bf94-232bb00ca2ba" label="EXA-69" href="https://linear.app/taylankasimbasoglu/issue/EXA-69/ds-02-kab-01-kanit-mutabakati-ve-bootstrap-odak-olcumlerinin" />–<issue id="ae169127-70f9-416e-b4b2-a0aacc75d3e2" label="EXA-73" href="https://linear.app/taylankasimbasoglu/issue/EXA-73/ds-02-kab-05-nihai-uygunluk-kapisi-ve-design-system-ilerleme-raporu" /> alt görevlerinin güncel durumları doğrudan Linear görevlerinden takip edilir; bu bağlantı ikinci bir durum listesi değildir. Onay kapıları ve çalışma sırası ana görev kaydında yer alır.

## 15.12.2026 — REC çalışma düzeni ve görev sahipliği

Bağlayıcı çalışma standardı: [Merkezi Koordinasyon](<https://linear.app/taylankasimbasoglu/document/merkezi-koordinasyon-023035fd95e5>). Her iş için sahip, uygulayıcı, bağımsız denetçi, kapsam, bağımlılık, onay, kanıt ve sonraki tek işlem ilgili issue'da tutulur. Yetkisiz/çelişkili görev başlatılmaz. REC ana kapsamı 81 aktif işlem, 14 kapsam dışı (REC-07.01–12, REC-08.05, REC-08.08); 3 tamamlanan, 1 engellenen, 77 bekleyen. Aktif REC-01.04. Ayrıntılı alt kabul kriterleri ve GOV-FIX kayıtları [EXA-65](<https://linear.app/taylankasimbasoglu/issue/EXA-65>). Tam 81 satırın mutabakatı açık iş olarak korunur. Kabul edilmiş iş gerekçesiz yeniden açılmaz; yeni oturum son doğrulanmış devirden başlar.

## 15.12.2026 — Tarihsel bütünsel iş envanteri zorunluluğu

Proje başlangıcından itibaren tüm talepler ve işler, tamamlanmış olanlar dahil, merkezi indeks ve bağlı issue kayıtlarında görünür tutulur. Durumlar: hiç başlanmadı, başlandı/devam ediyor, yarım/askıda, engellendi, onay bekliyor, kabul edildi/tamamlandı, iptal/kapsam dışı. Kaynak ve kanıt, sahip, bağımlılık, son durum, sonraki adım zorunlu. REC-01.04 ve REC-03 kapsamında Linear, geçmiş sohbet/karar belgeleri, GitHub ve Claude kayıtları uzlaştırılır; erişilemeyen kaynak açık engel olarak yazılır. Yeni talepler aktif işi değiştirmez; sıra değişikliği açık kullanıcı onayına bağlıdır. Ayrıntılı bağlayıcı kural: [https://linear.app/taylankasimbasoglu/document/merkezi-koordinasyon-023035fd95e5](<https://linear.app/taylankasimbasoglu/document/merkezi-koordinasyon-023035fd95e5>) . REC 81 ana işlem korunur; envanter bulguları mevcut kalemlerin alt kabul kriterleridir.

### Bekleyen öneri — REC-05 / REC-08

Claude mutabakatının merkezi sistem hazırlığı için başlangıç engeli olmaktan çıkarılması, nihai kabul şartı olarak korunması ve iş sırasının buna göre düzenlenmesi. Durum: kullanıcı onayı bekliyor; aktif REC-01.04 değişmedi. Takip <issue id="a81a44ac-82e3-4424-8c15-49aea0f9d2dc" label="EXA-65" href="https://linear.app/taylankasimbasoglu/issue/EXA-65/gov-01-merkezi-karar-yonetimi-gecmis-karar-envanteri-ve-ortak-calisma" />. İş kaydı olmadan çalışma başlatılmaz; ayrıntılı kural Merkezi Koordinasyon belgesindedir.

### REC-05 — Kalıcı ajan başlangıç protokolü (bekleyen alt iş)

ChatGPT bellek başlangıç kuralının oluşturulması ve yeni oturumda Linear kontrol davranışının doğrulanması; Claude eşdeğer başlangıç kuralı ile uyum; kullanıcı 'ekle' talebinin ilgili Linear belgelerine ve iş takibine yansımasının kabul testi. Sahip: ChatGPT tasarım/denetim, Claude kendi başlangıç yapılandırması (ayrı onay). Durum: kayıtlı, uygulama onayı bekliyor. <issue id="a81a44ac-82e3-4424-8c15-49aea0f9d2dc" label="EXA-65" href="https://linear.app/taylankasimbasoglu/issue/EXA-65/gov-01-merkezi-karar-yonetimi-gecmis-karar-envanteri-ve-ortak-calisma" />; aktif REC-01.04 korunur.