> **SALT OKUNUR KOPYA** — Düzenleme yalnız Linear'da yapılır. Bu dosyaya elle karar eklenmez.
> **Belge:** AIDEXA Core — Altyapı ve Sunucu Kararları — CURRENT
> **Kaynak:** <https://linear.app/taylankasimbasoglu/document/aidexa-core-altyapi-ve-sunucu-kararlari-current-a7d4fa7dfea2>
> **Linear kimliği:** `49325a04-bbb3-4380-adbc-8176c3b41c71`
> **Sürüm (Linear updatedAt):** `2026-12-14T22:46:35.275Z`
> **İçerik SHA-256:** `10447c1653fa1ed6db805284a3f7b3af910a0e81b83c0d8bbc27d7a25e18857f` (yalnız bu üst bilgiden sonraki özgün içerik üzerinden)
> **Yetkili kaynak:** Linear

<!-- AIDEXA-GOVERNANCE-HEADER-END -->
> [!NOTE]
> Bu belge AIDEXA Core portalının sunucu, ortam (test/canlı), kimlik ve kaynak kod kararlarını içerir. Numaralar A-01'den başlar. Her karar "Karar ve Entegrasyon Kontrol Listesi — CURRENT" belgesinde bir satırdır. YOP modülleri (Belge Koçan Yönetimi) için teknik kararlar "Teknik Kararlar — CURRENT" belgesindedir. Proje: AIDEXA Core (takım EXA).

## Açık konular

* Portal sürümleri: AIDEXA Core portalı Python 3.12 ve PostgreSQL 16 ile çalışıyor; T-20 (PostgreSQL 18.7, Python 3.14.9) YOP modülleri için verildi. Portal için sürüm kararı ayrıca verilecek (11.12.2026).

## Karar günlüğü

### A-01 · Sunucu düzeni: test ve canlı ayrımı ve iş sırası

**11.12.2026 · Sunucu düzeni ve iş sırası** *(Sunucu düzeni sohbeti; kaynak soru: "Bu düzen ve iş sırası onaylıyor musunuz? Onaylarsanız 1. adımdan (arşivleme) başlarım; her taşımadan önce listeyi göstereceğim." → "Onaylıyorum, 1. adımdan başla")*
**Karar:**

* Sunucu ([root@185.22.185.202](<mailto:root@185.22.185.202>)) düzeni:
  * Ortam bazında ayrım (11.12.2026; kaynak soru: "Sunucu klasörleri test ve canlı olarak nasıl ayrılsın?" → "Ortam bazında ayrı"; kullanıcı talimatı: "klasör ve sistemleri ... canlı olarak ayrı ayrı yapacaktık"):
  * `/opt/aidexa/canli/portal` — canlı portal compose dosyası (imaj adı `aidexa/portal:1.3.6`); verisi `/var/lib/aidexa/canli/portal` (A-09).
  * `/opt/aidexa/canli/servisler` — canlı ortak servisler: PostgreSQL, Redis, ClamAV, Gotenberg.
  * `/opt/aidexa/test/portal` — test portal compose dosyası; verisi `/var/lib/aidexa/test/portal` (A-09).
  * `/opt/aidexa/test/servisler` — test PostgreSQL (personel veritabanı).
  * `/opt/aidexa/ortak/identity` — tek Keycloak: realm `aidexa` (canlı) + realm `aidexa-test` (test) (A-02).
  * `/opt/aidexa/kaynak` — tek kaynak: GitHub `aidexa-core` deposunun kopyası; imajlar yalnız buradan üretilir.
  * `/opt/aidexa/yedek` — tek yedek klasörü.
  * `/etc/aidexa/canli`, `/etc/aidexa/test`, `/etc/aidexa/ortak` — ortam bazında ayar ve gizli dosyalar.
