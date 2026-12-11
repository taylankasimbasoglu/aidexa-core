CREATE TABLE aidexa_people.leave_request (
 id uuid PRIMARY KEY, subject varchar(128) NOT NULL REFERENCES aidexa_people.person(subject),
 starts date NOT NULL, ends date NOT NULL CHECK(ends>=starts),
 requested numeric(7,2) NOT NULL CHECK(requested>0),
 charged numeric(7,2) CHECK(charged>0),
 status text NOT NULL CHECK(status IN ('pending','approved','rejected','cancelled','completed')),
 version bigint NOT NULL DEFAULT 1 CHECK(version>0),
 created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
 CHECK(status NOT IN ('approved','completed') OR charged IS NOT NULL)
);
CREATE INDEX leave_request_owner ON aidexa_people.leave_request(subject,starts,ends);
CREATE INDEX leave_request_queue ON aidexa_people.leave_request(status,created_at);
