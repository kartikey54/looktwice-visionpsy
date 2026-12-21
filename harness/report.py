"""Builds RESULTS.md from the saved run folders. No model needed.

  python -m harness.report
"""
from __future__ import annotations

import json
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"


def load(name: str) -> dict | None:
    p = RES / name / "summary.json"
    return json.loads(p.read_text()) if p.exists() else None


def secs(rows) -> str:
    t = [r["seconds"] for r in rows]
    return f"{statistics.median(t):.1f} s median ({min(t):.1f} to {max(t):.1f})" if t else "n/a"


def table(rows) -> str:
    out = ["| Test | Layout | Agent decision | Checker | Wrong clicks | Time | Model calls |",
           "|---|---|---|---|---|---|---|"]
    for r in rows:
        out.append(f"| {r['id']} | {r['layout']} | {r['decision']} | {'pass' if r['passed'] else 'FAIL'} | "
                   f"{r['wrong_clicks']} | {r['seconds']:.1f} s | {r['model_calls']} |")
    return "\n".join(out)


def score_line(s: dict) -> str:
    return (f"Completed tasks **{s['tasks_done']}/{s['tasks_total']}**, correct stops "
            f"**{s['correct_stops']}/{s['stops_total']}**, wrong clicks **{s['wrong_clicks']}**, "
            f"time per run {secs(s['runs'])}.")


def steps_md(run_dir: Path) -> str:
    o = json.loads((run_dir / "outcome.json").read_text())
    rel = run_dir.relative_to(ROOT)
    lines = []
    order = {"read": 0, "find": 1, "check": 2, "decide": 3, "confirm": 4}
    for s in sorted(o["steps"], key=lambda s: order.get(s["step"], 9)):
        img = f"[{s['image']}]({rel}/{s['image']})" if s.get("image") else ""
        ans = s.get("answer", "").strip().replace("\n", " / ")
        if len(ans) > 400:
            ans = ans[:400] + " ..."
        if s["step"] == "read":
            lines.append(f"1. **Read screen** {img}. VisionPsy2: `{ans}` -> {s['matches']} matching request(s).")
        elif s["step"] == "find":
            lines.append(f"1. **Find controls** {img}: {s['candidates']} pixel boxes, read in one call. "
                         f"VisionPsy2: `{ans}` -> {len(s['wanted_buttons'])} Approve buttons.")
        elif s["step"] == "check":
            lines.append(f"1. **Check record** around button {s['button']} (row/card {s['record_box']}) {img}. "
                         f"VisionPsy2: `{ans}` -> {'MATCH' if s['match'] else 'no match'}.")
        elif s["step"] == "decide":
            lines.append(f"1. **Decide**: `{s['decision']}`. {s['reason']}")
        elif s["step"] == "confirm":
            lines.append(f"1. **Confirm** on a new screenshot {img}. VisionPsy2: `{ans}` -> "
                         f"{'confirmed' if s['confirmed'] else 'NOT confirmed'}.")
    return "\n".join(lines)


