ALTER TABLE aidexa_people.calendar_entry
 ADD COLUMN audience_subjects varchar(128)[] NOT NULL DEFAULT '{}',
 ADD COLUMN audience_units uuid[] NOT NULL DEFAULT '{}',
 ADD COLUMN include_descendants boolean NOT NULL DEFAULT false,
 ADD CHECK (cardinality(audience_subjects)<=200 AND cardinality(audience_units)<=200),
 ADD CHECK (NOT include_descendants OR cardinality(audience_units)>0),
 ADD CHECK ((cardinality(audience_subjects)=0 AND cardinality(audience_units)=0) OR (audience_subject IS NULL AND audience_unit IS NULL)),
 ADD CHECK (kind <> 'religious_holiday' OR (cardinality(audience_subjects)=0 AND cardinality(audience_units)=0));
