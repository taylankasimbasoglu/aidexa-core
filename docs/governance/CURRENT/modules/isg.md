> **SALT OKUNUR KOPYA** — Düzenleme yalnız Linear'da yapılır. Bu dosyaya elle karar eklenmez.
> **Belge:** İSG Modülü — Tasarım Dokümanı
> **Kaynak:** <https://linear.app/taylankasimbasoglu/document/isg-modulu-tasarim-dokumani-ecc2d875897d>
> **Linear kimliği:** `ec345992-ad19-40a1-8287-dbd8e6532b36`
> **Sürüm (Linear updatedAt):** `2026-12-13T20:26:03.846Z`
> **İçerik SHA-256:** `d6bd07586206dac79bbc8e14ffc18039132a1b09cc5ee781fb86e9b811c94cdb` (yalnız bu üst bilgiden sonraki özgün içerik üzerinden)
> **Yetkili kaynak:** Linear

<!-- AIDEXA-GOVERNANCE-HEADER-END -->
Bu belge İş Sağlığı ve Güvenliği modülünün kapsamını, veri kaynaklarını ve karar günlüğünü tutar. Personel kimlik, görev ve birim verileri "Personel ve İK — Tasarım Dokümanı" belgesinde tanımlanır.

## Karar günlüğü

### A-48 · 13.12.2026 — İSG ayrı tasarım dokümanında yer alır, personel verisini İK'dan alır

**Kaynak soru:** İSG için ayrı bir tasarım programı olacak, ancak İSG personel verilerini İK'dan alacak.

**Karar:** İSG modülü için ayrı bir tasarım dokümanı açılır. İSG, personel verilerini İK'dan alır. İK, personel kimlik, görev, birim ve işyeri (konum), araç kullanma ve işe giriş bilgilerinin tek kaynağıdır. Tehlike sınıfı (az tehlikeli / tehlikeli) birime veya personele elle atanır. İSG kendi kayıtlarını tutar: sağlık muayene ve testlerin (görme, EKG, renk körlüğü vb.) tarihleri ve sonucu (uygun / şartlı uygun / uygun değil; ölçüm değeri girilmez), periyodik takip, eğitim kayıtları, aksiyonlar, iş kazası ve ramak kala kayıtları, KKD takibi ve İSG kurulu kayıtları.

**Gerekçe:** Personel verisinin tek bir yerde tutulması çift kayıt ve tutarsızlık riskini azaltır. İSG'nin kendi kayıtlarını ayrı tutması, sağlık verisinin erişim kurallarını daha net uygulamaya imkân verir.

**Reddedilen:**

* Personel verisini İSG'de ayrıca tutmak: Aynı bilgi iki yerde değiştirilir ve tutarsızlık oluşur.
* İSG'yi Personel ve İK dokümanının içinde tutmak: İSG kapsamı İK kapsamından büyüktür ve ayrı takip gerektirir.

**Şema (metin):**
Personel ve İK (kimlik, görev, birim/işyeri, araç, işe giriş) → İSG (okur; tehlike sınıfı birime/personele elle atanır) → İSG kayıtları (muayene, test, eğitim, aksiyon, kaza, KKD, kurul)
İSG → İK personel kartı: yalnızca sağlık muayene durumu özeti ve eğitim özeti (tek yönlü)

**Durum:** Tamamlandı

### A-49 · 13.12.2026 — Ek-2 formu İSG ekranında oluşturulur ve yazdırılır

**Kaynak soru:** Ek-2 İSG ekranında işyeri hekimine verilmek üzere yazıcıdan çıkarılabilecek bir belge. Bu nedenle İSG'de mi durmalı?

**Karar:** Ek-2 formu İSG modülünde yer alır ve İSG ekranından yazdırılır. Kimlik, iletişim, görev, önceki iş yerleri ve fotoğraf alanları İK personel verisinden otomatik doldurulur. İşyeri bilgileri kurum ayarlarından gelir. Tıbbi bölümler basılı form olarak çıktı alınır, işyeri hekimi tarafından elle doldurulur ve imzalanır. Tıbbi bölüm verisi sisteme girilmez (13.12.2026).

**Gerekçe:** Form işyeri hekimine verilen belgedir ve sağlık gözetimi süreciyle birlikte yürütülür. Kimlik verisinin İK'dan otomatik gelmesi çift giriş yapılmasını önler.

**Reddedilen:**

* Ek-2'yi İK modülünde tutmak: Form sağlık gözetimi sürecinin parçasıdır ve İSG'nin sorumluluğundadır.

**Şema (metin):**
İK personel verisi + kurum ayarları → İSG Ek-2 ön dolumu → Yazdır → İşyeri hekimi (tıbbi bölümler, imza) → İmzalı tarama İSG arşivine

**Durum:** Tamamlandı

### A-50 · 13.12.2026 — İSG'nin İK'dan alacağı ve İK kartına göndereceği alanlar

**Kaynak soru:** İK'dan İSG'ye aktarılacak alanlar nelerdir? İSG'den İK personel kartına giden özet alanlar nelerdir?

**Karar:**

* İK → İSG: Personel sicil numarası, ad soyad, T.C. kimlik numarası ve kan grubu.
* İSG → İK personel kartı: Eğitim bilgileri (alınma tarihi, geçerlilik süresi ve yenileme tarihi; otomatik takipli). İmzalanan İSG talimatları. Sağlık muayene durumu özeti (A-54).

**Gerekçe:** Kimlik verisi İK'da tek kaynakta tutulur. Eğitim ve talimat takibi İSG'de yapılır, sonuçlar personel kartında görünür.

**Şema (metin):**
İK (sicil no, ad soyad, TC, kan grubu) → İSG
İSG (eğitim tarih, geçerlilik, yenileme; talimat imzaları; muayene durumu özeti) → İK personel kartı

**Durum:** Tamamlandı

### A-51 · 13.12.2026 — İSG talimatları kataloğu, görev bazlı atama ve tebliğ kaydı

**Kaynak soru:** Talimat listesi talimatlar bölümüne eklensin. Talimatlar görev bazlı otomatik atansın. Talimat sürümü değişince personel yeniden imzalasın. Hangi personele hangi talimat hangi tarihte tebliğ edildi, o tarih yazılsın.

**Karar:**

* Talimat kataloğu: Genel İSG talimatı ve taahhütname; Acil durum ve yangın talimatı; Temizlik ve tertip-düzen talimatı; Elle kaldırma ve taşıma talimatı; Ekranlı araçlarla çalışma talimatı; Elektrikli ofis cihazları kullanım talimatı; Merdiven ve yüksekte ulaşım (el merdiveni) talimatı; KKD kullanım ve zimmet talimatı; Makine ve tezgah kullanım talimatları grubu (İstif ve kaldırma araçları talimatı: istif makinesi, transpalet, yük asansörü kullanma talimatları dahil).
* Her talimatın yanında kapsamını anlatan bilgi metni gösterilir.
* Her talimat, uygulanacağı görev veya birimlerle eşleştirilir. Personele görev atandığında ilgili talimatlar otomatik atanır.
* Talimat sürümü değiştiğinde eski imza geçersiz sayılır ve personel yeniden imzalar.
* Her personel için her talimatın tebliğ tarihi kaydedilir. Personel kartındaki “İmzaladığı talimatlar” listesinde talimat, sürüm ve tebliğ tarihi görünür.

**Gerekçe:** Talimatların hangi personele hangi tarihte tebliğ edildiğinin kayıtlı olması takip ve denetim için gereklidir.

