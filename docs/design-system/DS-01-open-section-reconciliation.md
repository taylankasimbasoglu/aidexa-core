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


## 14.12.2026 — Kurumsal karar paketi (öneri, onay bekliyor)

#157 kabul SHA 1e47e6c2; 457/457, 0 skip, 32/32 tarayıcı. portal ve ui katalog blobu eşit; 39/39 bölüm/sütun/yayın durumu kaynakla eşleşiyor. 29 uygulamanın workspace varsayılanı unpublished; gerçek çalışma durumu doğrulanmış değildir. A–E CURRENT 04.10.2026 referansı 14 kullanıcıya dönük üst sistem, D ve Sistem Yönetimi sayaç dışı. Eski katalog 10 grup/29 uygulama ile aynı ölçüm değildir. Merkezi Linear CURRENT tam metni erişilemiyor; görev açıklamaları kapsam kanıtı, nihai yerleşim kararı değil.

Aşağıdaki 39 satırın tamamı için ayrıntılı karar paketi JSON'da; iş sahibi, tekil kayıt kaynağı, teknik servis ilişkisi, mükerrer veri/mahremiyet sınırı ve yetki önerisi ayrı. 6 yerleşim Claude tarafından karar referanslı bildirilmiş; ayrıntılı veri/yetki önerileri yine onay gerektirir. Diğer 33 yerleşim onay bekler. Katalog rol kapısı gerçek kaynakta `portal-access` + `access-{slug}`; yeni kayıt yetkileri öneridir.

