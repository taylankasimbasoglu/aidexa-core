# DS-01 / EXA-58 — Açık katalog alt bölümleri ve kapanış kanıtı

Kaynak kanalı ChatGPT. 13.12.2026. Bu analiz yeni modül yerleşimi, veri sahipliği veya menü taşıma kararı değildir. KAR-001 uyarınca DS-01 kabul edilmeden DS-02 ve diğer bağımlı işler ilerletilmez.

## Kaynak bütünlüğü
- Güncel main ac056cd569c75b6c9f71daf2528b782a12e349bb, Git ağacı 563 kayıt, truncated=false.
- Önceki envanterdeki 15 HTML ve 73 SVG blobu (88/88) aynı. Kaydedilmiş CSS, test ve korunan referans yollarında eksik yol yok. Bu, gerçek görsel kullanım veya yayın kanıtı değildir.
- portal/catalog.json blob 238ba4f9a1ca3ab57bb9f071ae9d6c3d9a783c34, 29 uygulama ve 87 alt bölüm; önceki eşleştirmede 6 kısmi ve 7 açık kayıt.
- Library AIDEXA_Guncel_Modul_Envanteri_CURRENT.md 04.10.2026 tam metni: A–E ve Sistem Yönetimi, 14 kullanıcı sistemi, 6 teknik servis. Sonraki Linear kararlarına göre mutabakat gerekir.
- Linear EXA-41,49,52,54,50,37 görev açıklamaları okundu; bunlar işlev kapsamı kanıtıdır, nihai modül yerleşimi değildir. İSG tasarım belgesi A-48 görünür bölümünde ayrı İSG tasarım ve İK personel verisi ilişkisini destekler. Dört ortak belge ile İSG/İK tam metin erişimi ID ve slug ile denenmiş, boş sonuç dönmüştür; liste önizlemeleri tam metin yerine kullanılmaz.

## 39 alt bölümün sahiplik incelemesi

| Eski kod | Alt bölüm | Aday / açık sahiplik | Dayanak veya eksik |
|---|---|---|---|
| MOD-01.01 | Hibe çağrıları | Belirlenmedi | Hibe çağrısı işlevi A–E envanterinde yok. |
| MOD-01.01 | Fon fırsatları | Belirlenmedi | Fon fırsatı bağımsız araştırma işlevi. |
| MOD-01.01 | İş birliği | Belirlenmedi | Kurumsal iş birliği araştırması için yerleşim onayı gerekli. |
| MOD-01.02 | Eğitim fırsatları | Belirlenmedi; A01 tüketici adayı | Dış fırsat taraması kurum içi eğitimle özdeş değildir. |
| MOD-01.02 | Tatbikatlar | Belirlenmedi | Dış tatbikat arama işlevi açıkça listelenmemiş. |
| MOD-01.02 | Kapasite geliştirme | A01 ilişki adayı; sahiplik belirsiz | Kapasite geliştirme programı dış araştırmadan ayrıştırılmalı. |
| MOD-02.01 | Öneriler | Belirlenmedi | Öneri yönetimi üst envanterde yok. |
| MOD-02.01 | Projeler | Belirlenmedi | Proje yaşam döngüsü üst envanterde yok. |
| MOD-02.01 | Şablonlar | Belirlenmedi; D03 teknik tüketim adayı | İş şablonları belge servisinden ayrı. EXA-37 teknik kabiliyet; iş sahipliği kanıtı değil. |
| MOD-04.01 | Beden ölçüleri | A02 | İhtiyaç ve Talep Yönetimi; fert ölçüsü sahipliği ayrıca doğrulanmalı. |
| MOD-04.01 | Talep formları | A02; B02/C03 ilişkisi aday | Talep iş kaydı A02; form motoru C03, randevu B02 ayrı. Form/teslimat sözleşmesi açık. |
| MOD-04.01 | Teslimat noktaları | A03; B02 ilişkisi aday | Sevkiyat/Teslimat, mağaza ve randevu noktasının veri sahibi doğrulanmalı. |
| MOD-04.02 | Hedefler | A03 | Giyim Mağazası Yönetimi; hedef sahibi aday. |
| MOD-04.02 | Gerçekleşme | A03; C04 tüketimi | Teslim gerçekleşmesi lojistik kaynak verisine dayanır. |
| MOD-04.02 | Performans | C04; A03 kaynak | EXA-50 ortak KPI sözleşmesi; hedef/gerçekleşme hesabı onayı açık. |
| MOD-05.01 | Risk değerlendirme | A06; A01 personel ilişkisi | Operasyon riski A06 aday; A-48 ayrı İSG tasarım ve İK personel verisi, EXA-49 sahiplik ayrımı. |
| MOD-05.01 | İSG kayıtları | A01/A06 | İSG kaydının türüne göre veri sahibi; EXA-54 sağlık ve Filo sınırları; A-48. |
| MOD-05.01 | Kontroller | A06 | Ekipman ve periyodik kontrol; sağlık uygunluğu ile karıştırılmaz. |
| MOD-05.02 | Veri envanteri | Belirlenmedi; EXA-41 | Veri envanteri ve saklama kapsamı doğrulandı, kullanıcıya dönük modül yerleşimi yok. |
| MOD-05.02 | Uyum | Belirlenmedi; EXA-41/52 | Kurum geneli uyum ve personel uyum kapsamı ayrı; A01 sadece personel alt kapsamı. |
| MOD-05.02 | Başvurular | Belirlenmedi; EXA-41 | İlgili kişi başvurusu görevde açık, UI sahipliği belirtilmemiş. |
| MOD-05.03 | Süreçler | Belirlenmedi; D01 teknik ilişki adayı | Kurumsal süreç yönetimi, otomasyon motoruyla özdeş değil. |
| MOD-05.03 | Dokümanlar | Belirlenmedi; D03 teknik ilişki adayı | Kalite dokümanlarının kullanıcı işlevi; EXA-37 teknik dosya yeteneği. |
| MOD-05.03 | Denetimler | Belirlenmedi; EXA-49 | Denetim/bulgu/DÖF kapsamı mevcut görevde var, kalite sistemi yerleşimi yok. |
| MOD-05.04 | Geri bildirim | Belirlenmedi | Kurum geneli kayıt, personel geri bildirim ekranıyla özdeş değil. |
| MOD-05.04 | Memnuniyet | Belirlenmedi; C03 ilişkisi | Anket motoru C03, memnuniyet işlevi ayrı sahiplik gerektirir. |
| MOD-05.04 | İyileştirme | Belirlenmedi; EXA-49 ilişkisi aday | İyileştirme takibi DÖF ile ilişkilendirilebilir, iş sahibi henüz kesin değil. |
| MOD-06.04 | Dokümanlar | Belirlenmedi; D03 teknik ilişki | Kullanıcı doküman yönetimi D03 teknik servisinden ayrı. EXA-37. |
| MOD-06.04 | Sürüm | D03 teknik kabiliyet | Versiyonlama envanterde açık ve EXA-37 ile destekli; kullanıcı ekranı sahipliği açık. |
| MOD-06.04 | Onay | B01/D01 ilişki adayı | Belge onayı ile talimat tebliği aynı işlem değil; kapsam doğrulanmalı. |
| MOD-08.01 | Hazırlık | Belirlenmedi | Afet hazırlığı üst envanterde ayrı işlev değil. |
| MOD-08.01 | Koordinasyon | Belirlenmedi | Afet koordinasyonu yerleşimi kararı açık. |
| MOD-08.01 | Kaynak planı | Belirlenmedi; A03/A06 tüketim ilişkisi aday | Kaynak planı lojistik/idari veriden yararlanabilir, iş sahibi belirlenmedi. |
| MOD-09.01 | Eğitimler | A01 | Kurumsal Eğitim Yönetimi açık; daha geniş akademi işlevi doğrulanmalı. |
| MOD-09.01 | Yetkinlik | A01 aday | Yetkinlik akademisi geniş kapsamı A01 üst envanterde açıkça belirtilmemiş. |
| MOD-09.01 | Katılım | A01 | Kurumsal eğitim katılımı ilişkili; katılım kuralı ayrı. |
| MOD-10.03 | Faturalar | A04 aday | Mali İşler açık; fatura işlevi ayrıca tanımlanmamış. |
| MOD-10.03 | Ödeme planı | A04 aday | Ödeme planı mali işlevle ilişkili; yetkili karar eksik. |
| MOD-10.03 | Takip | A04 aday | Ödeme takibi iş sahibi aday; ödeme ve yetki sözleşmesi açık. |

