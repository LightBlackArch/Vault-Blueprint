#!/usr/bin/env python3
"""
ctx.py: load your rules and map rows only when a message needs them.

AIOS/core.md is the one file every session loads (CLAUDE.md imports it). The long
versions stay where they are, in one copy: me.md, vault-map.md, skill-map.md, and
Working with AI.md / character.md if you have them. This script pulls out the
pieces that match what you just typed:

    python3 AIOS/scripts/ctx.py get <topic|id>     full rules for a topic, or one rule / row
    python3 AIOS/scripts/ctx.py find "<words>"     search all rules and both maps
    python3 AIOS/scripts/ctx.py test "<message>"   what the hook would add for this message
    python3 AIOS/scripts/ctx.py list               every rule id and the topic it is in
    python3 AIOS/scripts/ctx.py check              is every rule reachable? exit 1 if something is broken
    python3 AIOS/scripts/ctx.py accept             core.md now matches its source rules (after updating it)
    python3 AIOS/scripts/ctx.py --install-hook     turn it on, once per computer, then restart the app
    python3 AIOS/scripts/ctx.py --hook-status      is it on, on this computer? exit 1 if not
    python3 AIOS/scripts/ctx.py --selftest

As a hook it runs on every message (adds the matching pieces) and at session start
(adds who you are, your voice file if you filled it in, and every rule no topic
covers yet). So a rule you write in me.md works from the next session on, without
touching anything else. It stays silent outside this vault.

Why: reading every rule file in full at the start of every session costs tens of
thousands of characters before you typed a word, most of it about things the
session never touches. Matching is by word, no AI, so it can miss. That is why
core.md carries the rules that would hurt to miss, plus the list of topics so the
AI can fetch one itself.

Topics and trigger words: AIOS/config/ctx-topics.json, yours to edit.
No dependencies. Plain stdlib.
"""
import hashlib
import json
import math
import os
import re
import sys
import tempfile
import time
import unicodedata
from pathlib import Path

VAULT = Path(__file__).resolve().parent.parent.parent
CORE = VAULT / "AIOS" / "core.md"
TOPICS = VAULT / "AIOS" / "config" / "ctx-topics.json"
MEDIA = VAULT / "Atlas" / "Media"
SOURCES = {
    "me": VAULT / "AIOS" / "me.md",
    "wai": VAULT / "Atlas" / "About Me" / "Working with AI.md",
    "voice": VAULT / "AIOS" / "character.md",
    "map": VAULT / "AIOS" / "vault-map.md",
    "tool": VAULT / "AIOS" / "skill-map.md",
}
RULE_SOURCES = ("me", "wai", "voice")
ME = f'{"python" if os.name == "nt" else "python3"} "{Path(__file__).resolve()}"'
STATE = Path.home() / ".cache" / "aios" / "ctx"

HOOK_CAP = 9000      # Claude Code swaps hook output over 10,000 chars for a preview
CORE_CAP = 10000
SETTINGS = [Path.home() / ".claude" / "settings.json", Path.home() / ".config" / "Claude" / "settings.json"]
ROWS = 4             # map rows added per message
ROW_CHARS = 420
MIN_SCORE = 7.0      # lower = more map rows per message, and more wrong ones
REPEAT_AFTER = 25    # messages; show a rule again even if no compaction was reported

SYSTEM_RE = re.compile(r"^\s*(<(task-notification|system-reminder|local-command|command-name|bash-|ci-monitor|side-sessions)"
                       r"|\[SYSTEM NOTIFICATION|Another Claude session|\[Subagent)", re.I)
STOP = set("""a about after again ai all also always am an and any are as at ask back be because been before being but by can cant
come could cuz day did didnt do does doesnt doing done dont down each else even ever every everything few file files find first for from fucking get
gets give go goes going gonna good got had has have he her here him his how i id if im in into is isnt it its ive just know last
let lets like list long look lot made make makes me mean more most much my myb need never new next no not nothing now of off oh ok oke okay on once one only
open or other our out over own per please pls put read real really right rn run said same saved say says see send set she shit should show so some something
start still stuff sure take tell than that thats the their them then there these they thing things think this those thought through time to today
too tomorrow try ts two u up ur us use used uses using very wait want wanna was way we well were what whats when where which while who whole why will with
wont work working works would wtf yeah yes yet you your actually already another anything around away bad best better big check
der die das und ich ist nicht ein eine zu mit auf fuer es was wie""".split())


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"[*`\"_]", "", s).lower()).strip("-")[:42].strip("-")


