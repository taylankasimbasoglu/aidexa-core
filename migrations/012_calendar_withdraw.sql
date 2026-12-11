ALTER TABLE aidexa_people.calendar_review ADD COLUMN withdrawn_at timestamptz;
ALTER TABLE aidexa_people.calendar_review ADD COLUMN withdrawn_by varchar(128);
ALTER TABLE aidexa_people.calendar_review ADD COLUMN withdrawal_reason varchar(500);
ALTER TABLE aidexa_people.calendar_review ADD CONSTRAINT calendar_withdraw_consistency CHECK ((withdrawn_at IS NULL AND withdrawn_by IS NULL AND withdrawal_reason IS NULL) OR (withdrawn_at IS NOT NULL AND withdrawn_by IS NOT NULL AND withdrawal_reason IS NOT NULL));