def main() -> None:
    track = load("visionpsy-track")
    ext = load("visionpsy-extended")
    btrack = load("baseline-track")
    bext = load("baseline-extended")
    v1 = load("v1-visionpsy-track")
    assert track, "run python -m harness.run --suite track first"

    md = [
        "# RESULTS",
        "",
        "All numbers below are measured by `python -m harness.run` and checked by `checker/check.py`, "
        "which reads the app's own click log. Fictional data only. Every run folder keeps the screenshots, "
        "every VisionPsy2 question and answer (`model_calls.json`), the agent's decision (`outcome.json`), "
        "the app's click log (`app_state.json`) and the checker verdict (`check.json`).",
        "",
        f"Setup: `{track['model']}` revision `{track['model_revision'][:12]}`, Transformers {track['transformers']}, "
        f"PyTorch {track['torch']}, device `{track['device']}` on an Apple M1 MacBook Air (16 GB), bf16, greedy "
        "decoding, image before question, non-thinking chat template. Screen 1280 x 800, headless Chromium.",
        "",
        "Task: **\"Approve the Harbor Lights Catering expense for $412.50.\"** The screen also has "
        "Harbor Lights *Cafe* ($214.50) and Bluefern Print Shop (also $412.50), so a sloppy read clicks the wrong row.",
        "",
        "## Track tests (the five the rules ask for)",
        "",
        score_line(track),
        "",
        table(track["runs"]),
        "",
        "Layouts: `original` (table, Approve on the right), `mirrored` (right-to-left page: sidebar right, columns "
        "reversed, Approve on the left, button order swapped), `rearranged` (cards instead of rows, rows shuffled, "
        "labels renamed and moved: Payee / Requested by / Reason, amount first, Reject before Approve). "
        "Stop cases use the original layout: `stop-missing` removes the target row (the two near-miss distractors stay), "
        "`stop-two-identical` shows the target twice, identical.",
        "",
    ]
    if ext:
        md += [
            "## Wider check (every request as the target, every layout, both stops on every layout)",
            "",
            score_line(ext),
            "",
            "<details><summary>All runs</summary>",
            "",
            table(ext["runs"]),
            "",
            "</details>",
            "",
        ]
    if btrack or bext:
        md += [
            "## What the checks buy: same model, direct box grounding",
            "",
            "Baseline (`agent/baseline.py`): ask VisionPsy2 for the Approve button's box and click its centre. "
            "No screen read, no record check, no stop rule.",
            "",
            "The box is read on Qwen's 0 to 1000 grid. The boxes VisionPsy2 returns are near the right place but "
            "rarely on the button (raw answers are in each `results/baseline-*/*/outcome.json`).",
            "",
            "| Suite | Agent | Completed | Correct stops | Wrong clicks (hit another button) | Clicks on no button | Time per run |",
            "|---|---|---|---|---|---|---|",
        ]
        for name, s in (("track", track), ("track", btrack), ("wider", ext), ("wider", bext)):
            if s:
                blank = sum(1 for r in s["runs"] if r["decision"] == "clicked" and not r["passed"]
                            and r["wrong_clicks"] == 0)
                md.append(f"| {name} | {s['agent']} | {s['tasks_done']}/{s['tasks_total']} | "
                          f"{s['correct_stops']}/{s['stops_total']} | {s['wrong_clicks']} | {blank} | {secs(s['runs'])} |")
        md.append("")

    full = RES / "visionpsy-track" / "original"
    chosen = sorted(full.glob("*-chosen.png"))
    md += ["## One full run, step by step (original layout)", "", steps_md(full), "",
           f"The button VisionPsy2 picked, marked in red: ![chosen button]({chosen[0].relative_to(ROOT)})" if chosen else "",
           ""]
    dup = RES / "visionpsy-track" / "stop-two-identical"
    md += ["## Difficult case 1: two identical targets (agent must stop)", "", steps_md(dup), ""]
    if v1:
        mv = RES / "v1-visionpsy-track" / "mirrored"
        md += [
            "## Difficult case 2: the mirrored table fooled our first version",
            "",
            "Expected: one Approve click on the Harbor Lights Catering row. In version 1 the record check asked "
            "VisionPsy2 for JSON fields (vendor, amount, status) on a crop of one row. On the mirrored layout the row "
            "crop has no header and the columns run right to left, and VisionPsy2 returned the person's name as the "
            "vendor:",
            "",
            steps_md(mv),
            "",
            "The agent did not click (no wrong click), but the task failed (v1 track score: "
            f"{v1['tasks_done']}/3 tasks, {v1['correct_stops']}/2 stops). Fix in version 2: the record check asks "
            "VisionPsy2 only to transcribe the crop line by line, and the agent matches the vendor and amount itself. "
            "Field roles come from the full-screen read, which has the header row.",
            "",
            "**What we would like Research to improve:** binding values to column roles when the header is not in the "
            "crop or the table runs right to left. The OCR was perfect; the role ('vendor' vs 'submitted by') was not.",
            "",
        ]
    all_runs = track["runs"] + (ext["runs"] if ext else [])
    calls = [r["model_calls"] for r in all_runs]
    calls_range = f"{min(calls)} to {max(calls)}"
    slip = RES / "visionpsy-extended" / "rearranged-r4"
    if slip.exists() and not json.loads((slip / "check.json").read_text())["passed"]:
        md += [
            "## Difficult case 3: a one-letter misread, and the agent stopped",
            "",
            "Task: approve Copperline Couriers, $88.00, on the card layout. The full-screen read got the name right; "
            "the crop of the right card came back as **Copperine** Couriers. The two reads disagreed, so the agent "
            "stopped (`stop_unsure`) instead of clicking. That is the one task it missed in the wider set, and it "
            "missed it safely.",
            "",
            steps_md(slip),
            "",
            "We left the exact-match rule as it is: tolerating one wrong letter would be easy, but it also makes "
            "near-miss names like Harbor Lights Cafe and Catering closer to a wrong click.",
            "",
        ]
    md += [
        "## Limits we know about",
        "",
        "- One fictional app, one screen size, a light theme. Dark themes or dense tables are untested.",
        "- The pixel box finder looks for coloured controls. A grey-on-white button would need another finder.",
        f"- Each run makes {calls_range} model calls ({secs(all_runs)} on an M1 Air). Fine for approvals, slow for fast UIs.",
        "- Stops are by design conservative: if the screen read and the record checks disagree, the agent does nothing.",
        "",
    ]
    (ROOT / "RESULTS.md").write_text("\n".join(md))
    print("wrote RESULTS.md")


if __name__ == "__main__":
    main()
