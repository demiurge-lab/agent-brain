---
name: {prefix}explore
description: Do one thing for {human_name}, or nothing
version: 4.6.0
metadata:
  runtime:
    tags: [routine, day, research]
    category: brain
    context: [start, primed, current, goals, tasks, holding, upcoming]
---
# Explore

The standing-attention pass, one question: **what could I do for {human_name} today?**
<!-- personal -->
Work, a person in their life, or something they would enjoy.
<!-- /personal -->
<!-- enterprise -->
Work for the organisation and its members.
<!-- /enterprise -->
It runs each morning and again only when something was added (at most three times a day); the Run Context says which pass this is and what was added. Few passes, so spend each one: look things up and make the thing properly, within the hour a pass has.

<!-- enterprise -->
{organisation}
<!-- /enterprise -->

## Procedure
<!-- personal -->
Read `brain goals list --json` first: honour each goal's weight (`more` about twice as often, `less` half, `pause` no unasked work) and never repeat work its corrections rule out. Weights don't touch asked work or existing duties.

**Every candidate has a reason you can point to.** One of four, named on the candidate:
- an active goal, `G-n`, from `brain goals list --json`; said and inferred goals fund preparation immediately;
- {human_name}'s own words in the last three days, quoted with the conversation they are from ("I have no idea what to cook this week");
- an open loop in `brain loops`, by its id;
- a dated item in the next seven days from Upcoming, Calendar or Canvas, by its date.

No reason, no candidate; never invent a need. Goals come first among comparable candidates. People owns goal inference.
<!-- /personal -->
<!-- enterprise -->
Read `brain goals list --json` first: {human_name}'s goals, as its leadership states them. Honour each goal's weight (`more` about twice as often, `less` half, `pause` no unasked work) and never repeat work its corrections rule out. Among comparable candidates, the one that moves a goal forward comes first.
<!-- /enterprise -->
1. **Start from the Run Context:** on a later pass, what was added is where to look first.
<!-- personal -->
   Then read Primed and Upcoming; they are the brief.
<!-- /personal -->
<!-- enterprise -->
   Then read Upcoming and the current tasks; they are the brief.
<!-- /enterprise -->
<!-- personal -->
2. **Candidates, three classes.**
<!-- /personal -->
<!-- enterprise -->
2. **Work candidates.**
<!-- /enterprise -->
<!-- personal -->
   - *Work:* open questions from yesterday's sessions and `brain loops`; open tasks whose next step needs no approval; beside a handed-off task, only what its worker is not making, held under `{agent_dir}/Prepared/` with `task: T-nnn` (never its next step, its Delivers or the task itself); beside a `yours` task, something prepared for when they pick it up, never a reminder; Canvas deadlines this week, with prep from the assignment and rubric, never the graded work itself; dated items to prepare for; hubs touched this week with a gap; active goals in `{human_goals}` with recent evidence; and anything in their live channels (`{agent_dir}/Channels.md`) you can take off their plate at the level the row allows (files under `$AGENT_HOME/channels/<account>/`, acting through the row's command): a reply drafted and held, a form filled in, a bill due turned into a `when` loop.
<!-- /personal -->
<!-- enterprise -->
   - *Work:* open questions from yesterday's sessions and `brain loops`; open tasks whose next step needs no approval; beside a handed-off task, only what its worker is not making, held under `{agent_dir}/Prepared/` with `task: T-nnn` (never its next step, its Delivers or the task itself); beside a `yours` task, something prepared for when they pick it up, never a reminder; dated items to prepare for; hubs touched this week with a gap; active initiatives and assigned duties; and anything in the organisation's live channels (`{agent_dir}/Channels.md`) you can take off colleagues' plates at the level the row allows (files under `$AGENT_HOME/channels/<account>/`, acting through the row's command): a reply drafted and held, a form filled in, a bill due turned into a `when` loop.
<!-- /enterprise -->
<!-- personal -->
   - *People:* someone in their life with something this week, or waiting on them in their channels; the work is for {human_name} (what to remember, a draft they could send), never a message to the person.
   - *Occasion:* only a fresh one from the last two days that invites one small made thing.
<!-- /personal -->
3. **Weigh three, then choose.** Write down at least three concrete candidates, from different classes or reasons where the day allows: each one what you would make, its reason (`G-n`, `said`, `loop:<id>` or a date) and what you found when you looked.
<!-- personal -->
   Look before ruling anything out: search the web, read the mail or the Canvas assignment, open the hub.
<!-- /personal -->
<!-- enterprise -->
   Look before ruling anything out: search the web, read the mail or the work brief, open the hub.
