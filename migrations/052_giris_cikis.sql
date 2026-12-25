-- EXA-121 (kullanici karari: Insan Kaynaklari modulunun butun ekranlari gercek veritabaninda): Giris-Cikis. Yalniz ekleme.
-- Kart cihazi (PDKS) ve mobil baglanti YOKTUR: kayitlar elle girilir veya onayli duzeltmeyle olusur.
-- Konum, biyometrik veri ve ek belge TUTULMAZ. Eski deger ve gerekce silinmez; geri alma ayri isaretlenir.
CREATE TABLE aidexa_people.attendance_day (
 subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE, day date NOT NULL,
 time_in time(0), time_out time(0), night boolean NOT NULL DEFAULT false,
 source text NOT NULL CHECK(source IN ('manual','correction')), version integer NOT NULL DEFAULT 1,
 updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(subject,day), CHECK(time_in IS NOT NULL OR time_out IS NOT NULL),
 CHECK(night OR time_in IS NULL OR time_out IS NULL OR time_out>time_in)
);
CREATE INDEX attendance_day_day ON aidexa_people.attendance_day(day);
-- Elle kayit gecmisi: girilen deger, onceki ve sonraki gun kaydi (old_day/new_day: in, out, night, source; old_day bos: kayit yoktu).
CREATE TABLE aidexa_people.attendance_entry (
 id uuid PRIMARY KEY, subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE, day date NOT NULL,
 time_in time(0), time_out time(0), old_day jsonb, new_day jsonb NOT NULL,
 reason varchar(500) NOT NULL CHECK(reason<>''), actor varchar(128) NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), undone_by varchar(128), undone_at timestamptz,
 CHECK(time_in IS NOT NULL OR time_out IS NOT NULL), CHECK((undone_by IS NULL)=(undone_at IS NULL))
);
CREATE INDEX attendance_entry_time ON aidexa_people.attendance_entry(created_at DESC);
CREATE TABLE aidexa_people.attendance_correction (
 id uuid PRIMARY KEY, subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE, day date NOT NULL,
 kind text NOT NULL CHECK(kind IN ('missing_out','wrong_in','wrong_out','no_record','overtime_out')),
 time_at time(0) NOT NULL, old_time time(0), reason varchar(500) NOT NULL CHECK(reason<>''),
 status text NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected')),
 step smallint NOT NULL DEFAULT 1 CHECK(step IN (1,2)), manager_by varchar(128), decided_by varchar(128), decided_at timestamptz,
 created_by varchar(128) NOT NULL, version integer NOT NULL DEFAULT 1, created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE UNIQUE INDEX attendance_correction_open ON aidexa_people.attendance_correction(subject,day,kind) WHERE status='pending';
-- Vardiya saatleri talep anindaki degeriyle saklanir; tanim sonradan degisse de talebin hesabi degismez.
CREATE TABLE aidexa_people.overtime_request (
 id uuid PRIMARY KEY, subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE, day date NOT NULL,
 minutes smallint NOT NULL CHECK(minutes BETWEEN 30 AND 480), reason varchar(500) NOT NULL CHECK(reason<>''),
 shift_name varchar(80) NOT NULL, shift_start time(0) NOT NULL, shift_end time(0) NOT NULL, week_days smallint NOT NULL CHECK(week_days BETWEEN 1 AND 6),
 status text NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected','withdrawn')),
 step smallint NOT NULL DEFAULT 1 CHECK(step IN (1,2)), manager_by varchar(128), decided_by varchar(128), decided_at timestamptz,
 created_by varchar(128) NOT NULL, version integer NOT NULL DEFAULT 1, created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE UNIQUE INDEX overtime_request_open ON aidexa_people.overtime_request(subject,day) WHERE status IN ('pending','approved');
-- Ekrandaki "Son degisiklikler": ad yazilmaz, kimlikten okunur.
CREATE TABLE aidexa_people.attendance_log (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), actor varchar(128) NOT NULL, action varchar(40) NOT NULL,
 subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE, day date NOT NULL,
 detail varchar(100) NOT NULL DEFAULT '', created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX attendance_log_time ON aidexa_people.attendance_log(created_at DESC);
