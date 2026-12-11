CREATE TABLE aidexa_people.calendar_source_candidate (
 source text NOT NULL CHECK (length(source)<=500),
 year integer NOT NULL CHECK (year BETWEEN 2000 AND 2100),
 ramadan date NOT NULL,
 sacrifice date NOT NULL,
 first_seen timestamptz NOT NULL DEFAULT now(),
 last_seen timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(source,year,ramadan,sacrifice),
 CHECK (extract(year FROM ramadan)=year),
 CHECK (sacrifice-ramadan BETWEEN 68 AND 72)
);