* Kurallar:\* Kurallar: canlı servisler taşınırken compose proje adı sabitlenir (konteyner adları ve veri volume'leri değişmez); canlı taşıma kısa yeniden başlatmayla, ayrıca onayla ve sessiz saatte yapılır; test taşıması önce yapılır; her çalışan servisin compose dosyası olur; imajlar yalnız depodaki commit'ten üretilir; gereksiz olanlar kalıcı silinir, kopya tutulmaz (11.12.2026; kaynak soru: "Gereksizler nasıl silinsin?" → "Hepsini kalıcı sil"; kullanıcı talimatı: "gereksiz olan ne varsa onlarda silelim"); yedekler (`/opt/aidexa/yedek`), canlı ve test verileri ve başka projelere ait olanlar (DF Project Studio) silinmez; her silme ve taşımadan önce liste kullanıcıya gösterilir ve onay alınır.
* İş sırası (11.12.2026 kullanıcı talimatı: "önce klasör yapısını sonra da kullanıcılar ile ilgili işleri sonra da son arayüz tasarımımı testte ve sonra da canlıda görmek"):
  1. Klasör yapısı: /root artıkları, eski çalışma kopyaları ve `releases` karışıklığı `arsiv/` altına; yedek klasörleri tek klasörde; `pr-work` → `/opt/aidexa/kaynak` ve yarım kalan `/auth` + CSP PR'ı; canlı portala compose dosyası (canlıya geçiş ayrıca onaya sunulur); eski 1.1.0 portal (`aidexa-portal-portal-1`) trafik almadığı doğrulanırsa onayla durdurulur.
  2. Kullanıcı işleri: `aidexa-test` realm'i (A-02), test hesapları (A-05), rol grupları (A-07), MFA ayarı (A-08); Host/Origin ayarı koddan env dosyasına taşınır; canlı realm'e dokunulmaz (canlı değişiklikleri ayrı onayla).
  3. Son arayüz testte: personel paneli (V8 Benim Sayfam; girişten sonra ilk sayfa) ve Çalışma Alanım (Uygulama Merkezi); test veritabanı ve portala bağlama.
  4. Son arayüz canlıda: testte onaylanan aynı imajla, ayrı onayla.
* DF Project Studio\* DF Project Studio (`aidexa-dfps-*` konteynerleri, veritabanı ve volume'leri) ayrı projedir; dokunulmaz.

**Gerekçe:** Test ve canlı karışık, kaynak kod birden çok kopyada ve canlı portal yeniden üretilemez durumda.
**Reddedilen:**

* Düzende değişiklik.

**Şema:**

```
/opt/aidexa/
  canli/   portal/  servisler/
  test/    portal/  servisler/ (personel DB)
  ortak/   identity/  (tek Keycloak: aidexa + aidexa-test)
  kaynak/  yedek/
/var/lib/aidexa/  canli/  test/  identity/   (veriler)
/etc/aidexa/  canli/  test/  ortak/
Canlı taşıma: proje adı sabit · kısa yeniden başlatma · onayla · sessiz saatteKeycloak: aidexa (canlı) · aidexa-test (test)
Sıra: 1 Klasör yapısı → 2 Kullanıcı işleri → 3 Son arayüz testte → 4 Son arayüz canlıda (onay)
```

### A-02 · Test için ayrı Keycloak realm'i

**11.12.2026 · Test realm'i** *(Sunucu düzeni sohbeti; kaynak soru: "Test sitesi için Keycloak'ta ayrı bir 'aidexa-test' realm'i açılsın mı? Şu an test sitesine canlı hesabınızla giriliyor; ayrılırsa testte yalnız test hesapları kullanılır ve canlı giriş hiç etkilenmez." → "Evet, ayrı test realm'i")*
**Karar:** Mevcut Keycloak üzerinde ayrı `aidexa-test` realm'i açılır. Test portalı ([test.aidexacore.org.tr](<http://test.aidexacore.org.tr>)) yalnız bu realm'e bağlanır ve testte yalnız test hesapları kullanılır. Canlı realm `aidexa` ve istemcilerine dokunulmaz. MFA, roller ve personel paneli test hesaplarıyla denenir.
**Gerekçe:** Test sitesine bugün canlı hesapla giriliyor; testte yapılan kimlik değişiklikleri canlı girişi etkilememeli.
**Reddedilen:**

* Ortak realm, canlı hesapla devam.

**Şema:**

```
Keycloak (tek kurulum)
 ├─ realm aidexa       → www.aidexacore.org.tr (canlı hesaplar)
 └─ realm aidexa-test  → test.aidexacore.org.tr (yalnız test hesapları)
```

### A-03 · Uygulama yapısı: tek portal konteyneri

**11.12.2026 · Uygulama yapısı** *(Sunucu düzeni sohbeti; kaynak soru: "Uygulama yapısı böyle olsun mu: tek portal konteyneri (tüm paneller ve 29 uygulama modül olarak içinde) + 1 arka plan işçisi + veritabanı; ana kod yalnız GitHub 'aidexa-core' deposunda?" → "Evet, bu yapı"; kullanıcı sorusu: "her bir modülün her bir panelin kendine ait konteynerı mı oluşmalı")*
**Karar:** Her ortamda (test, canlı) tek portal konteyneri çalışır: giriş, Uygulama Merkezi, personel paneli, İK ekranları ve 29 uygulamanın ekranları bu konteynerde modül olarak bulunur (`aidexa_people` gibi paketler portala bağlanır). Takvim, hava durumu, içerik ve saklama zamanlayıcıları tek arka plan işçisi konteynerinde çalışır. PostgreSQL, Keycloak ve yardımcı araçlar (ClamAV, Gotenberg, Redis) ayrı konteynerlerdir. Bir modül yalnız farklı teknolojiyle yazılmışsa, ayrı ekip ve sürüm takvimi varsa ya da ağır yük taşıyorsa kendi konteynerini alır (ör. DF Project Studio; Belge Koçan Yönetimi — T-02, T-08).
**Gerekçe:** Her panel için ayrı konteyner giriş, oturum, güncelleme ve yedekleme işini çoğaltır, fayda sağlamaz.
**Reddedilen:**

* Her modül ayrı konteyner.

**Şema:**

```
Ortam (test / canlı)
 ├─ portal       giriş · Uygulama Merkezi · personel paneli · İK · 29 uygulama (modüller)
 ├─ işçi         takvim · hava · içerik · saklama zamanlayıcıları
 ├─ postgresql
 ├─ keycloak (+ kendi DB)
 └─ yardımcı     clamav · gotenberg · redis
Ayrı konteyner istisnası: farklı teknoloji / ayrı ekip-sürüm / ağır yük
```

### A-04 · Ana kodun yeri: tek kaynak aidexa-core

**11.12.2026 · Ana kod yeri** *(Sunucu düzeni sohbeti; kaynak soru: A-03 ile aynı soru → "Evet, bu yapı"; kullanıcı sorusu: "ana kod nerede durmalı")*
**Karar:** AIDEXA Core portal kodunun tek kaynağı GitHub `taylankasimbasoglu/aidexa-core` deposudur. Kod yalnız depoda değişir (ayrı dal + PR + CI); sunucuda elle kod düzeltilmez. Sunucuda depodan alınmış tek kopya `/opt/aidexa/kaynak` bulunur ve yalnız imaj üretmek için kullanılır. Test ortamı commit'ten üretilen imajla, canlı ortam testte onaylanan aynı imajla çalışır. Depo klasörleri: `portal/` (uygulama), `aidexa_people/` (personel modülü), `migrations/`, `deploy/test` ve `deploy/canli` (compose dosyaları), `tests/`. `core49-work`, `portal-src` ve `/opt/aidexa/portal/releases` kalıcı silinir (A-01, 11.12.2026). YOP modülleri `yop-moduller` deposunda kalır (T-08, T-24).
**Gerekçe:** Kaynak kod bugün birden çok kopyada; canlıda çalışan imajın kaynağı bulunamadı.
**Reddedilen:**

* Her modül ayrı konteyner (A-03).

**Şema:**

```
GitHub aidexa-core (tek kaynak)
  dal + PR + CI → main
        │
/opt/aidexa/kaynak (tek kopya) → imaj (commit etiketi)
        │
   test (aynı imaj) → onay → canlı (aynı imaj)
YOP modülleri → yop-moduller (ayrı depo)
```

### A-05 · Test realm'indeki test hesapları

**11.12.2026 · Test hesapları** *(Sunucu düzeni sohbeti; kaynak soru: "Test realm'inde (aidexa-test) hangi test hesapları açılsın? Her biri bir rolü dener; gerçek kişisel veri içermez." → "Beşi de")*
**Karar:** `aidexa-test` realm'inde beş sentetik test hesabı açılır; hiçbiri gerçek kişisel veri içermez:

* `test.personel` — 29 uygulama ve personel paneli.
* `test.ik` — İK ekranları.
* `test.yonetici` — portal-admin + MFA.
* `test.inceleme` — inceleme hesabı (review türü).
* `test.yetkisiz` — erişimi olmayan hesap; yetki kısıtlarını dener.

Canlı realm `aidexa`'da test hesabı bulunmaz; `service-account-aidexa-portal-test-mgmt` ve `aidexa-test-managed-users` grubu test realm'i kurulduktan sonra canlı realm'den kaldırılır (önce devre dışı, sonra onayla).
**Gerekçe:** Her rol ve yetki kısıtı ayrı hesapla, canlı hesaplara dokunmadan denenir.
**Reddedilen:**

* Yalnız test.personel ve test.yonetici.

**Şema:**

```
realm aidexa-test
 ├─ test.personel  → 29 uygulama + personel paneli
 ├─ test.ik        → İK ekranları
 ├─ test.yonetici  → portal-admin + MFA
 ├─ test.inceleme  → inceleme hesabı
 └─ test.yetkisiz  → erişim yok (kısıt testi)
realm aidexa (canlı): test hesabı yok
```

### A-06 · Sunucu yönetim hesabı: root ile devam

**11.12.2026 · Sunucu yönetim hesabı** *(Sunucu düzeni sohbeti; kaynak soru: "Sunucuda günlük yönetim hangi hesapla yapılsın?" → "root ile devam")*
**Karar:** Sunucuda ([root@185.22.185.202](<mailto:root@185.22.185.202>)) günlük yönetim root hesabıyla yapılmaya devam eder. Mevcut SSH ayarı korunur: root yalnız SSH anahtarıyla girer (`PermitRootLogin without-password`), parolayla giriş kapalıdır (`PasswordAuthentication no`). `aidexa` hesabı değiştirilmez (sudo ve anahtar eklenmez).
**Gerekçe:** Kullanıcı tercihi; mevcut anahtarla root girişi çalışıyor.
**Reddedilen:**

* aidexa hesabı yönetici olsun (sudo + SSH anahtarı; sonra root SSH girişi kapatılır).
* Kişisel 'taylan' hesabı açılsın.

**Şema:**

```
Sunucu girişi: root → yalnız SSH anahtarı · parolayla giriş kapalı
aidexa hesabı: değişiklik yok (sudo yok, anahtar yok)
```

### A-07 · Canlı Keycloak'ta yetkiler rol gruplarıyla

**11.12.2026 · Canlı yetkiler** *(Sunucu düzeni sohbeti; kaynak soru: "Canlı Keycloak'ta (realm aidexa) yetkiler nasıl verilsin?" → "Rol gruplarıyla")*
**Karar:** Canlı realm `aidexa`'da yetkiler kişilere tek tek değil, rol grupları üzerinden verilir (ör. personel, yonetici, uygulama grupları). `taylan` hesabına bugün tek tek atanmış 32 rol gruplara taşınır. Yeni personel ilgili gruba eklenerek yetkilendirilir. Grup listesi kullanıcı onayına sunulur; canlı realm `aidexa`'ya yönetici onayıyla uygulanır (A-66).
**Gerekçe:** Yeni personel tek adımda yetkilendirilir; yetkiler tek yerden yönetilir ve denetlenir.
**Reddedilen:**

* Bugünkü gibi tek tek roller.

**Şema:**

```
Roller → Gruplar → Kişi
  access-* (29) + portal-access → personel / uygulama grupları
  portal-admin                 → yonetici grubu
Sıra: aidexa-test'te kur → grup listesi onayı → canlıya onayla uygula
```

### A-08 · MFA: Yönetici Ayarlar'ında rol bazında aç/kapat

**11.12.2026 · MFA ayarı** *(Sunucu düzeni sohbeti; kaynak sorular: "MFA açma/kapama ayarı nerede olsun ve kimin için geçerli olsun? (Varsayılan: kapalı)" → "Yönetici Ayarlar'ında rol bazında"; "MFA varsayılan kapalı olunca yönetici ekranları (Yönetici Ayarlar, İK) nasıl açılsın?" → "Yalnız yönetici rolü varsayılan açık"; kullanıcı talimatı: "bunu ayarlarda açılır kapanır yapacaktık. oradan seçecektik. şuan varsayılan mfa pasif")*
**Karar:**

* MFA (telefon uygulamasıyla 6 haneli kod) Yönetici Ayarlar ekranında rol bazında açılıp kapatılır (açılır kapanır anahtar). Ayarı yönetici yapar.
* Varsayılan: MFA pasif. Personel ve diğer tüm roller kapalı başlar; yalnız yönetici rolünde (portal-admin) MFA açık başlar.
* Yönetici ekranları (Yönetici Ayarlar, İK) MFA ister; bugünkü güvenlik kuralı korunur.
* Canlı realm `aidexa`'da yönetici onayıyla uygulanır (A-66).

**Gerekçe:** MFA ihtiyacı rolden role değişir; yönetici ekranlarının MFA'lı kalması ayar ekranına erişimi ve güvenliği korur.
**Reddedilen:**

* Her personel kendi ayarlarından açıp kapatır.
* İkisi birden (rol zorunluluğu + kişisel ayar).
* Hepsi kapalı; yönetici ekranları MFA'sız açılır.
* Hepsi kapalı; yönetici rolünün MFA'sı kurulumda Keycloak'tan bir kez açılır.

**Şema:**

```
Yönetici Ayarlar › Güvenlik › MFA (rol bazında)
  yönetici (portal-admin)  [● AÇIK ]  ← varsayılan açık
  personel                  [○ kapalı]
  diğer roller             [○ kapalı]
Yönetici ekranları → MFA ister
Sıra: aidexa-test'te kur ve dene → canlıya onayla
```Test  : aidexa-test'te MFA + test.yonetici ile deneme (A-01/7, A-05)
```

### A-09 · Klasör denetimi: sil, taşı, düzenle

**11.12.2026 · Klasör denetimi** *(Sunucu düzeni sohbeti; kaynak soru: "Klasör denetimi tablosundan hangileri onaylı? (A hemen tek paket; B ayrı bakım penceresinde; C sahibine/ayrı iş)" → "A, B, C3"; kullanıcı talimatı: "klasör yığınımıza bakılıp eklenmesi çıkartılması gerekli olanları tespit edilmesi ve profesyonel hale getirilmesi")*
**Karar:**

* Genel kural: uygulama ve compose `/opt/aidexa`, veriler `/var/lib/aidexa/<ortam>`, ayarlar ve gizli dosyalar `/etc/aidexa/<ortam>`.
* A (canlıyı etkilemez, hemen; A-01 silme kuralına göre kalıcı silme): 28 boş uygulama iskeleti (`/opt/aidexa/projects/*/*`, project-proposal-studio hariç), `/var/lib/aidexa/projects`, `/var/lib/aidexa/portal`, `/etc/aidexa/projects`, `/opt/aidexa/identity/deploy` ve `releases`, `/opt/aidexa/arsiv` (raporlar `/opt/aidexa/yedek/raporlar`'a taşınır), `/var/www/aidexa/belgekocan.eski-20261207`, `test/portal/compose.yaml.yedek-20261211` silinir; `/srv/aidexa-backups` → `/opt/aidexa/yedek/srv-yedekleri`; eski portal 1.1.0 (`aidexa-portal-portal-1`, trafik almıyor) durdurulur ve `portal/deploy` silinir; durmuş `pre-admin` ve `pre-review` konteynerleri ile kullanılmayan imajlar (portal 1.0.0, 1.0.2, 1.1.0, portal-base v136, candidate 1.3.6 ve 1.3.6-review1, aidexa-acceptance-python local ve browser) silinir; kullanılmayan imaj katmanları ve derleme önbelleği temizlenir.
* B (canlıyı kısa yeniden başlatır; komutlar hazırlanır, uygulama saatini kullanıcı belirler): B1 canlı portal compose `/opt/aidexa/canli/portal`, ayarlar `/etc/aidexa/canli/portal`, veri `/var/lib/aidexa/canli/portal`; B2 servisler → `/opt/aidexa/canli/servisler` (proje adı sabit); B3 Keycloak → `/opt/aidexa/ortak/identity` (veritabanı `/var/lib/aidexa/identity`'de kalır); B4 Keycloak temaları v110–v116: kullanılan bulunur, diğerleri silinir; B5 Nginx `sites-available/default` → `aidexa-canli.conf`.
* C3: depo kökündeki 47 `test-results-core*.txt` ve 12 PNG ayrı PR ile kökten kaldırılır (git geçmişinde kalır).
* Sahibine sorulacaklar (silinmez): DF Project Studio (`project-proposal-studio` 978 MB, `aidexa-dfps-*` 9 konteyner, 5 volume, 1 ağ); `/home/aidexa/projeler`.

**Gerekçe:** Klasör yığını tek seferde temizlenir; düzen uygulama/veri/ayar ayrımına oturur.
**Reddedilen:**

* —

**Şema:**

```
/opt/aidexa/      canli/ test/ ortak/ kaynak/ yedek/      (uygulama + compose)
/var/lib/aidexa/  canli/ test/ identity/                  (veri)
/etc/aidexa/      canli/ test/ ortak/                     (ayar + gizli)
A: hemen (silme) · B: bakım penceresi (onay + saat) · C3: depo PR · DFPS: sahibine
```

### A-10 · Rol grupları listesi: personel, yonetici ve 10 modül grubu

**12.12.2026 · Rol grupları listesi** *(Sunucu düzeni sohbeti; kaynak soru: "Bu grup yapısı (personel, yonetici ve 10 modül grubu) onaylı mı? Onaylarsanız canlıya taşıma (2.8) aynı yapıyla hazırlanır." → "Onaylıyorum"; A-07'nin grup listesi onayı)*
**Karar:** Keycloak'ta yetkiler şu 12 grupla verilir (test realm `aidexa-test`'te kuruldu ve denendi; canlı realm `aidexa`'ya aynı yapıyla, ayrıca onayla taşınır — iş listesi 2.8):

* `personel` → `portal-access`
* `yonetici` → `portal-admin`
* `modul-kuresel-arastirma` → access-grant-research, access-training-exercise-research
* `modul-proje-gelisim` → access-project-proposal-studio
* `modul-sosyal-yardim` → access-e-social-review, access-household-analysis, access-aid-decision-support, access-cash-aid-tracking, access-international-student-registration, access-periodic-aid
* `modul-giyim-magaza` → access-clothing-size-request, access-clothing-performance, access-store-appointment
* `modul-uyum-kalite` → access-data-protection, access-quality-management, access-feedback-satisfaction
* `modul-bilgi-belge-arsiv` → access-serial-document-control, access-corporate-archive, access-digital-instruction-notice, access-documentation
* `modul-idari-varlik` → access-facility-management, access-fixed-assets, access-asset-custody, access-fleet-management, access-occupational-safety (İSG; canlıya yönetici onayıyla)
* `modul-afet-acil` → access-disaster-emergency
* `modul-egitim-yetkinlik` → access-training-competency
* `modul-mali-bagis` → access-restricted-donation, access-donation-box, access-invoice-payment

Yeni personel `personel` grubuna ve ihtiyacı olan modül gruplarına eklenir; yönetici ekranları için ayrıca `yonetici` grubuna. Test hesapları (A-05): test.personel = personel + 10 modül; test.ik = personel + yonetici; test.yonetici = personel + yonetici + 10 modül; test.inceleme = personel; test.yetkisiz = grup yok.
**Gerekçe:** Modül bazında grup, yeni personeli az adımda yetkilendirir ve Uygulama Merkezi'ndeki 10 modül düzeniyle aynıdır.
**Reddedilen:**

* Uygulama bazında 29 ayrı grup.
* Değişiklik.

**Şema:**

```
Kişi → personel (portal-access)
     → modul-* (10 grup, toplam 29 uygulama rolü)
     → yonetici (portal-admin) — yalnız yönetici ekranları için
aidexa-test'te kuruldu → canlı aidexa'ya onayla (2.8)
```

### A-11 · Çıkış onayı portalda; Keycloak çıkış ekranı çıkmaz

**12.12.2026 · Çıkış onayı** *(Sunucu düzeni sohbeti; kaynak soru: "Çıkış onayı nerede sorulsun?" → "Portalda sorulsun, Keycloak ekranı hiç çıkmasın"; kullanıcı talimatı: "çıkışa basınca bu çıkıyor. Oturumu kapata basınca çıkıyor ama burada birşey daha olmalı. birde Oturumu Kapatmak istemediğimizde dönüş yapması gerekli")*
**Karar:** Çıkış düğmesine basılınca portalın kendi penceresi açılır: "Oturumu kapatmak istiyor musunuz?" ve iki düğme — **Vazgeç** (pencere kapanır, kullanıcı olduğu sayfada kalır) ve **Oturumu kapat** (oturum kapanır, doğrudan giriş sayfasına dönülür). Portal Keycloak çıkış isteğinde `id_token_hint` gönderir; Keycloak'ın kendi "Oturum kapatılıyor — Çıkış yapmak istiyor musunuz?" ekranı görünmez. Uygulama Merkezi ve personel paneli (Benim Sayfam) aynı davranır.
**Gerekçe:** Vazgeçme imkânı verilir ve kullanıcı iki ayrı onay ekranı görmez.
**Reddedilen:**

* Keycloak ekranı kalsın, temaya Vazgeç düğmesi eklensin.

**Şema:**

```
[Çıkış] → Portal penceresi: "Oturumu kapatmak istiyor musunuz?"
   [Vazgeç] → aynı sayfada kalır
   [Oturumu kapat] → POST /cikis → Keycloak logout (id_token_hint, soru yok) → /giris
```

### A-12 · Benim Sayfam'da çıkış profil menüsünde

**12.12.2026 · Benim Sayfam çıkışı** *(Sunucu düzeni sohbeti; kaynak soru: "Benim Sayfam (personel paneli) şu an hiç çıkış düğmesi içermiyor. Profil düğmesi yalnızca 'Personel kartım'ı açıyor. Çıkış nereye eklensin?" → "Profil menüsüne 'Oturumu kapat'")*
**Karar:** Benim Sayfam'daki profil düğmesi küçük bir menü açar: "Personel kartım" (bugünkü gibi çalışır) ve "Oturumu kapat". "Oturumu kapat" A-11'deki onay penceresini açar ("Oturumu kapatmak istiyor musunuz?" · Vazgeç / Oturumu kapat); davranış Uygulama Merkezi ile aynıdır.
**Gerekçe:** Uygulama Merkezi ile aynı yer ve aynı onay penceresi.
**Reddedilen:**

* Sol menünün en altına çıkış satırı.
* Üst çubuğa ayrı Çıkış düğmesi.

**Şema:**

```
[Profil] → Personel kartım
         → Oturumu kapat → A-11 onay penceresi (Vazgeç / Oturumu kapat)
```

### A-13 · Portal oturumu: arka planda sessiz yenileme + 15 dakikalık erişim anahtarı

**12.12.2026 · Oturum sürdürme** *(Sunucu düzeni sohbeti; kaynak sorular: "Portal oturumu nasıl sürdürülsün? Şu an 5 dakikada erişim anahtarı bitiyor ve kullanıcı girişe dönüyor." → "İkisi birden"; "Erişim anahtarı süresi kaç dakika olsun?" → "15 dakika"; kullanıcı sorusu: "neden sürekli çerez ile ilgili sorun yaşıyoruz? başka sitelere bin kez de girsek çerez ile ilgili sorun yaşanmıyor ve hemen girilebiliyor")*
**Karar:**

* Portal girişte Keycloak'tan aldığı yenileme anahtarını (refresh token) yalnız sunucu tarafındaki oturumda saklar; tarayıcıya gönderilmez.
* Erişim anahtarının süresi dolunca (introspection `active=false`) portal arka planda yenileme anahtarıyla yeni erişim anahtarı alır, oturumu günceller ve isteği sürdürür; kullanıcı girişe dönmez. Uygulama Merkezi, Benim Sayfam ve API istekleri aynı davranır.
* Yenileme başarısız olursa (Keycloak oturumu bitmiş, kullanıcı devre dışı, yetki geri alınmış) oturum temizlenir ve temiz giriş yapılır; döngü oluşmaz. Yeni anahtar da aynı denetimlerden (sub, aud, iss, azp, roller) geçer; güvenlik denetimi gevşetilmez.
* Keycloak erişim anahtarı süresi 15 dakika olur (realm ayarı Access Token Lifespan = 15 dk). Canlı realm `aidexa`'da yönetici onayıyla (A-66).
* Sıra: kod (dal + PR) → otomatik kontroller → yayımlanmaya hazır sürüm → yönetici onayı → canlı (A-66).

**Gerekçe:** Kullanıcı 5 dakikada bir girişe düşmez; yetki değişiklikleri en geç 15 dakikada etkili olur.
**Reddedilen:**

* Yalnız sessiz yenileme (anahtar süresi 5 dk kalır).
* Yalnız Keycloak'ta anahtar süresini uzatma.
* 30 dakika.
* 10 dakika.

**Şema:**

```
Giriş → erişim anahtarı (15 dk) + yenileme anahtarı (sunucu oturumunda)
Her istek → introspection
   aktif      → devam
   süre dolmuş → yenileme → başarılı: yeni anahtar, devam
                          → başarısız: oturum temizlenir → /giris
Test (aidexa-test) → onay → canlı (aidexa)
```

### A-14 · Onaylı arayüzler aynen: girişte V8 Benim Sayfam, Çalışma Sayfam V10; örnek veriler gerçek veriyle değişir

**12.12.2026 · Onaylı arayüzlerin entegrasyonu** *(Sunucu düzeni sohbeti; kullanıcı talimatı: "Bu tasarımlar tarafımızca onaylanmıştır. Yeniden tasarlanmayacak ve mevcut görünümleri değiştirilmeyecektir. Personel giriş yaptıktan sonra Benim Sayfam V8 açılmalıdır. Çalışma Sayfam'a geçtiğinde V10 arayüzü kullanılmalıdır. Bütün modüllerde SVG ikonlar, yana açılan modül menüleri, alt menüler, listelemeler, detaylı filtrelemeler, dashboard, veri tabloları ve kayıt pencereleri onaylı tasarım standardında olmalıdır. Prototiplerdeki örnek verileri gerçek veritabanı ve API bağlantılarıyla değiştir. Mevcut işlevleri ve sunucuda gerçekleştirdiğin düzeltmeleri koru. Öncelikle [test.aidexacore.org.tr](<http://test.aidexacore.org.tr>) üzerinden bu ekranların entegrasyonunu gerçekleştir. Ardından her ekranın çalıştığı URL'yi, ekran görüntüsünü, entegrasyon durumunu ve kalan eksiklikleri raporla. Canlı sisteme müdahale etme."; önceki sorular: "Testte hedef arayüz hangisi olsun?" → "V10 Birleşik"; "Benim Sayfam'ı dolu görebilmeniz için test.personel'e test veritabanında sentetik bir personel kaydı açılsın mı?" → "Hayır, İK ekranından ben gireceğim")*
**Karar:**

* Onaylı tasarımlar (V8 Benim Sayfam `reference/AIDEXA-Benim-Sayfam-V8.html`; V10 Çalışma Sayfam ve V10 Birleşik `ui/AIDEXA-V10-Logo-Birlesik-Prototip.html`) yeniden tasarlanmaz ve mevcut görünümleri değiştirilmez. Prototip dosyalarına dokunulmaz; gerçek veriye bağlı sürümü yapılır.
* Personel giriş yaptıktan sonra Benim Sayfam V8 açılır (V8'in kendi menüsü prototipteki gibi kalır; "Çalışma Alanına Geçiş Yapınız" düğmesi A-15 ile kaldırıldı). Çalışma Sayfam'a geçildiğinde V10 arayüzü kullanılır (`/panel`; eski Uygulama Merkezi'nin yerine); V10 menüsündeki Benim Sayfam ile geri dönülür.
* Bütün modüllerde SVG ikonlar, yana açılan modül menüleri, alt menüler, listelemeler, detaylı filtrelemeler, dashboard, veri tabloları ve kayıt pencereleri onaylı tasarım standardındadır. Modül menüsünde yalnız kullanıcının yetkili olduğu grup ve uygulamalar görünür.
* Prototiplerdeki örnek veriler gerçek veritabanı ve API bağlantılarıyla değiştirilir. Gerçek kaynağı henüz olmayan panolar yerinde kalır ve tasarımın boş durum görünümüyle gösterilir; sahte sayı veya kayıt gösterilmez; bunlar "kalan eksik" olarak raporlanır.
* Mevcut işlevler ve sunucuda yapılan düzeltmeler korunur (A-11, A-12, A-13, Türkçe erişim yok sayfaları, CSP, CSRF).
* Entegrasyon A-66 akışıyla yapılır: dal + PR → otomatik kontroller (geçici/izole ortam) → yayımlanmaya hazır sürüm → yönetici onayı → canlı. Her sürümde ekranın çalıştığı URL, entegrasyon durumu ve kalan eksiklikler raporlanır.
* Personel kayıtları sentetik açılmaz; gerçek kayıtları kullanıcı İK ekranından girer (A-34).

**Gerekçe:** Onaylı tasarımlar gerçek veriyle, değiştirilmeden kullanılır.
**Reddedilen:**

* V8 menüsünün değiştirilmesi ve geçiş düğmesinin kaldırılması.
* Örnek veri panolarının gizlenmesi.
* Sentetik personel kaydı.

**Şema:**

```
Giriş → Benim Sayfam V8 (/panel/people-v1/me/home-ui)
          │ "Çalışma Alanına Geçiş Yapınız" / menü "Çalışma Sayfam"
          ▼
        Çalışma Sayfam V10 (/panel)
          ├ Menü: Ana Sayfa · Benim Sayfam · Bildirimler · Ayarlar
          └ MODÜLLER (yalnız yetkili) › yana açılan menü › uygulama
Veri: örnek → gerçek DB/API; kaynak yoksa boş durum + rapor
PR → otomatik kontroller → sürüm → yönetici onayı → canlı → rapor (URL, durum, eksikler)
```"Çalışma Alanına Geçiş Yapınız" düğmesi: yok
```

### A-15 · Benim Sayfam'da "Çalışma Alanına Geçiş Yapınız" düğmesi kaldırılır

**13.12.2026 · Geçiş düğmesi** *(Sunucu düzeni sohbeti; kullanıcı talimatı (düğmenin ekran görüntüsüyle): "altında menü var zaten buna ne gerek var. kaldırılacak")*
**Karar:** Benim Sayfam V8'deki "Çalışma Alanına Geçiş Yapınız" düğmesi ve altındaki "Tek oturum · Güvenli çalışma alanı" yazısı kaldırılır. Çalışma Sayfam'a (V10, `/panel`) geçiş sol menüdeki "Çalışma Sayfam" öğesiyle yapılır. V8'in diğer görünümü değişmez (A-14).
**Gerekçe:** Sol menüde aynı geçiş zaten var.
**Reddedilen:**

* Düğmenin prototipteki gibi kalması (A-14'ün ilk metni).

**Şema:**

```
Benim Sayfam V8
  Sol menü: Benim Sayfam · Çalışma Sayfam (→ /panel, V10) · Bildirimler · Ayarlar
  Başlık alanı: [Çalışma Alanına Geçiş Yapınız] ✖ kaldırıldı
```

### A-16 · Sol menü: daraltma düğmesi üstte (≡‹ ikonu); alt menüler üzerine gelince açılır, tek menü açık, hızlı geçiş

**13.12.2026 · Sol menü davranışı** *(Sunucu düzeni sohbeti; kullanıcı talimatı (kenar düğmesi ve ≡‹ ikonu görselleriyle): "bu çok ortada. bunu yukarı almak gerekli. birde bu şekilde yapmak gerekli."; "Menüler üzerine geldiğinde açılmalı ve üzerinden gittiğinde kapanmalı. bir menüden bir menüye geçişte diğer menüler kapanmalı. Menüler arasında geçişte yavaşlık var. onunda çözülmesi gerekli."; kaynak soru: "daraltma düğmesi (≡‹ ikonu) nerede dursun?" → "Menünün üstünde, ilk başlık hizasında")*
**Karar:**

* Sol menünün daraltma düğmesi menünün ortasındaki kenar düğmesinden kaldırılır; menünün üstünde, ilk başlık (ÇALIŞMA ALANI / ÇALIŞMA ALANIM) hizasında, başlığın sağında durur. İkon: üç yatay çizgi + sola ok (≡‹); menü daraltıldığında üç çizgi + sağa ok (≡›). V10 Çalışma Sayfam ve V8 Benim Sayfam aynı.
* Modül menüleri (yana açılan menüler ve alt menüler) fare üzerine gelince açılır, fare menüden ayrılınca kapanır. Bir menüden diğerine geçildiğinde diğer menüler kapanır; aynı anda tek menü açıktır.
* Menüler arası geçişteki yavaşlık giderilir: açılma ve kapanma gecikmesiz/anında hissedilir.
* Klavye ve dokunmatik ekranda menüler tıklama/Enter ile de açılır; Esc ve dış tıklama kapatır (mevcut erişilebilirlik korunur).

**Gerekçe:** Düğme kolay bulunur; menüler arasında hızlı ve tek odaklı gezinme.
**Reddedilen:**

* Üst çubukta, logonun yanında.
* Menü kenarında, en üstte.

**Şema:**

```
┌ Sol menü ──────────────────┐
│ ÇALIŞMA ALANI        [≡‹]   │  ← daraltma (daralınca ≡›)
│   ...                        │
│ MODÜLLER                     │
│   Grup A  ─hover→ [alt menü] │  ← üzerine gelince açılır
│   Grup B  ─hover→ A kapanır   │  ← tek menü açık, anında
└─────────────────────────────┘
```

### A-17 · Personel ve Organizasyon MODÜLLER'in en üstünde; YÖNETİM ayrı bölüm, yalnız yöneticiye

**13.12.2026 · Yönetim ekranlarının ve Personel ve Organizasyon'un yeri** *(Sunucu düzeni sohbeti; kullanıcı talimatları: "Ayrıca Personel ve Organizasyon Modülü yok. yönetim ekranları yok."; "ayrıca Personel ve Organizasyonda bir Modül Neden Modüllerin içinde değil de en altta olsun . Bence en üstte olsun."; kaynak soru: "Yönetim ekranları … nerede görünsün?" → "V10 menüsünde ayrı 'YÖNETİM' bölümü")*
**Karar:**

* **Personel ve Organizasyon** bir modüldür: V10 sol menüsünde MODÜLLER bölümünün **en üstünde** (ilk modül) yer alır. Diğer modüller gibi yandan açılır ve kendi sekmesinde açılır (A-18). Alt ekranları: Personel ve Organizasyon (`/panel/people-v1/admin/ui`), İçerik, Şehir, Takvim, Gelişim, Destek, Geri bildirim, Saklama (`/panel/people-v1/admin/<ad>-ui`). Yalnız yönetici rolü (portal-admin; test.ik ve test.yonetici) olanlara görünür ve personel modülü bağlıyken gösterilir.
* **YÖNETİM** ayrı bölümdür, menünün **en altında** durur (A-20), yalnız yöneticiye görünür: Kullanıcılar ve Roller / MFA (Yönetici Ayarlar, `/admin`; yönetici servisi açıkken) ve Ortak Tanımlar (A-20).
* Ekranların kendi güvenlik kuralı korunur: yönetici rolü + MFA (acr) + son yönetici işleminden itibaren 2 saat içinde doğrulama (kayan pencere; varsayılan 120 dk, yönetim panelinde "Oturum ve güvenlik" bölümünden 15–480 dk ayarlanır; güncelleme: 16.12.2026). Menü görünürlüğü yetki değildir.
* Açılma sırası: aidexa-core PR 18 (birleşti) → test yönetim kapısı ve sertifikalar → 2.5 MFA → yönetici servisi.

**Gerekçe:** Personel ve Organizasyon diğer modüllerin kullandığı temel modüldür; sistem yönetimi ise ayrı ve en alttadır.
**Reddedilen:**

* Personel ve Organizasyon'un YÖNETİM bölümünde olması.
* V8 üst çubukta "Yönetim" düğmesi.

**Şema:**

```
ÇALIŞMA ALANI  Ana Sayfa · Benim Sayfam · Bildirimler
MODÜLLER      1. Personel ve Organizasyon (yalnız yönetici)  ← en üstte
              2–11. diğer modüller (yetkili olanlar)
…
en alt:       Ayarlar · YÖNETİM (Kullanıcılar ve Roller/MFA · Ortak Tanımlar)
```

### A-18 ·### A-18 · Ana modüller yandan açılır (aşağı uzama yok); her ana modül kendi web sayfasında (yeni sekme), tekrar tıklanınca açık sayfasına geçilir

**13.12.2026 · Modül menüsü ve modül sayfaları** *(Sunucu düzeni sohbeti; kullanıcı talimatı: "menüler aşağıya doğru uzuyorda uzuyor. ana modül menüsüne basında menüler yandanda çıksa. oradan da seçsem. ayrıca bir modüle bastığımda o modüle ait menülerin olduğu yeni bir web sayfası açılsa. her menü için böyle bir sayfa açılırsa birisini kapatıp diğerine geçmeyiz."; kaynak sorular: "Yeni sekme hangi düzeyde açılsın?" → "Ana modül (grup) düzeyinde"; "Aynı ana modüle tekrar tıklanınca ne olsun?" → "Zaten açık olan sayfasına geçilsin")*
**Karar:**

* Çalışma Sayfam (V10) sol menüsünde ana modüller (10 grup) aşağı doğru açılmaz (menü içinde genişleme/akordeon yok). Ana modüle gelinince veya tıklanınca uygulamaları yanda açılır (A-16: tek menü açık, hızlı); seçim oradan yapılır.
* Her ana modül kendi web sayfasında (tarayıcıda yeni sekme) açılır: ana modül ya da onun bir uygulaması seçilince o modülün sayfası açılır. Modül sayfasının sol menüsünde yalnız o ana modülün uygulamaları ve bölümleri bulunur (V10 modül sayfası standardı). Çalışma Sayfam ilk sekmede açık kalır; bir modülü kapatıp diğerine geçmek gerekmez.
* Aynı ana modüle tekrar tıklanınca zaten açık olan sayfasına geçilir; aynı modül için ikinci sayfa açılmaz (modül başına tek web sayfası; en fazla 10).
* Modül sekmesinden ana menüye geçiş (13.12.2026; kullanıcı talimatı: "sekmede de ana menüye geçiş olmalı. yani ana menü var ama üzerine basıldığında bizi ilk karşılayan tüm sliderin olduğu menüye geçiş yapmalı"): modül sekmesindeki "Ana Sayfa" öğesi, tüm sol menünün bulunduğu ilk Çalışma Sayfam sekmesine geçer; o sayfa yeniden yüklenmez. O sekme kapatılmışsa Çalışma Sayfam yeni sekmede açılır. V8 Benim Sayfam'daki "Çalışma Sayfam" öğesi de açık Çalışma Sayfam sekmesine geçer.
* Oturum tüm sayfalarda ortaktır; her sayfada yeniden giriş gerekmez. Yetki kuralları değişmez (yalnız yetkili modüller ve uygulamalar).

**Gerekçe:** Menü kısa kalır; personel birden çok modülde aynı anda çalışır.
**Reddedilen:**

* Her uygulama ayrı sekme.
* Her tıklamada yeni web sayfası.

**Şema:**

```
[Sekme 1] Çalışma Sayfam
   MODÜLLER: Sosyal Yardım ─hover/tık→ [yan menü: E-Sosyal İnceleme …]
                                         └ seç → [Sekme "Sosyal Yardım"] (yoksa aç, varsa geç)
[Sekme 2] Sosyal Yardım Hizmetleri — sol menü: yalnız bu modülün uygulamaları/bölümleri
[Sekme 3] Giyim Yardımı …
```

### A-19 · Test ortamına otomatik kurulum (sunucudaki zamanlayıcı; yalnız test)

**13.12.2026 · Test kurulum yöntemi** *(Sunucu düzeni sohbeti; kullanıcı sorusu: "sunucuya neden kurulmuyor?", "o zaman sunucuya erişim vereyim"; kaynak soru: "Test ortamına kurulum sizsiz nasıl yapılsın?" → "Sunucuda test otomatik kurulumu")*
**Karar:** Sunucuda her 3 dakikada çalışan zamanlayıcı (`aidexa-test-otomatik-kurulum.timer`, betik `deploy/test/otomatik-kurulum.sh`) GitHub `main` dalını denetler. Yeni commit varsa: `/opt/aidexa/kaynak` yalnız ileri sarmayla (ff-only) eşitlenir (elle değişiklik varsa durur), `aidexa/portal:test-<commit>` imajı derlenir, yalnız test portalı yeni imaja geçer; sağlık denetimi (giriş 302, konteyner çalışıyor, hata kaydı yok) geçmezse önceki imaja dönülür. Canlıya dokunmaz; sunucuya dışarıdan erişim açılmaz; Claude'a sunucu erişimi verilmez. Kayıt `/opt/aidexa/yedek/raporlar/test-otomatik-kurulum.log`. Kullanılmayan eski test imajlarından en yeni 3'ü tutulur. Canlı kurulum her zaman ayrı onayla, elle yapılır.
**Gerekçe:** Birleştirilen her sürüm komut beklemeden testte görülür; geniş sunucu yetkisi gerekmez.
**Reddedilen:**

* GitHub Actions ile kısıtlı SSH anahtarıyla kurulum.
* Şimdiki gibi her kurulumda elle komut.
* Claude'a sunucu erişimi verilmesi.

**Şema:**

```
PR → CI yeşil → main
        ↓ (en geç 3 dk)
Sunucu zamanlayıcısı: fetch → ff-only → imaj test-<commit> → test portalı
        ↓ sağlık denetimi
   geçti → TAMAM (kayıt)   geçmedi → önceki imaj
Canlı: dokunulmaz (ayrı onay)
```

### A-20 · Ayarlar ve tanımlar üç katmanda; menü iskeleti (Ayarlar ve YÖNETİM en altta)

**13.12.2026 · Ayar ve tanım düzeni** *(Sunucu düzeni sohbeti; kullanıcı soruları: "Tanımlar menüsü gerekebilir mi ? her modülün ayarlar ve tanımlar menüsü kendisinde mi olacak? sadece tüm modülleri ilgilendiren ayarlar slider de mi olacak ?", "globalde profesyonel olan nedir?", "Ayarları ve Yönetimi en alta almak gerekli"; kaynak sorular: "AIDEXA'da ayar ve tanımlar bu üç katmanla mı düzenlensin?" → "Üç katman"; "Modül sekmesinin sol menüsü nasıl olsun?" → "Üstte Ana Sayfa, Benim Sayfam, Bildirimler; ortada modül; en altta Ayarlar ve Tanımlar + Ayarlar + YÖNETİM")*
**Karar:**

* Ayar ve tanımlar üç katmandır (Dynamics 365 User options / System administration / modül Setup; Odoo Settings / uygulama Configuration; SAP customizing / ana veri ayrımı):
  1. **Kişisel Ayarlar** — her kullanıcının kendi tercihleri (bildirim, şehir, görünüm). Herkese görünür.
  2. **YÖNETİM** (genel) — Kullanıcılar ve Roller, MFA, sistem ayarları ve **Ortak Tanımlar** (birden çok modülün kullandığı tanımlar: birimler, şubeler, il/ilçe, kurum bilgisi, resmî tatiller ve takvim, bildirim şablonları). Yalnız yöneticiye.
  3. **Modülün Ayarlar ve Tanımları** — yalnız o modülü ilgilendiren ayarlar ve tanımlar (örn. Belge Koçan'da belge türleri, depolar, onay akışları — K-90; Sosyal Yardım'da yardım türleri). Yalnız o modülün yöneticisine.
* Kural: birden çok modülün kullandığı tanım YÖNETİM › Ortak Tanımlar'da tek yerde tutulur, modüller okur, kopyalanmaz. Tek modüle özgü tanım modülün kendi içindedir.
* Ana menü (Çalışma Sayfam) iskeleti: üstte ÇALIŞMA ALANI (Ana Sayfa, Benim Sayfam, Bildirimler); ortada MODÜLLER (Personel ve Organizasyon en üstte, A-17); **en altta Ayarlar ve YÖNETİM**.
* Modül sekmesi (A-18) menü iskeleti: üstte Ana Sayfa, Benim Sayfam, Bildirimler; ortada o modülün uygulamaları ve bölümleri; **en altta** o modülün **Ayarlar ve Tanımlar**ı (modül yöneticisine), **Ayarlar** ve **YÖNETİM** (yöneticiye).
* Sol menüde (slider) "MODÜLLER" başlığı yazılmaz; modüller başlıksız listelenir (kullanıcı talimatı: "birde slider de MODÜLLER yazmamalı.").
* Modüllerin "Ayarlar ve Tanımlar" ekranları o modülün servisi yapıldıkça eklenir; servisi olmayan modüllerde öğe gösterilmez. Modül yöneticisi rolü modül tasarımında belirlenir.

**Gerekçe:** Dünyadaki kurumsal yazılımların düzeni; ortak tanımlar tek kaynakta, modül tanımları modülde.
**Reddedilen:**

* Tüm ayar ve tanımların tek yerde (YÖNETİM) olması.
* Ortak tanımların her modülde ayrı tutulması.
* Modül sekmesinde yalnız Ana Sayfa + modül.

**Şema:**

```
Ana menü                         Modül sekmesi
ÇALIŞMA ALANI                     Ana Sayfa · Benim Sayfam · Bildirimler
  Ana Sayfa·Benim Sayfam·Bildirim  <modülün uygulamaları ve bölümleri>
MODÜLLER                          …
  Personel ve Organizasyon        ── en alt ──
  … diğer modüller                Ayarlar ve Tanımlar (modül yöneticisi)
── en alt ──                       Ayarlar
Ayarlar (kişisel)                 YÖNETİM (yönetici)
YÖNETİM: Kullanıcılar ve Roller · MFA · Ortak Tanımlar
```

### A-21 · Yönetici ekranlarında MFA süresi 15 dakika; süre dolunca yeniden doğrulama istenir

**13.12.2026 · Yönetici yeniden doğrulaması** *(Sunucu düzeni sohbeti; test.yonetici ile* `/admin` *"Yasak" sayfası (MFA kodu girildikten \~5 dk sonra); kaynak sorular: "Yönetici ekranında MFA süresi dolmuşsa ne olsun?" → "Yeniden doğrulama iste, sonra ekranı aç"; "Yönetici ekranları için doğrulama geçerlilik süresi ne olsun?" → "15 dakika")*
**Karar:**

* Yönetici ekranları (YÖNETİM › Kullanıcılar ve Roller `/admin`; Personel ve Organizasyon yönetim ekranları) MFA ile doğrulanmış giriş ister (A-08); doğrulamanın geçerlilik süresi **15 dakika**dır.
* Süre dolmuşsa veya giriş MFA'lı değilse "Yasak" sayfası gösterilmez: kullanıcı Keycloak'ta yeniden doğrulamaya (parola + telefon kodu) yönlendirilir, başarılı olunca istediği yönetici ekranına dönülür. Yeniden doğrulama başarısız olursa döngü olmaz; Türkçe açıklamalı sayfa gösterilir.
* Yönetici rolü olmayan kullanıcı yeniden doğrulamaya yönlendirilmez; Türkçe "erişim yetkiniz bulunmuyor" sayfası görür.
* Güvenlik kuralının kendisi gevşetilmez (rol + MFA acr + süre denetimi sunucuda kalır). Canlıya yönetici onayıyla (A-66).

**Gerekçe:** Microsoft/Google yönetici ekranlarındaki gibi; kullanıcı hata sayfasında kalmaz, işlem sırasında daha az kesinti.
**Reddedilen:**

* Yalnız Türkçe açıklamalı sayfa.
* 5 dakika.
* 30 dakika.

**Şema:**

```
Yönetici ekranı isteği
  rol yok            → Türkçe "erişim yok"
  MFA yok/15 dk geçti → Keycloak: parola + kod → aynı ekrana dönüş
                         başarısız → Türkçe açıklama (döngü yok)
  MFA ≤ 15 dk        → ekran açılır
```

### A-22 · Keycloak olay kaydı açık, 30 gün saklama (test realm'i)

**13.12.2026 · Keycloak olay kaydı** *(Sunucu düzeni sohbeti; kullanıcı talimatı: "denetim geçmişi kapalıysa açalım"; kaynak soru: "Test realm'inde Keycloak olay kaydı açılsın mı ve kayıtlar ne kadar saklansın?" → "Aç, 30 gün sakla")*
**Karar:**

* Portalın Denetim geçmişi (yönetici panelinden yapılan işlemler) her zaman açıktır; değişiklik yok.
* Keycloak test realm'i `aidexa-test`'te olay kaydı açılır: giriş olayları (başarılı/başarısız giriş, MFA kurulumu, çıkış) ve yönetim olayları (kullanıcı, rol, ayar değişiklikleri). Yönetim olaylarında kayıt içeriği (ayrıntı) tutulmaz.
* Saklama süresi **30 gün**; süre dolan kayıtlar kendiliğinden silinir (KVKK: IP adresi gibi kişisel veri içerir).
* Canlı realm `aidexa` için aynı ayar ayrı onayla.

**Gerekçe:** Giriş ve kimlik değişiklikleri denetlenebilir olur; kişisel veri sınırlı süre tutulur.
**Reddedilen:**

* 90 gün.
* 1 yıl.
* Olay kaydını açmamak.

**Şema:**

```
Portal Denetim geçmişi  : her zaman açık (panel işlemleri)
Keycloak aidexa-test     : giriş olayları + yönetim olayları (ayrıntısız)
Saklama                  : 30 gün → kendiliğinden silinir
Canlı aidexa             : ayrı onay
```

### A-23 · Personel kartında giriş hesabı yalnız "Kullanıcı seç" ile bağlanır; Keycloak kimliği elle yazılmaz

**13.12.2026, güncelleme 14.12.2026 · Personel eşleştirme** *(Sunucu düzeni sohbeti; öneri: "Profesyonel İK sistemlerinde bu kimlik elle yazılmaz. Yönetilen kullanıcılar listesinden 'Kullanıcı seç' kutusuyla seçilir, kimlik de otomatik gelir." → kullanıcı: "bunu yapalım"; kullanıcı sorusu: "neden 05f46795-… diye bir kimlik gerekli ?"; 14.12.2026: "kullanıcıları admin açsın bence" → "Yalnız yönetici, yalnız Yönetim Paneli'nden" (A-70))*
**Karar:**

* Personel ve Organizasyon › Personel kartları › "Yeni personel eşleştir" formunda giriş hesabı **"Kullanıcı seç"** ile belirlenir. "Keycloak subject" metin kutusu yoktur. Kartta "Yeni hesap aç" yoktur; yeni giriş hesabını yönetici Merkezi Yönetim Paneli'nde personel kaydını seçerek açar ve hesap karta otomatik bağlanır (A-70). "Kullanıcı seç" yalnız önceden açılmış hesapları (ör. `taylan`) karta bağlamak içindir.
* **Kullanıcı seç** açılır kutusunda yalnız yönetilen gruptaki (`aidexa-managed-users`) ve henüz personel kartı olmayan hesaplar görünür; her satırda kullanıcı adı ve Keycloak'taki ad soyad (e-posta gösterilmez). Bu yol yeni giriş hesabı oluşturmaz.
* Seçilen hesabın Keycloak kimliği (subject) form tarafından otomatik doldurulur ve kullanıcıya gösterilmez; kayıt kimliğe bağlı kalır (kullanıcı adı / e-posta değişse de bağ kopmaz). Sunucudaki doğrulama korunur: kimlik yönetilen grupta olmalı.
* Liste yalnız yönetici (portal-admin + MFA) ekranında, sunucu tarafında yönetim kapısı üzerinden alınır.
* Alan yardımı (A-28): "Kullanıcı seç" açıklaması.

**Gerekçe:** Kimlik elle yazılmaz, hata ve yanlış kişiye bağlama önlenir.
**Reddedilen:**

* Keycloak kimliğinin elle yazılması.
* Hesapların Excel listesiyle toplu açılması.
* Personel kartından hesap açılması ("Yeni hesap aç").

**Şema:**

```
Yeni personel eşleştir
  Giriş hesabı:  Kullanıcı seç [ aysun.akin — Aysun Akın ▼ ]   (hesap Yönetim Paneli'nden açılmış olmalı, A-70)
     ↓ subject otomatik (gizli)
  Kaydet
```

### A-24 · Personel Sicil Numarası: P + yer kodu (4 hane) + sıra (3 hane); zorunlu, elle girilir, sistem önerir — Tamamlandı

**13.12.2026 · Personel sicil numarası** *(Sunucu düzeni sohbeti; kullanıcı talimatları: "o halde biz kendimiz personel sicil numarası ekleyelim. aynı mantık ?"; "el ile giriş yapılacak şekilde olmalı. Personel Sicil Numarası bunu da işlere ekle"; "zorunlu - kayıttan sonra değişebilir. biçim P3407001 Yani Personel Genel Merkeze bağlı 07 şehir plakası yani antalya 001 ilk personel"; kaynak sorular: Genel Merkez biçimi → "P0034001: Genel Müdürlük birim kodu 0034"; sıra → "Her yer kodu ayrı sayılır"; giriş → "Elle yazılır; sistem sıradaki numarayı önerir ve biçimi denetler"; değiştirme → "Yalnız yönetici (MFA ile) değiştirir, her değişiklik denetim kaydına yazılır" + "Kullanılmış numara başka bir personele verilmez")*
**Karar:**

* Personel kartına **Personel Sicil Numarası** alanı eklenir; **zorunludur** (kart sicil numarasız kaydedilmez).
* **Biçim:** `P` + 4 haneli yer kodu + 3 haneli sıra; toplam 8 karakter (`^P[0-9]{4}[0-9]{3}$`). Örnekler: Akdeniz Bölge Temsilciliği (3407, Antalya) ilk personel **P3407001**; Genel Müdürlük (0034) ilk personel **P0034001**.
* **Yer kodu:** personelin biriminden yukarı doğru ilk Genel Müdürlük, Temsilcilik veya Şube türündeki birimin kodudur (ör. İnsan Kaynakları Müdürlüğü personeli → 0034; Akdeniz › Lojistik ve Dağıtım personeli → 3407). Bu birimin kodu 4 haneli rakam değilse sistem numara önermez ve Türkçe uyarı gösterir.
* **Sıra** her yer kodu için ayrı sayılır (P3407001, P3407002…; P0034001, P0034002…).
* **Giriş:** İK elle yazar; form, kişinin birimine göre sıradaki numarayı önerir (o yer kodunda kullanılmış en büyük sıra + 1). Öneri değiştirilebilir. Sunucu biçimi ve benzersizliği denetler; yanlış biçim veya tekrar eden numara kaydedilmez.
* **Değiştirme:** kayıttan sonra değişir; yalnız yönetici (portal-admin + MFA) değiştirir; her değişiklik denetim kaydına eski ve yeni değerle yazılır.
* **Benzersizlik:** bir numara yalnız bir personele aittir. Kullanılmış numara (değiştirilmiş veya kartı pasif olmuş personelinki dahil) başka bir personele verilmez; kullanılmış numaralar ayrı tabloda tutulur.
* Sicil numarası insanların kullandığı kurumsal kimliktir (belgeler, bordro, raporlar, listeler ve aramada görünür); Keycloak kimliği (subject, A-23) sistemin iç bağlantısıdır ve görünmez.
* Veritabanı değişikliği yeni migration (030) ile; uygulanmış migration'lara dokunulmaz. Mevcut kartlar (test) için alan boş gelir; kart ilk düzenlemede numarasız kaydedilmez. Canlıya yönetici onayıyla (A-66).

**Gerekçe:** Kurumda kullanılan numara biçimi korunur; öneri ve denetim yanlış ve tekrar eden numarayı önler.
**Reddedilen:**

* AIDEXA'nın sicil numarasını kendiliğinden üretmesi.
* Genel Merkez için P3434001 veya P3400001.
* Tüm kurumda tek sıra.
* Sistem önerisi olmadan yalnız elle giriş.
* Birim değişince numara değişikliği uyarısı.

**Şema:**

```
P  3407  001
│   │     └ sıra (her yer kodunda ayrı)
│   └ yer kodu: ilk Genel Müdürlük / Temsilcilik / Şube biriminin kodu (0034, 3407…)
└ Personel
Personel kartı: Sicil No [P3407002] ← öneri, değiştirilebilir · zorunlu · benzersiz
Değiştirme: yönetici + MFA → denetim kaydı · kullanılmış numara tekrar verilmez
```

### A-25 · Birim türleri: başlangıç listesi kodla eklenir, YÖNETİM › Ortak Tanımlar'dan yönetilir; asıl kaynak AIDEXA

**13.12.2026 · Birim türleri** *(Sunucu düzeni sohbeti; kullanıcı talimatları: "birimlerde şöyle bir durum var. direktörlük müdürlük ve birimler ayrı ayrı onu nasıl hallederiz"; "bunu otomatik olarak kodla ekleyelim sonra istediğimizi ekler çıkartır güncelleriz"; "organizasyon yapısı olarak yani"; kaynak sorular: türler → "Kurul, Genel Müdürlük, Koordinatörlük, Merkez" eklensin; çelişki (K-42) → "AIDEXA Ortak Tanımlar asıl kaynak; YOP ve Belge Koçan buradan okur")*
**Karar:**

* Birimlere **Birim türü** alanı eklenir. Başlangıç listesi kodla (migration) eklenir: Kurul, Genel Merkez, Genel Müdürlük, Koordinatörlük, Direktörlük, Müdürlük, Merkez, Birim, Temsilcilik, Şube.
* Liste **YÖNETİM › Ortak Tanımlar › Birim türleri** ekranından yönetilir: yönetici ekler, çıkarır, adını günceller. Bir birimde kullanılan tür silinmez, pasif yapılır (yeni birimde seçilemez, mevcut birimlerde kalır).
* Her türün varsayılan yönetici görevi adı vardır (A-27); Ortak Tanımlar'dan değiştirilir.
* Asıl kaynak AIDEXA Ortak Tanımlar'dır; YOP ve Belge Koçan Yönetimi birim türlerini buradan okur, kendi listesini tutmaz (K-42).
* Personel ve Organizasyon › Organizasyon ekranında birim formunda "Birim türü" seçilir; listede tür sütunu ve türe göre süzgeç bulunur.
* Veritabanı değişikliği yeni migration (029) ile yapılır; uygulanmış migration'lara dokunulmaz. Canlıya yönetici onayıyla (A-66).

**Gerekçe:** Direktörlük, müdürlük ve birim düzeyleri ayrılır; liste kodla başlar, kurum ihtiyaca göre yönetir.
**Reddedilen:**

* Birim türü listesinin YOP'tan alınması.

**Şema:**

```
YÖNETİM › Ortak Tanımlar › Birim türleri (asıl kaynak)
  Kurul · Genel Merkez · Genel Müdürlük · Koordinatörlük · Direktörlük
  Müdürlük · Merkez · Birim · Temsilcilik · Şube      [+ Ekle] [Düzenle] [Pasif yap]
        │ okur                         │ okur              │ okur
  Personel ve Organizasyon        Belge Koçan Yönetimi      YOP
  (Birim formu: Birim türü ▼)
```

### A-26 · Organizasyon ağacı başlangıç verisi (kurum örgüt şemasından)

**13.12.2026 · Organizasyon ağacı** *(Sunucu düzeni sohbeti; kullanıcı örgüt şeması görseli ve talimatı: "İnsan Kaynakları Müdürlüğünün Altına İnsan Kaynakları Yöneticisi birimi de açalım Sonra lazım oldukça ben açacağım. Ama ağaç yapısı bu şekilde. Temsilcilikleri zaten ben açmıştım. Bir tane"; kaynak sorular: "Şube Başkanları ve Danışmanlar nasıl tanımlansın?" → "b+a" (hem birim hem görev); AKEM → "Afrika Koordinasyon ve Eğitim Merkezi (AKEM)"; "0034 Genel Merkez nedir?" → Genel Müdürlük ile aynı birim; kodlar → "Adından kısa kod (YK, GM, KGID, BIM …)")*
**Karar:**

* Organizasyon ağacı migration'daki başlangıç verisiyle (seed) eklenir. Seed tekrar çalıştırılabilir: kodu olan birim atlanır, yalnız eksikler eklenir; kullanıcının açtığı birimler silinmez ve değiştirilmez. Birim adları kurumsal addır, kişisel veri içermez.
* Mevcut birimler kodlarını korur: **0034** "Genel Merkez" → adı **Genel Müdürlük**, türü Genel Müdürlük, üst birimi Yönetim Kurulu; **3407** Akdeniz Bölge Temsilciliği → türü Temsilcilik, üst birimi Şube ve Temsilcilikler.
* Ağaç (kod · ad · tür):
  * YK · Yönetim Kurulu · Kurul
    * SBK · Şube Başkanları · Kurul
    * RDK · Rehberlik ve Denetim Koordinatörlüğü · Koordinatörlük
    * 0034 · Genel Müdürlük · Genel Müdürlük
      * STB · Şube ve Temsilcilikler · Birim
        * 3407 · Akdeniz Bölge Temsilciliği · Temsilcilik
      * OKM · Özel Kalem Müdürlüğü · Müdürlük
      * DAN · Danışmanlar · Birim
      * IIM · İktisadi İşletme Müdürlüğü · Müdürlük
      * KGID · Kaynak Geliştirme ve İletişim Direktörlüğü · Direktörlük
        * BIM · Bağışçı İlişkileri Müdürlüğü · Müdürlük
        * KIM · Kurumsal İletişim Müdürlüğü · Müdürlük
        * PEM · Projeler ve Etkinlikler Müdürlüğü · Müdürlük
      * UID · Uluslararası İlişkiler Direktörlüğü · Direktörlük
        * UFM · Uluslararası Faaliyetler Müdürlüğü · Müdürlük
        * UPFM · Uluslararası Proje ve Fon Müdürlüğü · Müdürlük
        * AKEM · Afrika Koordinasyon ve Eğitim Merkezi (AKEM) · Merkez
      * YAD · Yardım ve Afet Direktörlüğü · Direktörlük
        * YHM · Yardım Hizmetleri Müdürlüğü · Müdürlük
        * LDM · Lojistik ve Dağıtım Müdürlüğü · Müdürlük
        * AKM · Arama Kurtarma Müdürlüğü · Müdürlük
      * YHD · Yönetim Hizmetleri Direktörlüğü · Direktörlük
        * IKM · İnsan Kaynakları Müdürlüğü · Müdürlük
          * IKY · İnsan Kaynakları Yöneticisi · Birim
        * MIFM · Mali İşler ve Finans Müdürlüğü · Müdürlük
        * KGM · Kurumsal Gelişim Müdürlüğü · Müdürlük
        * BTM · Bilgi Teknolojileri Müdürlüğü · Müdürlük
        * IDM · İdari İşler Müdürlüğü · Müdürlük
* Şube Başkanları ve Danışmanlar hem birimdir (ağaçta) hem görevdir: birimin yönetici görevi "Şube Başkanı" / "Danışman" (A-27).
* Diğer alt birimler (temsilcilik alt birimleri dahil) kullanıcı tarafından Organizasyon ekranından açılır. Türler ve kodlar sonradan ekrandan değiştirilebilir.
* Canlı veritabanına yönetici onayıyla (A-66).

**Gerekçe:** Kurumun onaylı örgüt şeması tek seferde, tekrar girilmeden sisteme alınır.
**Reddedilen:**

* Birimlerin tek tek elle girilmesi.
* Sayısal kodlar.

**Şema:**

```
YK Yönetim Kurulu
 ├ SBK Şube Başkanları   ├ RDK Rehberlik ve Denetim Koord.
 └ 0034 Genel Müdürlük
    ├ STB Şube ve Temsilcilikler ─ 3407 Akdeniz Bölge Temsilciliği
    ├ OKM Özel Kalem · DAN Danışmanlar · IIM İktisadi İşletme
    ├ KGID ─ BIM · KIM · PEM
    ├ UID  ─ UFM · UPFM · AKEM (Merkez)
    ├ YAD  ─ YHM · LDM · AKM
    └ YHD  ─ IKM (─ IKY İK Yöneticisi) · MIFM · KGM · BTM · IDM
```

### A-27 · Temsilcilik dallanması, birim yönetici görevi ve fonksiyonel bağ

**13.12.2026 · Dallanma ve yönetici görevi** *(Sunucu düzeni sohbeti; kullanıcı talimatı: "Ayrıca şunu nasıl yapacağız. Genel merkez Temsilcilik - Temsilci - sonra Alt birimler Mesela Bağışcı İlişkileri - Yardım Alan Hizmetleri - Lojistik ve Dağıtım - Lojistik ve Dağıtımın Alt birimi Sabit Mağaza böyle dallanıyor. once nasıl olacağını göster sonra karar verelim"; kaynak soru: "Organizasyon yapısına hangileri eklensin?" → "Birim yönetici görevi (Temsilci, Müdür, Direktör)" + "Fonksiyonel bağ")*
**Karar:**

* Dallanma "Üst birim" bağıyla sınırsız derinlikte yapılır (döngü engellenir). Örnek: Şube ve Temsilcilikler › Akdeniz Bölge Temsilciliği › Bağışçı İlişkileri · Yardım Alan Hizmetleri · Lojistik ve Dağıtım › Sabit Mağaza. Temsilcilik alt birimlerinin türü "Birim"dir; kullanıcı Organizasyon ekranından açar.
* **Temsilci birim değildir; birimin yönetici görevidir.** Her birimde iki alan bulunur:
  * **Yönetici görevi** — türün varsayılanından gelir, birim bazında değiştirilebilir. Varsayılanlar: Kurul → Başkan; Genel Merkez → Genel Müdür; Genel Müdürlük → Genel Müdür; Koordinatörlük → Koordinatör; Direktörlük → Direktör; Müdürlük → Müdür; Merkez → Merkez Müdürü; Birim → Birim Sorumlusu; Temsilcilik → Temsilci; Şube → Şube Başkanı. Şube Başkanları birimi → Şube Başkanı; Danışmanlar birimi → Danışman (A-26).
  * **Birim yöneticisi** — personel kartlarından seçilir; boş olabilir. Bir personel birden çok birimin yöneticisi olabilir.
* **Fonksiyonel bağ** (isteğe bağlı): her birim bir "Fonksiyonel bağlı birim" seçebilir (ör. Akdeniz › Lojistik ve Dağıtım → Genel Müdürlük › Lojistik ve Dağıtım Müdürlüğü). Hiyerarşiyi ve yetkileri değiştirmez; raporlama, iş standartları ve modüllerin tanımladığı onay akışlarında kullanılır. Birim kendine bağlanamaz.
* Organizasyon ekranında ağaç görünümü: düz çizgi = üst birim, kesikli çizgi = fonksiyonel bağ; birim kartında yönetici görevi ve yönetici adı görünür.
* Veritabanı değişikliği migration 029 ile (A-25 ile birlikte). Canlıya yönetici onayıyla (A-66).

**Gerekçe:** Temsilcilik genel merkezin işlevlerini kendi alt birimleriyle yürütür; yönetici ve fonksiyonel bağ onay ve raporlamayı mümkün kılar.
**Reddedilen:**

* Yalnız üst birim ağacı (yönetici görevi ve fonksiyonel bağ olmadan).
* "Temsilci"nin ayrı birim olarak açılması.

**Şema:**

```
Genel Müdürlük
 ├ Yardım ve Afet Dir. ─ Lojistik ve Dağıtım Müd. (Müdür)
 │                              ┆ fonksiyonel bağ (kesikli)
 └ Şube ve Temsilcilikler       ┆
    └ Akdeniz Bölge Temsilciliği  [Yönetici görevi: Temsilci · Yönetici: <personel>]
       ├ Bağışçı İlişkileri (Birim)
       ├ Yardım Alan Hizmetleri (Birim)
       └ Lojistik ve Dağıtım (Birim) ┄┄┘
          └ Sabit Mağaza (Birim)
```

### A-28 · Form alanlarının yanında "?" yardımı; UUID yazılan alanlar seçim kutusuna döner

**13.12.2026 · Alan yardımı** *(Sunucu düzeni sohbeti; kullanıcı talimatı: "Hedef birim UUID (isteğe bağlı) gibi ve diğer bilgilerin yanında hemen bir ? işareti olsun. ? işaretine basıldığında ne yazılması gerektiği neyden bahsedildiği açıklansın. bunu da yapılacaklara ekle"; örnek: "Kullanıcı seç yanında ? olsun. ? basıldığında Yönetilen Keycloak grubundaki, henüz personel kartı olmayan bir kullanıcıyı seçin. Yeni giriş hesabı oluşturmaz. yazısı çıksın."; kaynak sorular: UUID alanları → "Seçim kutusuna dönsün: Birim seç, Personel seç"; kapsam → "Tüm form alanları (tüm yönetim ve modül ekranları; yeni ekranların standardı)"; görünüm → "Alanın yanında küçük kutu: ne yazılır, örnek, zorunlu mu")*
**Karar:**

* Tüm form alanlarının etiketinin hemen yanında "?" işareti bulunur (tüm yönetim ve modül ekranları; yeni ekranların standardıdır).
* "?" işaretine basılınca alanın yanında küçük bir açıklama kutusu açılır: alan neyden bahseder, ne yazılır/seçilir, örnek değer ve zorunlu mu. Dışarı tıklayınca veya Esc ile kapanır; klavyeyle de açılır (Enter/Boşluk) ve ekran okuyucu açıklamayı okur. Aynı anda tek açıklama kutusu açıktır.
* Açıklama metinleri Türkçe ve sade yazılır; metinler dil dosyasında tutulur (T-17 ilkesi).
* Örnek (kullanıcının metni, aynen): **Kullanıcı seç ?** → "Yönetilen Keycloak grubundaki, henüz personel kartı olmayan bir kullanıcıyı seçin. Yeni giriş hesabı oluşturmaz."
* Kullanıcının UUID (kimlik) yazdığı alanlar kaldırılır ve seçim kutusuna döner ("Birim seç", "Personel seç"); kimlik arka planda doldurulur ve görünmez (A-23 ile aynı yöntem). Örnek: "Hedef birim UUID (isteğe bağlı)" → "Hedef birim (isteğe bağlı) \[Birim seç ▼\] ?".
* Onaylı tasarım değişmez; "?" ve açıklama kutusu mevcut tasarım dilinde (renk, yazı, köşe) eklenir.

**Gerekçe:** Kullanıcı alanın anlamını ekrandan öğrenir; kimlik yazma hatası olmaz.
**Reddedilen:**

* UUID alanı kalsın, yalnız açıklama eklensin.
* Yalnız anlaşılması zor alanlara yardım.
* Fare üzerine gelince açılan kısa ipucu.

**Şema:**

```
Kullanıcı seç (?)  [ test.personel — Test Personel ▼ ]
        └─ ┌────────────────────────────────────────┐
           │ Yönetilen Keycloak grubundaki, henüz personel  │
           │ kartı olmayan bir kullanıcıyı seçin.            │
           │ Yeni giriş hesabı oluşturmaz.        Zorunlu   │
           └────────────────────────────────────────┘  (Esc / dış tıklama kapatır)
Hedef birim UUID (isteğe bağlı) [________]  →  Hedef birim (isteğe bağlı) [Birim seç ▼] (?)
```

### A-29 · Modül alt sayfalarında geri dönüş: başlığın solunda "← <modül adı>" düğmesi + tıklanabilir yol

**13.12.2026 · Geri dönüş düğmesi** *(Sunucu düzeni sohbeti; kullanıcı talimatı (Personel Destek Merkezi ekran görüntüsüyle): "burada bir buton olmalı geriye gitme bir önceki açılan menüye yani Personel ve Organizasyon sayfasına ve diğer modüllerde de aynı şekilde. bana buton adını ve şeklini göster"; kaynak soru: "Modül alt sayfalarında geri dönüş düğmesi nasıl olsun?" → "A · Başlığın solunda '← Personel ve Organizasyon' + tıklanabilir yol")*
**Karar:**

* Tüm modüllerin alt sayfalarında (ör. Personel ve Organizasyon › Personel Destek Merkezi, İçerik, Şehir, Takvim, Gelişim, Destek, Geri bildirim, Saklama; diğer modüllerin alt sayfaları) sayfa başlığının solunda geri düğmesi bulunur: sol ok ikonu + bir önceki menünün (modülün ana sayfasının) adı. Örnek: **"← Personel ve Organizasyon"**; Belge Koçan'da "← Belge Koçan Yönetimi". Düğme ikincil (çerçeveli) düğme biçimindedir; klavyeyle de kullanılır.
* Düğme modülün ana sayfasına (aynı sekmede) döner; tarayıcı geçmişine bağlı değildir (sayfa doğrudan açılmış olsa da aynı yere döner).
* Başlığın üstündeki yol (breadcrumb) tıklanabilir olur: "AIDEXA Core › Personel ve Organizasyon › Personel Destek Merkezi"; "AIDEXA Core" Çalışma Sayfam'a (V10 ana menü sekmesi, A-18), modül adı modül ana sayfasına gider; son öğe (bulunulan sayfa) tıklanmaz. Yoldaki adlar menüdeki adlarla aynıdır (ör. "PERSONEL HİZMETLERİ" yerine menüdeki ad).
* Tüm modüllerde aynı standart uygulanır; yeni sayfaların standardıdır. İş listesi 3.15'i (personel yönetim ekranlarından V10'a dönüş yok) kapsar. Onaylı tasarım dili korunur.

**Gerekçe:** Düğme dönülecek yeri yazar ve her modülde aynı yerdedir; yol üst düzeylere de tek tıkla döndürür.
**Reddedilen:**

* B · Sağ üstte "Geri" düğmesi.
* C · Yalnız tıklanabilir yol.

**Şema:**

```
AIDEXA Core › Personel ve Organizasyon › Personel Destek Merkezi     (yol: ilk ikisi tıklanır)
[← Personel ve Organizasyon]  Personel Destek Merkezi                 (düğme: modül ana sayfasına)
Diğer modül: [← Belge Koçan Yönetimi]  Stok Girişi
```

### A-30 · Eğitim ve yetkinlik listeleri: kodla gelen gruplu katalog; listeden seç veya elle yaz; her zaman alfabetik

**13.12.2026 · Eğitim ve yetkinlik kataloğu** *(Sunucu düzeni sohbeti; kullanıcı talimatı: "Eğitim ve Yetkinlik Yönetimi bölümüne profesyonel kurumlarda ve stk larda insani yardım stklarında alınabilecek muhtemel eğitimlerin hepsini gruplandırarak hazırlayalım. yetkinlikleri de hazırlayalım. Listeden otomatik seçilebilecek te olmalı. istenildiğinde manuel yazılabilecek ve bu yazılanda bir sonraki kayıtlarda seçilebilecek şekilde olmalı. ve her zaman otomatik olarak alfabetik sırada olmalı. eğitim ve yetkinlikleri ayrı ayrı gruplandırarak seçebilecek şekilde olmalı. Bunu yazılım ile ekleyelim ki uzun uzun kaydetmemiş oluruz"; kaynak sorular: yeni kayıt → "Hemen listeye girer, sonraki kayıtlarda herkes seçebilir. Modül yöneticisi sonradan düzeltir, aynı olanları birleştirir ya da pasif yapar. Aynı ad ikinci kez eklenmez."; grup → "Yazan kişi mevcut gruplardan birini seçer, seçim zorunlu."; yönetim yeri → "Eğitim ve Yetkinlik Yönetimi › Ayarlar ve Tanımlar (A-20 kuralı)"; "evet onayladım")*
**Karar:**

* İki ayrı katalog bulunur: **Eğitimler** ve **Yetkinlikler**; her biri kendi gruplarına ayrılır. Profesyonel kurumlarda, STK'larda ve insani yardım STK'larında alınabilecek eğitimler ve yetkinlikler gruplanarak başlangıç verisi olarak kodla (migration) eklenir; kullanıcı tek tek kaydetmez. Katalog içeriği proje sahibinin incelemesine sunuldu ve onaylandı (13.12.2026: "Katalog uygun, kodla"): eğitimler 20 grupta 227 kayıt, yetkinlikler 9 grupta 108 kayıt (Egitim_Katalogu.csv, Yetkinlik_Katalogu.csv).
* Eğitim kaydı ve yetkinlik kaydı formlarında ad alanı **listeden seç** + **elle yaz** kutusudur: yazarken liste süzülür (otomatik tamamlama); önce grup seçilerek o grubun kayıtları da görülebilir; liste gruplara ayrılmış görünür.
* Listede bulunmayan ad elle yazılırsa kayıtla birlikte kataloga **hemen** eklenir ve sonraki kayıtlarda herkes seçebilir. Yazan kişi mevcut gruplardan birini **seçmek zorundadır**.
* Aynı ad ikinci kez eklenmez (büyük/küçük harf, Türkçe harfler ve baştaki/sondaki boşluk farkı yok sayılır; eşleşen kayıt seçilir).
* Listeler ve gruplar her zaman **Türkçe alfabetik sırada** görünür (Ç, Ğ, İ, Ö, Ş, Ü doğru yerde); sıra elle ayarlanmaz.
* Kataloglar **Eğitim ve Yetkinlik Yönetimi › Ayarlar ve Tanımlar** ekranından yönetilir (A-20): modül yöneticisi ekler, adını ve grubunu düzeltir, aynı olanları birleştirir (eski kayıtlar birleştirilen ada bağlanır), pasif yapar; grupları da ekler/düzeltir. Kullanılmış kayıt silinmez, pasif yapılır. Her değişiklik denetim kaydına yazılır.
* Kişinin eğitim ve yetkinlik kayıtları katalog kaydına bağlanır; ad değişince kayıtlarda güncel ad görünür. Mevcut yetkinlik düzeyi (1–5) ve eğitim alanları (durum, tarih, süre, sertifika) korunur.
* Veritabanı değişikliği yeni migration ile; uygulanmış migration'lara dokunulmaz. Canlıya yönetici onayıyla (A-66).

**Gerekçe:** Kayıt hızlanır ve adlar tek biçimde tutulur; kurumun yeni ihtiyaçları listeye kendiliğinden eklenir.
**Reddedilen:**

* Elle yazılanın yönetici onayından sonra listeye girmesi.
* Elle yazılanın otomatik "Diğer" grubuna girmesi.
* Katalogların YÖNETİM › Ortak Tanımlar'da tutulması.

**Şema:**

```
Eğitim adı (?)  [ Grup: Tümü ▼ ] [ çocuk ko|                        ]
                 Koruma ve Güvenli Programlama
                   Çocuk Koruma
                   Çocuk Koruma Politikası (Kurum İçi)
                 + "çocuk ko…" adını ekle → Grup seç (zorunlu) → kataloga hemen eklenir
Sıra: her zaman Türkçe alfabetik · Aynı ad ikinci kez eklenmez
Yönetim: Eğitim ve Yetkinlik Yönetimi › Ayarlar ve Tanımlar (düzelt · birleştir · pasif)
```

### A-31 · Düğme standardı: ekleme düğmeleri "+" ikonlu ve V10 mavisi; düzenleme düğmeleri kalem SVG ikonlu; tek satır; üzerine gelince efekt — tüm sistemde

**13.12.2026 · Düğme standardı** *(Sunucu düzeni sohbeti; kullanıcı talimatı (Organizasyon birimleri ekran görüntüsüyle): "buradaki düzenle butonu içindeki yazı düzensiz. hem bunu düzenle hemde yanında svg iconu olarak kalem olsun. ikincisi Yeni birim yazıyor yanında + yok yani + yeni yazacak. buton renkli olacak. Bu tüm sistemde olmalı. Düzenle veya güncelle diyen her yerde svg icon kalem olacak, Ekleme yapılacak her buton tanında + şareti olacak ve renli olacak. daha önceki butonlara bak. aynı rengi ver"; kaynak soru: "Ekleme düğmeleri (+ Yeni …) hangi renkte olsun?" → "a + tüm sistemde bu kuraldı. buton üzerine gelindiğinde effect olacak.")*
**Karar:**

* **Ekleme düğmeleri** (Yeni birim, Yeni personel, Ekle, Yeni kayıt vb. — kayıt ekleyen her düğme): solunda **"+" SVG ikonu**, **dolu V10 mavisi** (arka plan `#3e6fa9`, kenar `#3e6fa9`, yazı ve ikon beyaz). Onaylı V10 tasarımındaki birincil düğme rengidir.
* **Düzenleme düğmeleri** (Düzenle, Güncelle — kaydı değiştiren her düğme): solunda **kalem SVG ikonu** (ikon rengi `#3e6fa9`), çerçeveli beyaz düğme (kenar `#cbd4de`, yazı `#34475d`).
* Düğme yazısı **tek satırdır**, ikonla dikey ortalıdır; yazı bölünmez (tablolarda İşlem sütunu düğmeye yetecek genişlikte).
* **Üzerine gelince efekt** (tüm düğmelerde, kısa ve yumuşak geçiş): ekleme düğmesi koyulaşır (`#345d8f`); düzenleme düğmesi açık mavi zemin (`#f0f5fc`) ve mavi kenar (`#7a9ac2`) alır. Klavye odak halkası (`#8ab4ec`) korunur; hareket azaltma tercihinde geçiş kapalıdır.
* Kural **tüm sistemde** geçerlidir (V10, V8 içindeki formlar, tüm yönetim ve modül ekranları) ve yeni ekranların standardıdır. İkonlar ortak SVG kaynağından gelir; düğme stilleri tek ortak CSS sınıfındadır.

**Gerekçe:** Ekleme ve düzenleme eylemleri her ekranda aynı görünür ve ilk bakışta ayırt edilir; renk onaylı tasarımla aynıdır.
**Reddedilen:**

* B · Yönetim laciverti `#34475d`.

**Şema:**

```
[ + Yeni birim ]   dolu #3e6fa9, beyaz yazı   → üzerine gelince #345d8f
[ ✎ Düzenle ]    çerçeveli, kalem #3e6fa9   → üzerine gelince zemin #f0f5fc, kenar #7a9ac2
Tek satır · tüm sistemde · yeni ekranların standardı
```

### A-32 · Personel formu: konum basamakları (Konum türü → Konum → Birim → Alt birim), çoklu unvan listesi ve tüm sistemde aramalı listeler

**13.12.2026 · Personel konumu, unvan ve aramalı liste** *(Sunucu düzeni sohbeti; kullanıcı talimatı (Yeni personel eşleştir formu ekran görüntüsüyle): "birde bir personel ekleneceği zaman eklenecek panelde nerede hangi lokasyonda yani genel merkez de mi ? şubede mi veya temsilcilikte mi olduğu sorulmalı. temsilcilik seçildi. temsilcilikteki hangi birimde , eğer olursa hangi birim alt biriminde mesela lojistik ve dağıtım da alt birim Sabit Mağaza seçilebilsin. Ünvanlarda çoktan seçmeli. mesela : Her müdürlüğün bir yöneticisi, Uzmanı , uzman Yardımcısı, Elemanı gibi ünvanlarda olmalı. bunlarıda çoktan seçebilmeliyiz. ayrıca listeler uzun olacağı için hemen bu liste üzerinde arama butonu olacak. oraya basıldığında yazılanlar hemen o listede görünecek ve seçilebilecek şekilde ayarlar"; kaynak sorular: unvan sayısı → "Birden çok unvan işaretlenebilir"; unvan listesi → "Kodla gelir; listede olmayan unvan elle yazılıp hemen eklenir"; arama → "Tüm sistemde, 8'den fazla seçenekli her listede"; konum → "Konum türü → Konum → Birim → Alt birim; altı olan seçimde yeni basamak açılır")*
**Karar:**

* **Konum basamakları** (Yeni personel eşleştir ve personel kartı düzenleme formu; tek "Birim" listesinin yerine):
  1. **Konum türü**: Genel Merkez · Şube · Temsilcilik (birim türlerinden gelir: Genel Müdürlük → "Genel Merkez" olarak gösterilir, Şube, Temsilcilik).
  2. **Konum**: seçilen türdeki aktif birimler (ör. Akdeniz Bölge Temsilciliği). Genel Merkez'de tek kayıt (0034) varsa kendiliğinden seçilir.
  3. **Birim**: konumun aktif alt birimleri (Genel Merkez'de önce direktörlükler ve doğrudan bağlı birimler).
  4. **Alt birim** (isteğe bağlı): seçilen birimin alt birimleri (ör. Lojistik ve Dağıtım › Sabit Mağaza). Seçilen birimin altı varsa bir basamak daha açılır (ör. Genel Merkez › Direktörlük › Müdürlük › Birim); altı yoksa basamak açılmaz.
  * Personel **en son seçilen birime** bağlanır (`unit_id`). Bir üst basamak değişince altındaki seçimler temizlenir. Düzenlemede mevcut birimden yukarı doğru basamaklar dolu gelir. Sicil numarası önerisi (A-24) konumun koduyla çalışır.
* **Unvan**: serbest metin kutusu yerine **unvan listesi**; bir personele **birden çok unvan** işaretlenebilir (ör. Uzman + Birim Sorumlusu). Liste kodla (migration) gelir ve gruplara ayrılır; listede olmayan unvan elle yazılıp **hemen eklenir**, sonraki kayıtlarda seçilir; aynı ad iki kez eklenmez; liste her zaman Türkçe alfabetik; yönetici Personel ve Organizasyon › Ayarlar ve Tanımlar'da düzeltir, birleştirir, pasif yapar (A-30 ile aynı kural). Mevcut kartlardaki unvan metinleri listeye aktarılıp kartlara bağlanır.
  * Başlangıç unvan listesi: **Üst Yönetim** — Danışman, Genel Müdür, Genel Müdür Yardımcısı, Yönetim Kurulu Başkanı, Yönetim Kurulu Üyesi, Şube Başkanı. **Yönetici** — Birim Sorumlusu, Direktör, Ekip Lideri, Koordinatör, Merkez Müdürü, Müdür, Müdür Yardımcısı, Proje Yöneticisi, Temsilci, Temsilci Yardımcısı. **Uzman Kadrosu** — Hukuk Müşaviri, Kıdemli Uzman, Mühendis, Psikolog, Sosyal Çalışmacı, Tercüman, Uzman, Uzman Yardımcısı. **Destek ve Operasyon** — Depo Elemanı, Depo Sorumlusu, Destek Personeli, Eleman, Güvenlik Görevlisi, Mağaza Elemanı, Mağaza Sorumlusu, Memur, Muhasebe Elemanı, Sekreter, Teknisyen, Temizlik Personeli, Yönetici Asistanı, Şoför. **Saha** — Arama Kurtarma Personeli, Gönüllü Koordinatörü, Lojistik Elemanı, Saha Koordinatörü, Saha Görevlisi, Sosyal İnceleme Görevlisi. **Geçici ve Proje** — Proje Personeli, Stajyer.
* **Aramalı liste**: **tüm sistemde 8'den fazla seçenekli her açılır liste** aramalı olur: liste açılınca en üstte arama kutusu; yazıldıkça liste anında süzülür (Türkçe harf ve büyük/küçük harf duyarsız, kelimenin herhangi bir yerinde eşleşir, eşleşen kısım vurgulanır); ok tuşları ve Enter ile seçilir, Esc kapatır; gruplu listelerde grup başlıkları korunur; elle eklenebilen listelerde (unvan, eğitim, yetkinlik) en altta "listede yoksa ekle" satırı bulunur. Tek ortak bileşen; yeni ekranların standardıdır. Ekran okuyucu ve klavye erişilebilirliği korunur.
* Veritabanı değişikliği yeni migration ile; uygulanmış migration'lara dokunulmaz. Canlıya yönetici onayıyla (A-66).

**Gerekçe:** Personelin çalıştığı yer kurum ağacındaki doğru düzeyde kaydedilir; unvanlar tek biçimde tutulur; uzun listelerde seçim hızlanır.
**Reddedilen:**

* Tek unvan.
* Unvanı yalnız yöneticinin eklemesi.
* Aramalı listenin yalnız personel formunda olması.
* Sabit 3 basamak (Konum → Birim → Alt birim).

**Şema:**

```
1 Konum türü  ( Genel Merkez | Şube | [Temsilcilik] )
2 Konum       [ Akdeniz Bölge Temsilciliği ▾ ]
3 Birim       [ Lojistik ve Dağıtım ▾ ]
4 Alt birim   [ Sabit Mağaza ▾ ]  (isteğe bağlı; altı olan seçimde yeni basamak)
  → personel = en son seçilen birim · sicil önerisi P3407…
Unvan         [ Uzman ✕ ] [ Birim Sorumlusu ✕ ] [+ unvan seç ▾]
Açık liste:  🔍 uzm|  →  Kıdemli Uzman · Uzman · Uzman Yardımcısı · + listede yoksa ekle
```

### A-33 · Yenilikler bölümü ve güncelleme bildirimi: personel "Şimdi yenile / Sonra", yönetici "Şimdi yayınla / Sonra yayınla"

**13.12.2026 · Yenilikler ve güncelleme bildirimi** *(Sunucu düzeni sohbeti; kullanıcı talimatı: "birde her yeni işlemde hangi özelliğin geldiğini veya güncellendiğini gösteren bir bölüm gerekli. bunu nerede görür hem personel hem admin. sonra güncelleme geldiğinde yeni güncelleme yayınlandı diye bilgi bilgidirimi gelecek. altında sonra yayınla ve şimdi yayınla diyecek şimdi yayınlaya basıldığında otomatik yapılan değişiklik ve güncellemeler yenilenmiş olacak. bildirim sağ alt kısımda olacak şekilde. iş listesine yaz."; kaynak soru: "Yenilikler bölümü ve sağ alttaki güncelleme bildirimi nasıl olsun?" → "İki akış")*
**Karar:**

* **Yenilikler bölümü:** V10 Çalışma Sayfam ve V8 Benim Sayfam sol menüsünde Bildirimler'in altında **"Yenilikler"** öğesi. Her sürüm tarihiyle ve maddeleriyle görünür; madde türleri **Yeni**, **Güncellendi**, **Düzeltildi**. Personel yalnız yetkili olduğu modüllerin ve genel maddeleri, yönetici hepsini görür. Okunmamış sürüm varsa menü öğesinde işaret bulunur.
* **Personel akışı:** yeni sürüm yayınlandığında açık sayfalarda **sağ altta** bildirim kutusu: "Yeni güncelleme yayınlandı", 2–3 maddelik özet, "Tümünü gör" bağlantısı ve iki düğme: **Şimdi yenile** (sayfa yeni sürümle yeniden açılır; kaydedilmemiş form varsa önce uyarır) ve **Sonra** (1 saat sonra yeniden hatırlatır; sayfa kendiliğinden yenilenmez).
* **Yönetici akışı:** **YÖNETİM › Yenilikler** ekranında sürüm notu taslakları listelenir; yönetici notu düzenler ve **Şimdi yayınla** (not ve bildirim hemen duyurulur) ya da **Sonra yayınla** (tarih/saat seçilir) der. "Yayınla" yalnız notu ve bildirimi duyurur; kurulum yapmaz.
* **Kurulum ayrıdır:** testte otomatik kurulum (A-19), canlıda ayrı onaylı ve sessiz saatte kurulum sürer; sayfadan kurulum yapılmaz. Bildirim, sunucuda çalışan sürüm yayınlanan nottaki sürümle aynı olduğunda gösterilir.
* **Notların kaynağı:** her PR birleştiğinde sürüm notu taslağı (sade Türkçe madde) hazırlanır; Taylan/yönetici düzenleyip yayınlar.
* Veritabanı değişikliği yeni migration ile; canlıya yönetici onayıyla (A-66).

**Gerekçe:** Personel kendi sayfasını yeniler, yayınlama yetkisi yöneticide kalır; canlı kurulum kuralı ve güvenlik korunur.
**Reddedilen:**

* Herkese "Şimdi yayınla / Sonra yayınla" düğmeleri.

**Şema:**

```
Sol menü: Ana Sayfa · Benim Sayfam · Bildirimler · Yenilikler ●
Personel — sağ alt kutu:  Yeni güncelleme yayınlandı · • Yeni: Sicil numarası · [Şimdi yenile] [Sonra]
Yönetici: YÖNETİM › Yenilikler → taslak → düzenle → [Şimdi yayınla] [Sonra yayınla ⏱]
Kurulum: yönetici onayıyla canlıya (A-66) — "yayınla" kurulum yapmaz
```

### A-34 · Canlıya geçiş ve gerçek personel kayıtları: önce kabul kriterleri; tüm kurum aynı gün; kart ve hesaplar İK ekranından tek tek

**13.12.2026 · Gerçek kayıtlara geçiş** *(Sunucu düzeni sohbeti; kullanıcı sorusu: "biz test üzerinden çalışıyoruz. testten geçenleri canlıya almak gerek. gerçek personel kartları nasıl olacak. ne zaman gerçek kayıtlar yapılmaya başlanacak"; kaynak sorular: giriş yöntemi → "İK ekranından tek tek"; geçiş → "Tüm kurum aynı gün"; hesaplar → "Yok; toplu açılsın" → sonra "Hesaplar da İK ekranından tek tek açılsın"; MFA çelişkisi → "A-08 kalsın: personelde kapalı, yöneticide açık")*
**Karar:**

* Gerçek personel kartları ve gerçek hesaplar **yalnız canlıda** tutulur. Otomatik kontrollerin geçici/izole ortamında yalnız sentetik veri kullanılır ve bu veri canlıya taşınmaz (tek istisna: aşağıdaki Japon isimli personel kartları). Canlıya yalnız kontrolleri geçen sürüm imajı (commit/digest ile sabit) ve migration'lar geçer (A-66).
* Canlıda gerçek kayıt, şu **kabul kriterlerinin tümü** geçtikten sonra başlar (her adım ayrı onayla, sessiz saatte):
  1. Otomatik kontroller: kritik güvenlik, veritabanı (migration'lar iki kez, izolasyon), SSO/MFA, işlev ve geri yükleme testleri geçer; başarısız veya atlanan kritik test varsa canlıya geçilmez.
  2. Yedekleme: canlı veritabanları ve Keycloak için otomatik günlük yedek + bir geri yükleme denemesi (5.8).
  3. Güvenlik: ca.key sunucu dışı (5.1), salt okunur dağıtım anahtarı (5.3), Keycloak parolaları env dosyasında (5.9).
  4. Canlı Keycloak: test artıkları temizliği (2.7), rol grupları (2.8), yönetim istemcisine kc-admin-api ve hesap açma yetkisi (4.0a, A-23), e-postayla giriş ve ilk girişte parola değiştirme, MFA ayarı (A-08), olay kaydı (A-22).
  5. Canlı personel veritabanı ve migration'lar (4.1), aynı imaj canlıya (4.2), GitHub = sunucu eşitliği (4.3).
  6. Canlıda sağlık kontrolü ve Taylan'ın kullanıcı kabulü: arayüz, Benim Sayfam, personel formu (konum, unvan, sicil, hesap bağlama), Yönetim Paneli'nden hesap açma (A-70).
  7. Personel ve Organizasyon ile İSG kararları kodlanıp canlıya alınmış olur (kullanıcı talimatı 14.12.2026 00:20: "Personel ve Organizasyon yönetimi ve İSG kararları vardı. bunları bitirmeden yeni personel eklememek gerekli"; seçenekli soru cevabı "Kararlar kodlanıp canlıya alınmış olmalı"): personel kartı 10 bölüm (3.27, A-36), STK İK ekranı (3.29, A-38) ve İSG modülü (3.30 ve sonrası; A-39…A-45, A-48…A-64) canlıda çalışır. Bu tamamlanmadan `taylan` dışında gerçek personel hesabı ve kartı açılmaz.
* **Tüm kurum aynı gün** geçer (pilot birim yok).
* Personel kartları **İK ekranından tek tek** girilir; giriş hesabını yalnız yönetici Merkezi Yönetim Paneli'nden açar ve kart hesaba "Kullanıcı seç" ile bağlanır (A-70, A-23); toplu aktarım yapılmaz.
* MFA A-08'e göredir: personelde kapalı, yöneticide açık.
* Canlıya geçiş, kabul kriterleri geçmeden önerilmez.
* **Japon isimli personel kartları (14.12.2026, Taylan onayı, Claude sohbeti; cevaplar: "Canlı olsun: A-34 ve A-68'i güncelle" · "test veya demo yok. herşey canlıya gidecek" · "Tamamen normal kayıt, işaret yok"):** uydurma isimli (Japon isim-soyisim) personel kartları canlıya normal kayıt olarak yüklenir. Test veya demo ortamı yoktur; kayıtlar demo olarak işaretlenmez. Gerçek personel girildiğinde İK bu kartları elle düzeltir veya pasifleştirir. Yükleme Taylan'ın onayıyla sunucuda yapılır. Otomatik kontroller (CI) her PR'da çalışmaya devam eder.

**Gerekçe:** Gerçek kişisel veri yalnız yedekli ve güvenli canlı ortama girer (KVKK); kontrol ortamının sentetik verisi canlıya karışmaz.
**Reddedilen:**

* Excel şablonuyla toplu aktarım.
* Önce pilot birim, sonra tüm kurum.
* Herkese MFA zorunlu.

**Şema:**

```
Otomatik kontroller (izole, sentetik veri) ── sürüm + yönetici onayı ──► CANLI (gerçek veri)
  yalnız: aynı imaj + migration'lar      veri taşınmaz
Ön koşul: 1 otomatik kontroller · 2 yedek+geri yükleme · 3 güvenlik · 4 canlı Keycloak · 5 canlı DB + imaj + eşitlik · 6 canlı sağlık + kullanıcı kabulü · 7 Personel ve Organizasyon + İSG canlıda
Geçiş günü: tüm kurum · kart + hesap İK ekranından tek tek · MFA: A-08
```

### A-35 · Personel kendi parolasını profil menüsünden değiştirir

**13.12.2026 · Parola değiştirme** *(Sunucu düzeni sohbeti; kullanıcı talimatı: "personel kendi şifresini kendi profilinden değiştirebilecek,")*
**Karar:**

* Profil menüsüne **"Parolamı değiştir"** öğesi eklenir: V8 Benim Sayfam profil menüsü (A-12: Personel kartım · Parolamı değiştir · Oturumu kapat) ve V10 Çalışma Sayfam profil alanı.
* Basılınca personel Keycloak'ın parola değiştirme ekranına yönlendirilir (Keycloak "uygulama başlatmalı eylem" `kc_action=UPDATE_PASSWORD`; giriş temasıyla aynı görünüm, Türkçe). Mevcut parola sorulur, yeni parola iki kez girilir; başarılı olunca aynı sayfaya dönülür ve "Parolanız değiştirildi" bildirimi görünür. Vazgeçilirse aynı sayfaya dönülür.
* Parola portalda işlenmez ve saklanmaz; işlem tamamen Keycloak'ta yapılır. Parola kuralı (uzunluk vb.) realm parola politikasındandır; değişiklik Keycloak olay kaydına yazılır (A-22).
* Unutulan parola için İK/yönetici, personel kartından yeni geçici parola verir (ekranda bir kez gösterilir, ilk girişte değiştirilir — A-23 ile aynı yöntem).
* Canlı realm `aidexa`'da yönetici onayıyla (A-66).

**Gerekçe:** Personel parolasını kendi yönetir; parola yalnız kimlik sisteminde kalır.
**Reddedilen:**

* —

**Şema:**

```
[Profil ▾] → Personel kartım · Parolamı değiştir · Oturumu kapat
   Parolamı değiştir → Keycloak (kc_action=UPDATE_PASSWORD): mevcut + yeni ×2 → aynı sayfaya dönüş → "Parolanız değiştirildi"
Unutulan parola → İK: kartından geçici parola (bir kez gösterilir)
```

### A-36 · Personel kartı alanları (10 bölüm); bordro/SGK AIDEXA'da tutulmaz; sağlıkta yalnız tarih ve sonuç, kısıtlı erişim; TC Kimlik maskeli

**13.12.2026 · Personel kartı içeriği** *(Sunucu düzeni sohbeti; kullanıcı talimatı: "Personel Kartında olması gereken bilgiler hangileri olmalı. bir araştırma yap. inceleyelim. ona göre onaylarım"; araştırma: 4857 s. İş Kanunu m.75 (özlük dosyası, sır saklama, işçinin dosyasını inceleme hakkı), KVKK (sağlık ve ceza mahkûmiyeti özel nitelikli veri; Kurul kararı 2020/396), SAP SuccessFactors / Workday kişi–istihdam ayrımı; kaynak sorular: bordro → "Başka bir programda; AIDEXA'da ücret, IBAN ve SGK tutulmasın"; bölümler → 1–6, 7, 8, 9 ve 10 (hepsi); kendi güncellemesi → İletişim, Fotoğraf, Eğitim/dil/sertifika (İK onayıyla); TC Kimlik → "Maskeli; tam hali yalnız İK'ya ve personelin kendisine, açışları denetim kaydına yazılır")*
**Karar:** Personel kartı şu bölümlerden oluşur (★ zorunlu):

 1. **Kimlik** — Ad ★, Soyad ★, TC Kimlik No ★ (yabancıda Yabancı Kimlik No veya pasaport no), Doğum tarihi ★, Cinsiyet ★, Uyruk ★, Doğum yeri, Medeni durum, Fotoğraf. İK düzenler; fotoğrafı yalnız İK yükler ve değiştirir (A-76; 50×60 mm; fotoğraf yoksa baş harfli avatar). **TC Kimlik / YKN ekranda maskeli** (•••••••3456); tam hali yalnız İK'ya ve personelin kendisine "Göster" ile açılır; her açış denetim kaydına yazılır. TC Kimlik No doğrulama algoritmasıyla denetlenir, benzersizdir.
 2. **İletişim** — Kurumsal e-posta ★ (A-23), İş telefonu/dahili, Cep telefonu, Ev adresi (il, ilçe, açık adres), Acil durumda aranacak kişi ★ (ad soyad, yakınlık, telefon). Personel kendisi günceller.
 3. **Görev** — Sicil No ★ (A-24), Konum/Birim ★ (A-32), Unvan(lar) ★ (A-32), Bağlı yönetici (birim yöneticisinden otomatik, A-27), İşe giriş tarihi ★, Sözleşme türü (belirsiz süreli / belirli süreli + bitiş tarihi), Çalışma şekli (tam zamanlı, yarı zamanlı, proje, stajyer), Çalışma yeri (ofis, saha, uzaktan, hibrit), Hesap türü ★, Durum ★ (aktif/pasif). İK düzenler.
 4. **Ayrılış** — Ayrılış tarihi, Ayrılış nedeni (listeden). Yalnız İK.
 5. **Görev geçmişi** — birim, unvan ve yönetici değişiklikleri tarihleriyle; sistem kendiliğinden tutar, elle düzenlenmez.
 6. **Eğitim ve yetkinlik** — Öğrenim (düzey, okul, bölüm, mezuniyet yılı), Yabancı diller (düzeyli), Ehliyet sınıfı, Eğitimler ve Yetkinlikler (A-30 katalogları). Personel ekler, **İK onaylar** (onaya kadar "onay bekliyor").
 7. **Saha ve yurt dışı görev** — Pasaport no ve geçerlilik tarihi, Saha görevine uygunluk, Afet/arama kurtarma ekibi üyeliği. İK ve ilgili direktörlük görür.
 8. **Sağlık ve İSG** — sistemde yalnız tarihler (son muayene, geçerlilik, yenileme, kalan süre), muayene sonucu (uygun / şartlı uygun / uygun değil) ve kan grubu tutulur; rapor ve teşhis tutulmaz. Kan grubu açık rızayla herkesten istenebilir, vermeyen için boş kalır, saha ekibinden özellikle istenir. Bu kayıtları İK, İSG sorumlusu ve personelin kendisi görür; birim yöneticisi yalnız durum rengini görür; vekalet kapsamaz (İSG Modülü — Tasarım Dokümanı, A-53, A-54).
 9. **Belgeler** — kimlik, diploma, iş sözleşmesi, SGK işe giriş bildirgesi, İSG eğitim belgeleri, KVKK aydınlatma tebliğ kaydı (dosya ekleri; virüs taramasından geçer). İK yükler; personel kendi belgelerini görür.
10. **İzin** — yıllık izin hakkı ve kalan gün; izin modülünden otomatik gelir. Personel ve yöneticisi görür.

* **Görünürlük:** personel kendi kartının tamamını görür (İş Kanunu m.75); yönetici ekibinin yalnız Görev, İzin, Eğitim ve yetkinlik bilgilerini görür; İK tümünü görür.
* **Personelin kendi güncellemesi:** İletişim (telefon, adres, acil durum kişisi), Eğitim/dil/sertifika (İK onayıyla). Fotoğrafı yalnız İK yükler (A-76, 14.12.2026). Diğer alanları İK günceller.
* **Tutulmayanlar:** ücret, IBAN, SGK sicil ve bordro bilgileri (bordro başka programda); din, mezhep, siyasi görüş; sendika (yalnız toplu sözleşme varsa); adli sicil kaydı yalnız kanunun istediği görevlerde ve ayrı kısıtlı dosyada.
* Her değişiklik denetim kaydına yazılır. Saklama süreleri saklama (retention) ekranında tanımlanır. Kesin alan listesi kurumun hukuk müşaviri / KVKK sorumlusuyla bir kez gözden geçirilir.
* Veritabanı değişikliği yeni migration ile; otomatik kontrollerde yalnız sentetik veri; canlıya yönetici onayıyla (A-34, A-66).

**Gerekçe:** Kanunun ve kurumun ihtiyacı kadar veri tutulur; özel nitelikli veriler ayrı ve kısıtlıdır; personel kendi iletişim bilgisini güncel tutar.
**Reddedilen:**

* Ücret, IBAN ve SGK bilgilerinin AIDEXA'da tutulması.
* TC Kimlik No'nun yetkili herkese tam görünmesi.
* Tüm güncellemelerin yalnız İK tarafından yapılması.

**Şema:**

```
Personel kartı
 1 Kimlik      Ad★ Soyad★ TC★(•••••••3456 [Göster]) Doğum★ Cinsiyet★ Uyruk★ … Fotoğraf
 2 İletişim    Kurumsal e-posta★ · telefon · adres · acil durum kişisi★   (personel günceller)
 3 Görev       Sicil★ · Konum/Birim★ · Unvanlar★ · Yönetici(oto) · İşe giriş★ · Sözleşme · Çalışma şekli/yeri
 4 Ayrılış     5 Görev geçmişi (oto)   6 Eğitim/yetkinlik (personel ekler, İK onaylar)
 7 Saha/yurt dışı   8 Sağlık (tarihler · sonuç · kan grubu; İK, İSG sorumlusu, kişi)   9 Belgeler   10 İzin (izin modülünden)
Yok: ücret · IBAN · SGK · din · siyasi görüş
```

### A-37 · Toplu eğitim girişi: bir eğitim + katılımcı listesi → personel dosyalarına aktarım

**13.12.2026 · Toplu eğitim girişi** *(Sunucu düzeni sohbeti; kullanıcı talimatı: "eğitim giriş ekranı olmalı bir eğtiimi bir çok personel almış olabilir. tek tek giriş yapılmaktansa personellerin listeye eklenerek aldığı eğitimi toplu halde girişini ve personellerin dosyalarına aktarımını yapabilir."; kaynak sorular: yetki → "İK ve Eğitim ve Yetkinlik modülü yöneticisi"; katılımcı ekleme → aramalı listeden tek tek + birim/konum seçerek toplu + sicil numarası listesi yapıştırma; katılımcı bilgisi → katılım durumu + kişiye özel sertifika no ve belge eki + sınav/başarı puanı)*
**Karar:**

* **Eğitim girişi ekranı** (Eğitim ve Yetkinlik Yönetimi): bir eğitim bir kez girilir — Eğitim adı ★ (A-30 kataloğundan / elle), Tarih(ler) ★, Süre (saat) ★, Eğitimi veren kişi/kurum, Yer veya çevrim içi, Sertifika veriliyor mu + geçerlilik süresi, Açıklama/belge.
* **Katılımcı listesi** üç yolla doldurulur: (1) aramalı listeden tek tek personel seçimi (A-32); (2) birim veya konum seçilince o birimdeki (alt birimleri dahil, isteğe bağlı) tüm aktif personel eklenir, sonra tek tek çıkarılabilir; (3) sicil numarası listesi yapıştırılır (Excel'den kopyala) — bulunamayan veya pasif numaralar ayrı listede gösterilir. Aynı kişi iki kez eklenmez.
* **Her katılımcı için:** Katılım durumu (Katıldı / Katılmadı / Kısmen + katıldığı süre), Kişiye özel sertifika no ve belge eki, Sınav / başarı puanı (isteğe bağlı; 0–100). Tablo üzerinde toplu işaretleme (ör. "tümü Katıldı").
* **Aktarım:** "Kaydet ve dosyalara aktar" ile Katıldı ve Kısmen olanların personel kartlarına (Eğitim ve yetkinlik bölümü, A-36) eğitim kaydı eklenir (İK onaylı sayılır); Katılmadı olanlara eklenmez. Aktarım tek işlemde yapılır (ya hepsi ya hiçbiri); öncesinde özet gösterilir (kaç kişiye aktarılacak). Sonradan eğitim kaydı düzeltilirse kişilerin kayıtları da güncellenir; katılımcı çıkarılırsa o kişinin kaydı pasif olur.
* **Yetki:** İK ve Eğitim ve Yetkinlik modülü yöneticisi (MFA ile). Her işlem denetim kaydına yazılır.
* Personel kendi kartında bu eğitimleri görür; sertifika geçerliliği dolmadan uyarı üretilir.
* Veritabanı değişikliği yeni migration ile; canlıya yönetici onayıyla (A-66).

**Gerekçe:** Aynı eğitimi alan çok sayıda personel tek girişle kaydedilir; kişi dosyaları tutarlı kalır.
**Reddedilen:**

* Yalnız İK'nın girmesi.
* Birim yöneticilerinin de girmesi.

**Şema:**

```
Eğitim girişi
  Eğitim: [Psikolojik İlk Yardım ▾]  Tarih [..]  Süre [6 sa]  Veren [..]  Sertifika [✓ 2 yıl]
  Katılımcı ekle: [🔍 personel] [Birim seç → hepsi] [Sicil listesi yapıştır]
  │ Sicil    Ad Soyad      Durum      Süre  Sertifika no  Belge  Puan │
  │ P3407001 …             Katıldı ▾  6     …             📎     85   │
  [Kaydet ve dosyalara aktar] → özet: 18 kişiye aktarılacak, 2 katılmadı
```

### A-38 · Personel ve Organizasyon modülü STK İK ekranı olarak: 10 bölüm; İşe Alım ve Ayrılış var, İSG ayrı modülde (SGK, maaş, bordro yok)

**13.12.2026 · Modül bölümleri** *(Sunucu düzeni sohbeti; kullanıcı talimatı: "o halde biz Personel ve organizasyon ekranını stk nın ik ekranı gibi tasarlayalım. burada sgk maaş bordro olmayacak. bunun dışında hangi bölümler olablirse bana arayüz tasarımı ile göster"; kaynak sorular: temel → Pano, Personel, Organizasyon ve Kadro; süreç → İzin ve Devam, Performans ve Gelişim, Görevlendirme ve Saha; destek → İSG ve Sağlık, Personel Hizmetleri, Raporlar ve Ayarlar ve Tanımlar, Disiplin kayıtları (yalnız İK, Personel bölümünün içinde); 13.12.2026 yenileme — kullanıcı talimatı: "İşe Alım bölümün olsun. oradan zimmet takibi yapılabilir. ortanyasyon felan bunlar gereksiz . 2. İsg ekranı ayrı bir modül olacak. İdari işler menüsü altında ama ik ile entegreli olacak."; kaynak soru: "İşe Alım bölümünde neler olsun?" → İşe başlama (hesap açma + zimmet verme), İşten ayrılış (zimmet iadesi + hesabı kapatma), Kadro talebi)*
**Karar:** Personel ve Organizasyon modülü (A-17, A-18 modül sekmesi; A-20 menü iskeleti) STK insan kaynakları ekranı olarak şu bölümlerden oluşur; SGK, maaş ve bordro bulunmaz (A-36):

 1. **Pano** — aktif personel, bu ay giren/ayrılan, bugün izinde, onay bekleyen; dikkat gerektirenler (30 gün içinde süresi dolan sertifika/pasaport, biten belirli süreli sözleşme, geçen periyodik muayene, eksik zorunlu alan); birimlere göre personel. Gerçek veriyle; veri yoksa boş durum (A-14).
 2. **Personel** — personel kartları (A-36), yeni personel ve hesap açma (A-23, A-32), personel hareketleri (atama, birim/unvan değişikliği, ayrılış), belge talepleri (ör. çalışma belgesi), **disiplin kayıtları** (yalnız İK görür ve girer; personel kendi kaydını görür — İş Kanunu m.75; denetim kaydı).
 3. **Organizasyon ve Kadro** — organizasyon ağacı, birimler (A-25–A-27), unvanlar (A-32), **kadro planı** (birim × unvan: planlanan / dolu / boş).
 4. **İzin ve Devam** — izin talepleri ve onayı, izin bakiyeleri, ekip izin takvimi, resmî tatiller.
 5. **Performans ve Gelişim** — hedefler, değerlendirme dönemleri, eğitim özeti; eğitim girişi Eğitim ve Yetkinlik modülündedir (A-30, A-37), buradan bağlantı verilir.
 6. **Görevlendirme ve Saha** — afet bölgesi / saha / yurt dışı görevlendirme ve onayı, saha hazırlığı (pasaport geçerliliği, HEAT eğitimi, saha görevine uygunluk), şu an görevde olanlar.
 7. **İşe Alım ve Ayrılış** — kadro talebi (birim, unvan, gerekçe, onay); işe başlama: giriş hesabı açma (A-23) + zimmet verme (Zimmet modülünden; zimmet listesi personel kartında görünür); işten ayrılış: zimmet iadesi + giriş hesabını kapatma (zimmet iade edilmeden ayrılış tamamlanmaz). Oryantasyon ve aday takibi yoktur. **İSG bu modülde bölüm değildir**; ayrı İSG modülüdür (İdari İşler grubunda, İK ile entegre; A-10, A-39). Personel kartındaki sağlık özeti (A-36) İSG modülünden gelir.
 8. **Personel Hizmetleri** — mevcut ekranlar: Destek merkezi, Geri bildirim/anket, Duyurular (İçerik), Şehir, Takvim.
 9. **Raporlar** — personel listesi, birim dağılımı, giriş-çıkış, izin, eğitim saatleri.
10. **Ayarlar ve Tanımlar** (menünün en altında, A-20) — birim türleri, unvanlar, izin türleri, ayrılış nedenleri, belge türleri, disiplin türleri, saklama süreleri.

* Menü ve ekranlar onaylı V10 modül sekmesi standardındadır (SVG ikonlar, yana açılan alt menüler, listeler, detaylı filtreler, pano, veri tabloları, kayıt pencereleri; A-14, A-16, A-18, A-28, A-29, A-31, A-32). Her bölüm yalnız yetkili rollere görünür.
* Bölümler aşama aşama yapılır; arka ucu olmayan bölüm menüde gösterilmez.

**Gerekçe:** STK'nın ihtiyaç duyduğu İK işlevleri tek modülde; bordro ve SGK başka programda kalır.
**Reddedilen:**

* Oryantasyon ve aday takibi.
* İSG ve Sağlık'ın bu modülde bir bölüm olması.
* Gönüllü Yönetimi bölümü.

**Şema:**

```
Personel ve Organizasyon (modül sekmesi)
  Ana Sayfa
  1 Pano · 2 Personel (+ disiplin, yalnız İK) · 3 Organizasyon ve Kadro
  4 İzin ve Devam · 5 Performans ve Gelişim · 6 Görevlendirme ve Saha
  7 İşe Alım ve Ayrılış (hesap + zimmet) · 8 Personel Hizmetleri · 9 Raporlar
  ── en alt ── 10 Ayarlar ve Tanımlar
Yok: SGK · maaş · bordro · oryantasyon · aday takibi · gönüllü yönetimi · İSG (ayrı modül, İdari İşler)
```

### A-42 · Global karşılaştırmadan eklenenler: personel bildirimi, telefon kullanımı, ortak onay akışı, taşeron/gönüllü İSG, politika onayı, gösterge raporları, anında bildirim, çok dil, iş izni

**13.12.2026 · Eksik analizi** *(Sunucu düzeni sohbeti; kullanıcı sorusu: "global ve profesyonel olarak bunları yapanlar ile bizim şuan yaptığımız sistem arasıda fark ve eksiklik var mı ?"; karşılaştırma: EHS yazılımları (Enablon, EcoOnline, HSI, Ideagen, SAI360) ve HRIS kaynakları (SHRM, HiBob, SAP, Infor); kaynak sorular: yüksek → 1, 2, 3; orta → 5, 6, 7; diğer → 8, 9, 10)*
**Karar:** Aşağıdakiler iş planına eklenir:

1. **Personelin tehlike ve ramak kala bildirmesi** — her personel Benim Sayfam'dan (ve telefondan) tehlike / ramak kala / güvensiz durum bildirir: yer (konum/birim), açıklama, fotoğraf; isteğe bağlı adı gizli. Kayıt İSG sorumlusuna düşer, İSG modülünde (A-39 bölüm 4) incelenir, gerekirse DÖF açılır; bildirene durum bildirimi gider.
2. **Telefonda rahat kullanım** — tüm ekranlar telefona uyumlu olur; önce saha ekranları (olay bildirimi, saha denetimi kontrol listeleri, görevler, KKD teslim). Onaylı tasarım dili korunur. Çevrimdışı çalışma sonraki aşama.
3. **Ortak onay akışı** — tüm modüllerin kullandığı tek onay motoru: adımlar (birim yöneticisi A-27, İK, modül yöneticisi, belirli kişi), süre aşımı hatırlatması, vekalet, ret gerekçesi, geçmiş; ilk kullanımlar: izin, görevlendirme, personelin bilgi değişikliği, eğitim onayı, kadro talebi. Akışlar modülün Ayarlar ve Tanımlar'ından düzenlenir.
4. **Taşeron, yüklenici ve gönüllü İSG takibi** — İSG modülünde dış kişiler: firma (temizlik, güvenlik, depo vb.), kişi, belgeler (İSG eğitimi, sağlık raporu, sigorta), süreleri ve hatırlatma; afet sahasındaki gönüllülerin İSG bilgilendirmesi ve kaydı. Dış kişiler sisteme giriş yapmaz; İSG sorumlusu girer.
5. **Politika okuma onayı** — KVKK aydınlatma metni, iç yönetmelikler, İSG talimatları personele atanır; personel Benim Sayfam'da okuyup "Okudum, anladım" der; tarih, saat ve metin sürümü kaydedilir; okumayanlara hatırlatma; metin değişince yeniden onay. Rapor: kim okudu / okumadı.
6. **Gösterge raporları** — İK: personel sayısı eğilimi, devir hızı, devamsızlık, ortalama kıdem, eğitim saati/kişi; İSG: kaza sıklık ve ağırlık oranları, ramak kala sayısı, DÖF kapanma süresi, uyum yüzdesi; birim/konum süzgeci ve dönem karşılaştırması.
7. **Telefona anında bildirim** — tarayıcı bildirimi (web push; uygulama kurulmaz); personel izin verirse görev, onay ve hatırlatmalar telefona/bilgisayara anında gelir. Tarayıcı bildirim servisleri dış servis olduğundan açılması ayrı onayla; bildirim içeriğinde kişisel/sağlık verisi bulunmaz (yalnız "Yeni göreviniz var").
8. **Çok dil** — arayüz Türkçe + İngilizce, Arapça (sağdan sola düzen), Fransızca; kullanıcı Ayarlar'dan dil seçer; sabit metinler dil dosyasında (T-17), kurumun girdiği adlar (birim, unvan, eğitim) Türkçe kalır, istenirse çeviri alanı.
9. **İş izni** — İSG modülünde sıcak iş, yüksekte çalışma, elektrikli iş izni: talep, risk kontrol listesi, onay, geçerlilik, kapanış.

* Öncelik sırası: 1, 2, 3 → 5, 6, 7 → 8, 9, 10; her biri ayrı PR, canlıya yönetici onayıyla.
* İSG ile ilgili maddeler (1, 4, 9) [İSG Modülü — Tasarım Dokümanı](<https://linear.app/taylankasimbasoglu/document/isg-modulu-tasarim-dokumani-ecc2d875897d>) kapsamında uygulanır; madde 6 (politika okuma onayı) A-43 kapsamındadır.

**Gerekçe:** Global İK ve İSG yazılımlarında standart olan ve kurumun ihtiyacına uyan eksikler kapatılır.
**Reddedilen:**

* 4 Bordro programına aktarım dosyası.

**Şema:**

```
Yüksek: 1 Personel bildirimi (Benim Sayfam/telefon) · 2 Telefon uyumu (saha ekranları önce) · 3 Ortak onay motoru
Orta:   5 Taşeron/yüklenici/gönüllü İSG · 6 Politika okuma onayı · 7 Gösterge raporları
Diğer:  8 Anında bildirim (web push, onayla) · 9 Çok dil (TR/EN/AR/FR) · 10 İş izni
Yok:    4 Bordro aktarımı
```

### A-46 · Global karşılaştırma (2): ISO 45001 yönetim döngüsü, mevzuat listesi, saha ve yolculuk güvenliği, psikososyal risk, ziyaretçi girişi, QR etiketi, planlı bakım, LOTO ve değişiklik yönetimi

**13.12.2026 · Atlanan global uygulamalar** *(Sunucu düzeni sohbeti; kullanıcı sorusu: "globalde yapılan ama bizim atladığımız birşey varsa söyle"; kaynaklar: ISO 45001:2018 (5.2 politika, 6.2 hedefler, 9.1.2 yasal uyum değerlendirmesi, 9.2 iç tetkik, 9.3 yönetimin gözden geçirmesi), ISO 45003:2021, GISF/EISF ve HPN insani güvenlik rehberleri (yolculuk takibi, brifing, personel bakımı), İşyerlerinde Acil Durumlar Yönetmeliği (ziyaretçi bilgilendirmesi), EHS yazılımları (LOTO, değişiklik yönetimi); kaynak sorular: seçilen 1, 2, 4, 5, 6, 7, 8, 9)*
**Karar:** İş planına eklenir:

1. **İSG yönetim döngüsü (ISO 45001)** — İSG politikası (sürümlü, onaylı, A-43 ile personele tebılğ), ölçülebilir yıllık İSG hedefleri ve eylem planları (sorumlu, tarih, ilerleme; gösterge raporlarıyla bağlı, A-42), iç tetkik programı ve bulguları (DÖF'e bağlı), yıllık yönetimin gözden geçirmesi toplantısı (girdiler: önceki eylemler, hedeflerin durumu, kaza/olay eğilimleri, uyum değerlendirmesi, denetim sonuçları; çıktılar: kararlar ve yeni eylemler).
2. **Mevzuat ve yükümlülük listesi** — her mevzuat (kanun/yönetmelik/teblig) ve getirdiği yükümlülük; ilgili bölüm ve sorumlu; uyum durumu (uygun / kısmen / değil) ve kanıt; düzenli uyum değerlendirmesi; mevzuat değişikliği elle işaretlenince ilgili sorumlulara bildirim. Başlangıç listesi bu sohbette kullanılan mevzuattan kodla gelir; düzenlenebilir (A-44 kuralı).
3. **Saha ve yolculuk güvenliği** (Görevlendirme ve Saha, A-38) — görev öncesi güvenlik brifingi (okundu onayı, A-43), görevdeki personelin belirlenen aralıkta **"iyiyim" bildirimi** (Benim Sayfam / telefondan; kaçırılırsa sorumluya ve İK'ya uyarı), acil durumda ulaşılacak kişiler (personel kartındaki acil durum kişisi, A-36), görev dönüş kaydı. Konum takibi yapılmaz; yalnız kişinin kendi bildirdiği durum kaydedilir.
4. **Psikososyal risk ve personel bakımı** — psikososyal risklerin risk değerlendirmesine eklenmesi; anonim nabız anketi (mevcut geri bildirim/anket altyapısıyla; yalnız toplu sonuç, kişiye inilmez); kritik olay (afet görevi, kaza) sonrası destek yönlendirmesi ve bilgilendirme. Kişisel sağlık verisi tutulmaz.
5. **Ziyaretçi girişi ve acil durum bilgilendirmesi** — ziyaretçi kaydı (ad, kurum, ziyaret edilen, giriş-çıkış saati), girişte acil durum ve tahliye bilgilendirmesi onayı, işyerindeki ziyaretçi listesi (tahliye sayımı için); KVKK: asgari veri, kısa saklama süresi (Ayarlar'dan), aydınlatma metni.
6. **Ekipmana QR etiketi** — her ekipman için yazdırılabilir QR etiketi; telefonla okutulunca (giriş yapmış ve yetkili kullanıcıya) ekipman kartı açılır: kontrol çizelgesi (A-45), talimat (A-43), arıza talebi, periyodik kontrol ve bakım geçmişi. QR yalnız ekipman kimliğini içerir, kişisel veri içermez.
7. **Planlı bakım ve servis sözleşmeleri** — ekipman bazında planlı bakım takvimi (üretici önerisi / sözleşme), servis firması ve sözleşme (başlangıç-bitiş, kapsam), bakım kaydı ve raporu; sözleşme bitişi ve bakım zamanı hatırlatması (30/7/0); arıza talepleriyle (A-45) aynı ekipman geçmişi.
8. **Kilitleme-etiketleme (LOTO) ve değişiklik yönetimi** — bakım/onarımda enerji kesme ve kilitleme kaydı (kilitleyen, kilit/etiket no, başlangıç-bitiş, kaldıran), iş izniyle (A-42) bağlı; değişiklik yönetimi: depo düzeni, ekipman, süreç değişikliği talebi → risk değerlendirmesi → onay → uygulama → değişiklik sonrası kontrol; gerekiyorsa eğitim/talimat güncellemesi tetiklenir.

* Tüm listeler kodla başlar ve düzenlenebilir; canlıya yönetici onayıyla (A-66).
* İSG ile ilgili maddeler (1, 2, 5, 6, 7, 8) [İSG Modülü — Tasarım Dokümanı](<https://linear.app/taylankasimbasoglu/document/isg-modulu-tasarim-dokumani-ecc2d875897d>) kapsamında uygulanır.

**Gerekçe:** Global İSG yönetim standardı ve insani yardım sektörünün özen yükümlülüğü uygulamaları sisteme eklenir.
**Reddedilen:**

* 3 Kimyasal envanteri ve Güvenlik Bilgi Formları.

**Şema:**

```
Yönetim: 1 Politika · Hedef · İç tetkik · Yönetim değerlendirmesi · 2 Mevzuat ve uyum listesi
İnsan:   4 Saha/yolculuk (brifing · "iyiyim" · acil kişi) · 5 Psikososyal (anonim anket · kritik olay desteği) · 6 Ziyaretçi
Ekipman: 7 QR etiketi → ekipman kartı · 8 Planlı bakım + sözleşme · 9 LOTO + Değişiklik yönetimi
Yok:     3 Kimyasal envanteri / GBF
```

## Ortak platform kararı · REL · 13.12.2026

Kullanıcı onayıyla AIDEXA Merkezi Sürüm, Güncelleme, Dağıtım ve Özellik Yönetim Sistemi ortak altyapı kapsamına alınmıştır. Tek ana kaynak kod ve tek kurumsal canlı sistem esastır; izole test ortamı ikinci bir ürün değildir. Main'e birleştirme canlı yayın yetkisi vermez. Aynı doğrulanmış artefakt, açık yönetici onayıyla hemen veya planlanan zamanda canlıya terfi eder; yeni özelliklerin aktivasyonu ayrı, varsayılan kapalı ve kapsam/yetki kontrollüdür. Sistem Yönetimi altında merkezi olarak konumlandırılır. Mevcut test otomasyonuna bu kararla müdahale edilmez; sunucu doğrulaması, güvenlik, kabul ve geri dönüş planı tamamlanmadan canlı geçiş yapılmaz.

Ayrıntılı kapsam, kabul kriterleri ve alt işler: [EXA-1 — REL](<https://linear.app/taylankasimbasoglu/issue/EXA-1/rel-aidexa-merkezi-surum-guncelleme-dagitim-ve-ozellik-yonetim-sistemi>). Bu kayıt mevcut A-serisi karar numaralarını değiştirmez; REL iş paketi olarak izlenir. Bu bir geliştirme kararıdır, canlı dağıtım onayı değildir.

## Ortak altyapı ve tek canlıya geçiş kararı · 13.12.2026

Kullanıcı, önceki ortak merkezlerin tamamının iş paketlerine alınmasını ve ilk operasyonel öncelik olarak kalıcı test ortamı/test kullanıcılarının kaldırılarak mevcut AIDEXA'nın tek canlı sistem olarak işletilmesini istemiştir. İlk işlem salt okunur envanter, canlı kabul ve güvenli yayın yolu; otomatik test dağıtımı onayla dondurulabilir. Geri döndürülemez test hesabı/servis/veri kaldırma işlemleri canlı kabulü, sahiplik ve bağımlılık kontrolleri, yedek ve ayrı yetkili onay sonrasında gerçekleştirilir. Geçici izole doğrulama korunur. Yeni geliştirmelerin yayını <issue id="4ab4e558-fab4-4bb9-8834-28ce60c284b5" label="EXA-1" href="https://linear.app/taylankasimbasoglu/issue/EXA-1/rel-aidexa-merkezi-surum-guncelleme-dagitim-ve-ozellik-yonetim-sistemi" /> REL ile yönetici onayına bağlıdır.

Ana kayıtlar: [OPS EXA-23](<https://linear.app/taylankasimbasoglu/issue/EXA-23>), [INT EXA-14](<https://linear.app/taylankasimbasoglu/issue/EXA-14>), [LEG EXA-15](<https://linear.app/taylankasimbasoglu/issue/EXA-15>), [DOC EXA-16](<https://linear.app/taylankasimbasoglu/issue/EXA-16>), [SEC EXA-17](<https://linear.app/taylankasimbasoglu/issue/EXA-17>), [WFL EXA-18](<https://linear.app/taylankasimbasoglu/issue/EXA-18>), [NTF EXA-19](<https://linear.app/taylankasimbasoglu/issue/EXA-19>), [AUD EXA-20](<https://linear.app/taylankasimbasoglu/issue/EXA-20>), [RPT EXA-21](<https://linear.app/taylankasimbasoglu/issue/EXA-21>), [PCU EXA-22](<https://linear.app/taylankasimbasoglu/issue/EXA-22>). Mevcut B01/C01–04/D01–06 ve A01/A06 tanımları korunarak uzlaştırılır; yeni paket kodları mevcut modül kodlarını değiştirmez. PCU, A01 alt modülüdür; İSG ve Filo ile iki yönlü, alan/kapsam kontrollü paylaşım. Ortak servisler bütün modüllere hizmet eder. Bu karar canlı kurulum/silme yetkisi değildir.

### A-66 · Çalışma mimarisi: ChatGPT ve Claude Code → GitHub → otomatik kontroller (izole) → yayımlanmaya hazır sürüm → yönetici onayı → canlı; kalıcı test ortamı kaldırılır

**13.12.2026 · AIDEXA çalışma mimarisi ve tek canlı sistem** *(Sunucu düzeni sohbeti; kullanıcı talimatı: "Bak bir karar değişikliği var. artık çalışmamız şöyle olacak. AIDEXA çalışma mimarisi" + şema; "test bölümü tamamen kalkacak. tamamen canlı çalışmaya geçiyoruz. ona göre şuanki herşeyi canlıya alalım. test kullanıcılar yerine gerçek kullanıcıları ekleyelim."; Linear* <issue id="018581d0-7d32-4174-89fe-513c28b6deab" label="EXA-23" href="https://linear.app/taylankasimbasoglu/issue/EXA-23/ops-tek-canli-sistem-modeline-gecis-ve-kalici-test-ortaminin" /> *ve* <issue id="f5cd4635-1697-4a94-bde2-ae1a6a1399f9" label="EXA-24" href="https://linear.app/taylankasimbasoglu/issue/EXA-24/ops-01-gercek-sunucu-ve-test-hesaplarinin-salt-okunur-envanteri" />; kaynak sorular: iki geliştirici → "İkisi de dal + PR, aynı kontroller (Önerilen)"; migration → "Otomatik test, onaylı canlı (Önerilen)"; geçiş sırası → "Önce canlı hazırlık, sonra test silinir (Önerilen)"; sürüm → "Sürüm numaralı imaj + onay ekranı (Önerilen)")
**Karar:**

1. **Akış:** ChatGPT ve Claude Code yazılım geliştirir → GitHub `aidexa-core` tek ana kaynak → otomatik güvenlik ve işlev kontrolleri (geçici veya izole test ortamı) → yayımlanmaya hazır sürüm (canlı sistem değişmez) → yönetici onayı (canlıya geçiş zamanını Taylan belirler) → AIDEXA Canlı `www.aidexacore.org.tr` (yalnız onaylanan sürümler). İkinci bağımsız test ürünü geliştirilmez; test ve güvenlik kontrolleri kalkmaz, geçici/izole ortamda sentetik veriyle yapılır (<issue id="018581d0-7d32-4174-89fe-513c28b6deab" label="EXA-23" href="https://linear.app/taylankasimbasoglu/issue/EXA-23/ops-tek-canli-sistem-modeline-gecis-ve-kalici-test-ortaminin" />).
2. **İki geliştirici:** ChatGPT ve Claude Code `main`'e doğrudan yazmaz; her iş ayrı dal + PR; aynı otomatik kontroller; kontroller yeşil olmadan birleşmez; aynı dosyada aynı anda iki iş açılmaz, iş listesinde işin kimde olduğu yazılır; GitHub'da `main` koruması açılır (PR ve kontroller zorunlu, force push yok).
3. **Otomatik kontroller (her PR):** imaj derleme, güvenlik başlıkları, giriş/çıkış, birim testleri; geçici PostgreSQL'de veritabanı sıfırdan kurulur, migration'lar iki kez uygulanır (ikincide değişiklik yok); yalnız sentetik veri; başarısız veya atlanan kritik test varsa sürüm hazırlanmaz.
4. **Yayımlanmaya hazır sürüm:** `main`'e birleşen ve kontrolleri geçen kod için sürüm numaralı imaj (ör. `aidexa/portal:1.4.0`, commit/digest ile sabit) üretilir ve saklanır; Yenilikler notu (A-33) taslak hazırlanır. Canlıya otomatik `main` dağıtımı yoktur.
5. **Yönetici onayı ve canlı kurulum:** Taylan "Canlıya al" dediğinde, sessiz saatte: yedek → eksik migration'lar → aynı imaj canlıya → sağlık ve işlev kontrolü; sorunda bir önceki sürüme dönülür. Her kurulumdan sonra GitHub `main`, sunucu kaynağı ve yerel kopya eşitliği ile çalışan commit/digest raporlanır.
6. **Kalıcı test ortamı kaldırılır** (`test.aidexacore.org.tr`, `aidexa-test` realm'i ve test hesapları, test personel veritabanı, test otomatik kurulum zamanlayıcısı). Sıra: (1) salt okunur sunucu envanteri (<issue id="f5cd4635-1697-4a94-bde2-ae1a6a1399f9" label="EXA-24" href="https://linear.app/taylankasimbasoglu/issue/EXA-24/ops-01-gercek-sunucu-ve-test-hesaplarinin-salt-okunur-envanteri" />) → (2) yedek ve geri yükleme denemesi (5.8) → (3) canlı Keycloak (2.7, 2.8, 4.0a, 2.9) → (4) canlı personel veritabanı ve migration'lar (4.1) → (5) canlı portal (4.2) → (6) eşitlik kontrolü (4.3) → (7) güvenlik (5.1, 5.2, 5.3, 5.9), canlıya geçişten sonra en geç 1 gün içinde → (8) "Yeni hesap aç" (3.25) ve gerçek kullanıcıların İK ekranından eklenmesi (A-34) → (9) test ortamı: önce zamanlayıcı durdurulur, yalnız açıkça test olduğu kimlikle doğrulanan hesaplar devre dışı bırakılır, bağımlılık kontrolü ve yedekten sonra ayrı silme onayıyla silinir; ortak üretim kaynaklarına dokunulmaz. O güne kadar test ortamı mevcut haliyle çalışır (A-02, A-05, A-19).
7. **Gerçek kullanıcılar:** canlı realm `aidexa`'da, İK ekranından tek tek (A-23, A-34); MFA A-08. Kalıcı canlı test hesabı tutulmaz; geçici izole ortamlarda geçici hesaplar kullanılabilir.
8. Her canlı adım (kurulum, Nginx yenileme, veri silme, gerçek hesap açma, zamanlayıcı değişikliği) ayrı açık onayla ve sessiz saatte yapılır; Linear kaydı tek başına sunucu işlemi veya silme yetkisi değildir.

**Gerekçe:** Tek kaynak, otomatik denetim ve yönetici onayıyla canlıya yalnız denenmiş sürüm çıkar; kalıcı test bakımı ve iki ortam arasındaki fark ortadan kalkar.
**Reddedilen:**

* Kalıcı test sitesinin otomatik kontrollerle birlikte sürmesi.
* Test ortamının hemen kapatılması veya silinmesi.
* Testte elle migration.
* Toplu sürüm seçimi.
* ChatGPT'nin yalnız öneri vermesi; işe göre ayrı klasör ayrımı.

**Şema:**

```
ChatGPT ─┐
         ├─► dal + PR ─► GitHub aidexa-core (tek kaynak)
Claude ──┘                  │
                            ▼
        Otomatik kontroller (geçici/izole, sentetik veri, migration ×2)
                            ▼
        Yayımlanmaya hazır sürüm (imaj 1.x.y, commit/digest) — canlı değişmez
                            ▼
        Yönetici onayı (Taylan, sessiz saat) → yedek → migration → aynı imaj → sağlık
                            ▼
        AIDEXA Canlı www.aidexacore.org.tr (yalnız onaylı sürüm)
Kalıcı test ortamı: envanter → canlı hazırlık → gerçek kullanıcılar → onaylı silme
```

### A-67 · Canlı yedekler: sunucuda şifreli gecelik yedek + kopya Taylan'ın bilgisayarında

**13.12.2026 · Yedek yeri** *(Sunucu düzeni sohbeti;* <issue id="018581d0-7d32-4174-89fe-513c28b6deab" label="EXA-23" href="https://linear.app/taylankasimbasoglu/issue/EXA-23/ops-tek-canli-sistem-modeline-gecis-ve-kalici-test-ortaminin" /> *adım 2 / iş listesi 5.8; kaynak soru: "Canlı yedekler (Keycloak veritabanı, canlı* `aidexa` *veritabanı, ileride personel veritabanı, canlı ayar ve veri klasörleri) nerede saklansın?" → "Sunucuda + benim bilgisayarıma")* — **Kapsam onaylandı — ayrıntılar açık (1 bekleyen)**
**Karar:**

1. Canlı yedek her gece sunucuda alınır ve şifrelenir. Kapsam: Keycloak veritabanı (`aidexa-identity-postgres`, realm `aidexa` ve `master`), canlı `aidexa` veritabanı (`aidexa-servisler-postgres`), canlı personel veritabanı kurulduğunda o veritabanı, `/etc/aidexa/canli` ayarları ve `/var/lib/aidexa/canli` verisi. Test ortamı ve DF Project Studio kapsam dışıdır.
2. Yedeklerin kopyası Taylan'ın bilgisayarında tutulur ve her gün otomatik aktarılır: bilgisayardaki zamanlanmış görev şifreli yedeği sunucudan indirir; bunun için yalnız yedek klasörünü okuyabilen ayrı bir SSH anahtarı kullanılır. Aktarım için bilgisayarın o saatte açık olması gerekir; sunucu kaybında en fazla 1 günlük veri kaybedilir. Anahtarın sunucuya eklenmesi ve görevin kurulumu ayrı açık onayla yapılır. Sunucu dışı depolama servisi kullanılmaz.
3. Yedek güvenilir sayılmadan önce geri yükleme denemesi yapılır: yedek ayrı ve geçici bir konteynere yüklenir, canlıya dokunulmaz, deneme sonrası geçici konteyner kaldırılır.
4. Yedek zamanlayıcısının etkinleştirilmesi ayrı açık onayla yapılır (A-66 madde 8).
5. Yedekleme çalışmalarının tamamı REL-08 (<issue id="a87d269b-d489-4361-8944-21fc545e03e1" label="EXA-9" href="https://linear.app/taylankasimbasoglu/issue/EXA-9/rel-08-yedekleme-guvenli-migration-ve-geri-donus" />) kapsamında koordine edilir. Aynı yedekleme yazılımı iki defa geliştirilmez.
6. Yedekler açık anahtarlı şifrelemeyle (age) şifrelenir. Sunucuda yalnız açık anahtar bulunur (`/etc/aidexa/canli/yedek/age.pub`); sunucu yedekleri şifreleyebilir, çözemez. Çözen gizli anahtar Taylan'ın parola yöneticisinde durur, basılı bir kopyası kilitli yerde saklanır. Gizli anahtar sunucuda tutulmaz.

**Açık ayrıntılar:** (a) saklama süresi — kullanıcı cevabı "yedekler bilgisayarda"; sunucudaki ve bilgisayardaki saklama süreleri netleştirilecek. Nihai politika yedekleme kapasitesi, veri kaybı toleransı, geri yükleme süresi ve kişisel veri saklama yükümlülükleri incelenerek belirlenir; değerlendirmedeki öneri <issue id="a87d269b-d489-4361-8944-21fc545e03e1" label="EXA-9" href="https://linear.app/taylankasimbasoglu/issue/EXA-9/rel-08-yedekleme-guvenli-migration-ve-geri-donus" />'dadır.

**Karar kaydı (KAR-001):**

* Ana sınıf: ALT
* Kararın alındığı kanal: Claude (Sunucu düzeni sohbeti); madde 5 doğrudan kullanıcı (Claude sohbetinde iletildi)
* Kullanıcı onayının verildiği kanal ve tarih: Claude sohbeti, 13.12.2026 (madde 1–4: seçenekli soru cevabı "Sunucuda + benim bilgisayarıma"; madde 2 aktarım: seçenekli soru cevabı "Günlük otomatik aktarım" 23:36; madde 6: seçenekli soru cevabı "Açık anahtar sunucuda, gizli anahtar sende" 23:39; madde 5: kullanıcı mesajı 23:26)
* Kaynak referansı: <issue id="018581d0-7d32-4174-89fe-513c28b6deab" label="EXA-23" href="https://linear.app/taylankasimbasoglu/issue/EXA-23/ops-tek-canli-sistem-modeline-gecis-ve-kalici-test-ortaminin" /> devir kaydı (13.12.2026); doğrulanmış sohbet bağlantısı yok
* Kayda geçiren kanal: Claude
* Geliştirme sorumlusu: REL-08 (<issue id="a87d269b-d489-4361-8944-21fc545e03e1" label="EXA-9" href="https://linear.app/taylankasimbasoglu/issue/EXA-9/rel-08-yedekleme-guvenli-migration-ve-geri-donus" />) kapsamında; kanal dağılımı kesinleşmedi
* Etkilenen modüller: kimlik (Keycloak), canlı portal, personel veritabanı, canlı servisler
* İlgili Linear görevleri: <issue id="a87d269b-d489-4361-8944-21fc545e03e1" label="EXA-9" href="https://linear.app/taylankasimbasoglu/issue/EXA-9/rel-08-yedekleme-guvenli-migration-ve-geri-donus" />, <issue id="018581d0-7d32-4174-89fe-513c28b6deab" label="EXA-23" href="https://linear.app/taylankasimbasoglu/issue/EXA-23/ops-tek-canli-sistem-modeline-gecis-ve-kalici-test-ortaminin" />

**Gerekçe:** Sunucu kaybolsa bile verinin bir kopyası sunucu dışında kalır; yeni dış servis gerekmez.
**Reddedilen:**

* Sunucuda + şifreli kopya sunucu dışı depolama servisine.
* Yalnız sunucuda.
* Haftalık elle aktarım.
* Günlük elle aktarım.
* Tek parola, parola yöneticisinde (parola sunucuda da bulunmak zorunda).

**Şema:**

```
Her gece (sunucu)                         Her gün otomatik (salt okunur SSH anahtarı)
Keycloak DB  ─┐
aidexa DB    ─┤─► şifreli yedek ─► /opt/aidexa/yedek ──► Taylan'ın bilgisayarı
personel DB  ─┤        (canlı kapsam)
/etc + /var  ─┘
Geri yükleme denemesi: geçici konteyner → doğrula → kaldır (canlıya dokunmaz)
```

### A-68 · Canlı personel veritabanı: mevcut canlı PostgreSQL'de ayrı veritabanı

**13.12.2026 · Canlı personel veritabanının yeri** *(Sunucu düzeni sohbeti;* <issue id="018581d0-7d32-4174-89fe-513c28b6deab" label="EXA-23" href="https://linear.app/taylankasimbasoglu/issue/EXA-23/ops-tek-canli-sistem-modeline-gecis-ve-kalici-test-ortaminin" /> */* <issue id="fa8babbc-2c99-41b4-afda-33fd1b11fe0e" label="EXA-27" href="https://linear.app/taylankasimbasoglu/issue/EXA-27/ops-04-onayli-surumun-kontrollu-canliya-alinmasi" />; kaynak soru: "Canlı personel veritabanı nerede dursun?" → "Mevcut canlı PostgreSQL'de ayrı veritabanı") — **Onaylandı**
**Karar:**

1. Canlı personel veritabanı `aidexa-servisler-postgres` içinde ayrı bir veritabanı olarak kurulur: `aidexa_people`. Yeni konteyner açılmaz.
2. Sahip rolü `people_owner` (migration'ları uygular); uygulama rolü `people_runtime` (yalnız gerekli tablo yetkileri, tablo oluşturamaz).
3. Migration 001–033 sırayla uygulanır ve iki kez çalıştırılır; ikinci çalışmada değişiklik olmamalıdır. Test personel verisi canlıya taşınmaz; tek istisna A-34'teki Japon isimli personel kartlarıdır (normal kayıt, işaretsiz; gerçek personel girildiğinde İK düzeltir veya pasifleştirir).
4. Canlı portal bu veritabanına `people_runtime` ile bağlanır. Veritabanı A-67 yedek kapsamındadır.
5. Kurulum, yedek ve geri yükleme denemesinden sonra ayrı açık onayla yapılır.

**Gerekçe:** Yedek ve işletim tek PostgreSQL'den yürütülür; rol ayrımıyla personel verisi uygulama yetkilerinden ayrılır.
**Reddedilen:**

* Ayrı yeni PostgreSQL konteyneri.

**Şema:**

```
aidexa-servisler-postgres
  ├─ aidexa          (mevcut)
  └─ aidexa_people   (yeni) — people_owner: migration 001–033 ×2
                             — people_runtime ◄── canlı portal
```

**Karar kaydı (KAR-001):**

* Ana sınıf: ALT
* Kararın alındığı kanal: Claude (Sunucu düzeni sohbeti)
* Kullanıcı onayının verildiği kanal ve tarih: Claude sohbeti, 13.12.2026 23:39 (seçenekli soru)
* Kaynak referansı: <issue id="fa8babbc-2c99-41b4-afda-33fd1b11fe0e" label="EXA-27" href="https://linear.app/taylankasimbasoglu/issue/EXA-27/ops-04-onayli-surumun-kontrollu-canliya-alinmasi" /> kaydı; doğrulanmış sohbet bağlantısı yok
* Kayda geçiren kanal: Claude
* Geliştirme sorumlusu: Claude (sunucu kurulumu, <issue id="018581d0-7d32-4174-89fe-513c28b6deab" label="EXA-23" href="https://linear.app/taylankasimbasoglu/issue/EXA-23/ops-tek-canli-sistem-modeline-gecis-ve-kalici-test-ortaminin" /> / <issue id="fa8babbc-2c99-41b4-afda-33fd1b11fe0e" label="EXA-27" href="https://linear.app/taylankasimbasoglu/issue/EXA-27/ops-04-onayli-surumun-kontrollu-canliya-alinmasi" />)
* Etkilenen modüller: Personel ve Organizasyon, İSG, canlı portal
* İlgili Linear görevleri: <issue id="018581d0-7d32-4174-89fe-513c28b6deab" label="EXA-23" href="https://linear.app/taylankasimbasoglu/issue/EXA-23/ops-tek-canli-sistem-modeline-gecis-ve-kalici-test-ortaminin" />, <issue id="fa8babbc-2c99-41b4-afda-33fd1b11fe0e" label="EXA-27" href="https://linear.app/taylankasimbasoglu/issue/EXA-27/ops-04-onayli-surumun-kontrollu-canliya-alinmasi" />

### A-69 · Kullanıcı sayfalarında Türkçe kısa adresler; veri adresleri `/panel/people-v1` olarak kalır

**14.12.2026 · Sayfa adresleri** *(Sunucu düzeni sohbeti; kullanıcı sorusu: "[https://www.aidexacore.org.tr/panel/people-v1/me/home-ui](<https://www.aidexacore.org.tr/panel/people-v1/me/home-ui>) değilde [https://www.aidexacore.org.tr/panel/me/home-ui](<https://www.aidexacore.org.tr/panel/me/home-ui>) gibi yada [https://www.aidexacore.org.tr/panel/me](<https://www.aidexacore.org.tr/panel/me>) felan olmuyor ?"; kaynak sorular: "Kişisel sayfaların adresleri nasıl olsun?" → "Türkçe kısa adresler"; "Adres değişikliği ne zaman yapılsın?" → "Bu geceki kabulden sonra, 1.4.1 sürümüyle")* — **Kapsam onaylandı — ayrıntılar açık (1 bekleyen)**
**Karar:**

1. Genel kural (kullanıcı talimatı, 14.12.2026 00:14: "daima direk adres görünsün. istiyorum. adres çubuğunda uzun uzun adres olmasın isiyorum"): tüm sistemde ve tüm modüllerde adres çubuğunda daima kısa, doğrudan Türkçe sayfa adresi görünür. Sürüm öneki (`people-v1` gibi), teknik ekler (`-ui` gibi) ve uzun iç yollar adres çubuğunda görünmez. Kişisel ve personel sayfaları da bu kurala göre açılır. Örnekler: Benim Sayfam `/benim-sayfam`, personel kartım `/benim-sayfam/kartim`, İK ekranı `/panel/personel`. Bu düzen mevcut Türkçe adreslerle (`/panel/sosyal-yardim-hizmetleri`, `/isg` gibi) uyumludur.
2. Eski uzun adresler (`/panel/people-v1/...-ui`) yeni adrese yönlendirilir.
3. Arka plandaki veri (API) adresleri `/panel/people-v1/...` olarak kalır; kullanıcı bunları görmez.
4. Değişiklik bu geceki canlı kabulden sonra 1.4.1 sürümüyle yapılır: dal + PR, otomatik kontroller, kullanıcı onayıyla canlıya (A-66).

**Açık ayrıntı:** (a) diğer kişisel/personel sayfalarının adres listesi; PR'da kullanıcı onayına sunulur.

**Gerekçe:** Adresler okunur ve kalıcı olur; API sürümü değişse de yer imleri bozulmaz.
**Reddedilen:**

* İngilizce kısa adresler (`/panel/me`).
* Adreslerin olduğu gibi kalması.
* Değişikliğin bu gece hemen yapılması.

**Şema:**

```
Kullanıcı görür          Arka plan (görünmez)
/benim-sayfam      ──►  /panel/people-v1/... (API)
/benim-sayfam/kartim
/panel/personel
/panel/people-v1/...-ui  ──(yönlendirme)──►  yeni adres
```

**Karar kaydı (KAR-001):**

* Ana sınıf: GEN (etiket: DS — gezinme)
* Kararın alındığı kanal: Claude (Sunucu düzeni sohbeti)
* Kullanıcı onayının verildiği kanal ve tarih: Claude sohbeti, 14.12.2026 00:14 (seçenekli soru)
* Kaynak referansı: <issue id="10dab6aa-ce73-41a2-9bb5-ca5687658c5a" label="EXA-66" href="https://linear.app/taylankasimbasoglu/issue/EXA-66/gen-kullanici-sayfalarina-turkce-kisa-adresler-141" />; doğrulanmış sohbet bağlantısı yok
* Kayda geçiren kanal: Claude
* Geliştirme sorumlusu: kesinleşmedi (önerilen: Claude; arayüz incelemesi ChatGPT)
* Etkilenen modüller: Personel ve Organizasyon, Benim Sayfam, canlı portal, Nginx
* İlgili Linear görevleri: <issue id="10dab6aa-ce73-41a2-9bb5-ca5687658c5a" label="EXA-66" href="https://linear.app/taylankasimbasoglu/issue/EXA-66/gen-kullanici-sayfalarina-turkce-kisa-adresler-141" />, <issue id="fa8babbc-2c99-41b4-afda-33fd1b11fe0e" label="EXA-27" href="https://linear.app/taylankasimbasoglu/issue/EXA-27/ops-04-onayli-surumun-kontrollu-canliya-alinmasi" />

### A-70 · Personel giriş hesabını yalnız yönetici, Merkezi Yönetim Paneli'nden açar

**14.12.2026 · Hesap açma yolu** *(Claude sohbeti; kullanıcı sorusu: "ayrıca personel kartı açıldığında kullanıcı buradan ayrıca açılacak değil mi ?"; kullanıcı talimatı: "kullanıcıları admin açsın bence"; kaynak soru: "'Kullanıcıları admin açsın' nasıl uygulansın?" → "Yalnız yönetici, yalnız Yönetim Paneli'nden")* — **Onaylandı**
**Karar:**

1. Personel giriş hesabını yalnız yönetici (portal-admin + MFA), Merkezi Yönetim Paneli › Kullanıcı yönetimi › "Yeni kullanıcı" ekranından açar. İK ekranında ve personel kartında hesap açılmaz.
2. Yönetici kullanıcıyı elle yazmaz (kullanıcı sorusu 14.12.2026 00:39: "yönetici kullanıcı seçerken personel kayıtlarında olan kişiyi bulacak sonra onun için kayıt yapacak. kendisi manuel olarak kullanıcıyı yazmayacak"): "Yeni kullanıcı" ekranında önce **personel kaydı seçilir** (aramalı liste; yalnız henüz giriş hesabı olmayan personel kartları görünür). Ad, Soyad ve kurumsal e-posta karttan otomatik gelir; hesap açılınca karta otomatik bağlanır (Keycloak kimliği karta yazılır). Personel kartındaki "Kullanıcı seç" yalnız önceden açılmış hesapları (ör. `taylan`) karta bağlamak için kalır (A-23).
3. Hesap kuralları (A-23'ten korunan hükümler, artık panelde uygulanır): kurumsal e-posta zorunlu ve benzersizdir (kartta yoksa hesap açılmaz, önce kart tamamlanır); kullanıcı adı ad.soyad olarak önerilir (Türkçe harfler çevrilir: ç→c, ğ→g, ı→i, ö→o, ş→s, ü→u; aynısı varsa aysun.akin2, aysun.akin3) ve değiştirilebilir. Hesap yönetilen gruba (`aidexa-managed-users`), `personel` grubuna ve seçilen modül gruplarına (A-10) eklenir. Geçici parola ekranda bir kez gösterilir (kopyala düğmesiyle), hiçbir yerde saklanmaz, personele iletilir; personel ilk girişte parolasını değiştirir. Giriş ad.soyad veya kurumsal e-posta ile yapılır. MFA A-08'e göredir. Hesap açma portal denetim kaydına ve Keycloak yönetim olaylarına (A-22) yazılır.
4. A-34 madde 7 geçerlidir: Personel ve Organizasyon ile İSG canlıya alınmadan `taylan` dışında gerçek personel hesabı açılmaz.
5. Uygulama: mevcut panel "Yeni kullanıcı" formu (bugün alanlar elle yazılıyor) 2. ve 3. maddedeki akışla ve KAR-004 düzeniyle uyumlandırılır (<issue id="ded2f21f-405a-4e8c-8abe-c8c62685d1c4" label="EXA-11" href="https://linear.app/taylankasimbasoglu/issue/EXA-11/rel-10-sistem-yonetimi-arayuzu-ve-bildirimler" />). İş listesindeki 3.25 "karttan Yeni hesap aç" işi kaldırılır.

**Gerekçe:** Görevler ayrılığı: İK kişisel bilgiyi girer, hesap ve yetkiyi yönetici açar; tek yol mükerrer ve kartı olmayan hesap riskini azaltır.
**Reddedilen:**

* İki yol (personel kartı + panel).
* Yalnız yönetici, iki yerden.
* İK karttan talep eder, yönetici açar.
* Personel karttan, personel dışı hesaplar panelden.

**Şema:**

```
İK › Personel kartı (ad, soyad, kurumsal e-posta)
        ↓
Yönetici › Yönetim Paneli › Yeni kullanıcı › [Personel seç ▼] → bilgiler karttan gelir
        ↓ Kaydet
Keycloak hesabı (yönetilen grup + personel + modül grupları) ── karta otomatik bağlı
        geçici parola bir kez → ilk girişte değişir
Önceden açılmış hesap (taylan): personel kartında "Kullanıcı seç"
Ön koşul: A-34 madde 7
```

**Karar kaydı (KAR-001):**

* Ana sınıf: GEN (etiket: MOD — Personel ve Organizasyon)
* Kararın alındığı kanal: Claude (Sunucu düzeni sohbeti)
* Kullanıcı onayının verildiği kanal ve tarih: Claude sohbeti, 14.12.2026 00:38 (talimat + seçenekli soru)
* Kaynak referansı: <issue id="ded2f21f-405a-4e8c-8abe-c8c62685d1c4" label="EXA-11" href="https://linear.app/taylankasimbasoglu/issue/EXA-11/rel-10-sistem-yonetimi-arayuzu-ve-bildirimler" />; doğrulanmış sohbet bağlantısı yok
* Kayda geçiren kanal: Claude
* Geliştirme sorumlusu: kesinleşmedi (panel formu <issue id="ded2f21f-405a-4e8c-8abe-c8c62685d1c4" label="EXA-11" href="https://linear.app/taylankasimbasoglu/issue/EXA-11/rel-10-sistem-yonetimi-arayuzu-ve-bildirimler" />)
* Etkilenen modüller: Merkezi Yönetim Paneli, Personel ve Organizasyon (İK), kimlik (Keycloak)
* İlgili Linear görevleri: <issue id="ded2f21f-405a-4e8c-8abe-c8c62685d1c4" label="EXA-11" href="https://linear.app/taylankasimbasoglu/issue/EXA-11/rel-10-sistem-yonetimi-arayuzu-ve-bildirimler" />, <issue id="69059424-e746-4a39-9501-1be4fd02b5f8" label="EXA-22" href="https://linear.app/taylankasimbasoglu/issue/EXA-22/pcu-personel-ve-kurumsal-uyum-alt-modulu" />

### A-71 · Kullanıcı türleri: Personel, Gönüllü, Bağışçı, Dış Kullanıcı (Keycloak tür grubu)

**14.12.2026 · Kullanıcı türleri** *(Claude sohbeti; kullanıcı talimatı: "Kullanıcıyı ayrıca Personel , Gönüllü , Bağışcı, Dış Kullanıcı olarak gruplandırırız. Sonra gönüllü bağışcı veya dış kullanıcı çalışmaları yaparken şimdiden hazır olmuş olur."; kaynak sorular: "Kullanıcı türü nasıl tutulsun?" → "Keycloak'ta tür grubu + panelde tür filtresi"; "Personel dışı türlerin hesabı şimdi nasıl açılsın?" → "Modülü gelince, kendi kaydından seçilerek")* — **Onaylandı**
**Karar:**

1. Dört kullanıcı türü vardır: Personel, Gönüllü, Bağışçı, Dış Kullanıcı. Her giriş hesabı tam olarak bir tür grubundadır: `tur-personel`, `tur-gonullu`, `tur-bagisci`, `tur-dis-kullanici` (Keycloak, realm `aidexa`).
2. Merkezi Yönetim Paneli kullanıcı listesinde tür sütunu ve tür filtresi bulunur. "Yeni kullanıcı" ekranında önce tür seçilir, sonra o türün kaydı seçilir (A-70 akışı).
3. Rol grupları (A-10) türden bağımsızdır. Bir türe hangi uygulamaların açılabileceği ileride tür bazında sınırlanır (ilgili modül kararlarıyla).
4. Personel hesabı personel kaydından seçilerek açılır (A-70). Gönüllü, bağışçı ve dış kullanıcı hesapları, kendi modülü geldiğinde aynı akışla kendi kaydından seçilerek açılır; o zamana kadar bu türler panelde tanımlı olur ama hesap açılamaz.
5. Mevcut `taylan` hesabı `tur-personel` grubuna eklenir. Tür gruplarının canlı Keycloak'ta kurulması ayrı onayla yapılır (<issue id="ded2f21f-405a-4e8c-8abe-c8c62685d1c4" label="EXA-11" href="https://linear.app/taylankasimbasoglu/issue/EXA-11/rel-10-sistem-yonetimi-arayuzu-ve-bildirimler" /> kapsamında).

**Gerekçe:** Gönüllü, bağışçı ve dış kullanıcı çalışmaları başladığında hesap yapısı hazır olur; tür bazında filtre ve yetki sınırı kolaylaşır.
**Reddedilen:**

* Türün yalnız hesap niteliği (attribute) olarak tutulması.
* Personel dışı türlerin hesabının şimdilik panelde elle açılması.

**Şema:**

```
Giriş hesabı ── tür grubu (tam bir tane)     ── rol grupları (A-10, türden bağımsız)
  tur-personel       ← personel kaydından (A-70)  — şimdi
  tur-gonullu        ← gönüllü kaydından          — modülü gelince
  tur-bagisci        ← bağışçı kaydından          — modülü gelince
  tur-dis-kullanici  ← dış kullanıcı kaydından     — modülü gelince
Panel: [Tür ▼] filtresi · Yeni kullanıcı: Tür seç → Kayıt seç
```

**Karar kaydı (KAR-001):**

* Ana sınıf: GEN (etiket: INT — gönüllü/bağışçı modülleri)
* Kararın alındığı kanal: Claude (Sunucu düzeni sohbeti)
* Kullanıcı onayının verildiği kanal ve tarih: Claude sohbeti, 14.12.2026 00:42 (talimat + seçenekli soru)
* Kaynak referansı: <issue id="ded2f21f-405a-4e8c-8abe-c8c62685d1c4" label="EXA-11" href="https://linear.app/taylankasimbasoglu/issue/EXA-11/rel-10-sistem-yonetimi-arayuzu-ve-bildirimler" />; doğrulanmış sohbet bağlantısı yok
* Kayda geçiren kanal: Claude
* Geliştirme sorumlusu: kesinleşmedi (panel <issue id="ded2f21f-405a-4e8c-8abe-c8c62685d1c4" label="EXA-11" href="https://linear.app/taylankasimbasoglu/issue/EXA-11/rel-10-sistem-yonetimi-arayuzu-ve-bildirimler" />; canlı Keycloak tür grupları Claude, onayla)
* Etkilenen modüller: Merkezi Yönetim Paneli, kimlik (Keycloak), Personel ve Organizasyon; ileride Gönüllü, Bağış ve Dış Kullanıcı modülleri
* İlgili Linear görevleri: <issue id="ded2f21f-405a-4e8c-8abe-c8c62685d1c4" label="EXA-11" href="https://linear.app/taylankasimbasoglu/issue/EXA-11/rel-10-sistem-yonetimi-arayuzu-ve-bildirimler" />, <issue id="4be1072b-40b8-44a5-87c6-d8a6ed588941" label="EXA-40" href="https://linear.app/taylankasimbasoglu/issue/EXA-40/sec-01-d05-kimlik-rol-ve-kapsam-politikalari" />

### A-81 · Aday kabulü: canlıya dokunmadan, aynı sunucuda izole ortamda; sentetik realm ve 4 sentetik rol

**15.12.2026 · İzole aday kabulü** *(Claude sohbeti; kaynak sorular: "Canlıya dokunmadan ilerlemek için hangi yolu seçiyorsun?" → "Canlıya dokunmadan izole devam (Önerilen)"; "Sentetik kullanıcıların rolleri nasıl eşlensin?" → "Önerilen eşleme"; "Admin MFA bu turda test edilsin mi?" → "Ertele, açık madde olarak kalsın"; önceki onaylar: ayrı izole kurulum, sentetik realm, roller Personel/Yetkisiz/İSG/Admin, kanıt = ekran görüntüsü + sonuç tablosu, HTTPS için kendinden imzalı sertifika)* — **Onaylandı**
**Karar:**

1. Aday (CI'dan geçmiş main sürümü) kabulü canlıda yapılmaz. Canlı portal, canlı Keycloak, Nginx, üretim PostgreSQL ve `/opt/aidexa/kaynak` değiştirilmez. Kabul aynı sunucuda, `/opt/aidexa/izole-kabul` altında yapılır.
2. İzole ortam: ayrı Docker ağı `izole-net` (`--internal`, dışarı erişim yok); `izole-portal.test` ve `izole-sso.test` kendi kapsayıcılarında 443/TLS ile çalışır; host'a port yayını yok. Kaynak, deploy checkout'tan `git archive` ile ayrı kopyaya alınır.
3. Kimlik: ayrı Keycloak instance'ı (`quay.io/keycloak/keycloak:26.8.2-3`), sentetik realm `aidexa`; canlı realm/client ayarlarına dokunulmaz. Sertifika kendinden imzalı, 14 gün.
4. Sentetik roller (portal rol yapısına göre): Personel → `portal-access` + `access-cash-aid-tracking`; İSG → `portal-access` + `access-occupational-safety`; Admin → `portal-access` + `portal-admin` + `access-occupational-safety`; Yetkisiz → rol yok (403 beklenir). Kullanıcılar `@izole.invalid`, gerçek kişi verisi yok; parolalar yalnız sunucuda 600 izinli dosyada.
5. Admin MFA (`acr`/OTP) kabulü ertelendi; ayrı kabul turunda yapılır.
6. Kanıt: PASS/FAIL tablosu + sentetik ekran görüntüleri (SHA-256 ile), `/opt/aidexa/izole-kabul/handoff-results/`; sonuç <issue id="cd9f76fa-d79e-4568-9960-aabd0fda70f7" label="EXA-58" href="https://linear.app/taylankasimbasoglu/issue/EXA-58/ds-01-tasarim-kaynak-ve-ekran-envanteri" /> yorumunda.

**Gerekçe:** Canlıya risk olmadan gerçek SSO, rol ve ekran kanıtı alınır; ayrı test makinesi gerekmez.
**Reddedilen:**

* Kabulün doğrudan canlıda yapılması.
* Ayrı test sunucusu (VPS).
* 443 engeli için origin doğrulamasına geliştirme portu kod değişikliği (gereksiz; portsuz https zaten geçerli).
* Admin MFA'nın bu turda test edilmesi.

**Şema:**

```
Sunucu (aynı makine)
 ├─ CANLI: Nginx :443, portal, Keycloak, PostgreSQL   ── dokunulmaz
 └─ /opt/aidexa/izole-kabul
     └─ izole-net (internal, dışarı yok, host'a port yok)
         ├─ izole-sso.test:443    Keycloak, sentetik realm aidexa
         ├─ izole-portal.test:443 aidexa/portal:test-<sha7>
         └─ test kapsayıcısı (Chromium) → 4 sentetik kullanıcı → PASS/FAIL + ekran
```

**Karar kaydı (KAR-001):**

* Ana sınıf: ALT (etiket: KOR — kabul yöntemi, DS — DS-01 kabulü)
* Kararın alındığı kanal: Claude (IDEXA Design System sohbeti)
* Kullanıcı onayının verildiği kanal ve tarih: Claude sohbeti, 15.12.2026 00:36–00:56 (seçenekli sorular)
* Kaynak referansı: <issue id="cd9f76fa-d79e-4568-9960-aabd0fda70f7" label="EXA-58" href="https://linear.app/taylankasimbasoglu/issue/EXA-58/ds-01-tasarim-kaynak-ve-ekran-envanteri" /> yorumu "İzole aday kabulü — sonuç (15.12.2026)"; doğrulanmış sohbet bağlantısı yok
* Kayda geçiren kanal: Claude
* Geliştirme sorumlusu: Claude (komutlar), Taylan (sunucuda çalıştırma)
* Etkilenen modüller: Portal, kimlik (Keycloak), DS-01 kabulü
* İlgili Linear görevleri: <issue id="73e73429-9632-4c4b-80d4-90e06b8e2227" label="EXA-57" href="https://linear.app/taylankasimbasoglu/issue/EXA-57/ds-idexa-design-system-ve-ortak-arayuz-bilesenleri" />, <issue id="cd9f76fa-d79e-4568-9960-aabd0fda70f7" label="EXA-58" href="https://linear.app/taylankasimbasoglu/issue/EXA-58/ds-01-tasarim-kaynak-ve-ekran-envanteri" />

### A-82 · Sunucuda Claude, izole kabul ölçümleri için root olarak çalıştırılır (sınırlı kapsam)

**15.12.2026 · Sunucu Claude yetkisi** *(Claude sohbeti; kaynak soru: "Sunucudaki Claude 'aidexa' kullanıcısında ve docker yetkisi yok. Ölçüm için docker gerekiyor. Nasıl ilerleyelim?" → "Claude'u root olarak çalıştır")* — **Onaylandı**
**Karar:**

1. Sunucudaki Claude Code (`/home/aidexa/.local/bin/claude`) izole kabul ölçümleri için root kullanıcısıyla, `/opt/aidexa/izole-kabul` klasöründe başlatılır; root için ayrı giriş yapılır.
2. `aidexa` kullanıcısı docker grubuna eklenmez; kalıcı yetki genişletmesi yapılmaz.
3. Oturum varsayılan izin modunda çalışır: her komut Taylan'ın onayıyla çalışır; izin atlatma (`--dangerously-skip-permissions`) kullanılmaz.
4. Kapsam yalnız izole kabul ölçümleridir (örn. <issue id="cb97a335-34ff-44bd-bf94-232bb00ca2ba" label="EXA-69" href="https://linear.app/taylankasimbasoglu/issue/EXA-69/ds-02-kab-01-kanit-mutabakati-ve-bootstrap-odak-olcumlerinin" />). Canlı portal, canlı Keycloak, Nginx, üretim PostgreSQL, `/opt/aidexa/kaynak` ve mevcut kapsayıcılar değiştirilmez; sınırlar `/opt/aidexa/izole-kabul/CLAUDE.md` dosyasında yazılıdır.
5. Linear kaydını tek kanal (sohbetteki Claude) yazar; sunucudaki Claude sonuç dosyası üretir.

**Gerekçe:** Komut gidip gelmelerini azaltır; yetki kalıcı olarak genişletilmez ve her komut kullanıcı onayına bağlı kalır.
**Reddedilen:**

* Yetki vermeden mevcut kopyala-yapıştır yöntemiyle devam.
* `aidexa` kullanıcısını docker grubuna eklemek.

**Çelişki notu:** CLAUDE.md "geniş yetki verme yok" kuralı ile gerilim var; kullanıcı risk açıklamasını görerek bu seçeneği seçti. Kalıcı yetki verilmediği ve her komut onaylı olduğu için sınırlı istisna olarak kaydedildi.

**Şema:**

```
Taylan (onay) ─► root kabuğu ─► claude (cwd /opt/aidexa/izole-kabul, varsayılan izin modu)
                                   │
                                   ├─ izole-net: izole-portal.test / izole-sso.test ── ölçüm
                                   └─ CANLI servisler / kaynak / Nginx ── DOKUNULMAZ
Çıktı: exa69-sonuc.md ─► sohbetteki Claude ─► Linear
```

**Karar kaydı (KAR-001):**

* Ana sınıf: ALT (etiket: KOR)
* Kararın alındığı kanal: Claude (IDEXA Design System sohbeti)
* Kullanıcı onayının verildiği kanal ve tarih: Claude sohbeti, 15.12.2026 01:46 (seçenekli soru)
* Kaynak referansı: <issue id="cb97a335-34ff-44bd-bf94-232bb00ca2ba" label="EXA-69" href="https://linear.app/taylankasimbasoglu/issue/EXA-69/ds-02-kab-01-kanit-mutabakati-ve-bootstrap-odak-olcumlerinin" />; doğrulanmış sohbet bağlantısı yok
* Kayda geçiren kanal: Claude
* Etkilenen: sunucu işletimi, izole kabul
* İlgili Linear görevleri: <issue id="cb97a335-34ff-44bd-bf94-232bb00ca2ba" label="EXA-69" href="https://linear.app/taylankasimbasoglu/issue/EXA-69/ds-02-kab-01-kanit-mutabakati-ve-bootstrap-odak-olcumlerinin" />, <issue id="ea7ed108-f98f-4e2c-9a26-d79e58f32217" label="EXA-70" href="https://linear.app/taylankasimbasoglu/issue/EXA-70/ds-02-kab-02-izole-kabul-ortami-ve-eksik-br-kanitlari" />

## KAR-001 — 13.12.2026 · Onaylı ortak karar yönetimi

Kullanıcı kararı: onaylanan kararın ayrıntısı tek yetkili ilgili modül tasarım veya konuya ait CURRENT belgesinde; özeti, karar kodu ve kaynak/issue bağlantısı [Merkezi Karar Yönetimi — CURRENT](<https://linear.app/taylankasimbasoglu/document/merkezi-karar-yonetimi-current-2eb76d0581e4>) içinde tutulur. Yalnız yürürlükteki kararlar ve kimlikleri korunur; geçersiz karar içerikleri, eski karar satırları ve yenilendi notları kaldırılır. Öneri, karar onayı ve uygulama ayrı statülerdir. Modüller arası karar tek asıl kaynağa bağlanır. Her oturumda dört ortak belge ve ilgili modül kararı okunur. Geçmiş karar uzlaştırması: [GOV-01](<https://linear.app/taylankasimbasoglu/issue/EXA-65>).