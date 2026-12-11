CREATE TABLE aidexa_people.support_ticket (
 id uuid PRIMARY KEY, subject text NOT NULL REFERENCES aidexa_people.person(subject),
 category text NOT NULL CHECK(category IN ('hr','it','administration','other')),
 priority text NOT NULL CHECK(priority IN ('normal','high','urgent')),
 title text NOT NULL CHECK(length(title) BETWEEN 1 AND 180),
 description text NOT NULL CHECK(length(description) BETWEEN 1 AND 2000),
 status text NOT NULL DEFAULT 'open' CHECK(status IN ('open','in_progress','waiting','resolved','closed','cancelled')),
 unit_id uuid REFERENCES aidexa_people.units(id),
 version bigint NOT NULL DEFAULT 1, created_at timestamptz NOT NULL DEFAULT now(),
 updated_at timestamptz NOT NULL DEFAULT now(), resolved_at timestamptz,
 CHECK ((status IN ('resolved','closed')) = (resolved_at IS NOT NULL))
);
CREATE INDEX support_owner_idx ON aidexa_people.support_ticket(subject,updated_at DESC,id);
CREATE INDEX support_queue_idx ON aidexa_people.support_ticket(status,category,updated_at DESC,id);
CREATE TABLE aidexa_people.support_event (
 id uuid PRIMARY KEY, ticket_id uuid NOT NULL REFERENCES aidexa_people.support_ticket(id),
 actor text NOT NULL, actor_role text NOT NULL CHECK(actor_role IN ('owner','admin')),
 action text NOT NULL CHECK(action IN ('created','comment','route','start','wait','resolve','close','reopen','cancel')),
 message text NOT NULL CHECK(length(message)<=2000),
 status text NOT NULL CHECK(status IN ('open','in_progress','waiting','resolved','closed','cancelled')),
 created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX support_event_idx ON aidexa_people.support_event(ticket_id,created_at,id);
