"""Restricted evidence export; commit access audit before emitting any evidence."""
import argparse
import json
import os


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('evidence_id', type=int)
    parser.add_argument('--case-reference', required=True)
    args = parser.parse_args()
    if args.evidence_id <= 0 or not 1 <= len(args.case_reference.strip()) <= 128:
        parser.error('Positive ID and case reference of 1–128 characters required')
    import psycopg
    with psycopg.connect(os.environ['AIDEXA_EVIDENCE_READER_DSN'], connect_timeout=5) as conn:
        row = conn.execute('SELECT aidexa_people.read_hold_evidence(%s,%s)', (args.evidence_id, args.case_reference)).fetchone()
        result = row[0]
    if result is None:
        raise SystemExit('Evidence not found')
    print(json.dumps(result, ensure_ascii=False, default=str))


if __name__ == '__main__':
    main()
