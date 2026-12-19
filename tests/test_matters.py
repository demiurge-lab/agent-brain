"""A matter's kept state, and what the app is given for it."""
import json
import re
from datetime import date, datetime, timedelta

import pytest

from brain import cli, fm, journal, loops, matters, needs, record, state, tasks
from brain.config import Config
from brain.tasks import Task
from brain.vault import Vault

TODAY = date(2026, 11, 11)
NOW = ("## Now\n- **Now:** flights booked; still need a place · 2026-11-10\n"
       "- **Soon:** 2026-11-20 · fly to Lisbon\n- **Last:** 2026-11-09 · talked dates with Rohan\n")


def test_state_reads_the_three_lines():
    assert matters.state("# Lisbon\n" + NOW + "## Findings\n- **Now:** not this one · 2026-11-11\n", TODAY) == {
        "now": {"text": "flights booked; still need a place", "date": "2026-11-10"},
        "soon": {"text": "fly to Lisbon", "date": "2026-11-20"},
        "last": {"text": "talked dates with Rohan", "date": "2026-11-09"}}
    assert matters.state("# Lisbon\n", TODAY) == {"now": None, "soon": None, "last": None}
    assert matters.state("## Now\n- **Now:** no date\n- **Soon:** 2026-13-40 · bad\n", TODAY)["now"] is None


def test_a_stale_now_is_given_as_last():
    body = "## Now\n- **Now:** looking at flights · 2026-10-20\n- **Last:** 2026-10-15 · first talked\n"
    assert matters.state(body, TODAY) == {"now": None, "soon": None,
                                          "last": {"text": "looking at flights", "date": "2026-10-20"}}
    later = "## Now\n- **Now:** looking at flights · 2026-10-20\n- **Last:** 2026-10-25 · booked\n"
    assert matters.state(later, TODAY)["last"] == {"text": "booked", "date": "2026-10-25"}


@pytest.mark.parametrize("body, open_work, expected", [
    (NOW, False, "current"),
    ("## Now\n- **Soon:** 2026-11-30 · exam\n", False, "soon"),
    ("## Now\n- **Soon:** 2026-12-20 · exam\n", False, "fading"),
    ("## Now\n- **Soon:** 2026-11-05 · flew\n", False, "current"),
    ("## Now\n- **Last:** 2026-10-01 · long ago\n", False, "fading"),
    ("## Now\n- **Last:** 2026-10-01 · long ago\n", True, "current"),
    ("", False, "fading"),
])
def test_phase(body, open_work, expected):
    assert matters.phase(matters.state(body, TODAY), TODAY, open_work) == expected


@pytest.mark.parametrize("field", ["Now", "Last", "Soon"])
@pytest.mark.parametrize("age, expected", [(7, "current"), (8, "fading"), (14, "fading")])
def test_a_quiet_week_retires_a_matter(field, age, expected):
    when = (TODAY - timedelta(days=age)).isoformat()
    value = f"flights booked · {when}" if field == "Now" else f"{when} · flights booked"
    kept = matters.state(f"## Now\n- **{field}:** {value}\n", TODAY)
    assert matters.phase(kept, TODAY, False) == expected
    if field == "Now":
        assert (kept["now"] is not None) == (age == 7)


@pytest.mark.parametrize("lines, today, open_work, expected", [
    ("- **Until:** 2026-11-11\n- **Last:** 2026-11-05 · flew out\n", "2026-11-11", False, "current"),
    ("- **Until:** 2026-11-11\n- **Last:** 2026-11-11 · flew home\n", "2026-11-12", False, "retiring"),
    ("- **Until:** 2026-11-11\n- **Last:** 2026-11-11 · flew home\n", "2026-11-13", False, "fading"),
    ("- **Until:** 2026-11-11\n- **Last:** 2026-11-13 · told Rohan about it\n", "2026-11-14", False, "retiring"),
    ("- **Until:** 2026-11-11\n- **Last:** 2026-11-11 · flew home\n", "2026-11-13", True, "current"),
    ("- **Soon:** 2026-11-20 · second leg\n- **Until:** 2026-11-11\n", "2026-11-13", False, "soon"),
])
def test_a_matter_retires_the_day_after_its_end(lines, today, open_work, expected):
    day = date.fromisoformat(today)
    assert matters.phase(matters.state("## Now\n" + lines, day), day, open_work) == expected


def test_the_record_and_the_calendar_set_the_last_day(owner, capsys):
    talk(owner, "Planned Porto", [{"name": "Porto trip", "now": "flights booked", "soon": "2026-11-24 · fly out",
                                    "until": "2026-12-02"}])
    body = fm.read(owner.vault_path / "Porto trip.md")[1]
    assert "- **Soon:** 2026-11-24 · fly out\n- **Until:** 2026-12-02\n- **Last:**" in body
    assert matters.state(body, TODAY)["until"] == {"date": "2026-12-02"}
    cli.main(["matters", "--vault", str(owner.vault_path), "--soon", "Porto trip", "--date", "2026-11-25",
              "--what", "fly home", "--until", "2026-11-25"])
    kept = matters.state(fm.read(owner.vault_path / "Porto trip.md")[1], TODAY)
    assert kept["soon"]["text"] == "fly out" and kept["until"] == {"date": "2026-11-25"}
    with pytest.raises(SystemExit):
        cli.main(["matters", "--vault", str(owner.vault_path), "--soon", "Porto trip", "--date", "2026-11-25",
                  "--what", "fly home", "--until", "2026-11-20"])
    capsys.readouterr()
    cli.main(["matters", "--vault", str(owner.vault_path), "--open", "Porto trip", "--json"])
    assert "revived" not in json.loads(capsys.readouterr().out)
    day = date(2026, 11, 26)
    assert matters.phase(matters.state(fm.read(owner.vault_path / "Porto trip.md")[1], day), day, False) == "retiring"


def test_opening_a_retiring_matter_drops_its_end(owner, capsys):
    fm.write(owner.vault_path / "Porto trip.md", {"kind": "hub", "matter": True, "until": "2026-11-10"},
             "# Porto trip\n## Now\n- **Until:** 2026-11-10\n- **Last:** 2026-11-10 · flew home\n")
    cli.main(["matters", "--vault", str(owner.vault_path), "--open", "Porto trip", "--json"])
    assert json.loads(capsys.readouterr().out)["revived"] is True
    data, body = fm.read(owner.vault_path / "Porto trip.md")
    kept = matters.state(body, TODAY, data)
    assert "until" not in data and "until" not in kept and matters.phase(kept, TODAY, False) == "current"


def test_an_end_outlasts_a_hand_rewrite_of_the_now_lines(owner):
    talk(owner, "Taco night", [{"name": "Taco night", "now": "going tonight", "soon": "2026-11-24 · dinner",
                                "until": "2026-11-24"}])
    path = owner.vault_path / "Taco night.md"
    data, body = fm.read(path)
    assert data["until"] == "2026-11-24"
    fm.write(path, data, re.sub(r"## Now\n(- .*\n)+", "## Now\n- **Last:** 2026-11-24 · went to dinner\n", body))
    data, body = fm.read(path)
    assert "**Until:**" not in body
    for day, expected in (("2026-11-25", "retiring"), ("2026-11-26", "fading")):
        when = date.fromisoformat(day)
        assert matters.phase(matters.state(body, when, data), when, False, data=data) == expected


