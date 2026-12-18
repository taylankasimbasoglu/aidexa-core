> **SALT OKUNUR KOPYA** — Düzenleme yalnız Linear'da yapılır. Bu dosyaya elle karar eklenmez.
> **Belge:** Merkezi Karar Yönetimi — CURRENT
> **Kaynak:** <https://linear.app/taylankasimbasoglu/document/merkezi-karar-yonetimi-current-2eb76d0581e4>
> **Linear kimliği:** `93a63ed5-bbe5-4496-97d3-4481127beeec`
> **Sürüm (Linear updatedAt):** `2026-12-15T17:34:03.384Z`
> **İçerik SHA-256:** `76759491927d4956db7e5ca8813dab33ca950101e151fc2187deb090acca227e` (yalnız bu üst bilgiden sonraki özgün içerik üzerinden)
> **Yetkili kaynak:** Linear

<!-- AIDEXA-GOVERNANCE-HEADER-END -->
# AIDEXA — Merkezi Karar Yönetimi — CURRENT

Sürüm 1.3 | 13.12.2026 | Yalnız yürürlükteki onaylı kararlar; zorunlu sınıflandırma ve karar kaynağı.

## KAR-001 — Ana proje kararı: Merkezi karar indeksi ve modül bazlı ayrıntılı karar yönetimi

**Karar tarihi:** 13.12.2026
**Durum:** Onaylandı — yürürlükteki proje çalışma kuralı.
**Kapsam:** AIDEXA Core, bütün mevcut ve gelecekteki modüller, ortak servisler ve ChatGPT/Claude Code/Codex çalışma kanalları.
**Onay kaynağı:** Kullanıcı, merkezi karar indeksi + ilgili modül tasarım dokümanında ayrıntılı karar tutulması önerisini kabul etti ve ana karar olarak Linear ile iş listesine işlenmesini istedi.

### Bağlayıcı karar

Her onaylanmış kararın tek bir yetkili ayrıntılı metni bulunur. Karar ilgili modülün tasarım dokümanında veya ortak konuya ait CURRENT dokümanında saklanır; bu merkezi belgede karar numarası, kısa özeti, kapsamı, tarihi, onay durumu, ayrıntılı kaynak bağlantısı ve ilgili geliştirme görevi yer alır. Merkezi indeks ayrıntılı dokümanın ikinci bağımsız kopyası değildir. ChatGPT ve Claude kararları sohbet hafızasına bırakmaz; her çalışma oturumunda güncel ortak kayıtları ve ilgili modül kararlarını okur. Kullanıcı tarafından kabul edilmeyen öneriler onaylanmış karar olarak kaydedilemez.

### Karar yerleşim matrisi

| Karar konusu | Tek yetkili ayrıntılı kaynak |
| -- | -- |
| Tüm modüllerin UI, tema, renk, menü, SVG, bileşen kuralları | IDEXA Design System |
| Personel ve organizasyon iş kuralları | Personel ve İK — Tasarım Dokümanı |
| İSG iş kuralları | İSG Modülü — Tasarım Dokümanı |
| Araç/Filo, Sosyal Yardım, Lojistik, Bağış, Mali İşler, İdari İşler vb. | İlgili modülün mevcut veya gerektiğinde açılacak tek güncel tasarım dokümanı |
| Birden çok modülü ilgilendiren ana veri, sahiplik ve API | Ortak veri ve entegrasyon karar belgesi; mevcut yetkili kaynak önceliklidir |
| Sunucu, kimlik, altyapı, güvenli yayın | Altyapı ve Sunucu Kararları — CURRENT |
| İş bölümü, süreç, teslim, kabul ve raporlama | Merkezi Koordinasyon |
| Belge Koçan, Arşiv ve diğer mevcut proje kararları | İlgili projenin mevcut karar ve tasarım belgeleri |
| Yapılacak iş ve uygulama kanıtı | Linear issue; Proje Çalışmaları İş Listesi ve Görev Takibi bağlantılı indeks |
| Tüm onaylanan kararların özet ve kaynak bağlantıları | Bu merkezi karar indeksi |

Modüller arası kararlarda bir asıl kaynak belirlenir, diğer ilgili modül belgelerine aynı karar kimliği ve bağlantı eklenir. Ayrıntı tekrar yazılmaz. İş kuralı, ortak teknik standart ve uygulama görevi birbirinden ayrılır. Karar onayı, yazılımın tamamlandığı, canlıya dağıtıldığı veya aktivasyon izni verildiği anlamına gelmez.

### Karar kaydı standardı

Yeni ortak kararlar KAR-001, KAR-002 ... biçiminde benzersiz ve artan numara alır. Yürürlükteki A-, T-, K- ve diğer karar kodları korunur. İptal edilen karar kodu başka bir konu için yeniden kullanılmaz. Eşzamanlı çalışmada önce mevcut karar kodları kontrol edilir.
Her kayıt: karar kimliği; başlık; tarih; onaylayan/kaynak onay; kısa karar metni; kapsam/etkilenen modüller; asıl belge ve bölüm; ilgili issue/PR; bağımlılık/etki; yürürlük durumu; varsa yerine geçtiği karar; uygulama durumuna issue bağlantısı. Onay kanıtı yoksa öneri veya değerlendirme olarak ayrı tutulur.
Karar statüsü: CURRENT belgelerinde yalnız onaylı ve yürürlükteki karar bulunur. Öneriler ayrı değerlendirme kaydında tutulur. Uygulama statüsü Linear issue'da ayrıdır. Kullanıcı bir kararı güncellediğinde asıl karar metni doğrudan değiştirilir; eski karar, geçersiz indeks satırı, çelişen hüküm ve yenilendi/yerine geçti notları tüm aktif belgelerden kaldırılır. Aynı konuya ilişkin yalnız güncel karar kalır. Linear'ın doğal belge geçmişi aktif karar kaynağı olarak okunmaz; ayrıca eski karar arşivi oluşturulmaz.

