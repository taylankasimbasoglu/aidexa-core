-- EXA-97 Paket 1 (kullanici onayi 22.12.2026): Personel prototipi - kart ayrintilari, fotograf, kariyer hareketi,
-- kurum disi deneyim, dogrudan amir (A-102) ve gorev yetkileri (A-84, A-103).
-- Yalniz ekleme: mevcut tablo, sutun ve kayit degismez. Idempotent.
-- TC kimlik, IBAN, ucret ve saglik bilgisi bu surumde TUTULMAZ (sifreleme ve yetki karari ayri).

CREATE TABLE IF NOT EXISTS aidexa_people.person_detail (
 subject varchar(128) PRIMARY KEY REFERENCES aidexa_people.person(subject) ON DELETE RESTRICT,
 gender text CHECK(gender IN ('kadin','erkek')),
 birth_date date, birth_place varchar(100) NOT NULL DEFAULT '',
 nationality varchar(60) NOT NULL DEFAULT '', marital_status text CHECK(marital_status IN ('bekar','evli')),
 work_email varchar(200) NOT NULL DEFAULT '', extension varchar(10) NOT NULL DEFAULT '', corporate_line varchar(20) NOT NULL DEFAULT '',
 mobile varchar(20) NOT NULL DEFAULT '', address varchar(400) NOT NULL DEFAULT '',
 emergency_name varchar(120) NOT NULL DEFAULT '', emergency_relation varchar(60) NOT NULL DEFAULT '', emergency_phone varchar(20) NOT NULL DEFAULT '',
 contract_type text CHECK(contract_type IN ('belirsiz','belirli')), contract_end date,
 work_mode text CHECK(work_mode IN ('tam','kismi')), work_place text CHECK(work_place IN ('ofis','saha','karma')),
 probation_end date, group_start date, leave_date date, leave_reason varchar(200) NOT NULL DEFAULT '',
 version bigint NOT NULL DEFAULT 1 CHECK(version>0),
 updated_by varchar(128) NOT NULL, updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);

-- A-76 / A-92: 50x60 mm (5:6), yalniz IK yukler. Icerik veritabaninda durur; yedege dahildir.
CREATE TABLE IF NOT EXISTS aidexa_people.person_photo (
 subject varchar(128) PRIMARY KEY REFERENCES aidexa_people.person(subject) ON DELETE RESTRICT,
 content bytea NOT NULL CHECK(octet_length(content) BETWEEN 1 AND 524288),
 sha256 char(64) NOT NULL CHECK(sha256 ~ '^[0-9a-f]{64}$'),
 version bigint NOT NULL DEFAULT 1 CHECK(version>0),
 updated_by varchar(128) NOT NULL, updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);

