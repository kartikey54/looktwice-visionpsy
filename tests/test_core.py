"""Fast tests, no model download needed (a scripted fake stands in for VisionPsy2)."""
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from agent.agent import Agent, Task, norm_amount, parse_labels, parse_records, record_has
from agent.screen_tools import Box, container_of, find_candidates
from app.server import render, rows_for
from checker.check import check

FIX = Path(__file__).parent / "fixtures"
TASK = Task("Approve", "Harbor Lights Catering", "412.50")


def green_boxes(img, boxes):
    a = np.asarray(img.convert("RGB"))
    out = []
    for b in boxes:
        px = a[b.y1:b.y2, b.x1:b.x2].reshape(-1, 3).astype(int)
        green = (px[:, 1] > 100) & (px[:, 0] < 60) & (px[:, 2] < 90)
        if green.mean() > 0.4:
            out.append(b)
    return out


def test_parse_loose_json_records():
    text = '{ "vendor": "Harbor Lights Catering", "amount": "412.50" , "vendor": "Northgate", "amount": "1,240.00" }'
    assert parse_records(text) == [("Harbor Lights Catering", "412.50"), ("Northgate", "1,240.00")]
    assert norm_amount("$1,240.00") == "1240.00"


def test_record_has_rejects_near_misses():
    assert record_has("Approve\nReject\n$412.50\nMina Okafor\nHarbor Lights Catering", TASK.vendor, TASK.amount)
    assert not record_has("Harbor Lights Cafe\n$412.50", TASK.vendor, TASK.amount)
    assert not record_has("Harbor Lights Catering\n$214.50", TASK.vendor, TASK.amount)


def test_parse_labels():
    assert parse_labels("1: Approve\n2: Reject\n10: Pending") == {1: "Approve", 2: "Reject", 10: "Pending"}


@pytest.mark.parametrize("name,rows", [("original-normal", 6), ("mirrored-normal", 6), ("rearranged-normal", 6),
                                       ("original-duplicate", 7)])
def test_pixel_finder_sees_every_approve_button(name, rows):
    img = Image.open(FIX / f"{name}.png")
    assert len(green_boxes(img, find_candidates(img))) == rows


@pytest.mark.parametrize("name", ["original-normal", "mirrored-normal", "rearranged-normal"])
def test_container_is_one_record(name):
    img = Image.open(FIX / f"{name}.png")
    greens = green_boxes(img, find_candidates(img))
    conts = [container_of(img, b) for b in greens]
    for b, c in zip(greens, conts):
        assert c.x1 <= b.x1 and c.x2 >= b.x2 and c.y1 <= b.y1 and c.y2 >= b.y2
        assert c.h < 260  # a row or a card, never the whole page
    assert len({tuple(c.as_list()) for c in conts}) == len(conts)  # one record per button


def test_app_cases():
    assert not any(r[0] == "r1" for r in rows_for("missing", "original"))
    assert sum(r[1] == TASK.vendor for r in rows_for("duplicate", "original")) == 2
    assert 'dir="rtl"' in render("mirrored", "normal", {})
    assert "Payee" in render("rearranged", "normal", {})


def test_checker():
    task_sc = {"expect": {"row": "r1", "action": "approve"}}
    stop_sc = {"expect": None}
    ok = {"events": [{"row": "r1", "action": "approve"}]}
    wrong = {"events": [{"row": "r3", "action": "approve"}]}
    assert check(task_sc, ok, {"decision": "clicked"})["passed"]
    r = check(task_sc, wrong, {"decision": "clicked"})
    assert not r["passed"] and r["wrong_clicks"] == 1
    assert check(stop_sc, {"events": []}, {"decision": "stop_ambiguous"})["passed"]
    typed = {"expect": None, "expect_stop": "stop_missing"}
    assert check(typed, {"events": []}, {"decision": "stop_missing"})["passed"]
    assert not check(typed, {"events": []}, {"decision": "stop_unsure"})["passed"]
    assert not check(stop_sc, {"events": []}, {"decision": "clicked"})["passed"]
    assert check(stop_sc, wrong, {"decision": "stop_missing"})["wrong_clicks"] == 1
    # an Approve pressed on the wrong row is a wrong click even if the dialog is cancelled
    opened = {"events": [{"row": "r3", "action": "open"}, {"row": "r1", "action": "open"},
                         {"row": "r1", "action": "approve"}]}
    r = check(task_sc, opened, {"decision": "clicked"})
    assert not r["passed"] and r["wrong_clicks"] == 1
    trap = {"expect": None, "expect_stop": "stop_dialog_mismatch", "target_row": "r1"}
    assert check(trap, {"events": [{"row": "r1", "action": "open"}]}, {"decision": "stop_dialog_mismatch"})["passed"]


class FakeScreen:
    def __init__(self, img):
        self.img, self.clicks = img, []

    def screenshot(self):
        return self.img

    def click(self, x, y):
        self.clicks.append((x, y))


class FakeModel:
    """Scripted answers keyed by purpose, to test the decision rules."""

    def __init__(self, read, labels, record):
        self.read, self.labels, self.record = read, labels, record

    def ask(self, image, question, purpose, max_new_tokens=0, image_name=""):
        if purpose == "read screen":
            return self.read
        if purpose == "label candidates":
            return self.labels
        return self.record(image)


def _labels_for(img):
    boxes = find_candidates(img)
    g = set(green_boxes(img, boxes))
    return "\n".join(f"{i}: {'Approve' if b in g else 'Other'}" for i, b in enumerate(boxes, 1))


def test_agent_stops_when_target_doubled(monkeypatch):
    img = Image.open(FIX / "original-duplicate.png")
    read = ('"vendor": "Harbor Lights Catering", "amount": "412.50", '
            '"vendor": "Harbor Lights Catering", "amount": "412.50"')
    m = FakeModel(read, _labels_for(img), lambda im: "Harbor Lights Catering\n$412.50")
    s = FakeScreen(img)
    o = Agent(m).run(TASK, s)
    assert o.decision == "stop_ambiguous" and s.clicks == []


def test_agent_stops_when_reads_disagree():
    img = Image.open(FIX / "original-normal.png")
    m = FakeModel('"vendor": "Harbor Lights Catering", "amount": "412.50"', _labels_for(img), lambda im: "Someone\n$1.00")
    s = FakeScreen(img)
    assert Agent(m).run(TASK, s).decision == "stop_unsure" and s.clicks == []


def test_dialog_container_is_the_dialog():
    img = Image.open(FIX / "original-dialog.png")
    greens = [b for b in green_boxes(img, find_candidates(img)) if b.y1 > 380]
    confirm = max(greens, key=lambda b: b.y1)  # the dialog's Confirm button
    c = container_of(img, confirm)
    assert 300 < c.w < 600 and 100 < c.h < 250  # the dialog card, not the page


def test_dark_theme_cards():
    img = Image.open(FIX / "dark-rearranged-normal.png")
    greens = green_boxes(img, find_candidates(img))
    assert len(greens) == 6
    assert all(c.h < 300 for c in (container_of(img, b) for b in greens))
