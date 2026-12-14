-- Geri alma: 035_kurum_araci.sql (yalnız izole test ortamı; üretimde otomatik çalıştırılmaz, ROLLBACK.md)
-- Sıra: görünüm, bağımlı tablolar, ana tablolar, migration kaydı.
BEGIN;
DROP VIEW IF EXISTS aidexa_people.vehicle_authority_status;
DROP TABLE IF EXISTS aidexa_people.driving_license_class;
DROP TABLE IF EXISTS aidexa_people.driving_license;
DROP TABLE IF EXISTS aidexa_people.src_certificate;
DROP TABLE IF EXISTS aidexa_people.psychotechnic;
DROP TABLE IF EXISTS aidexa_people.vehicle_authority;
DELETE FROM aidexa_people.schema_migrations WHERE name='035_kurum_araci.sql';
COMMIT;
