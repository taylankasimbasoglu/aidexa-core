-- EXA-121: gecmis tarihli organizasyon yapisi. Kayit bu migration'in calistigi andan itibaren tutulur; oncesi icin gecmis uydurulmaz.
-- Yalniz eklenen gunluk: her degisiklikte satirin yeni hali yazilir (data NULL: kayit kalkti). Bir gunun yapisi, o gunun sonuna kadarki son satirlardir.
-- Tetikleyici kullanilir; boylece birim, kadro ve atama hangi ekrandan ya da migration'dan degisirse degissin kayit eksik kalmaz.
-- Kisi adi, iletisim ya da baska kisisel bilgi yazilmaz; yalniz kisi kimligi, birimi, unvani ve elle atanan amiri.
CREATE TABLE aidexa_people.org_history (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 kind varchar(10) NOT NULL CHECK(kind IN ('birim','kadro','kisi','unvan','amir')),
 key varchar(200) NOT NULL,
 data jsonb,
 at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX org_history_key_idx ON aidexa_people.org_history(kind,key,id DESC);
CREATE INDEX org_history_at_idx ON aidexa_people.org_history(at);

CREATE FUNCTION aidexa_people.org_history_key(tablo text,r jsonb) RETURNS text LANGUAGE sql IMMUTABLE AS $$
 SELECT CASE tablo WHEN 'units' THEN r->>'id' WHEN 'unit_titles' THEN (r->>'unit_id')||':'||(r->>'title_id')
  WHEN 'person_titles' THEN (r->>'person_subject')||':'||(r->>'title_id') ELSE r->>'subject' END $$;
CREATE FUNCTION aidexa_people.org_history_data(tablo text,r jsonb) RETURNS jsonb LANGUAGE sql IMMUTABLE AS $$
 SELECT CASE tablo
  WHEN 'units' THEN jsonb_build_object('code',r->'code','name',r->'name','parent_id',r->'parent_id','active',r->'active','unit_type_id',r->'unit_type_id','manager_title',r->'manager_title',
   'manager_subject',r->'manager_subject','functional_unit_id',r->'functional_unit_id','city_code',r->'city_code','location_id',r->'location_id','sort_order',r->'sort_order')
  WHEN 'unit_titles' THEN jsonb_build_object('norm',r->'norm','sort_order',r->'sort_order')
  WHEN 'person_titles' THEN '{}'::jsonb
  WHEN 'person_manager' THEN jsonb_build_object('manager_subject',r->'manager_subject','starts',r->'starts')
  ELSE jsonb_build_object('unit_id',r->'unit_id','active',r->'active') END $$;
CREATE FUNCTION aidexa_people.org_history_kind(tablo text) RETURNS text LANGUAGE sql IMMUTABLE AS $$
 SELECT CASE tablo WHEN 'units' THEN 'birim' WHEN 'unit_titles' THEN 'kadro' WHEN 'person_titles' THEN 'unvan' WHEN 'person_manager' THEN 'amir' ELSE 'kisi' END $$;
CREATE FUNCTION aidexa_people.org_history_log() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE e jsonb; y jsonb; ek text; yk text; ed jsonb; yd jsonb; k text:=aidexa_people.org_history_kind(TG_TABLE_NAME);
BEGIN
 IF TG_OP<>'INSERT' THEN e:=to_jsonb(OLD); ek:=aidexa_people.org_history_key(TG_TABLE_NAME,e); ed:=aidexa_people.org_history_data(TG_TABLE_NAME,e); END IF;
 IF TG_OP<>'DELETE' THEN y:=to_jsonb(NEW); yk:=aidexa_people.org_history_key(TG_TABLE_NAME,y); yd:=aidexa_people.org_history_data(TG_TABLE_NAME,y); END IF;
 IF ek IS NOT NULL AND ek IS DISTINCT FROM yk THEN INSERT INTO aidexa_people.org_history(kind,key,data) VALUES(k,ek,NULL); END IF;
 IF yk IS NOT NULL AND (yk IS DISTINCT FROM ek OR yd IS DISTINCT FROM ed) THEN INSERT INTO aidexa_people.org_history(kind,key,data) VALUES(k,yk,yd); END IF;
 RETURN NULL;
END $$;

-- Baslangic satirlari: bugunku yapi.
INSERT INTO aidexa_people.org_history(kind,key,data) SELECT 'birim',aidexa_people.org_history_key('units',to_jsonb(x)),aidexa_people.org_history_data('units',to_jsonb(x)) FROM aidexa_people.units x;
INSERT INTO aidexa_people.org_history(kind,key,data) SELECT 'kadro',aidexa_people.org_history_key('unit_titles',to_jsonb(x)),aidexa_people.org_history_data('unit_titles',to_jsonb(x)) FROM aidexa_people.unit_titles x;
INSERT INTO aidexa_people.org_history(kind,key,data) SELECT 'kisi',aidexa_people.org_history_key('person',to_jsonb(x)),aidexa_people.org_history_data('person',to_jsonb(x)) FROM aidexa_people.person x;
INSERT INTO aidexa_people.org_history(kind,key,data) SELECT 'unvan',aidexa_people.org_history_key('person_titles',to_jsonb(x)),aidexa_people.org_history_data('person_titles',to_jsonb(x)) FROM aidexa_people.person_titles x;
INSERT INTO aidexa_people.org_history(kind,key,data) SELECT 'amir',aidexa_people.org_history_key('person_manager',to_jsonb(x)),aidexa_people.org_history_data('person_manager',to_jsonb(x)) FROM aidexa_people.person_manager x;

CREATE TRIGGER org_history_units AFTER INSERT OR UPDATE OR DELETE ON aidexa_people.units FOR EACH ROW EXECUTE FUNCTION aidexa_people.org_history_log();
CREATE TRIGGER org_history_unit_titles AFTER INSERT OR UPDATE OR DELETE ON aidexa_people.unit_titles FOR EACH ROW EXECUTE FUNCTION aidexa_people.org_history_log();
CREATE TRIGGER org_history_person AFTER INSERT OR UPDATE OR DELETE ON aidexa_people.person FOR EACH ROW EXECUTE FUNCTION aidexa_people.org_history_log();
CREATE TRIGGER org_history_person_titles AFTER INSERT OR UPDATE OR DELETE ON aidexa_people.person_titles FOR EACH ROW EXECUTE FUNCTION aidexa_people.org_history_log();
CREATE TRIGGER org_history_person_manager AFTER INSERT OR UPDATE OR DELETE ON aidexa_people.person_manager FOR EACH ROW EXECUTE FUNCTION aidexa_people.org_history_log();
