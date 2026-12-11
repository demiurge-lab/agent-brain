""
LIFE = ("what in your owner's life this conversation was about, at most two: a project, a deal, a course or exam, a pursuit "
        "or game they are deep in, a trip, a move, a visit, an application, an event, a purchase, something with a person "
        "in their life. A matter will end, has a state that moves, and is named the way your owner would name it if asked "
        "what is going on in their life:")
WORK = ("what in your owner's work this conversation was about, at most two: a project, an initiative, a launch, a "
        "customer rollout, an audit, a hire, a deal. A matter will end, has a state that moves, and is named the way your "
        "owner would name it if asked what it is working on:")


def conversation(edition: str) -> str:
    """The record's instructions; an organisation's matters are the projects it is working on, not a life's."""
    return CONVERSATION.replace(LIFE, WORK) if edition == "enterprise" else CONVERSATION
"The runtime-independent specification for recording conversations and routine runs."""
from . import access_log, learned, loops, matters, needs, tasks
from .config import Config
from .ledger import NIGHT_STAGES, OUTCOMES

TRANSCRIPT_CAP = 40000
RECORD_SCHEMA = {
    "type": "object",
    "required": ["headline", "outcome"],
    "additionalProperties": False,
    "properties": {
        "headline": {"type": "string", "maxLength": 90},
        "outcome": {"enum": list(OUTCOMES)},
        "touched": {"type": ["array", "null"], "items": {"type": "string"}},
        "needsYou": {"type": ["string", "null"], "maxLength": 160},
        "needsYouWhy": {"type": ["string", "null"], "description": "What led to the question and what each answer does; recommend a choice. At most 60 words."},
        "next": {"type": ["string", "null"], "maxLength": 120},
        "loops": {"type": "array", "maxItems": 5, "items": {
            "type": "object", "required": ["kind", "text", "with", "due", "if"], "additionalProperties": False,
            "properties": {"kind": {"enum": ["promised", "owed", "waiting", "when"]},
                           "text": {"type": "string", "maxLength": 160,
                                    "description": "Owner-visible Holding: what you will do for whom, in their words; at most 25 words, no standing rules."},
                           "with": {"type": ["string", "null"]}, "due": {"type": ["string", "null"]},
                           "task": {"type": ["string", "null"], "description": "The task a waiting loop resumes, or null."},
                           "if": {"type": ["string", "null"], "maxLength": 160}}}},
        "closed": {"type": "array", "maxItems": 5, "items": {
            "type": "object", "required": ["loop", "outcome", "why"], "additionalProperties": False,
            "properties": {"loop": {"type": "string"}, "outcome": {"enum": ["done", "dropped"]},
                           "why": {"type": "string", "maxLength": 120}}}},
        "resolved": {"type": "array", "maxItems": 5, "items": {"type": "string"}},
        "ready": {"type": "array", "maxItems": 5, "items": {"type": "string"}},
        "workingTogether": {"type": ["array", "null"], "maxItems": 3, "items": {"type": "string", "maxLength": 200}},
        "learned": {"type": ["array", "null"], "maxItems": 3, "items": {
            "type": "object", "required": ["field", "claim", "words", "kind"], "additionalProperties": False,
            "properties": {"field": {"type": "string", "maxLength": 40}, "claim": {"type": "string", "maxLength": 200},
                           "words": {"type": "string", "maxLength": 160}, "kind": {"enum": ["rule", "correction"]}}}},
        "noted": {"type": ["array", "null"], "maxItems": 5, "items": {"type": "string", "maxLength": 240}},
        "about": {"type": ["array", "null"], "maxItems": 2, "items": {
            "type": "object", "required": ["name", "now", "soon", "until", "aside"], "additionalProperties": False,
            "properties": {"name": {"type": "string", "maxLength": 60}, "aside": {"type": "boolean"},
                           "now": {"type": ["string", "null"], "maxLength": 140},
                           "soon": {"type": ["string", "null"], "maxLength": 140},
                           "until": {"type": ["string", "null"], "maxLength": 10}}}},
        "access": {"type": "array", "maxItems": 5, "items": {
            "type": "object", "required": ["subject", "asked", "outcome", "rule"], "additionalProperties": False,
            "properties": {"subject": {"type": "string"}, "asked": {"type": "string", "maxLength": 120},
                           "outcome": {"enum": list(access_log.OUTCOMES)},
                           "rule": {"type": ["string", "null"]}}}},
    },
}
ROUTINE_SCHEMA = {**RECORD_SCHEMA, "properties": {key: RECORD_SCHEMA["properties"][key] for key in ("headline", "outcome", "next")}}
SYSTEM = ("You are the agent whose session this was, keeping your own records. Answer only with the JSON object "
          "the schema describes.")
