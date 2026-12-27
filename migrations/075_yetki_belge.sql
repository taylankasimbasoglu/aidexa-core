-- A-265 ek: personel belgeleri (kimlik fotokopisi, sozlesme, disiplin eki) rolde ayri secilir. Yalniz ekleme; kimsenin yetkisi degismez.
ALTER TABLE aidexa_people.duty_sensitive DROP CONSTRAINT IF EXISTS duty_sensitive_field_check;
ALTER TABLE aidexa_people.duty_sensitive ADD CONSTRAINT duty_sensitive_field_check CHECK(field IN ('ucret','kimlik','iban','saglik','belge'));
