"""Sprint snapshots: save daily counts and build burndown data."""

from datetime import date as date_cls
from extensions import db
from models.issue import Issue
from models.snapshot import SprintSnapshot

DONE_STATUSES = [Issue.STATUS_RESOLVED, Issue.STATUS_CLOSED]


class SprintSnapshotService:
    """Helpers for the sprint_snapshots table."""

    @staticmethod
    def take_snapshot(sprint, day=None):
        """Save (or update) today's counts for a sprint. Trashed issues are ignored."""
        day = day or date_cls.today()
        issues = Issue.query.filter(
            Issue.sprint_id == sprint.id, Issue.deleted_at.is_(None))
        total = issues.count()
        done = issues.filter(Issue.status.in_(DONE_STATUSES)).count()

        snap = SprintSnapshot.query.filter_by(
            sprint_id=sprint.id, snapshot_date=day).first()
        if snap is None:
            snap = SprintSnapshot(sprint_id=sprint.id, snapshot_date=day)
            db.session.add(snap)
        snap.total_issues = total
        snap.done_issues = done
        snap.open_issues = total - done
        db.session.commit()
        return snap

    @staticmethod
    def get_burndown(sprint):
        """Return one row per saved day, with an 'ideal' line if the sprint has dates."""
        snaps = (SprintSnapshot.query.filter_by(sprint_id=sprint.id)
                 .order_by(SprintSnapshot.snapshot_date).all())
        if not snaps:
            return []

        first_open = snaps[0].open_issues
        can_draw_ideal = (
            sprint.start_date and sprint.end_date and sprint.end_date > sprint.start_date)
        span = (sprint.end_date - sprint.start_date).days if can_draw_ideal else None

        rows = []
        for s in snaps:
            row = {
                'date': s.snapshot_date.isoformat(),
                'total': s.total_issues,
                'open': s.open_issues,
                'done': s.done_issues,
                'ideal': None,
            }
            if can_draw_ideal:
                passed = (s.snapshot_date - sprint.start_date).days
                row['ideal'] = round(max(0, first_open * (1 - passed / span)), 1)
            rows.append(row)
        return rows
