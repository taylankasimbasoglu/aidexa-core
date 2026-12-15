# REL-01 / EXA-2 — Tek kaynak, tek canlı, kontrollü yayın

Durum: incelemeye sunulan mimari karar; sunucu kabulü bekleniyor.
Kaynak tabanı: 5d64e0e8e5ef1b276ee31c4aaba02e9f7480c7f2.
Linear: EXA-1, EXA-2, EXA-23, EXA-24, EXA-30.

## Karar ve iş bölümü
Kullanıcı kararı: tek kurumsal canlı sistem; kalıcı test portalı ve test hesapları güvenli geçiş sonunda kaldırılır. Geçici izole doğrulama sürer. Claude OPS-01 gerçek sunucu envanteri ve OPS geçişini yürütür; bu PR yalnız REL kaynak mimarisi ve sözleşme çalışmasıdır. OPS envanteri tekrar üretilmez. Bu PR hiçbir kurulum, silme veya yayın izni değildir.

## Doğrudan kaynak kanıtı
| Kaynak | Doğrulanmış davranış | Sınır / REL gereksinimi |
|---|---|---|
| portal/Dockerfile | AIDEXA_VERSION veya dosya parmak izi VERSION; non-root 10001; gunicorn wsgi_secure | Kısa SHA veya görünen etiket yayın kimliği değildir. Tam commit ve değişmez OCI digest/yerel imaj kimliği ayrı izlenmeli. Registry ve platform henüz seçilmedi. |
| aidexa_people/releases.py | A-33 Yenilikler, görünürlük, planlı duyuru, okundu ve sürüm karşılaştırması; açıkça kurulum yapmaz | Mevcut duyuru korunur. Yayın yürütücüsü, onay ve flag kayıtları ayrı. Duyuru zamanı, dağıtım zamanı değildir. |
| deploy/test/otomatik-kurulum.sh | main fetch/ff-only, flock, test imajı derleme, compose yedeği, /giris 302 + Running + Traceback kontrolü, eski etikete dönüş | Testte aynı onaylı artefaktın terfisi yok; sağlık işlevsel değil, geri dönüşün doğrulaması ve başarısız aday karantinası yok. Timer yeniden tetikleyebilir. Hata log filtreleri tüm sızıntıları garanti etmez. Mevcut script değiştirilmez. |
| deploy/test/aidexa-test-otomatik-kurulum.timer | 2 dakika boot, 3 dakika aktivasyon, 15 saniye hassasiyet | Kurulu/aktif durum OPS-01 kanıtı olmadan bilinmez. |
| portal/wsgi_secure.py | security.mount ve koşullu mount_people; opt-in admin/MFA | Mevcut adaptör tekrar yazılmaz. REL yönetim erişimi ayrı yetki ve yakın MFA; gerçek yapılandırma doğrulanmalı. |
| migrate.py | ayrı migration/runtime rolü kontrolü, checksum, advisory lock, transaction | Mevcut migration geçmişi korunur. Yeni şema için ayrı sahiplik ve sürümlü geçiş tasarımı; DB uyumluluk/restore kabulü zorunlu. |
| KNOWN-ISSUES.md | tarihsel 175 test: 164 başarılı, 5 error, 6 skip | Güncel test sonucu değildir. OPS-02/REL-03 yeniden kanıt üretir; kritik başarısız/atlanmış test yayın engelidir. |

Kaynakta bulunan yapılandırma canlıda etkin kabul edilmez. Linear iş listesinde farklı commit görülebilir: her çalışma öncesi tam GitHub HEAD ve gerçek çalışan commit/digest yeniden karşılaştırılır. Repo kod taraması tam sunucu envanteri değildir.

