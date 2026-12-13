-- Birimin şehri: personelin şehir fotoğrafları, kartındaki çalıştığı birimin şehrinden seçilir.
ALTER TABLE aidexa_people.units ADD COLUMN IF NOT EXISTS city_code varchar(40) REFERENCES aidexa_people.city(code) ON DELETE SET NULL;
CREATE INDEX IF NOT EXISTS units_city_idx ON aidexa_people.units(city_code);
