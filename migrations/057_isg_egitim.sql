-- EXA-121 (kullanici karari 24.12.2026): ISG ve Uyum ekraninin yasal ve kilitli tanimlari. Yalniz ekleme; sema degismez (tablo: 053).
-- Ornek KKD, gorev, program, olay, tatbikat ve test seti yuklenmez. Bicim ve kurallar: aidexa_people/hr_records.py.
-- Temel ISG egitimi ortak egitim katalogundaki ogedir; ad burada tutulmaz.
DO $$
DECLARE k uuid;
BEGIN
 SELECT COALESCE(merged_into,id) INTO k FROM aidexa_people.trainings
  WHERE name_key=translate(regexp_replace(btrim('İş Sağlığı ve Güvenliği Temel Eğitimi'),'\s+',' ','g'),'ABCÇDEFGĞHIİJKLMNOÖPQRSŞTUÜVWXYZ','abcçdefgğhıijklmnoöpqrsştuüvwxyz');
 IF k IS NULL THEN
  k := gen_random_uuid();
  INSERT INTO aidexa_people.trainings(id,name,name_key,group_id,created_by)
  SELECT k,'İş Sağlığı ve Güvenliği Temel Eğitimi',translate('İş Sağlığı ve Güvenliği Temel Eğitimi','ABCÇDEFGĞHIİJKLMNOÖPQRSŞTUÜVWXYZ','abcçdefgğhıijklmnoöpqrsştuüvwxyz'),g.id,'katalog'
   FROM aidexa_people.training_groups g ORDER BY (g.name='İş Sağlığı, Güvenlik ve İlk Yardım') DESC,g.sort_order,g.name LIMIT 1;
 END IF;
 INSERT INTO aidexa_people.hr_record(id,kind,sort,data,updated_by) VALUES
  (gen_random_uuid(),'egturu',1,jsonb_build_object('kid',k::text,'per','sinif','ay',0,'zor',true,'hedef','all','aktif',true),'system');
END $$;
INSERT INTO aidexa_people.hr_record(id,kind,sort,data,updated_by) VALUES
 (gen_random_uuid(),'mturu',1,'{"ad":"Periyodik muayene","kay":"sinif","ay":0,"ozel6":true,"aktif":true}','system'),
 (gen_random_uuid(),'mturu',2,'{"ad":"İşe giriş muayenesi","kay":"tek","ay":0,"ozel6":false,"aktif":true}','system'),
 (gen_random_uuid(),'mturu',3,'{"ad":"İşe dönüş muayenesi","kay":"tek","ay":0,"ozel6":false,"aktif":true}','system'),
 (gen_random_uuid(),'uyari',1,'{"ad":"Eğitim geçerlilik bitişi","key":"egit","yasal":"Temel İSG: az tehlikeli 5 yıl, tehlikeli 3 yıl (A-56); diğerleri tür tanımından","gun":[30,7,0],"birim":"gün","roller":["isg","by","kisi"],"kanal":["portal","mobil"],"aktif":true}','system'),
 (gen_random_uuid(),'uyari',2,'{"ad":"Periyodik muayene yenileme","key":"saglik","yasal":"Periyot tehlike sınıfına göre; gebe ve 18 yaş altı 6 ay (A-56)","gun":[30,7,0],"birim":"gün","roller":["isg","ik","by","kisi"],"kanal":["portal","mobil"],"aktif":true}','system'),
 (gen_random_uuid(),'uyari',3,'{"ad":"İş kazası SGK bildirimi","key":"sgk","yasal":"Olaydan itibaren 3 iş günü (A-39)","gun":[2,1,0],"birim":"iş günü","roller":["isg","ik"],"kanal":["portal","mobil"],"aktif":true}','system');
