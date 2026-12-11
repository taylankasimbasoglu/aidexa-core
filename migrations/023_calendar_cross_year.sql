-- Replace only the original year constraint, retaining the interval check.
DO $$
DECLARE item record;
BEGIN
 FOR item IN SELECT conname FROM pg_constraint WHERE conrelid='aidexa_people.calendar_review'::regclass AND contype='c' AND pg_get_constraintdef(oid) ILIKE '%extract%ramadan%' AND pg_get_constraintdef(oid) ILIKE '%extract%sacrifice%'
 LOOP EXECUTE format('ALTER TABLE aidexa_people.calendar_review DROP CONSTRAINT %I',item.conname); END LOOP;
END $$;
ALTER TABLE aidexa_people.calendar_review ADD CONSTRAINT calendar_review_ramadan_year CHECK (EXTRACT(YEAR FROM ramadan)=year);
