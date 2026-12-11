# CORE36 — external evidence audit acceptance
- Install compatible pgAudit in a separate test instance, merge example settings, restart and CREATE EXTENSION pgaudit in the target database. Review volume and privacy before enabling. PostgreSQL LOG messages must reach collector; verify actual output.
- Forward logs to a separately administered append-only destination with restricted access, retention approval, transport encryption and alerting on gaps/configuration changes. No collector destination has been assumed or configured.
- Verify function access followed by ROLLBACK still produces attempt/returned logs, including missing and invalid IDs. Verify direct owner SELECT on evidence table produces pgAudit relation record. Verify no evidence payload or case reference in audit logs; avoid literal sensitive SQL and review other server logging settings.
- Verify owner cannot alter remote retained logs; superuser can still disable future local logging, so monitor heartbeat/configuration externally. No claim of tamper-proof local auditing.
- Earlier pending acceptance documents remain applicable. Do not enable automatic deletion.
