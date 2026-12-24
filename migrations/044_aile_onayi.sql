-- EXA-101 (kullanici karari 24.12.2026): personelin aile bilgisi degisikligi IK onayindan gecer.
-- Yalniz ekleme: family_day kayitlari ve yetkileri degismez. Ayni kayit icin tek bekleyen talep olabilir.
CREATE TABLE aidexa_people.family_request (
 id uuid PRIMARY KEY, subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
 family_id uuid NOT NULL, action text NOT NULL CHECK(action IN ('add','update','delete')),
 name varchar(100) NOT NULL, kind text NOT NULL CHECK(kind IN ('child','spouse','marriage','self','other')),
 month smallint NOT NULL CHECK(month BETWEEN 1 AND 12), day smallint NOT NULL CHECK(day BETWEEN 1 AND 31),
 status text NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected','withdrawn')),
 note varchar(300) NOT NULL DEFAULT '', version integer NOT NULL DEFAULT 1,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), decided_at timestamptz, decided_by varchar(128)
);
CREATE UNIQUE INDEX family_request_one_pending ON aidexa_people.family_request(family_id) WHERE status='pending';
CREATE INDEX family_request_owner ON aidexa_people.family_request(subject,created_at DESC);
