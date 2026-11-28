"""Learning Engineering Studio: local author runtime, no network calls."""
import argparse
import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

STAGES = ("DISCOVER", "ALIGN", "PROTOTYPE", "REVIEW", "REFINE", "BUILD", "VERIFY", "RELEASE")
NEXT = {
    "DISCOVER": {"ALIGN", "BUILD"},
    "ALIGN": {"DISCOVER", "PROTOTYPE", "BUILD"},
    "PROTOTYPE": {"ALIGN", "REVIEW"},
    "REVIEW": {"ALIGN", "PROTOTYPE", "REFINE", "BUILD"},
    "REFINE": {"REVIEW", "BUILD", "VERIFY"},
    "BUILD": {"REFINE", "VERIFY"},
    "VERIFY": {"REFINE", "BUILD", "RELEASE"},
    "RELEASE": {"REFINE"},
}
COMMANDS = {
    "/grill": ("Уточнить требования", "Есть существенные неизвестные", "До пяти вопросов с примерами"),
    "/quick": ("Работать на допущениях", "Нужен быстрый результат", "Черновик с явно указанными допущениями"),
    "/options": ("Сравнить подходы", "Не выбран способ реализации", "Альтернативы и минидемонстрации"),
    "/plan": ("Зафиксировать план", "Нужно согласовать объём", "План и критерии приёмки"),
    "/prototype": ("Создать образец", "Нужно проверить направление", "Репрезентативный фрагмент"),
    "/compare": ("Сопоставить варианты", "Есть несколько подходов", "Примеры и компромиссы"),
    "/style": ("Изменить стиль", "Не подходит тональность", "Новая редакция без смысловой подмены"),
    "/logic": ("Исправить последовательность", "Есть смысловые скачки", "Связное объяснение"),
    "/approve": ("Утвердить решение", "Образец принят автором", "Запись авторского утверждения"),
    "/rewrite": ("Переработать фрагмент", "Есть локальное замечание", "Предлагаемый патч"),
    "/humanize": ("Устранить искусственность речи", "Есть речевые штампы", "Отредактированный фрагмент"),
    "/diff": ("Сравнить редакции", "Есть изменения", "История до и после"),
    "/build": ("Реализовать согласованное", "Направление определено", "Полный согласованный продукт"),
    "/audit": ("Проверить качество", "Перед приёмкой", "Реестр замечаний"),
    "/fix": ("Исправить замечания", "Найдены дефекты", "Патчи и повторные проверки"),
    "/checkpoint": ("Сохранить состояние", "Нужно продолжить позже", "Локальный снимок сессии"),
    "/export": ("Экспортировать документ", "Нужен переносимый результат", "JSON или Markdown"),
}
MENUS = {
    "DISCOVER": ("/grill", "/quick", "/options"),
    "ALIGN": ("/plan", "/prototype", "/compare"),
    "PROTOTYPE": ("/compare", "/style", "/logic"),
    "REVIEW": ("/approve", "/rewrite", "/humanize", "/diff"),
    "REFINE": ("/rewrite", "/logic", "/diff", "/audit"),
    "BUILD": ("/build", "/checkpoint", "/audit"),
    "VERIFY": ("/audit", "/fix", "/diff"),
    "RELEASE": ("/export", "/checkpoint"),
}

def menu(stage):
    return [{"command": c, "purpose": COMMANDS[c][0],
             "when": COMMANDS[c][1], "expected_result": COMMANDS[c][2],
             "recommendation": ("Рекомендуется для этапа " if i == 0 else "Альтернатива на этапе ") + stage,
             "execution": "agent_alias"}
            for i, c in enumerate(MENUS[stage])]

