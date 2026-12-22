---
title: blueprint-changes
tags:
  - reference
---

# What changed in the blueprint

This is the file that turns a pile of file diffs into a question a human can
answer. When someone runs the updater, this is what they read:

> **[3] Screenshots get their own folder**
> Right now a picture you send lands in `Inbox/` with everything else. This
> gives pictures their own home under `AIOS/history/`, writes a little note
> next to each one saying what was in it, and keeps an index of the lot. Want
> it?

Without an entry here they'd instead read *"updates the script shot.py"*, which
tells them nothing and gets declined out of caution.

> [!important] The rule for writing one
> **Describe what changes for the person, not what changed in the code.** They
> have never read your code and never will. "Screenshots get saved somewhere
> better now" is right. "Refactors `shot.py` to use `pathlib`" is wrong — it's
> true, and it's useless.
>
> Anything with no entry here still gets offered — the updater falls back to a
> generated description and their AI reads the raw diff. Nothing is ever
> invisible. An entry just makes it a decision they can actually make.

## The format

Blocks in any order. Newest at the top is easiest to read.

```
### id: some-stable-id
title: One line, plain English, no jargon
files: AIOS/scripts/thing.py, AIOS/reference/thing.md
needs: nothing            (or: Python 3.9+, or: a GitHub account — optional)

The body. Two or three sentences. What's different for them afterwards, and
why they might want it. Write it like you're telling a friend, because you
are.
```

- **`id:`** never changes once shipped. It's what "they said no to this
  already" is keyed on. Change the id and everyone who declined gets asked
  again.
- **`files:`** every file the change touches. Those files then get grouped
  under this one question instead of appearing as six separate ones.
- **`needs:`** anything extra required. Leave it as `nothing` most of the time.
- Editing the body of a shipped entry is fine and re-asks nobody. Editing the
  **files** re-asks the people who declined it, once, marked as *"you said no
  to this before, it has changed since"*. That's deliberate.

---

## Changes

### id: rules-load-only-when-needed
title: Your AI stops reading every rule file before you've typed a word
files: AIOS/core.md, AIOS/scripts/ctx.py, AIOS/config/ctx-topics.json, CLAUDE.md, AGENTS.md
needs: Claude Code for the automatic part (optional, other AIs keep reading me.md)

Until now every session began by reading all your rules and both maps in full,
even if you only wanted to say hi. Now one short file with the most important
rules is always loaded, and a small script looks at each message and adds only
the rules that fit: buying rules when you're buying something, file rules when
you're deleting something. Chats start lighter and your rules don't drown each
other out. Your own rules in `me.md` keep working without changes: any rule the
script can't place simply loads at the start of every session.

For the AI doing the merge: in their `CLAUDE.md`, replace the instruction to read
`me.md` and both maps with the `@AIOS/core.md` line and the paragraph under it,
keep everything they added themselves, run `python3 AIOS/scripts/ctx.py check`,
then `python3 AIOS/scripts/ctx.py --install-hook` and tell them to restart the app.

### id: rule-loader-in-setup-and-checks
title: Setup turns the new rule loading on, and the self-check tells you if it's off
files: AIOS/scripts/setup.py, AIOS/scripts/setup-check.py, AIOS/scripts/context-budget.py, AIOS/scripts/blueprint-manifest.py, AIOS/scripts/blueprint-update.py, AIOS/skills/update-vault/SKILL.md, AIOS/reference/migration.md, UPDATE-MY-VAULT.md
needs: nothing

Goes with the change above. Running setup on a new computer switches the lighter
rule loading on for you, the self-check has a line saying whether it's working,
and the updater treats your short rules file as yours, so no update can overwrite it.

### id: guides-explain-rule-loading
title: Your maps and guides describe how rules load now
files: AIOS/vault-map.md, AIOS/skill-map.md, AIOS/how-to-use-this.md, AIOS/character.md, Home.md, README.md
needs: the rule loading change above, otherwise skip it

These files used to tell the AI, and you, that every rule file is read at the
start of each session. They now explain the short always-loaded file, how the
rest gets added when a message needs it, and how to see what a message would
load. They're half yours, so your AI adds the new lines by hand and keeps
everything you wrote. If you skipped earlier updates to your maps, it picks
those up here too.

### id: links-save-themselves
title: Links you paste can save themselves
files: AIOS/scripts/hook-link.py, AIOS/reference/setup.md
needs: Claude Code, and running one command to switch it on (optional)

Saving a link used to depend on the AI remembering to do it. If you switch this
on, every link you paste while working in your vault gets its own note, with the
page's real title, before the AI even answers. It opens the page once to read
that title. Off until you run `python3 AIOS/scripts/hook-link.py --install-hook`.

### id: backup-no-pileup-no-sync-copies
title: The git backup can't slow your computer down any more, and skips sync leftovers
files: AIOS/scripts/vault-snapshot.py
needs: nothing

Only matters if you use the optional git backup. When an upload took too long,
parts of it kept running in the background, and a new batch piled up every ten
minutes until the computer crawled. Now a stuck upload is stopped completely.
The backup also leaves out the "conflicted copy" files Dropbox makes, because
their names contain your computer's name, and it tells you in plain words when
a second computer is blocking the upload.

### id: run-logs-stay-small
title: The scripts' own logs stop growing forever
files: AIOS/scripts/scriptlog.py
needs: nothing

Every script writes down when it ran and what it printed. Nothing ever trimmed
that, and in one real vault a single log reached 67 MB and helped fill a free
Dropbox. Now long output is shortened and only the recent runs are kept. Your
notes are not touched, only these logs.

