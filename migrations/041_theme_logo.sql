-- DS-07 / EXA-64 (2dd514c2, 8db1b6ad): panelden PNG logo yukleme, onizleme, yayin ve geri alma.
-- Depolama: PostgreSQL bytea (aidexa_people.theme_logo_asset). Veritabani yedegi logo icerigini de kapsar; dosya sistemi kullanilmaz.
-- Fabrika logosu veritabaninda tutulmaz: aktif isaretci NULL ise depodaki/imajdaki fabrika dosyasi kullanilir.
-- Durum: draft -> published -> withdrawn (yeni yayin eskisini yayindan kaldirir; geri alma withdrawn surumu yeniden yayinlar).
-- Yayinlanmis logo icerigi degistirilemez ve silinemez (guard tetikleyicisi). Idempotent.
-- Denetim: mevcut aidexa_people.theme_audit (area='logo', scope='web'). Bildirimler: theme_notification (portal-admin hedef kitlesi).

CREATE TABLE IF NOT EXISTS aidexa_people.theme_logo_asset (
 sha256 char(64) PRIMARY KEY CHECK(sha256 ~ '^[0-9a-f]{64}$'),
 content bytea NOT NULL CHECK(octet_length(content) BETWEEN 1 AND 2097152),
 width integer NOT NULL CHECK(width BETWEEN 512 AND 20000),
 height integer NOT NULL CHECK(height BETWEEN 512 AND 20000),
 byte_size integer NOT NULL CHECK(byte_size = octet_length(content)),
 uploaded_by varchar(128) NOT NULL,
 uploaded_at timestamptz NOT NULL DEFAULT clock_timestamp()
);

CREATE TABLE IF NOT EXISTS aidexa_people.theme_logo_revision (
 id uuid PRIMARY KEY,
 sha256 char(64) NOT NULL REFERENCES aidexa_people.theme_logo_asset(sha256),
 name text NOT NULL CHECK(length(btrim(name)) BETWEEN 1 AND 80),
 status text NOT NULL DEFAULT 'draft' CHECK(status IN ('draft','published','withdrawn')),
 version bigint NOT NULL DEFAULT 1 CHECK(version>0),
 created_by varchar(128) NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 updated_by varchar(128) NOT NULL, updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 published_by varchar(128), published_at timestamptz,
 withdrawn_by varchar(128), withdrawn_at timestamptz,
 CONSTRAINT theme_logo_revision_state CHECK(
  (status='draft' AND published_at IS NULL AND withdrawn_at IS NULL) OR
  (status='published' AND published_at IS NOT NULL AND withdrawn_at IS NULL) OR
  (status='withdrawn' AND published_at IS NOT NULL AND withdrawn_at IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS theme_logo_revision_status_idx ON aidexa_people.theme_logo_revision(status, created_at DESC);

-- Tek satir: aktif logo. revision_id NULL = fabrika logosu.
CREATE TABLE IF NOT EXISTS aidexa_people.theme_logo_active (
 singleton boolean PRIMARY KEY DEFAULT true CHECK(singleton),
 revision_id uuid REFERENCES aidexa_people.theme_logo_revision(id),
 version bigint NOT NULL DEFAULT 1 CHECK(version>0),
 updated_by varchar(128) NOT NULL DEFAULT 'sistem',
 updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
INSERT INTO aidexa_people.theme_logo_active(singleton) VALUES(true) ON CONFLICT (singleton) DO NOTHING;

-- Portal ici bildirimler (KAR 15a482d2): hedef kitle portal-admin; her yonetici kendi okundu isaretini tutar.
CREATE TABLE IF NOT EXISTS aidexa_people.theme_notification (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 audience text NOT NULL DEFAULT 'portal-admin' CHECK(audience = 'portal-admin'),
 kind varchar(64) NOT NULL,
 message text NOT NULL CHECK(length(message) BETWEEN 1 AND 300),
 actor varchar(128) NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE IF NOT EXISTS aidexa_people.theme_notification_read (
 notification_id bigint NOT NULL REFERENCES aidexa_people.theme_notification(id),
 subject varchar(128) NOT NULL CHECK(subject ~ '^[A-Za-z0-9_-]{1,128}$'),
 read_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(notification_id, subject)
);

-- Yayinlanmis veya gecmis logo satirlari ve icerigi silinemez.
CREATE OR REPLACE FUNCTION aidexa_people.theme_logo_no_delete() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 RAISE EXCEPTION 'theme logo rows are never deleted';
END $$;
DROP TRIGGER IF EXISTS theme_logo_asset_no_delete ON aidexa_people.theme_logo_asset;
CREATE TRIGGER theme_logo_asset_no_delete BEFORE DELETE ON aidexa_people.theme_logo_asset FOR EACH ROW EXECUTE FUNCTION aidexa_people.theme_logo_no_delete();
DROP TRIGGER IF EXISTS theme_logo_revision_no_delete ON aidexa_people.theme_logo_revision;
CREATE TRIGGER theme_logo_revision_no_delete BEFORE DELETE ON aidexa_people.theme_logo_revision FOR EACH ROW EXECUTE FUNCTION aidexa_people.theme_logo_no_delete();
