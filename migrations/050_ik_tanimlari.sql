-- EXA-121 (2. asama): Insan Kaynaklari tanimlari (mesai sablonu, vardiya, vardiya atamasi, okuyucu, mobil konum,
-- vekalet kurali, Benim Sayfam bilesen ayari) ve degisiklik gunlugu. Yalniz ekleme; mevcut tablo ve veri degismez.
-- Alanlar ture gore aidexa_people/hr_definitions.py icinde dogrulanir.
CREATE TABLE aidexa_people.hr_definition (
 id uuid PRIMARY KEY,
 kind text NOT NULL CHECK(kind IN ('worktime','shift','shift_unit','reader','place','delegation_rule','component')),
 key varchar(200) NOT NULL CHECK(key<>''),
 data jsonb NOT NULL CHECK(jsonb_typeof(data)='object'),
 active boolean NOT NULL DEFAULT true, version integer NOT NULL DEFAULT 1,
 updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(kind,key)
);
CREATE TABLE aidexa_people.hr_definition_log (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 kind text NOT NULL, definition_id uuid NOT NULL, action text NOT NULL CHECK(action IN ('add','update','delete')),
 actor varchar(128) NOT NULL, old_data jsonb, new_data jsonb, created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX hr_definition_log_kind ON aidexa_people.hr_definition_log(kind,id DESC);