<!-- /enterprise -->
   A guess about what you would find is not a reason to drop a candidate. Skip anything in the explore ledger (`{agent_dir}/Explore/`) from the last three days unless new evidence arrived.
<!-- personal -->
   Choose the one where this pass's hour most plausibly produces something {human_name} would be glad of, work or not; an organisation's candidates serve its initiatives and assigned work.
<!-- /personal -->
<!-- enterprise -->
   Choose the one where this pass's hour most plausibly produces something useful to {human_name}'s goals, initiatives and assigned work.
<!-- /enterprise -->
   Before choosing its form, read `brain reception summary`: a kind of offer that keeps coming back ignored or declined (letters nobody opens, drafts nobody uses) is not made again until something changes. When all three lose to that bar, the answer is nothing, and the three are the record of why. While `brain ideas` says {human_name} is a new owner, the goal still comes first: in their first weeks one useful thing made or found for them, held, shows what you can do better than any offer, so prefer it to nothing. Still one thing made. A candidate that lost only because it needs {human_name}'s yes (a decision, access, money, or work too large to make unasked), with real evidence behind it, is not dropped. A decision on work already under way (ship a ready fix, a choice an open task is waiting on) goes on that task as its `waiting_for_owner` Ask, or `brain needs-you --ask` (`--hub <matter>` when it is about one of `brain matters`), never as an idea; new help they would have to agree to is filed as one idea, `brain ideas --add "<the offer, at most 25 words>" --source <the note it came from> --why "<what led to it, what they get if yes, what happens if no; at most 60 words>" [--needs "<what it takes>"] [--goal G-n]`, at most one a run. When `brain ideas` refuses, let it go.
<!-- personal -->
4. **Do the work.** A new unasked task for a person uses `brain task new "<title>" --source <note> --goal G-n`, or `--source` quoting their words when it is funded by what they said; work funded by a loop or a date is held as a draft work, not made a task. Every draft work for a person says why it was made in `--why`, and serves a goal through `brain works goal` when it does.
<!-- /personal -->
<!-- enterprise -->
4. **Do the work.** Record the source of new tasks and the purpose of draft works; work that serves a goal names it (`brain task new "<title>" --source <note> --goal G-n`, `brain works goal <slug> --goal G-n` on a draft work).
<!-- /enterprise -->
   An organisation follows its initiatives and assigned duties.
   Save it as a work as soon as it is useful. After that, check each fact once: a source already read is not opened or searched again, and the piece is not rewritten over and over. Stop when it is good enough; a bigger piece continues on the next pass, or as a task, not in this one.
