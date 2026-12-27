-- EXA-121 (kullanici karari 27.12.2026): personelin iletisim bilgisi degisikligi alan alan istenir, IK onaylayinca karta islenir.
-- Yalniz ekleme. NULL alan degismeyen alandir; bos metin bilginin silinmesinin istendigini gosterir. Kisi basina tek bekleyen talep olur.
CREATE TABLE aidexa_people.contact_request (
 id uuid PRIMARY KEY, subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
 mobile varchar(20), corporate_line varchar(20), extension varchar(10), work_email varchar(200),
 reason varchar(400) NOT NULL DEFAULT '',
 status text NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected','withdrawn')),
 note varchar(300) NOT NULL DEFAULT '', version integer NOT NULL DEFAULT 1,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), decided_at timestamptz, decided_by varchar(128),
 CHECK(COALESCE(mobile,corporate_line,extension,work_email) IS NOT NULL)
);
CREATE UNIQUE INDEX contact_request_one_pending ON aidexa_people.contact_request(subject) WHERE status='pending';
CREATE INDEX contact_request_owner ON aidexa_people.contact_request(subject,created_at DESC);