### id: standing-reminders
title: "Remind me every time until I say stop" now really works
files: AIOS/scripts/reminder.py, AIOS/scripts/session-digest.py
needs: nothing (it shows up by itself in Claude Code; any other AI has to run one command)

Tell your AI "remind me to renew my passport from Monday on, until I say stop"
and it comes back at the start of every session from that day. Before this, a
reminder was forgotten as soon as the chat ended. Say stop and it's gone.

### id: people-nicknames-and-hook
title: Your AI remembers people better, and knows their nicknames
files: AIOS/scripts/person.py, AIOS/scripts/hook-person.py
needs: Claude Code or the Claude desktop app for the automatic part (optional)

If a person's note says "goes by Sam", then "Sam" now finds that note instead
of starting a second one about the same person. There is also an optional
helper you can switch on: when a message is about someone you know, it reminds
your AI to save what it learned about them. Switching it on adds one line to
your Claude settings, and nothing leaves your computer.

### id: video-hook-folder-with-space
title: The automatic video watcher now works if your folder name has a space in it
files: AIOS/scripts/hook-video.py
needs: nothing

The optional helper that reads a video before your AI answers never started if
the path to your vault had a space in it, like "My Vault", and it never said
so. That's fixed. If you switched it on before, run
`python3 AIOS/scripts/hook-video.py --install-hook` once more after updating.

### id: me-md-spoilers-moves-pictures
title: Three new default rules: no spoilers, finish a move, hand off big photo batches
files: AIOS/me.md
needs: nothing

Your AI won't tell you anything past where you are in a show, game or book
unless you ask. When you tell it to move something it does the whole move
instead of asking or stopping halfway. And a big pile of pictures goes to a
cheaper helper, which saves your usage. This is your own rules file, so your AI
adds the lines by hand and keeps everything you wrote.

### id: release-check-reads-file-names
title: A safety check for people who publish their own copy of the blueprint
files: AIOS/scripts/blueprint-release.py
needs: nothing

You can skip this if you only use the vault for yourself. If you share your own
version publicly, the check that looks for personal details before publishing
now reads file names too, not just what's inside the files. It missed a few
once, because the computer's name was in the file name.

### id: tool-lists-name-reminder-and-person-hook
title: The tool lists mention the new reminder and people helpers
files: AIOS/skill-map.md, AIOS/reference/setup.md
needs: nothing

Your AI looks in these two lists to know what it can do. They now name the
reminder and the people helper, so it uses them without you having to say
which script. Take this one if you took either of those.

### id: tidy-housekeeping-report
title: Say "tidy" and your AI hands you a housekeeping list
files: AIOS/scripts/tidy.py
needs: nothing

Saying "tidy" now gets you one report instead of a hunt through the vault: notes
that look like duplicates of each other, notes nothing else links to, and broken
links or bad note headers. It only lists what it found and changes nothing, so
you pick what to act on. The tooling map and the script catalogue now name it
too.

### id: instructions-count-fixes
title: Two small counts in the setup instructions were wrong and are fixed
files: CLAUDE.md, AIOS/scripts/setup.py
needs: nothing

The instructions your AI reads said six skills ship with the vault; there are
seven. The setup script's own description listed five scheduled jobs when it
actually sets up six. Nothing behaves differently, your AI just stops reading
the wrong number. `CLAUDE.md` is one of the files that's half yours, so your
AI merges that one word by hand.

### id: snapshot-clear-git-messages
title: The version-history backup now says plainly what's wrong and how to fix it
files: AIOS/scripts/vault-snapshot.py
needs: nothing

If git (the free program that keeps a full history of your notes) isn't
installed, the snapshot now says exactly that and gives the install command,
instead of telling you to "run this script once" when you just did. If git is
installed but doesn't know your name yet, the error now includes the two lines
to type once to fix it. When it runs and what it saves are unchanged.

### id: radar-capture-fresh-vault
title: The "things I want to check out" list now accepts new items from day one
files: AIOS/scripts/capture.py, Atlas/Radar.md
needs: nothing

In a brand-new vault, asking your AI to add something to the Radar list
failed with "has lost its marker": the list shipped without the hidden line
that tells the script where new rows go, and its columns didn't match what the
script writes. The list now has both, and the script's help names the allowed
types and statuses. If you already use your own Radar list, your AI merges
this carefully and keeps every row you have.

### id: me-md-troubleshooting-and-answer-habits
title: Three more default habits for how your AI works with you
files: AIOS/me.md
needs: nothing

Three new lines in the "how to work with me" template. When something is
broken, your AI looks at the cheap evidence first (the app's own logs, what
the system reports, what changed since it last worked) before digging into
source code. It no longer tells you something "doesn't exist" just because a
local package search or its own memory came up empty. And after a long
research job it gives you the answer first, then the result in six lines or
fewer, with the details saved in a note instead of piled above the answer.

### id: daily-brief-no-rewrite
title: The daily brief no longer rewrites itself if today's is already done
files: AIOS/skills/daily-brief/SKILL.md
needs: nothing

If you ask for the brief twice in a day, your AI now tells you in one line
that today's is already written and stops, instead of writing it again. Say
"redo the brief" when you actually want it rewritten.

### id: skill-map-taste-and-selftest-rows
title: Two scripts that already ship are now listed in the tooling map
files: AIOS/skill-map.md
needs: nothing

The tooling map now lists the script that keeps a one-file summary of
everything you like and dislike (`taste.py`), and the script that checks that
every other script still runs (`selftest-all.py`). Both were already in your
vault but nothing told your AI they were there, so it could not reach for
them. The `tidy` row now also says which script does the housekeeping list.

