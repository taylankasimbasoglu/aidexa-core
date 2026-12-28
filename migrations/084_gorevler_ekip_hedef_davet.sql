-- EXA-109 (kullanici karari 28.12.2026): hedefler ve etkinlik davetleri. Yalniz ekleme; hicbir kayit silinmez.
-- Hedef: bagli gorevler tamamlandikca ilerler; ilerleme saklanmaz, her kisi icin gorebildigi gorevlerden hesaplanir. Silinen hedef listeden duser (aktif=false), kaydi ve gorevleri kalir.
CREATE TABLE aidexa_people.gorev_hedef (
 id uuid PRIMARY KEY, ad varchar(160) NOT NULL CHECK(ad<>''), bitis date NOT NULL,
 sahip varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
 ekleyen varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL,
 aktif boolean NOT NULL DEFAULT true, created_at timestamptz NOT NULL DEFAULT clock_timestamp(), updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX gorev_hedef_sahip ON aidexa_people.gorev_hedef(sahip) WHERE aktif;
ALTER TABLE aidexa_people.staff_task ADD COLUMN hedef uuid REFERENCES aidexa_people.gorev_hedef(id) ON DELETE SET NULL;
CREATE INDEX staff_task_hedef ON aidexa_people.staff_task(hedef) WHERE hedef IS NOT NULL;

-- Davet: etkinligin kendisi mevcut takvim kaydidir (calendar_entry; duzenleyen created_by, gorenler audience_subjects). Burada yalniz kisinin yaniti durur.
CREATE TABLE aidexa_people.gorev_davet (
 etkinlik uuid NOT NULL REFERENCES aidexa_people.calendar_entry(id) ON DELETE CASCADE,
 kisi varchar(128) NOT NULL REFERENCES aidexa_people.person(subject) ON DELETE CASCADE,
 yanit text NOT NULL DEFAULT 'bekliyor' CHECK(yanit IN ('bekliyor','kabul','belki','ret')), yanit_at timestamptz,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), cikarildi_at timestamptz, PRIMARY KEY(etkinlik,kisi)
);
CREATE INDEX gorev_davet_kisi ON aidexa_people.gorev_davet(kisi);
CREATE INDEX calendar_entry_ekleyen ON aidexa_people.calendar_entry(created_by,starts) WHERE created_by IS NOT NULL;

-- Bildirim bir goreve ya da bir etkinlige aittir.
ALTER TABLE aidexa_people.gorev_bildirim ALTER COLUMN gorev DROP NOT NULL;
ALTER TABLE aidexa_people.gorev_bildirim ADD COLUMN etkinlik uuid REFERENCES aidexa_people.calendar_entry(id) ON DELETE CASCADE;
ALTER TABLE aidexa_people.gorev_bildirim ADD CONSTRAINT gorev_bildirim_ait CHECK(num_nonnulls(gorev,etkinlik)=1);
ALTER TABLE aidexa_people.gorev_bildirim DROP CONSTRAINT gorev_bildirim_tur_check;
ALTER TABLE aidexa_people.gorev_bildirim ADD CONSTRAINT gorev_bildirim_tur_check CHECK(tur IN ('atama','onay','asama','yaklasan','gecikme','takili','hatirlatici','davet') AND (tur='davet')=(etkinlik IS NOT NULL));
ALTER TABLE aidexa_people.gorev_ayar DROP CONSTRAINT gorev_ayar_kapali_bildirim_check;
ALTER TABLE aidexa_people.gorev_ayar ADD CONSTRAINT gorev_ayar_kapali_bildirim_check CHECK(kapali_bildirim<@ARRAY['atama','onay','asama','yaklasan','gecikme','takili','hatirlatici','davet']);
