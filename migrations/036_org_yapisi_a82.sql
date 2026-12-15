-- A-73..A-82 (15.12.2026): organizasyon yapisi onaylanan prototiple ayni olur (https://claude.ai/artifact/9gtzztapRUgTR7AAz7SwAH).
-- 1) Birim kadro unvanlari tablosu (unit_titles). 2) Eksik unvanlar katalogda acilir. 3) Birimler eklenir/guncellenir.
-- 4) Prototipte olmayan 9 birim silinir (A-82): bir kayit hala bu birimlere bagliysa migration DURUR, hicbir sey degismez.
-- Idempotent: ikinci kosuda satir degismez (guncellemeler yalniz fark varsa yapilir).
CREATE TABLE IF NOT EXISTS aidexa_people.unit_titles (
 unit_id uuid NOT NULL REFERENCES aidexa_people.units(id) ON DELETE CASCADE,
 title_id uuid NOT NULL REFERENCES aidexa_people.titles(id) ON DELETE RESTRICT,
 sort_order integer NOT NULL DEFAULT 0 CHECK(sort_order BETWEEN 0 AND 9999),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(unit_id,title_id)
);
CREATE INDEX IF NOT EXISTS unit_titles_title_idx ON aidexa_people.unit_titles(title_id);
-- Agacta kardes birimlerin sirasi (prototipteki sira); 0 = sirasiz (koda gore).
ALTER TABLE aidexa_people.units ADD COLUMN IF NOT EXISTS sort_order integer NOT NULL DEFAULT 0;
DO $$ BEGIN
 IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname='units_sort_order_range' AND conrelid='aidexa_people.units'::regclass) THEN
  ALTER TABLE aidexa_people.units ADD CONSTRAINT units_sort_order_range CHECK(sort_order BETWEEN 0 AND 9999);
 END IF;
END $$;

