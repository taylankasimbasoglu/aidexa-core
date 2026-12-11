CREATE TABLE aidexa_people.calendar_review_history (
 year integer NOT NULL REFERENCES aidexa_people.calendar_review(year),
 version bigint NOT NULL CHECK(version > 0),
 action varchar(12) NOT NULL CHECK(action IN ('review','withdraw')),
 actor varchar(128) NOT NULL,
 reason varchar(500),
 source varchar(500) NOT NULL,
 ramadan date NOT NULL,
 sacrifice date NOT NULL,
 recorded_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(year,version),
 CHECK ((action='withdraw' AND reason IS NOT NULL) OR (action='review' AND reason IS NULL))
);
