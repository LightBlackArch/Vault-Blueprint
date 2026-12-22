#!/usr/bin/env python3
"""
hook-person.py — notices when your message is about a person.

UserPromptSubmit hook. When your message names someone who has a note in
Atlas/People/ (full name, first name, or a "goes by X" nickname), or says "my
friend / brother / teacher ...", it adds one line telling the AI to save what
it learns about them with person.py in the same turn.

WHY: "save facts about people" as a written rule gets forgotten in the middle
of a big job. This runs on every message, so there is nothing to remember. It
is silent when nobody is mentioned, makes no network calls, and only matches
words: a friend called Will also matches the word "will", which costs one
extra line and nothing else.

    python3 AIOS/scripts/hook-person.py --install-hook    (then restart the app)
    python3 AIOS/scripts/hook-person.py --selftest
"""
import json
import re
import sys
import tempfile
from pathlib import Path

PEOPLE = Path(__file__).resolve().parent.parent.parent / "Atlas" / "People"
SETTINGS_CANDIDATES = [
    Path.home() / ".claude" / "settings.json",
    Path.home() / ".config" / "Claude" / "settings.json",
]
RELATION_RE = re.compile(
    r"\bmy (friend|brother|sister|mom|mum|mother|dad|father|parent|teacher|classmate|colleague|"
    r"coworker|boss|cousin|grandma|grandpa|uncle|aunt|wife|husband|partner|son|daughter)s?\b", re.I)
GATE = ("This message is about a person ({who}). Any lasting fact about them, here or in what "
        "you do for them, goes into Atlas/People/ in this same turn: python3 AIOS/scripts/person.py "
        "\"<Name>\" --category family|friend|teacher|other --fact \"...\" (creates the note if it is "
        "new). Name the note in your reply. If there is nothing new to save, ignore this.")


def aliases(folder=PEOPLE):
    """{lowercase name: note name} for every person with a note."""
    out = {}
    for p in sorted(folder.glob("*.md")):
        if p.stem == "People" or "conflicted copy" in p.stem:
            continue
        out[p.stem.lower()] = p.stem
        first = p.stem.split()[0].lower()
        if len(first) >= 3:
            out.setdefault(first, p.stem)
        m = re.search(r"^relation:.*?goes by ([^;,\n\"']+)",
                      p.read_text(encoding="utf-8", errors="ignore"), re.M | re.I)
        if m:
            out.setdefault(m.group(1).strip().lower(), p.stem)
    return out


def who(prompt, folder=PEOPLE):
    # Messages the app itself sends (task results, reminders) start with a tag.
    if re.match(r"\s*<[a-z-]+>", prompt):
        return []
    found = []
    for alias, note in aliases(folder).items():
        if note not in found and re.search(rf"(?<!\w){re.escape(alias)}(?!\w)", prompt, re.I):
            found.append(note)
    m = RELATION_RE.search(prompt)
    if m and not found:
        found.append(f"their {m.group(1).lower()}, check Atlas/People/ first")
    return found


def install_hook():
    """Merge into every Claude settings file on this machine. Safe to run twice."""
    cmd = f'"{sys.executable}" "{Path(__file__).resolve()}"'
    done = 0
    for path in SETTINGS_CANDIDATES:
        if not path.parent.exists():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
            groups = data.setdefault("hooks", {}).setdefault("UserPromptSubmit", [])
            for g in groups:
                g["hooks"] = [h for h in g.get("hooks", [])
                              if "hook-person.py" not in str(h.get("command", ""))]
        except (ValueError, AttributeError):
            print(f"  !! {path} isn't settings I understand, leaving it alone.")
            continue
        groups[:] = [g for g in groups if g.get("hooks")]
        groups.append({"hooks": [{"type": "command", "command": cmd, "timeout": 10}]})
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print(f"  installed -> {path}")
        done += 1
    print("  Restart the Claude app so it re-reads its settings." if done
          else "  !! no Claude settings directory found on this machine.")
    return 0 if done else 1


def selftest():
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        (d / "People.md").write_text("index", encoding="utf-8")
        (d / "Dana Novak.md").write_text("---\nrelation: younger sister\n---\n", encoding="utf-8")
        (d / "Samuel Reed.md").write_text("---\nrelation: friend, goes by Sam\n---\n", encoding="utf-8")
        assert who("dana broke my mouse", d) == ["Dana Novak"]
        assert who("Sam and Samuel Reed", d) == ["Samuel Reed"]
        assert len(who("my teacher said no", d)) == 1
        for quiet in ("hi", "the same people", "bandana shop", "<task-notification>Dana</task-notification>"):
            assert who(quiet, d) == [], quiet
    print("hook-person.py selftest: ok")
    return 0


def main():
    if "--install-hook" in sys.argv:
        return install_hook()
    if "--selftest" in sys.argv:
        return selftest()
    try:
        found = who(json.load(sys.stdin).get("prompt") or "")
        if found:
            print(GATE.format(who=", ".join(found)))
    except Exception:
        pass        # a broken hook must never block a message
    return 0


if __name__ == "__main__":
    sys.exit(main())