def test_loops_keep_their_hub_line():
    item = loops.Item("waiting", "Hear back on the flat", "2026-11-11 09:00", "Conversations", "Rohan", hub="Trips/Lisbon.md")
    rendered = loops.render(item)
    assert "\n  - hub: Trips/Lisbon.md" in rendered
    assert loops.parse_section("## Open\n" + rendered) == [item]


@pytest.fixture
def lisbon(vault):
    config = Config.load(vault)
    (vault / "Trips").mkdir()
    fm.write(vault / "Trips/Lisbon.md", {"kind": "hub", "matter": True}, "# Lisbon\n" + NOW)
    fm.write(vault / "Quiet.md", {"kind": "hub", "matter": True}, "# Quiet\n## Now\n- **Last:** 2026-09-01 · done\n")
    fm.write(vault / "Watch.md", {"kind": "hub", "matter": True, "skill": "brain-watch", "records": "receipts"}, "# Watch\n" + NOW)
    fm.write(vault / "agent/Tasks.md", {}, "# Tasks\n\n" + Task("T-001", "Find a flat", "- **Hub:** [[Lisbon]]\n",
                                                                 {"state": "in_progress"}).render())
    fm.write(loops.path_for(config), {}, "## Open\n\n" + "\n".join(loops.render(item) for item in [
        loops.Item("waiting", "Flat answer", "2026-11-11 09:00", "Conversations", "Rohan", hub="[[Trips/Lisbon]]"),
        loops.Item("owed", "Send the dates", "2026-11-11 09:00", "Quiet", "Rohan", hub="Trips/Lisbon.md"),
        loops.Item("waiting", "Flat deposit", "2026-11-11 09:00", "Quiet", "Rohan", task="T-001"),
        loops.Item("owed", "Pack list", "2026-11-11 09:00", "Trips/Lisbon", "Rohan"),
        loops.Item("owed", "Something else", "2026-11-11 09:00", "Quiet", "Rohan"),
    ]) + "\n")
    fm.write(vault / "CURRENT.md", {}, "# Current\n## Needs you\n- 2026-11-11 · ask · Which neighbourhood? · [[Quiet]]\n"
             "  - hub: Trips/Lisbon\n- 2026-11-11 · ask · Unrelated? · [[Quiet]]\n")
    return config


def test_state_gives_each_matter_its_state_waiting_and_phase(lisbon):
    built = state.build(lisbon, TODAY)
    hubs = {hub["title"]: hub for hub in built["hubs"]}
    ids = {item["text"]: item["id"] for item in built["loops"] + built["needsYou"]}
    lisbon_hub = hubs["Lisbon"]
    assert lisbon_hub["now"]["text"] == "flights booked; still need a place"
    assert lisbon_hub["phase"] == "current"
    assert sorted(lisbon_hub["waiting"]) == sorted(ids[text] for text in (
        "Flat answer", "Send the dates", "Flat deposit", "Pack list", "Which neighbourhood?"))
    assert sorted(hubs["Quiet"]["waiting"]) == sorted([ids["Something else"], ids["Unrelated?"]])
    assert hubs["Quiet"]["phase"] == "current"
    assert "phase" not in hubs["Watch"] and "now" not in hubs["Watch"]


def test_only_live_work_keeps_a_matter_current(vault):
    config = Config.load(vault)
    for title in ("Paper", "Inbox", "Visa", "Garage"):
        fm.write(vault / f"{title}.md", {"kind": "hub", "matter": True}, f"# {title}\n")
    fm.write(vault / "agent/Tasks.md", {}, "# Tasks\n\n" + "".join(Task(tid, title, f"- **Hub:** [[{hub}]]\n", fields).render()
             for tid, title, hub, fields in (
                 ("T-001", "Draft the paper", "Paper", {"state": "in_progress", "uses": "2026-11-05"}),
                 ("T-002", "Sort the inbox", "Inbox", {"state": "set_aside", "uses": "2026-11-11"}),
                 ("T-003", "Renew the visa", "Visa", {"state": "yours", "later": "true", "uses": "2026-11-11"}),
                 ("T-004", "Clear the garage", "Garage", {"state": "yours", "uses": "2026-11-03"}))))
    hubs = {hub["title"]: hub for hub in state.build(config, TODAY)["hubs"]}
    assert {title: hubs[title]["phase"] for title in ("Paper", "Inbox", "Visa", "Garage")} == {
        "Paper": "current", "Inbox": "fading", "Visa": "fading", "Garage": "fading"}
    assert [title for title, _ in matters.listed(Vault(config.vault_path), TODAY)] == ["Paper"]


def test_an_open_task_moves_while_used_dated_or_worked_within_fresh():
    task = Task("T-001", "Clear the garage", "- **Status:** sorting 2026-11-01\n- **Due:** 2026-12-01\n",
                {"state": "yours", "uses": "2026-11-02"})
    assert not matters.moving(task, TODAY, {})
    assert matters.moving(task, TODAY, {"T-001": "2026-11-10T09:00:00"})
    task.add_use("2026-11-06")
    assert matters.moving(task, TODAY, {})


def test_a_matter_with_no_now_shows_its_live_task_status(vault):
    config = Config.load(vault)
    fm.write(vault / "Paper.md", {"kind": "hub", "matter": True}, "# Paper\n")
    fm.write(vault / "Visa.md", {"kind": "hub", "matter": True}, "# Visa\n" + NOW.replace("2026-11-10", "2026-11-11"))
    fm.write(vault / "agent/Tasks.md", {}, "# Tasks\n\n" + "".join(Task(tid, title, body, fields).render()
             for tid, title, body, fields in (
                 ("T-001", "Draft", "- **Hub:** [[Paper]]\n- **Status:** methods drafted\n"
                  "- **Latest evidence:** 2026-11-10 [[Draft]]\n", {"state": "in_progress"}),
                 ("T-002", "Figures", "- **Hub:** [[Paper]]\n- **Status:** figures ready for review\n"
                  "- **Latest evidence:** 2026-11-11 [[Figures]]\n", {"state": "in_progress"}),
                 ("T-003", "Old", "- **Hub:** [[Paper]]\n- **Status:** abandoned outline\n"
                  "- **Latest evidence:** 2026-11-11 [[Old]]\n", {"state": "set_aside"}),
                 ("T-004", "Forms", "- **Hub:** [[Visa]]\n- **Status:** forms filed\n"
                  "- **Latest evidence:** 2026-11-11 [[Forms]]\n", {"state": "in_progress"}))))
    hubs = {hub["title"]: hub for hub in state.build(config, TODAY)["hubs"]}
    assert hubs["Paper"]["now"] == {"text": "figures ready for review", "date": "2026-11-11"}
    assert hubs["Visa"]["now"]["text"] == "flights booked; still need a place"


def test_a_private_hub_line_is_not_exported(lisbon, vault):
    fm.write(vault / "Secret.md", {"kind": "hub", "matter": True, "tier": "private"}, "# Secret\n")
    fm.write(loops.path_for(lisbon), {}, "## Open\n\n" + loops.render(
        loops.Item("owed", "Hidden", "2026-11-11 09:00", "Trips/Lisbon", "Rohan", hub="Secret.md")) + "\n")
    built = state.build(lisbon, TODAY)
    assert built["loops"][0]["hub"] == ""
    assert built["loops"][0]["id"] in next(hub for hub in built["hubs"] if hub["title"] == "Lisbon")["waiting"]


