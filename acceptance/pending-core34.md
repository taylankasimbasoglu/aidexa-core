# Deferred server acceptance
- Isolated PostgreSQL 16: migrations 001–018, repeat migration, runtime grants, targeted audience and recursive units, transfer reconciliation, legacy read-state migration, concurrent revocation and worker, retention preview/deletion/audit, query plans and load.
- Keycloak: actual callback, session expiry, MFA, CSRF, role boundaries and 29 existing application access checks.
- Browser: approved V8/V10, notification filters, pagination, counts, polling, multi-target preview and authorization changes.
- Deployment: backup, rollback rehearsal, worker/timer permissions and controlled staging acceptance before production.
- Retention: institutional approval and legal hold/audit retention design before enabling deletion.

CORE32: MFA/CSRF, politika ortam değişkeni eşleşmesi, önizleme sorgusu ve tarayıcı kabulü bekliyor.

CORE33: migration 019, owner-only hold insertion/removal, concurrent hold and retention, runtime SELECT-only grants, audit preview/apply and backup. Holds protect scheduled retention only; cancellation, account deletion and legacy reconciliation can still remove inbox rows. Separate restricted evidence archive and legal approval required before treating holds as comprehensive legal preservation. Audit cleanup is manual, owner-only; external execution log and audit hold policy pending.

CORE34: migration 020; verify snapshot on hold creation, rollback on missing notification, archive survival after hold release and person cascade, runtime denial of archive SELECT/UPDATE/DELETE, owner access audit, backup encryption and approved archive disposal. Existing missing originals require manual reconciliation. No production activation or archive disposal approved.
