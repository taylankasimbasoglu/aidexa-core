-- 035: Kurum aracı yetkisi (A-59, A-60, A-62, A-63, A-64)
-- Ehliyet numarası tutulmaz (A-59). Ehliyet geçerlilik tarihi zorunludur (A-64).
-- Belgeler varsayılan olarak "Gerekli"dir; personel kartında "Gerekli değil" seçilebilir (A-63).
-- Yetki durumu otomatik hesaplanır; İK gerekçe yazarak elle değiştirebilir (A-60, A-62).

CREATE TABLE IF NOT EXISTS aidexa_people.driving_license(
  subject varchar(128) PRIMARY KEY REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
  valid_until date NOT NULL,
  version bigint NOT NULL DEFAULT 1,
  updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);

-- Ehliyet sınıfları ve her sınıfın alınış tarihi (2016 sonrası Türkiye ehliyet sınıfları)
CREATE TABLE IF NOT EXISTS aidexa_people.driving_license_class(
  subject varchar(128) NOT NULL REFERENCES aidexa_people.driving_license(subject) ON DELETE CASCADE,
  class varchar(4) NOT NULL CHECK(class IN ('M','A1','A2','A','B1','B','BE','C1','C1E','C','CE','D1','D1E','D','DE','F','G')),
  issued_on date NOT NULL,
  PRIMARY KEY(subject,class)
);

-- SRC belgeleri (sınıf, alınış, geçerlilik)
CREATE TABLE IF NOT EXISTS aidexa_people.src_certificate(
  subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
  class varchar(4) NOT NULL CHECK(class IN ('SRC1','SRC2','SRC3','SRC4','SRC5')),
  issued_on date NOT NULL,
  valid_until date NOT NULL,
  version bigint NOT NULL DEFAULT 1,
  PRIMARY KEY(subject,class),
  CHECK(valid_until >= issued_on)
);

-- Psikoteknik (tarih, geçerlilik, sonuç)
CREATE TABLE IF NOT EXISTS aidexa_people.psychotechnic(
  subject varchar(128) PRIMARY KEY REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
  test_date date NOT NULL,
  valid_until date NOT NULL,
  result varchar(12) NOT NULL CHECK(result IN ('uygun','uygun_degil')),
  version bigint NOT NULL DEFAULT 1,
  CHECK(valid_until >= test_date)
);

-- Gerekli / Gerekli değil seçimleri ve İK elle değişikliği
CREATE TABLE IF NOT EXISTS aidexa_people.vehicle_authority(
  subject varchar(128) PRIMARY KEY REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
  license_required boolean NOT NULL DEFAULT true,
  src_required boolean NOT NULL DEFAULT true,
  psycho_required boolean NOT NULL DEFAULT true,
  manual_status varchar(10) CHECK(manual_status IN ('aktif','pasif')),
  manual_reason varchar(500),
  manual_by varchar(128),
  manual_at timestamptz,
  version bigint NOT NULL DEFAULT 1,
  CONSTRAINT vehicle_authority_manual_reason_check CHECK(
    (manual_status IS NULL AND manual_reason IS NULL AND manual_by IS NULL AND manual_at IS NULL)
    OR (manual_status IS NOT NULL AND length(btrim(manual_reason))>0 AND manual_by IS NOT NULL AND manual_at IS NOT NULL))
);

-- Otomatik yetki durumu (A-62): aktif / suresi_yaklasiyor / pasif.
-- Yalnız "Gerekli" belgeler hesaba girer. Satırı olmayan personelde tüm belgeler gerekli sayılır.
-- "Süre yaklaşıyor" eşiği vehicle_notice_settings.warn_days (varsayılan 30).
CREATE OR REPLACE VIEW aidexa_people.vehicle_authority_status AS
WITH s AS (SELECT warn_days FROM aidexa_people.vehicle_notice_settings WHERE id=1),
base AS (
  SELECT p.subject,
    COALESCE(a.license_required,true) AS license_required,
    COALESCE(a.src_required,true) AS src_required,
    COALESCE(a.psycho_required,true) AS psycho_required,
    a.manual_status, a.manual_reason,
    CASE WHEN EXISTS(SELECT 1 FROM aidexa_people.driving_license_class k WHERE k.subject=p.subject) THEN l.valid_until END AS license_until,
    (SELECT max(c.valid_until) FROM aidexa_people.src_certificate c WHERE c.subject=p.subject) AS src_until,
    CASE WHEN y.result='uygun' THEN y.valid_until END AS psycho_until,
    y.result AS psycho_result
  FROM aidexa_people.person p
  LEFT JOIN aidexa_people.vehicle_authority a ON a.subject=p.subject
  LEFT JOIN aidexa_people.driving_license l ON l.subject=p.subject
  LEFT JOIN aidexa_people.psychotechnic y ON y.subject=p.subject
),
calc AS (
  SELECT b.*,
    ARRAY_REMOVE(ARRAY[
      CASE WHEN b.license_required AND (b.license_until IS NULL OR b.license_until < current_date) THEN 'ehliyet' END,
      CASE WHEN b.src_required AND (b.src_until IS NULL OR b.src_until < current_date) THEN 'src' END,
      CASE WHEN b.psycho_required AND (b.psycho_until IS NULL OR b.psycho_until < current_date) THEN 'psikoteknik' END
    ],NULL) AS invalid_docs,
    LEAST(
      CASE WHEN b.license_required THEN b.license_until END,
      CASE WHEN b.src_required THEN b.src_until END,
      CASE WHEN b.psycho_required THEN b.psycho_until END) AS nearest_until
  FROM base b
)
SELECT c.subject, c.license_required, c.src_required, c.psycho_required,
  c.license_until, c.src_until, c.psycho_until, c.psycho_result, c.invalid_docs, c.nearest_until,
  CASE WHEN cardinality(c.invalid_docs)>0 THEN 'pasif'
       WHEN c.nearest_until IS NOT NULL AND c.nearest_until <= current_date + (SELECT warn_days FROM s) THEN 'suresi_yaklasiyor'
       ELSE 'aktif' END AS auto_status,
  c.manual_status, c.manual_reason,
  COALESCE(c.manual_status,
    CASE WHEN cardinality(c.invalid_docs)>0 THEN 'pasif'
         WHEN c.nearest_until IS NOT NULL AND c.nearest_until <= current_date + (SELECT warn_days FROM s) THEN 'suresi_yaklasiyor'
         ELSE 'aktif' END) AS status
FROM calc c;
