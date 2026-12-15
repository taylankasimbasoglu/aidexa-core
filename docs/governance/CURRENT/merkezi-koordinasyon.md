> **SALT OKUNUR KOPYA** — Düzenleme yalnız Linear'da yapılır. Bu dosyaya elle karar eklenmez.
> **Belge:** Merkezi Koordinasyon
> **Kaynak:** <https://linear.app/taylankasimbasoglu/document/merkezi-koordinasyon-023035fd95e5>
> **Linear kimliği:** `52481b68-c75b-4a97-9a47-22365284eb0b`
> **Sürüm (Linear updatedAt):** `2026-12-15T17:30:11.435Z`
> **İçerik SHA-256:** `dcf2c8459a1c461c8a9c5d2a2977b6da50fffe7d51bb20856e42481fd96c3ca3` (yalnız bu üst bilgiden sonraki özgün içerik üzerinden)
> **Yetkili kaynak:** Linear

<!-- AIDEXA-GOVERNANCE-HEADER-END -->
# AIDEXA — Merkezi Koordinasyon

**Sürüm:** 1.0 | **Karar tarihi:** 13.12.2026 | **Nitelik:** Güncel ortak çalışma standardı (CURRENT)

Bu belge bir iş kaydı değil, ChatGPT, Claude Code ve gerektiğinde Codex'in ortak koordinasyon referansıdır. Her çalışma oturumunun başında okunmalı; güncel Linear görevleri ve GitHub kaynakları ile birlikte uygulanmalıdır. Kullanıcı nihai karar ve canlı yayın yetkisinin sahibidir.

## 1. Ortak bilgi merkezi ve kaynak önceliği

* Linear / Merkezi Koordinasyon: çalışma kuralları, görev sahipliği, teslim ve devir standardı.
* Linear / Altyapı ve Sunucu Kararları — CURRENT ve ilgili modül tasarım dokümanları: onaylı ve yalnız yürürlükteki mimari ve kurumsal kararlar.
* Linear issue: yapılacak iş, sorumlu çalışma kanalı, bağımlılık, kabul kriteri, ilerleme ve açık riskler.
* GitHub taylankasimbasoglu/aidexa-core: tek ortak kaynak; main, ayrı branch, commit, PR ve test kanıtı. Diğer modül depoları mevcut envantere göre kullanılır.
* Gerçek sunucu: çalışan sürüm, altyapı ve gerçek işlev doğrulamasının kaynağı. GitHub HEAD ile canlı sürüm aynı olmak zorunda değildir.
* Sohbet belleği tek başına otorite değildir. Yeni oturumda bu belgeyi ve ilgili görevi tekrar oku. Çelişki varsa sessizce üstüne yazma; kullanıcı kararı ile uzlaştır, kanıtı ve tarihi kaydet.
* Gizli değerler, DSN, token, parola, özel anahtar, personel ve sağlık verisi Linear/GitHub/sohbet raporuna taşınmaz.

## 2. İş bölümü

| Çalışma kanalı | Sorumluluk | Sınır |
| -- | -- | -- |
| Kullanıcı | Öncelik, kapsam, kurumsal karar ve canlıya geçiş onayı | Nihai onay sahibi |
| ChatGPT | Baş mimari ve koordinasyon; ortak servisler, backend, frontend, veri modeli, API, güvenlik, mevzuat araştırması, kod inceleme, Linear/GitHub | Bu sohbetten gerçek sunucuya doğrudan erişim ve bağımsız arka plan ajanı başlatma doğrulanmış değildir |
| Claude Code | Gerçek sunucu envanteri, OPS canlıya geçiş, migration ve izole sunucu kabulü, DevOps, gerektiğinde kod düzeltme | Kullanıcı onayı olmadan canlı dağıtım, silme, erişim artırma yok; aynı dosyalarda eş zamanlı çakışma yok |
| Codex | İhtiyaç halinde karmaşık kod analizi, bağımsız PR incelemesi, hata ve regresyon çözümü | Ana geliştirme kanalı değil; mevcut kotaya göre, ilave ücret/kredi otomatik satın alınmaz |
| Linear | Ortak karar ve görev kaydı | Kendi başına çalışan kod veya tamamlanma kanıtı değildir |
| GitHub | Kaynak kod, değişiklik, inceleme ve sürüm kanıtı | Merge canlı yayın yetkisi değildir |

ChatGPT uzmanlık rolleri: mimari, backend, frontend, veri tabanı, güvenlik, entegrasyon, mevzuat, kalite kontrol ve proje yönetimi. Bunlar aynı sohbet içinde veya ayrı kullanıcı tarafından başlatılmış sohbetlerde uygulanabilen görev rolleri; bağımsız sürekli çalışan ajanlar değildir. Codex paralel iş kapasitesi ve kullanım limitleri hesaba bağlıdır. İhtiyaç olmadıkça kullanılmaz.

