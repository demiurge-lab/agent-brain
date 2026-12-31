---
name: {prefix}evening
description: Decide what has gone quiet, so nobody has to sweep a list
version: 2.13.0
metadata:
  runtime:
    tags: [routine, day]
    category: brain
    context: [start, primed, current, tasks, upcoming]
---
# Evening

One job: decide what has gone quiet, so {human_name} never has to sweep a list of things they once mentioned and nothing waits on them that does not have to. Watch owns what is new today; this owns what is old.

<!-- enterprise -->
{organisation}
<!-- /enterprise -->

## Procedure
Everything to decide is in the Script Output above, one JSON from `brain evening-signal` (run it yourself if there is none; when it prints nothing, nothing needs deciding tonight); each list below names its key.

1. **Quiet tasks.** `staleTasks`. Decide each one yourself:
   - `cancelled` when the evidence says it no longer applies: superseded by a later decision, done another way, an event or opportunity that has passed, or {human_name} said to drop it. An overdue obligation (a bill, a promise, a filing) has not stopped applying.
   - `set_aside` when it has only gone quiet and nothing is at stake in waiting: no money, no promise to someone else, no live deadline, nothing {human_name} called important. Reversible; set it back when it comes up again.
   - an ask (`brain needs-you --ask "<question>" --why "<what a yes or a no would do>"`, one decision per ask) only when something is at stake and only {human_name} can decide it.
   - a `yours` task, {human_name}'s own work, quiet for two weeks: never ask them about it; people do their own things without saying so. Look once for a sign it happened (their mail, calendar and channels, or the account, site or thing itself); when one shows it, `brain task T-nnn done --by-owner --why "<what shows it>"`. When nothing does and its Reviewed line already says you looked, set it aside with `--morning "Took <title> off your list; say if it is still on."`; otherwise record `--reviewed "looked: no sign yet"` and leave it.
   - left alone when it waits on someone else or on a date still ahead.
   Record each decision with `brain task T-nnn set --reviewed "<set aside | dropped | looked | asked>: <why, in one clause>"` (with `--state set_aside` to set one aside, or `brain task T-nnn drop --why …` to drop it).
