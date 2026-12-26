-- EXA-121: IK personel adina izin girer (kim girdigi saklanir) ve izin vekilini degistirir.
-- Yalniz ekleme: eski talepler personelin kendi girisi (entered_by bos) ve amir -> IK akisi sayilir.
ALTER TABLE aidexa_people.leave_request
 ADD COLUMN entered_by varchar(128),
 ADD COLUMN document_ref varchar(120) NOT NULL DEFAULT '',
 -- Talep acildigindaki onay akisi; tur tanimi sonradan degisse de acik talep kendi akisiyla biter.
 ADD COLUMN approval text NOT NULL DEFAULT 'manager_hr' CHECK(approval IN ('manager','manager_hr','hr')),
 ADD COLUMN deputy_by varchar(128),
 ADD COLUMN deputy_at timestamptz;
