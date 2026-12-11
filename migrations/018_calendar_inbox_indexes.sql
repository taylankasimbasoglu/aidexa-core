-- Support unread counts and global event revocation; additive only.
CREATE INDEX calendar_notification_unread_subject ON aidexa_people.calendar_notification(subject) WHERE read_at IS NULL;
CREATE INDEX calendar_notification_event_key ON aidexa_people.calendar_notification(notification_key);