| Kimlik | Kod / bölüm | İş sahibi önerisi | Tekil kayıt | Servis ilişkisi | Karar |
|---|---|---|---|---|---|---|
| KM-01 | MOD-01.01 Hibe çağrıları | Küresel araştırma | Çağrı ve kaynak kuruluş kaydı | C02/D02/D04 | Onay bekliyor |
| KM-02 | MOD-01.01 Fon fırsatları | Küresel araştırma | Fon/program ve kaynak referansı | C02/C04/D04 | Onay bekliyor |
| KM-03 | MOD-01.01 İş birliği | Küresel araştırma | Kuruluş ve iş birliği fırsatı | C02/D02/D04 | Onay bekliyor |
| KM-04 | MOD-01.02 Eğitim fırsatları | Dış eğitim araştırması | Dış eğitim çağrısı ve kaynak referansı | C02/D02; A01 tüketici | Onay bekliyor |
| KM-05 | MOD-01.02 Tatbikatlar | Dış eğitim araştırması | Dış tatbikat ilanı | C02/D02; afet tüketici | Onay bekliyor |
| KM-06 | MOD-01.02 Kapasite geliştirme | Dış eğitim araştırması | Dış kapasite geliştirme fırsatı | A01/C02/C04 | Onay bekliyor |
| KM-07 | MOD-02.01 Öneriler | Proje ve öneri yönetimi | Öneri ve revizyon kaydı | D01/D02/D03/D04 | Onay bekliyor |
| KM-08 | MOD-02.01 Projeler | Proje ve öneri yönetimi | Proje ve aşama kaydı | D01/D02/D03/D04/C04 | Onay bekliyor |
| KM-09 | MOD-02.01 Şablonlar | Proje ve öneri yönetimi | İş şablonu ve sürüm referansı | D03/EXA-37 | Onay bekliyor |
| KM-10 | MOD-04.01 Beden ölçüleri | A02 ihtiyaç ve talep | Fert ölçüsü; A02 hane/fert referansı | C03/E01/D05 | Onay bekliyor |
| KM-11 | MOD-04.01 Talep formları | A02 ihtiyaç ve talep | Talep ve form yanıtı referansı | C03/B02/E01/D02 | Onay bekliyor |
| KM-12 | MOD-04.01 Teslimat noktaları | A03 sevkiyat ve teslimat | Teslimat noktası kimliği ve kapasite | B02/C01/C04 | Onay bekliyor |
| KM-13 | MOD-04.02 Hedefler | A03 giyim mağazası | Mağaza/dönem hedefi | C04/D04 | Onay bekliyor |
| KM-14 | MOD-04.02 Gerçekleşme | A03 giyim mağazası | Teslim gerçekleşmesi / teslimat referansı | A02/C04 | Onay bekliyor |
| KM-15 | MOD-04.02 Performans | A03 iş sahibi; C04 rapor sunumu | A03 hedef ve teslim kaynağı; KPI tanımı C04 | C04/EXA-50 | Onay bekliyor |
| KM-16 | MOD-05.01 Risk değerlendirme | A06 İSG | Risk değerlendirme ve kontrol kaydı | A01/EXA-49/D04 | Yerleşim raporlu; ayrıntı açık |
| KM-17 | MOD-05.01 İSG kayıtları | A06 İSG | İSG operasyon kaydı; klinik kayıt hekim; A01 uygunluk referansı | A01/EXA-22/EXA-54/D05 | Yerleşim raporlu; ayrıntı açık |
| KM-18 | MOD-05.01 Kontroller | A06 İSG | Periyodik kontrol ve ekipman referansı | A06/EXA-49/D02 | Yerleşim raporlu; ayrıntı açık |
| KM-19 | MOD-05.02 Veri envanteri | Kurum geneli KVKK; yerleşim açık | İşleme envanteri ve amaç/hukuki dayanak | EXA-41/EXA-52/D05/D04 | Onay bekliyor |
| KM-20 | MOD-05.02 Uyum | Kurum geneli KVKK; yerleşim açık | Uyum yükümlülüğü ve kanıt referansı | EXA-41/EXA-52/D03/D04 | Onay bekliyor |
| KM-21 | MOD-05.02 Başvurular | Kurum geneli KVKK; yerleşim açık | İlgili kişi başvurusu ve süre kaydı | EXA-41/D01/D02/D05 | Onay bekliyor |
| KM-22 | MOD-05.03 Süreçler | Kurumsal kalite; yerleşim açık | Süreç tanımı ve sürümü | D01/EXA-43/D04 | Onay bekliyor |
| KM-23 | MOD-05.03 Dokümanlar | Kurumsal kalite; yerleşim açık | Kalite doküman iş metadatası | D03/EXA-37/B01 | Onay bekliyor |
| KM-24 | MOD-05.03 Denetimler | Kurumsal kalite; yerleşim açık | Denetim kapsamı; bulgu ve DÖF ortak referansı | EXA-49/D04 | Onay bekliyor |
| KM-25 | MOD-05.04 Geri bildirim | Kurumsal memnuniyet; yerleşim açık | Geri bildirim olayı ve başvuru referansı | C03/D01/D02 | Onay bekliyor |
| KM-26 | MOD-05.04 Memnuniyet | Kurumsal memnuniyet; yerleşim açık | Anket tanımı C03; memnuniyet ölçümü ve bağlamı iş sahibi | C03/C04/EXA-50 | Onay bekliyor |
| KM-27 | MOD-05.04 İyileştirme | Kurumsal memnuniyet; yerleşim açık | İyileştirme talebi ve DÖF referansı | EXA-49/D01/D04 | Onay bekliyor |
| KM-28 | MOD-06.04 Dokümanlar | Kurumsal dokümantasyon; A04 arşiv ilişkisi | Doküman iş metadatası ve D03 dosya kimliği | D03/EXA-37/A04 | Onay bekliyor |
| KM-29 | MOD-06.04 Sürüm | Kurumsal dokümantasyon; yerleşim açık | D03 dosya sürümü ve iş sürüm referansı | D03/EXA-37/D04 | Onay bekliyor |
| KM-30 | MOD-06.04 Onay | Kurumsal dokümantasyon; yerleşim açık | Doküman onayı ve süreç referansı | D01/EXA-43/B01 | Onay bekliyor |
| KM-31 | MOD-08.01 Hazırlık | Afet ve acil durum; yerleşim açık | Hazırlık planı ve tatbikat referansı | A06/A01/D03 | Onay bekliyor |
| KM-32 | MOD-08.01 Koordinasyon | Afet ve acil durum; yerleşim açık | Olay/koordinasyon kaydı | D01/D02/D04 | Onay bekliyor |
| KM-33 | MOD-08.01 Kaynak planı | Afet ve acil durum; yerleşim açık | Kaynak ihtiyacı ve tahsis referansı | A03/A06/C04 | Onay bekliyor |
| KM-34 | MOD-09.01 Eğitimler | A01 Eğitim ve Yetkinlik | Eğitim kataloğu ve oturum | A01/C01/D03 | Yerleşim raporlu; ayrıntı açık |
| KM-35 | MOD-09.01 Yetkinlik | A01 Eğitim ve Yetkinlik | Yetkinlik kataloğu ve personel değerlendirmesi | A01/C04 | Yerleşim raporlu; ayrıntı açık |
| KM-36 | MOD-09.01 Katılım | A01 Eğitim ve Yetkinlik | Oturum katılımı ve learning_record referansı | A01/C04/D04 | Yerleşim raporlu; ayrıntı açık |
| KM-37 | MOD-10.03 Faturalar | A04 Mali İşler | Fatura ve tedarikçi belge referansı | A06/D03/D04 | Onay bekliyor |
| KM-38 | MOD-10.03 Ödeme planı | A04 Mali İşler | Ödeme planı ve fatura referansı | D01/D02/A04 | Onay bekliyor |
| KM-39 | MOD-10.03 Takip | A04 Mali İşler | Ödeme hareketi ve durum geçmişi | A04/C04/D04 | Onay bekliyor |

