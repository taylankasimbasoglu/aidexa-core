-- EXA-109 (kullanici karari 25.12.2026): Gorevler. Her aktif personel kendine ve diger aktif personele gorev verebilir.
-- Yalniz ekleme. 046 numarasi EXA-105 icin ayrildi.
CREATE TABLE aidexa_people.staff_task (
 id uuid PRIMARY KEY, assignee varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
 creator varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL,
 title varchar(160) NOT NULL CHECK(title<>''), description varchar(1000) NOT NULL DEFAULT '',
 due date, priority text NOT NULL DEFAULT 'normal' CHECK(priority IN ('normal','high','urgent')),
 status text NOT NULL DEFAULT 'new' CHECK(status IN ('new','doing','done','cancelled')),
 note varchar(500) NOT NULL DEFAULT '', version integer NOT NULL DEFAULT 1,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX staff_task_assignee ON aidexa_people.staff_task(assignee,created_at DESC);
CREATE INDEX staff_task_creator ON aidexa_people.staff_task(creator,created_at DESC);