### id: naming-allowlist-format
title: The duplicate-note check now says how to silence a false alarm
files: AIOS/reference/naming.md
needs: nothing

When the check flags two notes as possible duplicates but they really are
different things, you add a row to a small table. The page now says exactly
what that row has to look like: two note paths in backticks, one pair per
row. A row written any other way is silently ignored, which is why the alarm
kept firing.

### id: vault-map-cooldowns-and-generated-files
title: The vault map now covers waiting periods and two generated files
files: AIOS/vault-map.md
needs: nothing

Adds a folder row and a "where do I look" row for `Calendar/Cooldowns.md`,
the list of waiting periods you're inside (a trial, a lockout, a returns
window) with the exact day each one unlocks. Also names two generated files
the map was missing: the list of corrections that stuck, and the one-line
digest of past Claude Code sessions. It also now says the raw-chat folder is
only filled if you run the backup with `--raw`.

### id: setup-catalog-complete
title: The script catalogue now lists every script in your vault
files: AIOS/reference/setup.md
needs: nothing

The catalogue page is meant to say what each script does, but twenty-two of
them were missing from it, so your AI had to open each file to find out.
They're all in now, one plain line each: search, the link graph, saving
links and videos, screenshots, money and screen-time logs, backups, the new
housekeeping list (`tidy.py`), and the rest.

### id: diary-duplicate-guard
title: The diary stops you writing the same event twice
files: AIOS/scripts/diary.py
needs: nothing

If you (or your AI) mention the same thing in two chats — "the parcel arrives
Saturday" — it used to be written into your diary twice. Now the diary
checks the last three days first and, if a line already says the same thing,
refuses to add another and shows you the line that's there. If it really is
a different event, add `--force` to write it anyway. It also fixes a link at
the top of the generated events index that pointed at a note a new vault
doesn't have yet, which made the vault check complain after your first diary
entry.

### id: logchange-unrecorded-image-warning
title: Saving to the vault now warns about pictures with no note, and keeps two lists up to date
files: AIOS/scripts/logchange.py
needs: nothing

A picture copied into the vault by hand has no note saying what it shows or
where it came from, so a month later nobody knows. Now every time anything is
saved to the vault, you get a warning listing any picture that has no note
next to it, plus the one command that fixes each one. It only warns — it never
blocks anything or moves any file.

Two smaller fixes ride along in the same script. Saving a note under
`Atlas/Media/`, `Atlas/Worlds/`, a purchase project, or your money note now
rebuilds your "what I play, watch and read" list on the spot, instead of only
when you remembered to run its script. And the warning that your
always-loaded files got too big now reads its list of which files count from
the size-checking script, so it can't drift out of date.

### id: claude-code-backup-raw-opt-in
title: Chat backups no longer copy the huge raw files unless you ask
files: AIOS/scripts/backup-claude-code.py
needs: nothing

The Claude Code backup used to save every chat twice: once as readable text
and once as the raw original files. The raw copies grow to gigabytes in a busy
vault and can fill a free cloud-sync plan. Now only the readable text is
saved by default. **This changes the default for everyone who already uses
the backup:** from now on it saves the readable text only, and the raw
originals are only copied if you run the backup with `--raw`. Raw copies you
already have are left alone. The chat index it writes also no longer links to
a Cowork index that may not exist on your machine.

### id: python-optional
title: Tell your AI that Python is optional
files: CLAUDE.md
needs: nothing

Python was always described as required, but the instructions your AI follows
call Python scripts for diary entries, change receipts and name checks, so
without it the AI had nothing to fall back on. The blueprint's CLAUDE.md now has a
short paragraph saying Python is optional: if there is none, or a script fails, the
AI does the same job by hand (a one-line receipt in today's daily note, notes
written straight into their folders, search with its own file tools) and tells you
once that Python would automate it. This file holds your own wording, so a script
never writes it: your AI adds that one paragraph by hand when you accept this.

### id: windows-tested
title: Windows fix: search and links no longer look inside folders they should skip
files: AIOS/scripts/graph.py, AIOS/scripts/search.py, AIOS/scripts/blueprint-release.py, AIOS/scripts/blueprint-manifest.py
needs: nothing

The blueprint's automatic tests now run on Windows as well as Linux and macOS, and
the first Windows run found a real bug: on Windows, search and the link tools did
not skip the folders they are meant to skip (a private folder, history), because
of how Windows writes folder paths. They would have indexed and searched them.
That is fixed, and the tests now check it on all three systems. On Linux and macOS
nothing changes. Nothing in your own notes is touched.

### id: one-command
title: One command with six verbs instead of fifty scripts to remember
files: vault, AIOS/scripts/vault.py, AIOS/scripts/dream.py
needs: nothing

You no longer need to know the scripts exist. `python3 vault` lists six things you
can do: `find` a note, see what `links` to it, `remember` a rule, look at `recent`
sessions, `check` the vault is healthy, and `update` from the blueprint. Each one
just runs the script that already did the job, so nothing changed underneath and
the old commands still work. Listing your learned rules before you have any now
tells you how to add one instead of printing nothing.

### id: search-on-a-real-index
title: Search uses a proper full-text index and the empty Privat folder is no longer shipped
files: AIOS/scripts/search.py
needs: nothing

`search.py` now builds a SQLite full-text index (SQLite is already part of
Python, nothing to install) and keeps it in `~/.cache/aios/` rather than inside
your vault, so a synced folder like Dropbox can never corrupt it. Searches
stay fast as your vault grows to tens of thousands of notes, the title of a note
counts more than its body, and if the index is ever damaged it simply rebuilds.
If your Python lacks full-text support it falls back to the older, simpler
index. The blueprint also stopped shipping an empty `Privat/` placeholder
folder; if you have your own, every script still skips it exactly as before.

