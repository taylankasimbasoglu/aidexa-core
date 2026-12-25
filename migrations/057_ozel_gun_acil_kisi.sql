-- EXA-121 (kullanici karari 25.12.2026): aile ve ozel gun kaydinda yil ve gunun turu (dogum, evlilik, vefat) tutulur;
-- birden fazla acil durum kisisi, yasadigi sehirle birlikte kaydedilir.
-- Yalniz ekleme: eski sutunlar ve kayitlar durur. Yili bilinmeyen eski kayitlarda year bostur; yil uydurulmaz.
ALTER TABLE aidexa_people.family_day
 ADD COLUMN event text NOT NULL DEFAULT 'birth' CHECK(event IN ('birth','marriage','death','other')),
 ADD COLUMN year smallint CHECK(year BETWEEN 1900 AND 2200);
ALTER TABLE aidexa_people.family_request
 ADD COLUMN event text NOT NULL DEFAULT 'birth' CHECK(event IN ('birth','marriage','death','other')),
 ADD COLUMN year smallint CHECK(year BETWEEN 1900 AND 2200);
UPDATE aidexa_people.family_day SET event=kind WHERE kind IN ('marriage','other');
UPDATE aidexa_people.family_request SET event=kind WHERE kind IN ('marriage','other');

-- Eski tek kisilik sutunlar (emergency_name, emergency_relation, emergency_phone) durur ve listenin ilk kisisini tutmayi surdurur.
ALTER TABLE aidexa_people.person_detail
 ADD COLUMN emergency_contacts jsonb NOT NULL DEFAULT '[]' CHECK(jsonb_typeof(emergency_contacts)='array' AND jsonb_array_length(emergency_contacts)<=5);
UPDATE aidexa_people.person_detail
 SET emergency_contacts=jsonb_build_array(jsonb_build_object('name',COALESCE(NULLIF(emergency_name,''),'Adı girilmedi'),'relation',emergency_relation,'phone',emergency_phone,'city',''))
 WHERE emergency_name<>'' OR emergency_phone<>'';
