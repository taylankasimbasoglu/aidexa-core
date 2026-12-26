-- EXA-121: Organizasyon Tanimlari ve Semasi ekranlarinda kapali kalan alanlarin kaydi. Yalniz ekler; mevcut kayit silinmez, degismez.
-- 1) Lokasyonlar: tur, sehir, adres, bagli oldugu yer. Birim bir lokasyona baglanir (units.location_id); hava durumu icin units.city_code yerinde kalir.
CREATE TABLE aidexa_people.location (
 id uuid PRIMARY KEY,
 name varchar(120) NOT NULL UNIQUE CHECK(length(btrim(name))>0),
 kind varchar(20) NOT NULL CHECK(kind IN ('merkez','sube','temsilcilik')),
 city_code varchar(40) REFERENCES aidexa_people.city(code) ON DELETE RESTRICT,
 address varchar(300) NOT NULL DEFAULT '',
 parent_id uuid REFERENCES aidexa_people.location(id) ON DELETE RESTRICT,
 active boolean NOT NULL DEFAULT true,
 version bigint NOT NULL DEFAULT 1 CHECK(version>0),
 updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 CHECK(parent_id IS DISTINCT FROM id)
);
ALTER TABLE aidexa_people.units ADD COLUMN location_id uuid REFERENCES aidexa_people.location(id) ON DELETE RESTRICT;
CREATE INDEX units_location_idx ON aidexa_people.units(location_id) WHERE location_id IS NOT NULL;
-- Ilk lokasyonlar uydurulmaz: birim agacindaki Genel Mudurluk, Sube ve Temsilcilik birimlerinden gelir. Adres bilinmedigi icin bos kalir.
CREATE TEMP TABLE lok_063 ON COMMIT DROP AS
 SELECT DISTINCT ON (ad) u.id AS unit_id,gen_random_uuid() AS id,ad,CASE t.code WHEN 'GENEL_MUDURLUK' THEN 'merkez' WHEN 'SUBE' THEN 'sube' ELSE 'temsilcilik' END AS kind,u.city_code,u.active
 FROM aidexa_people.units u JOIN aidexa_people.unit_types t ON t.id=u.unit_type_id,
 LATERAL (SELECT left(CASE WHEN t.code='GENEL_MUDURLUK' THEN 'Genel Merkez' ELSE btrim(u.name) END,120) AS ad) a
 WHERE t.code IN ('GENEL_MUDURLUK','SUBE','TEMSILCILIK') ORDER BY ad,u.active DESC,u.sort_order,u.id;
INSERT INTO aidexa_people.location(id,name,kind,city_code,active) SELECT id,ad,kind,city_code,active FROM lok_063;
-- Birimin lokasyonu ve lokasyonun bagli oldugu yer: agacta yukari dogru en yakin lokasyon.
CREATE TEMP TABLE zincir_063 ON COMMIT DROP AS
 WITH RECURSIVE z(unit_id,ust,derinlik) AS (
  SELECT id,id,0 FROM aidexa_people.units
  UNION ALL SELECT z.unit_id,u.parent_id,z.derinlik+1 FROM z JOIN aidexa_people.units u ON u.id=z.ust WHERE u.parent_id IS NOT NULL AND z.derinlik<50)
 SELECT z.unit_id,z.derinlik,l.id AS location_id FROM z JOIN lok_063 l ON l.unit_id=z.ust;
UPDATE aidexa_people.units u SET location_id=s.location_id
 FROM (SELECT DISTINCT ON (unit_id) unit_id,location_id FROM zincir_063 ORDER BY unit_id,derinlik) s WHERE s.unit_id=u.id;
UPDATE aidexa_people.location l SET parent_id=s.location_id
 FROM (SELECT DISTINCT ON (b.id) b.id,z.location_id FROM lok_063 b JOIN zincir_063 z ON z.unit_id=b.unit_id AND z.location_id<>b.id ORDER BY b.id,z.derinlik) s WHERE s.id=l.id;

-- 2) Norm kadro sayisi. NULL: sayi girilmemis; mevcut satirlara sayi uydurulmaz.
ALTER TABLE aidexa_people.unit_titles
 ADD COLUMN norm integer CHECK(norm BETWEEN 0 AND 999),
 ADD COLUMN version bigint NOT NULL DEFAULT 1 CHECK(version>0);

-- 3) Semada gizlenen pozisyonlar: kurum genelinde tek liste. Anahtarlar: k:<kisi> ya da b:<birim>:<unvan>:<sira>.
CREATE TABLE aidexa_people.org_chart_hidden (
 id integer PRIMARY KEY CHECK(id=1),
 items jsonb NOT NULL DEFAULT '[]' CHECK(jsonb_typeof(items)='array'),
 version bigint NOT NULL DEFAULT 1 CHECK(version>0)
);
INSERT INTO aidexa_people.org_chart_hidden(id) VALUES(1);

-- 4) "Son degisiklikler" listesi. Denetim tablosu (audit) uygulama rolune bilerek kapalidir; bu ayri gunluge yalniz eklenir ve okunur.
CREATE TABLE aidexa_people.org_log (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 tab varchar(10) NOT NULL CHECK(tab IN ('lok','birim','tur','unvan','kadro')),
 target uuid NOT NULL, name varchar(200) NOT NULL, op varchar(300) NOT NULL CHECK(length(btrim(op))>0),
 actor varchar(128) NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX org_log_tab_idx ON aidexa_people.org_log(tab,id DESC);
-- Daha once denetim kaydina yazilmis gercek islemler listeye alinir; o kayitlarda degisen alan yazmadigi icin yalniz islem adi gorunur.
INSERT INTO aidexa_people.org_log(tab,target,name,op,actor,created_at)
SELECT CASE WHEN a.action LIKE 'unit_type.%' THEN 'tur' WHEN a.action LIKE 'unit.%' THEN 'birim' ELSE 'unvan' END,a.target::uuid,
 left(COALESCE(u.name,y.name,t.name,'Silinmiş kayıt'),200),
 CASE WHEN a.action LIKE '%.delete' THEN 'Silindi' WHEN a.action LIKE 'title.merge%' THEN 'Birleştirildi' WHEN a.action='title.create' THEN 'Unvan eklendi' WHEN a.action='title.update' THEN 'Güncellendi' ELSE 'Kaydedildi' END,
 a.actor,a.created_at
FROM aidexa_people.audit a
LEFT JOIN aidexa_people.units u ON a.action LIKE 'unit.%' AND u.id::text=a.target
LEFT JOIN aidexa_people.unit_types y ON a.action LIKE 'unit_type.%' AND y.id::text=a.target
LEFT JOIN aidexa_people.titles t ON a.action LIKE 'title.%' AND t.id::text=a.target
WHERE (a.action IN ('unit.upsert','unit_type.upsert','unit_type.delete','title.create','title.update','title.delete') OR a.action LIKE 'title.merge%')
 AND a.target ~ '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$' ORDER BY a.id;
