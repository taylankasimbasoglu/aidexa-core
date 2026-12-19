-- DS-07 / EXA-64 (e77e398a, A-111): tek rol tema yayin modeli.
-- Onay adimi ve dort goz kaldirilir: durum akisi draft -> validated -> published -> withdrawn.
-- 039_theme_revisions.sql DEGISTIRILMEZ (uygulanmis migration); bu dosya yalniz kisitlari gunceller.
-- Veri silinmez. Onceki 'approved' satirlar 'validated' durumuna alinir; icerik, ozet ve dogrulama raporu korunur.
-- Tetik (theme_revision_guard) ve denetim tablosu (ekleme-only) degismez.
-- Idempotent: birden fazla calistirilmasi guvenlidir.

-- 1) Onceki 'approved' satirlari dogrulanmis duruma al (onay alanlari temizlenir; icerik ozeti kalir).
UPDATE aidexa_people.theme_revision
   SET status='validated', approved_by=NULL, approved_at=NULL, version=version+1, updated_at=clock_timestamp()
 WHERE status='approved';

-- 2) Dort goz kisiti kaldirilir (KAR e77e398a).
ALTER TABLE aidexa_people.theme_revision DROP CONSTRAINT IF EXISTS theme_revision_four_eyes;

-- 3) Durum ve durum-alan kisitlari 'approved' olmadan yeniden kurulur.
ALTER TABLE aidexa_people.theme_revision DROP CONSTRAINT IF EXISTS theme_revision_state;
ALTER TABLE aidexa_people.theme_revision DROP CONSTRAINT IF EXISTS theme_revision_status_check;
ALTER TABLE aidexa_people.theme_revision ADD CONSTRAINT theme_revision_status_check
  CHECK (status IN ('draft','validated','published','withdrawn'));
ALTER TABLE aidexa_people.theme_revision ADD CONSTRAINT theme_revision_state CHECK(
  (status='draft' AND validated_at IS NULL AND published_at IS NULL AND content_sha256 IS NULL) OR
  (status='validated' AND validated_at IS NOT NULL AND published_at IS NULL AND content_sha256 IS NOT NULL) OR
  (status='published' AND validated_at IS NOT NULL AND published_at IS NOT NULL AND content_sha256 IS NOT NULL AND withdrawn_at IS NULL) OR
  (status='withdrawn' AND published_at IS NOT NULL AND withdrawn_at IS NOT NULL));
