-- Owner-managed holds, independent of inbox visibility and person deletion.
CREATE TABLE aidexa_people.notification_retention_hold (
 subject varchar(128) NOT NULL,
 notification_key char(64) NOT NULL,
 reference varchar(128) NOT NULL CHECK (length(trim(reference)) > 0),
 created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(subject,notification_key)
);
CREATE INDEX notification_retention_log_age ON aidexa_people.notification_retention_log(recorded_at,id);
-- Serialize hold changes with retention runs, including direct owner SQL.
CREATE FUNCTION aidexa_people.lock_retention_hold() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 PERFORM pg_advisory_xact_lock(8216006);
 RETURN NULL;
END; $$;
CREATE TRIGGER retention_hold_lock BEFORE INSERT OR UPDATE OR DELETE ON aidexa_people.notification_retention_hold
 FOR EACH STATEMENT EXECUTE FUNCTION aidexa_people.lock_retention_hold();