INSERT INTO aidexa_people.titles(id,name,name_key,group_id)
SELECT gen_random_uuid(),v.name,translate(regexp_replace(btrim(v.name),'\s+',' ','g'),'ABCÇDEFGĞHIİJKLMNOÖPQRSŞTUÜVWXYZ','abcçdefgğhıijklmnoöpqrsştuüvwxyz'),(SELECT g.id FROM aidexa_people.title_groups g WHERE g.name=v.grp)
FROM (VALUES
 ('Genel Başkan'::text,'Üst Yönetim'::text),
 ('Şube Başkanı'::text,'Üst Yönetim'::text),
 ('Şube Müdürü'::text,'Yönetici'::text),
 ('Yardım Hizmetleri Yöneticisi'::text,'Yönetici'::text),
 ('Lojistik ve Dağıtım Yöneticisi'::text,'Yönetici'::text),
 ('Bağışçı İlişkileri Yöneticisi'::text,'Yönetici'::text),
 ('İnsan Kaynakları ve İdari İşler Yöneticisi'::text,'Yönetici'::text),
 ('Muhasebe ve Finans Yöneticisi'::text,'Yönetici'::text),
 ('Uluslararası İlişkiler Yöneticisi'::text,'Yönetici'::text),
 ('Ulus İrtibat Yöneticisi'::text,'Yönetici'::text),
 ('Yetim Birimi Yöneticisi'::text,'Yönetici'::text),
 ('Genel Müdür'::text,'Üst Yönetim'::text),
 ('İnsan Kaynakları ve İdari İşler Müdürü'::text,'Yönetici'::text),
 ('Mali İşler ve Finans Müdürü'::text,'Yönetici'::text),
 ('Kaynak Geliştirme Kıdemli Uzmanı'::text,'Uzman Kadrosu'::text),
 ('Bağışçı İlişkileri Müdürü'::text,'Yönetici'::text),
 ('Kurumsal İletişim Müdürü'::text,'Yönetici'::text),
 ('Proje ve Etkinlikler Müdürü'::text,'Yönetici'::text),
 ('Kurumsal Bağışçı İletişim Müdürü'::text,'Yönetici'::text),
 ('Yardım Hizmetleri Müdürü'::text,'Yönetici'::text),
 ('Lojistik ve Dağıtım Müdürü'::text,'Yönetici'::text),
 ('İşletme Müdürü'::text,'Yönetici'::text),
 ('Uluslararası İlişkiler Direktörü'::text,'Yönetici'::text),
 ('Uluslararası Faaliyetler / İlişkiler Müdürü'::text,'Yönetici'::text),
 ('Temsilci'::text,'Yönetici'::text),
 ('Rehberlik ve Denetim Koordinatörü'::text,'Yönetici'::text),
 ('İç Denetçi'::text,'Uzman Kadrosu'::text),
 ('İnsan Kaynakları Yöneticisi'::text,'Yönetici'::text),
 ('İdari İşler Yöneticisi'::text,'Yönetici'::text),
 ('İdari İşler Kıdemli Uzmanı'::text,'Uzman Kadrosu'::text),
 ('Satın Alma Yöneticisi'::text,'Yönetici'::text),
 ('Satın Alma Uzmanı'::text,'Uzman Kadrosu'::text),
 ('Satın Alma Uzman Yardımcısı'::text,'Uzman Kadrosu'::text),
 ('Kalite Yönetim Sistemi Uzmanı'::text,'Uzman Kadrosu'::text),
 ('Kalite Yönetim Sistemi Uzman Yardımcısı'::text,'Uzman Kadrosu'::text),
 ('Halkla İlişkiler Uzman Yardımcısı'::text,'Uzman Kadrosu'::text),
 ('Destek Hizmetleri Personeli'::text,'Destek ve Operasyon'::text),
 ('Muhasebe Uzmanı'::text,'Uzman Kadrosu'::text),
 ('Muhasebe Uzman Yardımcısı'::text,'Uzman Kadrosu'::text),
 ('Muhasebe ve Finans Uzmanı'::text,'Uzman Kadrosu'::text),
 ('Muhasebe ve Finans Uzman Yardımcısı'::text,'Uzman Kadrosu'::text),
 ('Bağışçı İlişkileri Uzmanı'::text,'Uzman Kadrosu'::text),
 ('Bağışçı İlişkileri Uzman Yardımcısı'::text,'Uzman Kadrosu'::text),
 ('Ayni Bağış Yöneticisi'::text,'Yönetici'::text),
 ('Bağış Kayıt ve İletişim Uzmanı'::text,'Uzman Kadrosu'::text),
 ('Bağış Kayıt ve İletişim Uzman Yardımcısı'::text,'Uzman Kadrosu'::text),
 ('Yetim İlişkileri Uzmanı'::text,'Uzman Kadrosu'::text),
 ('Yetim İlişkileri Uzman Yardımcısı'::text,'Uzman Kadrosu'::text),
 ('Kurumsal İletişim Uzmanı'::text,'Uzman Kadrosu'::text),
 ('Kurumsal İletişim Uzman Yardımcısı'::text,'Uzman Kadrosu'::text),
 ('Sosyal Medya Kıdemli Uzmanı'::text,'Uzman Kadrosu'::text),
 ('Sosyal Medya Uzmanı'::text,'Uzman Kadrosu'::text),
 ('Sosyal Medya Uzman Yardımcısı'::text,'Uzman Kadrosu'::text),
 ('Grafik Tasarım Uzmanı'::text,'Uzman Kadrosu'::text),
 ('Grafik Uzman Yardımcısı'::text,'Uzman Kadrosu'::text),
 ('Dijital Medya ve Analiz Uzmanı'::text,'Uzman Kadrosu'::text),
 ('Kamera Kurgu Uzmanı'::text,'Uzman Kadrosu'::text),
 ('Halkla İlişkiler Uzmanı'::text,'Uzman Kadrosu'::text),
 ('Proje ve Etkinlikler Uzmanı'::text,'Uzman Kadrosu'::text),
 ('Proje ve Etkinlikler Uzman Yardımcısı'::text,'Uzman Kadrosu'::text),
 ('Proje ve Etkinlikler Personeli'::text,'Destek ve Operasyon'::text),
 ('Gönüllü İlişkileri Yöneticisi'::text,'Yönetici'::text),
 ('Yardım Hizmetleri Uzmanı'::text,'Uzman Kadrosu'::text),
 ('Yardım Hizmetleri Uzman Yardımcısı'::text,'Uzman Kadrosu'::text),
 ('Sosyal Hizmet Uzmanı'::text,'Uzman Kadrosu'::text),
 ('Sosyal İnceleme Uzmanı'::text,'Uzman Kadrosu'::text),
 ('Sosyal Yardım Kayıt Uzmanı'::text,'Uzman Kadrosu'::text),
 ('Çağrı Merkezi Personeli'::text,'Destek ve Operasyon'::text),
 ('Lojistik ve Dağıtım Uzmanı'::text,'Uzman Kadrosu'::text),
 ('Lojistik ve Dağıtım Uzman Yardımcısı'::text,'Uzman Kadrosu'::text),
 ('Lojistik ve Dağıtım Personeli'::text,'Destek ve Operasyon'::text),
 ('Uluslararası İlişkiler Uzmanı'::text,'Uzman Kadrosu'::text),
 ('Uluslararası İlişkiler Personeli'::text,'Destek ve Operasyon'::text),
 ('Uluslararası İlişkiler Operasyon Yöneticisi'::text,'Yönetici'::text),
 ('Uluslararası Faaliyetler Kıdemli Uzmanı'::text,'Uzman Kadrosu'::text),
 ('Uluslararası Faaliyetler Uzmanı'::text,'Uzman Kadrosu'::text),
 ('Uluslararası Faaliyetler Uzman Yardımcısı'::text,'Uzman Kadrosu'::text),
 ('Uluslararası Faaliyetler Personeli'::text,'Destek ve Operasyon'::text),
 ('İletişim ve Kayıt Uzmanı'::text,'Uzman Kadrosu'::text),
 ('İletişim ve Kayıt Uzman Yardımcısı'::text,'Uzman Kadrosu'::text),
 ('İletişim ve Kayıt Personeli'::text,'Destek ve Operasyon'::text)
) AS v(name,grp) ON CONFLICT (name_key) DO NOTHING;