-- A-36 gorev gecmisi: kayit eklenir, degistirilmez ve silinmez.
CREATE TABLE IF NOT EXISTS aidexa_people.career_movement (
 id uuid PRIMARY KEY, subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE RESTRICT,
 kind text NOT NULL CHECK(kind IN ('terfi','unvan','nakil','duzeltme')), effective date NOT NULL,
 old_title varchar(200) NOT NULL DEFAULT '', new_title varchar(200) NOT NULL DEFAULT '',
 old_unit varchar(200) NOT NULL DEFAULT '', new_unit varchar(200) NOT NULL DEFAULT '',
 reason varchar(300) NOT NULL CHECK(length(btrim(reason))>0), document_no varchar(80) NOT NULL DEFAULT '',
 created_by varchar(128) NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX IF NOT EXISTS career_movement_subject_idx ON aidexa_people.career_movement(subject,effective DESC,created_at DESC);

CREATE TABLE IF NOT EXISTS aidexa_people.external_experience (
 id uuid PRIMARY KEY, subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE RESTRICT,
 title varchar(200) NOT NULL, company varchar(200) NOT NULL, sector varchar(120) NOT NULL DEFAULT '',
 starts date NOT NULL, ends date NOT NULL CHECK(ends>=starts),
 version bigint NOT NULL DEFAULT 1 CHECK(version>0),
 updated_by varchar(128) NOT NULL, updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX IF NOT EXISTS external_experience_subject_idx ON aidexa_people.external_experience(subject,starts DESC);

-- A-102: amir birim agacindan hesaplanir; istisna IK tarafindan elle atanir.
CREATE TABLE IF NOT EXISTS aidexa_people.person_manager (
 subject varchar(128) PRIMARY KEY REFERENCES aidexa_people.person(subject) ON DELETE RESTRICT,
 manager_subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE RESTRICT,
 starts date NOT NULL, reason varchar(300) NOT NULL CHECK(length(btrim(reason))>0),
 created_by varchar(128) NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 CHECK(manager_subject<>subject)
);

CREATE TABLE IF NOT EXISTS aidexa_people.duty (
 code varchar(40) PRIMARY KEY CHECK(code ~ '^[a-z][a-z0-9_]{1,39}$'),
 name varchar(120) NOT NULL UNIQUE, description varchar(300) NOT NULL DEFAULT '',
 core boolean NOT NULL DEFAULT false, scope text NOT NULL DEFAULT 'kurum' CHECK(scope IN ('kurum','birim')),
 can_view boolean NOT NULL DEFAULT true, can_edit boolean NOT NULL DEFAULT false, can_approve boolean NOT NULL DEFAULT false,
 can_close boolean NOT NULL DEFAULT false, can_delete boolean NOT NULL DEFAULT false,
 delegable boolean NOT NULL DEFAULT true, health boolean NOT NULL DEFAULT false, active boolean NOT NULL DEFAULT true,
 version bigint NOT NULL DEFAULT 1 CHECK(version>0), updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 CHECK(NOT health OR code IN ('ik','isg'))
);
INSERT INTO aidexa_people.duty(code,name,description,core,scope,can_edit,can_approve,can_close,can_delete,delegable,health) VALUES
 ('ik','İK','Personel kayıtlarını, izinleri ve İK tanımlarını yönetir.',true,'kurum',true,true,true,true,true,true),
 ('isg','İSG Sorumlusu','İş sağlığı ve güvenliği eğitim, muayene, kaza ve KKD kayıtlarını yönetir.',true,'kurum',true,true,true,false,true,true),
 ('birim_yoneticisi','Birim Yöneticisi','Biriminin personel taleplerini onaylar; sağlık verisini yalnız durum rengi olarak görür.',true,'birim',false,true,false,false,true,false),
 ('egitim_yetkinlik','Eğitim ve Yetkinlik Yöneticisi','Eğitim kataloğunu ve yetkinlik kayıtlarını yönetir.',true,'kurum',true,true,false,false,true,false),
 ('denetmen','Denetmen','Kayıtları ve denetim izini yalnız görüntüler.',true,'kurum',false,false,false,false,true,false),
 ('belge_arsiv','Belge Koçan ve Arşiv','Belge koçanı ve arşiv işlemlerini yönetir.',true,'kurum',true,true,true,false,true,false)
ON CONFLICT DO NOTHING;

CREATE TABLE IF NOT EXISTS aidexa_people.duty_assignment (
 id uuid PRIMARY KEY, subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE RESTRICT,
 duty_code varchar(40) NOT NULL REFERENCES aidexa_people.duty(code) ON DELETE RESTRICT,
 unit_id uuid REFERENCES aidexa_people.units(id) ON DELETE RESTRICT,
 starts date NOT NULL, ends date CHECK(ends IS NULL OR ends>=starts),
 reason varchar(300) NOT NULL CHECK(length(btrim(reason))>0),
 assigned_by varchar(128) NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 ended_by varchar(128), ended_at timestamptz, version bigint NOT NULL DEFAULT 1 CHECK(version>0),
 CHECK((ended_by IS NULL)=(ended_at IS NULL))
);
CREATE UNIQUE INDEX IF NOT EXISTS duty_assignment_open_idx ON aidexa_people.duty_assignment(subject,duty_code,COALESCE(unit_id,'00000000-0000-0000-0000-000000000000'::uuid)) WHERE ended_at IS NULL;