## 3. Ortam ve yayın modeli

* Tek ana kaynak, tek kurumsal canlı sistem. Kalıcı ikinci test portalı ve kalıcı test kullanıcıları güvenli OPS geçişi sonunda kaldırılır. Geçici izole doğrulama ve sentetik veriyle test devam eder.
* Mevcut canlı, gerçek hesap, DB, ağ, volume, Keycloak realm ve ortak servisler korunur. Test kullanıcıları önce tekil kimlikle sınıflandırılır, sonra onaylı devre dışı bırakma; silme ayrı açık onay ve bağımlılık/yedek kontrolü gerektirir.
* Main'e merge, canlı dağıtım değildir. Tek doğrulanmış artefakt, tam commit ve digest, test kanıtı, yönetici onayı, planlanan zaman, ön kontrol, yedek ve geri dönüş doğrulaması.
* Yeni işlevin kodlanması, dağıtılması ve kullanıma açılması ayrı işlemlerdir. REL kapsamında özellikler varsayılan kapalı; rol/kapsam/bağımlılık kontrollü pilot ve aktivasyon. Güvenlik ve veri bütünlüğü flag ile devre dışı bırakılmaz.
* Mevcut modül ve onaylı arayüz korunur. Gereksiz yeniden yazım ve mükerrer geliştirme yapılmaz.

## 4. Her oturum başında zorunlu kontrol

1. Merkezi Koordinasyon ve ilgili CURRENT kararını oku.
2. Linear'da görev kimliği, durum, ilişkiler, son yorum, mevcut sahip ve PR kayıtlarını incele.
3. GitHub'da güncel main tam SHA, ilgili branch/PR ve dosya karşılığını doğrula; gerçek sunucu kanıtı gerekiyorsa Claude'un OPS/acceptance raporuna bak.
4. Aynı iş başka kanalda yürüyorsa çakışmayı engelle. İşin kapsamını, etkilenen dosyaları ve kabul kriterlerini belirle. Açık bağımlılıklar varsa yalnız güvenle bağımsız yürütülebilen bölümü geliştir.
5. Linear'a çalışma kanalı, görev kapsamı, branch/PR ve başlangıç kanıtını kaydet. In Progress gerçek çalışmayı ifade eder; ajan adı tek başına atama/çalıştırma değildir.
6. Sadece ilgili geliştirmeyi yap; mevcut çalışan işlevi koru. Teknik karar değişiyorsa tarihli gerekçeyi kaydet.

## 5. GitHub geliştirme ve çakışma önleme

* Branch adı: feat/exa-N-kisa-konu veya fix/exa-N-kisa-konu. Bir görev/belirli kapsam, bir çalışma dalı. Başlangıç SHA kaydedilir.
* Mevcut PR veya branch varsa önce incele; aynı işi yeniden açma. İki kanal aynı dosyayı değiştiriyorsa kapsamı böl veya sırala. Yeni migration numarasını güncel main/aktif PR ile kontrol et; uygulanmış migration değiştirilmez.
* PR açıklaması: Linear ID, amaç, değişen dosyalar, korunan işlevler, veri ve güvenlik etkisi, test komutu/sonucu, açık risk, bağımlılık, geri dönüş ve yayın sınırı.
* Taslak PR = incelemeye hazır aday, canlıya hazır değildir. Main'e doğrudan push, izinsiz merge ve otomatik canlı deployment yok.
* Ajanlar sadece kendi kanallarındaki yetkiyle çalışır; GitHub/Linear erişimi başka bir ajanın başlatıldığı anlamına gelmez.

## 6. İş durumu ve kabul standardı

* Todo/Backlog: başlamadı. In Progress: somut analiz/kod çalışması var. In Review: teslim/PR var, doğrulama bekliyor. Done: tüm kabul kriterleri kanıtlı, bağımlılıklar tamam, gerekli onaylar alınmış. Kod tamamlandı, test edildi, canlıda ve aktif durumları ayrıca belirtilir.
* Yeşil işaret yalnız doğrulanmış kapsam için. Sarı: kısmi veya kanıt bekliyor. Gri: başlamadı. Kırmızı: hata/bloker. Yüzde ancak sayılabilir kabul maddesi ve kanıtla hesaplanır.
* Birim, negatif yetki, regresyon, entegrasyon ve gerçek PostgreSQL/Keycloak kabulü gerektiği ölçüde yürütülür. Fail/skip ayrı raporlanır. Başarısız kritik test ile yayın yok. Test silme, assertion gevşetme veya sahte başarı yok.
* Kullanıcı daha önce bazı gerçek sunucu testlerini ileri aşamaya bırakmayı seçmiştir; bu durum kaynak testini veya canlı yayın kabulünü iptal etmez.
* Mükerrer iş üretmek yerine mevcut kodu ve servisleri kullan. C01–C04, B01, D01–D06 mimarisi güncel kayıtlarla uzlaştırılır; yeni iş paketi kodu yeni bağımsız servis zorunluluğu değildir.