AT = datetime(2026, 11, 11, 14, 5)


@pytest.fixture
def owner(vault, monkeypatch, tmp_path):
    monkeypatch.setenv("AGENT_HOME", str(tmp_path / "home"))
    monkeypatch.setattr(Config, "today", lambda self: TODAY)
    (tmp_path / "home").mkdir()
    fm.write(vault / "Lisbon trip.md", {"kind": "hub", "matter": True, "tier": "warm"}, "# Lisbon trip\n\n## Findings\n- Alfama is hilly.\n")
    return Config.load(vault)


def talk(config, headline, about, at=AT, **fields):
    if fields.get("needsYou"):
        fields.setdefault("needsYouWhy", "Your choice decides how this continues; no leaves it as it is.")
    journal.append_entry(config, {"headline": headline, "outcome": "progress", "about": about, **fields}, "cli", at)


def test_a_named_matter_gets_its_now_and_last_and_owns_what_the_record_opens(owner):
    talk(owner, "Talked dates with Rohan", [{"name": "lisbon TRIP", "now": "flights booked; still need a place"}],
         loops=[{"kind": "waiting", "text": "Rohan confirms the dates", "with": "Rohan", "due": None}],
         needsYou="Want the Alfama flat or the one in Graça?")
    body = fm.read(owner.vault_path / "Lisbon trip.md")[1]
    assert body.index("## Now") < body.index("## Findings")
    assert "- **Now:** flights booked; still need a place · 2026-11-11\n- **Last:** 2026-11-11 · Talked dates with Rohan\n" in body
    assert loops.open_loops(owner)[0].hub == "Lisbon trip.md"
    assert "  - hub: Lisbon trip.md" in (owner.vault_path / "CURRENT.md").read_text()
    talk(owner, "Picked a flat", [{"name": "Lisbon trip", "now": None}], at=datetime(2026, 11, 12, 9, 0))
    kept = matters.state(fm.read(owner.vault_path / "Lisbon trip.md")[1], date(2026, 11, 12))
    assert kept["now"]["text"] == "flights booked; still need a place"
    assert kept["last"] == {"text": "Picked a flat", "date": "2026-11-12"}


def test_a_passing_mention_does_not_keep_a_quiet_matter_going(owner):
    talk(owner, "Flew home", [{"name": "Lisbon trip", "now": "home from Lisbon"}])
    talk(owner, "Talked about where to live", [{"name": "Lisbon trip", "now": None}], at=datetime(2026, 11, 20, 9, 0))
    kept = matters.state(fm.read(owner.vault_path / "Lisbon trip.md")[1], date(2026, 11, 20))
    assert kept["last"] == {"text": "Flew home", "date": "2026-11-11"}
    assert matters.phase(kept, date(2026, 11, 20), False) == "fading"
    talk(owner, "Planning a return", [{"name": "Lisbon trip", "now": "going back in May"}], at=datetime(2026, 11, 21, 9, 0))
    assert matters.phase(matters.state(fm.read(owner.vault_path / "Lisbon trip.md")[1], date(2026, 11, 21)), date(2026, 11, 21), False) == "current"


def test_a_new_name_becomes_a_matter_on_its_second_sighting(owner):
    talk(owner, "Mentioned the Ohio move", [{"name": "Ohio move", "now": "thinking about it"}])
    assert not (owner.vault_path / "Ohio move.md").exists()
    talk(owner, "Ohio move again", [{"name": "Ohio move", "now": "picked Columbus"}], at=datetime(2026, 11, 20, 9, 0))
    data, body = fm.read(owner.vault_path / "Ohio move.md")
    assert re.fullmatch(r"m-[0-9a-f]{8}", data.pop("matter_id"))
    assert data == {"kind": "hub", "matter": True, "tier": "warm"}
    assert "- **Now:** picked Columbus · 2026-11-20" in body


def test_a_sighting_a_month_old_does_not_count(owner):
    talk(owner, "Mentioned a kayak", [{"name": "Kayak", "now": None}], at=datetime(2026, 9, 1, 9, 0))
    talk(owner, "Mentioned a kayak", [{"name": "Kayak", "now": None}])
    assert not (owner.vault_path / "Kayak.md").exists()


def test_a_loop_alone_does_not_open_a_matter(owner):
    talk(owner, "Planned Rohan's visit", [{"name": "Rohan's visit", "now": "he lands soon"}],
         loops=[{"kind": "promised", "text": "Send Rohan the address", "with": "Rohan", "due": None}])
    assert not (owner.vault_path / "Rohan's visit.md").exists()
    talk(owner, "Rohan's visit again", [{"name": "Rohan's visit", "now": None}], at=datetime(2026, 11, 13, 9, 0))
    assert loops.open_loops(owner)[0].hub == "Rohan's visit.md"


def test_an_unmarked_hub_is_a_topic_not_a_matter(owner, capsys):
    fm.write(owner.vault_path / "Baldur's Gate 3.md", {"kind": "hub"}, "# Baldur's Gate 3\n## Now\n- **Last:** 2026-11-10 · built a Hexblade\n")
    assert matters.find(Vault(owner.vault_path), "Baldur's Gate 3") is None
    hub, = [entry for entry in state.build(owner, TODAY)["hubs"] if entry["title"] == "Baldur's Gate 3"]
    assert hub["phase"] is None
    assert "not matters; most are topics, which are not. Name one exactly in about only when it is itself something going on that will end:\n- Baldur's Gate 3" in record.held(owner)


def test_a_topic_named_twice_is_marked_instead_of_copied(owner):
    fm.write(owner.vault_path / "Ohio move.md", {"kind": "hub"}, "# Ohio move\n\n## Findings\n- Columbus is cheaper.\n")
    talk(owner, "Mentioned the Ohio move", [{"name": "Ohio move", "now": None}])
    assert not fm.read(owner.vault_path / "Ohio move.md")[0].get("matter")
    talk(owner, "Ohio move again", [{"name": "ohio move", "now": "picked Columbus"}], at=datetime(2026, 11, 20, 9, 0))
    data, body = fm.read(owner.vault_path / "Ohio move.md")
    assert data["matter"] is True and data["matter_id"]
    assert "- **Now:** picked Columbus · 2026-11-20" in body and "Columbus is cheaper" in body
    assert [path.name for path in owner.vault_path.glob("*hio*")] == ["Ohio move.md"]


def test_mark_makes_a_hub_a_matter_with_its_id(owner, capsys):
    fm.write(owner.vault_path / "Golf.md", {"kind": "hub"}, "# Golf\n")
    cli.main(["matters", "--vault", str(owner.vault_path), "--mark", "golf", "--json"])
    printed = json.loads(capsys.readouterr().out)
    data = fm.read(owner.vault_path / "Golf.md")[0]
    assert printed == {"source": "Golf.md", "id": data["matter_id"]} and data["matter"] is True
    assert "owner_made" not in data
    with pytest.raises(SystemExit):
        cli.main(["matters", "--vault", str(owner.vault_path), "--mark", "Nowhere"])


