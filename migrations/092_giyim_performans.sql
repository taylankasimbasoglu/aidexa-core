-- EXA-130 (GYP-K01…K10): Giyim Yardımı Hedef ve Performans Takip Sistemi. Yalnız ekleme; mevcut tablo ve kayıt değişmez.
-- Her yıl sıfırdan başlar; önceki yılın açığı devretmez (GYP-K08).
-- Hedef, fark ve aylık devir saklanmaz: takvimden ve buradaki kayıtlardan her açılışta yeniden hesaplanır (portal/giyim_performans/motor.js).
CREATE TABLE aidexa_people.giyim_yil (
 yil smallint PRIMARY KEY CHECK (yil BETWEEN 2027 AND 2100),
 hedef smallint NOT NULL DEFAULT 9 CHECK (hedef BETWEEN 1 AND 999),
 arefe boolean NOT NULL DEFAULT true,
 ramazan date NOT NULL CHECK (EXTRACT(YEAR FROM ramazan)=yil),
 kurban date NOT NULL CHECK (EXTRACT(YEAR FROM kurban)=yil),
 resmi jsonb CHECK (resmi IS NULL OR jsonb_typeof(resmi)='array'),
 kapali jsonb NOT NULL DEFAULT '[]' CHECK (jsonb_typeof(kapali)='array'),
 version bigint NOT NULL DEFAULT 1,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 updated_by varchar(128), updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
COMMENT ON COLUMN aidexa_people.giyim_yil.arefe IS 'Arefe ve yarım günlerde yardım yapılır mı?';
COMMENT ON COLUMN aidexa_people.giyim_yil.resmi IS 'Elle değiştirilmiş resmî ve dini tatil listesi; NULL: kendiliğinden hazırlanan liste';

-- hafta: haftanın o ay içindeki ilk günü. Haftalar Pazartesi başlar ve ay sınırında bölünür; yalnız Pazar olan parça hafta sayılmaz.
CREATE TABLE aidexa_people.giyim_hafta (
 hafta date PRIMARY KEY CHECK (EXTRACT(ISODOW FROM hafta)=1 OR (EXTRACT(DAY FROM hafta)=1 AND EXTRACT(ISODOW FROM hafta)<>7)),
 yil smallint NOT NULL REFERENCES aidexa_people.giyim_yil(yil) CHECK (EXTRACT(YEAR FROM hafta)=yil),
 adet integer NOT NULL CHECK (adet BETWEEN 0 AND 99999),
 updated_by varchar(128) NOT NULL, updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX giyim_hafta_yil ON aidexa_people.giyim_hafta(yil);

CREATE TABLE aidexa_people.giyim_gecmis (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 yil smallint REFERENCES aidexa_people.giyim_yil(yil), konu varchar(20) NOT NULL, -- yil NULL: bütün yıllar için geçerli ayar
 eski jsonb, yeni jsonb, kim varchar(128) NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX giyim_gecmis_yil ON aidexa_people.giyim_gecmis(yil,id);

-- Grafik renkleri herkes için ortaktır ve Ayarlar ekranından değişir (GYP-K09). Tek satır.
CREATE TABLE aidexa_people.giyim_ayar (
 tek boolean PRIMARY KEY DEFAULT true CHECK (tek),
 hedef_renk char(7) NOT NULL DEFAULT '#1d63ed' CHECK (hedef_renk ~ '^#[0-9a-f]{6}$'),
 verilen_renk char(7) NOT NULL DEFAULT '#c2410c' CHECK (verilen_renk ~ '^#[0-9a-f]{6}$'),
 version bigint NOT NULL DEFAULT 1,
 updated_by varchar(128), updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 CHECK (hedef_renk<>verilen_renk)
);
INSERT INTO aidexa_people.giyim_ayar DEFAULT VALUES;

-- Takip 2027'de başlar (GYP-K01). Bayramların ilk günü iki kaynaktan doğrulandı; ekrandan değiştirilebilir.
INSERT INTO aidexa_people.giyim_yil(yil,ramazan,kurban) VALUES (2027,'2027-03-09','2027-05-16');
