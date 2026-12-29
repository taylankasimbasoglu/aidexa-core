-- EXA-109 (kullanici karari 28.12.2026): odak sureleri, aliskanliklar ve geri sayimlar. Yalniz ekleme.
-- Yalniz sahibinindir: amir, yonetici ve rapor okumaz; gorev gecmisine, islem kaydina ve bildirime yazilmaz (KVKK). Sahibi silince kayit gercekten silinir.
CREATE TABLE aidexa_people.gorev_odak (
 id uuid PRIMARY KEY, kisi varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
 gorev uuid REFERENCES aidexa_people.staff_task(id) ON DELETE SET NULL, dk smallint NOT NULL CHECK(dk BETWEEN 1 AND 120), created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX gorev_odak_kisi ON aidexa_people.gorev_odak(kisi,created_at DESC);
CREATE INDEX gorev_odak_gorev ON aidexa_people.gorev_odak(gorev) WHERE gorev IS NOT NULL;
CREATE TABLE aidexa_people.gorev_aliskanlik (
 id uuid PRIMARY KEY, kisi varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE, ad varchar(100) NOT NULL CHECK(ad<>''), created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX gorev_aliskanlik_kisi ON aidexa_people.gorev_aliskanlik(kisi);
CREATE TABLE aidexa_people.gorev_aliskanlik_gun (
 aliskanlik uuid NOT NULL REFERENCES aidexa_people.gorev_aliskanlik(id) ON DELETE CASCADE, gun date NOT NULL, PRIMARY KEY(aliskanlik,gun)
);
CREATE TABLE aidexa_people.gorev_geri_sayim (
 id uuid PRIMARY KEY, kisi varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE, ad varchar(100) NOT NULL CHECK(ad<>''), tarih date NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX gorev_geri_sayim_kisi ON aidexa_people.gorev_geri_sayim(kisi);
