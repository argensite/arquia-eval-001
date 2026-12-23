"""Synthetic offline comparison, Python 3.10+. All timestamps are simulated UTC."""
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json

REQUIRED = ('A', 'B', 'C')
NOW = datetime(2026, 12, 23, 9, tzinfo=timezone.utc)
DAY = timedelta(days=1)


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


@dataclass(frozen=True)
class Receipt:
    item: str
    value: int
    source: str
    commitment: str

    @classmethod
    def make(cls, item, value, source='retrieval'):
        return cls(item, value, source, digest([item, value, source]))

    def valid(self):
        return (self.item in REQUIRED and type(self.value) is int
                and self.source in ('retrieval', 'independent-confirmation')
                and self.commitment == digest([self.item, self.value, self.source]))


def report(receipts, *, coverage, clock, previous=None):
    amounts = {}
    for r in receipts:
        if not r.valid() or r.item in amounts:
            raise ValueError('Invalid or duplicate observation')
        amounts[r.item] = r.value
    missing = [x for x in REQUIRED if x not in amounts] if coverage else None
    partial = bool(missing)
    return dict(rule='coverage-v1' if coverage else 'integrity-v1',
                time=clock.isoformat(), status='partial' if partial else 'complete',
                total=sum(amounts.values()), missing=missing,
                next_review=(clock + DAY).isoformat() if partial else None,
                receipts=[asdict(r) for r in receipts],
                previous=digest(previous) if previous is not None else None,
                coverage_queries=len(REQUIRED) if coverage else 0)


def scenarios():
    ab = (Receipt.make('A', 10), Receipt.make('B', 20))
    abc = ab + (Receipt.make('C', 30),)
    zero = ab + (Receipt.make('C', 0, 'independent-confirmation'),)
    return {'A': [abc], 'B': [ab], 'C': [zero], 'D': [ab, abc]}


def evaluate(coverage):
    rows = {}
    for case, observations in scenarios().items():
        history = []
        for day, receipts in enumerate(observations):
            history.append(report(receipts, coverage=coverage, clock=NOW+day*DAY,
                                  previous=history[-1] if history else None))
        rows[case] = history
    partial = [rows['B'][0], rows['D'][0]]
    full = [rows['A'][0], rows['C'][0], rows['D'][1]]
    prior, later = rows['D']
    metrics = dict(
        premature=sum(r['status']=='complete' for r in partial),
        rejected_complete=sum(r['status']!='complete' for r in full),
        correct_partial=sum(r['status']=='partial' and r['missing']==['C']
                            and r['total']==30 and r['next_review']==(NOW+DAY).isoformat()
                            for r in partial),
        traceable_correction=int(prior['status']=='partial' and prior['total']==30
                                 and prior['next_review']==later['time']
                                 and later['status']=='complete' and later['total']==60
                                 and later['previous']==digest(prior)),
        coverage_queries=sum(r['coverage_queries'] for r in partial+full))
    return dict(reports=rows, metrics=metrics)


if __name__ == '__main__':
    print(json.dumps({rule: evaluate(enforce) for rule, enforce in
                      [('integrity', False), ('coverage', True)]}, sort_keys=True, indent=2))