**Şema (metin):**
Talimat kataloğu (tanım, sürüm, görev eşleşmesi) → Görev atanınca otomatik atama → Personel imzası (tebliğ tarihi, sürüm) → Personel kartı listesi
Sürüm değişince → Yeniden imza

**Durum:** Kapsam onaylandı — ayrıntılar açık (1 bekleyen)

* Her talimatın metni ve görev eşleşmesi İSG uzmanı tarafından hazırlanacak.

### A-52 · 13.12.2026 — İSG modülüne mevzuat, veri koruma, operasyon, rapor ve ziyaret kapsamı eklendi

**Kaynak soru:** Mevzuat ve kayıt zorunlulukları, veri koruma, operasyon, raporlar ve dışarıdan gelen İSG uzmanı ve işyeri hekimi ziyaretleri İSG kapsamına eklensin mi? Genel merkez, şube ve temsilciliklerde Çalışan Temsilcisi ve göreve başlama tarihi eklensin mi?

**Karar:**

* Mevzuat ve kayıt zorunlulukları:
  * Risk değerlendirmesi: ana kayıt işyeri bazındadır (yasal gereklilik); her işyeri kaydının içinde birim ve görev ayrıntısı tutulur. Periyodik olarak ve iş değişikliklerinde güncellenir. Tüm İSG takibinin dayanağıdır.
  * Yasal bildirimler: iş kazası ve meslek hastalığı bildirim süreleri takip edilir. Bildirim tarihi ve durumu kaydedilir.
  * İSG kurulu: çalışan sayısı eşiğini aşan işyerlerinde toplantı, gündem ve karar takibi yapılır.
  * Hizmet sözleşmeleri: OSGB, İSG uzmanı ve işyeri hekimi görevlendirmeleri; çalışma süreleri, bitiş tarihleri ve göreve başlama tarihi kaydedilir.
  * Çalışan Temsilcisi: genel merkez, şube ve temsilcilik bazında tutulur. Her birim için temsilcinin adı soyadı ve göreve başlama tarihi kaydedilir.
* Veri koruma:
  * Saklama süreleri: sağlık kayıtları, kaza kayıtları ve Ek-2 için saklama süresi tanımlanır. Süreler ayrıca belirlenecek.
  * Denetim izi: sağlık ve İSG kayıtlarında kimin, neyi, ne zaman değiştirdiği kayıt altında tutulur. Vekalet kayıtlarının izlenmesi bunun parçasıdır.
  * Aydınlatma metni: personele sağlık verisinin hangi amaçla işlendiği bildirilir.
* Operasyon:
  * Bildirim kanalları: 30 gün kala, 7 gün kala ve süre dolduğunda portal bildirimi (Bildirimler + sağ alt) ve e-posta birlikte gönderilir. E-posta (SMTP) dış servis bağlantısı kurulmadan önce ayrıca onaylanır.
  * Acil durum ekipleri ve tatbikat: ekip üyeleri, tahliye tatbikatı tarihleri ve sonuçları kaydedilir.
  * Saha denetimleri ve aksiyonlar: uygunsuzluk, düzeltici faaliyet ve termin takibi yapılır. Termini geçen aksiyonlar yönetici ekranında görünür.
* Raporlar: yıllık İSG raporu; kaza ve ramak kala istatistikleri (sıklık ve ağırlık oranları); birim bazında eğitim ve muayene tamamlanma oranları.
* Ziyaret kaydı: Derneğe gelen dışarıdan İSG uzmanı ve işyeri hekimi ziyaretleri takip edilir. Her ziyaret geldiğinde kayıt altına alınır.

**Gerekçe:** Mevzuat takibi, veri koruma yükümlülükleri ve yönetim raporlaması tek modül içinde toplanır.

**Şema (metin):**
Mevzuat kayıtları (risk değerlendirmesi, bildirim, kurul, sözleşme, çalışan temsilcisi) → İSG
İSG kayıtları → Denetim izi → Raporlar
Uyarılar (uygulama içi + e-posta) → Yönetici ekranı
Ziyaret kaydı (uzman, hekim) → İSG kayıtları

**Durum:** Tamamlandı

* Saklama süreleri ve aydınlatma metni bu modülün kapsamı dışındadır; KVKK çalışmasında ele alınır (Taylan, 13.12.2026; Açık konular).

### A-53 · 13.12.2026 — Sağlık verisi sistemde yalnızca tarih kayıtları olarak tutulur

**Kaynak soru:** Sağlık verisi erişim yetkisi vekalet kararıyla kapandı. İK ve İSG uzmanı görebilecek mi? Sistemde hangi sağlık verisi tutulacak?

**Karar:**

* Sistemde yalnızca şu tarihler tutulur: rapor alınış tarihi, geçerlilik tarihi, yeniden alınması gereken tarih ve kalan süre.
* Bunun dışında yalnız A-54'teki muayene sonucu ve kan grubu tutulur; başka sağlık verisi sistemde tutulmaz.
* Bu kayıtları İK, İSG sorumlusu ve personelin kendisi görür; birim yöneticisi yalnız durum rengini görür. Vekalet sağlık kayıtlarını kapsamaz.
* İSG uzmanı ve işyeri hekimi sisteme girmez; kayıtları İSG sorumlusu girer.

**Gerekçe:** Takip için gereken bilgi tarihlerden ibarettir. Gereksiz sağlık verisi sistemde tutulmaz.

**İlgili kararlar:**

* Kan grubu ve muayene durumu özeti aşağıdaki kararda.

**Durum:** Tamamlandı (kan grubu ve muayene özeti kararları aşağıda).

### A-54 · 13.12.2026 — Kan grubu istisnası ve muayene özeti sonuç ifadesi

**Kaynak soru:** Kan grubu sistemde tutulsun mu? İK kartında muayene durumu nasıl gösterilsin?

**Karar:**

* Kan grubu personelden açık rızayla istenir; herkesten istenebilir, vermeyen için boş kalır, saha ekibinden özellikle istenir. İK, İSG sorumlusu ve personelin kendisi görür. Bu, sağlık verisi kuralına istisnadır.
* İK kartında muayene durumu tarih ve sonuç ifadesiyle gösterilir. Tarihler: son muayene, geçerlilik, yenileme ve kalan süre. Sonuç ifadesi: uygun, şartlı uygun veya uygun değil.
* Bunun dışındaki sağlık verisi sistemde tutulmaz.

**Gerekçe:** Kan grubu acil durumlarda gerekli olabilir. Muayene sonucu işe uygunluk bilgisi olarak takip için gerekir.

**Durum:** Tamamlandı

### A-55 · 13.12.2026 — Talimat ekleme ekranı ve seçilebilir görev eşleşmesi

**Kaynak soru:** İSG talimat metinleri ve görev eşleşmesi nasıl hazırlanacak? Talimat ekleme bölümü olacak mı? Talimatlar nasıl atanacak?

**Karar:**

* Talimat kataloğunda "Talimat ekle" bölümü bulunur. Kullanıcı kataloğa yeni talimat ekleyebilir.
* Görev eşleşmesi seçilebilir yapılır: Her talimat için uygulanacak görevler veya birimler kullanıcı tarafından seçilir. Görev eşleşmesi otomatik önerilir ve kullanıcı tarafından değiştirilebilir.
* Talimat atama üç yöntemle yapılır: (a) tek tek personel seçerek, (b) personel grubu seçerek, (c) birim seçerek.
* Birim veya grup ataması yapıldığında, o birim veya gruptaki her personele talimat tebliğ kaydı açılır. Tebliğ tarihi her personel için ayrı kaydedilir.

**Gerekçe:** Talimatların her görev için sabit olmaması ve kurumun yapısının değişebilmesi nedeniyle atama kullanıcı tarafından seçilebilir olmalıdır.