DO $$
DECLARE r record; refs text;
BEGIN
 -- Silinecek birimlere bagli kayit var mi? Varsa dur (A-82: yalniz bos birimler silinir).
 SELECT string_agg(DISTINCT x.code,', ') INTO refs FROM (
  SELECT u.code FROM aidexa_people.units u WHERE u.code = ANY(ARRAY['IKY','AKEM','OKM','DAN','IIM','UPFM','AKM','KGM','BTM']::text[]) AND (
   EXISTS (SELECT 1 FROM aidexa_people.person p WHERE p.unit_id=u.id)
   OR EXISTS (SELECT 1 FROM aidexa_people.life_news n WHERE n.unit_id=u.id)
   OR EXISTS (SELECT 1 FROM aidexa_people.support_ticket s WHERE s.unit_id=u.id)
   OR EXISTS (SELECT 1 FROM aidexa_people.calendar_entry e WHERE e.audience_unit=u.id)
   OR EXISTS (SELECT 1 FROM aidexa_people.units c WHERE c.parent_id=u.id AND NOT (c.code = ANY(ARRAY['IKY','AKEM','OKM','DAN','IIM','UPFM','AKM','KGM','BTM']::text[]))))
 ) x;
 IF refs IS NOT NULL THEN
  RAISE EXCEPTION 'A-82: silinecek birimlere bagli kayit var (%); once bu kayitlar baska birime tasinmali', refs;
 END IF;

 FOR r IN SELECT * FROM (VALUES
  (1,'YK','Yönetim Kurulu','KURUL',NULL,'Genel Başkan',NULL),
  (2,'SBK','Ankara Şube Yönetim Kurulu','KURUL','YK','Şube Başkanı',NULL),
  (3,'0006','Ankara Şube','SUBE','SBK','Şube Müdürü','ankara'),
  (4,'0006-YH','Yardım Hizmetleri','BIRIM','0006','Yardım Hizmetleri Yöneticisi','ankara'),
  (5,'0006-LD','Lojistik ve Dağıtım','BIRIM','0006','Lojistik ve Dağıtım Yöneticisi','ankara'),
  (6,'0006-BI','Bağışçı İlişkileri','BIRIM','0006','Bağışçı İlişkileri Yöneticisi','ankara'),
  (7,'0006-IK','İK ve İdari İşler','BIRIM','0006','İnsan Kaynakları ve İdari İşler Yöneticisi','ankara'),
  (8,'0006-MF','Muhasebe ve Finans','BIRIM','0006','Muhasebe ve Finans Yöneticisi','ankara'),
  (9,'0006-UI','Uluslararası İlişkiler','BIRIM','0006','Uluslararası İlişkiler Yöneticisi','ankara'),
  (10,'0006-UL','Ulus İrtibat','BIRIM','0006','Ulus İrtibat Yöneticisi','ankara'),
  (11,'0006-YT','Yetim','BIRIM','0006','Yetim Birimi Yöneticisi','ankara'),
  (12,'0034','Genel Müdürlük','GENEL_MUDURLUK','YK','Genel Müdür','istanbul'),
  (13,'YHD','Yönetim Hizmetleri Direktörlüğü','DIREKTORLUK','0034',NULL,'istanbul'),
  (14,'IKM','İnsan Kaynakları Müdürlüğü','MUDURLUK','YHD','İnsan Kaynakları ve İdari İşler Müdürü','istanbul'),
  (15,'IDM','İdari İşler Müdürlüğü','MUDURLUK','YHD','İnsan Kaynakları ve İdari İşler Müdürü','istanbul'),
  (16,'MIFM','Mali İşler ve Finans Müdürlüğü','MUDURLUK','YHD','Mali İşler ve Finans Müdürü','istanbul'),
  (17,'KGID','Kaynak Geliştirme ve İletişim Direktörlüğü','DIREKTORLUK','0034','Kaynak Geliştirme Kıdemli Uzmanı','istanbul'),
  (18,'BIM','Bağışçı İlişkileri Müdürlüğü','MUDURLUK','KGID','Bağışçı İlişkileri Müdürü','istanbul'),
  (19,'YETIM','Yetim Birimi','BIRIM','BIM','Yetim Birimi Yöneticisi','istanbul'),
  (20,'KIM','Kurumsal İletişim Müdürlüğü','MUDURLUK','KGID','Kurumsal İletişim Müdürü','istanbul'),
  (21,'PEM','Proje ve Etkinlikler Müdürlüğü','MUDURLUK','KGID','Proje ve Etkinlikler Müdürü','istanbul'),
  (22,'KBIM','Kurumsal Bağışçı İletişim Müdürlüğü','MUDURLUK','KGID','Kurumsal Bağışçı İletişim Müdürü','istanbul'),
  (23,'YAD','Yardım ve Afet Direktörlüğü','DIREKTORLUK','0034',NULL,'istanbul'),
  (24,'YHM','Yardım Hizmetleri Müdürlüğü','MUDURLUK','YAD','Yardım Hizmetleri Müdürü','istanbul'),
  (25,'LDM','Lojistik ve Dağıtım Müdürlüğü','MUDURLUK','YAD','Lojistik ve Dağıtım Müdürü','istanbul'),
  (26,'ASEVI','Esenler Aşevi','MERKEZ','YAD','İşletme Müdürü','istanbul'),
  (27,'UID','Uluslararası İlişkiler Direktörlüğü','DIREKTORLUK','0034','Uluslararası İlişkiler Direktörü','istanbul'),
  (28,'UFM','Uluslararası Faaliyetler / İlişkiler Müdürlüğü','MUDURLUK','UID','Uluslararası Faaliyetler / İlişkiler Müdürü','istanbul'),
  (29,'STB','Temsilcilikler','BIRIM','0034',NULL,NULL),
  (30,'3407','Akdeniz Temsilciliği','TEMSILCILIK','STB','Temsilci','antalya'),
  (31,'3425','Doğu Anadolu Temsilciliği','TEMSILCILIK','STB','Temsilci','erzurum'),
  (32,'3435','Ege Temsilciliği','TEMSILCILIK','STB','Temsilci','izmir'),
  (33,'3427','Güneydoğu Anadolu Temsilciliği','TEMSILCILIK','STB','Temsilci','gaziantep'),
  (34,'3437','Kastamonu Temsilciliği','TEMSILCILIK','STB','Temsilci','kastamonu'),
  (35,'3441','Kocaeli Temsilciliği','TEMSILCILIK','STB','Temsilci','kocaeli'),
  (36,'RDK','Rehberlik ve Denetim Koordinatörlüğü','KOORDINATORLUK','YK','Rehberlik ve Denetim Koordinatörü',NULL)
 ) AS v(ord,code,name,tcode,pcode,mtitle,city) ORDER BY ord LOOP
  INSERT INTO aidexa_people.units(id,code,name,parent_id,unit_type_id,manager_title,city_code,sort_order)
  SELECT gen_random_uuid(),r.code,r.name,(SELECT id FROM aidexa_people.units WHERE code=r.pcode),(SELECT id FROM aidexa_people.unit_types WHERE code=r.tcode),r.mtitle,
   (SELECT c.code FROM aidexa_people.city c WHERE c.code=r.city),r.ord*10
  ON CONFLICT (code) DO NOTHING;
  UPDATE aidexa_people.units u SET name=r.name,parent_id=(SELECT id FROM aidexa_people.units WHERE code=r.pcode),
   unit_type_id=(SELECT id FROM aidexa_people.unit_types WHERE code=r.tcode),manager_title=r.mtitle,active=true,sort_order=r.ord*10,
   city_code=COALESCE(u.city_code,(SELECT c.code FROM aidexa_people.city c WHERE c.code=r.city)),version=u.version+1
  WHERE u.code=r.code AND (u.name IS DISTINCT FROM r.name OR u.parent_id IS DISTINCT FROM (SELECT id FROM aidexa_people.units WHERE code=r.pcode)
   OR u.unit_type_id IS DISTINCT FROM (SELECT id FROM aidexa_people.unit_types WHERE code=r.tcode) OR u.manager_title IS DISTINCT FROM r.mtitle OR NOT u.active OR u.sort_order IS DISTINCT FROM r.ord*10
   OR (u.city_code IS NULL AND EXISTS (SELECT 1 FROM aidexa_people.city c WHERE c.code=r.city)));
 END LOOP;
 UPDATE aidexa_people.units SET functional_unit_id=NULL,version=version+1 WHERE functional_unit_id IN (SELECT id FROM aidexa_people.units WHERE code = ANY(ARRAY['IKY','AKEM','OKM','DAN','IIM','UPFM','AKM','KGM','BTM']::text[]));
 DELETE FROM aidexa_people.units WHERE code IN ('IKY','AKEM');
 DELETE FROM aidexa_people.units WHERE code = ANY(ARRAY['IKY','AKEM','OKM','DAN','IIM','UPFM','AKM','KGM','BTM']::text[]);
