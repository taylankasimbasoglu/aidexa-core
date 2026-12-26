-- A-263 / A-264 / A-265: rol (duty) ekran duzeyleri, unvan-rol bagi, rolde hassas bilgi, duzenin durumu. Yalniz ekleme; kimsenin yetkisi degismez.
-- 'birim': atamada secilen birim (onceki anlam). kendi*: kisinin kendi kaydindan hesaplanir; kendi_birim alt birimleri de kapsar.
ALTER TABLE aidexa_people.duty DROP CONSTRAINT IF EXISTS duty_scope_check;
ALTER TABLE aidexa_people.duty ADD CONSTRAINT duty_scope_check CHECK(scope IN ('kurum','birim','kendi','kendi_birim','kendi_lokasyon'));
-- tum_ekranlar: sonradan eklenen ekranlar da dahil her ekran salt okunur. tanitim: ek olarak formlar acilir, kayit yapilmaz.
ALTER TABLE aidexa_people.duty ADD COLUMN IF NOT EXISTS tum_ekranlar boolean NOT NULL DEFAULT false;
ALTER TABLE aidexa_people.duty ADD COLUMN IF NOT EXISTS tanitim boolean NOT NULL DEFAULT false;
ALTER TABLE aidexa_people.duty ADD CONSTRAINT duty_tanitim_check CHECK(NOT tanitim OR tum_ekranlar);
ALTER TABLE aidexa_people.duty ADD CONSTRAINT duty_salt_okunur_check CHECK(NOT tum_ekranlar OR NOT (can_edit OR can_approve OR can_close OR can_delete));

CREATE TABLE IF NOT EXISTS aidexa_people.duty_screen (
 duty_code varchar(40) NOT NULL REFERENCES aidexa_people.duty(code) ON DELETE CASCADE,
 screen varchar(120) NOT NULL CHECK(screen ~ '^(ik|app)/[a-z0-9/-]+$'),
 level smallint NOT NULL CHECK(level BETWEEN 1 AND 3), -- 1 gorur, 2 islem yapar, 3 onaylar
 PRIMARY KEY(duty_code,screen)
);
CREATE TABLE IF NOT EXISTS aidexa_people.duty_sensitive (
 duty_code varchar(40) NOT NULL REFERENCES aidexa_people.duty(code) ON DELETE CASCADE,
 field varchar(20) NOT NULL CHECK(field IN ('ucret','kimlik','iban','saglik')),
 PRIMARY KEY(duty_code,field)
);
-- Bir unvanin tek rolu olur; unvan silinince bag da silinir.
CREATE TABLE IF NOT EXISTS aidexa_people.title_duty (
 title_id uuid PRIMARY KEY REFERENCES aidexa_people.titles(id) ON DELETE CASCADE,
 duty_code varchar(40) NOT NULL REFERENCES aidexa_people.duty(code) ON DELETE RESTRICT,
 updated_by varchar(128) NOT NULL, updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX IF NOT EXISTS title_duty_code_idx ON aidexa_people.title_duty(duty_code);
-- hazirlik: kayitlar girilir, erisime etkisi yoktur. etkin: erisim bu kayitlardan okunur.
CREATE TABLE IF NOT EXISTS aidexa_people.yetki_duzeni (
 tek boolean PRIMARY KEY DEFAULT true CHECK(tek),
 durum text NOT NULL DEFAULT 'hazirlik' CHECK(durum IN ('hazirlik','etkin')),
 version bigint NOT NULL DEFAULT 1 CHECK(version>0),
 updated_by varchar(128) NOT NULL DEFAULT 'system', updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
INSERT INTO aidexa_people.yetki_duzeni(tek) VALUES(true) ON CONFLICT DO NOTHING;