def filled(body: str) -> str:
    """The text without the bullets that are still a << placeholder >>. Empty if nothing real is left."""
    keep = [p for p in re.split(r"(?m)^(?=- |\d+\. |> )", body) if "<<" not in p]
    text = "".join(keep).strip()
    return "" if not re.sub(r"(?m)^(#.*|>.*)$", "", text).strip() else text


def split_rules(src: str, text: str, raw=False) -> dict:
    """{id: text}. me.md: one per bullet in the two rule sections, one per other section. Other files: one per section.
    Unfilled template lines are left out unless raw."""
    out = {}

    def put(name, body):
        key = f"{src}:{slug(name)}"
        while key in out:
            key += "-x"
        body = body.strip() if raw else filled(body)
        if body:
            out[key] = body

    for sec in re.split(r"(?m)^(?=## )", text)[1:]:
        head, _, body = sec.partition("\n")
        head = head[3:].strip()
        if src == "me" and head.lower().startswith(("how to work", "house rules")):
            parts = re.split(r"(?m)^(?=- |\d+\. |\*\*)", body)
            if parts[0].strip():
                put(head, parts[0])
            for p in parts[1:]:
                put(re.sub(r"^(- |\d+\. )", "", p).split("\n")[0], p)
        else:
            put(head, sec)
    return out


def split_rows(src: str, text: str) -> dict:
    """{id: (first cell, rest)} for every table row; prose paragraphs under a heading of skill-map count too."""
    out, head = {}, ""

    def put(name, first, rest):
        key = f"{src}:{slug(name) or 'row'}"
        n, k = 2, key
        while k in out:
            k, n = f"{key}-{n}", n + 1
        out[k] = (first, rest)

    lines = text.splitlines()
    for i, line in enumerate(lines):
        header = i + 1 < len(lines) and lines[i + 1].startswith("|") and set(lines[i + 1]) <= set("|-: ")
        if line.startswith("#"):
            head = line.lstrip("# ")
        elif line.startswith("|"):
            cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
            if len(cells) < 2 or header or set(line) <= set("|-: "):
                continue
            put(cells[0], cells[0], " | ".join(cells[1:]))
        elif src == "tool" and re.match(r"(\*\*|`)[A-Za-z]", line) and len(line) > 120:
            put(line[:60], head + ": " + line[:60], line)
    return out


def load(raw=False):
    rules, rows = {}, {}
    for src, path in SOURCES.items():
        if not path.exists():       # Working with AI.md and character.md are optional
            continue
        text = path.read_text(encoding="utf-8")
        if src == "voice" and "TEMPLATE" in text and not raw:
            continue                # not filled in yet, nothing of yours in it
        if src in RULE_SOURCES:
            rules.update(split_rules(src, text, raw))
        else:
            rows.update(split_rows(src, text))
    cfg = json.loads(TOPICS.read_text(encoding="utf-8"))
    return rules, rows, cfg


def resolve(prefix: str, rules: dict) -> list:
    return [k for k in rules if k.startswith(prefix)]


def unsorted(rules: dict, cfg: dict) -> list:
    """Rules no topic and no in_core line covers."""
    used = set()
    refs = cfg["in_core"] + cfg.get("every_session", [])
    for t in cfg["topics"].values():
        refs += t["rules"] + t.get("more", [])
    for r in refs:
        used.update(resolve(r, rules))
    return [k for k in rules if k not in used]


def digest(text: str) -> str:
    return hashlib.sha1(" ".join(text.split()).encode()).hexdigest()[:10]


def changed(rules: dict, cfg: dict) -> list:
    """in_core rules whose source text changed since core.md was last checked against them (`ctx.py accept`).
    core.md is a hand-written short copy, so without this an edited rule would silently lose to the old wording."""
    old = cfg.get("core_hashes", {})
    return [k for r in cfg["in_core"] for k in resolve(r, rules) if old.get(k) != digest(rules[k])]


# ---- matching -------------------------------------------------------------

def words(s: str) -> list:
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"https?://(?:www\.)?([a-z0-9-]+)\S*", r" \1 ", s).replace("'", "")
    out = []
    for w in re.findall(r"[a-z0-9]+", s):
        if len(w) > 4 and w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]
        if len(w) > 2 and w not in STOP or w in ("pc", "hp", "3d", "tv"):
            out.append(w)
    return out


