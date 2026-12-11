CREATE TABLE aidexa_people.calendar_coverage (
 year integer PRIMARY KEY CHECK (year BETWEEN 2000 AND 2100),
 fingerprint char(64) NOT NULL CHECK (fingerprint ~ '^[0-9a-f]{64}$'),
 evidence text NOT NULL CHECK (length(trim(evidence)) BETWEEN 1 AND 1000),
 reviewed_by text NOT NULL DEFAULT session_user,
 reviewed_at timestamptz NOT NULL DEFAULT now()
);
REVOKE ALL ON aidexa_people.calendar_coverage FROM PUBLIC;
