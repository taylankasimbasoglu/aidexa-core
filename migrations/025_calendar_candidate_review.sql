ALTER TABLE aidexa_people.calendar_source_candidate
 ADD COLUMN decision text NOT NULL DEFAULT 'pending' CHECK (decision IN ('pending','accepted','rejected')),
 ADD COLUMN decided_by varchar(128), ADD COLUMN decided_at timestamptz, ADD COLUMN decision_reason text,
 ADD CONSTRAINT candidate_decision_consistency CHECK ((decision='pending' AND decided_by IS NULL AND decided_at IS NULL AND decision_reason IS NULL) OR (decision IN ('accepted','rejected') AND decided_by IS NOT NULL AND decided_at IS NOT NULL AND length(trim(decision_reason)) BETWEEN 1 AND 500 AND decision_reason IS NOT NULL));