@pytest.mark.parametrize("now", ["Ada has booked the flights", "x" * 121])
def test_a_now_that_names_the_owner_or_runs_long_is_not_kept(owner, monkeypatch, now):
    monkeypatch.setenv("BRAIN_HUMAN_NAME", "Ada Lovelace")
    talk(Config.load(owner.vault_path), "Booked", [{"name": "Lisbon trip", "now": now}])
    body = fm.read(owner.vault_path / "Lisbon trip.md")[1]
    assert "**Now:**" not in body and "- **Last:** 2026-11-11 · Booked" in body


def test_the_owner_makes_a_topic_a_matter(owner, capsys):
    fm.write(owner.vault_path / "Golf.md", {"kind": "hub"}, "# Golf\n")
    source, how = matters.open_(owner, "golf", TODAY)
    data = fm.read(owner.vault_path / "Golf.md")[0]
    assert (source, how) == ("Golf.md", "opened") and data["matter"] is True and data["owner_made"] is True


def test_only_the_owner_writes_matters(owner):
    journal.append_entry(owner, {"headline": "Kevin talked about Lisbon", "outcome": "progress",
                                 "about": [{"name": "Lisbon trip", "now": "cancelled"}]}, "demiurge", AT, user_id="k1")
    assert "## Now" not in fm.read(owner.vault_path / "Lisbon trip.md")[1]


def test_a_responsibility_or_unsafe_name_is_never_a_matter(owner):
    fm.write(owner.vault_path / "Watch.md", {"kind": "hub", "matter": True, "skill": "brain-watch", "records": "receipts"}, "# Watch\n")
    talk(owner, "Checked the watch", [{"name": "Watch", "now": "fine"},
                                      {"name": "../../etc", "now": None, "soon": "2026-11-20 · check"}])
    assert "## Now" not in fm.read(owner.vault_path / "Watch.md")[1]
    assert not (owner.vault_path / ".." / "etc.md").exists()
    assert (owner.vault_path / "etc.md").exists()


def test_the_record_is_shown_the_matters_by_name(owner):
    talk(owner, "Talked dates", [{"name": "Lisbon trip", "now": "flights booked"}])
    assert "Matters in your owner's life; name these exactly in about:\n- Lisbon trip" in record.held(owner)


def test_a_first_sighting_with_a_date_is_a_matter_and_keeps_the_sooner_soon(owner):
    talk(owner, "Heard Theo is visiting", [{"name": "Theo's visit", "now": None, "soon": "2026-12-03 · Theo lands"}])
    body = fm.read(owner.vault_path / "Theo's visit.md")[1]
    assert "- **Soon:** 2026-12-03 · Theo lands" in body
    talk(owner, "Theo's return flight", [{"name": "Theo's visit", "now": None, "soon": "2026-12-07 · Theo flies home"}])
    talk(owner, "Theo's dinner", [{"name": "Theo's visit", "now": None, "soon": "2026-12-01 · book dinner"}])
    assert matters.state(fm.read(owner.vault_path / "Theo's visit.md")[1], date(2026, 11, 12))["soon"] == {
        "text": "book dinner", "date": "2026-12-01"}


def test_an_ask_alone_does_not_open_a_matter(owner):
    talk(owner, "Mentioned the Ohio move", [{"name": "Ohio move", "now": None}], needsYou="Proceed?")
    assert not (owner.vault_path / "Ohio move.md").exists()
    question, = needs.items(owner, owner.today())
    assert question.text == "Proceed?"


def test_a_matter_named_by_its_path_is_found(owner, vault):
    (vault / "Trips").mkdir()
    fm.write(vault / "Trips/Lisbon.md", {"kind": "hub", "matter": True}, "# Lisbon\n")
    talk(owner, "Talked Lisbon", [{"name": "Trips/Lisbon", "now": "booked"}])
    assert "**Now:** booked" in fm.read(vault / "Trips/Lisbon.md")[1]
    assert not (vault / "Trips Lisbon.md").exists()


def test_a_task_serving_a_matter_moves_its_last_and_soon(owner):
    from brain import tasks
    fm.write(owner.vault_path / "agent/Tasks.md", {}, "# Tasks\n\n" + "\n".join(task.render() for task in [
        Task("T-001", "Find a flat in Alfama", "- **Hub:** [[Lisbon trip]]\n- **Due:** 2026-11-18\n", {"state": "ready"}),
        Task("T-002", "Tidy the watch", "- **Hub:** [[Watch]]\n", {"state": "ready"}),
    ]))
    fm.write(owner.vault_path / "Watch.md", {"kind": "hub", "matter": True, "skill": "brain-watch", "records": "receipts"}, "# Watch\n")
    tasks.hand_off(owner, "T-001", TODAY, "")
    kept = matters.state(fm.read(owner.vault_path / "Lisbon trip.md")[1], TODAY)
    assert kept["last"] == {"text": "handed off Find a flat in Alfama", "date": "2026-11-11"}
    assert kept["soon"] == {"text": "Find a flat in Alfama", "date": "2026-11-18"}
    tasks.close(owner, "T-001", date(2026, 11, 12), True, "Booked the flat on Rua X", by_owner=True)
    kept = matters.state(fm.read(owner.vault_path / "Lisbon trip.md")[1], date(2026, 11, 12))
    assert kept["last"] == {"text": "finished Find a flat in Alfama", "date": "2026-11-12"}
    tasks.close(owner, "T-002", TODAY, False, "No longer needed", by_owner=True)
    assert "## Now" not in fm.read(owner.vault_path / "Watch.md")[1]


def test_the_morning_sets_soon_from_the_calendar_and_opens_at_most_two(owner):
    matters.soon(owner, "Lisbon trip", date(2026, 11, 20), "fly to Lisbon", TODAY)
    matters.soon(owner, "lisbon trip", date(2026, 11, 25), "fly home", TODAY)
    assert matters.state(fm.read(owner.vault_path / "Lisbon trip.md")[1], TODAY)["soon"] == {
        "text": "fly to Lisbon", "date": "2026-11-20"}
    with pytest.raises(ValueError, match="--open"):
        matters.soon(owner, "Dentist", date(2026, 11, 14), "cleaning", TODAY)
    with pytest.raises(ValueError, match="between today"):
        matters.soon(owner, "Lisbon trip", date(2026, 12, 20), "too far", TODAY)
    matters.soon(owner, "Dentist", date(2026, 11, 14), "cleaning", TODAY, open_=True)
    matters.soon(owner, "Chem exam", date(2026, 11, 19), "final", TODAY, open_=True)
    with pytest.raises(ValueError, match="already opened today"):
        matters.soon(owner, "Move", date(2026, 11, 28), "movers", TODAY, open_=True)
    data, _ = fm.read(owner.vault_path / "Dentist.md")
    assert re.fullmatch(r"m-[0-9a-f]{8}", data.pop("matter_id"))
    assert data == {"kind": "hub", "matter": True, "tier": "warm", "opened": "2026-11-11"}
    listed = matters.lines(owner, TODAY)
    assert "- Lisbon trip · soon 2026-11-20: fly to Lisbon" in listed and len(listed) == 3


