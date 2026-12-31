-- EXA-104 / A-290 (kullanici karari 31.12.2026: "Temsilcilikler şube sorumlusu olacak"):
-- "Şube Sorumlusu" unvan listesine eklenir (grup: Yönetici) ve Temsilcilikler (STB) biriminin yönetici unvanı olur.
-- Yalniz ekleme ve tek birim. Unvan zaten varsa yenisi acilmaz; birime baska unvan secilmisse degismez ve NOTICE ile bildirilir. Kisi, kadro ve rol kaydi degismez.
DO $$
DECLARE k text := translate('Şube Sorumlusu','ABCÇDEFGĞHIİJKLMNOÖPQRSŞTUÜVWXYZ','abcçdefgğhıijklmnoöpqrsştuüvwxyz'); t record; b record;
BEGIN
 INSERT INTO aidexa_people.titles(id,name,name_key,group_id)
 SELECT gen_random_uuid(),'Şube Sorumlusu',k,g.id FROM aidexa_people.title_groups g
 WHERE g.name='Yönetici' AND NOT EXISTS (SELECT 1 FROM aidexa_people.titles WHERE name_key=k);
 IF FOUND THEN
  INSERT INTO aidexa_people.org_log(tab,target,name,op,actor) SELECT 'unvan',id,name,'Unvan eklendi','migration-094' FROM aidexa_people.titles WHERE name_key=k;
 END IF;
 SELECT id,name INTO t FROM aidexa_people.titles WHERE name_key=k AND active AND merged_into IS NULL;
 SELECT id,name,manager_title INTO b FROM aidexa_people.units WHERE code='STB' FOR UPDATE;
 IF t.id IS NULL OR b.id IS NULL THEN RAISE NOTICE '094: unvan kapali ya da STB birimi yok; birim degismedi';
 ELSIF b.manager_title IS NOT NULL THEN RAISE NOTICE '094: Temsilcilikler biriminde yonetici unvani zaten var (%); degismedi',b.manager_title;
 ELSE
  UPDATE aidexa_people.units SET manager_title=t.name,version=version+1 WHERE id=b.id;
  INSERT INTO aidexa_people.org_log(tab,target,name,op,actor) VALUES('birim',b.id,b.name,'Güncellendi: yönetici unvanı','migration-094');
  UPDATE aidexa_people.org_revision SET revision=revision+1 WHERE id=1;
 END IF;
END $$;
