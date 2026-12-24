'use strict';
/* A-28: Alan yardımı metinleri (Türkçe). Anahtar: form → alan (alanın name / id / etiket metni).
   t: ne olduğu ve ne girileceği, e: örnek (isteğe bağlı), r: true=Zorunlu, false=İsteğe bağlı.
   Metinler sunucu doğrulama kurallarından yazılmıştır. */
(()=>{
const T=(t,e,r)=>{const o={t};if(e)o.e=e;if(typeof r==='boolean')o.r=r;return o};
const H={};
const active=T('İşaretliyse kayıt kullanımdadır; işareti kaldırırsanız kayıt pasif olur ve yeni işlemlerde seçilemez. Mevcut ilişkiler korunur.',null,false);
const cardHelp=T('Benim Sayfam ekranında bu kartın gösterilip gösterilmeyeceğini belirler. Seçimi istediğiniz zaman değiştirebilirsiniz.',null,false);

H.management={
 peopleQuery:T('Listeyi ad, sicil numarası veya birim adına göre süzer. Büyük/küçük harf ayrımı yapılmaz.','Ayşe veya P3407001',false),
 registryFilter:T('Listeyi sicil numarası olan veya olmayan personelle sınırlar. Sicil numarası olmayan kartlar kaydedilirken numara girilmelidir.',null,false),
 titleQuery:T('Unvan listesini unvan adı veya grup adına göre süzer. Büyük/küçük harf ayrımı yapılmaz.','müdür',false),
 typeFilter:T('Birim listesini seçilen birim türüne göre süzer. “Türü olmayanlar” henüz türü atanmamış birimleri gösterir.',null,false)
};
H.person={
 directoryUser:T('Yönetilen Keycloak grubundaki, henüz personel kartı olmayan bir kullanıcıyı seçin. Yeni giriş hesabı oluşturmaz.',null,true),
 registry:T('Personel Sicil Numarası: P + 4 haneli yer kodu + 3 haneli sıra. Birim seçildiğinde sistem bir öneri getirir; öneriyi değiştirebilirsiniz. Daha önce kullanılmış bir numara başka personele verilemez.','P3407001',true),
 first:T('Personelin adı. En fazla 200 karakter. Giriş yapılan Keycloak hesabındaki ad otomatik gelir, gerekirse düzeltebilirsiniz.','Ayşe',true),
 last:T('Personelin soyadı. En fazla 200 karakter.','Yılmaz',true),
 title:T('Personelin unvanı (görev adı). En fazla 200 karakter; boş bırakılabilir.','Uzman Yardımcısı',false),
 titles:T('Personelin unvanlarını listeden seçin; birden fazla unvan seçilebilir. Aradığınız unvan listede yoksa yazıp bir grup seçerek ekleyebilirsiniz.','Müdür, Proje Yöneticisi',false),
 locType:T('Personelin çalıştığı konumun türü: Genel Merkez, Şube veya Temsilcilik. Seçim, aşağıdaki konum listesini belirler; üst adımı değiştirirseniz alt adımlar temizlenir.','Temsilcilik',false),
 location:T('Seçilen türdeki aktif konum. Genel Merkez tek ise otomatik seçilir. Personel, seçtiğiniz en alt birime bağlanır; sicil numarası önerisi bu birimin yer koduna göre hazırlanır.','Antalya Temsilciliği',false),
 division:T('Seçilen konuma bağlı aktif birim. Konumun alt birimi yoksa bu adım görünmez; boş bırakırsanız personel doğrudan konuma bağlanır.','Yardım Hizmetleri Müdürlüğü',false),
 subdivision:T('Seçilen birime bağlı aktif alt birim. Daha alt birim varsa yeni bir adım açılır; boş bırakırsanız personel bir üst seçime bağlanır.',null,false),
 start:T('Personelin kurumda işe başladığı tarih. Gelecekte bir tarih girilemez.','01.09.2020',false),
 type:T('“Personel” normal personel kartıdır. “İnceleme” yalnızca inceleme amaçlı hesaptır; bu hesaba sicil numarası, birim, unvan veya işe giriş tarihi eklenemez.',null,true),
 hazard:T('Personele özel tehlike sınıfı. “Birimden alınsın” seçilirse bağlı olduğu birimin tehlike sınıfı geçerlidir; kişiye atanan sınıf birimin sınıfını geçersiz kılar. Hiçbiri atanmamışsa uyarı gösterilir. Az tehlikelide periyodik muayene 5 yılda, tehlikelide 3 yılda bir yapılır.','Tehlikeli',false),
 vehicle:T('Personelin görevi gereği araç kullanıp kullanmayacağı. “Unvandan alınsın” seçilirse unvanlardan biri araç kullanır olarak işaretliyse “Evet” kabul edilir. Araç kullanan personel için renk körlüğü ve görme keskinliği yılda bir kontrol edilir.',null,false),
 active
};
H.unit={
 code:T('Birimin kısa ve benzersiz kodu. Yer kodu olarak kullanılacak Genel Merkez, Şube ve Temsilcilik birimlerinde 4 haneli sayı olmalıdır. En fazla 40 karakter.','3407',true),
 name:T('Birimin görünen adı. En fazla 200 karakter.','Antalya Temsilciliği',true),
 parent:T('Bu birimin bağlı olduğu üst birim. Organizasyon ağacı bu ilişkiye göre kurulur; birim kendisine veya alt birimine bağlanamaz. En üst birim için boş bırakın.',null,false),
 type:T('Birimin türü (Kurul, Müdürlük, Temsilcilik vb.). Pasif türler yeni birimlere atanamaz.',null,false),
 managerTitle:T('Bu birimin yöneticisinin görev adı. Boş bırakırsanız seçilen türün varsayılan yönetici görevi kullanılır. En fazla 100 karakter.','Müdür',false),
 manager:T('Birimi yöneten personel. Yalnızca personel kartı bulunan aktif personel seçilebilir.',null,false),
 functional:T('Bu birimin işlevsel (fonksiyonel) olarak bağlı olduğu başka bir birim. Organizasyon ağacında “⇢” işaretiyle gösterilir. Kendisi seçilemez.',null,false),
 city:T('Birimin bulunduğu şehir. Bu birime bağlı personel, Benim Sayfam’daki şehir ve hava durumu görsellerini bu şehirden görür. Boş bırakılırsa kurumsal varsayılan görsel gösterilir.','Antalya',false),
 hazard:T('Birimin iş sağlığı ve güvenliği tehlike sınıfı. Bu birime bağlı personel için geçerlidir; kişiye ayrıca sınıf atanırsa kişinin sınıfı geçerli olur.','Az tehlikeli',false),
 active
};
H['title-admin']={
 name:T('Unvanın adı. En fazla 200 karakter. Aynı ad (büyük/küçük harf ve fazla boşluk farkı yok sayılarak) ikinci kez eklenemez.','Proje Yöneticisi',true),
 group:T('Unvanın listelerde hangi başlık altında görüneceği. Yeni unvan eklerken grup seçmek zorunludur.',null,true),
 active:T('Pasif unvan yeni personele atanamaz; mevcut atamalar korunur. Kullanılan unvan silinemez, yalnızca pasifleştirilebilir veya birleştirilebilir.',null,false),
 vehicleUse:T('İşaretliyse bu unvana sahip personelin kartında “Araç kullanacak mı?” varsayılan olarak “Evet” olur. Personel kartında kişiye ayrıca seçim yapılırsa o seçim geçerlidir.',null,false)
};
H['family-hr']={
 fname:T('Aile bireyinin adı veya özel günün açıklaması. En fazla 100 karakter. Bu kayıt personelin Benim Sayfam alanında görünür; personel değiştiremez veya silemez.','Elif (kızı)',true),
 fkind:T('Özel günün türü. Doğum günleri ve yıl dönümleri her yıl aynı tarihte hatırlatılır.',null,true),
 fmonth:T('Özel günün ayı (1–12).','4',true),
 fday:T('Özel günün günü (1–31). Seçilen ayda olmayan gün kabul edilmez.','23',true)
};
H['vehicle-notice']={
 warn:T('Kurum aracı belgelerinin (ehliyet, SRC, psikoteknik) süresi dolmadan kaç gün önce ilk hatırlatmanın yapılacağı. 0–365 arası; varsayılan 30.','30',true),
 near:T('Süre yaklaşıyor hatırlatmasının kaç gün önce yapılacağı. İlk uyarıdan büyük olamaz; varsayılan 7.','7',true),
 expire:T('Süre dolumu bildiriminin kaç gün önce yapılacağı. 0 seçilirse süre dolduğu gün bildirilir; “süre yaklaşıyor” değerinden büyük olamaz.','0',true)
};
H['title-merge']={target:T('Birleştirilen unvana sahip tüm personel bu hedef unvana taşınır; aynı kişide iki kez görünmez. Birleştirilen unvan pasif olur ve geri alınamaz.',null,true)};
H['unit-type']={
 code:T('Türün sistem kodu. Yalnızca büyük harf, rakam ve alt çizgi içerebilir; en fazla 40 karakter. Oluşturulduktan sonra değiştirilemez.','KOORDINATORLUK',true),
 name:T('Türün görünen adı. En fazla 100 karakter.','Koordinatörlük',true),
 title:T('Bu türdeki birimlerin yöneticisine verilecek varsayılan görev adı. En fazla 100 karakter.','Koordinatör',true),
 order:T('Türlerin listedeki sırasını belirleyen 0–9999 arası sayı. Küçük sayı önce görünür.','60',true),
 active:T('Pasif türler yeni birimlere atanamaz; mevcut atamalar korunur.',null,false)
};
H.balance={
 carry:T('Önceki yıldan devreden izin günü sayısı. İK kayıtlarıyla doğrulanmış değer girilmelidir. 0 veya daha büyük.','5',true),
 earned:T('Bu yıl hak edilen izin günü sayısı.','14',true),
 used:T('Bugüne kadar kullanılan izin günü. Kullanılan ve harici bekleyen toplamı devreden + hak edilenden büyük olamaz.','3',true),
 pending:T('İK sistemi dışında bekleyen veya ayrılmış izin günü sayısı.','0',true),
 asOf:T('Bakiyenin İK tarafından doğrulandığı tarih. Gelecekte olamaz.',null,true),
 reference:T('Bakiyenin dayandığı İK kayıt referansı (belge/evrak numarası veya kaydın adı). En fazla 200 karakter.','İK-2026-0142',true)
};
H['leave-decision']={
 action:T('Talep üzerinde yapılacak işlem. Bekleyen talepler onaylanır veya reddedilir; onaylı talepler tamamlanır veya iptal edilir.',null,true),
 charged:T('İK tarafından doğrulanmış, bakiyeden düşülecek izin günü sayısı. Yalnızca onay işleminde istenir.','2',true)
};
const social={
 subject:T('Haberin veya takdirin ilişkilendirileceği aktif personel. Yalnızca personel hesapları listelenir.',null,true),
 title:T('Kısa başlık. En fazla 160 karakter.','Evlilik tebriği',true),
 message:T('Metin en fazla 1200 karakter olabilir. Aileye ait sağlık ve benzeri özel verileri gerekli izin olmadan yazmayın.',null,true)
};
H['life-news']={...social,
 category:T('Haberin türü. Listeden uygun olanı seçin.','Doğum günü',true),
 audience:T('Haberi kimlerin göreceğini belirler: yalnızca kendi birimi veya tüm personel.',null,true),
 starts:T('Haberin yayına girdiği ilk gün.',null,true),
 ends:T('Haberin yayında kalacağı son gün (bu gün dahil).',null,true)
};
H.recognition=social;

// İçerik yönetimi
const url=T('Resmî kaynağın tam https bağlantısı. Yalnızca izin verilen kurumsal alan adları kabul edilir (ör. denizfeneri.org.tr).','https://www.denizfeneri.org.tr/haber/ornek',true);
H['content-news']={
 title:T('Haberin başlığı. En fazla 180 karakter.','Ramazan yardım kampanyası başladı',true),
 body:T('Haberin kısa özeti. En fazla 600 karakter.',null,true),
 date:T('Haberin yayın tarihi. Gelecekte bir tarih girilemez.',null,true),
 url,
 image:T('Resmî haber fotoğrafının https adresi. Yalnızca kurumsal alan adı kabul edilir; fotoğraf yoksa boş bırakın.',null,false),
 active:T('İşaretliyse haber yayımlanır; işaretsizse kayıt pasif kalır ve gösterilmez.',null,false)
};
H['content-price']={
 title:T('Yardım projesinin adı. En fazla 180 karakter.','Su kuyusu',true),
 region:T('Projenin yürütüldüğü bölge. En fazla 100 karakter.','Afrika',true),
 unit:T('Bedelin ölçü birimi. En fazla 100 karakter.','Kuyu başına',true),
 kind:T('“listed” sabit bir tutar belirtir; “free” serbest tutar demektir ve tutar girilmez.',null,true),
 amount:T('Bedel tutarı. 0’dan büyük, en fazla iki ondalık basamaklı sayı. Serbest tutarda boş bırakılır.','1500.00',true),
 currency:T('Tutarın para birimi: TRY, USD veya EUR.',null,true),
 url,
 active:T('İşaretliyse bedel yayımlanır; işaretsizse kayıt pasif kalır.',null,false)
};
H['content-daily']={
 category:T('Mesajın türü: Özgün iyilik sözü, Ayet bilgisi veya Hadis bilgisi.',null,true),
 text:T('Günün mesajı metni. En fazla 1200 karakter.',null,true),
 source:T('Mesajın kaynağı. En fazla 200 karakter.','Kur’an-ı Kerim, Bakara 2:261',true),
 url:T('Kaynak bağlantısı. Yalnızca izin verilen kaynak sitelerinden (Diyanet, Sunnah.com) https adresi girilebilir; yoksa boş bırakın.',null,false),
 date:T('Mesajın belirli bir güne sabitlenmesi için tarih. Boş bırakılırsa mesaj genel havuza girer.',null,false),
 reviewed:T('Editoryal kontrolü yapılmış mesajlar yayınlanabilir. Onaylanmamış mesaj gösterilmez.',null,false),
 active:T('İşaretliyse mesaj yayımlanır; işaretsizse pasif kalır.',null,false)
};

// Şehir ve görseller
H.city={
 code:T('Şehrin kısa kodu: küçük harf, rakam ve tire; en fazla 40 karakter. Oluşturulduktan sonra değiştirilemez.','antalya',true),
 name:T('Şehrin görünen adı. En fazla 100 karakter.','Antalya',true),
 lat:T('Şehir merkezinin enlemi (-90 ile 90 arası, ondalıklı). Hava durumu için kullanılır.','36.8969',true),
 lon:T('Şehir merkezinin boylamı (-180 ile 180 arası, ondalıklı).','30.7133',true),
 interval:T('Slaytta her görselin kaç saniye görüneceği. 5–60 arası.','7',true),
 active:T('Pasif şehir Benim Sayfam ekranında seçilemez.',null,false)
};
H['city-photo']={
 title:T('Görselin başlığı. En fazla 120 karakter.',null,false),
 note:T('Görselle ilgili kısa açıklama. En fazla 250 karakter.',null,false),
 attribution:T('Fotoğrafın kaynağı ve kullanım hakkı bilgisi. Fotoğraf yüklenirken zorunludur. En fazla 300 karakter.','Fotoğraf: Kurum arşivi, kullanım izni mevcut',false),
 active:T('İşaretliyse görsel yayında gösterilir.',null,false),
 file:T('JPEG, PNG veya WebP biçiminde, en fazla 8 MB bir fotoğraf seçin.',null,false),
 light:T('Görselin hangi saatlerde gösterileceği: her zaman, gündüz veya gece.',null,false),
 condition:T('Görselin hangi hava koşulunda gösterileceği. “Tümü” her koşulda gösterir.',null,false)
};

// Takvim
H['calendar-entry']={
 kind:T('Kaydın türü: değişken dinî bayram, etkinlik veya kuruma özel gün. Dinî bayram kayıtlarına hedef kitle atanamaz.',null,true),
 title:T('Takvimde görünecek başlık. En fazla 180 karakter.','Personel toplantısı',true),
 starts:T('İlk gün. 2000–2100 arası bir tarih olmalıdır.',null,true),
 ends:T('Son gün (bu gün dahil). Başlangıçtan önce olamaz; en fazla 31 gün sürebilir.',null,true),
 source:T('Kaydın dayandığı kaynak veya doğrulama bilgisi. En fazla 500 karakter.','Diyanet takvimi',true),
 half_day:T('İşaretliyse kayıt yarım gün olarak işlenir; bu durumda başlangıç ve bitiş aynı gün olmalıdır.',null,false),
 active:T('İşaretliyse kayıt takvimde yayımlanır.',null,false),
 audience_subject:T('Kaydı yalnızca tek bir personele göstermek için personel seçin. Boş bırakılırsa kayıt herkese açıktır. Birim veya çoklu hedef ile birlikte kullanılamaz.',null,false),
 audience_unit:T('Kaydı yalnızca seçilen birimin personeline göstermek için birim seçin. Boş bırakılırsa kayıt herkese açıktır. Tek personel ile birlikte kullanılamaz.',null,false),
 include_descendants:T('İşaretliyse seçilen birimlerin alt birimlerindeki personel de hedefe dahil edilir.',null,false)
};
H['calendar-review']={
 year:T('Ramazan ayının başladığı yıl. 2000–2100 arası.','2027',true),
 source:T('Bayram tarihlerini doğruladığınız Diyanet kaynağının https adresi.',null,true),
 ramadan:T('Ramazan Bayramı’nın ilk günü.',null,true),
 sacrifice:T('Kurban Bayramı’nın ilk günü.',null,true),
 reviewed:T('Tarihleri kaynakla karşılaştırdığınızı ve paketin o yıldaki manuel dinî bayram kayıtlarının yerine geçeceğini onaylarsınız.',null,true)
};
H['calendar-candidates']={'candidate-year':T('Kaynak adaylarını görmek istediğiniz yıl. 2000–2100 arası.','2027',false)};

// Gelişim
const evidence=r=>T('Kaydın dayandığı belge veya doğrulama kaynağı. En fazla 300 karakter.','Eğitim sertifikası',r);
// A-30 / A-37: Eğitim ve Yetkinlik Yönetimi
H.training={
 training:T('Oturumun eğitimi. Katalogdan arayarak seçin; listede yoksa adı yazıp bir eğitim grubu seçerek ekleyebilirsiniz (herkes için listeye girer).','Deprem Farkındalığı',true),
 started:T('Eğitimin ilk günü. Kayıtlara başlangıç tarihi olarak yazılır.','02.11.2026',true),
 ended:T('Eğitimin son günü; bugünden ileri olamaz. Katılanların kaydında tamamlanma tarihi olur.','03.11.2026',true),
 hours:T('Eğitimin toplam süresi (saat). 0’dan büyük, en fazla 1000; kayda dakika olarak işlenir.','8',true),
 trainer:T('Eğitimi veren kişi veya kurum. En fazla 180 karakter.','AFAD Antalya İl Müdürlüğü',true),
 venueType:T('Eğitimin yüz yüze bir yerde mi yoksa çevrimiçi mi yapıldığı.',null,true),
 venue:T('Eğitimin yapıldığı yer veya çevrimiçi platform. Yer türü “Yer” ise zorunludur. En fazla 200 karakter.','Antalya Temsilciliği toplantı salonu',false),
 certificateGiven:T('İşaretlerseniz katılanlar için kişisel sertifika numarası girilebilir.',null,false),
 validityMonths:T('Sertifikanın geçerlilik süresi (ay, 1–600). Sertifika numarası girilen katılımcıların kaydında bitiş tarihinden itibaren hesaplanan son geçerlilik tarihi olur.','24',false),
 description:T('Oturumla ilgili serbest not. En fazla 1000 karakter.',null,false),
 personPick:T('Personeli ad, soyad, sicil numarası veya birime göre arayıp listeye tek tek ekler. Yalnız aktif personel eklenebilir; aynı kişi iki kez eklenmez.','Ayşe veya P3407001',false),
 unitPick:T('Seçilen birim veya konumdaki tüm aktif personeli listeye ekler. Eklenenleri listeden tek tek çıkarabilirsiniz.','Antalya Temsilciliği',false),
 unitSub:T('İşaretliyse seçilen birimin alt birimlerindeki personel de eklenir.',null,false),
 registryPaste:T('Sicil numaralarını (P + 7 rakam) satır, boşluk, virgül veya noktalı virgülle ayırarak yapıştırın. Bulunamayan ve pasif olanlar ayrıca gösterilir; tekrar eden numaralar bir kez sayılır.','P3407001\nP3407002',false),
 colAttendance:T('Katıldı: eğitimin tamamına katıldı. Kısmen katıldı: süreyi girin. Katılmadı: dosyasına kayıt açılmaz.',null,true),
 colHours:T('Kişinin katıldığı süre (saat). Boş bırakılırsa eğitimin tüm süresi sayılır; “Kısmen” için zorunludur ve eğitim süresini aşamaz.','5',false),
 colCert:T('Kişiye verilen sertifika numarası. Yalnız “Sertifika verildi” işaretliyse girilir; girilmezse kişide sertifika kaydı açılmaz.','SRT-2026-114',false),
 colScore:T('Varsa sınav veya değerlendirme puanı (0–100 tam sayı).','85',false),
 filterFrom:T('Seçilen tarih aralığıyla çakışan oturumları listeler. Boş bırakılabilir.',null,false),
 filterTo:T('Tarih aralığının sonu. Boş bırakılabilir.',null,false),
 filterTraining:T('Yalnız seçilen eğitimin oturumlarını gösterir.',null,false),
 filterUnit:T('Katılımcıları seçilen birimde (alt birimler dahil) bulunan oturumları ve raporu gösterir.',null,false),
 catQuery:T('Listeyi ad veya grup adına göre süzer. Büyük/küçük harf ayrımı yapılmaz.','deprem',false),
 catGroupFilter:T('Listeyi seçilen gruba göre sınırlar.',null,false)
};
H['training-catalog']={
 name:T('Katalogdaki ad. En fazla 180 karakter; büyük/küçük harf ve fazla boşluk farkı yok sayılır, aynı ad ikinci kez eklenemez. Yeniden adlandırma bağlı kayıtlara yansır.','Deprem Farkındalığı',true),
 group:T('Kalemin bağlı olduğu grup. Listelerde grup başlığı altında gösterilir; grup değişikliği kayıtları etkilemez.',null,true),
 target:T('Birleştirilen kalemin kayıtlarının taşınacağı, korunacak kalem. Birleştirme geri alınamaz.',null,true),
 active
};
H['development-learning']={
 title:T('Eğitimin adı. En fazla 180 karakter.',null,true),
 provider:T('Eğitimi veren kurum. En fazla 180 karakter.',null,true),
 status:T('Eğitimin durumu. Süre, sertifika ve tamamlanma alanları yalnızca “Tamamlandı” durumunda doldurulur.',null,true),
 started:T('Eğitimin başladığı tarih.',null,true),
 completed:T('Eğitimin tamamlandığı tarih. Yalnızca tamamlanan eğitimlerde zorunludur.',null,false),
 minutes:T('Tamamlanan eğitim süresi, dakika olarak (0–60000).','120',false),
 certificate_ref:T('Sertifika numarası veya referansı. En fazla 180 karakter.',null,false),
 expires:T('Sertifikanın son geçerlilik tarihi; süresiz ise boş bırakın.',null,false),
 evidence:evidence(false),
 active:T('İşaretli kayıtlar aktif sayılır.',null,false)
};
H['development-skill']={
 title:T('Değerlendirilen yetkinliğin adı. En fazla 180 karakter.','Proje yönetimi',true),
 level:T('Doğrulanan mevcut seviye, 1 ile 5 arasında.','3',true),
 target:T('Ulaşılması hedeflenen seviye, 1 ile 5 arasında.','4',true),
 assessed:T('Değerlendirmenin yapıldığı tarih.',null,true),
 evidence:evidence(true),
 active:T('İşaretli kayıtlar aktif sayılır.',null,false)
};
H.development={
 staff:T('Eğitim ve yetkinlik kayıtlarını görmek veya eklemek istediğiniz aktif personel.',null,true),
 filter:T('Bu sayfadaki kayıtları başlık, kurum veya duruma göre süzer.',null,false)
};

// Destek
H.support={
 status:T('Talepleri duruma göre süzer.',null,false),
 category:T('Talepleri kategoriye göre süzer.',null,false),
 search:T('Bu sayfadaki talepleri başlık, ad veya birime göre süzer.',null,false)
};
H['support-new']={
 category:T('Talebin hangi ekibi ilgilendirdiği: İnsan Kaynakları, Bilgi İşlem, İdari İşler veya Diğer.',null,true),
 priority:T('Talebin aciliyeti: Normal, Yüksek veya Acil. Yalnızca gerçekten acil durumlarda “Acil” seçin.',null,true),
 title:T('Talebi özetleyen kısa başlık. En fazla 180 karakter. Şifre, sağlık belgesi veya üçüncü kişi kimlik bilgisi yazmayın.','Yazıcıya erişemiyorum',true),
 description:T('Sorunu veya isteği ayrıntılı anlatın. En fazla 2000 karakter. Şifre, sağlık belgesi veya üçüncü kişi kimlik bilgisi yazmayın.',null,true)
};
H['support-action']={
 action:T('Talep üzerinde yapılacak işlem. Seçenekler talebin mevcut durumuna göre değişir.',null,true),
 message:T('İşlemle birlikte kaydedilecek mesaj. Mesaj, yanıt isteme, çözüm ve yeniden açma işlemlerinde zorunludur. En fazla 2000 karakter.',null,false),
 category:T('Yönlendirme sırasında talebin yeni kategorisi.',null,false),
 unitId:T('Talebi ele alacak birim. Seçilmezse birim atanmaz.',null,false),
 priority:T('Yönlendirme sırasında talebin yeni önceliği.',null,false)
};

// Geri bildirim
H.feedback={
 status:T('Geri bildirimleri duruma göre süzer.',null,false),
 category:T('Geri bildirimleri kategoriye göre süzer.',null,false),
 search:T('Bu sayfadaki kayıtları başlık veya ada göre süzer.',null,false)
};
H['feedback-new']={
 category:T('Geri bildiriminizin türü: öneri, beklenti, şikâyet veya diğer.',null,true),
 title:T('Konuyu özetleyen kısa başlık. En fazla 180 karakter.',null,true),
 message:T('Geri bildiriminizi açıkça yazın. En fazla 2000 karakter.',null,true),
 anonymous:T('İşaretlerseniz kimliğiniz yönetim ekranında gösterilmez. Metniniz sizi tanımlayabilir; oturum ve altyapı günlükleri nedeniyle mutlak anonimlik garanti edilmez.',null,false)
};
H['feedback-detail']={
 status:T('Geri bildirimin yeni durumu. Yalnızca izin verilen geçişler listelenir.',null,true),
 note:T('Değerlendirme veya iyileştirme notu. En fazla 2000 karakter.',null,true)
};
H['survey-new']={
 title:T('Anketin adı. En fazla 180 karakter.',null,true),
 startsOn:T('Anketin açılacağı tarih.',null,true),
 endsOn:T('Anketin kapanacağı tarih.',null,true),
 questions:T('Her satıra bir soru yazın; en fazla 10 soru. Tüm sorular 1–5 memnuniyet ölçeğiyle yanıtlanır. Yayınlanan anket değiştirilemez.',null,true)
};

// Saklama, izin, Benim Sayfam
H.retention={
 read:T('Okunmuş bildirimlerin silinmeden önce saklanacağı gün sayısı (31–3650). Bu ekran yalnızca önizleme yapar, veri silmez.','90',true),
 unread:T('Okunmamış bildirimlerin saklanacağı gün sayısı (31–3650).','180',true)
};
H['self-tasks']={
 to:T('Görevi kimin yapacağı. Kendinize ya da başka bir personele görev verebilirsiniz.',null,false),
 title:T('Yapılacak işin kısa adı. En fazla 160 karakter.','Aylık raporu hazırla',true),
 due:T('Görevin en geç biteceği gün. Boş bırakabilirsiniz.',null,false),
 priority:T('Görevin ne kadar ivedi olduğu.',null,true),
 description:T('Görevin ayrıntısı. En fazla 1000 karakter.',null,false),
 filter:T('Listede hangi görevlerin görüneceği.',null,false)
};
H['self-leave']={
 start:T('İznin ilk günü.',null,true),
 end:T('İznin son günü (bu gün dahil).',null,true),
 days:T('Talep ettiğiniz izin günü sayısı (0,5 – 366). Gün sayısı İK tarafından doğrulanır; talep oluşturmak izin onayı anlamına gelmez.','2',true)
};
H['home-settings']={celebrationDays:T('Özel gün geçtikten sonra kutlamanın kaç gün daha görüneceği (0–30).','3',true),calendarReminderDays:T('Takvim hatırlatmalarının kaç gün önceden gösterileceği (0–30).','3',true),
 celebrate:T('Doğum günü gibi özel günlerin kutlama kartı olarak gösterilmesini açar veya kapatır.',null,false),calendarReminders:T('Yaklaşan takvim kayıtları için hatırlatma gösterilmesini açar veya kapatır.',null,false),
 shareBirthday:T('Seçerseniz doğum gününüz çalışma arkadaşlarınızla paylaşılır.',null,false),shareService:T('Seçerseniz hizmet yıl dönümünüz çalışma arkadaşlarınızla paylaşılır.',null,false)};
for(const k of ['city','tenure','badge','leave','family','holidays','events','announcements','colleagues','recognition','aidPrices','development','feedback','support','inspiration'])H['home-settings'][k]=cardHelp;
H['home-family']={
 'Ad / açıklama':T('Özel günün kime veya neye ait olduğunu belirten ad veya kısa açıklama. En fazla 100 karakter.','Ayşe’nin doğum günü',true),
 'Tür':T('Özel günün türü: çocuk veya eş doğum günü, evlilik yıl dönümü, kendi doğum günüm veya diğer.',null,true),
 'Ay':T('Özel günün ayı, 1–12 arası sayı.','5',true),
 'Gün':T('Özel günün ayın kaçıncı günü olduğu, 1–31 arası sayı.','14',true)
};
H['home-news']={
 category:T('Haberin türü. Listeden uygun olanı seçin.',null,true),
 title:T('Haber başlığı. En fazla 160 karakter.',null,true),
 message:T('Haber metni. En fazla 1200 karakter. Üçüncü kişilere ait bilgiler için gerekli izne sahip olmalısınız.',null,true),
 audience:T('Haberi kimlerin göreceğini seçin: yalnızca kendi biriminiz veya tüm personel.',null,true),
 starts:T('Yayının başlayacağı gün.',null,true),
 ends:T('Yayının sona ereceği gün (bu gün dahil).',null,true),
 'Metnin paylaşımına onay veriyorum. İlgili diğer kişilerin gerekli izinleri vardır.':T('Haber İK onayına gönderilmeden önce metnin paylaşımını ve ilgili kişilerin izinlerini onaylamanız gerekir.',null,true)
};

H.releases={
 appVersion:T('Notun hangi uygulama sürümü için olduğu. Güncelleme kutusu yalnız çalışan sürüm bu sürümle aynıysa gösterilir. “Çalışan sürümü kullan” düğmesi şu an çalışan sürümü getirir.','2a7075e',true),
 title:T('Notun kısa başlığı. En fazla 200 karakter. Kullanıcılar bu başlığı Yenilikler listesinde görür.','Personel ve ortak ekran yenilikleri',true),
 kind:T('Maddenin türü: Yeni (yeni özellik), Güncellendi (var olan özellikte değişiklik) veya Düzeltildi (giderilen hata).',null,true),
 module:T('Maddeyi kimlerin göreceğini belirler. “Genel” herkese görünür; bir modül veya uygulama seçerseniz yalnız o alana erişimi olanlar görür. Yöneticiler tüm maddeleri görür.',null,true),
 text:T('Maddenin sade Türkçe açıklaması. En fazla 500 karakter. Teknik terim kullanmadan, kullanıcının ne değiştiğini anlayacağı şekilde yazın.','Form alanlarının yanındaki “?” düğmesi yardım gösterir.',true),
 publishAt:T('Notun kendiliğinden yayınlanacağı tarih ve saat (gelecekte olmalı). Zaman geldiğinde not duyurulur; yayınlamak hiçbir güncellemeyi kurmaz.',null,true)
};

// Portal yönetim merkezi
H['portal-user']={
 username:T('Kullanıcının giriş adı. Oluşturulduktan sonra değiştirilemez. En fazla 254 karakter.','ayse.yilmaz',true),
 firstName:T('Kullanıcının adı.',null,true),
 lastName:T('Kullanıcının soyadı.',null,true),
 email:T('Kullanıcının kurumsal e-posta adresi.','ayse.yilmaz@ornek.org.tr',true)
};
H['portal-activate']={password:T('Hesabı etkinleştirmek için geçici parola. En az 16 karakter olmalıdır; kullanıcıya güvenli bir kanalla iletin. İlk girişte değiştirmesi gerekir.',null,true)};

/* EXA-97 Paket 1: /personel ekranları */
H['personnel-list']={
 q:T('Listeyi ad, sicil numarası, unvan veya birim adına göre süzer. Büyük/küçük harf ayrımı yapılmaz.','Ayşe veya P3407001',false),
 title:T('Yalnız seçilen unvandaki kişileri gösterir. Parantezdeki sayı kişi sayısıdır.',null,false),
 unit:T('Yalnız seçilen birimdeki kişileri gösterir. Alt birimler de dahildir.',null,false),
 sub:T('Yalnız seçilen alt birimdeki kişileri gösterir.',null,false),
 city:T('Kişileri birimlerinin bağlı olduğu şehre göre süzer.',null,false),
 location:T('Genel Merkez, şube veya temsilciliğe göre süzer.',null,false),
 gender:T('Kartta girilmiş cinsiyet bilgisine göre süzer. Bilgisi girilmemiş kişiler seçimde görünmez.',null,false),
 sort:T('Listenin sırasını belirler: ada, işe giriş tarihine veya birime göre.',null,false)
};
H['personnel-person']={
 subject:T('Henüz personel kartı olmayan bir portal kullanıcısını seçin. Bu form yeni giriş hesabı açmaz.',null,true),
 first:T('Personelin adı. En fazla 100 karakter.','Ayşe',true),
 last:T('Personelin soyadı. En fazla 100 karakter.','Yılmaz',true),
 registry:T('P harfi ve 7 rakam. Birim seçince sistem öneri getirir. Kaydedilen numara başka kişiye verilemez.','P3407001',true),
 start:T('Kurumda işe başladığı gün. Gelecekteki bir tarih girilemez.',null,false),
 unit:T('Personelin çalıştığı birim. Yalnız etkin birimler seçilebilir.',null,false),
 titles:T('Personelin unvanları. Birden fazla unvan seçilebilir.','Müdür',false),
 hazard:T('İş yerinin tehlike sınıfı. Boş bırakırsanız birimin sınıfı kullanılır.',null,false),
 vehicle:T('Kurum aracı kullanıp kullanmayacağı. Boş bırakırsanız unvandaki ayar kullanılır.',null,false),
 active:T('İşareti kaldırırsanız kart pasif olur ve kişi "Ayrılan" listesinde görünür.',null,false)
};
H['personnel-detail']={
 birth_date:T('Doğum tarihi. Yaş ortalaması bu alandan hesaplanır.',null,false),
 gender:T('Panel ve liste filtresinde kullanılır.',null,false),
 nationality:T('Uyruğu. En fazla 60 karakter.','T.C.',false),
 birth_place:T('Doğduğu il veya ilçe. En fazla 100 karakter.','Ankara',false),
 marital_status:T('Medeni durumu. Bilinmiyorsa boş bırakın.',null,false),
 work_email:T('Kurumun verdiği e-posta adresi.','ayse.yilmaz@ornek.org.tr',false),
 extension:T('Kurum içi dahili numara. Yalnız rakam yazın.','1234',false),
 corporate_line:T('Kurumun verdiği telefon hattı.','0312 000 00 00',false),
 mobile:T('Kişisel cep telefonu.','0500 000 00 00',false),
 address:T('Güncel ev adresi. En fazla 400 karakter.',null,false),
 emergency_name:T('Acil durumda aranacak kişinin adı ve soyadı.',null,false),
 emergency_relation:T('Aranacak kişinin personele yakınlığı.','Eşi',false),
 emergency_phone:T('Acil durumda aranacak telefon.','0500 000 00 00',false),
 group_start:T('Grup içindeki ilk işe giriş tarihi. İşe giriş tarihinden farklıysa girin.',null,false),
 probation_end:T('Deneme süresinin son günü. Bu güne kadar kişi "Deneme" durumunda görünür.',null,false),
 contract_type:T('Sözleşmenin belirli veya belirsiz süreli olduğu.',null,false),
 contract_end:T('Yalnız belirli süreli sözleşmede girilir.',null,false),
 work_mode:T('Tam zamanlı veya kısmi zamanlı çalışma.',null,false),
 work_place:T('Ofiste, sahada veya her ikisinde çalışma.',null,false),
 leave_date:T('İşten ayrıldığı gün. İşe giriş tarihinden önce olamaz.',null,false),
 leave_reason:T('Ayrılış nedeni. Yalnız ayrılış tarihi varsa girilir. Sağlık bilgisi yazmayın.','İstifa',false)
};
H['personnel-movement']={
 kind:T('Terfi ve unvan değişikliğinde unvan, birim değişikliğinde birim değişmelidir.',null,true),
 effective:T('Değişikliğin geçerli olduğu gün. Bugünden ileri veya son hareketten önce olamaz.',null,true),
 unit:T('Hareketten sonraki birim. Birim değişmiyorsa olduğu gibi bırakın.',null,false),
 titles:T('Hareketten sonraki unvanlar. Unvan değişmiyorsa olduğu gibi bırakın.',null,false),
 reason:T('Değişikliğin nedeni. En fazla 300 karakter; geçmişte görünür.','Birim ihtiyacı',true),
 doc:T('Onay yazısının veya kararın numarası.','2026/15',false)
};
H['personnel-manager']={
 manager:T('Boş bırakırsanız amir birim ağacından hesaplanır. Kişi seçerseniz o kişi doğrudan amir olur.',null,false),
 starts:T('Elle atamanın geçerli olacağı ilk gün.',null,true),
 reason:T('Birim ağacından farklı bir amir seçilmesinin nedeni.','Proje görevlendirmesi')
};
H['personnel-experience']={
 title:T('Önceki iş yerindeki unvanı.','Uzman',true),
 company:T('Önceki iş yerinin adı.',null,true),
 sector:T('Firmanın çalıştığı sektör.','Lojistik',false),
 starts:T('Bu işe başladığı gün.',null,true),
 ends:T('Bu işten ayrıldığı gün. Başlangıçtan önce olamaz.',null,true)
};
H['personnel-photo']={
 file:T('JPEG veya PNG, en az 600 × 720 piksel. Konum ve cihaz bilgisi saklanmaz.',null,true),
 zoom:T('Fotoğrafı kırpma alanında büyütür.',null,false),
 vert:T('Fotoğrafı kırpma alanında yukarı veya aşağı kaydırır.',null,false)
};
H['personnel-duty']={
 name:T('Yetkinin ekranda görünen adı. En fazla 120 karakter.','Eğitim sorumlusu',true),
 scope:T('Kurum geneli veya tek bir birim için geçerli olduğu. Atama varken değişmez.',null,true),
 description:T('Yetkinin ne işe yaradığı. En fazla 300 karakter.',null,false),
 canView:T('Kayıtları görme. Her yetkide açıktır.',null,false),
 canEdit:T('Kayıtları değiştirme.',null,false),
 canApprove:T('Talepleri onaylama.',null,false),
 canClose:T('Kayıtları kapatma.',null,false),
 canDelete:T('Kayıtları silme.',null,false),
 delegable:T('Kişi izindeyken bu yetkinin vekiline geçebilmesi.',null,false),
 active:T('İşareti kaldırırsanız yetki yeni kişilere atanamaz.',null,false)
};
H['personnel-assign']={
 subject:T('Yetkinin verileceği çalışan.',null,true),
 duty:T('Verilecek yetki. Yalnız etkin yetkiler listelenir.',null,true),
 unit:T('Yetkinin geçerli olacağı birim.',null,true),
 starts:T('Yetkinin geçerli olacağı ilk gün.',null,true),
 ends:T('Son geçerli gün. Boş bırakırsanız süresizdir.',null,false),
 reason:T('Atamanın nedeni. En fazla 300 karakter.','Görevlendirme',true)
};
H['personnel-vehicle']={
 needLicense:T('Yetki hesabında ehliyet aranır. İşareti kaldırırsanız ehliyet durumu etkilemez.',null,false),
 licenseUntil:T('Ehliyetin son geçerli günü. Ehliyet sınıfı girildiyse zorunludur.',null,false),
 needSrc:T('Yetki hesabında SRC belgesi aranır.',null,false),
 needPsycho:T('Yetki hesabında psikoteknik belgesi aranır.',null,false),
 psychoDate:T('Psikoteknik testin yapıldığı gün.',null,false),
 psychoUntil:T('Psikoteknik belgesinin son geçerli günü.',null,false),
 psychoResult:T('Belgede yazan sonuç. Personelin kendi sayfasında gösterilmez.',null,false),
 manual:T('Normalde durum belgelerden hesaplanır. Elle seçerseniz hesap yerine sizin seçiminiz geçerli olur.',null,false),
 reason:T('Elle değişikliğin nedeni. Personel bu açıklamayı görür.','Geçici görevlendirme',false)
};

window.AIDEXA_FIELD_HELP=H;
})();
