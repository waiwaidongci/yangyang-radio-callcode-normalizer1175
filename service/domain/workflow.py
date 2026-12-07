"""Operator actions and transaction-owned schema setup."""
from . import notices, receipts, records, revisions, semantics


def configure(db):
    revisions.configure(db)
    records.configure(db)
    notices.configure(db)
    receipts.configure(db)


ACTIONS = {
    'prepare-callbook': records.stage,
    'activate-callbook': revisions.set_live,
    'restore-callbook': lambda db, data: revisions.set_live(db, data, restore=True),
    'resolve-callcode': receipts.run,
    'issue-call-sign-slip': receipts.issue,
    'list-callcode-collisions': semantics.alias_conflicts,
    'edition-history': revisions.history,
    'trace-edition': revisions.lineage,
    'browse-edition': records.browse,
    'review-quarantine': records.quarantine,
    'edition-changes': records.changes,
    'post-notice': notices.add,
    'close-notice': notices.close,
    'list-notices': notices.listing,
    'recheck-handoff': receipts.recheck,
    'show-handoff': receipts.details,
    'list-handoffs': receipts.recently_issued,
}

# Result handoffs and control-plane actions validate current versions before acting.
REPLAY_ACTIONS = set()
