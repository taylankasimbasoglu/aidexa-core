-- EXA-121: Vekalette devredilen gorev yetkileri ve tanim degisikligi bildirimlerinin okundu isareti. Yalniz ekleme.
-- Devredilen yetki yalniz vekalet etkinken ve tarihleri icindeyken gecerlidir; saglik ve sistem yonetimi devredilmez (aidexa_people/hassas.py).
CREATE TABLE IF NOT EXISTS aidexa_people.staff_delegation_duty (
 delegation_id uuid NOT NULL REFERENCES aidexa_people.staff_delegation(id) ON DELETE CASCADE,
 duty_code varchar(40) NOT NULL REFERENCES aidexa_people.duty(code) ON DELETE CASCADE,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(delegation_id,duty_code)
);
CREATE TABLE IF NOT EXISTS aidexa_people.hr_definition_seen (
 subject varchar(128) PRIMARY KEY, log_id bigint NOT NULL CHECK(log_id>=0), updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
