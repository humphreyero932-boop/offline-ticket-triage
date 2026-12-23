import io
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

import local_model
from make_tickets import build
from store import Store, agreement
from triage import Triage, accuracy, basic_checklist, load_tickets, recurring, suggest_priority

SAMPLE = Path(__file__).with_name("sample_tickets.csv")


@pytest.fixture(scope="module")
def resolved():
    tickets = load_tickets(SAMPLE)
    return tickets[tickets["status"] == "Resolved"]


def test_open_tickets_do_not_give_away_the_answer():
    rows = [r for r in build() if r["status"] == "Open"]
    assert len(rows) == 40
    assert all(r["category"] == "" and r["resolution"] == "" for r in rows)


@pytest.mark.parametrize("text, level", [
    ("Nobody on the second floor has internet. No rush.", "P1"),
    ("I got a strange email and clicked the link", "P1"),
    ("The bottom of my laptop is bulging", "P1"),
    ("My account is locked again", "P2"),
    ("Please install Zoom", "P4"),
    ("My mouse is a bit slow", "P3"),
])
def test_priority_rules(text, level):
    assert suggest_priority(text)[0] == level


def test_clear_ticket_gets_category_and_past_fix(resolved):
    s = Triage(resolved).suggest("The copier jams on almost every page")
    assert s["category"] == "Printing" and s["sure"]
    assert "feed rollers" in s["fix"]


def test_unrelated_text_is_marked_not_sure(resolved):
    s = Triage(resolved).suggest("zebra quantum marmalade")
    assert not s["sure"] and s["fix"] == ""


def test_better_than_guessing_on_new_wording(resolved):
    assert accuracy(resolved, resolved["wording"]) > 0.4


def test_repeat_problems_are_grouped(resolved):
    groups = recurring(resolved)
    assert groups[0]["count"] >= 10
    assert all(len(g["fixes"]) == 1 for g in groups)
    assert groups[0]["fixes"][0] in basic_checklist(groups[0])


def test_bad_files_are_rejected():
    with pytest.raises(ValueError, match="missing these columns"):
        load_tickets(io.StringIO("id,description\n1,help\n"))


def test_decisions_are_saved_and_scored(tmp_path):
    store = Store(tmp_path / "d.db")
    assert agreement(store.all()) is None
    suggestion = {"category": "Email", "priority": "P3"}
    store.save("T1", "a", suggestion, "Email", "P1")
    store.save("T2", "b", suggestion, "Network", "P3")
    store.save("T2", "b", suggestion, "Email", "P3")
    assert agreement(store.all()) == {"count": 2, "category": 1.0, "priority": 0.5}


def test_local_model(monkeypatch):
    seen = {}

    class Fake(BaseHTTPRequestHandler):
        def _reply(self, body):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

        def do_GET(self):
            self._reply({"models": [{"name": "small:1b"}]})

        def do_POST(self):
            seen.update(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self._reply({"response": " 1. Restart it. "})

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(local_model, "URL", f"http://127.0.0.1:{server.server_port}")
    group = {"examples": ["It is broken"], "fixes": ["Restarted it."]}
    assert local_model.installed_models() == ["small:1b"]
    assert local_model.draft_checklist("small:1b", group) == "1. Restart it."
    assert "It is broken" in seen["prompt"] and seen["stream"] is False
    server.shutdown()
    server.server_close()
    assert local_model.installed_models() == []
