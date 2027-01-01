-- EXA-150 (A-43): Numara serileri, belge tasarımı, hazır belge, unvana göre yetki ve kütüphane kayıtları. 093 ve 095 tablolarını genişletir; kayıt silmez.
-- Verilen numara değişmez ve başka belgede kullanılmaz: sıradaki numara, verilmiş en yüksek numaranın altına inemez.
CREATE TABLE aidexa_people.teblig_seri (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  ad text NOT NULL CHECK (length(ad) BETWEEN 1 AND 40),
  kod text NOT NULL UNIQUE CHECK (kod ~ '^[A-ZÇĞİÖŞÜ0-9]{2,5}$'),
  basamak integer NOT NULL DEFAULT 4 CHECK (basamak BETWEEN 3 AND 5),
  yil text NOT NULL DEFAULT 'bas' CHECK (yil IN ('bas','dvm','yok')),  -- her yıl 1'den, yıl yazılır sıra sürer, yıl yazılmaz
  version bigint NOT NULL DEFAULT 1,
  updated_by text, updated_at timestamptz NOT NULL DEFAULT now()
);
INSERT INTO aidexa_people.teblig_seri(ad,kod) VALUES ('Tebliğ','TBL'),('Talimat','TLM');

-- yil 0: yıla bağlı olmayan sıra. son: sıradaki numaranın bir eksiği; verilen: gerçekten verilmiş en yüksek numara
ALTER TABLE aidexa_people.teblig_sayac ADD COLUMN seri uuid REFERENCES aidexa_people.teblig_seri(id), ADD COLUMN verilen integer;
UPDATE aidexa_people.teblig_sayac SET verilen = son, seri = (SELECT id FROM aidexa_people.teblig_seri WHERE kod = 'TBL');
ALTER TABLE aidexa_people.teblig_sayac DROP CONSTRAINT teblig_sayac_pkey, DROP CONSTRAINT teblig_sayac_son_check,
  ALTER COLUMN seri SET NOT NULL, ALTER COLUMN verilen SET NOT NULL, ALTER COLUMN verilen SET DEFAULT 0,
  ADD PRIMARY KEY (seri, yil), ADD CONSTRAINT teblig_sayac_sira CHECK (verilen >= 0 AND son >= verilen);

ALTER TABLE aidexa_people.teblig_tur ADD COLUMN seri uuid REFERENCES aidexa_people.teblig_seri(id);
UPDATE aidexa_people.teblig_tur t SET seri = s.id FROM aidexa_people.teblig_seri s WHERE s.kod = CASE WHEN t.ad LIKE '%Talimat%' THEN 'TLM' ELSE 'TBL' END;
ALTER TABLE aidexa_people.teblig_tur ALTER COLUMN seri SET NOT NULL;