### İşleyiş

1. Her yeni oturumda Merkezi Koordinasyon, IDEXA Design System, Proje Çalışmaları İş Listesi ve Görev Takibi, bu belge ve ilgili modülün tasarım dokümanı okunur.
2. Yeni istek mevcut karar ve görevlerle karşılaştırılır; taslak öneri ile kullanıcı onayı ayrılır.
3. Onaydan sonra asıl belgeye karar ayrıntısı, bu indekse kısa kayıt ve bağlantı, etkilenen modüllere referans; gerekiyorsa mevcut issue kapsamı güncellenir veya yeni iş açılır.
4. Kod PR'ı karar ve issue kimliğine bağlanır. Test/kabul kanıtı issue'da tutulur. Karar durumu ile uygulama durumu karıştırılmaz.
5. İki belge çelişirse güncel kullanıcı onayı doğrulanır, geçersiz hüküm aktif belgelerden kaldırılır. Hangi kararın güncel olduğu belirsizse kullanıcı kararı alınmadan işlem yapılmaz.
6. Yalnız halen yürürlükte olan doğrulanmış kararlar indekslenir. Geçersiz kararlar geri yüklenmez; ilgili bağımsız güncel hükümler korunur.

## Güncel ortak karar indeksi — başlangıç kayıtları

