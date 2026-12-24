-- EXA-104 (onayli prototip 24.12.2026): personelin belge talebi; talep eden personel, karsilayan IK.
-- Yalniz ekleme. Belge dosyasi ve kimlik numarasi tutulmaz; yalniz talep, durum ve teslim sekli tutulur.
CREATE TABLE aidexa_people.document_request (
 id uuid PRIMARY KEY, subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
 kind text NOT NULL CHECK(kind IN ('employment','payslip','sgk','salary')),
 period char(7) CHECK(period ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'), institution varchar(160) NOT NULL DEFAULT '',
 reason varchar(200) NOT NULL,
 status text NOT NULL DEFAULT 'received' CHECK(status IN ('received','preparing','delivered','rejected','cancelled')),
 delivery text CHECK(delivery IN ('pdf','signed','post')), note varchar(300) NOT NULL DEFAULT '',
 version integer NOT NULL DEFAULT 1, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 updated_at timestamptz NOT NULL DEFAULT clock_timestamp(), decided_by varchar(128),
 CHECK((kind='payslip')=(period IS NOT NULL)), CHECK((kind='salary')=(institution<>'')),
 CHECK(status<>'delivered' OR delivery IS NOT NULL), CHECK(status<>'rejected' OR note<>'')
);
CREATE INDEX document_request_owner ON aidexa_people.document_request(subject,created_at DESC);
CREATE INDEX document_request_open ON aidexa_people.document_request(created_at) WHERE status IN ('received','preparing');