def near(a: str, b: str) -> bool:
    """One typo apart: one letter wrong, missing, extra, or two swapped."""
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1:
        return False
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:
        i += 1
    if len(a) == len(b):
        return a[i + 1:] == b[i + 1:] or (a[i + 2:] == b[i + 2:] and a[i:i + 2] == b[i:i + 2][::-1])
    return a[i + 1:] == b[i:] if len(a) > len(b) else a[i:] == b[i + 1:]


def rank(query: str, docs: dict) -> list:
    """[(score, id)] best first. docs: {id: (name text, body text)}. Name words count triple."""
    q = list(dict.fromkeys(words(query)))[:60]
    if not q or not docs:
        return []
    index = {k: (set(words(a)), set(words(b))) for k, (a, b) in docs.items()}
    df = {}
    for a, b in index.values():
        for w in a | b:
            df[w] = df.get(w, 0) + 1
    terms = []
    for w in q:
        if w in df:
            terms.append((w, 1.0))
        elif len(w) >= 5:
            terms += [(v, 0.7) for v in df if len(v) >= 5 and v[0] == w[0] and near(w, v)][:2]
    score = {}
    for w, weight in terms:
        idf = math.log(len(index) / df[w])
        for k, (a, b) in index.items():
            if w in a:
                score[k] = score.get(k, 0) + 2.0 * idf * weight
            elif w in b:
                score[k] = score.get(k, 0) + 0.6 * idf * weight
    return sorted(((s, k) for k, s in score.items()), key=lambda x: (-x[0], x[1]))


def media_titles() -> list:
    try:
        return [p.stem.lower() for p in MEDIA.glob("*.md") if len(p.stem) > 4 and "conflicted" not in p.stem and p.stem != "Media" and not p.stem.startswith("EXAMPLE")]
    except OSError:
        return []


def topics_for(msg: str, cfg: dict) -> list:
    low, hit = msg.lower().replace("’", "'"), []
    typed = set(re.findall(r"[a-z]{5,}", low))
    for name, t in cfg["topics"].items():
        if re.search(t["when"], low, re.I | re.S):
            hit.append(name)
        elif any(f[0] == w[0] and near(f, w) for f in t.get("fuzzy", []) for w in typed):
            hit.append(name)
        elif t.get("also") == "media" and any(re.search(rf"(?<!\w){re.escape(m)}(?!\w)", low) for m in media_titles()):
            hit.append(name)
    return hit


def pick(msg: str, rules: dict, rows: dict, cfg: dict):
    """(topics, [(score, row id)]) for one message."""
    if not msg.strip() or SYSTEM_RE.match(msg):
        return [], []
    if len(msg) > 6000:  # a long paste: the question is at the start or the end
        msg = msg[:3000] + "\n" + msg[-3000:]
    hits = [x for x in rank(msg, rows) if x[0] >= MIN_SCORE]
    return topics_for(msg, cfg), [x for x in hits if x[0] >= 0.6 * hits[0][0]][:ROWS]


def show_row(key: str, row: tuple, full=False) -> str:
    first, rest = row
    if not full and len(first) + len(rest) > ROW_CHARS:
        rest = rest[:max(80, ROW_CHARS - len(first))].rsplit(" ", 1)[0] + f" ... (rest: ctx.py get {key})"
    return f"- {first}: {rest}"


def render(topics: list, hits: list, rules: dict, rows: dict, cfg: dict, seen: set) -> tuple:
    """(text to add, ids now shown). Never over HOOK_CAP; whatever doesn't fit is named, not dropped silently."""
    shown, blocks, left, size = [], [], [], 0
    row_text = "\n".join(show_row(k, rows[k]) for _, k in hits if k not in seen)
    room = HOOK_CAP - len(row_text) - 1300
    done = set(seen)
    for t in topics:
        cut, more = False, []
        for ref in cfg["topics"][t]["rules"]:
            for k in resolve(ref, rules):
                if k in done:
                    continue
                if size + len(rules[k]) > room:
                    cut = True
                    continue
                blocks.append(rules[k])
                size += len(rules[k])
                shown.append(k)
                done.add(k)
        if cut:
            left.append(t)
        elif cfg["topics"][t].get("more") and any(k in shown for r in cfg["topics"][t]["rules"] for k in resolve(r, rules)):
            more = [k for r in cfg["topics"][t]["more"] for k in resolve(r, rules)]
            blocks.append(f"(longer version if needed: ctx.py get {' / '.join(more)})")
            size += len(blocks[-1])
    if not blocks and not row_text and not left:
        return "", []
    out = ["CTX (ctx.py): the parts of the vault that match this message. The rules are the user's and in force; "
           "the rows are word matches from the maps, ignore any that don't fit."]
    if blocks:
        out.append(f"RULES [{', '.join(topics)}]\n" + "\n".join(blocks))
    if left:
        out.append("DID NOT FIT, fetch before acting on it: " + ", ".join(f"{ME} get {t}" for t in left))
    if row_text:
        out.append("WHERE THINGS ARE\n" + row_text)
        shown += [k for _, k in hits if k not in seen]
    return "\n\n".join(out), shown