### id: tested-scripts-faster-search-rule-review
title: Everything is tested in one command, search stays fast, and learned rules wait for your OK
files: AIOS/scripts/selftest-all.py, AIOS/scripts/blueprint-update.py, AIOS/scripts/blueprint-manifest.py, AIOS/scripts/search.py, AIOS/scripts/dream.py
needs: nothing

`selftest-all.py` compiles every script and runs each script's built-in
self-test on throwaway data, so you can prove your copy works with one command.
The updater now has its own end-to-end test: it checks that a missing script is
restored, that a hand-edited `me.md` and anything in `Privat/` are never touched,
and that undo puts everything back. `search.py` now keeps a saved index of word
counts and re-reads only notes that changed, so searches stay fast as your
vault grows (about seven times faster on a vault of several hundred notes).
`dream.py` learned two commands: `pin` marks a rule you have reviewed and keeps
it forever, and `reject` stops a wrong rule from ever being learned again. A rule
that reached "confirmed" is now listed as "not yet reviewed" until you pin it, so
nothing becomes a standing rule without you seeing it. Nothing in your own notes
is touched.

### id: mcp-server-and-ai-links
title: Other AI tools can use your vault, rewording counts as the same rule, and an optional AI link-suggester
files: AIOS/scripts/mcp-server.py, AIOS/scripts/graph.py, AIOS/scripts/search.py, AIOS/scripts/dream.py
needs: nothing