def test_a_task_the_conversation_made_takes_its_matter(owner):
    from brain import tasks
    fm.write(owner.vault_path / "agent/Tasks.md", {}, "# Tasks\n\n" + "\n".join(task.render() for task in [
        Task("T-001", "Send Theo the address", "- **Report:** demiurge:abc\n", {"state": "yours"}),
        Task("T-002", "Book a table", "- **Report:** demiurge:abc\n- **Hub:** [[Dinners]]\n", {"state": "ready"}),
        Task("T-003", "Other chat's task", "- **Report:** demiurge:xyz\n", {"state": "ready"}),
    ]))
    journal.append_entry(owner, {"headline": "Planned Theo's visit", "outcome": "progress",
                                 "about": [{"name": "Theo's visit", "now": None, "soon": "2026-12-03 · Theo lands"}]},
                         "cli", AT, session="demiurge:abc")
    hubs = {task.tid: task.hub for task in tasks.all_tasks(owner)}
    assert hubs == {"T-001": "Theo's visit", "T-002": "Dinners", "T-003": None}


def test_the_record_is_shown_where_each_matter_stands(owner):
    talk(owner, "Talked dates", [{"name": "Lisbon trip", "now": "flights booked"}])
    assert "- Lisbon trip · now: flights booked" in record.held(owner)


@pytest.mark.parametrize("field", ["Now", "Last", "Soon", "Aside"])
@pytest.mark.parametrize("age, recognised", [(60, True), (61, False)])
def test_the_record_recognises_recently_quiet_matters(owner, capsys, field, age, recognised):
    when = (TODAY - timedelta(days=age)).isoformat()
    value = f"taking a break · {when}" if field == "Now" else f"{when} · taking a break"
    fm.write(owner.vault_path / "Kayak trip.md", {"kind": "hub", "matter": True, "matter_id": "m-1234abcd"},
             f"# Kayak trip\n## Now\n- **{field}:** {value}\n")
    cli.main(["record-spec", "--vault", str(owner.vault_path), "--json"])
    prompt = json.loads(capsys.readouterr().out)["held"]
    assert ("Matters that went quiet lately; if the conversation picks one up again, name it exactly in about with its now:\n- Kayak trip" in prompt) == recognised
    assert "Matters in your owner's life" not in prompt
    if recognised:
        talk(owner, "Looked at paddling routes again", [{"name": "Kayak trip", "now": "planning a spring outing"}])
        data, body = fm.read(owner.vault_path / "Kayak trip.md")
        assert data["matter_id"] == "m-1234abcd"
        kept = matters.state(body, TODAY)
        assert matters.phase(kept, TODAY, False) == "current"
        assert "aside" not in kept
        assert [source for source in Vault(owner.vault_path).notes if "Kayak" in source] == ["Kayak trip.md"]


def test_quiet_matters_use_the_latest_date_and_exclude_private_and_standing_notes(owner):
    body = "# Paused\n## Now\n- **Last:** 2026-08-01 · planned\n- **Aside:** 2026-11-09 · paused\n"
    for title, fields in (("Paused", {}), ("Private", {"tier": "private"}),
                          ("Watch", {"skill": "brain-watch", "records": "receipts"})):
        fm.write(owner.vault_path / f"{title}.md", {"kind": "hub", "matter": True, **fields}, body)
    fm.write(owner.vault_path / "Active trip.md", {"kind": "hub", "matter": True}, "# Active trip\n" + NOW)
    fm.write(owner.vault_path / "Undated.md", {"kind": "hub", "matter": True}, "# Undated\n## Now\n")
    fm.write(owner.vault_path / "Working.md", {"kind": "hub", "matter": True}, body)
    fm.write(owner.vault_path / "agent/Tasks.md", {}, "# Tasks\n" + Task(
        "T-001", "Pack gear", "- **Hub:** [[Working]]\n", {"state": "in_progress", "uses": "2026-11-11"}).render())
    assert matters.listed(Vault(owner.vault_path), TODAY, quiet=True) == [("Paused", "Paused.md")]


def test_quiet_matters_are_shown_most_recent_first_and_capped(owner):
    for age in range(8, 30):
        when = (TODAY - timedelta(days=age)).isoformat()
        fm.write(owner.vault_path / f"Trip {age}.md", {"kind": "hub", "matter": True},
                 f"# Trip {age}\n## Now\n- **Last:** {when} · planned\n")
    assert [title for title, _ in matters.listed(Vault(owner.vault_path), TODAY, quiet=True)] == [
        f"Trip {age}" for age in range(8, 28)]


def test_the_night_backfills_ids_once_and_state_keeps_them_after_a_move(owner, capsys):
    root = owner.vault_path
    fm.write(root / "Quiet.md", {"kind": "hub", "matter": True, "matter_id": "m-1234abcd"},
             "# Quiet\n## Now\n- **Last:** 2026-08-01 · finished\n")
    fm.write(root / "Watch.md", {"kind": "hub", "matter": True, "skill": "brain-watch", "records": "receipts"}, "# Watch\n")
    fm.write(root / "Private.md", {"kind": "hub", "matter": True, "tier": "private"}, "# Private\n")
    before = {hub["title"]: hub["id"] for hub in state.build(owner, TODAY)["hubs"]}
    assert before["Lisbon trip"] is None and before["Quiet"] == "m-1234abcd"
    argv = ["nightly", "--vault", str(root), "--date", TODAY.isoformat(), "--write", "--stage", "before"]
    cli.main(argv)
    capsys.readouterr()
    data, body = fm.read(root / "Lisbon trip.md")
    assert re.fullmatch(r"m-[0-9a-f]{8}", data["matter_id"])
    assert fm.read(root / "Quiet.md")[0]["matter_id"] == "m-1234abcd"
    assert all("matter_id" not in fm.read(root / source)[0] for source in ("Watch.md", "Private.md"))
    saved = (root / "Lisbon trip.md").read_bytes(), (root / "Lisbon trip.md").stat().st_mtime_ns
    cli.main(argv)
    capsys.readouterr()
    assert ((root / "Lisbon trip.md").read_bytes(), (root / "Lisbon trip.md").stat().st_mtime_ns) == saved
    (root / "Trips").mkdir()
    (root / "Lisbon trip.md").rename(root / "Trips/Spring holiday.md")
    cli.main(argv)
    capsys.readouterr()
    moved = next(hub for hub in state.build(owner, TODAY)["hubs"] if hub["source"] == "Trips/Spring holiday.md")
    assert moved["id"] == data["matter_id"]
    assert fm.read(root / "Trips/Spring holiday.md")[1] == body


@pytest.mark.parametrize("what", [None, "choosing a route"])
def test_the_owner_opens_a_matter_without_a_second_sighting(owner, capsys, what):
    talk(owner, "Mentioned paddling", [{"name": "Kayak trip", "now": None}])
    sightings = matters._sightings_path().read_bytes()
    argv = ["matters", "--vault", str(owner.vault_path), "--open", "Kayak trip", "--json"]
    cli.main(argv + (["--what", what] if what else []))
    opened = json.loads(capsys.readouterr().out)
    assert opened["source"] == "Kayak trip.md" and opened["opened"] is True
    assert re.fullmatch(r"m-[0-9a-f]{8}", opened["id"])
    path = owner.vault_path / opened["source"]
    assert fm.read(path)[0]["owner_made"] is True
    kept = matters.state(fm.read(path)[1], TODAY)
    assert kept["now"] == ({"text": what, "date": TODAY.isoformat()} if what else None)
    assert matters.phase(kept, TODAY, False) == "current"
    assert matters._sightings_path().read_bytes() == sightings
    saved = path.read_bytes(), path.stat().st_mtime_ns
    cli.main(["matters", "--vault", str(owner.vault_path), "--open", "kayak TRIP", "--what", "replace this", "--json"])
    assert json.loads(capsys.readouterr().out) == {**opened, "opened": False}
    assert (path.read_bytes(), path.stat().st_mtime_ns) == saved
    assert next(hub for hub in state.build(owner, TODAY)["hubs"] if hub["title"] == "Kayak trip")["id"] == opened["id"]


