CREATE TABLE aidexa_people.notification_retention_log (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 recorded_at timestamptz NOT NULL DEFAULT now(),
 read_days integer NOT NULL CHECK (read_days BETWEEN 31 AND 3650),
 unread_days integer NOT NULL CHECK (unread_days BETWEEN 31 AND 3650),
 deleted_count integer NOT NULL CHECK (deleted_count >= 0)
);
CREATE INDEX calendar_notification_retention ON aidexa_people.calendar_notification(starts,created_at);
