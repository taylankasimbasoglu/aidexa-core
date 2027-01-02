-- EXA-144 (FLO-K31): telefondan bildirilen araç arızasında servis firması henüz belli değildir; filo sorumlusu servise teslimden önce seçer. Var olan kayıtlar değişmez.
ALTER TABLE aidexa_people.filo_servis ALTER COLUMN firma DROP NOT NULL;
ALTER TABLE aidexa_people.filo_servis ADD CONSTRAINT filo_servis_firma_gerekli CHECK (firma IS NOT NULL OR durum IN ('Açıldı','Onaylandı','İptal'));
