-- A-25/A-26/A-27: birim turleri, yonetici gorevi/kisisi, fonksiyonel bagli birim ve kurumsal organizasyon agaci.
-- Idempotent: ikinci kosuda hicbir satir degismez. Mevcut kullanici birimleri silinmez/uzerine yazilmaz
-- (yalniz 0034 ve 3407 bir kez, unit_type_id bos iken guncellenir).
CREATE TABLE IF NOT EXISTS aidexa_people.unit_types (
 id uuid PRIMARY KEY, code varchar(40) NOT NULL UNIQUE CHECK(code ~ '^[A-Z0-9_]{1,40}$'),
 name text NOT NULL UNIQUE CHECK(length(btrim(name)) BETWEEN 1 AND 100),
 default_manager_title text NOT NULL CHECK(length(btrim(default_manager_title)) BETWEEN 1 AND 100),
 sort_order integer NOT NULL DEFAULT 0 CHECK(sort_order BETWEEN 0 AND 9999),
 active boolean NOT NULL DEFAULT true, version bigint NOT NULL DEFAULT 1 CHECK(version>0),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
INSERT INTO aidexa_people.unit_types(id,code,name,default_manager_title,sort_order)
SELECT gen_random_uuid(),v.code,v.name,v.title,v.ord FROM (VALUES
 ('KURUL'::text,'Kurul'::text,'Başkan'::text,10),('GENEL_MERKEZ','Genel Merkez','Genel Müdür',20),
 ('GENEL_MUDURLUK','Genel Müdürlük','Genel Müdür',30),('KOORDINATORLUK','Koordinatörlük','Koordinatör',40),
 ('DIREKTORLUK','Direktörlük','Direktör',50),('MUDURLUK','Müdürlük','Müdür',60),('MERKEZ','Merkez','Merkez Müdürü',70),
 ('BIRIM','Birim','Birim Sorumlusu',80),('TEMSILCILIK','Temsilcilik','Temsilci',90),('SUBE','Şube','Şube Başkanı',100)
) AS v(code,name,title,ord) ON CONFLICT DO NOTHING;

ALTER TABLE aidexa_people.units
 ADD COLUMN IF NOT EXISTS unit_type_id uuid REFERENCES aidexa_people.unit_types(id) ON DELETE RESTRICT,
 ADD COLUMN IF NOT EXISTS manager_title text,
 ADD COLUMN IF NOT EXISTS manager_subject varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL,
 ADD COLUMN IF NOT EXISTS functional_unit_id uuid REFERENCES aidexa_people.units(id) ON DELETE SET NULL;
DO $$ BEGIN
 IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname='units_functional_not_self' AND conrelid='aidexa_people.units'::regclass) THEN
  ALTER TABLE aidexa_people.units ADD CONSTRAINT units_functional_not_self CHECK(functional_unit_id IS DISTINCT FROM id);
 END IF;
 IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname='units_manager_title_len' AND conrelid='aidexa_people.units'::regclass) THEN
  ALTER TABLE aidexa_people.units ADD CONSTRAINT units_manager_title_len CHECK(manager_title IS NULL OR length(btrim(manager_title)) BETWEEN 1 AND 100);
 END IF;
END $$;
CREATE INDEX IF NOT EXISTS units_type_idx ON aidexa_people.units(unit_type_id);
CREATE INDEX IF NOT EXISTS units_functional_idx ON aidexa_people.units(functional_unit_id);
CREATE INDEX IF NOT EXISTS units_manager_idx ON aidexa_people.units(manager_subject);