`mcp-server.py` is a tiny connector (MCP is the standard way AI apps call
outside tools) that lets Claude Code, Codex, Cursor or Claude Desktop search your
vault, follow its links, look up past sessions and read your learned rules
directly. It runs locally, adds no new abilities, and the one command to connect
it is in its first lines. Meaning-based search now talks to current Ollama
(`/api/embed`) and still works with older versions. `dream.py` counts a reworded
correction as the same rule ("don't delete files without asking me" and "never
delete stuff without asking" add up together instead of splitting).
`graph.py ai "Note"` asks your own `claude` command which notes a note should
link to even when it never names them. It only prints suggestions and writes
nothing, and it does nothing unless you call it.

### id: search-and-link-suggestions
title: Ranked search (optionally by meaning) and "you mention this but never linked it"
files: AIOS/scripts/search.py, AIOS/scripts/graph.py, AIOS/scripts/session-digest.py, AIOS/scripts/setup.py, AIOS/scripts/setup-check.py
needs: nothing

`search.py "what you mean"` returns the best-matching notes, ranked, in about a
second, with no AI. Add `--semantic` and, if you run Ollama (a free program that
runs AI models on your own computer) with its `nomic-embed-text` model, it also
finds notes by meaning, so "automobile" finds a note that only says "car". If
Ollama is not running it says so and falls back to the normal search instead of
failing. `graph.py suggest` lists connections nobody wrote: a note that names
another note several times without ever linking it. `session-digest.py` can now
rebuild its session list every hour on its own, and setup turns that on (and
checks it) when Claude Code is on the machine. Nothing in your own notes is
touched.

### id: session-start-recall
title: A new session starts knowing what the last ones did
files: CLAUDE.md
needs: session-digest.py from the entry above

CLAUDE.md now asks your AI to run `session-digest.py context` at the start of a
session, which prints what recent sessions in this vault were about and which
files they changed, so it can pick up where the last one stopped. This file
holds your own wording, so a script never writes it: your AI adds the one
sentence by hand when you accept this.

### id: memory-graph-rules-sessions
title: Three new tools - remember what you keep correcting, see how notes connect, recall past sessions
files: AIOS/scripts/dream.py, AIOS/scripts/graph.py, AIOS/scripts/session-digest.py
needs: nothing

Three small tools, none of which use an AI or send anything anywhere. `dream.py`
keeps a count of corrections and preferences you repeat: say the same thing
three times and it becomes a confirmed rule with a confidence score, and a rule
nobody has needed for four months quietly expires. Every change is backed up
first and `rollback` undoes the last one. `graph.py` answers "what connects
these two notes" and "which notes does everything lead to" from the links you
already wrote, in about a second. `session-digest.py` turns your past Claude
Code sessions into one readable line each (what you asked, which files changed),
so a new session can pick up where the last stopped. Nothing runs by itself and
nothing in your own notes is touched; you call them when you want them.

### id: updater-stops-re-asking
title: Updating stops re-asking old changes, and a fresh copy checks clean
files: AIOS/scripts/blueprint-update.py, AIOS/scripts/blueprint-release.py, AIOS/scripts/stale-check.py, AIOS/scripts/setup.py
needs: nothing

When one file got edited again, the updater used to bring back every older
change that had ever mentioned it, so a release with six real changes could
show up as twenty-seven questions. Now each file is credited only to the
newest change that covers it, and the change log itself is no longer offered
as something to approve. A release that really has six changes asks six
questions. Separately, the blueprint author's release check now says plainly
when it could not scan for personal details, instead of printing a green tick.
Two more rough edges on a fresh copy are gone: the stale-note check no longer
flags the demo notes (they were meant to be deleted) or your on-demand
reference files as lost, and setup suggests the install command for your own
Linux (pacman, dnf, apt) instead of always assuming apt. Nothing in your own
notes is touched.

### id: fresh-vault-checks-clean
title: The vault's own health checks stop reporting problems that aren't real
files: AIOS/scripts/vault-check.py, AIOS/scripts/stale-check.py, AIOS/scripts/route-check.py, AIOS/scripts/person.py, Atlas/People/People.md
needs: nothing

On a brand-new copy, the integrity check reported two problems before you had
written a single note: the People index linked to two notes ("Family",
"Friends and social") that setup never creates, and the vault's front-page
`README.md` lacked the small header block that ordinary notes carry. Neither
was a real problem, and a check that complains on day one teaches you to
ignore it. The People index now links to those two notes only once you have
them. And the files at the top of the vault that AI tools and GitHub read
directly (`README.md`, `CLAUDE.md`, the new `AGENTS.md`) are no longer
treated as notes that are missing a header, missing links, or filed in the
wrong place. Two more false alarms from right after setup are gone as well:
the copies of the skills that setup puts in `.claude/skills/` no longer show
up as fourteen unlinked, unmapped notes, and the example project note no
longer sets off a "this project isn't in your map" warning on your first save.
If you've already logged people, nothing in your People index is lost: it
rebuilds from your own people notes every time someone is logged.

### id: screentime-one-row-per-day
title: Screen time and sleep keep one row per day, and a sleep number said in the morning goes on last night
files: AIOS/scripts/screentime.py, AIOS/scripts/paths.py
needs: nothing

Telling your AI your sleep in the morning and your screen time that evening
used to give the same day two rows, and every average then counted that day
twice. Now the second number fills in the empty half of the row that's already
there, and any note already on that row is kept, with the new note added after
it. A sleep number said on its own ("slept 7 hours") is filed on the night
before, because that's the night you actually slept. And anything logged after
midnight but before 4 a.m. counts for the evening before, not for a day that
has barely started.

### id: age-stays-current
title: The age written in your me.md keeps itself up to date
files: AIOS/scripts/facts-check.py, AIOS/reference/routines.md, AIOS/skill-map.md
needs: nothing

Your `me.md` says how old you are, and that number quietly becomes wrong on
your next birthday. Nothing re-checks it, so an AI reading the file keeps
repeating the old age with full confidence. This adds a small check that reads
the birth date you already wrote in `me.md`, works out your age from today's
real date, and corrects that one number when it's out of date, with a line in
today's change log saying so. It never touches anything else in the file, and
until a full birth date (day, month and year) is written there, it does nothing
and says why. Run it yourself any time, or let the daily brief run it.

### id: brief-says-not-checked
title: The daily brief tells you when it couldn't check something, instead of implying there was nothing
files: AIOS/skills/daily-brief/SKILL.md
needs: nothing

If the brief tries to check your email or calendar and the check itself fails
(the connection errors out, say), it now carries on with everything else and
writes a short "email: not checked" line, instead of quietly leaving that part
out. Before, a check that failed and an inbox that was genuinely empty looked
exactly the same, so you could read "nothing important today" when nothing had
actually been looked at. It also runs the age check from the change above each
morning, if you have that one, and only mentions it when it fixed something.

### id: me-md-search-before-asking
title: A new default in your starter file: look it up before asking you what a name means
files: AIOS/me.md
needs: nothing

One more line in the "how to work with me" part of `me.md`: when you mention a
name or a term the AI doesn't recognise, it searches your own notes first, then
the web, and only asks you if both come up empty. Before, it could spend a
question, and your time, on something one search would have answered.

### id: agents-md-pointer
title: AI tools other than Claude can find your vault's instructions too
files: AGENTS.md
needs: nothing

Some AI tools that aren't Claude, OpenAI's Codex for one, look for a file
called `AGENTS.md` when they open a folder, and never look at `CLAUDE.md`. This
adds that file to the top of your vault: a few lines telling any such tool to
read `CLAUDE.md` and follow it. A different AI then starts up the same way
Claude does, and there's still only one copy of the real instructions to keep
current. If you only ever use Claude, it does nothing, and deleting it is fine.

### id: video-transcripts
title: Videos you send actually get watched, not guessed at from the thumbnail
files: AIOS/scripts/video.py, AIOS/scripts/hook-video.py, AIOS/vault-map.md, AIOS/skill-map.md
needs: nothing (it downloads its own copy of yt-dlp on first use)

Before this, an AI answering about a video you sent was working from the
title and thumbnail — nothing actually opened it. Now a video link gets its
real transcript pulled and cached, and if that can't be done (private video,
no captions, network down), the AI is told plainly instead of guessing.
Optional one-time install for the strongest version — `python3
AIOS/scripts/hook-video.py --install-hook` — wires it in so the transcript
is already there the moment you paste the link, with no dependence on the
AI choosing to fetch it.

### id: link-notes
title: Every link you send gets saved as its own note
files: AIOS/scripts/link.py, AIOS/vault-map.md, AIOS/skill-map.md, AIOS/scripts/vault-check.py, Atlas/Links/Links.md, Atlas/Links/Links.base
needs: nothing

A URL pasted into a chat used to be gone the moment the chat scrolled. Now
each one gets its own note in `Atlas/Links/` — the real page title, what it
is, and a status (unread/read/useful/dead) — fetched automatically, with an
empty space at the bottom that's yours and never gets touched by an update.
Re-sending the same link updates its note instead of creating a duplicate.

### id: person-notes
title: Family, friends and teachers you mention get their own note
files: AIOS/scripts/person.py, AIOS/templates/person-note.md, AIOS/vault-map.md, AIOS/skill-map.md, AIOS/skills/auto-capture/SKILL.md, AIOS/scripts/vault-check.py, Atlas/People/People.md
needs: nothing

Mention someone specific — a sibling, a friend, a teacher — and they now get
their own small note the first time, with new details appended and dated
every time they come up again, instead of getting folded into a general
"family" or "friends" note where a specific detail about one person is easy
to lose. Works for an unnamed person too ("my maths teacher") until a name
is known.

