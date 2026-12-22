#!/usr/bin/env python3
"""
reminder.py — a reminder that comes back every session until you say stop.

"Remind me to renew my passport, from Monday on, until I say stop." An AI
forgets that when the chat ends. This writes it down, and
`session-digest.py context` (which runs at the start of a session) prints every
live one from its date on.

    python3 AIOS/scripts/reminder.py add "Renew the passport" --from 2026-03-02
    python3 AIOS/scripts/reminder.py list
    python3 AIOS/scripts/reminder.py stop 1

Data: AIOS/data/reminders.json. No dependencies. Plain stdlib.
"""
import scriptlog  # noqa: F401 -- logs this run to AIOS/history/scripts/

import argparse
import datetime as dt
import json
import sys
import tempfile
from pathlib import Path

FILE = Path(__file__).resolve().parent.parent / "data" / "reminders.json"


def load(path=FILE):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def save(items, path=FILE):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(items, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def due(items, today):
    return [r for r in items if r["active"] and r["from"] <= today.isoformat()]


def add(items, text, start):
    items.append({"id": max([r["id"] for r in items] + [0]) + 1, "text": text,
                  "from": start.isoformat(), "active": True})
    return items[-1]


def stop(items, rid):
    hit = [r for r in items if str(r["id"]) == rid]
    for r in hit:
        r["active"] = False
    return bool(hit)


def selftest():
    with tempfile.TemporaryDirectory() as t:
        p = Path(t) / "data" / "reminders.json"
        items = load(p)
        add(items, "a", dt.date(2026, 3, 2))
        add(items, "b", dt.date(2026, 3, 2))
        assert stop(items, "2") and not stop(items, "9")
        save(items, p)
        items = load(p)
        assert due(items, dt.date(2026, 3, 1)) == []
        assert [r["id"] for r in due(items, dt.date(2026, 3, 2))] == [1]
    print("reminder.py selftest: ok")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Reminders that repeat every session until stopped.")
    ap.add_argument("cmd", nargs="?", choices=["add", "stop", "list"], default="list")
    ap.add_argument("arg", nargs="?", help="the text (add) or the number (stop)")
    ap.add_argument("--from", dest="start", type=dt.date.fromisoformat, default=dt.date.today(),
                    metavar="YYYY-MM-DD", help="first day it shows (default: today)")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.cmd != "list" and not (a.arg or "").strip():
        ap.error(f"{a.cmd} needs " + ("the text" if a.cmd == "add" else "a number, see `list`"))
    items = load()
    if a.cmd == "add":
        r = add(items, a.arg.strip(), a.start)
        save(items)
        print(f"reminder {r['id']} added, shows from {r['from']} until stopped")
    elif a.cmd == "stop":
        if not stop(items, a.arg):
            print(f"no reminder {a.arg}")
            return 1
        save(items)
        print(f"reminder {a.arg} stopped")
    else:
        for r in items:
            print(f"{r['id']}  {'on ' if r['active'] else 'off'}  from {r['from']}  {r['text']}")
        if not items:
            print("no reminders")
    return 0


if __name__ == "__main__":
    sys.exit(main())
