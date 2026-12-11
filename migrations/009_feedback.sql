CREATE TABLE aidexa_people.staff_feedback (
 id uuid PRIMARY KEY, subject text REFERENCES aidexa_people.person(subject),
 category text NOT NULL CHECK(category IN ('suggestion','expectation','complaint','other')),
 title text NOT NULL CHECK(length(title) BETWEEN 1 AND 180),
 message text NOT NULL CHECK(length(message) BETWEEN 1 AND 2000),
 status text NOT NULL DEFAULT 'new' CHECK(status IN ('new','reviewing','action','closed')),
 action_note text NOT NULL DEFAULT '' CHECK(length(action_note)<=2000),
 version bigint NOT NULL DEFAULT 1,
 created_on date NOT NULL DEFAULT (now() AT TIME ZONE 'Europe/Istanbul')::date
);
CREATE INDEX staff_feedback_owner_idx ON aidexa_people.staff_feedback(subject,created_on DESC,id);
CREATE INDEX staff_feedback_queue_idx ON aidexa_people.staff_feedback(status,category,created_on DESC,id);
CREATE TABLE aidexa_people.staff_survey (
 id uuid PRIMARY KEY, title text NOT NULL CHECK(length(title) BETWEEN 1 AND 180),
 questions jsonb NOT NULL CHECK(jsonb_typeof(questions)='array' AND jsonb_array_length(questions) BETWEEN 1 AND 10),
 status text NOT NULL DEFAULT 'draft' CHECK(status IN ('draft','published','closed')),
 starts_on date NOT NULL, ends_on date NOT NULL CHECK(ends_on>=starts_on),
 version bigint NOT NULL DEFAULT 1
);
CREATE TABLE aidexa_people.staff_survey_participation (
 survey_id uuid NOT NULL REFERENCES aidexa_people.staff_survey(id),
 subject text NOT NULL REFERENCES aidexa_people.person(subject),
 PRIMARY KEY(survey_id,subject)
);
CREATE TABLE aidexa_people.staff_survey_tally (
 survey_id uuid NOT NULL REFERENCES aidexa_people.staff_survey(id),
 question_no integer NOT NULL CHECK(question_no BETWEEN 1 AND 10),
 rating integer NOT NULL CHECK(rating BETWEEN 1 AND 5),
 total bigint NOT NULL DEFAULT 0 CHECK(total>=0),
 PRIMARY KEY(survey_id,question_no,rating)
);