def test_opening_a_live_matter_only_backfills_its_id(owner, capsys):
    talk(owner, "Booked flights", [{"name": "Lisbon trip", "now": "flights booked"}])
    path = owner.vault_path / "Lisbon trip.md"
    data = fm.read(path)[0]
    fm.write(path, {key: value for key, value in data.items() if key != "matter_id"}, fm.read(path)[1])
    body = fm.read(path)[1]
    cli.main(["matters", "--vault", str(owner.vault_path), "--open", "Lisbon trip.md", "--what", "ignored"])
    assert capsys.readouterr().out == "Lisbon trip.md: already a matter\n"
    data, kept = fm.read(path)
    assert re.fullmatch(r"m-[0-9a-f]{8}", data["matter_id"])
    assert kept == body


@pytest.mark.parametrize("what, as_json", [(None, False), ("wait until spring", True)])
def test_the_owner_sets_a_matter_aside(owner, capsys, what, as_json):
    talk(owner, "Booked flights", [{"name": "Lisbon trip", "now": "flights booked", "soon": "2026-11-20 · fly"}])
    argv = ["matters", "--vault", str(owner.vault_path), "--aside", "lisbon TRIP"]
    cli.main(argv + (["--what", what] if what else []) + (["--json"] if as_json else []))
    output = capsys.readouterr().out
    reason = what or "set aside by the owner"
    if as_json:
        assert json.loads(output) == {"source": "Lisbon trip.md", "id": None, "aside": reason}
    else:
        assert output == f"Lisbon trip.md: set aside · {reason}\n"
    kept = matters.state(fm.read(owner.vault_path / "Lisbon trip.md")[1], TODAY)
    assert kept["now"] is None and kept["soon"] is None
    assert kept["aside"] == {"date": TODAY.isoformat(), "text": reason}
    assert matters.phase(kept, TODAY, False) == "retiring"
    assert matters.phase(kept, TODAY + timedelta(days=2), False) == "fading"


def test_a_matter_learns_its_finish_line_and_retires_once_done(owner, capsys):
    vault = str(owner.vault_path)
    cli.main(["matters", "--vault", vault, "--open", "Chargerless bands", "--what", "refund requested"])
    capsys.readouterr()
    cli.main(["matters", "--vault", vault, "--finish", "chargerless bands", "--what", "the $468 refund lands"])
    assert capsys.readouterr().out == "Chargerless bands.md: finishes when · the $468 refund lands\n"
    kept = matters.state(fm.read(owner.vault_path / "Chargerless bands.md")[1], TODAY)
    assert kept["finish"] == {"date": TODAY.isoformat(), "text": "the $468 refund lands"}
    assert matters.phase(kept, TODAY, False) == "current"

    cli.main(["matters", "--vault", vault, "--done", "Chargerless bands", "--what", "Refunded $468", "--json"])
    assert json.loads(capsys.readouterr().out) == {"source": "Chargerless bands.md", "done": "Refunded $468"}
    kept = matters.state(fm.read(owner.vault_path / "Chargerless bands.md")[1], TODAY)
    assert kept.get("finish") is None and kept["now"] is None
    assert kept["done"] == kept["last"] == {"date": TODAY.isoformat(), "text": "Refunded $468"}
    assert matters.phase(kept, TODAY, True) == "current"
    assert matters.phase(kept, TODAY, False) == "retiring"
    assert matters.phase(kept, TODAY + timedelta(days=1), False) == "retiring"
    assert matters.phase(kept, TODAY + timedelta(days=2), False) == "fading"

    talk(owner, "Thanks, it came", [{"name": "Chargerless bands", "now": "refund arrived"}])
    assert matters.phase(matters.state(fm.read(owner.vault_path / "Chargerless bands.md")[1], TODAY), TODAY, False) == "retiring"


@pytest.mark.parametrize("flag", ["--finish", "--done"])
def test_finish_and_done_need_what(owner, capsys, flag):
    cli.main(["matters", "--vault", str(owner.vault_path), "--open", "Chargerless bands"])
    with pytest.raises(SystemExit) as error:
        cli.main(["matters", "--vault", str(owner.vault_path), flag, "Chargerless bands"])
    assert "with --what" in str(error.value)


@pytest.mark.parametrize("name, data", [("Missing", None), ("Private", {"kind": "hub", "matter": True, "tier": "private"}),
                                      ("Watch", {"kind": "hub", "matter": True, "skill": "brain-watch", "records": "receipts"}),
                                      ("Draft", {"kind": "draft"})])
def test_aside_rejects_names_that_are_not_matters(owner, capsys, name, data):
    if data:
        fm.write(owner.vault_path / f"{name}.md", data, f"# {name}\n")
    with pytest.raises(SystemExit) as error:
        cli.main(["matters", "--vault", str(owner.vault_path), "--aside", name, "--json"])
    assert error.value.code == 1
    assert f"no matter named {name!r}" in capsys.readouterr().err


@pytest.mark.parametrize("open_first", [False, True])
def test_bare_open_still_modifies_soon(owner, capsys, open_first):
    argv = ["matters", "--vault", str(owner.vault_path)]
    event = ["--soon", "Kayak trip", "--date", "2026-11-20", "--what", "paddle downstream"]
    cli.main(argv + (["--open"] + event if open_first else event + ["--open"]))
    assert capsys.readouterr().out == "Kayak trip.md: soon 2026-11-20 · paddle downstream\n"
    data, body = fm.read(owner.vault_path / "Kayak trip.md")
    assert re.fullmatch(r"m-[0-9a-f]{8}", data["matter_id"])
    assert data["opened"] == TODAY.isoformat()
    assert matters.state(body, TODAY)["soon"] == {"text": "paddle downstream", "date": "2026-11-20"}


@pytest.mark.parametrize("args, message", [(["--open"], "--open needs a matter name"),
    (["--open", "Kayak", "--soon", "Lisbon trip"], "pass --open without a name"),
    (["--open", "Kayak", "--aside", "Lisbon trip"], "use either --open or --aside")])
def test_ambiguous_open_commands_fail_clearly(owner, args, message):
    with pytest.raises(SystemExit, match=message):
        cli.main(["matters", "--vault", str(owner.vault_path), *args])


def test_a_matter_set_aside_fades_until_it_comes_up_again(owner):
    talk(owner, "Booked flights", [{"name": "Lisbon trip", "now": "flights booked", "soon": "2026-11-20 · fly out"}])
    talk(owner, "Shelved Lisbon", [{"name": "Lisbon trip", "now": None, "aside": True}], at=datetime(2026, 11, 12, 9, 0))
    kept = matters.state(fm.read(owner.vault_path / "Lisbon trip.md")[1], date(2026, 11, 12))
    assert kept["now"] is None and kept["soon"] is None and kept["aside"]["text"] == "Shelved Lisbon"
    assert matters.phase(kept, date(2026, 11, 12), False) == "retiring"
    assert matters.phase(kept, date(2026, 11, 14), False) == "fading"
    assert matters.phase(kept, date(2026, 11, 12), True) == "current"
    talk(owner, "Unknown aside", [{"name": "Kayak", "now": None, "aside": True}], loops=[
        {"kind": "promised", "text": "Look at kayaks", "with": None, "due": None}])
    assert not (owner.vault_path / "Kayak.md").exists()
    talk(owner, "Back on Lisbon", [{"name": "Lisbon trip", "now": "looking at May"}], at=datetime(2026, 11, 13, 9, 0))
    kept = matters.state(fm.read(owner.vault_path / "Lisbon trip.md")[1], date(2026, 11, 13))
    assert "aside" not in kept and matters.phase(kept, date(2026, 11, 13), False) == "current"


