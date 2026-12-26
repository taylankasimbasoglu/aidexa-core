-- EXA-121: izin turu, kidem hakki, devir ve birim esigi tanimlari Izin Takvimi ekranindan yonetilir.
-- Yalniz ekleme: mevcut tur, talep ve bakiyeler degismez; varsayilanlar bugunku davranisin aynisidir.
ALTER TABLE aidexa_people.leave_type
 ADD COLUMN version integer NOT NULL DEFAULT 1,
 ADD COLUMN duration_kind text NOT NULL DEFAULT 'request' CHECK(duration_kind IN ('fixed','workday','week','request','tenure','report')),
 ADD COLUMN max_days smallint CHECK(max_days BETWEEN 1 AND 365),
 ADD COLUMN notice_days smallint NOT NULL DEFAULT 0 CHECK(notice_days BETWEEN 0 AND 90),
 ADD COLUMN max_run smallint NOT NULL DEFAULT 0 CHECK(max_run BETWEEN 0 AND 365),
 ADD COLUMN approval text NOT NULL DEFAULT 'manager_hr' CHECK(approval IN ('manager','manager_hr','hr')),
 ADD COLUMN document_name varchar(80) NOT NULL DEFAULT '',
 ADD COLUMN sgk boolean NOT NULL DEFAULT false,
 -- Kanuni tur: adi, suresi ve ucreti degismez; silinmez, pasife alinmaz.
 ADD COLUMN locked boolean NOT NULL DEFAULT false,
 ADD CONSTRAINT leave_type_sgk_unpaid CHECK(NOT sgk OR NOT paid);
UPDATE aidexa_people.leave_type SET duration_kind='tenure' WHERE uses_balance;
UPDATE aidexa_people.leave_type SET duration_kind='fixed' WHERE fixed_days IS NOT NULL;
UPDATE aidexa_people.leave_type SET duration_kind='report' WHERE code='sick';
UPDATE aidexa_people.leave_type SET locked=true WHERE code IN ('annual','marriage','paternity','bereavement','child_care','sick');

-- key: 'tenure' (kurum ek hakki), 'carry' (devir), 'threshold' (varsayilan esik) ya da birim kimligi (birime ozel esik).
-- Satir yoksa kural tanimli degildir. Alanlar aidexa_people/leave_admin.py icinde dogrulanir.
CREATE TABLE aidexa_people.leave_setting (
 key varchar(64) PRIMARY KEY CHECK(key<>''),
 data jsonb NOT NULL CHECK(jsonb_typeof(data)='object'),
 version integer NOT NULL DEFAULT 1,
 updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE aidexa_people.leave_definition_log (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 target varchar(64) NOT NULL, action text NOT NULL CHECK(action IN ('add','update','delete','order')),
 actor varchar(128) NOT NULL, old_data jsonb, new_data jsonb, created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