## Kapanış engelleri
- 13 uygulamanın 39 alt bölümü ayrı incelendi; tüm eski kayıtlar korunur. Onaylı kesin yerleşim henüz doğrulanmadığından mevcut katalog kodu değişmez.
- Claude'a EXA-58 üzerinden mevcut çalışan sürüm, yetkili tasarım kararları, sentetik ekran ve bileşen davranış kanıtı istenir. Gerçek kişisel veri, gizli değer, canlı müdahale yok.
- Kaynak bütünlüğü kontrolü başarılı; tam metin mutabakatı, gerçek ekran ve PR kabulü açık. 2/6 kesin kabul maddesi korunur. Bu analizde yeni görev, yeni kullanıcı kararı, kod/menü/renk değişikliği yok.


## 14.12.2026 — Claude kapanış devri (Linear EXA-58)

[Karar mutabakatı ve çalışan sürüm kanıtı](https://linear.app/taylankasimbasoglu/issue/EXA-58/ds-01-tasarim-kaynak-ve-ekran-envanteri#comment-2084c33b-5b61-495c-8fb5-d19be08c2439): 13 uygulama / 39 alt bölüm incelemesi tamamlandı. MOD-05.01 ve MOD-09.01 için 6 alt bölümün kesin kararları raporlandı; 33 alt bölümün veri sahipliği/yerleşim kararı açık. A-39/A-10: İSG → İdari İşler kesin grup düzeltmesi, henüz uygulanmadı. Eğitim ve Yetkinlik Yönetimi: A-30/A-36/A-37/A-41. A-10 yetki/menü grubu bilgisi veri sahipliği kararı değildir. JSON'da her satır için Claude inceleme sonucu ve kaynak ayrı tutulur. Yeni karar veya katalog taşıma yapılmadı.

[Canlı dosya SHA256 kontrolü](https://linear.app/taylankasimbasoglu/issue/EXA-58/ds-01-tasarim-kaynak-ve-ekran-envanteri#comment-4d035a9a-e01f-44ab-b394-11a28b12e967): Claude raporuna göre 21/21 OK, 0 FAILED; canlı 1.4.0, ac056cd569c75b6c9f71daf2528b782a12e349bb. PR36 tabanının UI dosyaları aynı; bu kanıt PR36 aday değişikliklerinin canlıya uygulandığı anlamına gelmez. KAR-003: yönetim ve personel ekranlarında sabit üst/sol menü eksik; V10 ui-kit yüklemiyor. KAR-004: tam sayfa form/grup başlığı açık. Gerçek ekran kanıtı ve kullanıcı geri bildirimi Claude raporunda; görsel dosya eki yok. Bu oturumda asıl dört ortak Linear belgesinin tam metni erişilemedi; kaynak kararları Claude teslimi üzerinden kayda alındı.
