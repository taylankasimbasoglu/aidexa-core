-- Geri alma: 039_theme_revisions.sql (DS-07 / EXA-64). Üretimde otomatik çalıştırılmaz; ayrı onay ve yedekle (ROLLBACK.md).
-- Etki: tema surumleri, aktif surum isaretcisi, kisisel secimler ve tema denetim kaydi silinir; portal fabrika temasina doner.
-- Uygulanmis migration dosyasi degistirilmez; yalniz migration kaydi silinir.
-- Sıra: bagimli tablolar, ana tablo, tetik fonksiyonu, migration kaydı.
BEGIN;
DROP TABLE IF EXISTS aidexa_people.theme_user_choice;
DROP TABLE IF EXISTS aidexa_people.theme_active;
DROP TABLE IF EXISTS aidexa_people.theme_audit;
DROP TABLE IF EXISTS aidexa_people.theme_revision;
DROP FUNCTION IF EXISTS aidexa_people.theme_revision_guard();
DELETE FROM aidexa_people.schema_migrations WHERE name='039_theme_revisions.sql';
COMMIT;
