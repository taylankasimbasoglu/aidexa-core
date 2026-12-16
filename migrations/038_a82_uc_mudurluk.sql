-- A-82 (16.12.2026 guncel karar): 036'nin sildigi 9 birimden 3'u KALIR.
-- Arama Kurtarma Mudurlugu (AKM) -> Yardim ve Afet Direktorlugu (YAD) altinda;
-- Kurumsal Gelisim Mudurlugu (KGM) ve Bilgi Teknolojileri Mudurlugu (BTM) -> Yonetim Hizmetleri Direktorlugu (YHD) altinda.
-- Diger 6 birimin (IKY, AKEM, OKM, DAN, IIM, UPFM) silinmesi degismez. 036/037 degistirilmedi.
-- Tur MUDURLUK, yer Istanbul/Genel Merkez; kadro unvanlari: Mudur + Uzman; yonetici unvani = Mudur unvani; sira: kardesler arasinda sona.
-- Idempotent: birim yoksa eklenir (036 sildiyse yeni kimlikle), varsa yalniz fark duzeltilir; ikinci kosuda satir degismez.
-- Beklenmeyen durumda RAISE ile durur, hicbir sey degismez (migrate.py tek transaction).
INSERT INTO aidexa_people.titles(id,name,name_key,group_id)
SELECT gen_random_uuid(),v.name,translate(regexp_replace(btrim(v.name),'\s+',' ','g'),'ABCÇDEFGĞHIİJKLMNOÖPQRSŞTUÜVWXYZ','abcçdefgğhıijklmnoöpqrsştuüvwxyz'),(SELECT g.id FROM aidexa_people.title_groups g WHERE g.name=v.grp)
FROM (VALUES
 ('Arama Kurtarma Müdürü'::text,'Yönetici'::text),
 ('Arama Kurtarma Uzmanı'::text,'Uzman Kadrosu'::text),
 ('Kurumsal Gelişim Müdürü'::text,'Yönetici'::text),
 ('Kurumsal Gelişim Uzmanı'::text,'Uzman Kadrosu'::text),
 ('Bilgi Teknolojileri Müdürü'::text,'Yönetici'::text),
 ('Bilgi Teknolojileri Uzmanı'::text,'Uzman Kadrosu'::text)
) AS v(name,grp) ON CONFLICT (name_key) DO NOTHING;

