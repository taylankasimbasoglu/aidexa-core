-- EXA-121 (is 85): kisiye ozel portal bildirimi tercihi, hatirlatma okundu isareti ve kisinin kendi hedef ilerlemesi. Yalniz ekleme.
CREATE TABLE aidexa_people.notification_preference (
 subject varchar(128) PRIMARY KEY REFERENCES aidexa_people.person(subject),
 settings jsonb NOT NULL CHECK(jsonb_typeof(settings)='object'),
 version integer NOT NULL DEFAULT 1, updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE aidexa_people.reminder_read (
 subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject), item_key varchar(200) NOT NULL,
 read_at timestamptz NOT NULL DEFAULT clock_timestamp(), PRIMARY KEY(subject,item_key)
);
-- Hedef tanimi 053'teki hr_record'dadir ve ortaktir; kisinin bildirdigi ilerleme ona yazilmaz. Satir degismez, her bildirim yeni satirdir.
CREATE TABLE aidexa_people.goal_progress (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject), goal uuid NOT NULL,
 progress integer NOT NULL CHECK(progress BETWEEN 0 AND 100), note varchar(300) NOT NULL CHECK(note<>''),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
-- Izin talebinin aciklamasi: ekranda vardi, kayitta yoktu. Yalniz talep sahibi yazar; talep sahibi ve talebin amiri okur.
CREATE TABLE aidexa_people.leave_note (
 request uuid PRIMARY KEY REFERENCES aidexa_people.leave_request(id) ON DELETE CASCADE,
 note varchar(500) NOT NULL CHECK(note<>''), version integer NOT NULL DEFAULT 1, updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX goal_progress_own ON aidexa_people.goal_progress(subject,goal,id DESC);