### Kaynak adlandırma farkları

- MOD-02.01: JSON «Proje ve Öneri Yönetim Platformu», catalog.txt «Proje ve Öneri Stüdyosu». Yetkili güncel isim kararına göre uzlaştırılacak; otomatik yeniden adlandırma yok.
- MOD-03.01: JSON «Elektronik Sosyal İnceleme Yönetim Sistemi (E-SİYS)», catalog.txt «Elektronik Sosyal İnceleme Yönetim Sistemi». Yetkili güncel isim kararına göre uzlaştırılacak; otomatik yeniden adlandırma yok.
- MOD-09.01: JSON «AIDEXA CORE Kurumsal Eğitim ve Yetkinlik Akademisi», catalog.txt «Deniz Feneri Kurumsal Eğitim ve Yetkinlik Akademisi». Yetkili güncel isim kararına göre uzlaştırılacak; otomatik yeniden adlandırma yok.

### Kapanış koşulu

- 33 açık yerleşim kararı, 6 raporlu kararın veri/yetki ayrıntısı ve ad farkları yetkili kaynak ya da kullanıcı onayıyla kesinleşmeli. Mevcut katalog, roller, menü, yayın durumu ve canlı korunur. İSG grup taşıması Claude ile koordine; personel işlev kodu DS kapsamında değiştirilmez. İş sahibi ile ortak servis teknik sahibi farklı tutulur. Sıra 06 sarı; sıra 07 başlamadı.


## 14.12.2026 — Aday sürüm yeniden doğrulaması

Bu ek tarihsel kaynak matrisi ve önerileri değiştirmez. Üstteki eski ad/grup farkları başlangıç durumunun kanıtıdır; güncel aday aşağıdadır.

- Aday kaynak: `ffb234bfc10aa84cdec9a669d5fbfa7899f9e300`; portal ve UI katalog blobu `4e3ae5a11d132c0f71c05e9a04c7db9416ca5cd9`.
- ONAY-DS-007: üç onaylı başlık metin kataloğunda düzeltildi (`7e4f0548`). 29/29 kod, slug, kısa adres ve görünen ad eşleşiyor.
- A-39/A-10: yalnız İSG (KM-16–18) İdari İşler ve Kurumsal Varlık Yönetimi grubunda; MOD-05.01, occupational-safety, /isg ve access-occupational-safety korunuyor. Diğer 36 satırın grup bilgisi değişmedi.
- 10 grup, 29 uygulama, 87 alt bölüm korunuyor. 39/39 satırda modül kodu/başlık/bölüm/sütun eşleşmesi.
- PR40 salt okunur CURRENT aday kopyası `b0ad571b` üzerinden A-39/45/48 ve A-30/37 kapsamı doğrudan okundu: KM-16–18 ve KM-34–36 kapsam kanıtı; kalan 33 yerleşim açık. 39 satırın veri ve yetki kabulü açık.
- [CI 161](https://github.com/taylankasimbasoglu/aidexa-core/actions/runs/49379959901) kayıt anında devam ediyor. Gerçek Keycloak/SSO ve görsel kabul yok. DS-01 2/6 kesin kabul korunur; main, canlı ve rol atamaları değişmedi.

Makine okunabilir güncel fark: open-section-reconciliation.json, current_candidate_revalidation.