| Kimlik | Tarih | Özet | Durum | Asıl kaynak / iş |
| -- | -- | -- | -- | -- |
| KAR-001 | 13.12.2026 | Hibrit merkezi karar indeksi ve modül bazlı ayrıntılı kayıt standardı | Onaylandı | Bu belge, KAR-001 |
| KAR-002 | 13.12.2026 | Yetkili yönetici tema ve renk sistemini uygulama içinden değiştirebilmeli | Onaylandı (işlevsel gereksinim) | [IDEXA Design System](<https://linear.app/taylankasimbasoglu/document/idexa-design-system-68235b57f426>) · [EXA-64](<https://linear.app/taylankasimbasoglu/issue/EXA-64>) |
| A-71 | 14.12.2026 | **GEN** (INT etiketi) — Kullanıcı türleri Personel / Gönüllü / Bağışçı / Dış Kullanıcı; her hesap tek tür grubunda (`tur-*`); panelde tür filtresi; personel dışı türler kendi modülü gelince kendi kaydından açılır. Karar kaynağı: Claude; onay: Claude sohbeti 14.12.2026; kayda geçiren: Claude | Onaylandı | [Altyapı ve Sunucu Kararları — CURRENT](<https://linear.app/taylankasimbasoglu/document/aidexa-core-altyapi-ve-sunucu-kararlari-current-a7d4fa7dfea2>) · A-71 · [EXA-11](<https://linear.app/taylankasimbasoglu/issue/EXA-11>) |
| KAR-004 | 14.12.2026 | **DS** — Yönetim Paneli kullanıcı ve yetki formları tam sayfa ve geniş düzende; dört alan yan yana, uygulama izinleri grup başlığı + 3–4 sütun kart. Karar kaynağı: Claude; onay: Claude sohbeti 14.12.2026; kayda geçiren: Claude | Onaylandı | [IDEXA Design System](<https://linear.app/taylankasimbasoglu/document/idexa-design-system-68235b57f426>) · KAR-004 · [EXA-11](<https://linear.app/taylankasimbasoglu/issue/EXA-11>) |
| A-70 | 14.12.2026 | **GEN** (MOD etiketi) — Personel giriş hesabını yalnız yönetici, Yönetim Paneli "Yeni kullanıcı" ekranında personel kaydını seçerek açar (bilgiler karttan, elle yazılmaz; hesap karta otomatik bağlanır; geçici parola bir kez); kartta "Kullanıcı seç" yalnız önceden açılmış hesaplar için (A-23); A-34 madde 7 geçerli. Karar kaynağı: Claude; onay: Claude sohbeti 14.12.2026; kayda geçiren: Claude | Onaylandı | [Altyapı ve Sunucu Kararları — CURRENT](<https://linear.app/taylankasimbasoglu/document/aidexa-core-altyapi-ve-sunucu-kararlari-current-a7d4fa7dfea2>) · A-70 · [EXA-11](<https://linear.app/taylankasimbasoglu/issue/EXA-11>) |
| KAR-003 | 14.12.2026 | **DS** — Tüm sistemde üst başlık çubuğu, sol menü ve sayfa başlık kartı kaydırmada sabit kalır; yalnız içerik kayar. Karar kaynağı: Claude; onay: Claude sohbeti 14.12.2026; kayda geçiren: Claude | Onaylandı | [IDEXA Design System](<https://linear.app/taylankasimbasoglu/document/idexa-design-system-68235b57f426>) · KAR-003 · [EXA-61](<https://linear.app/taylankasimbasoglu/issue/EXA-61>) |
| A-34 | 13.12.2026 (güncelleme 14.12.2026) | **ALT** (etiket: KOR, MOD) — Gerçek personel kayıtları yalnız canlıda, 7 kabul kriterinden sonra; 7. kriter: Personel ve Organizasyon (3.27, 3.29) ve İSG (3.30+) kararları kodlanıp canlıya alınmadan `taylan` dışında gerçek personel eklenmez; kartlar İK ekranından, hesaplar yöneticiden (A-70). Japon isimli personel kartları (14.12.2026): canlıya normal kayıt olarak yüklenir, işaretsiz; test/demo ortamı yok; gerçek personel gelince İK düzeltir veya pasifleştirir. Güncellemenin kaynağı: Claude sohbeti, kullanıcı onayı 14.12.2026 00:20; kayda geçiren: Claude | Onaylandı | [Altyapı ve Sunucu Kararları — CURRENT](<https://linear.app/taylankasimbasoglu/document/aidexa-core-altyapi-ve-sunucu-kararlari-current-a7d4fa7dfea2>) · A-34 · [EXA-23](<https://linear.app/taylankasimbasoglu/issue/EXA-23>) |
| A-67 | 13.12.2026 | **ALT** — Canlı yedekler sunucuda şifreli gecelik + kopya Taylan'ın bilgisayarında (günlük otomatik aktarım); geri yükleme denemesi geçici konteynerde; tüm yedekleme işleri REL-08 kapsamında. Karar kaynağı: Claude; onay: Claude sohbeti 13.12.2026; kayda geçiren: Claude | Kapsam onaylandı — ayrıntılar açık (1 bekleyen: saklama süresi) | [Altyapı ve Sunucu Kararları — CURRENT](<https://linear.app/taylankasimbasoglu/document/aidexa-core-altyapi-ve-sunucu-kararlari-current-a7d4fa7dfea2>) · A-67 · [EXA-9](<https://linear.app/taylankasimbasoglu/issue/EXA-9>) · [EXA-23](<https://linear.app/taylankasimbasoglu/issue/EXA-23>) |
| A-68 | 13.12.2026 | **ALT** — Canlı personel veritabanı `aidexa_people`, mevcut `aidexa-servisler-postgres` içinde; roller people_owner / people_runtime; migration 001–033 iki kez; test verisi taşınmaz (tek istisna A-34 Japon isimli personel kartları, 14.12.2026). Karar kaynağı: Claude; onay: Claude sohbeti 13.12.2026; kayda geçiren: Claude | Onaylandı | [Altyapı ve Sunucu Kararları — CURRENT](<https://linear.app/taylankasimbasoglu/document/aidexa-core-altyapi-ve-sunucu-kararlari-current-a7d4fa7dfea2>) · A-68 · [EXA-27](<https://linear.app/taylankasimbasoglu/issue/EXA-27>) |
| A-69 | 14.12.2026 | **GEN** (DS etiketi) — Adres çubuğunda daima kısa, doğrudan Türkçe adres (tüm sistem); kişisel sayfalar (`/benim-sayfam`, `/benim-sayfam/kartim`, `/panel/personel`); eski adresler yönlenir; API `/panel/people-v1` kalır; 1.4.1 ile. Karar kaynağı: Claude; onay: Claude sohbeti 14.12.2026; kayda geçiren: Claude | Kapsam onaylandı — ayrıntılar açık (1 bekleyen: sayfa adres listesi) | [Altyapı ve Sunucu Kararları — CURRENT](<https://linear.app/taylankasimbasoglu/document/aidexa-core-altyapi-ve-sunucu-kararlari-current-a7d4fa7dfea2>) · A-69 · [EXA-66](<https://linear.app/taylankasimbasoglu/issue/EXA-66>) |
| A-72 | 14.12.2026 | **MOD** (GEN etiketi) — Görev yetkileri (İK, İSG sorumlusu, birim yöneticisi vb.) uygulama içinde, AIDEXA veritabanında tutulur; Keycloak realm'e dokunulmaz; vekalet (A-58) bu yetkileri devreder; vekalet kodundan önce rol tasarımı konuşulur. Karar kaynağı: Claude; onay: Claude sohbeti 14.12.2026; kayda geçiren: Claude | Kapsam onaylandı — ayrıntılar açık (1 bekleyen: rol tasarımı) | [Personel ve İK — Tasarım Dokümanı](<https://linear.app/taylankasimbasoglu/document/personel-ve-ik-tasarim-dokumani-0e7642624631>) · A-72 |
| A-73 | 14.12.2026 | **MOD** — İnsan Kaynakları Müdürlüğü ve İdari İşler Müdürlüğü resmî şemaya uygun iki ayrı müdürlük; ikisinin yöneticisi aynı kişi (İnsan Kaynakları ve İdari İşler Müdürü); İK Yöneticisi İK'ya, diğer çalışanlar İdari İşler'e. Karar kaynağı: Claude; onay: Claude sohbeti 14.12.2026; kayda geçiren: Claude | Onaylandı | [Personel ve İK — Tasarım Dokümanı](<https://linear.app/taylankasimbasoglu/document/personel-ve-ik-tasarim-dokumani-0e7642624631>) · A-73 |
| A-74 | 14.12.2026 | **MOD** — Unvan kataloğunda her "… Uzman Yardımcısı" unvanının "… Uzmanı" karşılığı da tanımlı olur; yeni eklemede kendiliğinden eklenir; mevcut eksikler tamamlanır; Grafik Uzman Yardımcısının karşılığı Grafik Tasarım Uzmanı. Karar kaynağı: Claude; onay: Claude sohbeti 14.12.2026; kayda geçiren: Claude | Onaylandı | [Personel ve İK — Tasarım Dokümanı](<https://linear.app/taylankasimbasoglu/document/personel-ve-ik-tasarim-dokumani-0e7642624631>) · A-74 |
| A-75 | 14.12.2026 | **MOD** — Lokasyonlar üç tür: Genel Merkez (İstanbul), Şube (Ankara), temsilcilikler; Esenler Aşevi Yardım ve Afet Direktörlüğüne bağlı alt birim (İşletme Müdürü); Geverhan, Esenler Mağaza ve Ulus Giyim Mağazası sistemde gösterilmez. Karar kaynağı: Claude; onay: Claude sohbeti 14.12.2026; kayda geçiren: Claude | Onaylandı | [Personel ve İK — Tasarım Dokümanı](<https://linear.app/taylankasimbasoglu/document/personel-ve-ik-tasarim-dokumani-0e7642624631>) · A-75 |
| A-76 | 14.12.2026 | **MOD** — Personel kartında resmî pasaport ölçüsünde (50×60 mm) değiştirilebilir fotoğraf; organizasyon şemasında avatar olarak görünür; yalnız İK yükler; fotoğraf yoksa baş harfli avatar; demo personele Claude'un hazırladığı avatarlar fotoğraf olarak eklenir. Karar kaynağı: Claude; onay: Claude sohbeti 14.12.2026; kayda geçiren: Claude | Onaylandı (A-36 güncellendi) | [Personel ve İK — Tasarım Dokümanı](<https://linear.app/taylankasimbasoglu/document/personel-ve-ik-tasarim-dokumani-0e7642624631>) · A-76 |
| A-77 | 14.12.2026 | **MOD** (ALT etiketi) — Japon isimli personel kartları canlıda normal kayıt (A-36 alanları uydurma): doğum = işe giriş − 20 yıl; kıdem 6 ay / 1 yıl / 5+ yıl / 10–15 yıl; dahili plaka + sıra (GM 34001…); kurumsal hat 0642 00100201… önce koordinatörler; TC geçersiz test no; işaretsiz, gerçek personel gelince İK düzeltir veya pasifleştirir. Karar kaynağı: Claude; onay: Claude sohbeti 14.12.2026; kayda geçiren: Claude | Onaylandı | [Personel ve İK — Tasarım Dokümanı](<https://linear.app/taylankasimbasoglu/document/personel-ve-ik-tasarim-dokumani-0e7642624631>) · A-77 |
| A-78 | 14.12.2026 | **MOD** — Fonksiyonel bağlılık: tüm Lojistik ve Dağıtım personeli GM Lojistik ve Dağıtım Müdürlüğüne, diğer fonksiyonlar da GM'deki ilgili müdürlüğe fonksiyonel bağlı; organizasyon şemasında fonksiyon seçilince kurum geneli personel görünür; unvan–müdürlük eşlemesi onaylı. Karar kaynağı: Claude; onay: Claude sohbeti 14.12.2026; kayda geçiren: Claude | Onaylandı | [Personel ve İK — Tasarım Dokümanı](<https://linear.app/taylankasimbasoglu/document/personel-ve-ik-tasarim-dokumani-0e7642624631>) · A-78 |
| A-79 | 14.12.2026 | **MOD** — Kurumsal Bağışçı İletişim Müdürlüğü şemaya eklenir; ad Akdeniz Temsilciliği; Gönüllü kaydı şemadan çıkar; ad Proje ve Etkinlikler Müdürlüğü; Yetim ayrı birim, Bağışçı İlişkileri'ne bağlı; Kocaeli uzmanı Kocaeli'de; Ankara Şube ekipleri alt birim; Şube Müdürü Şube Başkanı'na (= Şube YK Başkanı) bağlı; iki ayrı muhasebe unvanı. Karar kaynağı: Claude; onay: Claude sohbeti 14.12.2026; kayda geçiren: Claude | Onaylandı | [Personel ve İK — Tasarım Dokümanı](<https://linear.app/taylankasimbasoglu/document/personel-ve-ik-tasarim-dokumani-0e7642624631>) · A-79 |
| A-80 | 14.12.2026 | **MOD** — Şube Başkanları, Rehberlik ve Denetim Koordinatörü ve Genel Müdür Genel Başkan'a bağlı; diğer herkes Genel Müdür'e; denetim personeli İç Denetçi. Karar kaynağı: Claude; onay: Claude sohbeti 14.12.2026; kayda geçiren: Claude | Onaylandı — Genel Başkan = YK Başkanı; Şube Başkanı = Şube YK Başkanı → Şube Müdürü; 1 İç Denetçi | [Personel ve İK — Tasarım Dokümanı](<https://linear.app/taylankasimbasoglu/document/personel-ve-ik-tasarim-dokumani-0e7642624631>) · A-80 |
| KAR-005 | 14.12.2026 | **DS** — Organizasyon şemasında her koordinatörlük (direktörlük) farklı renkte; bağlı kartlar aynı renkte; renk açıklaması var. Karar kaynağı: Claude; onay: Claude sohbeti 14.12.2026; kayda geçiren: Claude | Onaylandı | [IDEXA Design System](<https://linear.app/taylankasimbasoglu/document/idexa-design-system-68235b57f426>) · KAR-005 |
| KAR-006 | 14.12.2026 | **KOR** (etiket: DS, ALT) — IDEXA Design System tamamlanmadan sunucuya yazılım aktarılmaz; DS bitene kadar sunucuda her şey durur (sürüm, migration, işçiler, güvenlik, yedek); Personel ve Organizasyon ve diğer tüm modüller IDEXA Design System üzerinden yapılır. Karar kaynağı: Claude; onay: Claude sohbeti 14.12.2026 21:10; kayda geçiren: Claude | Onaylandı | [Merkezi Koordinasyon](<https://linear.app/taylankasimbasoglu/document/merkezi-koordinasyon-023035fd95e5>) · KAR-006 · [EXA-57](<https://linear.app/taylankasimbasoglu/issue/EXA-57>) · [EXA-23](<https://linear.app/taylankasimbasoglu/issue/EXA-23>) |
| A-81 | 15.12.2026 | **ALT** (etiket: KOR, DS) — Aday kabulü canlıda yapılmaz; aynı sunucuda `/opt/aidexa/izole-kabul` altında, dışarıya kapalı `izole-net` ağında, ayrı Keycloak instance + sentetik realm ile; host'a port yok, canlı servis/Nginx/kaynak değişmez; sentetik roller Personel / İSG / Admin / Yetkisiz; Admin MFA kabulü ertelendi. Karar kaynağı: Claude; onay: Claude sohbeti 15.12.2026; kayda geçiren: Claude | Onaylandı | [Altyapı ve Sunucu Kararları — CURRENT](<https://linear.app/taylankasimbasoglu/document/aidexa-core-altyapi-ve-sunucu-kararlari-current-a7d4fa7dfea2>) · A-81 · [EXA-58](<https://linear.app/taylankasimbasoglu/issue/EXA-58>) |
| A-82 | 15.12.2026 | **ALT** (etiket: KOR) — Sunucudaki Claude izole kabul ölçümleri için root olarak, `/opt/aidexa/izole-kabul` içinde, varsayılan izin modunda (her komut kullanıcı onayıyla) çalışır; `aidexa` docker grubuna eklenmez; canlı/kaynak/Nginx dokunulmaz; Linear kaydını sohbetteki Claude yazar. Çelişki notu: CLAUDE.md "geniş yetki verme yok" — sınırlı istisna. Karar kaynağı: Claude; onay: Claude sohbeti 15.12.2026; kayda geçiren: Claude | Onaylandı | [Altyapı ve Sunucu Kararları — CURRENT](<https://linear.app/taylankasimbasoglu/document/aidexa-core-altyapi-ve-sunucu-kararlari-current-a7d4fa7dfea2>) · A-82 · [EXA-69](<https://linear.app/taylankasimbasoglu/issue/EXA-69>) |
| KAR-007 | 15.12.2026 | **DS** (etiket: KOR) — V10 kontrast düzeltmesi: normal metin AA 4,5 zorunlu, kurumsal hedef 7:1; odak/metin dışı ≥3; PROTECTED-UI/A-14 istisnası tüm PROTECTED-UI renklerine uygulanır (kullanıcı kararı 18.12.2026, KAR-007 K1 güncellendi); ikincil metin/menü başlığı/alt bilgi/arama #44546A, kısayol etiketi #34475D, odak #3C6DA8; UI Kit/eğitim/şehir/giriş değişmez. Karar kaynağı: Claude (öneri ChatGPT); onay: Claude sohbeti 15.12.2026; kayda geçiren: Claude | Onaylandı | [IDEXA Design System](<https://linear.app/taylankasimbasoglu/document/idexa-design-system-68235b57f426>) · KAR-007 · [EXA-71](<https://linear.app/taylankasimbasoglu/issue/EXA-71>) · [EXA-72](<https://linear.app/taylankasimbasoglu/issue/EXA-72>) |

KAR-002 için rol kapsamı, ayrıntılı yayın/önizleme ve veri modeli teknik tasarım ve kabul aşamasında kesinleşir. Mevcut temaların değiştirilmesi veya canlıya yayın yetkisi verilmemiştir. Teknik öneriler kullanıcı kararıyla aynı şey değildir.

## Mevcut karar kaynakları — geçmişi koruma

* [AIDEXA Core — Altyapı ve Sunucu Kararları — CURRENT](<https://linear.app/taylankasimbasoglu/document/aidexa-core-altyapi-ve-sunucu-kararlari-current-a7d4fa7dfea2>): mevcut A- numaraları.
* [Personel ve İK — Tasarım Dokümanı](<https://linear.app/taylankasimbasoglu/document/personel-ve-ik-tasarim-dokumani-0e7642624631>) ve [İSG Modülü — Tasarım Dokümanı](<https://linear.app/taylankasimbasoglu/document/isg-modulu-tasarim-dokumani-ecc2d875897d>): mevcut modül karar günlükleri.
* [Karar ve Entegrasyon Kontrol Listesi — CURRENT](<https://linear.app/taylankasimbasoglu/document/karar-ve-entegrasyon-kontrol-listesi-current-b9c6dc373373>): mevcut A/T/K karar eşleştirmeleri, Belge Koçan Yönetimi projesinde bulunur; korunur ve yeni üst indeksle ilişkilendirilir. Satırlar yeniden üretilmez.
* [Belge Koçan Yönetimi — Tasarım Dokümanı](<https://linear.app/taylankasimbasoglu/document/belge-kocan-yonetimi-tasarim-dokumani-6d2ee063eab3>), [Teknik Kararlar — CURRENT](<https://linear.app/taylankasimbasoglu/document/teknik-kararlar-current-058012e677c4>), [Arşiv Yönetimi — Tasarım Dokümanı](<https://linear.app/taylankasimbasoglu/document/arsiv-yonetimi-tasarim-dokumani-5076dd52e0da>).
* [Merkezi Koordinasyon](<https://linear.app/taylankasimbasoglu/document/merkezi-koordinasyon-023035fd95e5>)
* [Proje Çalışmaları İş Listesi ve Görev Takibi](<https://linear.app/taylankasimbasoglu/document/proje-calismalari-is-listesi-ve-gorev-takibi-12a6ed1bc5c0>)

İlk kayıt sınırı: mevcut belgelerin varlığı ve başlıkları/özetleri doğrulandı; tarihsel kararların tam metinleri tek tek okunup uzlaştırılmadı. Geçmiş kararların ayrıntılı indekslenmesi ayrı görevde yapılacaktır. Bu belge yeni bir uygulama modülü değildir, proje yönetim standardıdır. GitHub ve canlı sistem değişikliği içermez.

## Revizyon günlüğü

13.12.2026 — V1.0, KAR-001 ana karar ve KAR-002 işlevsel gereksinim kaydedildi. Mevcut karar numaraları ve modül belgeleri korundu.

## Uygulama görevi

[GOV-01 — EXA-65](<https://linear.app/taylankasimbasoglu/issue/EXA-65>) geçmiş karar envanteri ve ortak kayıt standardının uygulama/uzlaştırma takibidir. KAR-001 onaylandı; geçmiş kararların tek tek doğrulanması henüz tamamlanmadı.

## KAR-001 — Karar sınıflandırma ve kayıt yeri belirleme standardı

**Onay:** 13.12.2026, kullanıcı tarafından kabul edildi. Bu bölüm KAR-001'in yürürlükteki kapsamıdır; ayrı karar veya yeni yazılım modülü değildir. ChatGPT, Claude Code ve gerektiğinde Codex bütün AIDEXA çalışmalarında uygular.

### Sınıflandırma matrisi

| Sınıf | Tanım | Yetkili ayrıntılı kayıt yeri |
| -- | -- | -- |
| GEN — Genel sistem | Sistem genelinde ortak işlev, güvenlik, kimlik, ortak servis ve mimari kuralları | İlgili ortak sistem/mimari karar belgesi; mevcut yetkili kaynak varsa kullanılır |
| DS — Ortak tasarım | Ortak tema, renk, menü, sidebar/flyout, buton, efekt, SVG, erişilebilirlik ve UI bileşenleri | IDEXA Design System |
| MOD — Modüle özel | Bir modülün kendi işlevi, iş kuralı, ekran işlevi ve veri sahipliği | İlgili modülün tek güncel tasarım dokümanı |
| INT — Modüller arası entegrasyon | İki veya daha fazla modülün veri paylaşımı, veri sözleşmesi, olay/API, senkronizasyon ve sorumluluk sınırı | İlgili ortak veri ve entegrasyon karar belgesi |
| ALT — Altyapı ve sunucu | Sunucu, veritabanı altyapısı, Docker, yedekleme, dağıtım, işletim | Altyapı ve Sunucu Kararları — CURRENT |
| KOR — Koordinasyon | Proje yönetimi, görev paylaşımı, geliştirme, PR, kayıt ve kabul yöntemi | Merkezi Koordinasyon; karar kayıt politikasının asıl kaynağı Merkezi Karar Yönetimi — CURRENT |

Sınıf kodları A-, T-, K- ve KAR- karar kimliklerinin yerine geçmez. İlgili kararın kapsam etiketidir. Her kararın bir ana sınıfı, bir asıl ayrıntılı kaynağı, gerekiyorsa diğer sınıf/etkilenen modül etiketleri bulunur.

### Zorunlu karar algoritması

1. Kullanıcı onayını ve kararın tam kapsamını tespit et. Henüz onaylanmamış öneriyi CURRENT kararı olarak kaydetme.
2. Mevcut merkezi indeks, ilgili modül ve ortak konu belgeleri, ilgili Linear görevleri içinde aynı konuyu araştır. Yeni karar mı, değişiklik mi, ilave mi, iptal mi belirle.
3. Kararı konuşmanın geçtiği modüle göre değil, etkilediği işlev, veri sahibi, servis ve uygulama kapsamına göre sınıflandır.
4. Karar çalışma/koordinasyon kuralıysa KOR; sunucu/işletim kuralıysa ALT; ortak UI kuralıysa DS; modüller arasında veri/işlev sözleşmesiyse INT; yalnız tek modülün iş kuralıysa MOD; sistem geneli ortak işlev/mimariyse GEN. Kapsam belirsizse ve mevcut kanıtla çözülemiyorsa kullanıcıdan karar iste. Genel sınıfı belirsiz kararlar için varsayılan çöplük olarak kullanma.
5. Birden çok alanı ilgilendiren tek kararın ana sınıfını ve asıl kaynağını belirle; diğer etkilenen belgelere aynı karar kimliği ve bağlantı ekle. Bir kullanıcı talebi bağımsız birden çok hüküm içeriyorsa hükümleri ayrı sınıflandır ve birbirine bağla. Aynı hükmü iki bağımsız yetkili kaynakta yazma.
6. Asıl belge zaten varsa onu güncelle. GEN/INT veya modül için yetkili belge henüz yoksa mevcut kaynakları kontrol ettikten sonra gerekli tek konu/modül belgesini oluştur ve merkezi indekse bağla; sırf bir karar alındı diye mükerrer belge açma.
7. Onaylı kararın ayrıntısını asıl belgeye yaz, bu merkezi indekste karar kimliği, sınıf, tarih, kapsam, kısa özet, asıl belge bağlantısı ve gerekiyorsa Linear issue bağlantısı kaydet. Sınıflandırma bir kayıt ve yönlendirme işlemidir, yetki veya canlı yayın onayı değildir.
8. Mevcut karar değiştiğinde eski hükmü, geçersiz indeks satırını ve çelişen aktif referansları kaldır; yalnız güncel karar kalsın. İlave hüküm varsa mevcut metne bütünleştir; iptal edilen kararı aktif belgeden çıkar. Bağımsız yürürlükteki hükümler korunur. Eski karar/yenilendi notu yeniden eklenmez, iptal edilmiş kimlik başka bir karar için kullanılmaz. Karar belgesi güncellemesi kaynak kod, güvenlik/audit kayıtları, test kanıtı veya üretim verisini silme yetkisi değildir.
9. Geliştirme gerekiyorsa var olan Linear görevini güncelle veya yeni görev aç; merkezi iş listesine bağlantısını ekle. Uygulama durumu issue'da, gerçek kaynak GitHub'da tutulur. Güncel karar, modül ve issue kayıtlarının birbiriyle uyumunu doğrula.

### Örnek yönlendirmeler

| Karar konusu | Sınıf | Asıl kaynak |
| -- | -- | -- |
| Admin tema/renk yönetimi | DS | IDEXA Design System |
| Sidebar açılırken çalışma alanı sabit kalır | DS | IDEXA Design System |
| Personel tehlike sınıfı atama | MOD | Personel ve İK |
| Sürücü sağlık uygunluğu iş kuralı | MOD | İSG |
| Uygunluk bilgisinin Filo'ya aktarım sözleşmesi | INT | Ortak entegrasyon belgesi |
| Araç bakım sürelerinin izlenmesi | MOD | Araç ve Filo |
| Bütün modüllerin ortak bildirim motoru kullanması | GEN | Ortak sistem/mimari kararları |
| Yedekleme sıklığı | ALT | Altyapı ve Sunucu Kararları |
| PR birleştirme yetkisi | KOR | Merkezi Koordinasyon |
| Aktif belgelerde yalnız güncel karar bulunması | KOR | Merkezi Karar Yönetimi |

Örnekler sınıflandırmayı gösterir, henüz onaylanmamış örnek iş kurallarını onaylamaz.

### Karar kayıt fişi

Karar kimliği ve başlığı; ana sınıf; onay tarihi/kaynağı; kapsam ve etkilenen modüller; asıl belge/bölüm ve bağlantı; kısa onaylı hüküm; ilgili issue; önerilen çalışma kanalı; güncel uygulama durumu için issue bağlantısı. Durumu ikinci bağımsız kaynakta tutma.

### Kayıt sonrası kontrol

- [ ] Kullanıcı onayı doğrulandı.
- [ ] Aynı konuda mevcut karar/görev araştırıldı.
- [ ] Ana sınıf ve kapsam belirlendi.
- [ ] Etkilenen diğer modüller ve veri sahipleri tespit edildi.
- [ ] Tek yetkili ayrıntılı kaynak belirlendi.
- [ ] Eski/çelişen hükümler aktif belgelerden kaldırıldı.
- [ ] Merkezi Karar Yönetimi güncellendi.
- [ ] Gerekiyorsa ilgili issue ve merkezi iş indeksi güncellendi; bağlantılar doğrulandı.

Temel kural: Bir karar, bir yetkili ayrıntılı kaynak, bir merkezi karar referansı ve gerekiyorsa bir geliştirme görevi.

### KAR-001 — Kararın alındığı çalışma kanalı (zorunlu alan)

Kullanıcı onayı: 13.12.2026, ChatGPT görüşmesi. Her onaylanan kararda kararın hangi çalışma kanalında alındığı açıkça görünür. Asıl karar belgesi ve merkezi karar indeksinde **Karar kaynağı** alanı tutulur: ChatGPT, Claude/Claude Code, Codex, Ortak çalışma veya Doğrudan kullanıcı/diğer doğrulanmış kanal. Birden fazla kanal varsa ilk öneri kanalı ve nihai kullanıcı onayının verildiği kanal ayrı belirtilir. Kararı öneren, kullanıcı onayını alan kanal, kararı kayda geçiren ve geliştirme sorumlusu aynı şey değildir. Kullanıcı nihai karar sahibidir. Onay tarihi ve mümkünse erişilebilir sohbet/oturum, Linear yorum veya belge bağlantısı ya da kısa onay referansı bulunur; gizli sohbet bağlantısı, kişisel veri veya erişim anahtarı paylaşılmaz. Kaynak kanıtlanamıyorsa "Kaynağı doğrulanacak" yazılır, tahminle ChatGPT/Claude ataması yapılmaz. Karar değiştiğinde güncel kararın kaynağı ve onay tarihi güncellenir; geçersiz karar metni aktif belgede bırakılmaz.

Karar kayıt fişine zorunlu alanlar: Kararın alındığı kanal; kullanıcı onayının verildiği kanal/tarih; kaynak referansı; kayda geçiren kanal. Sekiz maddelik kontrolün birinci maddesi kullanıcı onayı ile birlikte karar kaynağının doğrulanmasını da kapsar. Geçmişteki halen geçerli kararlar GOV-01 kapsamında bu alanlarla tamamlanır.

Mevcut örnek kayıtların kaynak eşlemesi (aynı kararların ikinci bağımsız kaydı değildir): KAR-001 — ChatGPT, kullanıcı onayı 13.12.2026, kayda geçiren ChatGPT; KAR-002 — ChatGPT, kullanıcı talebi 13.12.2026, kayda geçiren ChatGPT. Kaynak: bu tarihteki AIDEXA proje koordinasyonu ve tasarım yönetimi görüşmesi. <issue id="a81a44ac-82e3-4424-8c15-49aea0f9d2dc" label="EXA-65" href="https://linear.app/taylankasimbasoglu/issue/EXA-65/gov-01-merkezi-karar-yonetimi-gecmis-karar-envanteri-ve-ortak-calisma" /> ve <issue id="4c64db13-6c6d-4cf6-a4d3-bf11fc22d3d4" label="EXA-64" href="https://linear.app/taylankasimbasoglu/issue/EXA-64/ds-07-yonetici-kontrollu-merkezi-tema-ve-renk-yonetimi" /> ilgili iş bağlantılarıdır; doğrulanmış sohbet URL'si mevcut değil.

13.12.2026 — Güncel KAR-001 (KOR): Kullanıcı ChatGPT görüşmesinde sıralı tamamlama kapısını onayladı. Bir iş, tüm kapsam ve kabul tamamlanmadan bağımlı sonraki işe başlanmaz. Asıl kaynak [Merkezi Koordinasyon](<https://linear.app/taylankasimbasoglu/document/merkezi-koordinasyon-023035fd95e5>); kayda geçiren ChatGPT; <issue id="a81a44ac-82e3-4424-8c15-49aea0f9d2dc" label="EXA-65" href="https://linear.app/taylankasimbasoglu/issue/EXA-65/gov-01-merkezi-karar-yonetimi-gecmis-karar-envanteri-ve-ortak-calisma" />. KAR-002 (DS) güncel kapsam: 35 renk alanı nihai değildir; uygun renklerin güvenli düzenleme kapsamı tamamlanır. Asıl kaynak [IDEXA Design System](<https://linear.app/taylankasimbasoglu/document/idexa-design-system-68235b57f426>); kullanıcı onayı ChatGPT, 13.12.2026; <issue id="b7cfb304-4ec2-4011-8c71-1ee1342b54c9" label="EXA-59" href="https://linear.app/taylankasimbasoglu/issue/EXA-59/ds-02-merkezi-tasarim-tokenlari-ve-tema-standardi" /> ve <issue id="4c64db13-6c6d-4cf6-a4d3-bf11fc22d3d4" label="EXA-64" href="https://linear.app/taylankasimbasoglu/issue/EXA-64/ds-07-yonetici-kontrollu-merkezi-tema-ve-renk-yonetimi" />. Ayrı mükerrer karar kimliği açılmadı.

KAR-001 kapsamı: 13.12.2026 ChatGPT görüşmesinde kullanıcı, önceki aşamalarda geliştirilmemiş işlemlerin de tamamlanmasını zorunlu kıldı. Asıl kural Merkezi Koordinasyon; mevcut iş listesi ve <issue id="a81a44ac-82e3-4424-8c15-49aea0f9d2dc" label="EXA-65" href="https://linear.app/taylankasimbasoglu/issue/EXA-65/gov-01-merkezi-karar-yonetimi-gecmis-karar-envanteri-ve-ortak-calisma" /> referans. Kayda geçiren ChatGPT.

## 15.12.2026 — Onaylı ortak çalışma kararı (GEN)

Kullanıcı talimatı: otomasyonsuz, görev sahipliğine bağlı, birikimli ve kabul odaklı çalışma. Yetkisiz görev üstlenilmez; kabul edilmiş işler gerekçesiz tekrar açılmaz. Ayrıntılı tek yetkili kaynak: [Merkezi Koordinasyon](<https://linear.app/taylankasimbasoglu/document/merkezi-koordinasyon-023035fd95e5>), 15.12.2026 bağlayıcı manuel çalışma bölümü. Uygulama ve teknik yaptırım takibi <issue id="a81a44ac-82e3-4424-8c15-49aea0f9d2dc" label="EXA-65" href="https://linear.app/taylankasimbasoglu/issue/EXA-65/gov-01-merkezi-karar-yonetimi-gecmis-karar-envanteri-ve-ortak-calisma" />; merge/yayın onayı ayrı. Karar kodu mevcut indeksle mutabakat sırasında atanır; mevcut kod tekrar kullanılmaz.

## 15.12.2026 — Onaylı bütünsel iş takibi ve sıra disiplini (GEN)

Kullanıcı kararı: geçmişten bugüne tüm işlerin durumları merkezi iş listesinde görünür olacak; ChatGPT ve Claude yalnız onaylı sıra ve görev sahipliğiyle ilerleyecek. Aktif iş bitmeden yeni işe başlanmayacak; sıra değişikliği açık kullanıcı onayı gerektirir. Ayrıntılı kaynak: [https://linear.app/taylankasimbasoglu/document/merkezi-koordinasyon-023035fd95e5](<https://linear.app/taylankasimbasoglu/document/merkezi-koordinasyon-023035fd95e5>) . Takip <issue id="a81a44ac-82e3-4424-8c15-49aea0f9d2dc" label="EXA-65" href="https://linear.app/taylankasimbasoglu/issue/EXA-65/gov-01-merkezi-karar-yonetimi-gecmis-karar-envanteri-ve-ortak-calisma" />; resmî karar kodu mutabakatı açık.

### Kullanıcı çalışma kararı — 15.12.2026

'Ekle' talimatı ilgili Linear belgelerine kalıcı kayıt anlamına gelir; sohbetle sınırlı kalmaz. ChatGPT bellek başlangıç protokolü Linear'a başvurmayı hatırlatır; Linear güncel karar ve iş otoritesidir. Ayrıntılı hüküm Merkezi Koordinasyon belgesinde; uygulama takibi <issue id="a81a44ac-82e3-4424-8c15-49aea0f9d2dc" label="EXA-65" href="https://linear.app/taylankasimbasoglu/issue/EXA-65/gov-01-merkezi-karar-yonetimi-gecmis-karar-envanteri-ve-ortak-calisma" /> / REC-05. Resmi karar kodu mevcut indeksle mutabakat sırasında belirlenir.