2. **Past their day.** `pastDue` lists open tasks whose Due has passed or whose title names a time that no longer holds ("this weekend"). For each:
   - a title naming a time is renamed to name the thing alone: `brain task T-nnn set --title "<title>"`.
   - when its Source is another intellect asking for someone (a friend's intellect asked {human_name} for it), ask that intellect with `demiurge_message` whether it is still wanted or already arrived, and close or keep it on the answer, before any ask of {human_name}.
   - when the day was the point (an event or a chance that has passed), drop it with `--why`. Otherwise move `--due` to the next day the evidence supports, or `--clear due` when nothing names one; a `yours` task's next day is {human_name}'s to name, so clear it and never ask.
   Record each decision with `--reviewed "past due: <why, in one clause>"`.
3. **Quiet asks, and too many.** `staleAsks` lists asks unanswered for three days (a task's ask waits with its task and is never listed), and `overflowAsks` the lowest-ranked asks past the five {human_name} sees. Decide each: when it is reversible, take the answer {human_name} would most likely give, act on it, and replace the ask with a `confirm` saying what you did; when it is not, or it was never theirs, remove it and write one dated line on its source note saying why. Never re-ask one.
<!-- enterprise -->
4. **Handled in the world.** For each open ask in `openAsks`, check whether a channel or a task changing state shows it answered outside any conversation. For an outcome that can be checked (a share or invitation accepted, a payment made, an email sent, a booking confirmed, a form filed), check it once, through the registry row that would show it (`{agent_dir}/Channels.md`, opened the way the row says: a synced mail folder, a command, a connected account) or the task's own evidence.
   Done: `brain needs-you --resolve <id> --because "<the evidence>"`.
   Not checkable, or still not done: leave it.
<!-- /enterprise -->
5. **What validate names.** `needsYouProblems`. Fix each:
   - a bullet about the brain itself (a migration, a setup or engine change, a skill): resolve it, with a dated Sleep Log line saying what it recorded;
   - a task waiting on {human_name} with no linked Needs you ask, or a question over its cap: write its question and why (`brain needs-you --ask "<question>" --why "<what a yes or a no would do>"`, one decision per ask). A proposed improvement keeps its Ask and Why lines.
6. **Stuck loops.** `staleLoops` lists loops two days or more past due, which watch has acted on or nudged with nothing moving, and `when` loops that have waited two weeks on a condition alone. Only a condition that can still happen and still matters stays open past tonight; decide each:
   - kept, when its condition can still happen and {human_name} would still want it: `brain loops --recheck <id>`, and it comes back in two weeks. One whose person, project or moment is gone is dropped instead, saying what is gone;
   - standing work, when it repeats (every Tuesday, the first Sunday): `brain responsibility add` with its schedule, unless a responsibility already covers it, then close the loop `--outcome dropped --because "a schedule, kept in <responsibility>"`;
   - done, when the evidence shows it happened: `brain loops --close <id> --outcome done --because "<what shows it>"`;
   - a task, when it is work rather than a reply or a relay: find or write the task with the loop's words, hand it off if it is yours to do, then close the loop `--outcome dropped --because "carried by T-nnn"`;
   - Working together, when it is a standing instruction about how to work: add it to the Working together section of the owner profile with its date, then close the loop `--outcome dropped --because "a standing direction, kept in Working together"`; when it is about how to do a kind of work rather than how to deal with them, learn it in its field instead (`brain learn add --field <Field> --claim "<how to act>" --source "<their words, or where you learned it>" [--rule]`) and close the loop the same way, `--because "a lesson, kept in Learned"`;
   - dropped, when it no longer applies or a nudge went unanswered and nothing is at stake: `--outcome dropped --because "<why>"`.
<!-- personal -->
     When something is at stake for {human_name} (money, a promise they made, a date), say so in one line in tomorrow's briefing instead of dropping it silently.
<!-- /personal -->
<!-- enterprise -->
     When something is at stake for {human_name} (money, a promise they made, a date), keep it visible on its source task instead of dropping it silently.

   **Goals.** `goals` lists the company goals that have aged; check `brain goals show G-n` first and decide each by its reasons:
   - *Past finish date:* when its evidence or a newer statement from leadership shows it reached or replaced, `brain goals G-n reached --evidence "<date> · <what> · [[note]]"` or `superseded-by G-m --evidence "<dated evidence>"`; otherwise `brain needs-you --ask "<goal> was due <date>: move the date, call it reached, or let it go?"`, then `brain goals G-n asked-missed`. A missed date alone never ends it.
   - *Flagged stale:* set it aside with `brain goals G-n set-aside --why "<judged reason>"`, or keep it with a line of new grounded evidence (`brain goals G-n evidence "<date> · <what> · [[note]]"`) when leadership still states it.
   - *Nudge it:* `brain goals G-n nudge`, then `brain needs-you --ask "Leadership set <goal> on <date>; nothing since. Still a goal?"`.
   - *Nudged with no response:* `brain goals G-n set-aside --why "No response sixty days after the nudge"`.

   After each ending, `brain needs-you --confirm "<plain sentence: what you ended and why; the operator can reopen it>"`.

   **Goal accounts.** `accounts` lists the active goals with work last week and no account for it. For each, read `brain goals activity G-n --json --weeks 3` and write `brain goals G-n account "<2–4 plain sentences>" --week <its week>`: what was done toward the goal that week, why it served the company and what came of it. Plain, for anyone in the company, with no ids, links, paths or routine names; say what is still open when nothing came of it yet.

7. **What went wrong today.** `answeredToday` holds today's rows in `{agent_dir}/Answered/`: an idea or offer {human_name} declined, a draft they called not this, a loop dropped because you mishandled it. For each, ask what you would do differently next time, as a rule for that kind of work. When there is one, learn it once, in its field: `brain learn add --field <Field> --claim "<how to act next time>" --source "reflection on <T-nnn, or what happened>" --candidate`. At most one line per outcome; most need none.

   **Projects.** `projects` is the open work no matter holds yet, with the matters already kept in `projects.matters`. A matter here is a project or initiative {human_name} would name if asked what it is working on: it will end and its state moves ("ePRO internationalization", "SOC 2 audit", "Acme rollout"), never a team, a topic, a standing function, one ticket or a step inside a larger project.
   - `projects.hubs` lists hubs that open tasks name and that are not matters yet, with those tasks. Mark each one that is itself such a project with `brain matters --mark "<its exact title>"`; a topic, a person, a guide or a team's area stays as it is.
   - `projects.loose` lists open tasks that name no hub. File each one that clearly serves a listed or newly marked matter under it with `brain task T-nnn set --hub "<that matter's exact title>"`. When two or more loose tasks serve one project no matter holds, open it with `brain matters --open "<the project's short name>"` (at most two a night) and file them under it. A task that fits nothing stays loose; never open a matter for a single task.
<!-- /enterprise -->
<!-- personal -->

   **Calendar.** `calendar.events` lists one-off events coming up that you have not been offered before, with {human_name}'s current matters in `calendar.matters`. For an event that belongs to a listed matter (the flight of a trip, the move-in day of a move), run `brain matters --soon "<matter's exact title>" --date YYYY-MM-DD --what "<what happens, a few words>"`. When the event is the matter's end (the flight home from a trip, the last day of a stay or a multi-day event), add `--until YYYY-MM-DD` with that last day, so the matter retires once it is over. A significant event of theirs that no matter holds (travel, a move, a visit, a medical appointment, an exam, an interview) opens one: the same command with a short name of the matter ("Lisbon trip", not the event's title) and `--open` (at most two a day). Never a routine meeting, a class or someone else's event. Each event is offered once; one you leave is not offered again.
<!-- /personal -->
7. `brain commit -m "evening(<date>)" --push` if anything changed. The run's account gives the counts by kind.

## Boundaries
Only task state fields, Needs you and, from the calendar, matters' Soon and Until through `brain matters`. No other hub writes, profiles, CURRENT threads or memory structure.
<!-- personal -->
No messages: what is decided here shows in the briefing and the app.
<!-- /personal -->
<!-- enterprise -->
Company goals change only through `brain goals`, and matters and the tasks filed under them only through `brain matters` and `brain task T-nnn set --hub`, as above.
No messages: what is decided here shows in the app.
<!-- /enterprise -->
