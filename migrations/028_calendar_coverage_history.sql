CREATE TABLE aidexa_people.calendar_coverage_history (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 year integer NOT NULL, fingerprint char(64) NOT NULL,
 evidence text NOT NULL, reviewed_by text NOT NULL, reviewed_at timestamptz NOT NULL,
 action text NOT NULL CHECK (action IN ('baseline','attest','withdraw')),
 recorded_at timestamptz NOT NULL DEFAULT now(), recorded_by text NOT NULL DEFAULT session_user
);
REVOKE ALL ON aidexa_people.calendar_coverage_history FROM PUBLIC;
CREATE INDEX calendar_coverage_history_year ON aidexa_people.calendar_coverage_history(year,id DESC);
INSERT INTO aidexa_people.calendar_coverage_history(year,fingerprint,evidence,reviewed_by,reviewed_at,action)
 SELECT year,fingerprint,evidence,reviewed_by,reviewed_at,'baseline' FROM aidexa_people.calendar_coverage;
CREATE FUNCTION aidexa_people.record_coverage_history() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
BEGIN
 IF TG_OP='DELETE' THEN
 INSERT INTO aidexa_people.calendar_coverage_history(year,fingerprint,evidence,reviewed_by,reviewed_at,action)
 VALUES(OLD.year,OLD.fingerprint,OLD.evidence,OLD.reviewed_by,OLD.reviewed_at,'withdraw');
 RETURN OLD;
 END IF;
 INSERT INTO aidexa_people.calendar_coverage_history(year,fingerprint,evidence,reviewed_by,reviewed_at,action)
 VALUES(NEW.year,NEW.fingerprint,NEW.evidence,NEW.reviewed_by,NEW.reviewed_at,'attest');
 RETURN NEW;
END; $$;
REVOKE ALL ON FUNCTION aidexa_people.record_coverage_history() FROM PUBLIC;
CREATE TRIGGER calendar_coverage_history_trigger AFTER INSERT OR UPDATE OR DELETE ON aidexa_people.calendar_coverage
 FOR EACH ROW EXECUTE FUNCTION aidexa_people.record_coverage_history();
