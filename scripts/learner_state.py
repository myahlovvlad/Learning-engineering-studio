"""Local, optional learner evidence. No inference of personality or emotion."""
import argparse
import json
import math
import sqlite3


def score(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 100:
        raise ValueError('score must be a finite number in [0,100]')
    return value


def recommendation(actual, prediction=None, assistance='independent', restricted=False):
    score(actual)
    if prediction is not None:
        score(prediction)
    if restricted:
        return {'action': 'record_only', 'reason': 'Respect assessment disclosure policy'}
    if assistance != 'independent':
        return {'action': 'independent_retry', 'reason': 'Separate assisted from independent performance'}
    if prediction is not None and prediction-actual >= 20:
        return {'action': 'counterexample_and_retry', 'reason': 'Illustrative calibration gap; inspect reasoning, not personality'}
    if prediction is not None and actual-prediction >= 20:
        return {'action': 'evidence_and_transfer', 'reason': 'Show specific achievement and test transfer'}
    return {'action': 'transfer' if actual >= 80 else 'targeted_support', 'reason': 'Provisional teaching heuristic, not validated mastery threshold'}


class LearnerStore:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute('CREATE TABLE IF NOT EXISTS attempts (id INTEGER PRIMARY KEY, learner TEXT NOT NULL, task TEXT NOT NULL, actual REAL NOT NULL, prediction REAL, assistance TEXT NOT NULL, reflection TEXT NOT NULL)')
        self.db.commit()
    def close(self):
        self.db.close()
    def record(self,learner,task,actual,prediction=None,assistance='independent',reflection=''):
        if not learner.strip() or not task.strip() or assistance not in ('independent','hint','worked_example','ai_supplied'):
            raise ValueError('invalid identifier or assistance')
        score(actual)
        if prediction is not None:
            score(prediction)
        with self.db:
            self.db.execute('INSERT INTO attempts (learner,task,actual,prediction,assistance,reflection) VALUES (?,?,?,?,?,?)',(learner,task,actual,prediction,assistance,reflection))
    def summary(self,learner):
        self.db.row_factory=sqlite3.Row
        attempts=[dict(r) for r in self.db.execute('SELECT task,actual,prediction,assistance,reflection FROM attempts WHERE learner=? ORDER BY id',(learner,))]
        gaps=[r['prediction']-r['actual'] for r in attempts if r['prediction'] is not None and r['assistance']=='independent']
        return {'attempts':attempts,'calibration_n':len(gaps),'mean_signed_error_pp':sum(gaps)/len(gaps) if gaps else None,'warning':'Only aggregate comparable tasks and rubric scales; descriptive, not diagnostic.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--db',default='learner.sqlite');sub=p.add_subparsers(dest='op',required=True)
    r=sub.add_parser('record');r.add_argument('learner');r.add_argument('task');r.add_argument('actual',type=float);r.add_argument('--prediction',type=float);r.add_argument('--assistance',default='independent');r.add_argument('--reflection',default='')
    s=sub.add_parser('summary');s.add_argument('learner')
    a=vars(p.parse_args());store=LearnerStore(a.pop('db'))
    try:
        op=a.pop('op');learner=a.pop('learner')
        if op=='record':store.record(learner,**a)
        print(json.dumps(store.summary(learner),ensure_ascii=False,indent=2))
    except ValueError as exc:p.exit(2,str(exc)+'\n')
    finally:store.close()


if __name__=='__main__':main()