DO $$
DECLARE r record; changed integer := 0; n integer; miss text;
BEGIN
 IF to_regclass('aidexa_people.unit_titles') IS NULL THEN
  RAISE EXCEPTION 'A-82/038: unit_titles tablosu yok (036 uygulanmamis); migration durdu';
 END IF;
 IF NOT EXISTS (SELECT 1 FROM aidexa_people.units WHERE code='YAD') OR NOT EXISTS (SELECT 1 FROM aidexa_people.units WHERE code='YHD') THEN
  RAISE EXCEPTION 'A-82/038: ust birim YAD veya YHD yok; migration durdu';
 END IF;
 IF NOT EXISTS (SELECT 1 FROM aidexa_people.unit_types WHERE code='MUDURLUK') OR NOT EXISTS (SELECT 1 FROM aidexa_people.city WHERE code='istanbul') THEN
  RAISE EXCEPTION 'A-82/038: MUDURLUK birim turu veya istanbul sehri yok; migration durdu';
 END IF;
 SELECT string_agg(v.name,', ') INTO miss FROM (VALUES
  ('Arama Kurtarma Müdürü'),('Arama Kurtarma Uzmanı'),('Kurumsal Gelişim Müdürü'),('Kurumsal Gelişim Uzmanı'),('Bilgi Teknolojileri Müdürü'),('Bilgi Teknolojileri Uzmanı')) AS v(name)
  WHERE NOT EXISTS (SELECT 1 FROM aidexa_people.titles t WHERE t.name_key=translate(regexp_replace(btrim(v.name),'\s+',' ','g'),'ABCÇDEFGĞHIİJKLMNOÖPQRSŞTUÜVWXYZ','abcçdefgğhıijklmnoöpqrsştuüvwxyz'));
 IF miss IS NOT NULL THEN
  RAISE EXCEPTION 'A-82/038: unvan katalogunda eksik unvan (%); migration durdu', miss;
 END IF;

 FOR r IN SELECT * FROM (VALUES
  ('AKM','Arama Kurtarma Müdürlüğü','YAD','Arama Kurtarma Müdürü',270),
  ('KGM','Kurumsal Gelişim Müdürlüğü','YHD','Kurumsal Gelişim Müdürü',1610),
  ('BTM','Bilgi Teknolojileri Müdürlüğü','YHD','Bilgi Teknolojileri Müdürü',1620)
 ) AS v(code,name,pcode,mtitle,ord) LOOP
  INSERT INTO aidexa_people.units(id,code,name,parent_id,unit_type_id,manager_title,city_code,sort_order)
  SELECT gen_random_uuid(),r.code,r.name,(SELECT id FROM aidexa_people.units WHERE code=r.pcode),(SELECT id FROM aidexa_people.unit_types WHERE code='MUDURLUK'),r.mtitle,
   (SELECT c.code FROM aidexa_people.city c WHERE c.code='istanbul'),r.ord
  ON CONFLICT (code) DO NOTHING;
  GET DIAGNOSTICS n = ROW_COUNT; changed := changed + n;
  UPDATE aidexa_people.units u SET name=r.name,parent_id=(SELECT id FROM aidexa_people.units WHERE code=r.pcode),
   unit_type_id=(SELECT id FROM aidexa_people.unit_types WHERE code='MUDURLUK'),manager_title=r.mtitle,active=true,sort_order=r.ord,
   city_code=COALESCE(u.city_code,'istanbul'),version=u.version+1
  WHERE u.code=r.code AND (u.name IS DISTINCT FROM r.name OR u.parent_id IS DISTINCT FROM (SELECT id FROM aidexa_people.units WHERE code=r.pcode)
   OR u.unit_type_id IS DISTINCT FROM (SELECT id FROM aidexa_people.unit_types WHERE code='MUDURLUK') OR u.manager_title IS DISTINCT FROM r.mtitle
   OR NOT u.active OR u.sort_order IS DISTINCT FROM r.ord OR u.city_code IS NULL);
  GET DIAGNOSTICS n = ROW_COUNT; changed := changed + n;
 END LOOP;

 INSERT INTO aidexa_people.unit_titles(unit_id,title_id,sort_order)
 SELECT u.id,t.id,v.ord FROM (VALUES
  ('AKM','Arama Kurtarma Müdürü',10),('AKM','Arama Kurtarma Uzmanı',20),
  ('KGM','Kurumsal Gelişim Müdürü',10),('KGM','Kurumsal Gelişim Uzmanı',20),
  ('BTM','Bilgi Teknolojileri Müdürü',10),('BTM','Bilgi Teknolojileri Uzmanı',20)
 ) AS v(code,title,ord)
 JOIN aidexa_people.units u ON u.code=v.code
 JOIN aidexa_people.titles t ON t.name_key=translate(regexp_replace(btrim(v.title),'\s+',' ','g'),'ABCÇDEFGĞHIİJKLMNOÖPQRSŞTUÜVWXYZ','abcçdefgğhıijklmnoöpqrsştuüvwxyz')
 ON CONFLICT (unit_id,title_id) DO NOTHING;
 GET DIAGNOSTICS n = ROW_COUNT; changed := changed + n;
 UPDATE aidexa_people.unit_titles ut SET sort_order=v.ord
 FROM (VALUES
  ('AKM','Arama Kurtarma Müdürü',10),('AKM','Arama Kurtarma Uzmanı',20),
  ('KGM','Kurumsal Gelişim Müdürü',10),('KGM','Kurumsal Gelişim Uzmanı',20),
  ('BTM','Bilgi Teknolojileri Müdürü',10),('BTM','Bilgi Teknolojileri Uzmanı',20)
 ) AS v(code,title,ord), aidexa_people.units u, aidexa_people.titles t
 WHERE u.code=v.code AND t.name_key=translate(regexp_replace(btrim(v.title),'\s+',' ','g'),'ABCÇDEFGĞHIİJKLMNOÖPQRSŞTUÜVWXYZ','abcçdefgğhıijklmnoöpqrsştuüvwxyz')
  AND ut.unit_id=u.id AND ut.title_id=t.id AND ut.sort_order IS DISTINCT FROM v.ord;
 GET DIAGNOSTICS n = ROW_COUNT; changed := changed + n;

 IF changed>0 THEN UPDATE aidexa_people.org_revision SET revision=revision+1 WHERE id=1; END IF;
END $$;