## 7. AIDEXA iş paketleri ve öncelik

13.12.2026 kayıtlı başlangıç düzeni (anlık durum her oturumda Linear'dan okunur; aşağıdaki liste durum panosu değildir):

* OPS — <issue id="018581d0-7d32-4174-89fe-513c28b6deab" label="EXA-23" href="https://linear.app/taylankasimbasoglu/issue/EXA-23/ops-tek-canli-sistem-modeline-gecis-ve-kalici-test-ortaminin" />; alt <issue id="f5cd4635-1697-4a94-bde2-ae1a6a1399f9" label="EXA-24" href="https://linear.app/taylankasimbasoglu/issue/EXA-24/ops-01-gercek-sunucu-ve-test-hesaplarinin-salt-okunur-envanteri" />–29: Claude, mevcut sistemi tek canlı işletime geçirme, kalıcı test ortamı ve hesaplarının kontrollü kaldırılması. Birinci operasyonel öncelik.
* REL — <issue id="4ab4e558-fab4-4bb9-8834-28ce60c284b5" label="EXA-1" href="https://linear.app/taylankasimbasoglu/issue/EXA-1/rel-aidexa-merkezi-surum-guncelleme-dagitim-ve-ozellik-yonetim-sistemi" />; alt <issue id="c0a1ce03-f77a-4d38-8aac-0410b4867ec7" label="EXA-2" href="https://linear.app/taylankasimbasoglu/issue/EXA-2/rel-01-mevcut-dagitim-envanteri-ve-tek-kaynak-mimarisi" />–13: ChatGPT, sürüm/güncelleme/dağıtım/özellik yönetimi. REL-01 <issue id="c0a1ce03-f77a-4d38-8aac-0410b4867ec7" label="EXA-2" href="https://linear.app/taylankasimbasoglu/issue/EXA-2/rel-01-mevcut-dagitim-envanteri-ve-tek-kaynak-mimarisi" /> taslak PR <pull-request id="57d6d3c1-0fbf-4eb4-b822-da384a0173a1" label="taylankasimbasoglu/AidexeCore#34" href="https://linear.app/taylankasimbasoglu/review/fixaidx-216-storages-ayari-ile-whitenoise-manifest-depolamasi-08ba2c0b92af" />, gerçek OPS-01 kanıtı ve inceleme bekliyor. REL-02 <issue id="57ab537f-4eaf-46cc-9c8a-447b09f992a9" label="EXA-3" href="https://linear.app/taylankasimbasoglu/issue/EXA-3/rel-02-surum-kutuphanesi-manifest-ve-bagimlilik-modeli" /> ortamdan bağımsız çekirdek geliştirilebilir, resmi kapanış bağımlılığı korunur.
* INT — <issue id="d4129066-c0e6-4c27-95e8-8317c1ea6d74" label="EXA-14" href="https://linear.app/taylankasimbasoglu/issue/EXA-14/int-merkezi-veri-ve-entegrasyon-altyapisi" />: ortak veri/API/olay/senkronizasyon.
* LEG — <issue id="6b66adc2-769a-46ac-95cb-e2157ac7b4eb" label="EXA-15" href="https://linear.app/taylankasimbasoglu/issue/EXA-15/leg-merkezi-mevzuat-ve-resmi-kaynak-yonetimi" />: merkezi mevzuat ve resmî kaynak yönetimi.
* DOC — <issue id="f1a903d9-48a6-4fdc-9814-5bd78172a72d" label="EXA-16" href="https://linear.app/taylankasimbasoglu/issue/EXA-16/doc-merkezi-belge-sablon-imza-ve-teblig-yonetimi" />: belge/şablon/imza/tebliğ.
* SEC — <issue id="7a49aae1-7968-48fc-97d8-4971dfa5816b" label="EXA-17" href="https://linear.app/taylankasimbasoglu/issue/EXA-17/sec-merkezi-guvenlik-kimlik-yetki-ve-kvkk-veri-koruma" />: kimlik/yetki/KVKK ve bilgi güvenliği.
* WFL — <issue id="de301e2d-ddaf-4671-a693-6cb3006731ea" label="EXA-18" href="https://linear.app/taylankasimbasoglu/issue/EXA-18/wfl-merkezi-is-akisi-akilli-kural-yukumluluk-ve-otomasyon" />: iş akışı/kural/yükümlülük/otomasyon.
* NTF — <issue id="86129314-d944-4dc0-933a-2bbe9dd10f4e" label="EXA-19" href="https://linear.app/taylankasimbasoglu/issue/EXA-19/ntf-merkezi-bildirim-ve-iletisim-yonetimi" />: bildirim ve iletişim.
* AUD — <issue id="4c9a137c-1d0a-4900-941e-fc4b1f23bb72" label="EXA-20" href="https://linear.app/taylankasimbasoglu/issue/EXA-20/aud-merkezi-risk-denetim-ve-duzeltici-faaliyet" />: risk/denetim/düzeltici faaliyet.
* RPT — <issue id="624ad4bf-7c51-4013-b3ad-fa269d5947dd" label="EXA-21" href="https://linear.app/taylankasimbasoglu/issue/EXA-21/rpt-merkezi-raporlama-analitik-ve-yonetim-panelleri" />: raporlama ve analitik.
* PCU — <issue id="69059424-e746-4a39-9501-1be4fd02b5f8" label="EXA-22" href="https://linear.app/taylankasimbasoglu/issue/EXA-22/pcu-personel-ve-kurumsal-uyum-alt-modulu" />: A01 Personel ve Organizasyon alt modülü; İSG/Filo ile yetkili çift yönlü veri iletişimi, ortak servislerden yararlanma.
  56 kayıtlık başlangıç envanteri: 11 ana paket, 45 alt görev. Yeni iş açmadan önce mükerrer ve bağımlılık kontrolü.

## 8. Devir ve teslim şablonu

Her çalışma sonunda ilgili Linear issue'ya kısa fakat kanıtlı devir kaydı:

* Görev ve çalışma kanalı:
* Başlangıç SHA / branch / PR:
* Tamamlanan işlevler ve dosyalar:
* Korunan mevcut işlevler:
* Test komutu ve sonuç (pass/fail/skip; yerel/izole/gerçek):
* Açık konular, risk ve beklenen karar/kanıt:
* Sonraki uygulanabilir adım ve sorumluluk:
* Canlıya etkisi ve onay durumu:

Çalışma yarıda kaldığında bu devir kaydı ile başka sohbet veya Claude aynı noktadan devam edebilir. Her yeni oturum belgeyi kendisi okumalıdır; Linear belgesi otomatik sohbet belleğine yüklenmez, sürekli izleme/arka plan çalışması yapılmış kabul edilmez.

## 9. Bağlantılar

* AIDEXA Core proje: [https://linear.app/taylankasimbasoglu/project/aidexa-core-19407ea94bef](<https://linear.app/taylankasimbasoglu/project/aidexa-core-19407ea94bef>)
* Altyapı ve Sunucu Kararları CURRENT: [https://linear.app/taylankasimbasoglu/document/aidexa-core-altyapi-ve-sunucu-kararlari-current-a7d4fa7dfea2](<https://linear.app/taylankasimbasoglu/document/aidexa-core-altyapi-ve-sunucu-kararlari-current-a7d4fa7dfea2>)
* Sunucu iş listesi: [https://linear.app/taylankasimbasoglu/document/sohbet-aidexa-sunucu-duzeni-is-listesi-0d9816715c5a](<https://linear.app/taylankasimbasoglu/document/sohbet-aidexa-sunucu-duzeni-is-listesi-0d9816715c5a>)
* GitHub: [https://github.com/taylankasimbasoglu/aidexa-core](<https://github.com/taylankasimbasoglu/aidexa-core>)
* REL-01 taslak PR: [https://github.com/taylankasimbasoglu/aidexa-core/pull/34](<https://github.com/taylankasimbasoglu/aidexa-core/pull/34>)

## 10. Karar ve revizyon geçmişi

* 13.12.2026 — V1.0: Kullanıcı ChatGPT/Claude ortak koordinasyonu, Codex'in kota nedeniyle yalnız gerektiğinde kullanılması ve Linear'da ortak doküman tutulması yönündeki çalışma modelini kabul etti. Teknik rol/kapanış standardı ve çalışma protokolü ChatGPT tarafından detaylandırıldı. Kullanıcı onayı gerektiren yeni kurumsal/operasyonel kararlar ayrıca kaydedilir. Kullanıcı kararı değiştiğinde yürürlükteki metin güncellenir; geçersiz karar ve eski hükümlere ait yenileme notları aktif belgelerden kaldırılır.

## Revizyon 1.1 — 13.12.2026 · Üç ortak referans belgesi

Her AIDEXA oturumunda önce Merkezi Koordinasyon, [IDEXA Design System](<https://linear.app/taylankasimbasoglu/document/idexa-design-system-68235b57f426>) ve [Proje Çalışmaları İş Listesi ve Görev Takibi](<https://linear.app/taylankasimbasoglu/document/proje-calismalari-is-listesi-ve-gorev-takibi-12a6ed1bc5c0>) okunur. Tasarım değişiklikleri ve istisnalar Design System'de, yapılacak iş ve çalışma kanalı önerisi görev indeksinde, güncel durum/bağımlılık/kanıt Linear issue'da tutulur. GitHub çalışan kaynak tek kod otoritesidir. Yeni DS paketi <issue id="73e73429-9632-4c4b-80d4-90e06b8e2227" label="EXA-57" href="https://linear.app/taylankasimbasoglu/issue/EXA-57/ds-idexa-design-system-ve-ortak-arayuz-bilesenleri" /> (<issue id="cd9f76fa-d79e-4568-9960-aabd0fda70f7" label="EXA-58" href="https://linear.app/taylankasimbasoglu/issue/EXA-58/ds-01-tasarim-kaynak-ve-ekran-envanteri" />–63), ortak arayüz kütüphanesi; REL-10/PCU ve diğer modüller mevcut ortak bileşenleri kullanır. 13.12.2026 tarihli envanter 12 ana paket, 51 alt görev, toplam 63 kayıt; güncel sayı/durum doğrudan issue sorgusundan alınır. Bu üç dokümanın varlığı ajanları otomatik başlatmaz, belleğe otomatik yüklenmez. Kullanıcı yeni oturumda referans verebilir; bağlı araçla yeniden okunmalıdır.

## 13.12.2026 — Geliştirme önceliği ve rapor başlığı

Kullanıcı kararı: ChatGPT ilk olarak DS/EXA-57 IDEXA Design System iş paketini DS-01 → DS-02/03/04 → DS-05 → DS-06 bağımlılıklarıyla geliştirir. Claude OPS işlerini bağımsız yürütür; REL açık işler korunur. Her geliştirme oturumunun görünür rapor başlığı **Proje Çalışmaları İş Listesi ve Görev Takibi** ve belge bağlantısı olmalıdır. Aktif paket/görev, tamamlanan/toplam alt iş, devam eden, bekleyen ve bloker, güncel Linear sorgusu ve PR/test kanıtıyla gösterilir. Sayı ve oranlar tarihli, kanıta dayalıdır; kod varlığı, kaynak test ve canlı kabul ayrı tutulur.

## KAR-001 — 13.12.2026 · Onaylı ortak karar yönetimi

Kullanıcı kararı: onaylanan kararın ayrıntısı tek yetkili ilgili modül tasarım veya konuya ait CURRENT belgesinde; özeti, karar kodu ve kaynak/issue bağlantısı [Merkezi Karar Yönetimi — CURRENT](<https://linear.app/taylankasimbasoglu/document/merkezi-karar-yonetimi-current-2eb76d0581e4>) içinde tutulur. Yalnız yürürlükteki kararlar ve kimlikleri korunur; geçersiz karar içerikleri kaldırılır. Öneri, karar onayı ve uygulama ayrı statülerdir. Modüller arası karar tek asıl kaynağa bağlanır. Her oturumda dört ortak belge ve ilgili modül kararı okunur. Geçmiş karar uzlaştırması: [GOV-01](<https://linear.app/taylankasimbasoglu/issue/EXA-65>).

## KAR-001 — Zorunlu karar sınıflandırması

Her kullanıcı onayı, kayıt öncesi GEN/DS/MOD/INT/ALT/KOR sınıflarından biriyle etki kapsamına göre sınıflandırılır. Tek yetkili ayrıntılı kaynak belirlenir; merkezi indeks ve ilgili issue bağlantıları güncellenir. Birden fazla modül etkilenirse diğer belgeler asıl kararın bağlantısını kullanır. Karar değişikliğinde yalnız güncel hüküm aktif belgelerde kalır. Zorunlu algoritma, sınıf matrisi ve sekiz maddelik kayıt kontrolünün asıl kaynağı [Merkezi Karar Yönetimi — CURRENT, KAR-001](<https://linear.app/taylankasimbasoglu/document/merkezi-karar-yonetimi-current-2eb76d0581e4>) V1.2'dir. Bu standardı her çalışma oturumunda ChatGPT/Claude uygular; başka bir bağımsız kural seti oluşturulmaz.

### KAR-001 — Karar kaynağı zorunluluğu

Her kararın alındığı kanal (ChatGPT/Claude/Codex/ortak/doğrudan kullanıcı), nihai kullanıcı onay kanalı ve tarihi, kaynak referansı ve kayda geçiren kanal açıkça belirtilir. Çalışma sorumlusu karar kaynağından ayrıdır. Bilinmeyen kaynak tahmin edilmez. Yetkili kayıt standardı [Merkezi Karar Yönetimi — CURRENT](<https://linear.app/taylankasimbasoglu/document/merkezi-karar-yonetimi-current-2eb76d0581e4>) V1.3'tür.

### KAR-001 — Zorunlu sıralı tamamlama kapısı

Kullanıcı onayı: 13.12.2026, ChatGPT görüşmesi; sınıf KOR; karar sahibi kullanıcı, kayda geçiren ChatGPT. Her iş paketi/görev kendi onaylı kapsamı, tüm açık işlevleri, güvenlik/doğrulama ve kabul kriterleriyle tamamlanmadan bağımlı bir sonraki işe başlanmaz. Hazırlık adı altında sonraki bağımlı göreve geçilmez; kısmi kapsam tamamlanmış gösterilmez. Eksik veya doğrulanmamış işler açık kalır; engel varsa ilgili sorumluya devredilir, tamamlanma kanıtı beklenir. Öncelik açık kalan mevcut bağımlılıkların kapatılmasıdır. Bağımsız mevcut Claude OPS sorumluluğu, ilgili görev kapsamı ve yetkisi dahilinde devam edebilir; bağımlı işleri atlama yetkisi vermez. Asıl uygulama kuralı Merkezi Koordinasyon'dadır.

KAR-001 — Kullanıcı talimatı, 13.12.2026 / ChatGPT: Önceki aşamalarda geliştirilmemiş, kısmi bırakılmış veya kabulü tamamlanmamış işlemler tespit edilerek mevcut görevlerinde kapatılır. Bir sonraki bağımlı göreve geçilmez. Açıklar için yeni mükerrer görev açılmaz; önceki kaynak kodu ve kanıtlar korunur. DS paketinde ilk kapanış <issue id="cd9f76fa-d79e-4568-9960-aabd0fda70f7" label="EXA-58" href="https://linear.app/taylankasimbasoglu/issue/EXA-58/ds-01-tasarim-kaynak-ve-ekran-envanteri" />, ardından <issue id="b7cfb304-4ec2-4011-8c71-1ee1342b54c9" label="EXA-59" href="https://linear.app/taylankasimbasoglu/issue/EXA-59/ds-02-merkezi-tasarim-tokenlari-ve-tema-standardi" />; DS-03 ve sonraki bağımlı işler bekler. Bağımsız Claude OPS kapsamına müdahale edilmez.

## KAR-006 · 14.12.2026 — IDEXA Design System tamamlanmadan sunucuya yazılım aktarımı yok; tüm modüller DS üzerinden yapılır

**Kaynak:** Taylan: "IDEXA Design System bitmeden yazılımı servera aktarmayacağız. sen bu modülü veya başka bir modül istediğimizde bu IDEXA Design System üzerinden yapacaksın." Ek soru: "Claude'un sıradaki OPS işleri (<issue id="9a317bd9-4e68-4833-ab95-d9261b7d839d" label="EXA-68" href="https://linear.app/taylankasimbasoglu/issue/EXA-68/ops-08-canlida-arka-plan-iscileri-hava-takvim-icerik-34" /> arka plan işçileri, güvenlik maddeleri, otomatik yedek) sunucuya aktarım gerektiriyor; KAR-006 bunu DS bitene kadar durduruyor. Nasıl yapalım?" → "Her şey dursun".

**Karar:**

1. IDEXA Design System (<issue id="73e73429-9632-4c4b-80d4-90e06b8e2227" label="EXA-57" href="https://linear.app/taylankasimbasoglu/issue/EXA-57/ds-idexa-design-system-ve-ortak-arayuz-bilesenleri" />) bitmeden sunucuya yazılım aktarılmaz.
2. DS tamamlanana kadar sunucuda her şey durur: yeni sürüm, migration uygulaması, arka plan işçileri (<issue id="9a317bd9-4e68-4833-ab95-d9261b7d839d" label="EXA-68" href="https://linear.app/taylankasimbasoglu/issue/EXA-68/ops-08-canlida-arka-plan-iscileri-hava-takvim-icerik-34" />), güvenlik maddeleri, otomatik yedek (<issue id="a87d269b-d489-4361-8944-21fc545e03e1" label="EXA-9" href="https://linear.app/taylankasimbasoglu/issue/EXA-9/rel-08-yedekleme-guvenli-migration-ve-geri-donus" />) ve diğer OPS aktarımları dahil. Canlıdaki mevcut sürüm (1.4.0) olduğu gibi kalır.
3. Personel ve Organizasyon modülü veya istenen başka bir modül IDEXA Design System üzerinden yapılır.

**Gerekçe:** Kullanıcı talimatı: modüller ortak tasarım standardı tamamlandıktan sonra ve onun üzerinden sunucuya çıkar.

**Reddedilen:**

* DS beklenirken güvenlik ve yedek işlerinin sürmesi (yeni modül/arayüz aktarılmadan).

**Şema:**

```
DS (EXA-57) tamam mı? ── hayır ──► sunucuya aktarım YOK (sürüm, migration, işçi, güvenlik, yedek)
        │
       evet
        ▼
Modül DS bileşenleriyle → PR → kabul → kullanıcı onayı → sunucu
```

**Karar kaydı (KAR-001):** Ana sınıf KOR (etiket: DS, ALT) · Kararın alındığı kanal: Claude sohbeti · Kullanıcı onayı: Claude sohbeti, 14.12.2026 21:10 (talimat + seçenekli soru) · Kaynak referansı: <issue id="73e73429-9632-4c4b-80d4-90e06b8e2227" label="EXA-57" href="https://linear.app/taylankasimbasoglu/issue/EXA-57/ds-idexa-design-system-ve-ortak-arayuz-bilesenleri" />, <issue id="018581d0-7d32-4174-89fe-513c28b6deab" label="EXA-23" href="https://linear.app/taylankasimbasoglu/issue/EXA-23/ops-tek-canli-sistem-modeline-gecis-ve-kalici-test-ortaminin" />; doğrulanmış sohbet bağlantısı yok · Kayda geçiren: Claude · Etkilenen: tüm modüller, OPS (<issue id="018581d0-7d32-4174-89fe-513c28b6deab" label="EXA-23" href="https://linear.app/taylankasimbasoglu/issue/EXA-23/ops-tek-canli-sistem-modeline-gecis-ve-kalici-test-ortaminin" /> alt işleri), PCU (<issue id="69059424-e746-4a39-9501-1be4fd02b5f8" label="EXA-22" href="https://linear.app/taylankasimbasoglu/issue/EXA-22/pcu-personel-ve-kurumsal-uyum-alt-modulu" />).

## 15.12.2026 — Bağlayıcı manuel çalışma, görev sahipliği ve ilerleme standardı

Kullanıcı talimatıyla yürürlükte. Çelişen önceki çalışma hükümlerine göre bu bölüm önceliklidir; teknik güvenlik ve mevcut kabul şartları korunur.

1. Nihai karar, görev devri, uygulama izni, merge, release ve canlı yayın makamı kullanıcıdır. Zamanlanmış ChatGPT/Claude çalışma otomasyonları kullanılmaz; yazılımın işlevsel otomasyonları ve CI/CD korunur.
2. ChatGPT: mimari, teknik tasarım, koordinasyon, planlama ve bağımsız denetim. Claude Code: onaylı uygulama, kod, sunucu, test ve kanıt. Görev bazında sahip, uygulayıcı, denetçi ayrı tanımlanır. Kendi uygulamasını bağımsız kabul edemez. İstisna yalnız açık kullanıcı onayı ve Linear görev devri kaydıyla.
3. Her manuel oturumda önce Merkezi Koordinasyon, Proje Çalışmaları İş Listesi, Merkezi Karar Yönetimi, Design System, ilgili teknik/modül kararları ve aktif Linear issue okunur. Belge sürümü/updatedAt, main/head SHA, son tamamlanan işlem, aktif sahip, kapsam, bağımlılık, onay, son devir ve sıradaki tek işlem doğrulanır. Eksik/çelişkili/güncel olmayan kaynak, yetkisiz görev veya eksik onay varsa STOP; gerekçe ve doğru sahip bildirilir. Kullanıcının sıradan görev talebi kendiliğinden görev devri sayılmaz.
4. Linear karar ve görev durumunun tek yetkili kaynağı; GitHub kod/PR/CI otoritesi; docs/governance/CURRENT doğrulanmış salt okunur kopya. manifest ve sync-log güncellik/bütünlük kanıtıdır. Arşiv elle karar değiştirme yeri değildir.
5. Aynı dosyada eşzamanlı yazma yok. Aktif iş kabul edilmeden sıradaki işe geçilmez. Her oturum sonunda tamamlanan iş, kanıt, kalan engel, onay ve sıradaki tek işlem ilgili issue'da kaydedilir. Kabul edilmiş iş gerekçesiz yeniden açılmaz; yalnız yeni kanıtlanmış kusur, değişen onaylı gereksinim veya güvenlik riski varsa etki analizi ve kullanıcıya bildirimle yeniden açılır. Önceki kod/karar/test kanıtı korunur. Yeni işlev kazandırmayan tekrar düzenleme yok.
6. Uygulama, bağımsız kabul ve kullanıcı merge/yayın onayı ayrı aşamalardır. Onay ilgili kapsam ve commit SHA'ya bağlıdır. Teknik izin ayrımı, branch protection/ruleset ve olumsuz senaryo testleri <issue id="a81a44ac-82e3-4424-8c15-49aea0f9d2dc" label="EXA-65" href="https://linear.app/taylankasimbasoglu/issue/EXA-65/gov-01-merkezi-karar-yonetimi-gecmis-karar-envanteri-ve-ortak-calisma" /> kapsamında ayrıca doğrulanır; yazılı kural teknik kilit sayılmaz.
7. REC-01.04 aktif; 81 ana işlem, 14 kapsam dışı. GOV-FIX-01–11 korunur. Ortak yetki ve kabul ayrıntıları: [https://linear.app/taylankasimbasoglu/issue/EXA-65#comment-6fb93746-61e0-406f-bf99-ebe4baf123bc](<https://linear.app/taylankasimbasoglu/issue/EXA-65#comment-6fb93746-61e0-406f-bf99-ebe4baf123bc>) . Bu kayıt kod, sunucu veya merge izni değildir.

## 15.12.2026 — Bağlayıcı bütünsel iş envanteri ve sıra disiplini

Kullanıcı talimatı: proje başlangıcından itibaren talep edilen tüm işler (tamamlanan, başlanmış, devam eden, yarım/askıda, engellenen, onay bekleyen, hiç başlanmamış, iptal/kapsam dışı) merkezi iş indeksinde görünür olmalıdır. Linear issue güncel durumun tek otoritesidir; sohbet, eski belgeler, GitHub PR/commit/CI ve Claude sunucu/devir kayıtları envanter mutabakatında kaynak olarak kullanılır. Kanıtsız tamamlandı işaretleme, mükerrer görev, geçmiş iş silme veya eksik kaydı uydurma yok.
ChatGPT ve Claude kendi kendilerine yeni iş seçemez veya başlatamaz. Yeni soru bilgi talebi ise yanıtlanabilir; yeni uygulama/tasarım talebi ise önce mevcut iş ve sahiplik kontrol edilir, talep mevcut kayıtla eşleştirilir veya bekleyen iş olarak kaydedilir. Aktif iş kabul edilmeden yeni işe başlanmaz. Öncelik değişikliği ancak kullanıcının açık onayı, mevcut işin güvenli durdurma/devir kaydı ve yeni görevin sahiplik/önkoşul doğrulamasıyla mümkündür. Yeni talep tek başına sıra değişikliği onayı değildir. Her oturum sonunda tamamlanan, aktif, kalan, engel, kanıt ve sıradaki tek iş kaydedilir. Otomasyon yok. Kabul edilmiş işler yalnız kanıtlı kusur, güvenlik riski veya onaylı gereksinim değişikliğiyle gerekçeli yeniden açılır.

## 15.12.2026 — İş kaydı olmadan çalışma başlatma yasağı

Kullanıcı talimatı: Her yeni iş, öneri, düzeltme, denetim veya iş sırası değişikliği önce mevcut merkezi iş listesi ve ilgili Linear issue ile eşleştirilir; yoksa mükerrerlik kontrolü sonrası bekleyen iş olarak kaydedilir. Kayıt kimliği, kapsam, sahip, durum ve gerekli onay belirlenmeden çalışmaya başlanmaz. Kayıt açılması başlama veya sıra değişikliği onayı değildir. Salt bilgi sorusu iş başlatmaz. ChatGPT ve Claude için zorunludur. Linear erişilemezse iş başlatılmaz. Mevcut aktif iş korunur.

## Kullanıcı talimatı — Kalıcı başlangıç protokolü ve ekleme disiplini (15.12.2026)

AIDEXA kapsamında kullanıcı 'ekle' dediğinde ilgili Linear yetkili belgeye ve gerekiyorsa merkezi iş listesine/issue kaydına mükerrerlik kontrolüyle işlenir; yalnız sohbet yanıtı yeterli değildir. Kayıt kanıtı sunulur. Yeni iş kaydı uygulama onayı değildir. ChatGPT için kalıcı bellek başlangıç protokolü hazırlanması ve doğrulanması REC-05 kapsamında bekleyen iştir: her çalışma öncesi güncel dört ortak Linear belge, ilgili karar ve aktif görev/sahip/onay kontrolü; erişim yoksa dur; Linear yetkili kaynak, bellek yalnız başvuru zorunluluğu. Claude için eşdeğer oturum başlangıç talimatı ve teknik kabul ayrı takip edilir.