DO $$
DECLARE r record; changed integer := 0; n integer;
BEGIN
 FOR r IN SELECT * FROM (VALUES
  (1,'YK'::text,'Yönetim Kurulu'::text,'KURUL'::text,NULL::text,NULL::text),
  (2,'SBK','Şube Başkanları','KURUL','YK','Şube Başkanı'),
  (3,'RDK','Rehberlik ve Denetim Koordinatörlüğü','KOORDINATORLUK','YK',NULL),
  (4,'0034','Genel Müdürlük','GENEL_MUDURLUK','YK',NULL),
  (5,'STB','Şube ve Temsilcilikler','BIRIM','0034',NULL),
  (6,'OKM','Özel Kalem Müdürlüğü','MUDURLUK','0034',NULL),
  (7,'DAN','Danışmanlar','BIRIM','0034','Danışman'),
  (8,'IIM','İktisadi İşletme Müdürlüğü','MUDURLUK','0034',NULL),
  (9,'KGID','Kaynak Geliştirme ve İletişim Direktörlüğü','DIREKTORLUK','0034',NULL),
  (10,'BIM','Bağışçı İlişkileri Müdürlüğü','MUDURLUK','KGID',NULL),
  (11,'KIM','Kurumsal İletişim Müdürlüğü','MUDURLUK','KGID',NULL),
  (12,'PEM','Projeler ve Etkinlikler Müdürlüğü','MUDURLUK','KGID',NULL),
  (13,'UID','Uluslararası İlişkiler Direktörlüğü','DIREKTORLUK','0034',NULL),
  (14,'UFM','Uluslararası Faaliyetler Müdürlüğü','MUDURLUK','UID',NULL),
  (15,'UPFM','Uluslararası Proje ve Fon Müdürlüğü','MUDURLUK','UID',NULL),
  (16,'AKEM','Afrika Koordinasyon ve Eğitim Merkezi (AKEM)','MERKEZ','UID',NULL),
  (17,'YAD','Yardım ve Afet Direktörlüğü','DIREKTORLUK','0034',NULL),
  (18,'YHM','Yardım Hizmetleri Müdürlüğü','MUDURLUK','YAD',NULL),
  (19,'LDM','Lojistik ve Dağıtım Müdürlüğü','MUDURLUK','YAD',NULL),
  (20,'AKM','Arama Kurtarma Müdürlüğü','MUDURLUK','YAD',NULL),
  (21,'YHD','Yönetim Hizmetleri Direktörlüğü','DIREKTORLUK','0034',NULL),
  (22,'IKM','İnsan Kaynakları Müdürlüğü','MUDURLUK','YHD',NULL),
  (23,'IKY','İnsan Kaynakları Yöneticisi','BIRIM','IKM',NULL),
  (24,'MIFM','Mali İşler ve Finans Müdürlüğü','MUDURLUK','YHD',NULL),
  (25,'KGM','Kurumsal Gelişim Müdürlüğü','MUDURLUK','YHD',NULL),
  (26,'BTM','Bilgi Teknolojileri Müdürlüğü','MUDURLUK','YHD',NULL),
  (27,'IDM','İdari İşler Müdürlüğü','MUDURLUK','YHD',NULL)
 ) AS v(ord,code,name,tcode,pcode,mtitle) ORDER BY ord LOOP
  -- Kullanici birimi 0034 ise once dokunulmaz; asagidaki UPDATE yalniz unit_type_id bos iken uygular.
  INSERT INTO aidexa_people.units(id,code,name,parent_id,unit_type_id,manager_title)
  SELECT gen_random_uuid(),r.code,r.name,(SELECT id FROM aidexa_people.units WHERE code=r.pcode),(SELECT id FROM aidexa_people.unit_types WHERE code=r.tcode),r.mtitle
  ON CONFLICT (code) DO NOTHING;
  GET DIAGNOSTICS n = ROW_COUNT; changed := changed + n;
 END LOOP;
 UPDATE aidexa_people.units u SET name='Genel Müdürlük',unit_type_id=(SELECT id FROM aidexa_people.unit_types WHERE code='GENEL_MUDURLUK'),
  parent_id=COALESCE(u.parent_id,(SELECT id FROM aidexa_people.units WHERE code='YK')),version=u.version+1
  WHERE u.code='0034' AND u.unit_type_id IS NULL;
 GET DIAGNOSTICS n = ROW_COUNT; changed := changed + n;
 UPDATE aidexa_people.units u SET unit_type_id=(SELECT id FROM aidexa_people.unit_types WHERE code='TEMSILCILIK'),
  parent_id=COALESCE(u.parent_id,(SELECT id FROM aidexa_people.units WHERE code='STB')),version=u.version+1
  WHERE u.code='3407' AND u.unit_type_id IS NULL;
 GET DIAGNOSTICS n = ROW_COUNT; changed := changed + n;
 IF changed>0 THEN UPDATE aidexa_people.org_revision SET revision=revision+1 WHERE id=1; END IF;
END $$;