### id: screentime-check
title: Screen time / sleep tracking can warn you instead of sitting silent
files: AIOS/scripts/screentime.py, Atlas/About Me/Screen time.md, AIOS/skills/daily-brief/SKILL.md, AIOS/skill-map.md
needs: nothing

The existing screen-time log can now watch itself: a near-zero sleep night,
a sustained low average, or a downward trend over two weeks gets flagged —
quietly, only when it's actually worth mentioning, and only once you've
logged at least one number. Wired into the daily brief if you use one, so
it can surface on its own instead of needing to be asked for.

### id: claude-code-backup-subagents
title: Claude Code backup now catches transcripts from spawned subagents too
files: AIOS/scripts/backup-claude-code.py
needs: nothing

If a Claude Code session spawns a subagent, its transcript is stored one
folder deeper than a normal session — and the backup script was only ever
looking at the top level, so those transcripts silently never made it into
the vault. Fixed; nothing to do on your end.

### id: screenshot-stamping
title: A screenshot you send now gets its facts saved permanently, not just read once
files: AIOS/scripts/shot.py, AIOS/skills/auto-capture/SKILL.md, AIOS/vault-map.md, AIOS/scripts/setup.py, AIOS/history/screenshots/Screenshots.md
needs: nothing

Before this, a screenshot got looked at once and the facts in it — coordinates,
prices, error text, whatever — went into a note if the AI remembered to.
Six months later the image itself was just a picture again. Now every
screenshot gets filed into its own dated folder, gets a short note next to it
saying what it showed and where it came from, and has those same facts
written invisibly inside the image file itself — so even if you copy the
picture out of the vault entirely, its story survives with it.

### id: money-tracking
title: Track your real balance without opening a banking app mid-conversation
files: AIOS/scripts/money.py, Atlas/About Me/Money.md, AIOS/skill-map.md, AIOS/vault-map.md, Atlas/About Me/About Me.md
needs: nothing

State a number — "spent 40 on X" or "I've got 350 in the bank" — and it gets
logged to a running ledger with the balance kept current, instead of living
only in that one conversation. Ships with an empty ledger; nothing is
invented on your behalf.

### id: media-worlds-catalog
title: One page lists everything you're watching, playing, or buying
files: AIOS/scripts/catalog.py, AIOS/vault-map.md, AIOS/skill-map.md
needs: nothing

Right now, "what shows am I watching" means an AI opening every note in
`Atlas/Media/` one at a time. This rebuilds a single page — every show, game,
book and world by status, plus what you're deciding to buy or have bought —
so that question is one grep instead of a folder scan.

### id: cooldown-tracking
title: Waiting periods get a real unlock date, not an eyeballed guess
files: AIOS/scripts/cooldowns.py, AIOS/skill-map.md
needs: nothing

A rename cooldown, a free trial ending, a returns window — anything with a
fixed wait now gets its unlock date computed for real and tracked in
`Calendar/Cooldowns.md`, with a script to check what's unlocked or coming up
in the next N days instead of asking an AI to do the date math from memory.

### id: screentime-tracking
title: Screen time and sleep, logged as you mention them
files: AIOS/scripts/screentime.py, Atlas/About Me/Screen time.md, AIOS/skill-map.md, Atlas/About Me/About Me.md
needs: nothing

State an hours number and it's appended to a running log with a rolling
average available on request. Not a nag, just the data — nothing is flagged
or judged, it's there if a pattern ever matters to you.

### id: accounts-audit
title: Get reminded about accounts you signed up for and never finished verifying
files: AIOS/scripts/accounts-audit.py, Atlas/Reference/My online accounts.md, Atlas/Reference/Reference.md, AIOS/skill-map.md
needs: nothing

Every account you sign up for gets logged, and anything still sitting
unverified after two weeks gets flagged so it doesn't just get forgotten
about — the classic way an old signup becomes a stray subscription or an
unclaimed account nobody remembers exists.

### id: machine-snapshot
title: See whether your disk is actually filling up, instead of one stale reading
files: AIOS/scripts/machine-snapshot.py, AIOS/skill-map.md
needs: nothing

Paste a `df`/`free`-style disk or RAM reading and it's logged with a
timestamp, so the trend over weeks is visible instead of a single number that
goes stale the day after it's written down.

### id: claude-code-backup
title: If you use Claude Code (the terminal tool), those sessions get backed up too
files: AIOS/scripts/backup-claude-code.py, AIOS/scripts/setup.py, AIOS/scripts/setup-check.py, AIOS/vault-map.md, AIOS/skill-map.md
needs: nothing

Until now, only conversations in the Claude desktop app got backed up into
the vault. If you also use Claude Code from a terminal, those sessions were
never saved anywhere durable. This adds the same hourly backup for Claude
Code's own session store — a separate, optional job that only turns itself on
if it finds evidence Claude Code has actually run on this machine.

### id: capture-heartbeat
title: A second, mechanical check that nothing got missed
files: AIOS/scripts/capture-heartbeat.py, AIOS/scripts/setup.py, AIOS/scripts/setup-check.py, AIOS/skills/auto-capture/SKILL.md
needs: nothing

The AI is supposed to save a fact the moment you say it, but a live
conversation can miss things. This adds a simple, no-reasoning background
check — no LLM involved, just clocks — that notices when real chat activity
happened but nothing got written to today's changes log for 45+ minutes, and
leaves a flag so it gets looked at. It can't say what was missed, only that
something probably was.

### id: weekly-digest
title: Weekly review pulls its own raw material now, instead of opening seven notes by hand
files: AIOS/scripts/weekly-digest.py, AIOS/skill-map.md
needs: nothing