END $$;

INSERT INTO aidexa_people.unit_titles(unit_id,title_id,sort_order)
SELECT u.id,t.id,v.ord FROM (VALUES
 ('RDK','İç Denetçi',10),
 ('IKM','İnsan Kaynakları Yöneticisi',10),
 ('IDM','İdari İşler Yöneticisi',10),
 ('IDM','İdari İşler Kıdemli Uzmanı',20),
 ('IDM','Satın Alma Yöneticisi',30),
 ('IDM','Satın Alma Uzmanı',40),
 ('IDM','Satın Alma Uzman Yardımcısı',50),
 ('IDM','Kalite Yönetim Sistemi Uzmanı',60),
 ('IDM','Kalite Yönetim Sistemi Uzman Yardımcısı',70),
 ('IDM','Halkla İlişkiler Uzman Yardımcısı',80),
 ('IDM','Destek Hizmetleri Personeli',90),
 ('MIFM','Muhasebe ve Finans Yöneticisi',10),
 ('MIFM','Muhasebe Uzmanı',20),
 ('MIFM','Muhasebe Uzman Yardımcısı',30),
 ('MIFM','Muhasebe ve Finans Uzmanı',40),
 ('MIFM','Muhasebe ve Finans Uzman Yardımcısı',50),
 ('BIM','Bağışçı İlişkileri Yöneticisi',10),
 ('BIM','Bağışçı İlişkileri Uzmanı',20),
 ('BIM','Bağışçı İlişkileri Uzman Yardımcısı',30),
 ('BIM','Ayni Bağış Yöneticisi',40),
 ('BIM','Bağış Kayıt ve İletişim Uzmanı',50),
 ('BIM','Bağış Kayıt ve İletişim Uzman Yardımcısı',60),
 ('YETIM','Yetim İlişkileri Uzmanı',10),
 ('YETIM','Yetim İlişkileri Uzman Yardımcısı',20),
 ('KIM','Kurumsal İletişim Uzmanı',10),
 ('KIM','Kurumsal İletişim Uzman Yardımcısı',20),
 ('KIM','Sosyal Medya Kıdemli Uzmanı',30),
 ('KIM','Sosyal Medya Uzmanı',40),
 ('KIM','Sosyal Medya Uzman Yardımcısı',50),
 ('KIM','Grafik Tasarım Uzmanı',60),
 ('KIM','Grafik Uzman Yardımcısı',70),
 ('KIM','Dijital Medya ve Analiz Uzmanı',80),
 ('KIM','Kamera Kurgu Uzmanı',90),
 ('KIM','Halkla İlişkiler Uzmanı',100),
 ('PEM','Proje ve Etkinlikler Uzmanı',10),
 ('PEM','Proje ve Etkinlikler Uzman Yardımcısı',20),
 ('PEM','Proje ve Etkinlikler Personeli',30),
 ('PEM','Gönüllü İlişkileri Yöneticisi',40),
 ('YHM','Yardım Hizmetleri Yöneticisi',10),
 ('YHM','Yardım Hizmetleri Uzmanı',20),
 ('YHM','Yardım Hizmetleri Uzman Yardımcısı',30),
 ('YHM','Sosyal Hizmet Uzmanı',40),
 ('YHM','Sosyal İnceleme Uzmanı',50),
 ('YHM','Sosyal Yardım Kayıt Uzmanı',60),
 ('YHM','Çağrı Merkezi Personeli',70),
 ('LDM','Lojistik ve Dağıtım Yöneticisi',10),
 ('LDM','Lojistik ve Dağıtım Uzmanı',20),
 ('LDM','Lojistik ve Dağıtım Uzman Yardımcısı',30),
 ('LDM','Lojistik ve Dağıtım Personeli',40),
 ('LDM','Ulus İrtibat Yöneticisi',50),
 ('UFM','Uluslararası İlişkiler Yöneticisi',10),
 ('UFM','Uluslararası İlişkiler Uzmanı',20),
 ('UFM','Uluslararası İlişkiler Personeli',30),
 ('UFM','Uluslararası İlişkiler Operasyon Yöneticisi',40),
 ('UFM','Uluslararası Faaliyetler Kıdemli Uzmanı',50),
 ('UFM','Uluslararası Faaliyetler Uzmanı',60),
 ('UFM','Uluslararası Faaliyetler Uzman Yardımcısı',70),
 ('UFM','Uluslararası Faaliyetler Personeli',80)
) AS v(code,title,ord)
JOIN aidexa_people.units u ON u.code=v.code JOIN aidexa_people.titles t ON t.name_key=translate(regexp_replace(btrim(v.title),'\s+',' ','g'),'ABCÇDEFGĞHIİJKLMNOÖPQRSŞTUÜVWXYZ','abcçdefgğhıijklmnoöpqrsştuüvwxyz')
ON CONFLICT (unit_id,title_id) DO NOTHING;