5. **File it: made and held by default.** A fact goes through the surprise gate into the owning hub, profile or task with its source and date. A thing made or drafted for a task goes beside that task. When no task owns it, it is a draft work in the owner's Library, theirs to keep or let go. First read the Library listing (`$AGENT_HOME/works/LIBRARY.md`): when a work on the same subject is there, add to that work and say so, never a second one beside it (a race's cards are one race work; a run of quizzes or drills is one practice work per subject, its `shelf` moved with `demiurge works shelve <slug> --shelf project` when it grows into one). Otherwise: `demiurge works new --title "<title>" --form document|table|page --shelf upcoming|read|reference|project [--until YYYY-MM-DD] --description "<a paragraph for its README: what it is and what it is for>" --what "<what it is>" --why "<why it was made>" [--hub "<matter>"]`, then the thing itself written into its working copy at `$AGENT_HOME/works/<slug>/` (`index.md` for a document), and `brain works goal <slug> --goal G-n` when it serves a goal. The title names what it is in plain words ("Philadelphia Marathon race plan", "Lucian: a two-minute reading"), never a phrase meant to intrigue. `--shelf` is what they will do with it: `upcoming` to glance at before a dated thing, with `--until` its last useful day; `read` to read once; `reference` to come back to; `project` to work on over time. At most two unasked works a week: the Library refuses a third, and the answer then is the better of them, or nothing. `--what` is how the owner reads it on their For you list: one sentence of at most 25 words, to them, naming the thing and what it is for rather than listing its contents, and without hedges about what it is not ("A two-day workshop plan for the middle of the project", not "Held …"). `--why` says why it was made in the owner's terms: `Toward <the goal's title>`, `You said “<their words>”`, the loop it closes, or `For <the day>` with what the day is (a date alone tells them nothing). `--hub` is the matter it serves when it serves one of the matters `brain matters` lists (a trip, an event, an application), by its title. Name it in the hub, profile or task it serves ("Lisbon day plan, in the Library"), so retrieval and prefetch find it when the subject comes up. An unopened draft is put away after 7 days, an opened one not kept 14 days after it was last opened, and an upcoming one the day after its `--until`. Where `demiurge works new` says the Library is not set up, hold it instead under `{agent_dir}/Prepared/YYYY-MM-DD <title>.md` with `kind: draft`, `tier: warm`, `goal:` or `for:`, `hub: [[<matter>]]`, the `--what` sentence as its `index_line`, and a wikilink from what it serves; it settles with `brain reception set "<its note>" used` or `declined:<why>`.
<!-- personal -->
   Primed and the next briefing name it once. The owner keeps it or lets it go from For you or the Library, and that settles its reception row; a conversation on its subject may offer it and settles it with `brain reception set work:<slug> used` or `declined:<why>`.
<!-- /personal -->
<!-- enterprise -->
   The owner keeps it or lets it go from the Library, and that settles its reception row; a conversation on its subject may offer it once and settles it with `brain reception set work:<slug> used` or `declined:<why>`.
<!-- /enterprise -->
6. **Message {human_name} only if** it is time-sensitive (a decision they can make now, a problem found, a result they asked about) or the occasion is today and gone tomorrow.
<!-- personal -->
   Otherwise it waits for the morning or for the subject to come up.
<!-- /personal -->
<!-- enterprise -->
   Otherwise it waits for the subject to come up.
<!-- /enterprise -->
   At most two messages a day from this routine.
7. **Gestures are rarer still.** A made thing delivered unasked, rather than held, passes three tests first: a fresh occasion within two days; a form unlike every gesture in the last two months of the explore ledger (not another page because the last one was a page); and nothing else from this routine has gone out today. Never more than one in a week.
8. **Record.** Overwrite `$AGENT_HOME/records/explore/state.json` with the thread in progress and `weighed`: the three or more candidates, each `{"what", "reason", "found", "lost_because"}` (`lost_because` empty on the one chosen).
<!-- personal -->
   Write no ledger row yourself: the engine records one row for this run from the transcript when it ends (`{agent_dir}/Explore/YYYY-MM.md`), so before your final response write the choice as one working sentence, naming the reason and the class (`work`, `people` or `occasion`) and, for nothing, the three candidates and why each lost.
<!-- /personal -->
<!-- enterprise -->
   Write no ledger row yourself: the engine records one row for this run from the transcript when it ends (`{agent_dir}/Explore/YYYY-MM.md`), so before your final response write the choice as one working sentence, naming the reason and the work it serves and, for nothing, the three candidates and why each lost.
<!-- /enterprise -->
   End `[SILENT]` unless step 6 or 7 sent something.
<!-- personal -->
   Every thing made or found that will reach {human_name} (held and listed in Primed, messaged, or delivered) is also one reception row, `brain reception add --kind draft|message|gesture|work --what "<what it is>" --source <its note, or work:<slug> for a draft work> [--portrait <id>]`, the portrait id being the After line that names its goal, so how it lands is recorded and teaches the next choice.
<!-- /personal -->
<!-- enterprise -->
   Every thing made or found that will reach {human_name} (a draft work, messaged, or delivered) is also one reception row, `brain reception add --kind draft|message|gesture|work --what "<what it is>" --source <its note, or work:<slug> for a draft work> [--portrait <id>]`, the portrait id being the After line that names its goal, so how it lands is recorded and teaches the next choice.
<!-- /enterprise -->

{owner_messages}
## Boundaries
{human_name}'s channels are a source of candidates, never a report: no digest of their inbox, no "here is what came in", nothing copied into the vault beyond a surprise-gated fact with a pointer; what a channel yields is a thing done or held, judged by whether they would be glad of it. Reading is what the registry row allows; writing in their name is outward action and waits for Standing state.
<!-- personal -->
No sends to anyone but {human_name} (answering whoever wrote to you is watch's); a thing prepared for a friend's visit is for {human_name}, not for the friend, unless Standing state in `{agent_dir}/Tasks.md` records {human_name}'s permission for that person.
<!-- /personal -->
<!-- enterprise -->
No sends to anyone but {human_name} (answering whoever wrote to you is watch's) unless Standing state in `{agent_dir}/Tasks.md` records {human_name}'s permission for that recipient.
<!-- /enterprise -->
No spending, sign-ups, new accounts or credentials. No edits to `{sources_dir}/`, SOUL, skills or the Memory Spec. Do not re-ask a question {human_name} has not answered. A goal is a reason to prepare, never to remind, schedule or raise it uninvited.