def test_a_matter_with_live_work_is_listed_whatever_its_now(vault):
    config = Config.load(vault)
    fm.write(vault / "Paper.md", {"kind": "hub", "matter": True}, "# Paper\n")
    fm.write(vault / "Visa.md", {"kind": "hub", "matter": True}, "# Visa\n\n## Now\n- **Now:** forms filed · 2026-09-01\n")
    fm.write(vault / "Inbox.md", {"kind": "hub", "matter": True}, "# Inbox\n\n## Now\n- **Now:** sorted · 2026-09-01\n")
    fm.write(vault / "agent/Tasks.md", {}, "# Tasks\n\n" + "".join(Task(tid, title, f"- **Hub:** [[{hub}]]\n", fields).render()
             for tid, title, hub, fields in (
                 ("T-001", "Draft the paper", "Paper", {"state": "in_progress", "uses": "2026-11-11"}),
                 ("T-002", "Book the interview", "Visa", {"state": "in_progress", "uses": "2026-11-11"}),
                 ("T-003", "Sort the inbox", "Inbox", {"state": "set_aside"}))))
    shown = {title for title, _ in matters.listed(Vault(config.vault_path), TODAY)}
    assert {"Paper", "Visa"} <= shown and "Inbox" not in shown


def test_the_evening_is_offered_each_one_off_event_once(owner, monkeypatch):
    from brain import channel_files, signals
    from brain.channel_files import CalendarEvent
    at = lambda day, hour: datetime(2026, 11, day, hour, 0, tzinfo=owner.zone)
    found = [CalendarEvent("Flight to Lisbon", at(20, 9), at(20, 12), False, "a1", "", ""),
             CalendarEvent("Contracts", at(13, 9), at(13, 10), False, "c1_20261113T140000Z", "", ""),
             CalendarEvent("Team sync", at(12, 9), at(12, 10), False, "s1", "", ""),
             CalendarEvent("Team sync", at(19, 9), at(19, 10), False, "s2", "", ""),
             CalendarEvent("Lunch today", at(11, 12), at(11, 13), False, "l1", "", "")]
    monkeypatch.setattr(channel_files, "events", lambda vault, days: (found, []))
    monkeypatch.setattr(owner.__class__, "today", lambda self: TODAY)
    monkeypatch.setattr(signals, "_check", lambda config: AT.replace(tzinfo=config.zone))
    talk(owner, "Booked flights", [{"name": "Lisbon trip", "now": "flights booked"}])
    signal = json.loads(signals.evening(owner))["calendar"]
    assert [entry["date"] for entry in signal["events"]] == ["2026-11-20"]
    assert "Flight to Lisbon" in signal["events"][0]["event"]
    assert signal["matters"] == ["- Lisbon trip · now: flights booked"]
    assert "calendar" not in json.loads(signals.evening(owner) or "{}")


def test_a_new_name_holding_a_matters_title_lands_on_it(owner):
    fm.write(owner.vault_path / "Garden.md", {"kind": "hub", "matter": True}, "# Garden\n")
    fm.write(owner.vault_path / "House.md", {"kind": "hub", "matter": True}, "# House\n")
    fm.write(owner.vault_path / "House Garden.md", {"kind": "hub", "matter": True}, "# House Garden\n")
    talk(owner, "Sketched the irrigation plan", [{"name": "Garden irrigation plan", "now": "layout agreed"}])
    assert "- **Now:** layout agreed" in fm.read(owner.vault_path / "Garden.md")[1]
    assert not (owner.vault_path / "Garden irrigation plan.md").exists()
    talk(owner, "House planting", [{"name": "Garden for House planting", "now": "beds ready"}])
    assert "beds ready" in fm.read(owner.vault_path / "House Garden.md")[1]
    talk(owner, "Kayak", [{"name": "Kayak trip", "now": "looking"}])
    assert not (owner.vault_path / "Kayak trip.md").exists()


def test_opening_a_matter_set_aside_brings_it_back(owner, capsys):
    talk(owner, "Booked flights", [{"name": "Lisbon trip", "now": "flights booked"}])
    cli.main(["matters", "--vault", str(owner.vault_path), "--aside", "Lisbon trip"])
    capsys.readouterr()
    path = owner.vault_path / "Lisbon trip.md"
    assert matters.phase(matters.state(fm.read(path)[1], TODAY), TODAY, False) == "retiring"
    cli.main(["matters", "--vault", str(owner.vault_path), "--open", "Lisbon trip", "--json"])
    out = json.loads(capsys.readouterr().out)
    assert out["opened"] is False and out["revived"] is True
    assert matters.phase(matters.state(fm.read(path)[1], TODAY), TODAY, False) == "current"


def test_merge_refiles_open_work_and_records_both_matter_ids(lisbon, capsys, monkeypatch):
    monkeypatch.setattr(Config, "today", lambda self: TODAY)
    root = lisbon.vault_path
    register = root / lisbon.agent("Tasks.md")
    data, body = fm.read(register)
    fm.write(register, data, body + "\n" + Task("T-002", "Book flights", "- **Hub:** [[Trips/Lisbon]]\n",
                                                 {"state": "completed"}).render())
    open_loops = loops.open_loops(lisbon)
    asks = needs.parse_section(fm.read(root / "CURRENT.md")[1])
    loop_path = loops.path_for(lisbon)
    data, body = fm.read(loop_path)
    fm.write(loop_path, data, body.replace("  - hub: [[Trips/Lisbon]]", "  - hub: [[Trips/Lisbon|Trip]]\n  - extra: keep"))

    cli.main(["matters", "--vault", str(root), "--merge", "lisbon", "--into", "Quiet.md", "--json"])

    origin, body = fm.read(root / "Trips/Lisbon.md")
    target, destination = fm.read(root / "Quiet.md")
    assert json.loads(capsys.readouterr().out) == {
        "into": target["matter_id"], "absorbed": origin["matter_id"],
        "moved": {"tasks": ["T-001", "T-002"], "items": [item.id for item in open_loops[:4]] + [asks[0].id]},
    }
    assert origin["merged_into"] == target["matter_id"]
    assert matters.state(body, TODAY)["aside"] == {"text": "merged into Quiet", "date": TODAY.isoformat()}
    assert matters.state(destination, TODAY)["last"] == {"text": "merged with Lisbon", "date": TODAY.isoformat()}
    assert [task.hub for task in tasks.all_tasks(lisbon)] == ["Quiet", "Quiet"]
    assert [item.hub for item in loops.open_loops(lisbon)] == ["Quiet.md"] * 4 + [""]
    assert "  - extra: keep" in fm.read(loop_path)[1]
    assert [item.hub for item in needs.parse_section(fm.read(root / "CURRENT.md")[1])] == ["Quiet.md", ""]
    assert next(hub for hub in state.build(lisbon, TODAY)["hubs"] if hub["title"] == "Lisbon")["phase"] == "fading"


