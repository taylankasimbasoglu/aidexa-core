-- ISG-K05: Temel ISG egitiminin tekrari az tehlikeli 3, tehlikeli 2 yildir. Yalniz uyari kuralindaki hazir aciklama yazisi duzelir; kayit silinmez, elle degistirilmis yaziya dokunulmaz.
UPDATE aidexa_people.hr_record SET data=jsonb_set(data,'{yasal}','"Temel İSG: az tehlikeli 3 yıl, tehlikeli 2 yıl (İSG-K05); diğerleri tür tanımından"'),version=version+1,updated_at=clock_timestamp()
 WHERE kind='uyari' AND data->>'key'='egit' AND data->>'yasal'='Temel İSG: az tehlikeli 5 yıl, tehlikeli 3 yıl (A-56); diğerleri tür tanımından';