Doing a weekly review used to mean an AI opening up to seven daily notes one
at a time to see what happened. This pulls the week's changes and open/closed
checkboxes into one digest first — the judgement of "what actually mattered"
is still yours to write, but the file-reading part is now one command.

### id: vault-first-clarifying-questions
title: Checks your own notes before asking you a question it could answer itself
files: AIOS/skills/vault-first/SKILL.md
needs: nothing

Before this, an AI could ask you "which device is this about?" or "what app
do you mean?" without first checking whether a project note already answered
that. Now it checks the vault's own index and the matching project note
first, and only asks if that comes up genuinely empty.

### id: vault-librarian-duplicate-check
title: Restored the check that stops the same subject getting two separate notes
files: AIOS/skills/vault-librarian/SKILL.md
needs: nothing

The vault has always had a script that checks "does a note for this already
exist" before creating a new one, but the instructions telling the AI to
actually run it before writing had drifted out of the skill. Put back, so a
subject reliably gets one note instead of accidentally getting two under
slightly different names.

### id: auto-capture-narrower-exception
title: Capture skips almost nothing now — and options you're still weighing get saved right away
files: AIOS/skills/auto-capture/SKILL.md
needs: nothing

Two tightenings to what gets written down automatically. First, the list of
things that *don't* get captured shrank to a single test: skip only when a
message has zero personal content in it at all (pure math, a unit
conversion) — anything with even a small personal detail mixed in still gets
saved. Second, options you're still weighing (not yet decided) now get
captured the moment you mention them, instead of waiting until you actually
pick one — the old behavior could lose a whole comparison if the
conversation moved on before a decision was made.

### id: me-md-more-defaults
title: A few more default working habits in the starter file
files: AIOS/me.md
needs: nothing

Four more defaults in the "how to work with me" template: never hand you a
command with a blank you have to fill in yourself; when ranking options, name
the close runner-up too, not just the winner; tell you plainly when a
connector or folder isn't shared yet instead of quietly working around it;
and say something when a conversation is getting close to its context limit.

### id: research-folder
title: A dedicated place for things you actually looked up
files: Atlas/Research/Research.md, Atlas/Atlas.md, AIOS/vault-map.md
needs: nothing

New `Atlas/Research/` folder for one note per question you've looked up —
answer, sources, what would change it. Checking here before researching the
same thing twice was previously not possible; there was nowhere for that
kind of note to live.

### id: setup-checks-catch-up
title: The self-check now actually checks for all seven skills, and the setup interview reminds itself to index new notes
files: AIOS/scripts/setup-check.py, AIOS/skills/setup-vault/SKILL.md
needs: nothing

Two small honesty fixes found by actually running a fresh setup end to end.
The self-check script was still only looking for six of the seven shipped
skills, so it could never have told you the seventh (`update-vault`) failed
to copy. And the setup interview could leave a new `Atlas/About Me/` note
created but not linked from that folder's index — findable by luck, not by
looking. Both now do what they were already supposed to.

### id: character-voice-file
title: A file for teaching your AI how you talk, not just what you want
files: AIOS/character.md, AIOS/vault-map.md
needs: nothing

A new optional file, `AIOS/character.md`, read right after `me.md`. `me.md`
covers *what* the AI should do; this one covers *how it sounds* while doing
it — the difference between an answer that's technically right and one that
reads like a person instead of a corporate report. It ships as a template
with a few blanks: what your style actually is, what tics annoy you, and
space for one real "before/after" example from your own conversations,
which turns out to matter more than any abstract rule. Delete it if you
don't want a separate voice file — nothing else depends on it.

### id: vault-conventions-split
title: Naming and formatting rules moved to their own file
files: AIOS/reference/vault-conventions.md, AIOS/vault-map.md
needs: nothing

The naming scheme, tag list, status values, and the anatomy of a daily note
used to live inside `vault-map.md`, which loads every single session. They
now live in `AIOS/reference/vault-conventions.md`, opened only when you're
actually writing or naming a note. Nothing about the rules changed — just
where they live, so the file that loads every time you type something stays
lighter.

### id: routines-reference-split
title: Routine instructions moved out of the main tooling file
files: AIOS/reference/routines.md, AIOS/skill-map.md
needs: nothing

The full step-by-step for every routine (`daily-brief`, `changelog`, `tidy`,
and the rest) used to live directly in `skill-map.md`. That file now keeps a
short one-line lookup table — trigger phrase, what it does — and the actual
steps moved to `AIOS/reference/routines.md`, opened only when a routine is
running. Same effect as the conventions split: less always-loaded text, same
capability.

### id: naming-duplicate-check
title: A check before creating a note, so you don't end up with two notes about the same thing
files: AIOS/reference/naming.md, AIOS/scripts/route-check.py
needs: nothing

Before creating a new note, your AI can now check whether one already
covers the subject — "Bike Purchase" and "Buying a bike" would otherwise
both get created, and then only one of them ever gets found again. The
check also finds collisions that already happened, and flags filenames that
break the vault's naming scheme. A small table in `naming.md` lets you mark
two similarly-named notes as genuinely different things, so the check
doesn't keep asking about ones you've already confirmed.

### id: diary-and-when
title: A real diary section, and a way to ask "when did I do X"
files: AIOS/scripts/diary.py, AIOS/scripts/notelock.py, AIOS/scripts/logchange.py, AIOS/scripts/capture.py, AIOS/templates/daily-note.md, AIOS/reference/vault-conventions.md
needs: nothing

