-- EXA-109 (kullanici karari 28.12.2026): asama sablonlari, otomasyon kurallari ve renk ayarlari. Yalniz ekleme; hicbir kayit silinmez.
-- modul_renk: {modul: '#rrggbb'}; listede olmayan modul varsayilan rengini korur. yuzde_renk: %100, 90-99, 80-89, 50-79, 0-49 araliklarinin rengi.
ALTER TABLE aidexa_people.gorev_ayar ADD COLUMN modul_renk jsonb NOT NULL DEFAULT '{}' CHECK(jsonb_typeof(modul_renk)='object');
ALTER TABLE aidexa_people.gorev_ayar ADD COLUMN yuzde_renk text[] NOT NULL DEFAULT ARRAY['#4caf50','#26c6da','#7e57c2','#ef5b3a','#f2b33d'] CHECK(cardinality(yuzde_renk)=5);

-- adimlar: [{"ad": ..., "kim": kisi ya da null}]; kim bossa asamayi gorevin sorumlusu yapar. Silinen sablon listeden duser (aktif=false).
CREATE TABLE aidexa_people.gorev_sablon (
 id uuid PRIMARY KEY, ad varchar(80) NOT NULL CHECK(ad<>''), adimlar jsonb NOT NULL CHECK(jsonb_typeof(adimlar)='array'),
 aktif boolean NOT NULL DEFAULT true, version integer NOT NULL DEFAULT 1, updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);

-- Kural yalniz bir ekran islemiyle calisir; zamanlayici yoktur. kuran: kuralin adina calistigi kisi; kural onun gorebildigi ve degistirebildigi gorevlerde is gorur.
-- tur: 'kural' tek satirlik kural, 'akis' kosullu akis. Silinen kural calismaz ve listeden duser (silindi_at), kaydi kalir.
CREATE TABLE aidexa_people.gorev_otomasyon (
 id uuid PRIMARY KEY, tur text NOT NULL CHECK(tur IN ('kural','akis')), ad varchar(80) NOT NULL DEFAULT '',
 tetik text NOT NULL CHECK(tetik IN ('durum','olustur')), durum text CHECK(durum IN ('new','doing','blocked','review','done')),
 kosul text CHECK(kosul IN ('oncelik','modul','sorumlu')), deger varchar(128),
 dogru text NOT NULL CHECK(dogru IN ('bildir','izleyen','kritik','acil','bugun','takip')), yanlis text CHECK(yanlis IN ('bildir','izleyen','kritik','acil','bugun','takip')),
 aktif boolean NOT NULL DEFAULT true, kuran varchar(128) REFERENCES aidexa_people.person(subject) ON DELETE SET NULL,
 version integer NOT NULL DEFAULT 1, created_at timestamptz NOT NULL DEFAULT clock_timestamp(), updated_at timestamptz NOT NULL DEFAULT clock_timestamp(), silindi_at timestamptz,
 CHECK((tetik='durum')=(durum IS NOT NULL)), CHECK((kosul IS NULL)=(deger IS NULL)), CHECK(yanlis IS NULL OR kosul IS NOT NULL), CHECK((tur='akis')=(ad<>''))
);
CREATE INDEX gorev_otomasyon_tetik ON aidexa_people.gorev_otomasyon(tetik,durum) WHERE aktif AND silindi_at IS NULL;

-- Otomasyonun actigi takip gorevi: hangi kural, hangi gorevden. Bir kural bir gorevden en cok bir takip gorevi acar; takip gorevinden yeni takip dogmaz.
ALTER TABLE aidexa_people.staff_task ADD COLUMN otomasyon uuid REFERENCES aidexa_people.gorev_otomasyon(id) ON DELETE SET NULL;
ALTER TABLE aidexa_people.staff_task ADD COLUMN otomasyon_kaynagi uuid REFERENCES aidexa_people.staff_task(id) ON DELETE SET NULL;
CREATE UNIQUE INDEX staff_task_otomasyon ON aidexa_people.staff_task(otomasyon,otomasyon_kaynagi) WHERE otomasyon IS NOT NULL AND otomasyon_kaynagi IS NOT NULL;

ALTER TABLE aidexa_people.gorev_bildirim DROP CONSTRAINT gorev_bildirim_tur_check;
ALTER TABLE aidexa_people.gorev_bildirim ADD CONSTRAINT gorev_bildirim_tur_check CHECK(tur IN ('atama','onay','asama','yaklasan','gecikme','takili','hatirlatici','davet','otomasyon') AND (tur='davet')=(etkinlik IS NOT NULL));
ALTER TABLE aidexa_people.gorev_ayar DROP CONSTRAINT gorev_ayar_kapali_bildirim_check;
ALTER TABLE aidexa_people.gorev_ayar ADD CONSTRAINT gorev_ayar_kapali_bildirim_check CHECK(kapali_bildirim<@ARRAY['atama','onay','asama','yaklasan','gecikme','takili','hatirlatici','davet','otomasyon']);
