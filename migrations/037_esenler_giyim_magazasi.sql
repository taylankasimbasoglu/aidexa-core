-- A-75 (16.12.2026): "Esenler Giyim Magazasi olmalı, Aş Evi değil"; yonetici unvani "Magaza Sorumlusu".
-- 036'daki ASEVI / 'Esenler Aşevi' / 'İşletme Müdürü' birimi GIYIM / 'Esenler Giyim Mağazası' / 'Mağaza Sorumlusu' olur.
-- Birim kimligi (id) degismez; baska tablolar birime id ile baglidir (kod uzerinden referans yok), bu yuzden baglantilar korunur.
-- Birim basi unvani units.manager_title kolonunda tutulur (unit_titles'ta ASEVI satiri yoktur).
-- Idempotent: ikinci kosuda satir degismez. Beklenmeyen durumda RAISE ile durur, hicbir sey degismez (tek transaction).
DO $$
DECLARE a record; g record; old_unit boolean; new_unit boolean;
BEGIN
 SELECT * INTO a FROM aidexa_people.units WHERE code='ASEVI';
 SELECT * INTO g FROM aidexa_people.units WHERE code='GIYIM';
 old_unit := a.id IS NOT NULL; new_unit := g.id IS NOT NULL;
 IF old_unit AND new_unit THEN
  RAISE EXCEPTION 'A-75: hem ASEVI hem GIYIM birimi var; elle birlestirme gerekir, migration durdu';
 ELSIF NOT old_unit AND NOT new_unit THEN
  RAISE EXCEPTION 'A-75: ne ASEVI ne GIYIM birimi var (036 uygulanmamis olabilir); migration durdu';
 END IF;
 IF old_unit THEN
  -- Beklenmeyen ad/unvan/ust birim: elle degistirilmis olabilir, ustune yazma.
  IF a.name IS DISTINCT FROM 'Esenler Aşevi' OR a.manager_title IS DISTINCT FROM 'İşletme Müdürü'
     OR a.parent_id IS DISTINCT FROM (SELECT id FROM aidexa_people.units WHERE code='YAD') THEN
   RAISE EXCEPTION 'A-75: ASEVI birimi beklenen durumda degil (ad=%, unvan=%); migration durdu', a.name, a.manager_title;
  END IF;
  UPDATE aidexa_people.units SET code='GIYIM',name='Esenler Giyim Mağazası',manager_title='Mağaza Sorumlusu',version=version+1 WHERE id=a.id;
 ELSE
  -- GIYIM zaten var: yalniz ust birim dogrulanir, ad/unvan hedefe esitlenir (fark yoksa satir degismez).
  IF g.parent_id IS DISTINCT FROM (SELECT id FROM aidexa_people.units WHERE code='YAD') THEN
   RAISE EXCEPTION 'A-75: GIYIM birimi YAD altinda degil; migration durdu';
  END IF;
  UPDATE aidexa_people.units SET name='Esenler Giyim Mağazası',manager_title='Mağaza Sorumlusu',version=version+1
  WHERE id=g.id AND (name IS DISTINCT FROM 'Esenler Giyim Mağazası' OR manager_title IS DISTINCT FROM 'Mağaza Sorumlusu');
 END IF;
 IF NOT EXISTS (SELECT 1 FROM aidexa_people.titles WHERE name_key='mağaza sorumlusu') THEN
  RAISE EXCEPTION 'A-75: unvan katalogunda Mağaza Sorumlusu yok (031); migration durdu';
 END IF;
END $$;
