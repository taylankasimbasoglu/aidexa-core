"""Explicit, non-destructive migration. Run once with separate owner DSN, not app DSN."""
import os,hashlib,re
from pathlib import Path

def main():
    import psycopg
    from psycopg import sql
    dsn=os.environ['AIDEXA_PEOPLE_MIGRATION_DSN']; role=os.environ['AIDEXA_PEOPLE_RUNTIME_ROLE']
    if not re.fullmatch(r'[a-z_][a-z0-9_]{0,62}',role): raise ValueError('Invalid role')
    with psycopg.connect(dsn,connect_timeout=5) as c:
        c.add_notice_handler(lambda n:print('NOTICE',n.message_primary) if n.message_primary[:1].isdigit() else None)
        c.execute('SELECT pg_advisory_xact_lock(8216000)')
        user=c.execute('SELECT current_user').fetchone()[0]
        if user==role: raise ValueError('Migration and runtime roles must differ')
        info=c.execute('SELECT rolsuper,rolcreaterole,rolcreatedb,rolbypassrls,rolreplication,rolcanlogin FROM pg_roles WHERE rolname=%s',(role,)).fetchone()
        if not info or any(info[:5]) or not info[5]: raise ValueError('Runtime role must exist with restricted login privileges')
        c.execute('CREATE SCHEMA IF NOT EXISTS aidexa_people')
        c.execute('CREATE TABLE IF NOT EXISTS aidexa_people.schema_migrations (name text PRIMARY KEY, sha256 text NOT NULL, applied_at timestamptz NOT NULL DEFAULT now())')
        for p in sorted(Path(__file__).resolve().parent.joinpath('migrations').glob('*.sql')):
            raw=p.read_bytes(); sha=hashlib.sha256(raw).hexdigest(); old=c.execute('SELECT sha256 FROM aidexa_people.schema_migrations WHERE name=%s',(p.name,)).fetchone()
            if old:
                if old[0]!=sha: raise RuntimeError('Migration checksum mismatch: '+p.name)
                continue
            c.execute(raw.decode()); c.execute('INSERT INTO aidexa_people.schema_migrations(name,sha256) VALUES(%s,%s)',(p.name,sha));print('Applied',p.name)
        r=sql.Identifier(role)
        c.execute('REVOKE ALL ON SCHEMA aidexa_people FROM PUBLIC')
        c.execute(sql.SQL('GRANT USAGE ON SCHEMA aidexa_people TO {}').format(r))
        for table,priv in {'attendance_day': 'SELECT,INSERT,UPDATE,DELETE', 'attendance_entry': 'SELECT,INSERT,UPDATE', 'attendance_correction': 'SELECT,INSERT,UPDATE', 'overtime_request': 'SELECT,INSERT,UPDATE', 'attendance_log': 'SELECT,INSERT', 'recruitment_definition': 'SELECT,INSERT,UPDATE,DELETE', 'position_request': 'SELECT,INSERT,UPDATE,DELETE', 'position_approval': 'SELECT,INSERT', 'candidate': 'SELECT,INSERT,UPDATE,DELETE', 'candidate_note': 'SELECT,INSERT', 'candidate_task': 'SELECT,INSERT,DELETE', 'recruitment_log': 'SELECT,INSERT', 'onboarding_plan': 'SELECT,INSERT,UPDATE', 'onboarding_notice': 'SELECT,INSERT,DELETE', 'onboarding_task': 'SELECT,INSERT,DELETE', 'hr_record': 'SELECT,INSERT,UPDATE,DELETE', 'hr_record_log': 'SELECT,INSERT', 'staff_delegation': 'SELECT,INSERT,UPDATE', 'hr_definition': 'SELECT,INSERT,UPDATE,DELETE', 'hr_definition_log': 'SELECT,INSERT', 'staff_task': 'SELECT,INSERT,UPDATE', 'document_request': 'SELECT,INSERT,UPDATE', 'units': 'SELECT,INSERT,UPDATE', 'vehicle_notice_settings': 'SELECT,UPDATE', 'driving_license': 'SELECT,INSERT,UPDATE,DELETE', 'driving_license_class': 'SELECT,INSERT,UPDATE,DELETE', 'src_certificate': 'SELECT,INSERT,UPDATE,DELETE', 'psychotechnic': 'SELECT,INSERT,UPDATE,DELETE', 'vehicle_authority': 'SELECT,INSERT,UPDATE', 'vehicle_authority_status': 'SELECT', 'unit_types': 'SELECT,INSERT,UPDATE,DELETE', 'used_registry_numbers': 'SELECT,INSERT', 'title_groups': 'SELECT', 'titles': 'SELECT,INSERT,UPDATE,DELETE', 'person_titles': 'SELECT,INSERT,DELETE', 'unit_titles': 'SELECT', 'training_groups': 'SELECT', 'trainings': 'SELECT,INSERT,UPDATE,DELETE', 'competency_groups': 'SELECT', 'competencies': 'SELECT,INSERT,UPDATE,DELETE', 'training_sessions': 'SELECT,INSERT,UPDATE', 'training_participants': 'SELECT,INSERT,UPDATE', 'person': 'SELECT,INSERT,UPDATE', 'family_day': 'SELECT,INSERT,UPDATE,DELETE', 'family_request': 'SELECT,INSERT,UPDATE', 'preference': 'SELECT,INSERT,UPDATE', 'leave_balance': 'SELECT,INSERT,UPDATE', 'leave_request': 'SELECT,INSERT,UPDATE', 'leave_type': 'SELECT', 'org_revision': 'SELECT,UPDATE', 'audit': 'INSERT', 'person_detail': 'SELECT,INSERT,UPDATE', 'person_photo': 'SELECT,INSERT,UPDATE', 'career_movement': 'SELECT,INSERT', 'external_experience': 'SELECT,INSERT,UPDATE,DELETE', 'person_manager': 'SELECT,INSERT,UPDATE,DELETE', 'duty': 'SELECT,INSERT,UPDATE', 'duty_assignment': 'SELECT,INSERT,UPDATE', 'life_news': 'SELECT,INSERT,UPDATE', 'life_reaction': 'SELECT,INSERT', 'recognition': 'SELECT,INSERT,UPDATE', 'social_read': 'SELECT,INSERT', 'content': 'SELECT,INSERT,UPDATE', 'content_history': 'SELECT,INSERT', 'source_status': 'SELECT,INSERT,UPDATE', 'calendar_entry': 'SELECT,INSERT,UPDATE', 'calendar_source_candidate': 'SELECT,INSERT,UPDATE', 'calendar_publication_history': 'SELECT,INSERT', 'calendar_coverage': 'SELECT', 'calendar_coverage_history': 'SELECT', 'calendar_review': 'SELECT,INSERT,UPDATE', 'calendar_review_history': 'SELECT,INSERT', 'calendar_notification': 'SELECT,INSERT,UPDATE,DELETE', 'notification_retention_log': 'INSERT', 'notification_retention_hold': 'SELECT', 'city': 'SELECT,INSERT,UPDATE', 'city_image': 'SELECT,INSERT,UPDATE', 'city_default_image': 'SELECT,UPDATE', 'city_weather': 'SELECT,INSERT,UPDATE', 'city_weather_status': 'SELECT,INSERT,UPDATE', 'learning_record': 'SELECT,INSERT,UPDATE', 'skill_record': 'SELECT,INSERT,UPDATE', 'support_ticket': 'SELECT,INSERT,UPDATE', 'support_event': 'SELECT,INSERT', 'staff_feedback': 'SELECT,INSERT,UPDATE', 'staff_survey': 'SELECT,INSERT,UPDATE', 'staff_survey_participation': 'SELECT,INSERT', 'staff_survey_tally': 'SELECT,INSERT,UPDATE', 'release_notes': 'SELECT,INSERT,UPDATE,DELETE', 'release_note_items': 'SELECT,INSERT,UPDATE,DELETE', 'release_note_reads': 'SELECT,INSERT,UPDATE', 'theme_revision': 'SELECT,INSERT,UPDATE', 'theme_active': 'SELECT,INSERT,UPDATE', 'theme_user_choice': 'SELECT,INSERT,UPDATE,DELETE', 'theme_audit': 'SELECT,INSERT', 'theme_logo_asset': 'SELECT,INSERT', 'theme_logo_revision': 'SELECT,INSERT,UPDATE', 'theme_logo_active': 'SELECT,UPDATE', 'theme_notification': 'SELECT,INSERT', 'theme_notification_read': 'SELECT,INSERT', 'hassas_anahtar': 'SELECT,INSERT', 'hassas_deger': 'SELECT,INSERT,UPDATE,DELETE', 'hassas_belge': 'SELECT,INSERT,DELETE', 'hassas_goruntuleme': 'SELECT,INSERT'}.items():
            c.execute(sql.SQL('GRANT '+priv+' ON aidexa_people.{} TO {}').format(sql.Identifier(table),r))
        c.execute(sql.SQL('GRANT USAGE ON SEQUENCE aidexa_people.audit_id_seq TO {}').format(r))
        c.execute(sql.SQL('GRANT USAGE ON SEQUENCE aidexa_people.hassas_goruntuleme_id_seq TO {}').format(r))
        c.execute(sql.SQL('GRANT USAGE ON SEQUENCE aidexa_people.theme_audit_id_seq TO {}').format(r))
        c.execute(sql.SQL('GRANT USAGE ON SEQUENCE aidexa_people.theme_notification_id_seq TO {}').format(r))
    print('Migration transaction committed')
if __name__=='__main__':main()
