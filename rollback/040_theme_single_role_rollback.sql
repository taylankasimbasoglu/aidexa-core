-- Geri alma: 040_theme_single_role.sql (DS-07 / EXA-64). Uretimde otomatik calistirilmaz; ayri onay ve yedek gerekir.
-- Etki: yalniz kisitlar onceki (039) haline doner: 'approved' durumu ve dort goz kisiti yeniden kurulur.
-- Veri silinmez. UYARI: tek rolle yayinlanmis ve yazari yayinlayan satirlar dort goz kisitini ihlal eder; bu durumda
-- ADD CONSTRAINT hata verir. Geri almadan once bu satirlarin durumu ayrica degerlendirilmelidir (kullanici onayi).
BEGIN;
ALTER TABLE aidexa_people.theme_revision DROP CONSTRAINT IF EXISTS theme_revision_state;
ALTER TABLE aidexa_people.theme_revision DROP CONSTRAINT IF EXISTS theme_revision_status_check;
ALTER TABLE aidexa_people.theme_revision ADD CONSTRAINT theme_revision_status_check
  CHECK (status IN ('draft','validated','approved','published','withdrawn'));
ALTER TABLE aidexa_people.theme_revision ADD CONSTRAINT theme_revision_state CHECK(
  (status='draft' AND validated_at IS NULL AND approved_at IS NULL AND published_at IS NULL AND content_sha256 IS NULL) OR
  (status='validated' AND validated_at IS NOT NULL AND approved_at IS NULL AND published_at IS NULL AND content_sha256 IS NOT NULL) OR
  (status='approved' AND validated_at IS NOT NULL AND approved_at IS NOT NULL AND published_at IS NULL AND content_sha256 IS NOT NULL) OR
  (status='published' AND published_at IS NOT NULL AND approved_at IS NOT NULL AND content_sha256 IS NOT NULL AND withdrawn_at IS NULL) OR
  (status='withdrawn' AND published_at IS NOT NULL AND withdrawn_at IS NOT NULL));
ALTER TABLE aidexa_people.theme_revision ADD CONSTRAINT theme_revision_four_eyes CHECK(
  (approved_at IS NULL OR (approved_by IS NOT NULL AND NOT approved_by = ANY(authors))) AND
  (published_at IS NULL OR (published_by IS NOT NULL AND NOT published_by = ANY(authors))));
COMMIT;