def test_a_merged_matter_named_again_is_its_survivor(lisbon, capsys, monkeypatch):
    monkeypatch.setattr(Config, "today", lambda self: TODAY)
    root = lisbon.vault_path
    cli.main(["matters", "--vault", str(root), "--merge", "lisbon", "--into", "Quiet.md"])
    capsys.readouterr()
    vault = Vault(root)
    assert matters.find(vault, "Lisbon") == "Quiet.md"
    assert "- Lisbon" not in matters.held(lisbon, TODAY, quiet=True)

    matters.record(lisbon, vault, TODAY, [{"name": "Lisbon", "now": "looking at hotels"}], "talked Lisbon")
    assert matters.open_(lisbon, "Lisbon", TODAY)[0] == "Quiet.md"
    assert tasks.note_name(lisbon, "Trips/Lisbon") == "Quiet"
    fm.write(root / "Later.md", {"kind": "hub", "matter": True}, "# Later\n")
    with pytest.raises(SystemExit):
        cli.main(["matters", "--vault", str(root), "--merge", "lisbon", "--into", "Later.md"])
    assert "already been merged" in capsys.readouterr().err

    hubs = {hub["title"]: hub for hub in state.build(lisbon, TODAY)["hubs"]}
    assert hubs["Lisbon"]["phase"] == "fading"
    assert hubs["Quiet"]["now"]["text"] == "looking at hotels"


def test_split_validates_all_ids_before_creating_the_new_matter(lisbon, capsys, monkeypatch):
    monkeypatch.setattr(Config, "today", lambda self: TODAY)
    root = lisbon.vault_path
    linked, *_, unrelated = loops.open_loops(lisbon)
    ask = needs.parse_section(fm.read(root / "CURRENT.md")[1])[0]
    argv = ["matters", "--vault", str(root), "--split", "Trips/Lisbon", "--name", "Flat search", "--json"]
    for ids in (["--tasks", "T-001,T-002"], ["--tasks", "T-001", "--items", unrelated.id]):
        with pytest.raises(SystemExit) as error:
            cli.main(argv + ids)
        assert error.value.code == 1
        assert "linked to Lisbon" in capsys.readouterr().err
        assert not (root / "Flat search.md").exists()
        assert tasks.find(lisbon, "T-001").hub == "Lisbon"

    cli.main(argv + ["--tasks", "T-001", "--items", f"{linked.id},{ask.id}"])

    data, body = fm.read(root / "Flat search.md")
    assert json.loads(capsys.readouterr().out) == {
        "source": "Flat search.md", "id": data["matter_id"],
        "moved": {"tasks": ["T-001"], "items": [linked.id, ask.id]},
    }
    assert re.fullmatch(r"m-[0-9a-f]{8}", data["matter_id"])
    assert matters.state(body, TODAY)["last"]["text"] == "split from Lisbon"
    assert matters.state(fm.read(root / "Trips/Lisbon.md")[1], TODAY)["last"]["text"] == "split off Flat search"
    assert tasks.find(lisbon, "T-001").hub == "Flat search"
    assert [item.hub for item in loops.open_loops(lisbon)[:2]] == ["Flat search.md", "Trips/Lisbon.md"]
    assert needs.parse_section(fm.read(root / "CURRENT.md")[1])[0].hub == "Flat search.md"


@pytest.mark.parametrize("opening", ["record", "owner", "calendar"])
def test_opening_files_still_loose_work_from_an_earlier_sighting(owner, capsys, opening):
    root = owner.vault_path
    register = root / owner.agent("Tasks.md")
    fm.write(register, {}, "# Tasks\n\n" + "\n".join(
        Task(tid, "Prepare the workshop", body, {"state": task_state}).render()
        for tid, body, task_state in (
            ("T-001", "- **Report:** demiurge:first\n", "ready"),
            ("T-002", "- **Report:** demiurge:first\n", "ready"),
            ("T-003", "- **Report:** demiurge:first\n", "ready"),
            ("T-004", "- **Report:** demiurge:other\n", "ready"),
        )))
    about = [{"name": "Woodworking class"}]
    journal.append_entry(owner, {"headline": "Considered a class", "outcome": "progress", "about": about},
                         "cli", AT - timedelta(days=1), session="first")
    assert not (root / "Woodworking class.md").exists()
    assert tasks.find(owner, "T-001").hub is None
    tasks.close(owner, "T-002", TODAY, False, "Already covered")
    tasks.set_fields(owner, "T-003", TODAY, values={"hub": "Lisbon trip"})

    argv = ["matters", "--vault", str(root)]
    if opening == "record":
        talk(owner, "Picked an instructor", [{"name": "woodworking class", "now": "ready to start"}])
    elif opening == "owner":
        cli.main(argv + ["--open", "Woodworking class"])
    else:
        cli.main(argv + ["--soon", "Woodworking class", "--open", "--date", "2026-11-20", "--what", "first class"])
    capsys.readouterr()

    path = root / ("woodworking class.md" if opening == "record" else "Woodworking class.md")
    assert [task.hub for task in tasks.all_tasks(owner)] == [path.stem, None, "Lisbon trip", None]
    assert matters.state(fm.read(path)[1], TODAY)["last"] == {"text": "1 earlier task filed here", "date": TODAY.isoformat()}
    assert "woodworking class" not in json.loads(matters._sightings_path().read_text())


def test_a_loop_that_stayed_loose_is_filed_when_its_matter_can_open(owner):
    root = owner.vault_path
    path = root / "Garden.md"
    fm.write(path, {"kind": "hub", "matter": True, "tier": "private"}, "# Garden\n")
    talk(owner, "Planned the planting", [{"name": "Garden"}], at=AT - timedelta(days=1),
         loops=[{"kind": "when", "text": "Send the planting dates", "due": "2026-11-20"}])
    loop, = loops.open_loops(owner)
    assert not loop.hub
    assert json.loads(matters._sightings_path().read_text())["garden"]["items"] == [loop.id]
    path.rename(root / "Private notes.md")

    talk(owner, "Picked the seeds", [{"name": "Garden"}])

    filed, = loops.open_loops(owner)
    assert filed.id == loop.id and filed.hub == "Garden.md"
    assert matters.state(fm.read(path)[1], TODAY)["last"]["text"] == "1 earlier item filed here"


def test_keep_clears_aside_and_a_later_aside_can_still_fade(owner, capsys):
    root = owner.vault_path
    argv = ["matters", "--vault", str(root)]
    cli.main(argv + ["--aside", "Lisbon trip"])
    capsys.readouterr()
    cli.main(argv + ["--keep", "lisbon trip", "--json"])
    assert json.loads(capsys.readouterr().out)["kept"] is True
    data, body = fm.read(root / "Lisbon trip.md")
    later = TODAY + timedelta(days=60)
    assert data["kept"] is True
    assert "aside" not in matters.state(body, later)
    assert next(hub for hub in state.build(owner, later)["hubs"] if hub["title"] == "Lisbon trip")["phase"] == "current"

    cli.main(argv + ["--aside", "Lisbon trip"])
    assert next(hub for hub in state.build(owner, later)["hubs"] if hub["title"] == "Lisbon trip")["phase"] == "fading"