The daily note's `## Log` section is now `## Diary` — a plain space for
what actually happened that day, written by you or by the AI the moment
you mention something, no timestamps or markers required. The real change
is underneath: every diary line ever written gets indexed, so asking "when
did I go to the lake?" is an instant, honest lookup instead of an AI
guessing its way through old notes. It will say plainly when there's no
record, rather than making one up. Also fixes a real bug: two scripts
writing the same daily note at once could previously corrupt it; they now
share a lock.

### id: dated-events
title: Trips, appointments and exam weeks get their own kind of note that links itself into your calendar
files: AIOS/scripts/event.py, AIOS/templates/event-note.md, AIOS/scripts/logchange.py
needs: nothing

A new note type for anything with a start and end date that isn't a project
— a trip, a hospital appointment, an exam week. Create one and it
automatically shows up on every day it covers, in that day's note, with its
status ("upcoming" / "happening" / "done") kept current on its own. Before
this, a note like that could sit in a folder for its entire duration without
anything on the actual days pointing at it.

### id: move-and-verify
title: Renaming or moving a file, and checking nothing broke, are both one command now
files: AIOS/scripts/move.py, AIOS/scripts/verify.py, AIOS/reference/moves.md, AIOS/scripts/paths.py
needs: nothing

Renaming or relocating a note used to mean manually finding and fixing
every place that mentioned its old path — easy to miss one. One command now
does the move and rewrites every mention across the whole vault, and keeps
a running history of what moved where. A second new command lets your AI
snapshot the vault before a big change and diff it after, so "did anything
break" gets a real answer — files added, removed, or suspiciously
shortened — instead of a reassurance.

### id: where-and-scale-generators
title: Two self-updating index files — what every note is about, and how big each folder is
files: AIOS/scripts/route-check.py, AIOS/scripts/vault-map.py
needs: nothing

Two files now keep themselves current automatically: one indexes every note
by the words that actually distinguish it, so finding something is one grep
instead of an AI opening files at random; the other keeps an honest,
per-folder note count instead of a hand-typed number that goes stale within
days.

### id: taste-commands-migration-generators
title: Three more files that keep themselves current
files: AIOS/scripts/taste.py, AIOS/scripts/commands.py, AIOS/scripts/migration-scan.py, AIOS/reference/migration.md, AIOS/reference/setup.md
needs: nothing

A taste profile that compiles everything you like/dislike into one place
instead of scattered across notes; a flat list of every command and trigger
phrase in the vault, for when you've forgotten the exact wording; and an
inventory step for the file you'd hand to a different AI if you ever
switch, so it can't quietly go out of date.

### id: stale-and-orphan-check
title: A check for facts that have probably gone stale, and notes nothing links to
files: AIOS/scripts/stale-check.py
needs: nothing

A report-only check that flags two things a broken-link checker can't see:
a note whose content has a shelf life and is past it (a "currently watching"
note nobody's touched in a month), and a note that exists and is correct but
that nothing else links to, so it's only findable by luck.

### id: project-status-and-chronicle-scripts
title: A few routines that used to be manual are now one command
files: AIOS/scripts/project-status.py, AIOS/scripts/chronicle.py, AIOS/scripts/capture.py
needs: nothing

"Where does this project actually stand" and "write up this old
conversation with decisions pulled to the top" both used to mean an AI
reading a full note or retyping a transcript by hand. Both are now a single
script call — faster, and the same every time.

### id: canon-correction-in-auto-capture
title: Corrections to a fact now get tracked so they reach every note that repeats it
files: AIOS/skills/auto-capture/SKILL.md
needs: nothing

If a fact gets corrected in one note but the vault has it written in three
others, the old fix left the other three wrong — no error, no broken link,
just quietly out of date. The capture skill now registers a corrected fact
in one place and checks the whole vault for the old wording, in the same
turn as the correction.

### id: daily-brief-events-and-receipt
title: Daily brief now shows today's events and logs its own receipt
files: AIOS/skills/daily-brief/SKILL.md
needs: nothing

The daily brief now pulls in anything from the new dated-events feature
that's happening today, and logs a one-line receipt of its own run — small,
but it closes the last gap where a vault write could happen with no record
of it.

### id: me-md-new-defaults
title: A few new default working habits
files: AIOS/me.md
needs: nothing

Three small defaults added to the "how to work with me" template: check
whether a repeated manual step should just be a script before doing it by
hand again; don't open a file just to append to it when a blind-write
command already exists; and after any change touching several files, show
what was actually touched instead of just saying it's fine.

### id: vault-updates-from-blueprint
title: Your vault can now pull in blueprint improvements by itself
files: AIOS/scripts/blueprint-update.py, AIOS/scripts/blueprint-manifest.py, AIOS/scripts/blueprint-release.py, AIOS/reference/blueprint-changes.md, AIOS/skills/update-vault/SKILL.md, UPDATE-MY-VAULT.md
needs: nothing

Until now, if the blueprint got better after you downloaded it, you'd never
find out. This adds a way to check.

Say **"update my vault from the blueprint"** and your AI fetches the latest
version, works out what's actually different from your copy, and reads the
changes out to you one at a time in plain English. You pick what you want.
Anything you say no to is remembered and never brought up again.

It cannot touch your writing. Your notes, your `Privat/` folder, and your own
answers in `AIOS/me.md` are off limits to it by design, not by good intentions
— the four files that are half yours (`CLAUDE.md`, `me.md`, `vault-map.md`,
`skill-map.md`) can only ever be merged by your AI, sentence by sentence, never
overwritten by a script. Everything it does change is backed up first, so
"undo the last blueprint update" is a real thing you can say.

Also works from the terminal on its own, if you'd rather:
`python3 AIOS/scripts/blueprint-update.py --interactive`
