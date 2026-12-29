-- A-280: kurum ici egitmen personel kaydina baglanir. Yalniz ekleme; var olan oturumlarda bos kalir, elle yazilmis ad (trainer) korunur.
-- Kisi kaydi silinirse bag kalkar, oturumdaki ad yazisi durur.
ALTER TABLE aidexa_people.training_sessions ADD COLUMN IF NOT EXISTS trainer_subject varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL;
CREATE INDEX IF NOT EXISTS training_sessions_trainer_idx ON aidexa_people.training_sessions(trainer_subject) WHERE trainer_subject IS NOT NULL;
