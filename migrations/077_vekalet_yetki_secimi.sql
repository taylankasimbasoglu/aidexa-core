-- EXA-121 / A-266: vekile gececek yetkiler Admin'de tek tek secilir. Yalniz ekleme; mevcut vekalet kayitlari degismez.
-- Secim yapilmamis vekalette satir yoktur. principal ve deputy secim anindaki kisilerdir: vekil degisirse eski secim gecerli sayilmaz.
CREATE TABLE aidexa_people.vekalet_yetki (
 source text NOT NULL CHECK(source IN ('manual','leave')), ref uuid NOT NULL,
 principal varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
 deputy varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
 items text[] NOT NULL DEFAULT '{}' CHECK(cardinality(items)<=1000 AND NOT ('hassas/saglik'=ANY(items))),
 version integer NOT NULL DEFAULT 1, updated_by varchar(128) NOT NULL, updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(source,ref), CHECK(principal<>deputy)
);
CREATE INDEX vekalet_yetki_deputy ON aidexa_people.vekalet_yetki(deputy);
