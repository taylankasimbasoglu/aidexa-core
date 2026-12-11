CREATE TABLE aidexa_people.learning_record (
 id uuid PRIMARY KEY,
 subject text NOT NULL REFERENCES aidexa_people.person(subject),
 title text NOT NULL CHECK(length(title) BETWEEN 1 AND 180),
 provider text NOT NULL CHECK(length(provider) BETWEEN 1 AND 180),
 status text NOT NULL CHECK(status IN ('planned','ongoing','completed','cancelled')),
 started date NOT NULL, completed date,
 minutes integer NOT NULL CHECK(minutes BETWEEN 0 AND 60000),
 certificate_ref text NOT NULL DEFAULT '', expires date,
 evidence text NOT NULL DEFAULT '', active boolean NOT NULL DEFAULT true,
 version bigint NOT NULL DEFAULT 1, updated_at timestamptz NOT NULL DEFAULT now(),
 CHECK((status='completed')=(completed IS NOT NULL)),
 CHECK(completed IS NULL OR completed>=started),
 CHECK(status='completed' OR (minutes=0 AND certificate_ref='')),
 CHECK(expires IS NULL OR (certificate_ref<>'' AND expires>=completed)),
 CHECK(status<>'completed' OR evidence<>'')
);
CREATE INDEX learning_subject_idx ON aidexa_people.learning_record(subject,started DESC,id);
CREATE TABLE aidexa_people.skill_record (
 id uuid PRIMARY KEY, subject text NOT NULL REFERENCES aidexa_people.person(subject),
 title text NOT NULL CHECK(length(title) BETWEEN 1 AND 180),
 level smallint NOT NULL CHECK(level BETWEEN 1 AND 5), target smallint NOT NULL CHECK(target BETWEEN 1 AND 5),
 assessed date NOT NULL, evidence text NOT NULL CHECK(length(evidence) BETWEEN 1 AND 300),
 active boolean NOT NULL DEFAULT true, version bigint NOT NULL DEFAULT 1, updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX skill_active_title_idx ON aidexa_people.skill_record(subject,lower(title)) WHERE active;
CREATE INDEX skill_subject_idx ON aidexa_people.skill_record(subject,assessed DESC,id);
