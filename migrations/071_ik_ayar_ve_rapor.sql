-- EXA-121: Rapor sablonu, hatirlatma kurali, puantor yetkisi ve kurum ayarlari hr_definition icinde tutulur; calistirilan raporlarin kaydi.
-- Yalniz ekleme: tur denetimi sabit listeden bicim denetimine genisler (turler aidexa_people/hr_definitions.py icinde dogrulanir), mevcut kayit degismez.
ALTER TABLE aidexa_people.hr_definition DROP CONSTRAINT IF EXISTS hr_definition_kind_check;
ALTER TABLE aidexa_people.hr_definition ADD CONSTRAINT hr_definition_kind_check CHECK(kind ~ '^[a-z][a-z_]{1,39}$');

-- Rapor dosyasi sunucuda tutulmaz: hangi raporun, hangi suzgecle, kim tarafindan calistirildigi yazilir. Uygulama yalniz ekler ve okur.
CREATE TABLE IF NOT EXISTS aidexa_people.report_run (
 id uuid PRIMARY KEY,
 template_id uuid,                                   -- hr_definition; sablon sonradan silinebilir, kayit kalir
 name varchar(80) NOT NULL CHECK(name<>''), source varchar(40) NOT NULL CHECK(source<>''),
 format varchar(8) NOT NULL CHECK(format IN ('Excel','PDF','CSV','PNG')),
 params jsonb NOT NULL CHECK(jsonb_typeof(params)='object'),
 rows integer CHECK(rows>=0),                        -- zamanli kayitta bos: satir sayisi indirirken belli olur
 origin text NOT NULL DEFAULT 'elle' CHECK(origin IN ('elle','zamanli')),
 actor varchar(128) NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX IF NOT EXISTS report_run_created_idx ON aidexa_people.report_run(created_at DESC,id);
CREATE INDEX IF NOT EXISTS report_run_template_idx ON aidexa_people.report_run(template_id,created_at DESC) WHERE template_id IS NOT NULL;
