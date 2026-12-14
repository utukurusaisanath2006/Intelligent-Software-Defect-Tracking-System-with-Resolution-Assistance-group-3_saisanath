# Database Part - IntelliTrack

This folder is a copy of everything that belongs to the **Database** sector.
It keeps the same folder layout as the main project, so any file can be dropped back in place.
The main project is not changed.

## What is inside

| Path | What it is |
|---|---|
| `models/` | All table definitions (SQLAlchemy models) |
| `migrations/` | Alembic / Flask-Migrate versions (schema history) |
| `extensions.py` | The `db` and `migrate` objects |
| `config.py` | Database settings (`DATABASE_URL`, dev / testing / production) |
| `.env.example` | Example of the `DATABASE_URL` setting |
| `seed.py` | Loads demo users, projects, issues, sprints, comments |
| `view_db.py` | Prints every table and its row count (for demo / proof) |
| `services/analytics_service.py` | Database queries behind the dashboards and charts |
| `instance/intellitrack.db` | The SQLite database file |
| `tests/` | Database tests: migrations, seed memberships, seed team accounts (+ `conftest.py`) |

## NEW in this version (Milestone 3 ideas, already built and tested)

| Feature | Table / column | Code |
|---|---|---|
| Labels (tags) | `labels`, `issue_labels` | `models/label.py` |
| Issue links (duplicate / blocks / related) | `issue_links` | `models/issue_link.py` |
| Watchers | `issue_watchers` | `models/issue_link.py` |
| Sprint snapshots (burndown data) | `sprint_snapshots` | `models/snapshot.py`, `services/sprint_snapshot_service.py` |
| Soft delete (trash and restore) | `issues.deleted_at` | `models/issue.py` |
| Backup and restore | - | `backup_db.py` |
| Migration for all of the above | - | `migrations/versions/d5e6f7a8b9c0_...py` |
| Demo data for the new tables | - | `seed_new_features.py` |
| Tests (7 new) | - | `tests/test_database_features.py` |

Files changed from the original project: `models/issue.py` (soft delete + labels) and `models/__init__.py` (imports).
`CHANGES.md` has the full code of everything added.

## Tables in the database file (19 including `alembic_version`, 32 indexes)

activities (40) | alembic_version (1) | assignment_locks (0) | attachments (0) | comments (3) | issue_labels (6) | issue_links (3) | issue_watchers (3) | issues (13) | labels (9) | notifications (4) | project_memberships (18) | projects (3) | rate_limit_attempts (0) | releases (1) | sprint_snapshots (2) | sprints (2) | transfer_requests (0) | users (6)

The database file in this folder is already upgraded to the newest migration and has demo data in the new tables.

## Migration order (schema history)

1. `a5f29a9d3118` initial schema
2. `b7e41c2d9a10` assignment locks and transfer requests
3. `c3d8e1f4a209` user profile fields
4. `c3a8d51f7e22` transfer request kind
5. `0b13a3c973cb` security hardening (2FA and rate limits)
6. `13d0c539819d` session version, email verify, backup codes
7. `2f9a7d8c4b11` SLA / ML feedback and notification preferences
8. `4a8b2c9d1e03` composite issue indexes
9. `d5e6f7a8b9c0` labels, issue links, watchers, sprint snapshots, soft delete (NEW)

## Useful commands (run from the full project folder)

```
python view_db.py                 # all tables with row counts
python view_db.py issues          # rows of one table
flask db current                  # current migration version
flask db history                  # list of migrations
flask init-db                     # create tables
flask seed-db                     # load demo data
flask db upgrade                  # apply the newest migration
python seed_new_features.py       # demo data for the new tables
python backup_db.py               # make a backup (restore: python backup_db.py restore <file>)
python -m pytest tests/test_migrations.py tests/test_database_features.py -v
```

Note: the tests and `seed.py` import `app.py`, so they run only when this folder sits inside the full project.