class Runtime:
    def __init__(self, path):
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, rev INTEGER NOT NULL, data TEXT NOT NULL)")
        self.db.execute("CREATE TABLE IF NOT EXISTS events (sid TEXT NOT NULL REFERENCES sessions(id), rev INTEGER NOT NULL, data TEXT NOT NULL, PRIMARY KEY(sid,rev))")
    def close(self):
        self.db.close()
    @contextmanager
    def transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
        except BaseException:
            self.db.rollback()
            raise
        else:
            self.db.commit()
    def init(self, sid):
        if not sid.strip():
            raise ValueError("empty session ID")
        state = {"session_id": sid, "revision": 0, "stage": "DISCOVER", "questions": [], "blocks": {}, "decisions": {}}
        with self.transaction():
            self.db.execute("INSERT INTO sessions VALUES (?,?,?)", (sid,0,json.dumps(state,ensure_ascii=False)))
        return self.show(sid)
    def show(self, sid):
        row = self.db.execute("SELECT data FROM sessions WHERE id=?", (sid,)).fetchone()
        if row is None:
            raise ValueError("unknown session")
        state = json.loads(row[0])
        state["quick_commands"] = menu(state["stage"])
        return state
    def mutate(self, sid, base, op, **args):
        with self.transaction():
            state = self.show(sid)
            state.pop("quick_commands")
            if state["revision"] != base:
                raise ValueError("stale revision")
            before = json.loads(json.dumps(state))
            blocks = state["blocks"]
            if op == "advance":
                target = args["stage"]
                if target not in NEXT[state["stage"]]:
                    raise ValueError("illegal transition")
                if state["questions"] and STAGES.index(target)>STAGES.index(state["stage"]):
                    raise ValueError("unresolved questions")
                state["stage"] = target
            elif op == "question":
                question = args["text"].strip()
                if not question or question in state["questions"] or len(state["questions"]) >= 5:
                    raise ValueError("invalid or duplicate question, maximum five")
                state["questions"].append(question)
            elif op == "resolve":
                state["questions"] = []
            elif op == "decision":
                if not args["id"].strip() or not args["text"].strip():
                    raise ValueError("empty decision")
                state["decisions"][args["id"]] = {"value":args["text"],"status":"accepted"}
            elif op == "block":
                bid = args["id"]
                deps = list(dict.fromkeys(args.get("depends", [])))
                if not bid.strip() or bid in blocks or any(d not in blocks for d in deps) or not args["text"].strip():
                    raise ValueError("invalid block or missing prerequisite")
                blocks[bid] = {"id":bid,"text":args["text"],"depends_on":deps,"locked":False,"approval":"draft","review_required":False,"revision":0}
            elif op in ("edit","lock","unlock","approve"):
                bid = args["id"]
                if bid not in blocks:
                    raise ValueError("unknown block")
                block = blocks[bid]
                if op == "edit":
                    if block["locked"] or not args["text"].strip():
                        raise ValueError("locked block or empty text")
                    block.update(text=args["text"],approval="draft",review_required=True,revision=block["revision"]+1)
                    if args.get("semantic"):
                        for dep in self.impact(blocks,bid):
                            blocks[dep]["review_required"] = True
                elif op == "approve":
                    block["approval"] = "accepted"
                else:
                    block["locked"] = op == "lock"
            else:
                raise ValueError("unknown operation")
            state["revision"] += 1
            event = {"revision":state["revision"],"operation":op,"args":args,"before":before,"after":state}
            self.db.execute("UPDATE sessions SET rev=?,data=? WHERE id=?", (state["revision"],json.dumps(state,ensure_ascii=False),sid))
            self.db.execute("INSERT INTO events VALUES (?,?,?)", (sid,state["revision"],json.dumps(event,ensure_ascii=False)))
        return self.show(sid)
    @staticmethod
    def impact(blocks,bid):
        if bid not in blocks:
            raise ValueError("unknown block")
        reached = {bid}
        while True:
            new = reached | {k for k,b in blocks.items() if reached.intersection(b["depends_on"])}
            if new == reached:
                return sorted(reached-{bid})
            reached = new
    def history(self,sid):
        self.show(sid)
        return [json.loads(row[0]) for row in self.db.execute("SELECT data FROM events WHERE sid=? ORDER BY rev",(sid,))]
    def render(self,sid):
        return "\n\n".join(b["text"] for b in self.show(sid)["blocks"].values())

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db",default="project.sqlite")
    subs = parser.add_subparsers(dest="op",required=True)
    for op in ("init","show","history","render","advance","question","resolve","decision","block","edit","lock","unlock","approve","impact"):
        p = subs.add_parser(op)
        p.add_argument("session")
        if op not in ("init","show","history","render","impact"):
            p.add_argument("--base",type=int,required=True)
        if op == "advance":
            p.add_argument("stage",choices=STAGES)
        if op in ("decision","block","edit","lock","unlock","approve","impact"):
            p.add_argument("id")
        if op in ("decision","block","edit","question"):
            p.add_argument("text")
        if op == "block":
            p.add_argument("--depends",action="append",default=[])
        if op == "edit":
            p.add_argument("--semantic",action="store_true")
    a = vars(parser.parse_args())
    db = Runtime(a.pop("db"))
    try:
        op,sid = a.pop("op"),a.pop("session")
        if op in ("init","show","history","render"):
            result = getattr(db,op)(sid)
        elif op == "impact":
            result = db.impact(db.show(sid)["blocks"],a["id"])
        else:
            result = db.mutate(sid,a.pop("base"),op,**a)
        print(result if isinstance(result,str) else json.dumps(result,ensure_ascii=False,indent=2))
    except (ValueError,sqlite3.Error) as exc:
        parser.exit(2,str(exc)+"\n")
    finally:
        db.close()

if __name__ == "__main__":
    main()
