"""Deterministic audit ledger. Human/agent evidence is not independently verified."""
import hashlib
import json
from pathlib import Path

RUBRIC = json.loads((Path(__file__).resolve().parents[1] / "schemas/developmental-weights.json").read_text(encoding="utf-8"))
WEIGHTS = RUBRIC["weights"]
LEVELS = {"absent": 0, "partial": 1, "full": 2, "unknown": None, "na": None}
assert len(WEIGHTS) == 19 and sum(WEIGHTS.values()) == 100

def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def nonblank(*values):
    if any(not isinstance(v, str) or not v.strip() for v in values):
        raise ValueError("nonblank text required")

def score(evidence):
    groups = {}
    for key, weight in WEIGHTS.items():
        g = groups.setdefault(key[:2], dict(earned=0, assessed=0, unknown=0, na=0))
        level = evidence.get(key, {}).get("level", "unknown")
        if level == "na":
            g["na"] += weight
        elif level == "unknown":
            g["unknown"] += weight
        else:
            g["assessed"] += weight
            g["earned"] += weight * LEVELS[level] / 2
    total = {k: sum(g[k] for g in groups.values()) for k in ("earned", "assessed", "unknown", "na")}
    total["range"] = [total["earned"], total["earned"] + total["unknown"]]
    total["normalized_assessed"] = (100 * total["earned"] / total["assessed"] if total["assessed"] else None)
    return {"groups": groups, **total}

