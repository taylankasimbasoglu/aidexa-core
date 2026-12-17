-- DS-07 / EXA-64 (KAR-018, KAR-019): yonetici kontrollu tema surumleri (renk, tipografi, menu genisligi).
-- Fabrika temalari veritabaninda tutulmaz ve degismez (shared/design-system/factory-tokens.json + KAR-018 fabrika degerleri);
-- her surum fabrika veya daha once yayinlanmis bir surum uzerine yalniz tipli override seti saklar.
-- Durum: draft -> validated -> approved -> published; yayindan kaldirilan surum 'withdrawn'. Yayinlanmis surumun icerigi degismez.
-- Aktif (kurum geneli) surum theme_active isaretcisindedir; NULL = guvenli fabrika varsayilani. Kisisel secim (KAR-019) yalniz
-- yayinda olan surumu gosterebilir; surum yayindan kalkarsa okuma aninda kurum varsayilanina dusulur.
-- Dort goz (KAR-020): authors = surumu olusturan ve guncelleyen herkes; onaylayan ve yayinlayan bunlardan biri olamaz (CHECK).
-- Bu migration hicbir aktif tema veya gorunur deger degistirmez (tablolar bos baslar). Idempotent.
CREATE TABLE IF NOT EXISTS aidexa_people.theme_revision (
 id uuid PRIMARY KEY,
 area text NOT NULL CHECK(area IN ('color','typography','menu')),
 scope varchar(64) NOT NULL CHECK(scope ~ '^[a-z0-9][a-z0-9-]{0,63}$'),
 name text NOT NULL CHECK(length(btrim(name)) BETWEEN 1 AND 80),
 base_revision_id uuid REFERENCES aidexa_people.theme_revision(id),
 overrides jsonb NOT NULL DEFAULT '{}'::jsonb CHECK(jsonb_typeof(overrides)='object'),
 status text NOT NULL DEFAULT 'draft' CHECK(status IN ('draft','validated','approved','published','withdrawn')),
 validation jsonb CHECK(validation IS NULL OR jsonb_typeof(validation)='object'),
 content_sha256 char(64) CHECK(content_sha256 IS NULL OR content_sha256 ~ '^[0-9a-f]{64}$'),
 version bigint NOT NULL DEFAULT 1 CHECK(version>0),
 authors varchar(128)[] NOT NULL CHECK(cardinality(authors) BETWEEN 1 AND 100 AND array_position(authors,NULL) IS NULL),
 created_by varchar(128) NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 updated_by varchar(128) NOT NULL, updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 validated_by varchar(128), validated_at timestamptz,
 approved_by varchar(128), approved_at timestamptz,
 published_by varchar(128), published_at timestamptz,
 withdrawn_by varchar(128), withdrawn_at timestamptz,
 CONSTRAINT theme_revision_state CHECK(
  (status='draft' AND validated_at IS NULL AND approved_at IS NULL AND published_at IS NULL AND content_sha256 IS NULL) OR
  (status='validated' AND validated_at IS NOT NULL AND approved_at IS NULL AND published_at IS NULL AND content_sha256 IS NOT NULL) OR
  (status='approved' AND validated_at IS NOT NULL AND approved_at IS NOT NULL AND published_at IS NULL AND content_sha256 IS NOT NULL) OR
  (status='published' AND published_at IS NOT NULL AND approved_at IS NOT NULL AND content_sha256 IS NOT NULL AND withdrawn_at IS NULL) OR
  (status='withdrawn' AND published_at IS NOT NULL AND withdrawn_at IS NOT NULL)),
 CONSTRAINT theme_revision_four_eyes CHECK(
  (approved_at IS NULL OR (approved_by IS NOT NULL AND NOT approved_by = ANY(authors))) AND
  (published_at IS NULL OR (published_by IS NOT NULL AND NOT published_by = ANY(authors))))
);
CREATE INDEX IF NOT EXISTS theme_revision_area_scope_idx ON aidexa_people.theme_revision(area,scope,status,updated_at DESC);

-- Yayinlanmis (bir kez bile) surumun override seti, alani ve kapsami degistirilemez; satir silinemez (calisma rolune DELETE de verilmez).
CREATE OR REPLACE FUNCTION aidexa_people.theme_revision_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP='DELETE' THEN RAISE EXCEPTION 'theme_revision rows are never deleted'; END IF;
 IF OLD.published_at IS NOT NULL AND (NEW.overrides IS DISTINCT FROM OLD.overrides OR NEW.area IS DISTINCT FROM OLD.area OR NEW.scope IS DISTINCT FROM OLD.scope
    OR NEW.content_sha256 IS DISTINCT FROM OLD.content_sha256 OR NEW.published_at IS DISTINCT FROM OLD.published_at
    OR NEW.authors IS DISTINCT FROM OLD.authors OR NEW.approved_by IS DISTINCT FROM OLD.approved_by OR NEW.published_by IS DISTINCT FROM OLD.published_by) THEN
  RAISE EXCEPTION 'published theme revision is immutable';
 END IF;
 RETURN NEW;
END $$;
DROP TRIGGER IF EXISTS theme_revision_guard ON aidexa_people.theme_revision;
CREATE TRIGGER theme_revision_guard BEFORE UPDATE OR DELETE ON aidexa_people.theme_revision FOR EACH ROW EXECUTE FUNCTION aidexa_people.theme_revision_guard();

-- Kurum geneli aktif surum isaretcisi (alan+kapsam basina bir satir). revision_id NULL = fabrika varsayilani. version: es zamanli yayin kontrolu.
CREATE TABLE IF NOT EXISTS aidexa_people.theme_active (
 area text NOT NULL CHECK(area IN ('color','typography','menu')),
 scope varchar(64) NOT NULL CHECK(scope ~ '^[a-z0-9][a-z0-9-]{0,63}$'),
 revision_id uuid REFERENCES aidexa_people.theme_revision(id),
 version bigint NOT NULL DEFAULT 1 CHECK(version>0),
 updated_by varchar(128) NOT NULL, updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(area,scope)
);

-- KAR-019 kisisel secim: kullanici (stabil subject) yalniz yayindaki surumlerden secer; kendi renklerini duzenleyemez.
CREATE TABLE IF NOT EXISTS aidexa_people.theme_user_choice (
 subject varchar(128) NOT NULL CHECK(subject ~ '^[A-Za-z0-9_-]{1,128}$'),
 area text NOT NULL CHECK(area IN ('color')),
 scope varchar(64) NOT NULL CHECK(scope ~ '^[a-z0-9][a-z0-9-]{0,63}$'),
 revision_id uuid NOT NULL REFERENCES aidexa_people.theme_revision(id),
 updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(subject,area,scope)
);
CREATE INDEX IF NOT EXISTS theme_user_choice_revision_idx ON aidexa_people.theme_user_choice(revision_id);

-- Denetim: kim, ne zaman, eski-yeni, surum, kapsam. Ekleme-only (calisma rolune yalniz SELECT,INSERT).
CREATE TABLE IF NOT EXISTS aidexa_people.theme_audit (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 actor varchar(128) NOT NULL,
 action varchar(64) NOT NULL,
 area text NOT NULL,
 scope varchar(64) NOT NULL,
 revision_id uuid,
 revision_version bigint,
 old_value jsonb,
 new_value jsonb,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX IF NOT EXISTS theme_audit_scope_idx ON aidexa_people.theme_audit(area,scope,created_at DESC);
CREATE INDEX IF NOT EXISTS theme_audit_revision_idx ON aidexa_people.theme_audit(revision_id,created_at DESC);
