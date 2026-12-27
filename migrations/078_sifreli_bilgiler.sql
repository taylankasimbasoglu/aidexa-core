-- EXA-121 / A-272: Admin > Sifreli bilgiler. Yalniz ekleme; mevcut kayit ve yetki degismez.
-- Saglik bilgisi kisi basina ayri secilir. Mevcut atamalarda kapalidir; yalniz 'ik' gorev yetkisinde acilabilir.
ALTER TABLE aidexa_people.duty_assignment ADD COLUMN IF NOT EXISTS health boolean NOT NULL DEFAULT false;
ALTER TABLE aidexa_people.duty_assignment ADD CONSTRAINT duty_assignment_health_ik CHECK(NOT health OR duty_code='ik');

-- Sifreleme anahtarinin yedegi alindi ya da denetlendi. Anahtar, parola ve dosya icerigi yazilmaz.
-- anahtar_ozeti anahtar kimliklerinin ozetidir: anahtar degisince eski yedek gecerli sayilmaz. Uygulama hesabi yalniz ekler ve okur (migrate.py).
CREATE TABLE IF NOT EXISTS aidexa_people.hassas_yedek (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 islem text NOT NULL CHECK(islem IN ('yedek','denetim')),
 sonuc text NOT NULL CHECK(sonuc IN ('tamam','farkli','acilamadi')),
 anahtar_ozeti char(16) NOT NULL CHECK(anahtar_ozeti ~ '^[0-9a-f]{16}$'),
 actor varchar(128) NOT NULL,
 at timestamptz NOT NULL DEFAULT clock_timestamp(),
 CHECK(islem='denetim' OR sonuc='tamam')
);
CREATE INDEX IF NOT EXISTS hassas_yedek_ozet_idx ON aidexa_people.hassas_yedek(anahtar_ozeti,id DESC);
