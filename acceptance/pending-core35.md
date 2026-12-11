# CORE35 server acceptance
- Provision individual restricted LOGIN roles, no membership in owner/runtime roles; grant USAGE on schema and EXECUTE on read_hold_evidence(bigint,text) only. Do not grant table SELECT. Use separate credentials and protected output destination.
- Verify runtime and PUBLIC cannot execute or read archive/audit tables; reader can use function only. Verify actor=session_user, case reference, successful committed access, missing ID and invalid input.
- SQL transaction rollback can erase the function audit while a direct SQL client has already received data. Owner can bypass function. Require trusted CLI-only access or external database audit logging and verify it before declaring comprehensive access auditing complete. Do not expose reader credentials to untrusted users.
- Define audit retention and archive disposal policy with institution. Prior pending acceptance files remain applicable.
