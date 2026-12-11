CREATE TABLE aidexa_people.calendar_review (
 year integer PRIMARY KEY CHECK(year BETWEEN 2000 AND 2100),
 source varchar(500) NOT NULL,
 ramadan date NOT NULL,
 sacrifice date NOT NULL,
 reviewed_by varchar(128) NOT NULL,
 reviewed_at timestamptz NOT NULL DEFAULT now(),
 version bigint NOT NULL DEFAULT 1,
 CHECK(EXTRACT(YEAR FROM ramadan)=year AND EXTRACT(YEAR FROM sacrifice)=year),
 CHECK(sacrifice-ramadan BETWEEN 68 AND 72)
);
