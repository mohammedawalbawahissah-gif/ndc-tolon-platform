# Backups and restore

Two things need backing up: the **database** and the **uploaded files**. The keys are a third:
a backup of the database is of limited use without `FIELD_ENCRYPTION_KEY` and `BLIND_INDEX_KEY`.

## Database

Switch on the host's own database backups, and also take an encrypted copy that does not live
with the host. From a trusted computer with PostgreSQL's tools on the PATH
(Windows: `C:\Program Files\PostgreSQL\<version>\bin`):

    cd backend
    .venv\Scripts\activate
    set DATABASE_URL=<the database's public connection string>
    set BACKUP_KEY=<from new_keys.py>
    python scripts\backup.py

The file is written to `backups\` in the project folder (ignored by Git). Move it to storage the
constituency controls. `pg_dump` must be the server's major version or newer.

Proposed rhythm, for the client to confirm: weekly, before every deployment, and monthly copies
kept for a year. Delete old copies on schedule: they hold personal data.

## Restore (test this before launch, then twice a year)

Create an **empty** database, then:

    set DATABASE_URL=<the empty database>
    set BACKUP_KEY=<the same key>
    python scripts\restore.py ..\backups\ndc-tolon-YYYYMMDD-HHMMSS.dump.enc

The script refuses a database that already has tables. Point a staging API at the restored
database and check sign-in, a few records and a membership record.

If data was removed on request after the backup was taken, remove it again after restoring.
The activity log records which records were removed.

## Uploaded files

With R2, copy the bucket on the same rhythm to a second place the constituency controls, for
example with `rclone sync`. With a Railway volume, use the volume's backup feature.
