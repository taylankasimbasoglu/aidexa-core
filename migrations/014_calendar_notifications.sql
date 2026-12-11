CREATE TABLE aidexa_people.calendar_notification (
 subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
 notification_key char(64) NOT NULL,
 title varchar(300) NOT NULL,
 kind varchar(40) NOT NULL,
 starts date NOT NULL,
 created_at timestamptz NOT NULL DEFAULT now(),
 read_at timestamptz,
 PRIMARY KEY(subject,notification_key)
);
CREATE INDEX calendar_notification_history ON aidexa_people.calendar_notification(subject,created_at DESC);
