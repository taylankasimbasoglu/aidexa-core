-- EXA-121: Yeni Personel formundaki hassas olmayan alanlarin sunucu karsiligi (askerlik, calisma izni, SGK, KKD bedeni, ogrenim, dil, egitim, saha).
-- Yalniz ekleme: mevcut sutun ve kayit degismez; eski kartlarda yeni alanlar bostur. Idempotent.
ALTER TABLE aidexa_people.person_detail
 ADD COLUMN IF NOT EXISTS military_status text CHECK(military_status IN ('yapildi','tecilli','muaf','yukumlu_degil')),
 ADD COLUMN IF NOT EXISTS work_permit_until date,
 ADD COLUMN IF NOT EXISTS weekly_hours numeric(4,2) CHECK(weekly_hours>0 AND weekly_hours<=45),
 ADD COLUMN IF NOT EXISTS sgk_code varchar(60) NOT NULL DEFAULT '',
 ADD COLUMN IF NOT EXISTS insurance_type text CHECK(insurance_type IN ('4a','sgdp','stajyer')),
 ADD COLUMN IF NOT EXISTS clothing_size text CHECK(clothing_size IN ('XS','S','M','L','XL','XXL','3XL')),
 ADD COLUMN IF NOT EXISTS shoe_size varchar(10) NOT NULL DEFAULT '',
 ADD COLUMN IF NOT EXISTS education_level text CHECK(education_level IN ('ilkokul','ortaokul','lise','on_lisans','lisans','yuksek_lisans','doktora')),
 ADD COLUMN IF NOT EXISTS school varchar(200) NOT NULL DEFAULT '',
 ADD COLUMN IF NOT EXISTS languages jsonb NOT NULL DEFAULT '[]' CHECK(jsonb_typeof(languages)='array' AND jsonb_array_length(languages)<=20),
 ADD COLUMN IF NOT EXISTS trainings jsonb NOT NULL DEFAULT '[]' CHECK(jsonb_typeof(trainings)='array' AND jsonb_array_length(trainings)<=50),
 ADD COLUMN IF NOT EXISTS field_suitability text CHECK(field_suitability IN ('uygun','uygun_degil')),
 ADD COLUMN IF NOT EXISTS rescue_team varchar(120) NOT NULL DEFAULT '';
