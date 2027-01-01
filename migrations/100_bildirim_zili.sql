-- EXA-123 (KAR-062): ortak bildirim zili. Kişinin kendi zil ayarı ve "Sonra hatırlat" kayıtları. Bildirimlerin kendisi kendi yerinde kalır; bu tablolar yalnız görünmeyi düzenler.
CREATE TABLE aidexa_people.bildirim_ayar (
  subject text PRIMARY KEY,
  sus timestamptz,                                                   -- NULL: zil açık; geçmiş zaman: süresi doldu, zil açık
  sus_tur text CHECK (sus_tur IN ('saat','bugun','yarin')),
  kapali text[] NOT NULL DEFAULT '{}' CHECK (cardinality(kapali) <= 30),
  kart boolean NOT NULL DEFAULT true,
  updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
  CHECK ((sus IS NULL) = (sus_tur IS NULL))
);
CREATE TABLE aidexa_people.bildirim_ertele (
  subject text NOT NULL,
  grup text NOT NULL CHECK (length(grup) BETWEEN 1 AND 40),
  anahtar text NOT NULL CHECK (length(anahtar) BETWEEN 1 AND 100),
  bitis timestamptz NOT NULL,
  PRIMARY KEY (subject, grup, anahtar)
);
