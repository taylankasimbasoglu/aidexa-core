-- EXA-133 (A-43): Personelin tebliği okuması ve onayı, ekler, kısa sınav, imzalı belge, sorular. Yalnız 093 tablolarına sütun ve yeni tablo ekler.
-- Dosya içeriği 055'teki yöntemle parça parça şifrelenir. Onay, okuma ve imzalı belge kaydı değişmez ve silinmez.
CREATE TABLE aidexa_people.teblig_ayar (
  tek boolean PRIMARY KEY DEFAULT true CHECK (tek),
  ana_sn integer NOT NULL DEFAULT 60 CHECK (ana_sn BETWEEN 0 AND 3600),
  bilgi_sn integer NOT NULL DEFAULT 60 CHECK (bilgi_sn BETWEEN 0 AND 3600),
  onay_sn integer NOT NULL DEFAULT 90 CHECK (onay_sn BETWEEN 0 AND 3600),
  dosya_mb integer CHECK (dosya_mb BETWEEN 1 AND 100000),        -- NULL: sınır yok
  amir_gun integer NOT NULL DEFAULT 1 CHECK (amir_gun BETWEEN 1 AND 365),
  ik_gun integer NOT NULL DEFAULT 3 CHECK (ik_gun BETWEEN 1 AND 365),
  izin_gun integer NOT NULL DEFAULT 3 CHECK (izin_gun BETWEEN 0 AND 60),
  version bigint NOT NULL DEFAULT 1,
  updated_by text, updated_at timestamptz NOT NULL DEFAULT now()
);
INSERT INTO aidexa_people.teblig_ayar DEFAULT VALUES;

ALTER TABLE aidexa_people.teblig ADD COLUMN sinav jsonb NOT NULL DEFAULT '[]' CHECK (jsonb_typeof(sinav) = 'array' AND jsonb_array_length(sinav) <= 3);

-- tur 'ek': hazırlayanın yüklediği ek; 'imza': kişinin imzalı belgesi. Yüklemesi bitmeyen ve hiçbir tebliğe bağlanmayan dosyayı zamanlayıcı siler.
CREATE TABLE aidexa_people.teblig_dosya (
  id uuid PRIMARY KEY,
  tur text NOT NULL CHECK (tur IN ('ek','imza')),
  ad text NOT NULL CHECK (length(ad) BETWEEN 1 AND 120),
  bicim text CHECK (bicim IN ('application/pdf','image/jpeg','image/png')),
  boyut bigint NOT NULL CHECK (boyut > 0),
  parca integer NOT NULL CHECK (parca > 0),
  hazir boolean NOT NULL DEFAULT false,
  created_by text NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
  CHECK (NOT hazir OR bicim IS NOT NULL)
);
CREATE INDEX teblig_dosya_bekleyen ON aidexa_people.teblig_dosya(created_at) WHERE NOT hazir OR tur = 'ek';
CREATE TABLE aidexa_people.teblig_dosya_parca (
  dosya uuid NOT NULL REFERENCES aidexa_people.teblig_dosya(id) ON DELETE CASCADE,
  sira integer NOT NULL CHECK (sira >= 0),
  anahtar_no char(16) NOT NULL REFERENCES aidexa_people.hassas_anahtar(anahtar_no) ON DELETE RESTRICT,
  veri bytea NOT NULL,
  PRIMARY KEY (dosya, sira)
);
CREATE TABLE aidexa_people.teblig_ek (
  teblig uuid NOT NULL REFERENCES aidexa_people.teblig(id),
  dosya uuid NOT NULL REFERENCES aidexa_people.teblig_dosya(id) ON DELETE RESTRICT,
  sira integer NOT NULL,
  tip text NOT NULL CHECK (tip IN ('bilgi','onay')),
  kime uuid,                         -- yalnız bu birim ve altı; NULL: tebliğin bütün muhatapları
  PRIMARY KEY (teblig, dosya)
);
CREATE INDEX teblig_ek_dosya ON aidexa_people.teblig_ek(dosya);
-- Birime özel ekin yayın anında dondurulan kişileri
CREATE TABLE aidexa_people.teblig_ek_kisi (
  teblig uuid NOT NULL, dosya uuid NOT NULL, subject text NOT NULL,
  PRIMARY KEY (teblig, dosya, subject),
  FOREIGN KEY (teblig, dosya) REFERENCES aidexa_people.teblig_ek(teblig, dosya),
  FOREIGN KEY (teblig, subject) REFERENCES aidexa_people.teblig_muhatap(teblig, subject)
);
-- belge: ana metin için tebliğin kendi kimliği, ek için dosya kimliği
CREATE TABLE aidexa_people.teblig_okuma (
  teblig uuid NOT NULL, subject text NOT NULL, belge uuid NOT NULL,
  acildi_at timestamptz NOT NULL DEFAULT clock_timestamp(),
  okundu_at timestamptz,
  PRIMARY KEY (teblig, subject, belge),
  FOREIGN KEY (teblig, subject) REFERENCES aidexa_people.teblig_muhatap(teblig, subject)
);
CREATE TABLE aidexa_people.teblig_onay (
  teblig uuid NOT NULL, subject text NOT NULL,
  beyan text NOT NULL,
  at timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (teblig, subject),
  FOREIGN KEY (teblig, subject) REFERENCES aidexa_people.teblig_muhatap(teblig, subject)
);
CREATE INDEX teblig_onay_kisi ON aidexa_people.teblig_onay(subject);
-- Kişi yanlış belge yüklediyse yenisini yükler; sonuncusu geçerlidir, öncekiler kayıtta kalır.
CREATE TABLE aidexa_people.teblig_imza (
  dosya uuid PRIMARY KEY REFERENCES aidexa_people.teblig_dosya(id) ON DELETE RESTRICT,
  teblig uuid NOT NULL, subject text NOT NULL,
  at timestamptz NOT NULL DEFAULT clock_timestamp(),
  FOREIGN KEY (teblig, subject) REFERENCES aidexa_people.teblig_onay(teblig, subject)
);
CREATE INDEX teblig_imza_kisi ON aidexa_people.teblig_imza(teblig, subject, at);
CREATE TABLE aidexa_people.teblig_soru (
  id uuid PRIMARY KEY,
  teblig uuid NOT NULL, subject text NOT NULL,
  soru text NOT NULL CHECK (length(soru) BETWEEN 1 AND 1000), at timestamptz NOT NULL DEFAULT clock_timestamp(),
  yanit text CHECK (length(yanit) BETWEEN 1 AND 2000), yanitlayan text, yanit_at timestamptz,
  CHECK ((yanit IS NULL) = (yanitlayan IS NULL) AND (yanit IS NULL) = (yanit_at IS NULL)),
  FOREIGN KEY (teblig, subject) REFERENCES aidexa_people.teblig_muhatap(teblig, subject)
);
CREATE INDEX teblig_soru_teblig ON aidexa_people.teblig_soru(teblig, at);
-- Gecikmenin amire ve İK'ya bir kez bildirilmesi için
CREATE TABLE aidexa_people.teblig_uyari (
  teblig uuid NOT NULL, subject text NOT NULL, tur text NOT NULL CHECK (tur IN ('amir','ik')),
  at timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (teblig, subject, tur),
  FOREIGN KEY (teblig, subject) REFERENCES aidexa_people.teblig_muhatap(teblig, subject)
);

