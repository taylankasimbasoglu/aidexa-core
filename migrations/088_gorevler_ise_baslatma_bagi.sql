-- EXA-109: ikinci bagimsiz inceleme duzeltmeleri. Yalniz ekleme; hicbir kayit silinmez, 080-087 degismez.
-- 080'deki turetme, tek fark: tamamlanmisken yeniden acilan gorev de arsivden cikar (Ise Baslatma plani adimi geri acinca gorev arsivde gizli kaliyordu).
CREATE OR REPLACE FUNCTION aidexa_people.gorev_turet() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP='INSERT' THEN
  IF NEW.birim IS NULL THEN SELECT unit_id INTO NEW.birim FROM aidexa_people.person WHERE subject=NEW.assignee; END IF;
  NEW.atayan := COALESCE(NEW.atayan,NEW.creator);
  IF NEW.status='done' THEN NEW.tamamlandi_at := clock_timestamp(); END IF;
 ELSIF NEW.status IS DISTINCT FROM OLD.status THEN
  IF NEW.status='cancelled' THEN NEW.onceki_durum := OLD.status;
  ELSE
   IF NEW.status='new' OR (OLD.status='done' AND NEW.status<>'done') THEN NEW.arsiv := false; END IF;  -- yeniden gonderilen ya da yeniden acilan gorev arsivde kaybolmasin
   NEW.onceki_durum := ''; NEW.tamamlandi_at := CASE WHEN NEW.status<>'done' THEN NULL WHEN OLD.status='cancelled' THEN OLD.tamamlandi_at ELSE clock_timestamp() END; END IF;
 END IF;
 RETURN NEW;
END $$;

-- Plani silinen Ise Baslatma gorevi cop kutusundan geri alinamaz. Isareti baglanti silinirken veritabani koyar; onboarding.py bu tabloyu bilmez,
-- 088 uygulanmamisken ve yeni Gorevler kapaliyken aynen calisir.
CREATE TABLE aidexa_people.gorev_plani_silinen (gorev uuid PRIMARY KEY REFERENCES aidexa_people.staff_task(id) ON DELETE CASCADE, at timestamptz NOT NULL DEFAULT clock_timestamp());
CREATE FUNCTION aidexa_people.gorev_plan_bagi_silindi() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 INSERT INTO aidexa_people.gorev_plani_silinen(gorev) SELECT id FROM aidexa_people.staff_task WHERE id=OLD.task_id AND status='cancelled' ON CONFLICT DO NOTHING;
 RETURN NULL;
END $$;
CREATE TRIGGER gorev_plan_bagi_silindi AFTER DELETE ON aidexa_people.onboarding_task FOR EACH ROW EXECUTE FUNCTION aidexa_people.gorev_plan_bagi_silindi();