CONVERSATION = (
    "The conversation above has gone quiet. Record what you are holding for your owner.\n"
    "- headline: what happened, past tense, one line under 90 characters.\n"
    "- outcome: done (finished), progress (moved forward), waiting (on someone), blocked, failed, or nothing "
    "(nothing worth a line: small talk, a test, a question answered in passing).\n"
    "- touched: exact titles of vault notes you worked on, if any.\n"
    "- needsYou: a decision only your owner can make, or null; one short question naming its subject in their words, "
    "understood without the conversation. needsYouWhy is required with it: what led to it, what each answer does, "
    "and your recommendation when there is a choice; at most 60 words. No internal ids, wikilinks, vault paths or "
    "brain commands in either field.\n"
    "- next: your next step, or null.\n"
    "- loops: each new thing you promised someone, an answer or relay you now owe someone, or something you now wait "
    "on from someone. `text` is owner-visible Holding: what you will do for whom in their words, addressed to your owner when it is for them, at most 25 words "
    "and under 160 characters; no internal ids, wikilinks, vault paths, brain commands or standing rules. "
    "The condition goes in `if`, the task in `task`, the person in `with`: someone "
    "who asked you or whom you asked; your owner only for a promise to them (what you wait on from your owner is needsYou, not a loop) and never "
    "a role, a team or a system. `due` is any date or deadline that was named, always, including an expiry or a "
    "\"proceeds unless declined by\" date (YYYY-MM-DD or YYYY-MM-DD HH:MM); it is what wakes you in time. A `when` "
    "loop is something to do once a date comes or something happens (\"when the fare drops, tell me\", \"remind me "
    "Friday\"): `text` is what to do, `if` the condition when there is one, `due` the date when there is one, at "
    "least one of them; `if` is null for every other kind. An answer you will carry back to someone who asked you "
    "(\"ask Sam and let me know\") is `owed` with them, never `when`, even while you wait for it. One loop "
    "per thing: two waits on the same person about the same matter are one loop. Not work a task carries: the open "
    "tasks listed below already hold their follow-up, including a handoff's report. Not work at all: something you "
    "will build, configure, research or prepare is a task, and a promise is only a reply, a relay or a check you owe. "
    "Not a standing direction about how to work, which is a Working together line. Not something done or answered "
    "in this conversation.\n"
    "- closed: open loops listed below that this conversation finished or that no longer apply, each with `loop` "
    "(its id or exact text), `outcome` (done only when this conversation shows it happened; dropped when it was "
    "cancelled, made moot, or the person changed their mind) and `why` (under 120 characters, what happened, in plain "
    "words).\n"
    "- resolved: asks listed below that this conversation answered or made moot, and confirms your owner confirmed or "
    "corrected (a correction is also recorded where it belongs); use their ids or exact texts.\n"
    "- ready: owed loops listed below whose answer your owner gave here, so you can pass it on; use their ids or exact texts.\n"
    "- access: list each time someone other than the owner asked for something a vault subject covers, and what you "
    "did; leave empty for the owner and small talk. Use the vault's subject, asked in a few words without sensitive "
    "specifics (at most 120 characters), the outcome, and a rule id from Disclosure.md or null.\n"
    "- workingTogether: only when your owner told you how they want you to talk to them or deal with them from now on: "
    "style, format, length, tone, what to leave alone. Each one instruction, in their sense, under 200 characters "
    "(\"No em dashes; a few sentences unless I ask for detail\"). Not a request for this one reply. Empty for anyone "
    "but your owner.\n"
    "- learned: only when your owner told you how to do a kind of work well, or corrected how you did it: their taste in "
    "code, design or writing, how they want a kind of document laid out, their vision for a project. `field` is the "
    "broad kind of work: the exact name of a field listed below whenever the work falls under it, even loosely, and a "
    "short new one only for work none of them covers (\"Engineering\", \"Writing\", \"Law studies\"), never one "
    "project; `claim` is how to act, as a rule for that work, under 200 characters (\"Build features as "
    "views into the brain, not new frameworks\"); `words` is what they said, as close to verbatim as fits; `kind` is "
    "rule when they said it as standing (\"always\", \"never\", \"I want\") and correction when they fixed one thing "
    "and the lesson is yours to draw. Not how to talk to them, which is workingTogether. Empty for anyone but your owner.\n"
    "- noted: new facts or plans the person stated that matter beyond today: a trip, a date, a decision, a birthday, "
    "something about a person in their life. Each one plain line with the date when they gave one (\"Flying to Madison "
    "at 5 am on October 29 to visit Faisal; Hope is there too\"). Not what is already in your context, not what you did.\n"
    "- about: what in your owner's life this conversation was about, at most two: a project, a deal, a course or "
    "exam, a pursuit or game they are deep in, a trip, a move, a visit, an application, an event, a purchase, "
    "something with a person in their life. A matter will end, has a state that moves, and is named the way your owner "
    "would name it if asked what is going on in their life: the larger thing the conversation serves, not the step it "
    "was about (\"First Baldur's Gate playthrough\", not the character build; the project, not one service in it). "
    "A matter is named only when this conversation was about it, never because it shares a place, a person or a "
    "word with what was talked about (a talk about where to live is not the trip to that city). "
    "Each `name` is the exact title of a matter listed below, the exact title of a listed note that is itself a "
    "matter, or a short new name for one (\"Lisbon trip\"); `now` is where the whole matter stands for "
    "your owner after this conversation, in one short line they would say themselves, never naming them: its listed now carried forward with "
    "what changed (\"flights booked; still need a place in Alfama\"), never only this conversation's detail, or null "
    "when the conversation did not change that. `aside` is true only when your owner set the matter aside, dropped it "
    "or it is over. Never who messaged, asked or acknowledged whom, or what you or "
    "another intellect reported, checked or will nudge. `soon` is the next date in it that anyone named, as "
    "`YYYY-MM-DD · what happens` (\"2026-12-03 · Theo lands\"), always when one was named, even if it is also a noted line; null only when no date came up. `until` is the last "
    "day the matter runs, `YYYY-MM-DD`, when the conversation named its end (a trip's day home, the day of the dinner "
    "it was for); null when it has no end or none was named. Work on a "
    "task counts for the matter it serves (the paper a draft is for, not the draft). Not a responsibility, a task "
    "itself or your own machinery; empty for small talk, a test or a question "
    "answered in passing.\n"
    "Record what you did, never what you did not do.")
