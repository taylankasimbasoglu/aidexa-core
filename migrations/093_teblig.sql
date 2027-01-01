-- EXA-132 (A-43): Tebliğ hazırlama ve onay. Yalnız yeni tablo ekler; mevcut talimat ve okundu onayı kayıtlarına dokunmaz.
-- Onaylanan tebliğin içeriği, yayımlananın muhatap listesi değişmez; bunu uygulama kodundan ayrı olarak aşağıdaki tetikleyiciler de korur.
CREATE TABLE aidexa_people.teblig_tur (
  ad text PRIMARY KEY CHECK (length(ad) BETWEEN 1 AND 80),
  imza boolean NOT NULL,
  sira integer NOT NULL,
  version bigint NOT NULL DEFAULT 1,
  updated_by text, updated_at timestamptz NOT NULL DEFAULT now()
);
-- Konu kütüphanesi ve şablonlar
CREATE TABLE aidexa_people.teblig_hazir (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  cesit text NOT NULL CHECK (cesit IN ('konu','sablon')),
  kod text UNIQUE, alan text NOT NULL DEFAULT '',
  ad text NOT NULL CHECK (length(ad) BETWEEN 1 AND 200),
  tur text NOT NULL REFERENCES aidexa_people.teblig_tur(ad),
  metin text NOT NULL CHECK (length(metin) BETWEEN 1 AND 20000),
  aktif boolean NOT NULL DEFAULT true,
  version bigint NOT NULL DEFAULT 1,
  created_by text, updated_by text, updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX teblig_hazir_ad ON aidexa_people.teblig_hazir(cesit, lower(ad)) WHERE aktif;
CREATE TABLE aidexa_people.teblig_sayac (yil integer PRIMARY KEY, son integer NOT NULL CHECK (son > 0));
CREATE TABLE aidexa_people.teblig (
  id uuid PRIMARY KEY,
  no text CHECK (no ~ '^DFD-TBL-[0-9]{4}-[0-9]{4,}$'),
  revizyon integer NOT NULL DEFAULT 0 CHECK (revizyon >= 0),
  onceki uuid REFERENCES aidexa_people.teblig(id),
  durum text NOT NULL DEFAULT 'taslak' CHECK (durum IN ('taslak','onayda','duzeltme','iptal','planli','yayinda','geri_cekildi','yenilendi')),
  konu text NOT NULL CHECK (length(konu) BETWEEN 1 AND 200),
  tur text NOT NULL REFERENCES aidexa_people.teblig_tur(ad),
  oncelik text NOT NULL CHECK (oncelik IN ('Normal','Önemli','Acil')),
  metin text NOT NULL DEFAULT '' CHECK (length(metin) <= 20000),
  imza boolean NOT NULL,
  yururluk date, son_tarih date, yayin_gunu date,
  hedef jsonb NOT NULL,
  alan uuid[],                       -- hazırlayanın gönderebildiği birimler; NULL: bütün kurum
  hazirlayan text NOT NULL,
  onaylayan text, onay_at timestamptz, yayin_at timestamptz,
  gerekce text NOT NULL DEFAULT '',
  version bigint NOT NULL DEFAULT 1,
  created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT teblig_kendi_onayi CHECK (onaylayan IS NULL OR onaylayan <> hazirlayan),
  CONSTRAINT teblig_onaysiz_yayin CHECK ((durum IN ('planli','yayinda','geri_cekildi','yenilendi')) = (onay_at IS NOT NULL) AND (onay_at IS NULL) = (onaylayan IS NULL) AND (onay_at IS NULL OR no IS NOT NULL)),
  CONSTRAINT teblig_yayin CHECK (durum NOT IN ('yayinda','yenilendi') OR yayin_at IS NOT NULL),
  CONSTRAINT teblig_surum CHECK ((onceki IS NULL) = (revizyon = 0))
);
CREATE UNIQUE INDEX teblig_no ON aidexa_people.teblig(no, revizyon) WHERE onay_at IS NOT NULL;
CREATE UNIQUE INDEX teblig_tek_surum ON aidexa_people.teblig(onceki) WHERE durum NOT IN ('iptal','geri_cekildi');
CREATE INDEX teblig_plan ON aidexa_people.teblig(yayin_gunu) WHERE durum = 'planli';
-- Yayın anında dondurulan muhatap listesi; ad, unvan ve birim o günkü hâliyle yazılır.
CREATE TABLE aidexa_people.teblig_muhatap (
  teblig uuid NOT NULL REFERENCES aidexa_people.teblig(id),
  subject text NOT NULL,
  ad text NOT NULL, unvan text NOT NULL DEFAULT '', birim_id uuid, birim text NOT NULL DEFAULT '',
  PRIMARY KEY (teblig, subject)
);
CREATE INDEX teblig_muhatap_kisi ON aidexa_people.teblig_muhatap(subject);
CREATE TABLE aidexa_people.teblig_olay (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  teblig uuid NOT NULL REFERENCES aidexa_people.teblig(id),
  actor text, olay text NOT NULL, aciklama text NOT NULL DEFAULT '',
  at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX teblig_olay_teblig ON aidexa_people.teblig_olay(teblig, id);

CREATE FUNCTION aidexa_people.teblig_koru() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP = 'DELETE' THEN RAISE EXCEPTION 'Tebliğ kaydı silinmez'; END IF;
  IF OLD.onay_at IS NOT NULL AND (NEW.no, NEW.revizyon, NEW.onceki, NEW.konu, NEW.tur, NEW.oncelik, NEW.metin, NEW.imza, NEW.yururluk, NEW.son_tarih, NEW.yayin_gunu, NEW.hedef, NEW.alan, NEW.hazirlayan, NEW.onaylayan, NEW.onay_at)
     IS DISTINCT FROM (OLD.no, OLD.revizyon, OLD.onceki, OLD.konu, OLD.tur, OLD.oncelik, OLD.metin, OLD.imza, OLD.yururluk, OLD.son_tarih, OLD.yayin_gunu, OLD.hedef, OLD.alan, OLD.hazirlayan, OLD.onaylayan, OLD.onay_at)
  THEN RAISE EXCEPTION 'Onaylanan tebliğin içeriği değişmez'; END IF;
  IF OLD.yayin_at IS NOT NULL AND NEW.yayin_at IS DISTINCT FROM OLD.yayin_at THEN RAISE EXCEPTION 'Yayın zamanı değişmez'; END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER teblig_koru BEFORE UPDATE OR DELETE ON aidexa_people.teblig FOR EACH ROW EXECUTE FUNCTION aidexa_people.teblig_koru();
CREATE FUNCTION aidexa_people.teblig_muhatap_koru() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP <> 'INSERT' OR EXISTS (SELECT 1 FROM aidexa_people.teblig t WHERE t.id = NEW.teblig AND t.yayin_at IS NOT NULL) THEN RAISE EXCEPTION 'Muhatap listesi yayından sonra değişmez'; END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER teblig_muhatap_koru BEFORE INSERT OR UPDATE OR DELETE ON aidexa_people.teblig_muhatap FOR EACH ROW EXECUTE FUNCTION aidexa_people.teblig_muhatap_koru();

INSERT INTO aidexa_people.teblig_tur(ad,imza,sira) VALUES
('Acil Durum Talimatı',true,1),
('Araç Kullanım Talimatı',true,2),
('Bakım / Kullanım Talimatı',true,3),
('Bilgi Güvenliği Talimatı',true,4),
('Duyuru',false,5),
('Eğitim Bildirimi',false,6),
('Görev Talimatı',true,7),
('Güvenlik Bildirimi',true,8),
('İdari Bildirim',false,9),
('İş Sağlığı ve Güvenliği Bildirimi',true,10),
('Kalite / Uygulama Standardı',true,11),
('Prosedür Değişikliği',true,12),
('Süreç Değişikliği',true,13),
('Talimat',true,14),
('Tebliğ',true,15),
('Vardiya / Mesai Bildirimi',true,16),
('Yetki ve Sorumluluk Bildirimi',true,17);
INSERT INTO aidexa_people.teblig_hazir(cesit,ad,tur,metin) VALUES
('sablon','Vardiya değişikliği','Vardiya / Mesai Bildirimi','[Birim] vardiya saatleri [tarih] gününden başlayarak değişiyor.

Sabah vardiyası [saat] ile [saat] arasındadır. Akşam vardiyası [saat] ile [saat] arasındadır.

Soru ve değişiklik istekleri için birim amirinize başvurun.'),
('sablon','Eğitime çağrı','Eğitim Bildirimi','[Eğitim adı] eğitimi [tarih] günü [saat]’te [yer] adresinde yapılacaktır.

Katılım zorunludur. Katılamayacak olanlar en geç bir gün önce İnsan Kaynakları’na bildirir.');
INSERT INTO aidexa_people.teblig_hazir(cesit,kod,alan,ad,tur,metin) VALUES
('konu','YON-001','Yönetim','Kurum İçi Talimatlara Uyum','Talimat','Yönetim tarafından yayımlanan kurum içi talimatlar, yürürlük tarihi itibarıyla ilgili personel tarafından eksiksiz uygulanacaktır. Uygulamada tereddüt oluşması halinde işlem yapılmadan önce birim yöneticisinden açıklama alınacaktır.'),
('konu','YON-002','Yönetim','Yetki ve Sorumluluk Sınırları','Yetki ve Sorumluluk Bildirimi','Personel yalnız kendisine tanımlanan görev ve yetki sınırları içinde işlem yapacak; yetki aşımı gerektiren durumları ilgili yöneticiye iletecektir.'),
('konu','YON-003','Yönetim','Yönetici Onayı Gerektiren İşlemler','Prosedür Değişikliği','Yönetici onayı gerektiren işlemler, yazılı veya sistemsel onay tamamlanmadan sonuçlandırılmayacaktır.'),
('konu','YON-004','Yönetim','Kurum İçi Bilgi Akışı','Talimat','Görev, karar ve uygulamaya ilişkin önemli bilgiler ilgili birimlere zamanında aktarılacak; sözlü bildirime dayanılarak kritik işlem yapılmayacaktır.'),
('konu','YON-005','Yönetim','Toplantı Kararlarının Uygulanması','Talimat','Toplantıda alınan kararlar ilgili sorumlular tarafından belirtilen süre ve kapsamda uygulanacak, tamamlanma durumu yönetime bildirilecektir.'),
('konu','YON-006','Yönetim','Kurum Temsil ve Davranış Standardı','İdari Bildirim','Kurum içinde ve kurum adına yürütülen dış faaliyetlerde kurumsal temsil, nezaket ve görev sorumluluğuna uygun davranılacaktır.'),
('konu','YON-007','Yönetim','Resmî Yazışma ve Bildirim Disiplini','Talimat','Kurum adına yapılan resmî yazışmalar yalnız yetkilendirilmiş kanallar ve kurumsal hesaplar üzerinden yürütülecektir.'),
('konu','YON-008','Yönetim','Görev Devir Teslimi','Görev Talimatı','Görev değişikliği, izin veya ayrılış durumunda devam eden işler, evraklar, anahtarlar ve sorumluluklar kayıtlı şekilde ilgili personele devredilecektir.'),
('konu','YON-009','Yönetim','Kritik Olayların Yönetime Bildirilmesi','Acil Durum Talimatı','Kurum faaliyetlerini, personeli, yararlanıcıları veya kurumsal itibarı etkileyebilecek kritik olaylar gecikmeksizin yönetime bildirilecektir.'),
('konu','YON-010','Yönetim','Kurum Anahtar ve Erişim Yetkileri','Güvenlik Bildirimi','Kurum anahtarı, kartı ve erişim yetkileri yalnız yetkili personel tarafından kullanılacak; devir, kayıp veya yetki değişikliği derhal yönetime bildirilecektir.'),
('konu','YH-001','Yardım Hizmetleri','Yardım Kararına Uygun Teslim','Talimat','Yararlanıcıya yalnız onaylanmış yardım kararı kapsamındaki ürün veya hizmet teslim edilecek; karar dışı teslim yapılmayacaktır.'),
('konu','YH-002','Yardım Hizmetleri','Yardım Dosyası Bilgilerinin Güncellenmesi','Görev Talimatı','Aile ile yapılan görüşmelerde öğrenilen güncel sosyal ve ekonomik bilgiler yardım dosyasına işlenecek; önemli değişiklikler değerlendirme için ilgili sorumluya bildirilecektir.'),
('konu','YH-003','Yardım Hizmetleri','Görüşmelerin Sisteme Kaydedilmesi','Görev Talimatı','Yararlanıcıyla yapılan anlamlı görüşmeler, talep ve ihtiyaç bildirimleri ilgili sistemin görüşmeler bölümüne zamanında ve açıklayıcı şekilde kaydedilecektir.'),
('konu','YH-004','Yardım Hizmetleri','Başvuru Evraklarının Kontrolü','Talimat','Başvuru değerlendirilmeden önce zorunlu belgeler güncellik, okunabilirlik ve başvuru sahibiyle uyum açısından kontrol edilecektir.'),
('konu','YH-005','Yardım Hizmetleri','Eksik Evrak Bildirimi','İdari Bildirim','Eksik veya hatalı belge tespit edildiğinde başvuru sahibine eksik evrak, teslim yöntemi ve varsa son tarih açık şekilde bildirilecektir.'),
('konu','YH-006','Yardım Hizmetleri','Yararlanıcı Mahremiyeti','Bilgi Güvenliği Talimatı','Yararlanıcılara ait kişisel, ailevi, ekonomik ve sağlıkla ilgili hassas bilgiler görev gereği erişim dışında paylaşılmayacak; belgeler açık alanda bırakılmayacaktır.'),
('konu','YH-007','Yardım Hizmetleri','Randevu Süreçlerine Uyum','Talimat','Yardım, görüşme veya mağaza randevuları sistemdeki kayıt ve saatlere uygun yürütülecek; değişiklikler ilgili personele ve yararlanıcıya zamanında bildirilecektir.'),
('konu','YH-008','Yardım Hizmetleri','Yardım Teslim Kaydının Tamamlanması','Görev Talimatı','Gerçekleşen her yardım teslimi aynı iş günü içinde ilgili kayıt sistemine işlenecek; teslim belgesi veya gerekli kanıt kayda bağlanacaktır.'),
('konu','YH-009','Yardım Hizmetleri','Şüpheli Durumların Bildirilmesi','Güvenlik Bildirimi','Başvuru, belge, beyan veya yardım kullanımıyla ilgili şüpheli bir durum tespit edildiğinde personel tek başına karar vermeyecek; durumu ilgili yöneticiye kayıtlı şekilde bildirecektir.'),
('konu','YH-010','Yardım Hizmetleri','Yardım Kararı Değişiklikleri','Prosedür Değişikliği','Mevcut yardım kararı personel tarafından sözlü taleple değiştirilmeyecek; değişiklikler yalnız yetkili değerlendirme ve onay sürecinden sonra uygulanacaktır.'),
('konu','YH-011','Yardım Hizmetleri','Dosya Kapatma İşlemleri','Talimat','Yardım dosyası kapatılmadan önce açık yardım, randevu, belge, görüşme ve karar kayıtları kontrol edilecek; kapanış gerekçesi kayda yazılacaktır.'),
('konu','YH-012','Yardım Hizmetleri','Hane Bilgilerinin Doğrulanması','Talimat','Hane kişi sayısı, medeni durum, çocuk bilgileri, adres ve gelir gibi değerlendirmeyi etkileyen temel bilgiler mevcut belgeler ve görüşme kayıtlarıyla karşılaştırılarak güncellenecektir.'),
('konu','YH-013','Yardım Hizmetleri','Yararlanıcı İletişim Bilgileri','Talimat','Telefon, e-posta ve adres değişiklikleri doğrulandıktan sonra sistemde güncellenecek; eski bilgi üzerinden kritik bildirim yapılmayacaktır.'),
('konu','YH-014','Yardım Hizmetleri','Ayni Yardım Uygunluk Kontrolü','Talimat','Ayni yardım tesliminden önce ürünün yardım kararına, hane ihtiyacına ve kayıtlı teslim hakkına uygunluğu kontrol edilecektir.'),
('konu','YH-015','Yardım Hizmetleri','Nakdî Yardım Bilgilerinin Kontrolü','Talimat','Nakdî yardım öncesinde hak sahipliği, IBAN sahibi ve karar bilgileri kontrol edilecek; uyuşmazlıklar giderilmeden ödeme sürecine geçilmeyecektir.'),
('konu','YH-016','Yardım Hizmetleri','Vasilik ve Yetki Belgelerinin Kontrolü','Talimat','Başvuru veya teslim işlemi başkası adına yürütülüyorsa gerekli vasilik, vekâlet veya temsil belgesi kontrol edilmeden işlem tamamlanmayacaktır.'),
('konu','YH-017','Yardım Hizmetleri','Yetim/Çocuk Dosyalarında Belge Kontrolü','Talimat','Yetim veya çocuk temelli yardımlarda çocuk kimlik bilgileri ile ebeveyn, vasi ve ölüm durumunu gösteren gerekli belgeler dosyada doğrulanacaktır.'),
('konu','YH-018','Yardım Hizmetleri','Yardım Komisyonu Kararlarına Uyum','Talimat','Yardım Komisyonu tarafından alınan kararlar kapsam, süre, miktar ve özel şartlarıyla birlikte uygulanacak; personel kararı kendi inisiyatifiyle genişletmeyecektir.'),
('konu','LOJ-001','Lojistik','Ara Depo Düzeninin Korunması','Talimat','Ara deponun düzeni sürekli muhafaza edilecek; ürünler belirlenen raf ve alan planına göre yerleştirilecek, geçiş yolları kapatılmayacaktır.'),
('konu','LOJ-002','Lojistik','Raf Yerleşim Planına Uyum','Talimat','Depo ve stok alanlarındaki malzemeler önceden belirlenen raf planına uygun yerleştirilecek; izinsiz yer değişikliği yapılmayacaktır.'),
('konu','LOJ-003','Lojistik','Ürün Giriş Kayıtları','Görev Talimatı','Depoya giren ürünler miktar, tür, tarih ve teslim kaynağı bilgileriyle kayıt altına alınmadan stok alanına alınmayacaktır.'),
('konu','LOJ-004','Lojistik','Ürün Çıkış Kayıtları','Görev Talimatı','Depodan çıkan ürünler ilgili teslim veya sevk kaydıyla eşleştirilecek; kayıtsız ürün çıkışı yapılmayacaktır.'),
('konu','LOJ-005','Lojistik','Stok Sayım ve Mutabakat','Talimat','Planlanan stok sayımlarında fiziksel miktar ile sistem kayıtları karşılaştırılacak; farklar gerekçesiyle birlikte yönetime bildirilecektir.'),
('konu','LOJ-006','Lojistik','Sarf Malzemelerinin Muhafazası','Talimat','Sarf malzemeleri belirlenen alanlarda düzenli ve kontrollü tutulacak; gereksiz tüketim ve kayıp oluşmasını önleyecek şekilde takip edilecektir.'),
('konu','LOJ-007','Lojistik','Lojistik Demirbaşlarının Bakımı','Bakım / Kullanım Talimatı','Lojistik faaliyetlerinde kullanılan demirbaşların temizlik, bakım ve çalışırlık kontrolleri düzenli yapılacak; arızalar gecikmeden bildirilecektir.'),
('konu','LOJ-008','Lojistik','Yükleme ve Boşaltma Güvenliği','İş Sağlığı ve Güvenliği Bildirimi','Yükleme ve boşaltma sırasında uygun taşıma ekipmanı kullanılacak; taşıma kapasitesi aşılmayacak ve personel güvenli çalışma kurallarına uyacaktır.'),
('konu','LOJ-009','Lojistik','Hasarlı Ürün Ayrıştırma','Talimat','Hasarlı, kullanıma uygun olmayan veya şüpheli ürünler sağlam stoktan ayrılacak, işaretlenecek ve yönetici onayı olmadan teslim edilmeyecektir.'),
('konu','LOJ-010','Lojistik','Son Kullanma Tarihi Kontrolü','Talimat','Son kullanma tarihi bulunan ürünler düzenli kontrol edilecek; süresi yaklaşan ürünler uygun dağıtım planına alınacak, süresi geçenler teslim edilmeyecektir.'),
('konu','LOJ-011','Lojistik','Depo Anahtar ve Erişim Kontrolü','Güvenlik Bildirimi','Depo alanlarına yalnız yetkilendirilmiş personel erişecek; anahtar veya erişim kartı yetkisiz kişilere verilmeyecektir.'),
('konu','LOJ-012','Lojistik','Sevkiyat Teslim Kontrolü','Talimat','Sevkiyat tesliminde miktar, ürün türü ve teslim belgesi karşılaştırılacak; fark veya hasar tutanakla kayıt altına alınacaktır.'),
('konu','MAG-001','Mağaza','Mağaza Düzeninin Korunması','Talimat','Mağaza içindeki ürün, raf ve geçiş düzeni sürekli korunacak; çalışma sonunda alan düzenli ve teslimata hazır bırakılacaktır.'),
('konu','MAG-002','Mağaza','Mağaza Raf Planına Uyum','Talimat','Ürünler kendileri için belirlenen raf ve kategori alanlarına yerleştirilecek; raf planı yönetici bilgisi dışında değiştirilmeyecektir.'),
('konu','MAG-003','Mağaza','Yardım Kararı Dışında Ürün Verilmemesi','Talimat','Yararlanıcıya yalnız sistemde veya dosyada onaylanmış yardım kararı kapsamındaki ürünler verilecek; karar dışı ürün teslim edilmeyecektir.'),
('konu','MAG-004','Mağaza','Mağaza Teslim Kayıtları','Görev Talimatı','Mağazadan yapılan her yardım teslimi ilgili yararlanıcı ve yardım kararıyla eşleştirilerek kayıt altına alınacaktır.'),
('konu','MAG-005','Mağaza','Mağaza Açılış Kontrolü','Talimat','Mağaza açılışında raf, stok, güvenlik, temizlik ve çalışma alanları kontrol edilecek; uygunsuzluklar hizmet başlamadan giderilecektir.'),
('konu','MAG-006','Mağaza','Mağaza Kapanış Kontrolü','Talimat','Gün sonunda teslim kayıtları, açık alanlar, elektronik cihazlar, kapı ve güvenlik kontrolleri tamamlanmadan mağaza kapatılmayacaktır.'),
('konu','MAG-007','Mağaza','Hırsızlık ve Şüpheli Durum Takibi','Güvenlik Bildirimi','Mağaza içinde şüpheli davranışlar dikkatle takip edilecek; personel riskli müdahalede bulunmadan durumu sorumlu yöneticiye bildirecektir.'),
('konu','MAG-008','Mağaza','Yararlanıcılarla İletişim Standardı','İdari Bildirim','Yararlanıcılarla iletişimde saygılı, açıklayıcı ve eşit davranılacak; yardım kararı veya süreç hakkında yetki dışı taahhütte bulunulmayacaktır.'),
('konu','MAG-009','Mağaza','Ürün İade ve Değişim İşlemleri','Prosedür Değişikliği','İade veya değişim talepleri belirlenen kayıt ve onay sürecine göre yürütülecek; kayıtsız ürün değişimi yapılmayacaktır.'),
('konu','MAG-010','Mağaza','Asansör Kullanım Talimatı','İş Sağlığı ve Güvenliği Bildirimi','Asansör yalnız belirlenen kapasite ve kullanım kurallarına uygun kullanılacak; arıza halinde kullanım durdurularak teknik sorumluya bilgi verilecektir.'),
('konu','MAG-011','Mağaza','Mağaza Temizlik ve Hijyen','Talimat','Mağaza, deneme ve teslim alanlarının günlük temizliği takip edilecek; ürünleri kirletecek veya zarar verecek koşullar giderilecektir.'),
('konu','MAG-012','Mağaza','Çocukların Mağaza İçinde Güvenliği','Güvenlik Bildirimi','Çocuklu ailelerin mağaza kullanımı sırasında riskli alanlara erişim engellenecek; personel güvenlik açısından gerekli yönlendirmeyi yapacaktır.'),
('konu','IK-001','İnsan ve Organizasyon','Mesai Başlangıç ve Bitiş Saatleri','İdari Bildirim','Personel belirlenen çalışma başlangıç ve bitiş saatlerine uyacak; gecikme veya erken ayrılma durumu ilgili yöneticiye önceden bildirilecektir.'),
('konu','IK-002','İnsan ve Organizasyon','İzin ve Rapor Bildirimi','Talimat','İzin ve sağlık raporu durumları kurum prosedüründeki süre ve yöntemle ilgili yöneticiye ve personel sorumlusuna bildirilecektir.'),
('konu','IK-003','İnsan ve Organizasyon','Görev Yeri Değişikliği','Görev Talimatı','Geçici veya sürekli görev yeri değişiklikleri yönetici onayıyla uygulanacak; ilgili iş ve malzeme devirleri tamamlanacaktır.'),
('konu','IK-004','İnsan ve Organizasyon','Kurum Telefonu Kullanımı','Bakım / Kullanım Talimatı','Kurum telefonu görev amaçlı, ölçülü ve güvenli şekilde kullanılacak; cihaz veya hat üçüncü kişilere kullandırılmayacaktır.'),
('konu','IK-005','İnsan ve Organizasyon','Kurumsal E-posta Kullanımı','Bilgi Güvenliği Talimatı','Kurumsal e-posta hesapları görev amaçlı kullanılacak; şifre paylaşılmayacak ve şüpheli bağlantı veya ekler açılmayacaktır.'),
('konu','IK-006','İnsan ve Organizasyon','Çalışma Alanı Düzeni','Talimat','Personel kendi çalışma alanını düzenli tutacak; evraklar, kişisel veriler ve kurum ekipmanları güvenli biçimde muhafaza edilecektir.'),
('konu','IK-007','İnsan ve Organizasyon','Toplantı ve Eğitim Katılımı','Eğitim Bildirimi','Görev kapsamında planlanan toplantı ve eğitimlere zamanında katılım sağlanacak; katılamama durumu önceden yöneticiye bildirilecektir.'),
('konu','IK-008','İnsan ve Organizasyon','Kurum Kıyafet ve Temsil Standardı','İdari Bildirim','Personel görev ve çalışma ortamına uygun, temiz ve kurumsal temsili destekleyen kıyafet ve davranış standardına uyacaktır.'),
('konu','IK-009','İnsan ve Organizasyon','Personel Bilgilerinin Güncelliği','Talimat','İletişim, adres, banka veya acil durumda aranacak kişi gibi kurum kayıtlarını etkileyen değişiklikler ilgili birime zamanında bildirilecektir.'),
('konu','IK-010','İnsan ve Organizasyon','Görev Devir Teslim Tutanağı','Görev Talimatı','Uzun süreli izin, görev değişikliği veya işten ayrılışta devam eden işler ve zimmetler devir teslim kaydıyla teslim edilecektir.'),
('konu','IK-011','İnsan ve Organizasyon','Personel Kimlik ve Kart Kullanımı','Güvenlik Bildirimi','Kurum kimlik veya erişim kartları yalnız kart sahibince kullanılacak; kayıp halinde derhal bildirim yapılacaktır.'),
('konu','IK-012','İnsan ve Organizasyon','Kurum İçi İletişim ve Üslup','İdari Bildirim','Kurum içi iletişimde saygılı ve görev odaklı bir dil kullanılacak; uyuşmazlıklar çalışma düzenini bozacak şekilde kişiselleştirilmeyecektir.'),
('konu','ISG-001','İSG','Kişisel Koruyucu Donanım Kullanımı','İş Sağlığı ve Güvenliği Bildirimi','Risk değerlendirmesi gerektiren işlerde belirlenen kişisel koruyucu donanımlar eksiksiz kullanılacak; hasarlı ekipman değiştirilmeden işe devam edilmeyecektir.'),
('konu','ISG-002','İSG','Yangın Güvenliği','Acil Durum Talimatı','Yangın ekipmanlarının önü kapatılmayacak; yangın belirtisinde alarm, tahliye ve bildirim prosedürü uygulanacaktır.'),
('konu','ISG-003','İSG','Acil Çıkışların Açık Tutulması','Güvenlik Bildirimi','Acil çıkış kapıları, koridorlar ve tahliye yolları hiçbir malzeme ile kapatılmayacak veya daraltılmayacaktır.'),
('konu','ISG-004','İSG','Elektrik Güvenliği','İş Sağlığı ve Güvenliği Bildirimi','Hasarlı priz, kablo veya elektrikli cihaz kullanılmayacak; arıza tespitinde enerji kesilerek teknik sorumluya bildirim yapılacaktır.'),
('konu','ISG-005','İSG','Merdiven Kullanımı','İş Sağlığı ve Güvenliği Bildirimi','Portatif merdivenler sağlam zeminde ve kullanım amacına uygun kullanılacak; uygunsuz yükselti araçları kullanılmayacaktır.'),
('konu','ISG-006','İSG','Yük Kaldırma ve Taşıma','İş Sağlığı ve Güvenliği Bildirimi','Ağır veya hacimli yükler uygun teknik ve ekipmanla taşınacak; personel tek başına güvenli kaldırma sınırını aşmayacaktır.'),
('konu','ISG-007','İSG','İş Kazası Bildirimi','Acil Durum Talimatı','İş kazası veya yaralanma halinde gerekli ilk yardım ve acil bildirim işlemleri gecikmeden yapılacak; olay kaydı oluşturulacaktır.'),
('konu','ISG-008','İSG','Ramak Kala Olay Bildirimi','İş Sağlığı ve Güvenliği Bildirimi','Yaralanma veya hasar oluşmadan atlatılan tehlikeli olaylar da ramak kala olarak kayıt altına alınacak ve İSG sorumlusuna bildirilecektir.'),
('konu','ISG-009','İSG','Tahliye ve Toplanma Alanı','Acil Durum Talimatı','Tahliye halinde personel belirlenen güzergâhı kullanacak ve toplanma alanında yoklama tamamlanmadan alanı terk etmeyecektir.'),
('konu','ISG-010','İSG','Depo İstif Güvenliği','İş Sağlığı ve Güvenliği Bildirimi','Depolanan malzemeler devrilme veya düşme riski oluşturmayacak şekilde istiflenecek; raf taşıma kapasitesi aşılmayacaktır.'),
('konu','MAL-001','Mali İşler / Muhasebe','Harcama Belgesi Teslimi','Talimat','Kurum adına yapılan harcamalara ait fatura, fiş ve destekleyici belgeler eksiksiz olarak belirlenen süre içinde mali işler birimine teslim edilecektir.'),
('konu','MAL-002','Mali İşler / Muhasebe','İş Avansı Kullanımı','Talimat','İş avansı yalnız onaylanan amaç için kullanılacak; harcama belgeleri ve kullanılmayan bakiye süresi içinde kapatılacaktır.'),
('konu','MAL-003','Mali İşler / Muhasebe','Yetkisiz Ödeme Yapılmaması','Yetki ve Sorumluluk Bildirimi','Yetkili onay veya gerekli mali belge olmadan ödeme, para çıkışı ya da ödeme taahhüdü yapılmayacaktır.'),
('konu','MAL-004','Mali İşler / Muhasebe','Kasa İşlemleri','Talimat','Kasa giriş ve çıkışları belgeye dayalı olarak aynı gün kaydedilecek; fiziksel kasa ile kayıtlar düzenli olarak karşılaştırılacaktır.'),
('konu','MAL-005','Mali İşler / Muhasebe','Fatura ve Fiş Kontrolü','Talimat','Fatura ve fişler tarih, tutar, kurum bilgisi ve harcama amacı yönünden kontrol edilmeden muhasebe sürecine alınmayacaktır.'),
('konu','MAL-006','Mali İşler / Muhasebe','Bağış Makbuzlarının Muhafazası','Talimat','Bağış makbuzları seri ve kayıt bütünlüğü korunarak muhafaza edilecek; kayıp veya sıra bozukluğu derhal bildirilecektir.'),
('konu','MAL-007','Mali İşler / Muhasebe','Banka ve IBAN Bilgisi Kontrolü','Talimat','Ödeme öncesinde hesap sahibi, IBAN ve ödeme kararındaki kişi veya kurum bilgileri karşılaştırılacak; uyumsuzluk giderilmeden ödeme yapılmayacaktır.'),
('konu','MAL-008','Mali İşler / Muhasebe','Mali Belgelerin Gizliliği','Bilgi Güvenliği Talimatı','Banka, ödeme, bağış ve finansal kayıtlar görev gereği erişim dışında paylaşılmayacak; belgeler güvenli ortamda saklanacaktır.'),
('konu','BAG-001','Bağışçı İlişkileri','Bağış Kabul Kuralları','Talimat','Bağışlar kurumun bağış kabul politikası ve yetkili kanalları doğrultusunda alınacak; kayıt dışı bağış kabul edilmeyecektir.'),
('konu','BAG-002','Bağışçı İlişkileri','Şartlı Bağışların Kullanımı','Talimat','Şartlı bağışlar bağışçının belirtilen amacı ve kurumun kabul ettiği şartlar dışında kullanılamayacaktır.'),
('konu','BAG-003','Bağışçı İlişkileri','Bağışçı Verilerinin Gizliliği','Bilgi Güvenliği Talimatı','Bağışçıların kimlik, iletişim ve bağış bilgileri görev gereği erişim dışında paylaşılmayacak ve üçüncü kişilere aktarılmayacaktır.'),
('konu','BAG-004','Bağışçı İlişkileri','Bağış Makbuzu Düzeni','Talimat','Bağış makbuzları mevzuata ve kurum prosedürüne uygun düzenlenecek; iptal ve düzeltmeler kayıtlı şekilde yürütülecektir.'),
('konu','BAG-005','Bağışçı İlişkileri','Ayni Bağış Teslim Alma','Talimat','Ayni bağışlar tür, miktar, durum ve bağışçı bilgileriyle kayıt altına alınacak; teslim belgesi düzenlenecektir.'),
('konu','BAG-006','Bağışçı İlişkileri','Bağışçı İletişim Standardı','İdari Bildirim','Bağışçılara yapılan bilgilendirmeler doğru, saygılı ve kurum politikalarına uygun olacak; yetki dışı taahhütte bulunulmayacaktır.'),
('konu','BAG-007','Bağışçı İlişkileri','Bağış Kayıtlarının Sisteme İşlenmesi','Görev Talimatı','Gerçekleşen bağışlar uygun bağışçı ve kampanya kayıtlarıyla eşleştirilerek gecikmeden sisteme işlenecektir.'),
('konu','BAG-008','Bağışçı İlişkileri','Bağış İade Süreci','Prosedür Değişikliği','Bağış iade talepleri yetkili yönetici ve mali işler onayı olmadan sonuçlandırılmayacak; gerekçe ve işlem kayıt altına alınacaktır.'),
('konu','GON-001','Gönüllü Yönetimi','Gönüllü Görev Sınırları','Yetki ve Sorumluluk Bildirimi','Gönüllüler yalnız kendilerine tanımlanan görevleri yerine getirecek; personel yetkisi gerektiren işlemleri yapmayacaktır.'),
('konu','GON-002','Gönüllü Yönetimi','Gönüllü Gizlilik Kuralları','Bilgi Güvenliği Talimatı','Gönüllüler faaliyet sırasında eriştikleri yararlanıcı, bağışçı ve kurum bilgilerini görev dışında paylaşmayacaktır.'),
('konu','GON-003','Gönüllü Yönetimi','Gönüllü Katılım ve Yoklama','Talimat','Planlanan gönüllü faaliyetlerinde katılım ve görev başlangıç/bitiş bilgileri kayıt altına alınacaktır.'),
('konu','GON-004','Gönüllü Yönetimi','Gönüllü Eğitim Zorunluluğu','Eğitim Bildirimi','Görev için gerekli oryantasyon veya güvenlik eğitimi tamamlanmadan gönüllü ilgili faaliyette görevlendirilmeyecektir.'),
('konu','GON-005','Gönüllü Yönetimi','Gönüllü Ekipman Teslimi','Bakım / Kullanım Talimatı','Gönüllülere teslim edilen ekipmanlar zimmet veya teslim kaydıyla verilecek ve faaliyet sonunda kontrol edilerek geri alınacaktır.'),
('konu','GON-006','Gönüllü Yönetimi','Gönüllü Kurumsal Temsil','İdari Bildirim','Gönüllüler kurum adına faaliyet yürütürken kurumsal temsil, iletişim ve görsel paylaşım kurallarına uyacaktır.'),
('konu','BT-001','Bilgi Teknolojileri','Şifre Paylaşılmaması','Bilgi Güvenliği Talimatı','Kullanıcı adı ve şifreler kişiye özeldir; başka personelle veya üçüncü kişilerle paylaşılmayacaktır.'),
('konu','BT-002','Bilgi Teknolojileri','Ekran Kilidi Kullanımı','Bilgi Güvenliği Talimatı','Personel çalışma alanından ayrılırken bilgisayar ve mobil cihaz ekranını kilitleyecek; açık oturum başıboş bırakılmayacaktır.'),
('konu','BT-003','Bilgi Teknolojileri','Şüpheli E-posta ve Bağlantılar','Bilgi Güvenliği Talimatı','Kaynağı bilinmeyen veya şüpheli e-posta ekleri ve bağlantıları açılmayacak; şüpheli mesajlar bilgi teknolojileri sorumlusuna bildirilecektir.'),
('konu','BT-004','Bilgi Teknolojileri','Harici Bellek Kullanımı','Bilgi Güvenliği Talimatı','USB ve harici depolama araçları yalnız yetkilendirilmiş ve güvenli cihazlarda kullanılacak; kurumsal veriler izinsiz kopyalanmayacaktır.'),
('konu','BT-005','Bilgi Teknolojileri','Yetkisiz Yazılım Kurulumu','Bilgi Güvenliği Talimatı','Kurum cihazlarına yetki ve ihtiyaç onayı olmadan yazılım, eklenti veya uygulama kurulmayacaktır.'),
('konu','BT-006','Bilgi Teknolojileri','Kişisel Verilerin Dijital Paylaşımı','Bilgi Güvenliği Talimatı','Kişisel ve hassas veriler yalnız yetkili kurumsal kanallardan ve görev gereği paylaşılacak; kişisel mesajlaşma hesaplarına aktarılmayacaktır.'),
('konu','BT-007','Bilgi Teknolojileri','Dosya Yedekleme','Talimat','Kritik kurumsal dosyalar belirlenen ortak veya yedekli depolama alanlarında tutulacak; yalnız yerel cihazda tek kopya bırakılmayacaktır.'),
('konu','BT-008','Bilgi Teknolojileri','Personel Ayrılışında Hesap Kapatma','Güvenlik Bildirimi','Personelin görev veya kurumdan ayrılışında sistem, e-posta ve erişim yetkileri ilgili bildirim üzerine gecikmeden kapatılacaktır.'),
('konu','IDR-001','İdari İşler','Demirbaş Zimmet Kullanımı','Bakım / Kullanım Talimatı','Personele teslim edilen demirbaş ve ekipmanlar amacı dışında kullanılmayacak; kayıp, hasar veya arıza derhal bildirilecektir.'),
('konu','IDR-002','İdari İşler','Ortak Alan Düzeni','Talimat','Ortak çalışma, toplantı, mutfak ve dinlenme alanları kullanım sonrasında temiz ve düzenli bırakılacaktır.'),
('konu','IDR-003','İdari İşler','Ziyaretçi Kayıt ve Yönlendirme','Güvenlik Bildirimi','Ziyaretçiler ilgili kayıt ve yönlendirme prosedürüne göre kabul edilecek; yetkisiz alanlara refakatsiz erişim verilmeyecektir.'),
('konu','IDR-004','İdari İşler','Kargo ve Evrak Teslimi','Talimat','Kurum adına gelen kargo ve evraklar teslim alan kişi, tarih ve ilgili birim bilgisiyle kayıt altına alınarak muhatabına iletilecektir.'),
('konu','IDR-005','İdari İşler','Anahtar Teslimi','Güvenlik Bildirimi','Oda, depo, araç veya dolap anahtarları kayıtlı şekilde teslim edilecek; kopyalama veya üçüncü kişiye devretme yönetici onayı olmadan yapılmayacaktır.'),
('konu','IDR-006','İdari İşler','Temizlik Malzemesi Kullanımı','Bakım / Kullanım Talimatı','Temizlik malzemeleri güvenli depolanacak, talimatına uygun kullanılacak ve çocukların veya yetkisiz kişilerin erişimine açık bırakılmayacaktır.'),
('konu','IDR-007','İdari İşler','Arıza Bildirim Süreci','Görev Talimatı','Bina, tesisat, ekipman veya donanım arızaları tespit edildiğinde geçici risk önlemi alınacak ve teknik sorumluya kayıtlı bildirim yapılacaktır.'),
('konu','IDR-008','İdari İşler','Kurum Evraklarının Arşivlenmesi','Talimat','Fiziksel kurum evrakları belirlenen dosyalama planı, tarih ve konu düzenine göre arşivlenecek; dosya yerleri izinsiz değiştirilmeyecektir.'),
('konu','SAT-001','Satın Alma','Satın Alma Talebi Açılması','Talimat','Mal veya hizmet ihtiyacı, açıklama, miktar ve gerekçe bilgileriyle onaylı satın alma talebine dönüştürülmeden sipariş verilmeyecektir.'),
('konu','SAT-002','Satın Alma','Teklif Toplama','Talimat','Gerekli hallerde karşılaştırılabilir tekliflerin aynı kapsam ve teknik şartlarla alınması sağlanacaktır.'),
('konu','SAT-003','Satın Alma','Tedarikçi Seçimi','Yetki ve Sorumluluk Bildirimi','Tedarikçi seçimi yetkili onay sürecine uygun yürütülecek; personel kişisel menfaat sağlayacak ilişki veya yönlendirmeden kaçınacaktır.'),
('konu','SAT-004','Satın Alma','Mal Kabul Kontrolü','Talimat','Teslim alınan mal veya hizmet sipariş, miktar, kalite ve teslim şartları açısından kontrol edilmeden kabul tamamlanmayacaktır.'),
('konu','SAT-005','Satın Alma','Satın Alma Belge Bütünlüğü','Talimat','Talep, teklif, onay, sipariş, teslim ve fatura belgeleri birbirleriyle ilişkilendirilerek dosyalanacaktır.'),
('konu','SAT-006','Satın Alma','Acil Satın Alma','Acil Durum Talimatı','Acil satın almalar gerekçe ve yetkili onayla yürütülecek; işlem sonrasında gerekli belge ve kayıtlar tamamlanacaktır.'),
('konu','TEK-001','Tesis / Teknik','Teknik Arıza Bildirimi','Görev Talimatı','Bina, tesisat veya teknik ekipman arızalarında riskli alan güvenli hale getirilecek ve arıza bilgisi teknik sorumluya gecikmeden aktarılacaktır.'),
('konu','TEK-002','Tesis / Teknik','Yetkisiz Teknik Müdahale','Güvenlik Bildirimi','Elektrik, su, ısıtma, asansör ve diğer teknik sistemlere yetkisiz personel tarafından müdahale edilmeyecektir.'),
('konu','TEK-003','Tesis / Teknik','Periyodik Bakım Takibi','Bakım / Kullanım Talimatı','Periyodik bakım gerektiren ekipmanların bakım tarihleri takip edilecek; süresi geçen bakım yöneticiye bildirilecektir.'),
('konu','TEK-004','Tesis / Teknik','Su Kaçağı ve Nem Bildirimi','Acil Durum Talimatı','Su kaçağı, yoğun nem veya yapı hasarı belirtisi görüldüğünde bölge güvenli hale getirilecek ve teknik inceleme başlatılması için derhal bildirim yapılacaktır.'),
('konu','TEK-005','Tesis / Teknik','Asansör Arıza Bildirimi','Acil Durum Talimatı','Asansörde arıza, olağan dışı ses veya güvenlik riski tespit edildiğinde kullanım durdurulacak ve yetkili servise bildirim yapılacaktır.'),
('konu','TEK-006','Tesis / Teknik','Enerji Tasarrufu ve Kapanış Kontrolü','Talimat','Kullanılmayan aydınlatma ve cihazlar güvenli şekilde kapatılacak; gün sonu enerji ve cihaz kontrolleri ilgili personelce yapılacaktır.'),
('konu','FILO-001','Taşıt / Filo','Araç Yetkili Kullanımı','Araç Kullanım Talimatı','Kurum araçları yalnız yetkilendirilmiş sürücüler tarafından ve görev amacıyla kullanılacaktır.'),
('konu','FILO-002','Taşıt / Filo','Araç Teslim ve Kilometre Kaydı','Araç Kullanım Talimatı','Araç teslim ve iadesinde kilometre, yakıt, hasar ve teslim zamanı kayıt altına alınacaktır.'),
('konu','FILO-003','Taşıt / Filo','Trafik ve Güvenli Sürüş','Araç Kullanım Talimatı','Kurum aracı kullanımında trafik kurallarına, hız sınırlarına ve güvenli sürüş ilkelerine eksiksiz uyulacaktır.'),
('konu','FILO-004','Taşıt / Filo','Araç Arıza ve Hasar Bildirimi','Acil Durum Talimatı','Araç arızası, kaza veya hasar halinde güvenlik önlemleri alınacak; olay gecikmeden filo sorumlusu ve yönetime bildirilecektir.'),
('konu','FILO-005','Taşıt / Filo','Araç Bakım Takibi','Bakım / Kullanım Talimatı','Araçların periyodik bakım, muayene, sigorta ve gerekli diğer süreleri takip edilecek; süresi geçen araç göreve çıkarılmayacaktır.'),
('konu','FILO-006','Taşıt / Filo','Araçta Eşya ve Yardım Malzemesi Taşıma','Araç Kullanım Talimatı','Araçta taşınan yardım malzemeleri güvenli şekilde sabitlenecek ve teslim kayıtlarıyla eşleştirilecektir.'),
('konu','KUR-001','Kurumsal İletişim','Basın ve Medya Açıklamaları','Yetki ve Sorumluluk Bildirimi','Kurum adına basın veya medya açıklaması yalnız yetkilendirilmiş kişiler tarafından yapılacaktır.'),
('konu','KUR-002','Kurumsal İletişim','Sosyal Medya Paylaşımı','İdari Bildirim','Kurum faaliyetlerine ilişkin sosyal medya paylaşımları kurumsal iletişim ve kişisel veri kurallarına uygun yapılacaktır.'),
('konu','KUR-003','Kurumsal İletişim','Yararlanıcı Görsel Kullanımı','Bilgi Güvenliği Talimatı','Yararlanıcıların fotoğraf ve görüntüleri gerekli izin ve kurum politikası olmadan yayımlanmayacak veya üçüncü kişilerle paylaşılmayacaktır.'),
('konu','KUR-004','Kurumsal İletişim','Logo ve Kurumsal Kimlik Kullanımı','İdari Bildirim','Kurum logosu, unvanı ve kurumsal görseller yalnız onaylı biçim ve içeriklerde kullanılacaktır.'),
('konu','KUR-005','Kurumsal İletişim','Kamuya Açık Bilgi Doğrulaması','Talimat','Kamuya açıklanacak sayı, faaliyet ve proje bilgileri yayımlanmadan önce ilgili kayıt ve yetkili birimle doğrulanacaktır.'),
('konu','GUV-001','Güvenlik','Yetkisiz Kişilerin Kısıtlı Alanlara Girişi','Güvenlik Bildirimi','Depo, arşiv, kasa, sistem odası ve benzeri kısıtlı alanlara yalnız yetkili kişilerin erişmesine izin verilecektir.'),
('konu','GUV-002','Güvenlik','Şüpheli Paket veya Eşya','Acil Durum Talimatı','Sahipsiz veya şüpheli paket ve eşyalara müdahale edilmeyecek; alan güvenliği sağlanarak sorumlu yöneticiye bildirim yapılacaktır.'),
('konu','GUV-003','Güvenlik','Kapı ve Pencere Kapanış Kontrolü','Güvenlik Bildirimi','Gün sonunda sorumlu personel belirlenen kapı, pencere ve giriş noktalarının güvenli şekilde kapatıldığını kontrol edecektir.'),
('konu','GUV-004','Güvenlik','Acil İletişim Zinciri','Acil Durum Talimatı','Acil olaylarda belirlenen iletişim zinciri uygulanacak; yetkisiz kişilere olayla ilgili bilgi verilmeyecektir.'),
('konu','GUV-005','Güvenlik','Ziyaretçi Refakati','Güvenlik Bildirimi','Yetki gerektiren alanlara girecek ziyaretçilere ilgili personel refakat edecek ve ziyaret sona erdiğinde çıkış kontrolü yapılacaktır.'),
('konu','GUV-006','Güvenlik','Kamera ve Güvenlik Kayıtlarına Erişim','Bilgi Güvenliği Talimatı','Kamera ve güvenlik kayıtlarına yalnız yetkili kişiler erişecek; görüntüler görev dışı amaçla izlenmeyecek veya paylaşılmayacaktır.');