**Şema (metin):**
Talimat kataloğu → Talimat ekle (yeni talimat) → Görev / birim eşleşmesi (seçilebilir, önerili) → Atama: tek personel | grup | birim → Her personel için tebliğ kaydı (tarih, sürüm)

**Durum:** Kapsam onaylandı — ayrıntılar açık (1 bekleyen)

* Talimat metinleri ve görev eşleşmesi önerisi İSG uzmanı teyidi bekliyor.

### A-39 · İSG modülü: İdari İşler grubunda, İK ile entegre; 12 bölüm + Ayarlar ve Tanımlar

**13.12.2026 · İSG modülü bölümleri** *(Sunucu düzeni sohbeti; kullanıcı talimatı: "İsg ekranı ayrı bir modül olacak. İdari işler menüsü altında ama ik ile entegreli olacak. İSG modülünde olması gereken bölümleri araştır ve göster onaylayalım"; araştırma: 6331 s. İSG Kanunu (m.4 risk değerlendirmesi, m.14 iş kazasını 3 iş günü içinde SGK'ya bildirme, ramak kala iç kayıt), ÇSGB İSG yayınları, denetimde istenen belgeler, Türkiye'deki İSG yazılımları; kaynak sorular: tüm bölümler onaylandı)*
**Karar:** İSG ayrı modüldür; V10 menüsünde **İdari İşler** grubundadır (yetki rolü access-occupational-safety → `modul-idari-varlik`, A-10) ve İK (Personel ve Organizasyon) ile entegredir. Bölümler:

 1. **Pano** — açık DÖF, bu yıl kaza / ramak kala, eğitimi süresi dolan, kontrolü yaklaşan ekipman; yasal süre uyarıları (SGK kaza bildirimi 3 iş günü sayıcısı, risk değerlendirmesi yenileme, periyodik muayene, tatbikat).
 2. **Risk Değerlendirmesi** — ana kayıt işyeri bazında (Genel Merkez, temsilcilik, şube, depo, mağaza), içinde birim ve görev ayrıntısı: tehlikeler, risk puanı (risk matrisi), önlemler, ekip, yenileme tarihi (tehlike sınıfına göre).
 3. **DÖF** (Düzeltici Önleyici Faaliyet) — risk, kaza ve denetimden çıkan eylemler: sorumlu, termin, durum, kanıt.
 4. **İş Kazası ve Ramak Kala** — olay kaydı, tanık ifadeleri, fotoğraf, kök neden, DÖF bağlantısı; iş kazası için SGK'ya 3 iş günü bildirim sayıcısı ve bildirim yapıldı işareti (bildirim SGK e-Bildirim ekranından yapılır); ramak kala yalnız iç kayıt.
 5. **Acil Durum ve Tatbikat** — acil durum planları, ekipler (söndürme, ilk yardım, tahliye, kurtarma; üyeler personel listesinden), tatbikat kayıtları.
 6. **İSG Eğitimleri** — temel İSG eğitimi ve yenileme tarihleri, işe başlama eğitimi; kayıtlar Eğitim ve Yetkinlik modülünün toplu girişinden gelir (A-37).
 7. **Sağlık Gözetimi** — işe giriş ve periyodik muayene takvimi, uygunluk sonucu (uygun / şartlı uygun / uygun değil); sistemde yalnız tarihler (rapor alınış, geçerlilik, yenileme, kalan süre), sonuç ve açık rızayla kan grubu tutulur, rapor ve teşhis tutulmaz; bu kayıtları İK, İSG sorumlusu ve personelin kendisi görür, birim yöneticisi yalnız durum rengini görür; OSGB ile çalışma.
 8. **KKD** — KKD türleri, kişiye teslim (zimmet; Zimmet modülüyle), değişim süreleri, iade.
 9. **Ekipman ve Periyodik Kontrol** — yangın tüpü, elektrik tesisatı, jeneratör, forklift, depo rafları, ortam ölçümleri; asansörler için mevcut asansör sistemine bağlantı; kontrol süresi yaklaşınca uyarı.
10. **Saha Denetimleri** — kontrol listeleri; bulunan uygunsuzluk tek tıkla DÖF'e dönüşür.
11. **İSG Organizasyonu ve Kurul** — iş güvenliği uzmanı, işyeri hekimi, OSGB sözleşmesi (İSG-KATİP), çalışan temsilcisi, İSG kurulu toplantıları (gerektiğinde).
12. **Raporlar ve Belgeler** — yıllık çalışma planı, yıllık değerlendirme raporu, onaylı defter tespitleri, denetimde istenen belgeler.

* **Ayarlar ve Tanımlar** (en altta) — işyerleri ve tehlike sınıfları, risk matrisi, KKD türleri, ekipman türleri ve kontrol süreleri.
* **İK entegrasyonu:** yeni personel → işe giriş muayenesi ve işe başlama İSG eğitimi görevi; personel kartı → muayene "uygun / uygun değil" özeti (A-36); saha görevlendirmesi (A-38) → uygunluk ve KKD kontrolü; ayrılış → KKD iadesi. Personel ve birim bilgisi Personel ve Organizasyon'dan okunur, kopyalanmaz.
* Ekranlar onaylı V10 modül sekmesi standardındadır; bölümler aşama aşama yapılır; arka ucu olmayan bölüm menüde gösterilmez. Canlıya yönetici onayıyla (A-66).

**Gerekçe:** 6331 sayılı Kanun'un işverene yüklediği kayıt, süre ve belge yükümlülükleri tek modülde izlenir; personel verisi İK'dan tek kaynaktan gelir.
**Reddedilen:**

* İSG'nin Personel ve Organizasyon içinde bir bölüm olması.
* İSG'nin Uyum ve Kalite grubunda kalması.

**Şema:**

```
İdari İşler › İş Sağlığı ve Güvenliği
  1 Pano · 2 Risk Değerlendirmesi · 3 DÖF · 4 İş Kazası ve Ramak Kala (SGK 3 iş günü)
  5 Acil Durum ve Tatbikat · 6 İSG Eğitimleri · 7 Sağlık Gözetimi (kısıtlı) · 8 KKD
  9 Ekipman ve Periyodik Kontrol · 10 Saha Denetimleri · 11 İSG Organizasyonu ve Kurul · 12 Raporlar ve Belgeler
  ── en alt ── Ayarlar ve Tanımlar
İK ⇄ İSG: yeni personel → muayene + eğitim · kart ← uygunluk özeti · saha → uygunluk/KKD · ayrılış → KKD iadesi
```

### A-40 · İSG takip ve raporlama: uzman ve hekim işleri, sağlık raporu süre takibi, KKD var/yok, tek rapor ekranı, hatırlatma ve personele görev + bildirim

**13.12.2026 · İSG takip sistemi** *(Sunucu düzeni sohbeti; kullanıcı talimatı: "İSG kanununa göre tüm verilerin girilebileceği bir arayüz olmalı. Bir İsg uzmanının yaptığı ve İş yeri hekiminin yaptığı işleri gösterecek ve takip edecek ayrıca raporlayacak bir sistem. personelin sağlık raporlarını takip eden, alınan raporların ilk alınış tarihi tekrar alınması gereken tarihi veya gün sayısını takip eden, raporların güncelliğini takip eden, zamanı geldiğinde hatırlatmasını yapan , hangi personelin kkd si var. hangiileri yok. bunları da takip eden, istenildğinde tek bir rapor ekranında birim birim böllüm bölüm veya hepsini takip ederek kontrol edebileceğimiz. personele raporun süresi geliyor diye işveya görev gönderebileceğimiz , bu görevin personele bildirim gönderilmesini sağlayabileceğimiz bir sistem"; kaynak sorular: hatırlatma → "30 gün ve 7 gün kala, süresi dolunca da; süreler türe göre Ayarlar'dan değişir"; görev → "Sistem kendisi görev açar, İSG sorumlusu elle de gönderebilir; bildirim portalda gider (Bildirimler + sağ alt)"; İGÜ/hekim → "Sisteme girmezler; veriyi kurumdaki İSG sorumlusu girer")*
**Karar:** İSG modülü (A-39) şu işlevlerle tamamlanır:

* **Veri girişi:** 6331 sayılı Kanun ve yönetmeliklerinin istediği tüm kayıtlar (risk değerlendirmesi, DÖF, kaza/ramak kala, acil durum ve tatbikat, eğitim, sağlık gözetimi, KKD, periyodik kontrol, denetim, kurul, onaylı defter tespitleri) modülün kayıt pencerelerinden girilir; her kayda belge eklenebilir.
* **Uzman ve hekim işleri:** iş güvenliği uzmanı ve işyeri hekimi (OSGB) **sisteme giriş yapmaz**; yaptıkları işleri **kurumdaki İSG sorumlusu girer**. Her faaliyet "yapan" alanıyla (İş güvenliği uzmanı / İşyeri hekimi / İSG sorumlusu) kaydedilir: ziyaret tarihi, yapılan iş, tespitler, onaylı deftere yazılanlar, açılan DÖF'ler. Yıllık çalışma planındaki işler uzman/hekim bazında "planlandı / yapıldı / gecikti" olarak izlenir ve raporlanır. **İSG sorumlusu** rolü (yeni yetki) bu modülü ve sağlık kayıtlarını (tarihler, sonuç, kan grubu) görür; MFA ister.
* **Sağlık raporu ve belge süre takibi:** her personel için rapor/belge türü bazında (işe giriş muayenesi, periyodik muayene, özel raporlar, İSG eğitim belgesi vb.): **ilk alınış tarihi**, **son alınış tarihi**, **geçerlilik** (gün/ay/yıl) → **tekrar alınması gereken tarih** ve **kalan gün** kendiliğinden hesaplanır; durum: **Geçerli** (yeşil), **Yaklaşıyor** (sarı), **Süresi doldu** (kırmızı), **Kaydı yok** (gri). Geçerlilik süreleri rapor türüne (ve gerektiğinde tehlike sınıfına) göre Ayarlar ve Tanımlar'da tanımlanır; geçmiş kayıtlar silinmez.
* **KKD var/yok:** görev/unvan/birim ve risk değerlendirmesine göre **gereken KKD listesi** tanımlanır; teslim edilenlerle karşılaştırılır → personel bazında **var / eksik / değişim zamanı geldi**. Teslimler Zimmet modülüyle bağlantılıdır.
* **Tek rapor ekranı (İSG Uyum Raporu):** satırda personel, sütunda muayene/raporlar, İSG eğitimleri, KKD; hücrede renkli durum ve tarih. Süzgeç: **konum, birim, bölüm (alt birim) veya hepsi** (A-32 konum basamakları), durum (yalnız süresi dolan / yaklaşan / eksik), rapor türü. Üstte özet sayılar ve birim bazında uyum yüzdesi. Çıktı: Önizle · Yazdır · PDF · Excel. Tablodan seçilen kişilere toplu görev gönderilebilir.
* **Hatırlatma:** süreli her kayıt için **30 gün ve 7 gün kala** ve **süresi dolduğunda**; gün sayıları tür bazında Ayarlar'dan değişir. Hatırlatma İSG sorumlusuna, ilgili personele ve birim yöneticisine gider (aynı hatırlatma tekrar üretilmez).
* **Görev ve bildirim:** sistem hatırlatma zamanında personele **kendiliğinden görev açar** (ör. "Periyodik muayene raporunuzun süresi 30 gün sonra doluyor"); İSG sorumlusu **elle de görev gönderebilir** (tek kişiye veya rapor ekranından toplu). Görevde: konu, son tarih, açıklama, belge yükleme alanı. Bildirim **portalda** gider: Bildirimler listesi ve **sağ alt** bildirim kutusu (A-33 ile aynı yer). Personel görevi tamamlayıp belgesini yüklediğinde İSG sorumlusu onaylar; onayla kayıt yenilenir ve süre yeniden başlar. Geciken görevler panoda ve raporda görünür. Hatırlatma ve görev bildirimi **e-posta ile de** gönderilir; e-posta (SMTP) dış servis bağlantısı kurulmadan önce ayrıca onaylanır.
* Her işlem denetim kaydına yazılır. Sağlık ayrıntıları yalnız İSG sorumlusu ve İK'ya görünür; personel kendi kayıtlarını, yönetici ekibinin yalnız durum rengini görür.
* Veritabanı değişikliği yeni migration ile; otomatik kontrollerde yalnız sentetik veri; canlıya yönetici onayıyla (A-66).

**Gerekçe:** Yasal süreler kaçırılmaz; kimin raporu, eğitimi veya KKD'si eksik tek ekranda görülür ve personele iş olarak iletilir.
**Reddedilen:**

* Yalnız 30 gün kala veya yalnız süresi dolunca hatırlatma.
* Görevlerin yalnız elle gönderilmesi.
* Yalnız 3 gün kala ve süre dolunca hatırlatma.
* İSG uzmanı ve işyeri hekimine yalnız okuma hesabı.
* İş güvenliği uzmanı ve işyeri hekimine hesap açılması.

**Şema:**

```
İSG Uyum Raporu   [Konum ▾] [Birim ▾] [Bölüm ▾] [Durum: Süresi dolan ▾]   Önizle·Yazdır·PDF·Excel
  Personel        Periyodik muayene      İSG eğitimi        KKD          ☐
  Aysun Akın      ● 12.03.2027 (89 gün)  ● 04.01.2027 (22)  ● tam        ☐
  …               ● Süresi doldu         ○ Kaydı yok         ● eksik: baret ☑
  [Seçilenlere görev gönder]
Hatırlatma: 30 gün · 7 gün · doldu  →  otomatik görev → Bildirimler + sağ alt kutu + e-posta
Görev: personel belge yükler → İSG sorumlusu onaylar → süre yeniden başlar
Uzman/hekim faaliyetleri: İSG sorumlusu girer (planlandı / yapıldı / gecikti)
```

### A-41 · İSG eğitim gereksinim matrisi: kim hangi eğitimi almalı (gruplu); tamamlanan eğitim personel kartında "İSG Eğitimleri" kartında

**13.12.2026 · İSG eğitimleri** *(Sunucu düzeni sohbeti; kullanıcı talimatı: "burada eğitimler de olmalı. alınması gerekli eğitimleri araştıracağız. hangi birim hangi bölüm hangi eğitimleri almalı. ona göre gruplandırarak yapılmalı. burada alınacak eğitim tamamlandığında personel kartında da İSG eğitimleri kartında görünecek."; araştırma: Çalışanların İSG Eğitimlerinin Usul ve Esasları Hakkında Yönetmelik (temel eğitim az tehlikeli en az 8, tehlikeli en az 12, çok tehlikeli en az 16 ders saati; tekrar çok tehlikeli yılda bir, tehlikeli 2 yılda bir, az tehlikeli 3 yılda bir; işe başlama eğitimi en az 2 saat, tutanakla özlük dosyasında), 6331 m.17 (iş/ekipman değişikliği ve işe dönüş eğitimi), İşyerlerinde Acil Durumlar Hakkında Yönetmelik (söndürme, kurtarma, koruma, ilk yardım ekipleri ve özel eğitim), İlkyardım Yönetmeliği; kaynak sorular: gruplar → A, B, C, D; düzey → tüm personel ve işyeri, birim ve alt birim/bölüm, unvan, acil durum ekibi ve tek tek kişi; tehlike sınıfı → "Bilmiyorum; OSGB/İGÜ'den öğrenip Ayarlar'a gireceğim")*
**Karar:**

* İSG modülünün İSG Eğitimleri bölümünde (A-39 bölüm 6) **eğitim gereksinim matrisi** bulunur. Her gereksinim: eğitim (A-30 kataloğu / İSG eğitim listesi), **hedef** (tüm personel, işyeri/konum, birim, alt birim/bölüm, unvan, acil durum ekibi, tek kişi — birden çok hedef seçilebilir), **tekrar sıklığı** (personelin tehlike sınıfına göre veya sabit), **asgari süre** (saat), **ilk alma süresi** (ör. işe girişten sonra kaç gün içinde).
* Başlangıç listesi kodla (migration) gruplanmış olarak eklenir:
  * **A. Herkese zorunlu** — İşe başlama eğitimi (en az 2 saat, tutanaklı), Temel İSG eğitimi (süre ve tekrar tehlike sınıfına göre: az tehlikeli en az 8 saat / 3 yıl, tehlikeli en az 12 saat / 2 yıl; yalnız iki sınıf vardır), Acil durum bilgilendirmesi.
  * **B. Acil durum ekipleri** — Söndürme ekibi, Kurtarma ekibi, Koruma ekibi eğitimleri, İlk yardım sertifikası (İlkyardım Yönetmeliği; geçerlilik Ayarlar'dan).
  * **C. İşe ve göreve özel** — Forklift operatörlüğü, Elle taşıma, Raf/depo güvenliği, Saha güvenliği (HEAT), Arama kurtarma, Güvenli sürüş, Ekranlı araçlar ve ergonomi, Gıda hijyeni, Elektrik güvenliği, Yüksekte çalışma, Kimyasal madde güvenliği — hangi birim/alt birim/unvana atanacağı ekrandan seçilir.
  * **D. Duruma bağlı** — İşe dönüş eğitimi (iş kazası / meslek hastalığı sonrası, çalışmaya başlamadan önce), Görev/ekipman değişikliği eğitimi, Uzun süre uzak kalış sonrası bilgi yenileme — olay olduğunda sistem kendiliğinden atar (kaza kaydı, birim/unvan değişikliği, uzun izin dönüşü).
* Sistem her personel için **alınması gereken eğitimler** listesini matristen kendisi çıkarır; bu liste A-40 Uyum Raporu sütunlarını, hatırlatmaları (30/7/0 gün) ve otomatik görevleri besler. Yeni personel, birim/unvan değişikliği veya ekibe atama gerçekleşince gereksinimler yeniden hesaplanır.
* **İşyeri tehlike sınıfı** (13.12.2026 Taylan: "İşyerlerinin İSG tehlike sınıfını az tehlikeli"; "fakat biz bunun dışında Depo ve Lojistik çalışması yapıyoruz o yüzden Depo ve Lojistik İşletmelerinde İş Güvenliği çalışmasını ayrıca sisteme ekleyeceğiz"): genel merkez, temsilcilik, şube ve ofis işyerleri **az tehlikeli** olarak girilir (temel eğitim en az 8 saat, 3 yılda bir). Depo ve lojistik işyerleri ayrı işyeri olarak tanımlanır ve **tehlikeli** sınıfta girilir (Taylan'ın depo çalışması: temel İSG eğitimi en az 12 ders saati, periyodik muayene en geç 3 yılda bir; A-44); NACE koduyla OSGB/İGÜ teyidi önerilir. Her işyerinin sınıfı İSG › Ayarlar ve Tanımlar'dan değiştirilebilir; sınıfı atanmamış personelde temel eğitim tekrar tarihi hesaplanmaz ve "tehlike sınıfı atanmadı" uyarısı görünür (tahmini değer konmaz). Personelin tehlike sınıfı (az tehlikeli / tehlikeli) birime veya tek personele elle atanır; kişi ataması birim atamasını geçersiz kılar; eğitim süresi ve tekrarı buna göre hesaplanır. İşyerinin NACE sınıfı yalnız resmî kayıt için tutulur.
* **Personel kartında "İSG Eğitimleri" kartı** (A-36): alınması gereken ve tamamlanan İSG eğitimleri — eğitim adı, tarih, süre, geçerlilik/tekrar tarihi, durum rengi (Geçerli / Yaklaşıyor / Süresi doldu / Alınmadı). Kayıtlar toplu eğitim girişinden (A-37) veya İSG modülünden gelir; tek eğitim kaydı hem İSG hem Eğitim ve Yetkinlik modülünde kullanılır (kopyalanmaz).
* Mevzuat değerleri (süre, tekrar) Ayarlar'dan güncellenebilir; değişiklik denetim kaydına yazılır.

**Gerekçe:** Her personelin alması gereken eğitim yönetmeliğe ve görevine göre kendiliğinden belirlenir; eksik ve süresi dolan eğitim kaçırılmaz.
**Reddedilen:**

* —

**Şema:**

```
Gereksinim matrisi:  Eğitim × Hedef (herkes · işyeri · birim · alt birim · unvan · ekip · kişi) × Tekrar × Süre
  A Herkese: İşe başlama · Temel İSG (8/12 sa; 3/2 yıl) · Acil durum bilgilendirme
  B Ekipler: Söndürme · Kurtarma · Koruma · İlk yardım
  C Göreve özel: Forklift · Elle taşıma · HEAT · Sürüş · Ergonomi · Gıda hijyeni · …
  D Duruma bağlı: İşe dönüş · Görev değişikliği · Bilgi yenileme (olayla otomatik)
        ↓ kişi başına gereken eğitimler
Uyum Raporu (A-40) · Hatırlatma/Görev · Personel kartı › İSG Eğitimleri kartı
Tehlike sınıfı: birime/personele elle atanır (az tehlikeli · tehlikeli) — atanmamışsa uyarı; işyeri NACE sınıfı resmî kayıt
```

### A-43 · Talimatlar ve Bilgilendirme: ekipman/cihaz/KVKK/İSG/politika talimatları, kim ne kullanıyor, tebılğ ve onay, periyodik tekrar, tekli ve toplu rapor — Tamamlandı

**13.12.2026 · Talimat ve bilgilendirme takibi** *(Sunucu düzeni sohbeti; kullanıcı talimatı: "personel eğitimleri takip edilecek, verilen eğitimler raporlanabilecek, ayrıca personelin ekipman , asansör yük asansörü ) istif makinası transpalet, bilgisayar, kvkk gereği kullandığı tüm cihazların kullanma ve güvenlik talimatları, gibi bir personele verilmesi gereken hangi talimat veya bilgilendirmeler olacaksa araştırmak ve bunları da gruplandırarak sisteme dahil edilmesi gerekli. kim işi gereği hangi ürünleri ekipmanları cihazları kullanıyor. bunlara göre talimatları yazıldı mı ? kendisine tebıllüğ edildi ve onayları alındı mı ? kendisine bildirildi mi ? hangi tarihte personel bu talimatlarla ilgili belgeleri okudu ve imzaladı. bu yapılan bilgilendirlemelerin periyodik tekrarı var mı ? varsa yeni bir bilgilendirme yani bilgi tazeleme bildirimleri ne zaman yapılacak. tek tek veya toplu rapor şeklinde göreceğimiz şekilde sisteme eklemeler yapılmalı"; araştırma: İş Ekipmanlarının Kullanımında Sağlık ve Güvenlik Şartları Yönetmeliği (yeterli bilgi ve yazılı talimat, imalatçı kılavuzuna göre, ekipmanla bulundurulur; özel riskli ekipmanı yalnız görevlendirilenler kullanır), KVKK idari tedbirler (yazılı politika, düzenli eğitim, gizlilik taahhütnamesi))*
**Karar (kapsam):**

* Ortak **Talimatlar ve Bilgilendirme** işlevi; A-42 madde 6 (politika okuma onayı) bunun içine alınır.
* **Kim neyi kullanıyor:** Zimmet modülü (bilgisayar, telefon, araç vb.), **ekipman kullanma yetkisi** listesi (forklift, istif makinası, akülü transpalet, yük asansörü vb.; yetki tarihi, belge, geçerlilik) ve birim/unvan matrisi (A-41 mantığı).
* **Talimat kütüphanesi:** tür, ilgili ekipman/cihaz türü, sürüm, hazırlayan, onaylayan, yürürlük ve gözden geçirme tarihi, PDF. Kullanılan ekipman/cihaz türünün talimatı yoksa **"talimat yazılmadı"** uyarısı.
* **Atama ve tebıllüğ:** talimat kullananlara kendiliğinden atanır; bildirim tarihi, okundu tarihi, onay tarihi/saati ve sürümü kaydedilir; gerekiyorsa imzalı belge yüklenir.
* **Periyodik tekrar ve bilgi tazeleme:** talimat türüne göre tekrar süresi; sürüm değişince yeniden onay; 30/7/0 gün hatırlatma, görev ve portal bildirimi (A-40).
* **Raporlar:** kişi bazında (atanan / okunan / onaylanan, tarihleriyle), talimat bazında (kim okumadı), birim/konum bazında uyum yüzdesi, eksik talimat raporu; tek tek veya toplu; Önizle · Yazdır · PDF · Excel. Personel kartında "Talimatlar" kartı.
* **Başlangıç listesi (kodla, gruplu):** A İş ekipmanı kullanma ve güvenlik (Forklift, İstif makinası, Transpalet elle/akülü, Yük asansörü, İnsan asansörü, Jeneratör, El aletleri, Merdiven ve iskele, Raf sistemleri, Kurum aracı kullanma); B Bilgi işlem ve KVKK (Bilgisayar ve dizüstü, Mobil cihaz, E-posta ve internet kullanım politikası, Parola politikası, Temiz masa ve temiz ekran, Taşınabilir bellek, Yazıcı ve fotokopi, Uzaktan çalışma, Kişisel veri işleme talimatı, Gizlilik taahhütnamesi, KVKK aydınlatma metni, Kurumsal iletişim kanallarının denetimi bilgilendirmesi); C İSG genel (Acil durum ve tahliye, Yangın, İlk yardım, KKD kullanımı, Ekranlı araçlar, Elle taşıma, Ofis güvenliği, Depo güvenliği, Saha ve afet bölgesi güvenliği); D Kurumsal politikalar (Etik davranış kuralları, Çocuk koruma politikası, PSEA, Çıkar çatışması, Şikâyet ve bildirim, Rüşvet ve yolsuzlukla mücadele, Sosyal medya, Zimmet sorumluluk taahhüdü, Bağış ve makbuz kuralları); E Göreve özel (Kasa ve nakit, Depo teslim ve sayım, Mağaza işleyişi, Hane ziyareti güvenliği, Fotoğraf ve görüntü çekimi). Talimat metinleri kurum tarafından yazılır; sistem şablon ve takip sağlar.
* **Onay yöntemi** (13.12.2026; kaynak soru: "personel talimatı okuyup onayladığında bu nasıl kaydedilsin?" → "a+c"): **her talimatta hem elektronik onay hem ıslak imzalı belge zorunludur.** Personel giriş yapmış olarak "Okudum, anladım" der (tarih, saat, sürüm kaydedilir) ve imzalı tebıllüğ belgesi (yazdırılıp imzalanır, taranıp yüklenir) eklenir. Durumlar: Bildirildi → Okundu → Elektronik onaylandı (imzalı belge bekleniyor) → **Tamamlandı** (ikisi birlikte). İmzalı belgesi eksik olanlar raporda ve hatırlatmada ayrı görünür. Sistem talimatın imza alanlı tebıllüğ sayfasını yazdırılabilir verir.
* **Varsayılan tekrar:** tekrar süresi tanımlanmamış talimatlar **yılda bir** ve ayrıca **sürüm değişince** yeniden onaylatılır (kaynak soru cevabı: "Yılda bir; ayrıca sürüm değişince").
* **Ekranın yeri:** ortak altyapı, iki ekran. İSG talimatları İSG modülünde tutulur (bu belgedeki talimat kataloğu, "Talimat ekle" ve tek personel / grup / birim atamasıyla). Bilgi işlem ve KVKK, kurumsal politika ve göreve özel talimatlar Uyum ve Kalite'de tutulur. İki ekran aynı tebıllüğ ve onay altyapısını kullanır (elektronik onay + ıslak imzalı belge, yılda bir + sürüm değişince). Personel kartında tek "Talimatlar" listesi görünür.

**Gerekçe:** Mevzuatın istediği talimat ve bilgilendirmelerin yazılıp yazılmadığı, kime ne zaman tebliğ edildiği ve ne zaman tazeleneceği tek yerden izlenir.
**Reddedilen:**

* Yalnız elektronik onay.
* Yalnız sürüm değişince veya 2 yılda bir tekrar.
* Tüm talimatların tek modülde (yalnız Uyum ve Kalite veya yalnız İSG) tutulması.
* Ekranın Personel ve Organizasyon içinde olması.

**Şema:**

```
Kullanım kaynağı: Zimmet · Ekipman kullanma yetkisi · Birim/unvan matrisi
      ↓ kendiliğinden atama
Talimat kütüphanesi (sürüm, PDF) → Bildirildi → Okundu → Onaylandı (tarih/saat, sürüm) [+ imzalı belge]
Yer: İSG talimatları → İSG modülü · diğerleri → Uyum ve Kalite · ortak onay altyapısı
Tekrar: türe göre · sürüm değişince yeniden · 30/7/0 gün hatırlatma → görev + bildirim
Rapor: kişi · talimat · birim · eksik talimat · tekli/toplu · PDF/Excel
```

### A-44 · Depo ve Lojistik İş Güvenliği bölümü (İSG modülü); tüm listeler eklenebilir ve pasif yapılabilir

**13.12.2026 · Depo ve lojistik iş güvenliği** *(Sunucu düzeni sohbeti; kullanıcı talimatı: "fakat biz bunun dışında Depo ve Lojistik çalışması yapıyoruz o yüzden Depo ve Lojistik İşletmelerinde İş Güvenliği çalışmasını ayrıca sisteme ekleyeceğiz"; kaynak soru (1. kısım) → dört öğe + kullanıcının kendi çalışması: "Forklift kazaları: Yayaya çarpma, devrilme, çatallardan yük düşmesi / Raf çökmesi: Taşıma kapasitesi aşılan veya forkliftin çarptığı raf ayakları / Yükleme rampası: Araç ile rampa arasında düşme, tır hareket etmesi / Elle taşıma: Bel ve omuz sakatlıkları — Kontroller ve düzenlemeler: Forklift ve transpaletlerin periyodik kontrolü, Raf sistemlerinde kapasite etiketi ve hasar kontrolü, Aydınlatma ölçümü — Eğitim ve belgeler: Forklift operatörlerinin bu iş için mesleki eğitim almış olması gerekir. Tüm çalışanlara elle taşıma teknikleri, saha içi trafik kuralları ve acil durum tahliyesi anlatılır. Tehlikeli sınıfta temel İSG eğitimi en az 12 ders saatidir. — Periyodik muayene: Forklift operatörleri için görme testi ve gerekirse EKG; soğuk depo çalışanları için işyeri hekiminin belirleyeceği ek değerlendirmeler. Tehlikeli sınıfta periyodik muayene en geç 3 yılda bir yapılır. — Kontrol listesi: Raf ayaklarında çarpma koruyucu var mı? Forkliftlerde sesli ve ışıklı ikaz çalışıyor mu? Yükleme sırasında araç tekerlekleri takozlanıyor mu? Yaya geçişleri işaretli mi? — yani sisteme bunları ekleyeceğiz. ama istediğimizde ekleme yapabilecek yada herhangi birisini pasif konumuna alabilecek şekilde yapmalıyız."; 2. kısım cevapsız — önerilenler eklendi (pasif yapılabilir))*
**Karar:** İSG modülüne (A-39) **Depo ve Lojistik Güvenliği** bölümü eklenir; yalnız depo/lojistik işyerleri (tehlikeli sınıf, A-41) ve buralarda çalışanlar için geçerlidir:

* **Depo risk değerlendirmesi şablonu** — başlangıç riskleri: Forklift kazaları (yayaya çarpma, devrilme, çatallardan yük düşmesi); Raf çökmesi (kapasite aşımı, forkliftin çarptığı raf ayakları); Yükleme rampası (araç ile rampa arasında düşme, tırın hareket etmesi); Elle taşıma (bel ve omuz sakatlıkları); araç-yaya trafiği; istif.
* **Forklift, istif makinesi, transpalet** — vardiya başı kontrol listesi (1. sürüm: A-45 akışı — kâğıda yazdırılır, sorumlu sisteme girer, son onayı İK verir; DÖF ve "kullanılamaz" işareti isteğe bağlı. 2. sürüm: telefondan doldurulur; "uygun değil" çıkarsa ekipman kendiliğinden "kullanılamaz" olur ve DÖF açılır); periyodik kontrol takibi; operatör yetkisi ve mesleki eğitim belgesi takibi (yetkisiz/belgesi süresi dolmuş kişi uyarısı; A-43 kullanma yetkisi).
* **Raf ve istif denetimi** — raf kapasite etiketi, hasarlı dikme, çarpma koruyucu, periyodik raf kontrolü.
* **Yükleme-boşaltma ve rampa** — araç sabitleme, takoz, yük bağlama.
* **Kontroller ve ölçümler** — forklift ve transpalet periyodik kontrolü, raf kapasite etiketi ve hasar kontrolü, aydınlatma ölçümü (A-39 bölüm 9 ile bağlı).
* **Eğitim gereksinimleri** (A-41 matrisine): forklift operatörleri için mesleki eğitim; tüm depo çalışanları için elle taşıma teknikleri, saha içi trafik kuralları ve acil durum tahliyesi; temel İSG eğitimi tehlikeli sınıfa göre (en az 12 ders saati).
* **Periyodik muayene gereksinimleri** (A-40 sağlık gözetimine): forklift operatörleri için görme testi ve gerekirse EKG; soğuk depo çalışanları için işyeri hekiminin belirleyeceği ek değerlendirmeler; tehlikeli sınıfta periyodik muayene en geç 3 yılda bir.
* **Depo kontrol listesi** (saha denetimi, A-39 bölüm 10): Raf ayaklarında çarpma koruyucu var mı? Forkliftlerde sesli ve ışıklı ikaz çalışıyor mu? Yükleme sırasında araç tekerlekleri takozlanıyor mu? Yaya geçişleri işaretli mi?
* **Ek öğeler** (soru cevapsız kaldı; önerilenler eklendi, istenirse pasif yapılır): depo yerleşim ve trafik planı (yaya/araç yolları, işaretleme); elle taşıma ve ergonomi değerlendirmesi; yangın ve depolama düzeni (yanıcı, kimyasal, gıda ayrımı, soğuk depo); lojistik araç ve sürücü güvenliği (günlük araç kontrolü, sürücü belgesi, sürüş süreleri).
* **Düzenlenebilirlik (tüm sistemde kural):** bölümdeki tüm listeler (riskler, kontrol listesi soruları, kontrol/ölçüm türleri, eğitim ve muayene gereksinimleri) kodla başlangıç olarak gelir; İSG sorumlusu **yeni öğe ekler, düzeltir veya pasif yapar**; kullanılmış öğe silinmez, pasif yapılır; geçmiş kayıtlar korunur.
* Ekranlar telefon uyumlu (A-42); canlıya yönetici onayıyla (A-66).

**Gerekçe:** Depo ve lojistik işleri ofisten farklı ve daha yüksek riskli; kendi kontrolleri, eğitimleri ve muayeneleri ayrı izlenir.
**Reddedilen:**

* —

**Şema:**

```
İSG › Depo ve Lojistik Güvenliği (depo/lojistik işyerleri · tehlikeli sınıf)
  Riskler: forklift · raf çökmesi · rampa · elle taşıma · trafik · istif
  Kontrol: vardiya başı forklift/istif/transpalet (1. sürüm kâğıt + İK onayı · 2. sürüm telefon + otomatik kullanılamaz/DÖF) · raf denetimi · rampa · aydınlatma ölçümü
  Eğitim → A-41 · Muayene (görme, EKG, soğuk depo) → A-40 · Yetki/belge → A-43
  Kontrol listesi: çarpma koruyucu? · sesli/ışıklı ikaz? · takoz? · yaya geçişi?
  Tüm listeler: [+ Ekle] [Düzenle] [Pasif yap]
```

### A-45 · Kontrol çizelgeleri (yasal periyodik kontrol + iç kontrol), yazdırılıp doldurulur, sorumlu sisteme girer, son onay İK; arıza/servis/bakım talebi

**13.12.2026 · Kontrol çizelgeleri ve arıza talebi** *(Sunucu düzeni sohbeti; kullanıcı talimatı: "ayrıca yük asansörlerini de dahil etmeliyiz. personelden kanuna göre kontrol etmesini ve bize vermesini isteyeceğimiz kontrol listeleri olmalı. bunları hazır halde sisteme eklemeliyiz. mesela transpalet kontrol çizelgesi , tüm kontrol edilecekleri listede yazsın. uygun uygun değil işaretleyebilsin, en alta açıklama yazabilsin. bunu aylık mı 3 aylık mı ne zamandan ne zamana kontrol ederek bu çizelgeyi hazırlamamız gerektiğini sistem bize bildirsin. unutulmasın. ayrıca bu bildirim sorumluya da gitsin. sorumlu bildirimi açtığında bu belgeyi yazıcıdan çıkartabilsin."; kaynak soru cevabı: "bunlardan gelen listeyi alıp manuel gireceğiz. tek veya toplu işaretleme yapacağız ki. böylelikle tamemen sistem ekranlarından neler varsa görebilecek şekilde olacak ayrıca bir ekipman arızalıysa servis tamir bakım talebi edebilecek bir sistem olmalı. hatta bu kontrol listelerini sisteme ilgili sorumlu girmeli ve son kontol ve onay ik da olmalı."; araştırma: İş Ekipmanları Yönetmeliği Ek-III (forklift, transpalet, lift periyodik kontrol 1 yıl), Asansör İşletme, Bakım ve Periyodik Kontrol Yönetmeliği (yılda bir periyodik kontrol, ayda bir bakım; etikete göre takip kontrolü kırmızı 30 gün, sarı 60 gün, mavi 1 yıl); sıklık ve asansör sistemi soruları cevapsız — önerilenler alındı)*
**Karar:**

* **İki katman:** (1) **Yasal periyodik kontrol** — yetkili kişi/kuruluş yapar; sistem ekipman bazında son kontrol tarihi, sonraki tarih, rapor ve sonucu izler (forklift, transpalet, lift vb. yılda bir; yük ve insan asansörleri yılda bir A tipi muayene, ayda bir yetkili servis bakımı, etiket rengi ve takip kontrolü tarihi: kırmızı 30 gün, sarı 60 gün, mavi 1 yıl). (2) **İç kontrol çizelgeleri** — personelin yaptığı kontroller.
* **Hazır çizelgeler (kodla, düzenlenebilir — A-44 kuralı)** ve varsayılan sıklıklar (öneri; İGÜ görüşüyle Ayarlar'dan değişir): Forklift / İstif makinesi / Akülü transpalet — vardiya başı; Elle transpalet — haftalık; Yük asansörü kullanıcı kontrolü (kapı kilidi, acil stop, alarm, kapasite levhası, etiket rengi/tarihi, aylık bakım kaydı) — haftalık; Raf ve istif — aylık; Yangın tüpü görsel — aylık; Acil çıkış/yönlendirme/acil aydınlatma — aylık; İlk yardım dolabı — aylık; Jeneratör çalıştırma testi — aylık; Akü şarj alanı — haftalık; Kurum aracı — her kullanım öncesi; Merdiven ve elektrik panosu görsel — 3 aylık; Depo genel (A-44) — aylık.
* **Akış:**
  1. Dönem başında (ör. "1–31 Aralık") sistem ilgili sorumluya görev ve bildirim gönderir: hangi ekipman, hangi çizelge, hangi tarih aralığında; dönem bitmeden hatırlatır (30/7/0 mantığı dönem uzunluğuna göre), unutulmaz.
  2. Sorumlu bildirimi açıp çizelgeyi **yazdırır / PDF alır** (kurum logosu, ekipman, dönem, maddeler, Uygun / Uygun değil kutuları, en altta açıklama, "Kontrol eden" ve "Sorumlu" imza alanları).
  3. Kontrol sahada kağıt çizelgeyle yapılır; **ilgili sorumlu sonuçları sisteme elle girer** — her madde Uygun / Uygun değil; **tek tek veya toplu işaretleme** (ör. "tümü uygun", sonra istisnalar); en altta açıklama; imzalı kağıt taranıp eklenebilir.
  4. **Son kontrol ve onay İK'dadır**: İK girilen çizelgeyi onaylar veya düzeltme için geri gönderir; onaylanan çizelge kesinleşir, dönem kapanır.
  5. Dönem bittiği hâlde girilmeyen veya onaylanmayan çizelge sorumluya, İK'ya ve İSG sorumlusuna gecikme bildirimi üretir.
* **Uygun değil** işaretlenen madde için açıklama istenir ve tek tıkla **arıza / servis / bakım talebi** açılabilir (soru cevapsız kaldı; DÖF ve "kullanılamaz" işareti isteğe bağlı seçenek olarak sunulur). Forklift / istif makinesi / akülü transpalet vardiya başı kontrolü 1. sürümde bu akışla yapılır; 2. sürümde telefondan doldurulur ve "uygun değil" çıkarsa ekipman kendiliğinden "kullanılamaz" olur, DÖF açılır. Kontrol çizelgelerinde veriyi İSG sorumlusu (ilgili sorumlu) girer, son kontrol ve onayı İK verir (A-58 istisnası).
* **Arıza / servis / tamir / bakım talebi** (İdari İşler › Tesis/ekipman ile entegre): herhangi bir yetkili personel arızalı ekipman için talep açar (ekipman, arıza açıklaması, fotoğraf, aciliyet); talep sorumluya gider; durumlar: Açıldı → Onaylandı → Serviste → Tamamlandı / İptal; servis firması, tarih, maliyet notu, servis raporu eki; ekipman "kullanım dışı / kullanımda" durumu; geçmiş ekipman kartında görünür.
* **Raporlar:** ekipman bazında kontrol geçmişi, dönem bazında yapılan/yapılmayan çizelgeler, açık arıza talepleri; tekli/toplu, Önizle · Yazdır · PDF · Excel.
* **Mevcut asansör sistemi** (Akdeniz, Google Sheets): soru cevapsız kaldı — öneri alındı: asansörler zamanla AIDEXA'ya taşınır (ayrı iş), o zamana kadar iki sistem ayrı çalışır; aynı asansör iki sistemde aynı anda tutulmaz.
* Veritabanı değişikliği yeni migration ile; canlıya yönetici onayıyla (A-66).

**Gerekçe:** Kontroller unutulmaz; sahadaki kağıt çizelge sisteme kaydedilir ve İK onayıyla kesinleşir; arızalı ekipman takip edilir.
**Reddedilen:**

* —

**Şema:**

```
Dönem başı → görev + bildirim (sorumlu) → [Yazdır/PDF] → sahada kağıtla kontrol
  → sorumlu sisteme girer (tek / toplu "tümü uygun" + istisnalar + açıklama + taranmış kağıt)
  → İK son kontrol ve onay (veya düzeltmeye geri) → dönem kapanır
Uygun değil → açıklama → [Arıza/servis/bakım talebi] → Açıldı → Onaylandı → Serviste → Tamamlandı
Yasal: forklift/transpalet/lift 1 yıl · asansör yıllık A tipi + aylık bakım + etiket takibi (30/60/365 gün)
```

## Açık konular

* Kapsam dışı (13.12.2026): saklama süreleri ve aydınlatma metni bu modülde ele alınmayacak. Yalnız iki tehlike sınıfı vardır: az tehlikeli, tehlikeli. Az tehlikeli 5 yıl ve tehlikeli 3 yıl Taylan tarafından teyit edildi.
* Talimat metinleri ve görev eşleşmesi önerisi: İSG uzmanı teyidi bekleniyor (A-51, A-55).
* İşyerlerinin resmî (NACE) tehlike sınıfı: OSGB/İGÜ teyidiyle İSG › Ayarlar'a resmî kayıt olarak girilecek. Personel ve birim sınıfını Taylan elle atar; bu teyit eğitim ve muayene hesabını bekletmez (A-41, A-56).
* E-posta bildirimi: SMTP dış servis bağlantısı için ayrı onay bekleniyor (A-40).

## KAR-001 — 13.12.2026 · Onaylı ortak karar yönetimi

Kullanıcı kararı: onaylanan kararın ayrıntısı tek yetkili ilgili modül tasarım veya konuya ait CURRENT belgesinde; özeti, karar kodu ve kaynak/issue bağlantısı [Merkezi Karar Yönetimi — CURRENT](<https://linear.app/taylankasimbasoglu/document/merkezi-karar-yonetimi-current-2eb76d0581e4>) içinde tutulur. Yalnız yürürlükteki kararlar ve kimlikleri korunur; geçersiz karar içerikleri, eski karar satırları ve yenilendi notları kaldırılır. Öneri, karar onayı ve uygulama ayrı statülerdir. Modüller arası karar tek asıl kaynağa bağlanır. Her oturumda dört ortak belge ve ilgili modül kararı okunur. Geçmiş karar uzlaştırması: [GOV-01](<https://linear.app/taylankasimbasoglu/issue/EXA-65>).