CREATE FUNCTION aidexa_people.teblig_sinav_koru() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF OLD.onay_at IS NOT NULL AND NEW.sinav IS DISTINCT FROM OLD.sinav THEN RAISE EXCEPTION 'Onaylanan tebliğin içeriği değişmez'; END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER teblig_sinav_koru BEFORE UPDATE ON aidexa_people.teblig FOR EACH ROW EXECUTE FUNCTION aidexa_people.teblig_sinav_koru();
CREATE FUNCTION aidexa_people.teblig_ek_koru() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF EXISTS (SELECT 1 FROM aidexa_people.teblig t WHERE t.id IN (CASE WHEN TG_OP <> 'INSERT' THEN OLD.teblig END, CASE WHEN TG_OP <> 'DELETE' THEN NEW.teblig END) AND t.onay_at IS NOT NULL)
  THEN RAISE EXCEPTION 'Onaylanan tebliğin ekleri değişmez'; END IF;
  RETURN CASE WHEN TG_OP = 'DELETE' THEN OLD ELSE NEW END;
END $$;
CREATE TRIGGER teblig_ek_koru BEFORE INSERT OR UPDATE OR DELETE ON aidexa_people.teblig_ek FOR EACH ROW EXECUTE FUNCTION aidexa_people.teblig_ek_koru();
CREATE FUNCTION aidexa_people.teblig_ek_kisi_koru() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP <> 'INSERT' OR EXISTS (SELECT 1 FROM aidexa_people.teblig t WHERE t.id = NEW.teblig AND t.yayin_at IS NOT NULL) THEN RAISE EXCEPTION 'Muhatap listesi yayından sonra değişmez'; END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER teblig_ek_kisi_koru BEFORE INSERT OR UPDATE OR DELETE ON aidexa_people.teblig_ek_kisi FOR EACH ROW EXECUTE FUNCTION aidexa_people.teblig_ek_kisi_koru();
-- Tamamlanan dosyanın içeriği değişmez; parça yalnız yükleme sürerken eklenir.
CREATE FUNCTION aidexa_people.teblig_parca_koru() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP = 'UPDATE' OR EXISTS (SELECT 1 FROM aidexa_people.teblig_dosya d WHERE d.id = NEW.dosya AND d.hazir) THEN RAISE EXCEPTION 'Yüklenen dosya değişmez'; END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER teblig_parca_koru BEFORE INSERT OR UPDATE ON aidexa_people.teblig_dosya_parca FOR EACH ROW EXECUTE FUNCTION aidexa_people.teblig_parca_koru();
