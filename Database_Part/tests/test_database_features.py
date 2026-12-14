"""Tests for the new database features: labels, links, watchers, snapshots, soft delete, backup."""

import sqlite3
from datetime import date, timedelta

import pytest
from sqlalchemy.exc import IntegrityError

from extensions import db
from models.label import Label
from models.issue_link import IssueLink, IssueWatcher
from models.snapshot import SprintSnapshot
from services.sprint_snapshot_service import SprintSnapshotService
import backup_db


def test_labels_many_to_many(app, sample_data):
    p, i1, i2 = sample_data['proj1'], sample_data['issue1'], sample_data['issue2']
    bug = Label(project_id=p.id, name='login', color='#FF0000')
    urgent = Label(project_id=p.id, name='urgent')
    i1.labels.extend([bug, urgent])
    i2.labels.append(bug)
    db.session.commit()
    assert {l.name for l in i1.labels} == {'login', 'urgent'}
    assert len(bug.issues) == 2


def test_label_name_unique_per_project(app, sample_data):
    p = sample_data['proj1']
    db.session.add(Label(project_id=p.id, name='dup'))
    db.session.commit()
    db.session.add(Label(project_id=p.id, name='dup'))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_issue_link_and_rules(app, sample_data):
    i1, i2 = sample_data['issue1'], sample_data['issue2']
    db.session.add(IssueLink(issue_id=i1.id, linked_issue_id=i2.id,
                             link_type=IssueLink.TYPE_BLOCKS))
    db.session.commit()
    assert i1.links.count() == 1 and i2.incoming_links.count() == 1

    # same link twice is rejected
    db.session.add(IssueLink(issue_id=i1.id, linked_issue_id=i2.id,
                             link_type=IssueLink.TYPE_BLOCKS))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()

    # an issue cannot link to itself
    db.session.add(IssueLink(issue_id=i1.id, linked_issue_id=i1.id))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()

    # unknown link type is rejected
    db.session.add(IssueLink(issue_id=i1.id, linked_issue_id=i2.id, link_type='nonsense'))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_watchers_unique(app, sample_data):
    i1, dev = sample_data['issue1'], sample_data['dev']
    db.session.add(IssueWatcher(issue_id=i1.id, user_id=dev.id))
    db.session.commit()
    assert i1.watchers.count() == 1
    db.session.add(IssueWatcher(issue_id=i1.id, user_id=dev.id))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_soft_delete_and_restore(app, sample_data):
    from models.issue import Issue
    i1 = sample_data['issue1']
    before = Issue.active_query().count()
    i1.soft_delete()
    db.session.commit()
    assert i1.is_deleted
    assert Issue.active_query().count() == before - 1
    assert db.session.get(Issue, i1.id) is not None      # row is still in the table
    i1.restore()
    db.session.commit()
    assert not i1.is_deleted
    assert Issue.active_query().count() == before


def test_sprint_snapshot_and_burndown(app, sample_data):
    sprint, i1 = sample_data['sprint'], sample_data['issue1']
    sprint.start_date = date.today() - timedelta(days=2)
    sprint.end_date = date.today() + timedelta(days=8)
    db.session.commit()

    first = SprintSnapshotService.take_snapshot(sprint, date.today() - timedelta(days=1))
    assert first.total_issues >= 1 and first.done_issues == 0

    i1.status = 'resolved'
    db.session.commit()
    today = SprintSnapshotService.take_snapshot(sprint, date.today())
    assert today.done_issues == 1
    assert today.open_issues == today.total_issues - 1

    # taking the snapshot again on the same day updates it, no duplicate row
    SprintSnapshotService.take_snapshot(sprint, date.today())
    assert SprintSnapshot.query.filter_by(sprint_id=sprint.id).count() == 2

    rows = SprintSnapshotService.get_burndown(sprint)
    assert len(rows) == 2
    assert rows[0]['ideal'] is not None and rows[0]['ideal'] >= rows[1]['ideal']


def test_backup_and_restore(tmp_path):
    db_file = tmp_path / 'app.db'
    conn = sqlite3.connect(db_file)
    conn.execute('create table t (x integer)')
    conn.execute('insert into t values (1)')
    conn.commit()
    conn.close()

    target = backup_db.backup(str(db_file), str(tmp_path / 'backups'))

    conn = sqlite3.connect(db_file)
    conn.execute('delete from t')
    conn.commit()
    conn.close()

    backup_db.restore(target, str(db_file))
    conn = sqlite3.connect(db_file)
    assert conn.execute('select count(*) from t').fetchone()[0] == 1
    conn.close()
