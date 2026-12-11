-- Dedicated non-owner reader role is provisioned by the operator, never the web runtime.
CREATE TABLE aidexa_people.notification_evidence_access (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 actor name NOT NULL,
 evidence_id bigint NOT NULL,
 purpose varchar(128) NOT NULL,
 accessed_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
REVOKE ALL ON aidexa_people.notification_evidence_access FROM PUBLIC;
CREATE FUNCTION aidexa_people.read_hold_evidence(p_id bigint, p_purpose text)
RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE result jsonb;
BEGIN
 IF p_id IS NULL OR p_id <= 0 OR p_purpose IS NULL OR length(trim(p_purpose)) NOT BETWEEN 1 AND 128 THEN
  RAISE EXCEPTION 'Evidence ID and case reference required';
 END IF;
 SELECT to_jsonb(e) INTO result FROM aidexa_people.notification_hold_evidence e WHERE e.evidence_id=p_id;
 IF result IS NULL THEN RETURN NULL; END IF;
 INSERT INTO aidexa_people.notification_evidence_access(actor,evidence_id,purpose)
 VALUES(session_user,p_id,trim(p_purpose));
 RETURN result;
END; $$;
REVOKE ALL ON FUNCTION aidexa_people.read_hold_evidence(bigint,text) FROM PUBLIC;
