CREATE TABLE aidexa_people.calendar_entry (
 id uuid PRIMARY KEY, kind text NOT NULL CHECK(kind IN ('religious_holiday','event','institutional')),
 title varchar(180) NOT NULL, starts date NOT NULL, ends date NOT NULL CHECK(ends>=starts),
 half_day boolean NOT NULL DEFAULT false, source varchar(500) NOT NULL,
 active boolean NOT NULL DEFAULT false, version bigint NOT NULL DEFAULT 1,
 CHECK(NOT half_day OR starts=ends)
);