-- Kurum logosu: yüklenen değişmez; yayımlanmış belge, onaylandığı günkü logoyu gösterir.
CREATE TABLE aidexa_people.teblig_logo (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  bicim text NOT NULL CHECK (bicim IN ('image/png','image/jpeg')),
  veri bytea NOT NULL CHECK (octet_length(veri) <= 307200),
  created_by text NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE aidexa_people.teblig_duzen (
  tek boolean PRIMARY KEY DEFAULT true CHECK (tek),
  kisaltma text NOT NULL DEFAULT 'DFD' CHECK (kisaltma ~ '^[A-ZÇĞİÖŞÜ0-9]{2,6}$'),
  ayrac text NOT NULL DEFAULT '-' CHECK (ayrac IN ('-','.','/')),
  rev text NOT NULL DEFAULT 'R' CHECK (rev IN ('R','Rev.')),
  talimat_seri uuid NOT NULL REFERENCES aidexa_people.teblig_seri(id),
  kurum text NOT NULL DEFAULT 'Deniz Feneri Derneği' CHECK (length(kurum) BETWEEN 1 AND 120),
  logo_yer text NOT NULL DEFAULT 'sol' CHECK (logo_yer IN ('sol','orta','yok')),
  logo uuid REFERENCES aidexa_people.teblig_logo(id),
  renk text NOT NULL DEFAULT '#1147b8' CHECK (renk ~ '^#[0-9a-f]{6}$'),
  alanlar text[] NOT NULL DEFAULT '{yayin,yururluk,rev,revTarih,kisiler,sayfa}' CHECK (alanlar <@ '{yayin,yururluk,rev,revTarih,kisiler,sayfa}'),
  alt_bilgi text NOT NULL DEFAULT 'Basılı kopya kontrolsüzdür. Güncel sürüm AIDEXA kütüphanesindedir.' CHECK (length(alt_bilgi) <= 200),
  version bigint NOT NULL DEFAULT 1,
  updated_by text, updated_at timestamptz NOT NULL DEFAULT now()
);
INSERT INTO aidexa_people.teblig_duzen(talimat_seri) SELECT id FROM aidexa_people.teblig_seri WHERE kod = 'TLM';

-- belge: dışarıda hazırlanan ana belge. tasarim: onaylandığı andaki belge düzeni.
ALTER TABLE aidexa_people.teblig DROP CONSTRAINT teblig_no_check, ADD CONSTRAINT teblig_no_check CHECK (no ~ '^\S{5,60}$'),
  ADD COLUMN belge uuid REFERENCES aidexa_people.teblig_dosya(id) ON DELETE RESTRICT, ADD COLUMN tasarim jsonb,
  ADD COLUMN degisiklik text NOT NULL DEFAULT '' CHECK (length(degisiklik) <= 500);
CREATE INDEX teblig_belge ON aidexa_people.teblig(belge) WHERE belge IS NOT NULL;
CREATE FUNCTION aidexa_people.teblig_belge_koru() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF OLD.onay_at IS NOT NULL AND (NEW.belge, NEW.tasarim, NEW.degisiklik) IS DISTINCT FROM (OLD.belge, OLD.tasarim, OLD.degisiklik) THEN RAISE EXCEPTION 'Onaylanan tebliğin içeriği değişmez'; END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER teblig_belge_koru BEFORE UPDATE ON aidexa_people.teblig FOR EACH ROW EXECUTE FUNCTION aidexa_people.teblig_belge_koru();

-- kaynak: tebliğ, Doküman Yönetimi'ndeki dokümanın bu sürümüne bağlıdır (DOC-K07); içerik kopyalanmaz.
ALTER TABLE aidexa_people.teblig_dosya ADD COLUMN kaynak uuid REFERENCES aidexa_people.dokuman_dosya(id) ON DELETE RESTRICT,
  ADD CONSTRAINT teblig_dosya_kaynak CHECK (kaynak IS NULL OR (hazir AND tur = 'ek' AND parca = 1));

-- Doküman Yönetimi'ndeki sürekli talimatın numarası; talimat silinse de numara boşa çıkmaz.
CREATE TABLE aidexa_people.talimat_no (
  talimat uuid PRIMARY KEY,
  no text NOT NULL UNIQUE,
  created_by text NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
);

-- Hazırlama ve onay yetkisi kişiye değil unvana verilir; o unvandaki kişi değişince yetki kendiliğinden geçer.
CREATE TABLE aidexa_people.teblig_yetki (
  title_id uuid PRIMARY KEY REFERENCES aidexa_people.titles(id) ON DELETE CASCADE,
  hazirlar boolean NOT NULL, onaylar boolean NOT NULL,
  kapsam text NOT NULL DEFAULT 'kurum' CHECK (kapsam IN ('kurum','kendi_lokasyon','kendi_birim')),
  version bigint NOT NULL DEFAULT 1,
  updated_by text NOT NULL, updated_at timestamptz NOT NULL DEFAULT now()
);

-- Kütüphaneden her açma, yazdırma ve indirme
CREATE TABLE aidexa_people.teblig_erisim (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  teblig uuid NOT NULL REFERENCES aidexa_people.teblig(id),
  dosya uuid, actor text NOT NULL, islem text NOT NULL CHECK (islem IN ('ac','yazdir','dosya')),
  at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX teblig_erisim_teblig ON aidexa_people.teblig_erisim(teblig, id);

-- Değişmeyen kayıtlar: numara, logo ve erişim satırı
CREATE FUNCTION aidexa_people.teblig_degismez() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN RAISE EXCEPTION 'Bu kayıt değişmez ve silinmez'; END $$;
CREATE TRIGGER talimat_no_koru BEFORE UPDATE OR DELETE ON aidexa_people.talimat_no FOR EACH ROW EXECUTE FUNCTION aidexa_people.teblig_degismez();
CREATE TRIGGER teblig_logo_koru BEFORE UPDATE OR DELETE ON aidexa_people.teblig_logo FOR EACH ROW EXECUTE FUNCTION aidexa_people.teblig_degismez();
CREATE TRIGGER teblig_erisim_koru BEFORE UPDATE OR DELETE ON aidexa_people.teblig_erisim FOR EACH ROW EXECUTE FUNCTION aidexa_people.teblig_degismez();

-- Sürekli talimatın gözden geçirilmesi. gozden_ay: kurumun aralığı (boşsa hatırlatma yok). talimat_aralik: talimata özel aralık; 0 kapatır, boş kurum ayarına döner.
ALTER TABLE aidexa_people.teblig_ayar ADD COLUMN gozden_ay integer DEFAULT 12 CHECK (gozden_ay BETWEEN 1 AND 120);
CREATE TABLE aidexa_people.talimat_aralik (
  talimat uuid PRIMARY KEY,
  ay integer CHECK (ay BETWEEN 0 AND 120),
  updated_by text NOT NULL, updated_at timestamptz NOT NULL DEFAULT now()
);
-- "Gözden geçirildi, değişiklik yok": hangi sürüm, kim, ne zaman. Personelden yeniden onay istenmez.
CREATE TABLE aidexa_people.talimat_gozden (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  talimat uuid NOT NULL,
  dosya uuid NOT NULL REFERENCES aidexa_people.dokuman_dosya(id) ON DELETE RESTRICT,
  actor text NOT NULL, aciklama text NOT NULL DEFAULT '' CHECK (length(aciklama) <= 300),
  gun date NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp(),
  UNIQUE (dosya, gun)
);
CREATE INDEX talimat_gozden_talimat ON aidexa_people.talimat_gozden(talimat, id);
CREATE TRIGGER talimat_gozden_koru BEFORE UPDATE OR DELETE ON aidexa_people.talimat_gozden FOR EACH ROW EXECUTE FUNCTION aidexa_people.teblig_degismez();