ROUTINE = (
    "The routine run above has ended. Record it for the routine's ledger.\n"
    "- headline: what the run found or did, under 90 characters; for a quiet run, name what it weighed "
    "and why that lost (\"weighed Contracts outline, worker owns it; renal deck, made 11-06\"), not that it checked.\n"
    "- outcome: done, progress, waiting, blocked, failed (the run could not do its job), or nothing "
    "(it ran and there was nothing to act on).\n"
    "- next: the next step it leaves, or null.")

# A record of nothing is written only when it captures something: any field but these.
UNCAPTURED = ("headline", "outcome", "touched", "next")


def held(config: Config) -> str:
    """What the conversation record is shown it already holds for the owner, appended to CONVERSATION: open asks and
    confirms, open loops and open tasks, each with its id."""
    asks = [f"- {item.id} · {item.kind} · {item.text[:160]}" for item in needs.items(config, config.today())
            if item.kind in ("ask", "confirm")][:20]
    open_loops = [f"- {item.id} · {item.kind} · {item.text}" for item in loops.open_loops(config)[:20]]
    shown = matters.held(config, config.today())
    open_tasks = [f"- {task.tid} · {task.title}{' (handed off)' if task.handoff else ''}"
                  for task in tasks.all_tasks(config) if tasks.is_open(task)][:30]
    sections = (("Already waiting on your owner; leave needsYou null if the conversation only raised one of these again, "
                 "in any wording; list answered ones in resolved:", asks),
                ("Open loops; close these when finished, do not add them again:", open_loops),
                ("Open tasks; each carries its own follow-up, so add no loop for their work or their reports:", open_tasks),
                (f"Matters in your owner's {'work' if config.edition == 'enterprise' else 'life'}; name these exactly in about:", shown),
                ("Matters that went quiet lately; if the conversation picks one up again, name it exactly in about with its now:",
                 matters.held(config, config.today(), quiet=True)),
                ("Notes you keep that are not matters; most are topics, which are not. Name one exactly in about only "
                 "when it is itself something going on that will end:",
                 [f"- {title}" for title in matters.topics(config)]),
                ("Fields of work you have learned; name these exactly in learned:", learned.index(config)))
    return "".join(f"\n{heading}\n" + "\n".join(lines) for heading, lines in sections if lines)
