import threading
import time

from brain import cli
from conftest import git


def test_a_commit_waits_for_an_index_another_git_holds(repo):
    root, _ = repo
    work = root.parent
    (root / "note.md").write_text("held\n")
    lock = work / ".git" / "index.lock"
    lock.write_text("")
    threading.Timer(0.6, lock.unlink).start()
    started = time.monotonic()
    sha = cli.commit(root, "note while another git held the index", [str(root / "note.md")])
    assert sha and time.monotonic() - started >= 0.5
    assert git(work, "log", "-1", "--format=%s") == "note while another git held the index"