def not_loaded(cfg: dict, rules: dict, have: set) -> str:
    """One line per message. Word matching misses a lot; the model understands the rest, if reminded that these exist."""
    left = [n for n, t in cfg["topics"].items() if not any(k in have for r in t["rules"] for k in resolve(r, rules))]
    return ("CTX rules not loaded in this chat: " + ", ".join(left) + ". Matching is by word and misses a lot: if this message, or "
            f"what you're about to do, is about one of them, run `{ME} get <topic>` first.") if left else ""


# ---- hook -----------------------------------------------------------------

def state_file(session: str) -> Path:
    return STATE / (re.sub(r"[^A-Za-z0-9-]", "", session)[:80] + ".json")


def in_vault(payload: dict) -> bool:
    """The hook is installed per computer, so it also fires in your other projects. Stay quiet there."""
    for d in (payload.get("cwd"), os.environ.get("CLAUDE_PROJECT_DIR")):
        if d:
            p = Path(d).resolve()
            if p == VAULT or VAULT in p.parents:
                return True
    return False


def on_prompt(payload: dict) -> str:
    msg, session = payload.get("prompt"), str(payload.get("session_id") or "")
    if not isinstance(msg, str):
        return ""
    rules, rows, cfg = load()
    topics, hits = pick(msg, rules, rows, cfg)
    st = {"n": 0, "seen": {}}
    f = state_file(session) if session else None
    if f and f.exists():
        try:
            st = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            pass
    st["n"] += 1
    seen = {k for k, n in st["seen"].items() if st["n"] - n < REPEAT_AFTER}
    text, shown = render(topics, hits, rules, rows, cfg, seen)
    if msg.strip() and not SYSTEM_RE.match(msg):
        text += ("\n\n" if text else "") + not_loaded(cfg, rules, seen | set(shown))
    st["seen"].update({k: st["n"] for k in shown})
    if f:
        try:
            STATE.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps(st), encoding="utf-8")
        except OSError:
            pass
    return text


def on_start(payload: dict) -> str:
    session = str(payload.get("session_id") or "")
    try:
        if session:
            state_file(session).unlink(missing_ok=True)
        for old in STATE.glob("*.json"):
            if time.time() - old.stat().st_mtime > 14 * 86400:
                old.unlink()
    except OSError:
        pass
    rules, _, cfg = load()
    always = [k for r in cfg.get("every_session", []) for k in resolve(r, rules)]
    edited = changed(rules, cfg)
    new = edited + unsorted(rules, cfg)
    gone = [k for k in cfg.get("core_hashes", {}) if k not in rules]
    out, size = [], 0

    def add(keys):
        nonlocal size
        for k in keys:
            if size + len(rules[k]) > HOOK_CAP - 2500:
                out.append(f"- did not fit, fetch it now: {ME} get {k}")
                continue
            out.append(rules[k])
            size += len(rules[k])

    me = SOURCES["me"].read_text(encoding="utf-8")
    if "<<" in (re.findall(r"(?ms)^## Who I am$(.*?)(?=^## |\Z)", me) or [""])[0]:
        out.append("CTX (ctx.py): AIOS/me.md still has << >> placeholders, so this vault is not set up yet. Say so and offer "
                   "it: the user only has to say \"set yourself up\" (AIOS/skills/setup-vault/SKILL.md).")
    if always:
        out.append("CTX (ctx.py): who you are working with.")
        add(always)
    if new:
        out.append("CTX (ctx.py): the user's rules that no topic covers, or that changed since core.md was written. In force now. "
                   "Where core.md says something else, THESE win.")
        add(new)
    if gone:
        out.append("The user removed or reworded these, so ignore them in core.md: " + ", ".join(gone)[:900])
    return "\n".join(out)[:HOOK_CAP]