class AuditStore:
    """Uses the existing Runtime connection and BEGIN IMMEDIATE transaction."""
    def __init__(self, runtime):
        self.runtime = runtime
        self.db = runtime.db
        self.db.execute("CREATE TABLE IF NOT EXISTS dev_audits (id TEXT PRIMARY KEY, rev INTEGER NOT NULL, data TEXT NOT NULL)")
        self.db.execute("CREATE TABLE IF NOT EXISTS dev_audit_events (id TEXT REFERENCES dev_audits(id), rev INTEGER, data TEXT NOT NULL, PRIMARY KEY(id,rev))")

    def get(self, audit):
        row = self.db.execute("SELECT data FROM dev_audits WHERE id=?", (audit,)).fetchone()
        if row is None:
            raise ValueError("unknown audit")
        return json.loads(row[0])

    def create(self, audit, artifact, scope, source):
        nonblank(audit, artifact, scope, source)
        s = dict(audit=audit, artifact=artifact, scope=scope, rubric=RUBRIC["version"], revision=0,
                 phase="AUDIT", source=source, source_sha256=digest(source), before={}, after={},
                 proposals={}, decisions={}, revised=None, revised_sha256=None, applied=[])
        with self.runtime.transaction():
            self.db.execute("INSERT INTO dev_audits VALUES (?,?,?)", (audit, 0, json.dumps(s, ensure_ascii=False)))
        return s

    def change(self, audit, base, operation, fn):
        if type(base) is not int or base < 0:
            raise ValueError("invalid base")
        with self.runtime.transaction():
            s = self.get(audit)
            if s["revision"] != base:
                raise ValueError("stale revision")
            fn(s)
            s["revision"] += 1
            payload = json.dumps(s, ensure_ascii=False, allow_nan=False)
            self.db.execute("UPDATE dev_audits SET rev=?,data=? WHERE id=?", (s["revision"], payload, audit))
            self.db.execute("INSERT INTO dev_audit_events VALUES (?,?,?)", (audit, s["revision"], json.dumps({"operation":operation,"state":s}, ensure_ascii=False)))
        return s

    def evidence(self, audit, base, phase, indicator, level, locator, observation, rationale):
        nonblank(locator, observation, rationale)
        if indicator not in WEIGHTS or level not in LEVELS or phase not in ("before","after"):
            raise ValueError("invalid evidence")
        def update(s):
            if (phase == "before" and s["phase"] != "AUDIT") or (phase == "after" and s["phase"] != "REVALIDATE"):
                raise ValueError("evidence phase locked or not started")
            if phase == "after":
                previous = s["before"][indicator]["level"]
                if (previous == "na") != (level == "na"):
                    raise ValueError("applicability changed: start new audit")
            s[phase][indicator] = dict(level=level, locator=locator, observation=observation, rationale=rationale)
        return self.change(audit, base, "evidence", update)

    def scores(self, audit):
        s = self.get(audit)
        return {"audit":audit, "revision":s["revision"], "before":score(s["before"]), "after":score(s["after"]) if s["revised"] is not None else None}

    def propose(self, audit, base, id, indicators, old, new, rationale, depends):
        nonblank(id, old, new, rationale)
        if old == new or not indicators or len(set(indicators)) != len(indicators) or any(i not in WEIGHTS for i in indicators):
            raise ValueError("invalid proposal")
        if len(set(depends)) != len(depends) or id in depends:
            raise ValueError("invalid dependencies")
        def update(s):
            if s["phase"] not in ("AUDIT","APPROVAL"):
                raise ValueError("proposal phase closed")
            if set(s["before"]) != set(WEIGHTS):
                raise ValueError("record all indicators including unknown/na")
            if id in s["proposals"]:
                raise ValueError("immutable proposal ID; use a new ID")
            if any(d not in s["proposals"] for d in depends):
                raise ValueError("unknown dependency")
            if s["source"].count(old) != 1:
                raise ValueError("old fragment must occur exactly once in source")
            s["proposals"][id] = dict(indicators=indicators, old=old, new=new, rationale=rationale, depends=depends)
            s["phase"] = "APPROVAL"
        return self.change(audit, base, "propose", update)

    def approve(self, audit, base, id, decision, author_statement):
        nonblank(author_statement)
        if decision not in ("accepted","rejected"):
            raise ValueError("invalid decision")
        def update(s):
            if s["phase"] != "APPROVAL" or id not in s["proposals"]:
                raise ValueError("unknown proposal or approval phase closed")
            s["decisions"][id] = dict(decision=decision, author_statement=author_statement)
        return self.change(audit, base, "approve", update)

    def validate(self, audit, base, ids, source_sha256, commit=False):
        """Preview or freeze exactly approved replacements. Does not write external files."""
        if type(commit) is not bool or not ids or len(set(ids)) != len(ids):
            raise ValueError("invalid application request")
        def check(s):
            if s["revision"] != base or s["source_sha256"] != source_sha256:
                raise ValueError("stale revision or source digest")
            if s["phase"] != "APPROVAL":
                raise ValueError("application phase closed")
            selected = set(ids)
            if any(s["decisions"].get(i,{}).get("decision") != "accepted" for i in selected):
                raise ValueError("unapproved proposal")
            spans = []
            for i in ids:
                p = s["proposals"][i]
                if not set(p["depends"]).issubset(selected):
                    raise ValueError("missing approved dependency")
                start = s["source"].index(p["old"])
                spans.append((start, start+len(p["old"]), p["new"]))
            spans.sort()
            if any(a[1] > b[0] for a,b in zip(spans,spans[1:])):
                raise ValueError("overlapping replacements")
            revised = s["source"]
            for start,end,new in reversed(spans):
                revised = revised[:start]+new+revised[end:]
            return revised
        if not commit:
            s = self.get(audit)
            revised = check(s)
            return dict(audit=audit,revision=base,valid=True,revised=revised,revised_sha256=digest(revised))
        def update(s):
            revised = check(s)
            s.update(revised=revised, revised_sha256=digest(revised), applied=ids, phase="REVALIDATE")
        return self.change(audit, base, "apply", update)

    def compare(self, audit):
        s = self.get(audit)
        if s["revised"] is None:
            raise ValueError("no applied revision")
        before, after = score(s["before"]), score(s["after"])
        comparable = (set(s["after"]) == set(WEIGHTS) and before["unknown"] == after["unknown"] == 0 and
                      before["assessed"] == after["assessed"])
        return dict(audit=audit, revision=s["revision"], comparable=comparable, before=before, after=after,
                    delta=after["earned"]-before["earned"] if comparable else None,
                    remaining=[i for i in WEIGHTS if s["after"].get(i,{}).get("level","unknown") not in ("full","na")])

    def export(self, audit):
        # One snapshot, no external writes; caller controls destination.
        with self.runtime.transaction():
            s = self.get(audit)
            history = [json.loads(row[0]) for row in self.db.execute("SELECT data FROM dev_audit_events WHERE id=? ORDER BY rev", (audit,))]
            return dict(schema_version="1.0", state=s, scores=self.scores(audit),
                        comparison=self.compare(audit) if s["revised"] is not None else None,
                        history=history, limitation="Evidence and author statements are supplied by the client; not independently authenticated or pedagogically validated.")
