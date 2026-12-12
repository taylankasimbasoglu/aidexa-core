-- A-24: Personel Sicil Numarasi (P + 4 haneli yer kodu + 3 haneli sira). Idempotent.
-- Sutun veritabaninda bos olabilir (mevcut test kartlari korunur); zorunluluk kayit sirasinda uygulamada denetlenir.
ALTER TABLE aidexa_people.person ADD COLUMN IF NOT EXISTS registry_no varchar(8);
DO $$ BEGIN
 IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname='person_registry_no_format' AND conrelid='aidexa_people.person'::regclass) THEN
  ALTER TABLE aidexa_people.person ADD CONSTRAINT person_registry_no_format CHECK(registry_no IS NULL OR registry_no ~ '^P[0-9]{7}$');
 END IF;
 IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname='person_registry_no_key' AND conrelid='aidexa_people.person'::regclass) THEN
  ALTER TABLE aidexa_people.person ADD CONSTRAINT person_registry_no_key UNIQUE(registry_no);
 END IF;
END $$;
-- Hic atanmis her numara burada kalir; baska bir kisiye yeniden verilemez (kisi kimligi: person.subject).
CREATE TABLE IF NOT EXISTS aidexa_people.used_registry_numbers (
 registry_no varchar(8) PRIMARY KEY CHECK(registry_no ~ '^P[0-9]{7}$'),
 person_subject varchar(128) NOT NULL,
 first_used_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
INSERT INTO aidexa_people.used_registry_numbers(registry_no,person_subject)
SELECT registry_no,subject FROM aidexa_people.person WHERE registry_no IS NOT NULL ON CONFLICT DO NOTHING;
