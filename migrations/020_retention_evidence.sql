-- Independent evidence snapshots, accessible only to the migration owner.
CREATE TABLE aidexa_people.notification_hold_evidence (
 evidence_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 subject varchar(128) NOT NULL,
 notification_key char(64) NOT NULL,
 reference varchar(128) NOT NULL,
 snapshot jsonb NOT NULL,
 captured_at timestamptz NOT NULL DEFAULT now()
);
REVOKE ALL ON aidexa_people.notification_hold_evidence FROM PUBLIC;
CREATE INDEX notification_hold_evidence_lookup ON aidexa_people.notification_hold_evidence(subject,notification_key);
CREATE FUNCTION aidexa_people.capture_hold_evidence() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog AS $$
BEGIN
 INSERT INTO aidexa_people.notification_hold_evidence(subject,notification_key,reference,snapshot)
 SELECT NEW.subject,NEW.notification_key,NEW.reference,to_jsonb(n)
 FROM aidexa_people.calendar_notification n
 WHERE n.subject=NEW.subject AND n.notification_key=NEW.notification_key;
 IF NOT FOUND THEN RAISE EXCEPTION 'Cannot preserve missing notification'; END IF;
 RETURN NEW;
END; $$;
REVOKE ALL ON FUNCTION aidexa_people.capture_hold_evidence() FROM PUBLIC;
CREATE TRIGGER capture_hold_evidence AFTER INSERT OR UPDATE ON aidexa_people.notification_retention_hold
 FOR EACH ROW EXECUTE FUNCTION aidexa_people.capture_hold_evidence();
-- Backfill existing holds where the original still exists; missing originals cannot be recovered.
INSERT INTO aidexa_people.notification_hold_evidence(subject,notification_key,reference,snapshot)
 SELECT h.subject,h.notification_key,h.reference,to_jsonb(n)
 FROM aidexa_people.notification_retention_hold h JOIN aidexa_people.calendar_notification n
 ON n.subject=h.subject AND n.notification_key=h.notification_key;