def hook() -> None:
    event = "UserPromptSubmit"
    try:
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        event = payload.get("hook_event_name", event)
        if not in_vault(payload):
            sys.exit(0)
        text = on_start(payload) if event == "SessionStart" else on_prompt(payload)
    except Exception as e:  # a silent failure here would mean no rules and nobody knowing
        text = (f"CTX BROKEN ({type(e).__name__}: {e}). The user's rules did not load for this message. Tell them in one line, "
                f"read {SOURCES['me']} yourself, then look into it: {ME} check")
    if text:
        print(json.dumps({"suppressOutput": True, "hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}))
    sys.exit(0)


def hook_command() -> str:
    return f'"{sys.executable}" "{Path(__file__).resolve()}" --hook'


def hook_status() -> str:
    """'on', 'off', or 'no app' (no Claude settings folder on this computer)."""
    seen = False
    for path in SETTINGS:
        if not path.parent.exists():
            continue
        seen = True
        try:
            hooks = json.loads(path.read_text(encoding="utf-8")).get("hooks", {}) if path.exists() else {}
            if all(any(str(Path(__file__).resolve()) in str(h.get("command", "")) for g in hooks.get(e, []) for h in g.get("hooks", []))
                   for e in ("UserPromptSubmit", "SessionStart")):
                return "on"
        except (ValueError, AttributeError, OSError):
            pass
    return "off" if seen else "no app"


def install_hook() -> int:
    """Merge into every Claude settings file on this computer. Safe to run twice, keeps every other hook."""
    entry = {"type": "command", "command": hook_command(), "timeout": 15}
    done = 0
    for path in SETTINGS:
        if not path.parent.exists():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
            for event in ("UserPromptSubmit", "SessionStart"):
                groups = data.setdefault("hooks", {}).setdefault(event, [])
                for g in groups:        # only this vault's own old entry; a second vault keeps its hook
                    g["hooks"] = [h for h in g.get("hooks", []) if str(Path(__file__).resolve()) not in str(h.get("command", ""))]
                groups[:] = [g for g in groups if g.get("hooks")] + [{"hooks": [entry]}]
        except (ValueError, AttributeError):
            print(f"  !! {path} isn't settings I understand, leaving it alone.")
            continue
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"  installed -> {path}")
        done += 1
    print("  Restart the Claude app so it re-reads its settings." if done
          else "  !! no Claude settings folder found on this computer.")
    return 0 if done else 1


# ---- commands -------------------------------------------------------------

def check() -> tuple:
    """(broken, hints). Broken: a rule or the loader can't work. Hints: works, could be tidier."""
    if not CORE.exists():
        return ["AIOS/core.md is missing, so nothing is always loaded"], []
    rules, rows, cfg = load(raw=True)
    core, bad, hints = CORE.read_text(encoding="utf-8"), [], []
    refs = [("in_core", r) for r in cfg["in_core"]] + [("every_session", r) for r in cfg.get("every_session", [])]
    for name, t in cfg["topics"].items():
        refs += [(name, r) for r in t["rules"] + t.get("more", [])]
        if f"`{name}`" not in core:
            bad.append(f"topic '{name}' is not in core.md's Topics table")
        for s in t.get("say", []):
            if name not in topics_for(s, cfg):
                bad.append(f"topic '{name}' does not fire on its own example: {s!r}")
    for where, r in refs:
        n = len(resolve(r, rules))
        if n > 1:
            bad.append(f"{where}: '{r}' matches {n} rules, make it longer")
        elif not n:
            hints.append(f"{where}: no rule starts with '{r}' any more (removed or reworded). Fine if you meant to")
    live = load()[0]
    hints += [f"changed since core.md was written: {k}. Update core.md to match, then: ctx.py accept" for k in changed(live, cfg)]
    hints += [f"in no topic, so it loads every session: {k}" for k in unsorted(live, cfg) if not k.startswith("voice:")]
    if len(core) > CORE_CAP:
        hints.append(f"core.md is {len(core)} chars, better under {CORE_CAP}: shorten a rule, or move it to a topic")
    if not rows:
        bad.append("no rows found in vault-map.md / skill-map.md, their tables changed shape")
    claude = VAULT / "CLAUDE.md"
    if not claude.exists() or "@AIOS/core.md" not in claude.read_text(encoding="utf-8"):
        bad.append("CLAUDE.md has no line '@AIOS/core.md', so core.md is not always loaded")
    return bad, hints


def selftest() -> int:
    """On a throwaway vault, never on your files."""
    global VAULT, CORE, TOPICS, MEDIA, SOURCES, STATE, SETTINGS
    with tempfile.TemporaryDirectory() as t:
        VAULT = Path(t).resolve() / "My Vault"
        A = VAULT / "AIOS"
        CORE, TOPICS, MEDIA, STATE = A / "core.md", A / "ctx-topics.json", VAULT / "Media", Path(t) / "state"
        SOURCES = {k: A / f"{k}.md" for k in SOURCES}
        SETTINGS = [Path(t) / "home" / "settings.json"]
        MEDIA.mkdir(parents=True)
        A.mkdir()
        (MEDIA / "Some Long Show.md").write_text("x", encoding="utf-8")
        CORE.write_text("# core.md\n| `building` | `fun` | `big` |", encoding="utf-8")
        (VAULT / "CLAUDE.md").write_text("@AIOS/core.md", encoding="utf-8")
        me = ("# me\n\n## Who I am\n\n- **Dana**\n- Lives in << town >>\n\n## My devices\n\n- << laptop >>\n\n"
              "## How to work with me\n\n- **Be direct.** No sugar.\n- **Build small.** One step.\n- **No spoilers.** Ever.\n"
              "- **Big one.** " + "x" * 8800 + "\n- **Never use blue.**\n- << your own >>\n\n## End\n\nx\n")
        SOURCES["me"].write_text(me, encoding="utf-8")
        SOURCES["map"].write_text("| If I ask about... | Look in |\n|---|---|\n| Router password | `Network.md` |\n"
                                  + "".join(f"| thing{i} | file{i} |\n" for i in range(80)), encoding="utf-8")
        cfg = {"in_core": ["me:be-direct", "me:end"], "every_session": ["me:who-i-am"], "topics": {
            "building": {"when": r"\bbuild\b", "fuzzy": ["build"], "rules": ["me:build-small"], "say": ["build it"]},
            "fun": {"when": "zzz", "also": "media", "rules": ["me:no-spoilers"], "say": []},
            "big": {"when": "huge", "rules": ["me:big-one"], "say": ["huge"]}}}
        TOPICS.write_text(json.dumps(cfg), encoding="utf-8")
        rules, rows, cfg = load()
        cfg["core_hashes"] = {k: digest(rules[k]) for r in cfg["in_core"] for k in resolve(r, rules)}
        TOPICS.write_text(json.dumps(cfg), encoding="utf-8")

        assert near("insatll", "install") and not near("ski", "skis2x")
        assert "me:my-devices" not in rules and "town" not in rules["me:who-i-am"], "placeholders must never load as facts"
        assert pick("<task-notification>build</task-notification>", rules, rows, cfg) == ([], [])
        assert pick("hi", rules, rows, cfg) == ([], [])
        assert topics_for("biuld it", cfg) == ["building"], "one typo"
        assert topics_for("is some long show good", cfg) == ["fun"], "a title in Atlas/Media"
        assert "building" in pick("x " * 4000 + "build me a game", rules, rows, cfg)[0], "question after a long paste"
        assert [k for _, k in pick("whats the router password", rules, rows, cfg)[1]] == ["map:router-password"]
        assert "map:if-i-ask-about" not in rows, "table headers are not rows"

        ask = {"session_id": "s1", "prompt": "build it", "cwd": str(VAULT / "AIOS")}
        first = on_prompt(ask)
        assert "Build small" in first and "Be direct" not in first
        assert "Build small" not in on_prompt(ask), "already shown must not repeat"
        start = on_start({"session_id": "s1"})
        assert "Dana" in start and "Never use blue" in start and "Be direct" not in start and "not set up" in start
        SOURCES["me"].write_text(me.replace("<< town >>", "Brno"), encoding="utf-8")
        assert "not set up" not in on_start({}), "blanks further down must not nag every session"
        SOURCES["me"].write_text(me, encoding="utf-8")
        assert "Build small" in on_prompt(ask), "a fresh or compacted session gets it again"
        assert "DID NOT FIT" in on_prompt({"session_id": "s2", "prompt": "huge"})
        SOURCES["me"].write_text(me.replace("No sugar.", "Sugar please."), encoding="utf-8")
        assert "Sugar please" in on_start({}), "an edited core rule must surface"
        SOURCES["me"].write_text(me.replace("- **Be direct.** No sugar.\n", ""), encoding="utf-8")
        assert "ignore them in core.md: me:be-direct" in on_start({}), "a removed rule must stop applying"
        SOURCES["me"].write_text(me, encoding="utf-8")
        assert in_vault(ask) and not in_vault({"cwd": t}) or os.environ.get("CLAUDE_PROJECT_DIR")
        assert check()[0] == [], check()

        assert hook_status() == "no app"
        SETTINGS[0].parent.mkdir()
        SETTINGS[0].write_text(json.dumps({"model": "x", "hooks": {"UserPromptSubmit": [{"hooks": [{"command": "other"}]}]}}), encoding="utf-8")
        assert hook_status() == "off" and install_hook() == 0 and install_hook() == 0 and hook_status() == "on"
        data = json.loads(SETTINGS[0].read_text(encoding="utf-8"))
        assert data["model"] == "x" and len(data["hooks"]["UserPromptSubmit"]) == 2, "other hooks stay, ours is there once"
        SETTINGS[0].write_text("{broken", encoding="utf-8")
        assert install_hook() == 1 and SETTINGS[0].read_text(encoding="utf-8") == "{broken", "never clobber unreadable settings"
    print("ctx.py selftest: ok")
    return 0


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")     # Windows consoles
    a = sys.argv[1:]
    if a[:1] == ["--hook"]:
        hook()
    if a[:1] == ["--install-hook"]:
        return install_hook()
    if "--selftest" in a:
        return selftest()
    if a[:1] == ["--hook-status"]:
        state = hook_status()
        print(f"ctx hook: {state}")
        return 0 if state == "on" else 1
    if a[:1] == ["check"]:
        bad, hints = check()
        print("\n".join([f"ctx check: BROKEN: {b}" for b in bad] + [f"ctx check: note: {h}" for h in hints])
              or f"ctx check: ok, every rule reachable, core.md {len(CORE.read_text(encoding='utf-8'))} chars")
        return 1 if bad or (hints and "--strict" in a) else 0
    rules, rows, cfg = load()
    if a[:1] == ["accept"]:
        cfg["core_hashes"] = {k: digest(rules[k]) for r in cfg["in_core"] for k in resolve(r, rules)}
        TOPICS.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"ctx: core.md marked as matching {len(cfg['core_hashes'])} rules")
        return 0
    if a[:1] == ["list"]:
        for k, v in rules.items():
            home = [n for n, t in cfg["topics"].items() if any(k.startswith(r) for r in t["rules"] + t.get("more", []))]
            print(f"{k:<50} {len(v):>5}  {', '.join(home) or ('core' if any(k.startswith(r) for r in cfg['in_core']) else 'every session')}")
        return 0
    if len(a) < 2 or a[0] not in ("get", "find", "test"):
        print(__doc__)
        return 2
    arg = " ".join(a[1:])
    if a[0] == "get":
        t = cfg["topics"].get(arg)
        keys = [k for r in t["rules"] + t.get("more", []) for k in resolve(r, rules)] if t else resolve(arg, rules)
        out = [rules[k] for k in keys] or [show_row(k, rows[k], True) for k in rows if k == arg]
        out = out or [show_row(k, rows[k], True) for k in rows if k.startswith(arg)]
        print("\n\n".join(out) or f"nothing called {arg!r}. Topics: {', '.join(cfg['topics'])}. Or: ctx.py find \"{arg}\"")
        return 0 if out else 1
    if a[0] == "test":
        topics, hits = pick(arg, rules, rows, cfg)
        text, _ = render(topics, hits, rules, rows, cfg, set())
        print(text or "(nothing added)")
        print(f"\n-- {len(text)} chars, topics: {topics}, rows: {[(round(s, 1), k) for s, k in hits]}")
        return 0
    docs = dict(rows, **{k: (v[:120], v) for k, v in rules.items()})
    hits = rank(arg, docs)[:8]
    for _, k in hits:
        print(show_row(k, docs[k]) if k in rows else f"- RULE {k}: {rules[k][:300]} ... (all: ctx.py get {k})")
    if not hits:
        print(f"nothing in the rules or maps. Try: grep -i \"{arg}\" AIOS/generated/where.md")
    return 0 if hits else 1


if __name__ == "__main__":
    sys.exit(main())
