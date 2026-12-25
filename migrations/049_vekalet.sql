-- EXA-121 (2. asama): Izin disi vekalet kaydi. Yalniz ekleme; mevcut tablo ve veri degismez.
-- Kayit yalniz "kim, kimin yerine, hangi tarihte" bilgisidir. Hicbir yetki devretmez; yetki devri kullanici karari bekler.
CREATE TABLE aidexa_people.staff_delegation (
 id uuid PRIMARY KEY,
 principal varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
 deputy varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
 reason text NOT NULL CHECK(reason IN ('assignment','other')),
 starts date NOT NULL, ends date NOT NULL,
 status text NOT NULL DEFAULT 'active' CHECK(status IN ('active','cancelled')),
 cancel_reason varchar(300) NOT NULL DEFAULT '',
 created_by varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL,
 version integer NOT NULL DEFAULT 1,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 CHECK(principal<>deputy), CHECK(ends>=starts), CHECK((status='cancelled')=(cancel_reason<>''))
);
CREATE INDEX staff_delegation_principal ON aidexa_people.staff_delegation(principal,starts);
CREATE INDEX staff_delegation_deputy ON aidexa_people.staff_delegation(deputy,starts);
