-- Personel ve Organizasyon (A-56, A-59, A-62, A-65).
-- Birimin şehri (A-65): personelin şehir görselleri kart biriminden seçilir.
ALTER TABLE aidexa_people.units ADD COLUMN IF NOT EXISTS city_code varchar(40) REFERENCES aidexa_people.city(code) ON DELETE SET NULL;
CREATE INDEX IF NOT EXISTS units_city_idx ON aidexa_people.units(city_code);
-- Tehlike sınıfı (A-56): birime veya kişiye elle atanır; kişi ataması birimi geçersiz kılar.
ALTER TABLE aidexa_people.units ADD COLUMN IF NOT EXISTS hazard_class varchar(20);
ALTER TABLE aidexa_people.units DROP CONSTRAINT IF EXISTS units_hazard_class_check;
ALTER TABLE aidexa_people.units ADD CONSTRAINT units_hazard_class_check CHECK(hazard_class IS NULL OR hazard_class IN ('az_tehlikeli','tehlikeli'));
ALTER TABLE aidexa_people.person ADD COLUMN IF NOT EXISTS hazard_class varchar(20);
ALTER TABLE aidexa_people.person DROP CONSTRAINT IF EXISTS person_hazard_class_check;
ALTER TABLE aidexa_people.person ADD CONSTRAINT person_hazard_class_check CHECK(hazard_class IS NULL OR hazard_class IN ('az_tehlikeli','tehlikeli'));
-- Araç kullanacak mı (A-56, A-59): görev tanımında varsayılan, personel kartında geçersiz kılınabilir.
ALTER TABLE aidexa_people.titles ADD COLUMN IF NOT EXISTS vehicle_use boolean NOT NULL DEFAULT false;
ALTER TABLE aidexa_people.person ADD COLUMN IF NOT EXISTS vehicle_use boolean;
-- Kurum aracı bildirim süreleri (A-62): gün sayıları Ayarlar'dan değiştirilebilir.
CREATE TABLE IF NOT EXISTS aidexa_people.vehicle_notice_settings (
 id integer PRIMARY KEY CHECK(id=1),
 warn_days integer NOT NULL DEFAULT 30 CHECK(warn_days BETWEEN 0 AND 365),
 near_days integer NOT NULL DEFAULT 7 CHECK(near_days BETWEEN 0 AND 365),
 expire_days integer NOT NULL DEFAULT 0 CHECK(expire_days BETWEEN 0 AND 365),
 CHECK(expire_days <= near_days AND near_days <= warn_days),
 version bigint NOT NULL DEFAULT 1
);
INSERT INTO aidexa_people.vehicle_notice_settings(id) VALUES(1) ON CONFLICT(id) DO NOTHING;
-- Aile kayıtları (A-60, A-61): İK kaydı source='hr' olur; personel değiştiremez, silemez.
ALTER TABLE aidexa_people.family_day ADD COLUMN IF NOT EXISTS source varchar(10) NOT NULL DEFAULT 'self';
ALTER TABLE aidexa_people.family_day DROP CONSTRAINT IF EXISTS family_day_source_check;
ALTER TABLE aidexa_people.family_day ADD CONSTRAINT family_day_source_check CHECK(source IN ('self','hr'));