## Hedef mimari
1. Tek yetkili kaynak: GitHub main, ayrı çalışma dalları, PR ve inceleme. Main birleşmesi canlıyı değiştirmez.
2. Derleme: onaylı kaynak commit'inden tek artefakt; tam commit, içerik digest, platform, build kanıtı, bağımlılık ve migration manifesti. Geçici izole ortamda aynı artefakt doğrulanır; yeniden derleme ile terfi yapılmaz.
3. Katalog (REL-02): sürüm, bileşen, bağımlılık grafiği, migration uyumluluğu, doğrulama kanıtı, ortam gözlemi. Sürüm notları ile dağıtım kaydı ayrı kimlikler. Mevcut A-33 duyuruları devam eder.
4. Onay/planlama (REL-04): hedef, artefakt, değişiklik kapsamı ve plan hash'ine bağlı süreli yönetici onayı. Plan değişirse yeniden onay; zaman Europe/Istanbul görünümü, UTC saklama. İptal ve yarış güvenliği. Onay anı ve yürütme anında yetki yeniden kontrol edilir.
5. Yürütücü (REL-05): sadece onaylı manifest ve izinli hedef/işlem; uygulama web kullanıcısında shell veya Docker socket yok. Tek dağıtım kilidi, idempotency, geçerli onay, yedek, migration preflight, deploy, sağlık, kanıt. Hata durumunda karantina; onaysız otomatik yeniden deneme yok.
6. Sağlık (REL-07): beklenen tam sürüm/digest, readiness, DB/şema, SSO/MFA, temel API/worker, sentetik smoke; sır içermeyen kanıt. Giriş 302 tek başına başarı değil. 
7. Geri dönüş (REL-08): önceki imaj ve şema uyumluluğu; yedek/restore kanıtı; veri kaybı ve RPO/RTO kontrolü. Geriye uyumsuz migration otomatik veri geri sarma yetkisi değildir; onaylı ileri düzeltme veya restore planı.
8. Özellik yönetimi (REL-06): dağıtım ayrı, aktivasyon ayrı. Varsayılan kapalı; kurum, temsilcilik, birim, yetkili grup, pilot, acil kapatma. Sunucu/API/worker/UI tutarlı deny-by-default; flag rol vermez. Güvenlik düzeltmesi ve şema uyumluluğu flag ile kapatılamaz.
9. Sistem Yönetimi (REL-10): mevcut portal tasarımı korunur. Sürüm kütüphanesi, güncelleme seçimi, yayın onayı, planlama, flag, bağımlılık, sağlık, bakım, yedek/geri dönüş, geçmiş, GitHub/Linear görünümü.
10. D04 audit, D05 kimlik, D01 zamanlama, D02 bildirim, INT entegrasyon ortak kullanılır; yeniden aynı motor yapılmaz. Yetki/servis yerleşimi gerçek envanterle kesinleşir.

## Rol matrisi — öneri, henüz gerçek rol ataması değil
| İşlem | Hazırlayan | Onaylayan | Yürütücü servis | Denetçi |
|---|---|---|---|---|
| Aday oluşturma | Evet | Görür | Hayır | Görür |
| Kanıt yükleme | Evet (doğrulanır) | Görür | Sınırlı | Görür |
| Canlı onayı / iptal | Hayır | Yakın MFA ve kapsam | Hayır | Görür |
| Dağıtım | Hayır | Onay verir | Yalnız onaylı manifest | Görür |
| Flag aktivasyonu | Önerir | Yetkili kapsam | İzinli API/iş | Görür |
| Acil durdurma | Talep | Yetkili rol / denetim | İzinli iş | Görür |
| Audit | Kendi kapsamı | Kendi kapsamı | Yazar, değiştirmez | Salt okunur kapsam |

Riskli işlemlerde ikinci onay politikası, onay süresi ve gerçek Keycloak rolleri SEC/REL-09 ile belirlenecek. Sistem yöneticisi otomatik sağlık verisi erişimi kazanmaz.

## Geçiş sırası
OPS-01 gerçek envanter ve kimlik bazlı test hesabı/bağımlılık listesi; OPS-03 onaylı timer dondurma (canlıya yönlendirme yok); OPS-02 güncel sürüm kabulü ve asgari kontrollü yayın; OPS-04 onaylı canlı geçiş; OPS-05 kabul sonrası test kaynaklarının önce devre dışı bırakılması, ayrı kaldırma onayı; OPS-06 tek canlı işletim. REL-01 bu envanteri tüketir. Tam yönetim merkezi OPS ile paralel kaynak geliştirmesi yapabilir, ancak gerçek yayın ayrı onaylıdır.

## Kanıt ve açık kararlar
Yanındaki inventory-contract.json, OPS-01 çıktısından REL için gerekli **gizli olmayan** alanları ve kanıt durumlarını tanımlar. Gerçek hesap isimleri, ID listesi, DSN, token, IP/SSH anahtar yolu, raw Docker inspect ve kişisel veri GitHub'a taşınmaz. Hesap listesi yalnız yetkili sunucu tarafında.
- [ ] OPS-01 gerçek kaynak/topoloji/çalışan commit-digest ve timer kanıtı
- [ ] CI ve artefakt deposu / imaj kimliği yöntemi, bileşen ve platform seçimi
- [ ] İzole doğrulama yeri ve veri/kimlik izolasyonu
- [ ] Keycloak rol ayrımı, yetkili onaylar, servis kimliği
- [ ] Backup/restore kanıtı, RPO/RTO ve bakım penceresi
- [ ] Kaynak/Linear/sunucu sürüm uzlaştırması ve PR inceleme

Kapanış: bu ADR statik kaynak bölümünü karşılar; sunucu kanıtı veya gerçek test yerine geçmez. EXA-2 tamamlandı sayılmaz. REL-02 veri modeli bu sözleşmeyi esas alır, açık ortam kararları konfigürasyon olarak bırakılır; gerçek aktivasyon/dağıtım yapılmaz.
