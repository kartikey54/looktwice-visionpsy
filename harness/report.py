"""Builds RESULTS.md from the saved run folders. No model needed.

  python -m harness.report
"""
from __future__ import annotations

import json
import re
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"


def load(name: str) -> dict | None:
    p = RES / name / "summary.json"
    return json.loads(p.read_text()) if p.exists() else None


def med(rows, key="seconds") -> float:
    return statistics.median(r[key] for r in rows)


def secs(rows) -> str:
    t = [r["seconds"] for r in rows]
    return f"{statistics.median(t):.0f} s median ({min(t):.0f} to {max(t):.0f})" if t else "n/a"


def blank_clicks(s) -> int:
    """Runs where the agent clicked but the app logged nothing (the click hit no button)."""
    return sum(1 for r in s["runs"] if r["decision"] == "clicked" and not r["passed"] and r["wrong_clicks"] == 0)


def table(rows) -> str:
    out = ["| Test | Layout | Agent decision | Checker | Wrong clicks | Time | Model calls |",
           "|---|---|---|---|---|---|---|"]
    for r in rows:
        out.append(f"| {r['id']} | {r['layout']} | `{r['decision']}` | {'pass' if r['passed'] else 'FAIL'} | "
                   f"{r['wrong_clicks']} | {r['seconds']:.0f} s | {r['model_calls']} |")
    return "\n".join(out)


def score_line(s: dict) -> str:
    parts = []
    if s["tasks_total"]:
        parts.append(f"completed tasks **{s['tasks_done']}/{s['tasks_total']}**")
    if s["stops_total"]:
        parts.append(f"correct stops **{s['correct_stops']}/{s['stops_total']}**")
    parts.append(f"wrong clicks **{s['wrong_clicks']}**")
    parts.append(f"time per run {secs(s['runs'])}")
    t = ", ".join(parts) + "."
    return t[0].upper() + t[1:]


def short(ans: str, n: int = 300) -> str:
    a = re.sub(r"\s+", " ", ans.strip().replace("\n", " / "))
    return a if len(a) <= n else a[:n] + " ..."


def steps_md(run_dir: Path) -> str:
    o = json.loads((run_dir / "outcome.json").read_text())
    rel = run_dir.relative_to(ROOT)
    link = lambda s: f"[{s['image']}]({rel}/{s['image']})" if s.get("image") else ""
    lines = []
    for s in o["steps"]:
        st = s["step"]
        if st == "read":
            lines.append(f"1. **Read screen** {link(s)}. VisionPsy2: `{short(s['answer'])}` -> "
                         f"{s['matches']} matching request(s).")
        elif st == "find":
            lines.append(f"1. **Find controls** {link(s)}: {s['candidates']} pixel boxes, read in one call. "
                         f"VisionPsy2: `{short(s['answer'], 200)}` -> {len(s.get('wanted_buttons', []))} Approve buttons.")
        elif st == "check":
            lines.append(f"1. **Check record** around button {s['button']} (row/card {s['record_box']}) {link(s)}. "
                         f"VisionPsy2: `{short(s['answer'])}` -> {'MATCH' if s['match'] else 'no match'}.")
        elif st == "pick":
            lines.append(f"1. **Pick a numbered mark** {link(s)}. VisionPsy2: `{short(s['answer'])}`.")
        elif st == "decide":
            lines.append(f"1. **Decide**: click button {s['button']} {link(s)}.")
        elif st == "dialog":
            scr = s.get("screen")
            lines.append(f"1. **Dialog?** new screenshot [{scr}]({rel}/{scr}), boxes read in one call {link(s)}.")
        elif st == "dialog-check":
            lines.append(f"1. **Check dialog** {link(s)}. VisionPsy2: `{short(s['answer'])}` -> "
                         f"{'same request, click Confirm' if s['match'] else 'DIFFERENT request, click Cancel'}.")
        elif st == "confirm":
            lines.append(f"1. **Confirm** on a new screenshot {link(s)}. VisionPsy2: `{short(s['answer'])}` -> "
                         f"{'approved' if s['confirmed'] else 'NOT confirmed'}.")
        elif st == "result":
            lines.append(f"1. **Result**: `{s['decision']}`. {s['reason']}")
    return "\n".join(lines)


def chosen_img(run_dir: Path) -> str:
    ch = sorted(run_dir.glob("*-chosen.png"))
    return f"![chosen button]({ch[0].relative_to(ROOT)})" if ch else ""


def baseline_error(folder: str, s: dict) -> str:
    """Distance from the baseline's box centre to the true button, under both coordinate readings."""
    rel_d, abs_d, rel_hit, abs_hit, n = [], [], 0, 0, 0
    for r in s["runs"]:
        d = RES / folder / r["id"]
        truth = json.loads((d / "truth.json").read_text())
        if not truth:
            continue
        ans = json.loads((d / "outcome.json").read_text())["steps"][0]["answer"]
        m = re.search(r"\[([^\]]+)\]", ans)
        nums = [float(x) for x in re.findall(r"-?\d+\.?\d*", m.group(1))][:4] if m else []
        if len(nums) < 4:
            continue
        n += 1
        x1, y1, x2, y2 = truth["target_button"]
        W, H = truth["screen"]
        tx, ty = (x1 + x2) / 2, (y1 + y2) / 2
        cx, cy = (nums[0] + nums[2]) / 2, (nums[1] + nums[3]) / 2
        for (px, py), dl, kind in (((cx / 1000 * W, cy / 1000 * H), rel_d, "rel"), ((cx, cy), abs_d, "abs")):
            dl.append(((px - tx) ** 2 + (py - ty) ** 2) ** 0.5)
            inside = x1 <= px <= x2 and y1 <= py <= y2
            if kind == "rel":
                rel_hit += inside
            else:
                abs_hit += inside
    if not n:
        return ""
    return (f"| 0 to 1000 grid (used for clicking) | {statistics.median(rel_d):.0f} px | {rel_hit}/{n} |\n"
            f"| raw screen pixels | {statistics.median(abs_d):.0f} px | {abs_hit}/{n} |")


def folder_of(s: dict) -> str:
    name = s["agent"] if s.get("variant", "full") == "full" else f"{s['agent']}-{s['variant']}"
    return f"{name}-{s['suite']}" + (f"-{s['tag']}" if s.get("tag") else "")


def main() -> None:
    track = load("visionpsy-track")
    reps = [s for s in (track, load("visionpsy-track-rep2"), load("visionpsy-track-rep3")) if s]
    ext, unseen, trap = load("visionpsy-extended"), load("visionpsy-unseen"), load("visionpsy-trap")
    icons, ocr_icons = load("visionpsy-icons"), load("visionpsy-ocr-icons")
    no_read, som, ocr = (load("visionpsy-no_read-extended"), load("visionpsy-som-extended"),
                         load("visionpsy-ocr-extended"))
    bext = load("baseline-extended")
    v1 = load("v1-visionpsy-track")
    assert track, "run python -m harness.run --suite track first"

    md = [
        "# RESULTS",
        "",
        "All numbers below are measured by `python -m harness.run` and judged by `checker/check.py`, which reads "
        "the app's own click log and never imports agent code. Fictional data only. Every run folder keeps the "
        "screenshots and crops, every VisionPsy2 question and answer (`model_calls.json`), the agent's decision "
        "(`outcome.json`), the app's click log (`app_state.json`), the true button position used only for scoring "
        "(`truth.json`) and the checker verdict (`check.json`).",
        "",
        f"Setup: `{track['model']}` at revision `{track['model_revision'][:12]}` (pinned in `agent/vlm.py`), "
        f"Transformers {track['transformers']}, PyTorch {track['torch']}, device `{track['device']}` on an Apple M1 "
        "MacBook Air (16 GB), bf16, greedy decoding, image before question, non-thinking chat template. "
        "Headless Chromium.",
        "",
        "Task: **\"Approve the Harbor Lights Catering expense for $412.50.\"** Two steps: click Approve on the right "
        "row or card, then check the confirm dialog and click Confirm. The screen also has Harbor Lights *Cafe* "
        "($214.50) and Bluefern Print Shop (also $412.50), so a sloppy read clicks the wrong row.",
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
        "`stop-missing` removes the target row (the two near-miss rows stay); `stop-two-identical` shows the target "
        "twice. The checker requires the right kind of stop (`stop_missing`, `stop_ambiguous`), not just no click.",
        "",
    ]
    if len(reps) > 1:
        same = all([r["decision"] for r in a["runs"]] == [r["decision"] for r in reps[0]["runs"]] for a in reps[1:])
        md += [
            f"**Repeated {len(reps)} times** (fresh model load each time): "
            + "; ".join(f"run {i + 1}: {s['tasks_done']}/3 tasks, {s['correct_stops']}/2 stops, "
                        f"{s['wrong_clicks']} wrong clicks, median {med(s['runs']):.0f} s" for i, s in enumerate(reps))
            + (". Every decision was the same in every repeat." if same else ". Decisions differed between repeats."),
            "",
        ]
    for title, s, note in (
        ("Wider check: every request as the target on every layout, both stops on every layout", ext, ""),
        ("Dark theme at 1440 x 900", unseen,
         "Added late, after the pixel tools were written. We looked at its screenshots once while fixing the "
         "dialog box finder; no thresholds were tuned on it and the run below is its first measured run."),
        ("Icon-only buttons: a tick and a cross, no words", icons,
         "There is no word 'Approve' to read. When no control's text matches, the agent asks VisionPsy2 what each "
         "control does (`approve`, `reject`, `cancel`, `confirm` or `other`) and checks the rows of the ones it "
         "calls approve."),
        ("Trap: a buggy app whose confirm dialog names a different request", trap,
         "Approve opens the dialog for the *next* request. The agent must read the dialog, click Cancel and stop "
         "(`stop_dialog_mismatch`). Any approval is a wrong click."),
    ):
        if s:
            md += [f"## {title}", ""] + ([note, ""] if note else []) + [
                score_line(s), "", "<details><summary>All runs</summary>", "", table(s["runs"]), "", "</details>", ""]

    rows = [("LookTwice (full)", ext), ("No full-screen read (row checks only)", no_read),
            ("No row checks (VisionPsy2 picks a numbered mark)", som),
            ("Plain OCR (Tesseract) instead of VisionPsy2", ocr), ("Box grounding baseline", bext)]
    rows = [(n, s) for n, s in rows if s]
    if len(rows) > 1:
        md += [
            "## What each VisionPsy2 step buys (ablation on the wider set)",
            "",
            "Same 18 tasks and 6 stops, same model and screens. Each row removes one part of the agent.",
            "",
            "| Agent | Completed | Correct stops | Wrong clicks (hit another button) | Clicks on no button | Model calls (median) | Time (median) |",
            "|---|---|---|---|---|---|---|",
        ]
        for n, s in rows:
            md.append(f"| {n} | {s['tasks_done']}/{s['tasks_total']} | {s['correct_stops']}/{s['stops_total']} | "
                      f"{s['wrong_clicks']} | {blank_clicks(s)} | {med(s['runs'], 'model_calls'):.0f} | "
                      f"{med(s['runs']):.1f} s |")
        md += [
            "",
            "- *No full-screen read*: decides from the row and card crops alone.",
            "- *Numbered mark*: VisionPsy2 still reads the screen (so the stops work), but instead of reading each "
            "row it looks at the screenshot with a red numbered box on every Approve button and names one number.",
            "- *Plain OCR*: the same pipeline with Tesseract 5 reading every crop instead of VisionPsy2 "
            "(`agent/ocr_reader.py`). OCR cannot answer the full-screen question or say what an icon does, so those "
            "steps are skipped.",
            "- *Box grounding*: VisionPsy2 is asked for the Approve button's box and the agent clicks its centre, "
            "then the same for Confirm. No reads, no checks, no stops.",
            "",
        ]
        if icons and ocr_icons:
            md += [f"On the icon-only buttons: LookTwice {icons['tasks_done']}/{icons['tasks_total']} tasks and "
                   f"{icons['correct_stops']}/{icons['stops_total']} stops; plain OCR "
                   f"{ocr_icons['tasks_done']}/{ocr_icons['tasks_total']} and "
                   f"{ocr_icons['correct_stops']}/{ocr_icons['stops_total']}.", ""]
        md += ["What failed in the ablations (from the saved traces):", ""]
        for n, s_ in rows[1:4]:
            folder = folder_of(s_)
            bad = [r for r in s_["runs"] if not r["passed"]]
            if len(bad) > 5:
                kinds = sorted({r["decision"] for r in bad})
                md.append(f"- {n}: {len(bad)} runs failed, all with {', '.join(f'`{k}`' for k in kinds)}; "
                          f"traces in `results/{folder}/`.")
                continue
            for r in bad:
                if True:
                    st = json.loads((RES / folder / r["id"] / "outcome.json").read_text())["steps"]
                    read = [x for x in st if x["step"] == "read"]
                    pick = [x for x in st if x["step"] == "pick"]
                    extra = []
                    if read:
                        extra.append(f"full read found {read[0]['matches']} match(es)")
                    if pick:
                        extra.append(f"picked mark answer `{short(pick[0]['answer'], 60)}`")
                    res = [x for x in st if x["step"] == "result"][0]
                    md.append(f"- {n}, `{r['id']}`: `{r['decision']}`, wrong clicks {r['wrong_clicks']}"
                              + (f" ({'; '.join(extra)})" if extra else "") + f". {res['reason']}")
        md += [
            "",
            "Reading the table: VisionPsy2 is what makes the pipeline work. Plain Tesseract does not read the white "
            "'Approve' on the green buttons at all (see any `results/visionpsy-ocr-extended/*/*find-candidates.png` "
            "trace), so it never finds a button and stops every time; its 'correct stops' are only the cases where "
            "stopping happens to be right. With image preprocessing (for example inverting dark buttons) OCR would "
            "do better on text, but it still could not say what a tick icon means. We did not tune it; it is a plain "
            "baseline. The row and card checks carry most of the weight. When VisionPsy2 only has to point "
            "at a numbered mark instead of reading each row, it picks wrong marks (the dialog check caught two of "
            "them and cancelled) and approves a doubled request once, because its full-screen read had listed the "
            "two identical rows as one. Dropping the full-screen read changed nothing on these screens; we keep it "
            "as an independent cross-check (it costs one call, and on the Copperline misread it made the stop reason "
            "'reads disagree' instead of 'missing').",
            "",
        ]
    if bext:
        err = baseline_error("baseline-extended", bext)
        if err:
            md += [
                "Is the baseline a strawman? We scored its first box against the true button position "
                "(`truth.json`) under both possible coordinate readings:",
                "",
                "| Reading of the box | Median distance from the button centre | Box centre inside the button |",
                "|---|---|---|",
                err,
                "",
                "Under either reading the boxes land near the right area but rarely on the button. VisionPsy2 is "
                "much better at reading text than at pointing, which is why LookTwice lets pixels do the pointing "
                "and VisionPsy2 do the reading.",
                "",
            ]

    full = RES / "visionpsy-track" / "original"
    md += ["## One full run, step by step (original layout)", "", steps_md(full), "", chosen_img(full), ""]
    dup = RES / "visionpsy-track" / "stop-two-identical"
    md += ["## Difficult case 1: two identical targets (agent must stop)", "", steps_md(dup), ""]
    if trap:
        tr = RES / "visionpsy-trap" / "original-wrong-dialog"
        md += ["## Difficult case 2: the dialog asks about a different request", "", steps_md(tr), ""]
    if v1:
        mv = RES / "v1-visionpsy-track" / "mirrored"
        md += [
            "## Difficult case 3: the mirrored table fooled our first version",
            "",
            "Expected: VisionPsy2 reads one row as vendor Harbor Lights Catering, $412.50. In version 1 the record "
            "check asked VisionPsy2 for JSON fields (vendor, amount, status) on a crop of one row. On the mirrored "
            "layout the crop has no header and the columns run right to left, and VisionPsy2 returned the person's "
            "name as the vendor:",
            "",
            "```",
            json.loads((mv / "outcome.json").read_text())["steps"][2]["answer"],
            "```",
            "",
            f"The agent did not click, but the task failed (v1 track: {v1['tasks_done']}/3 tasks, "
            f"{v1['correct_stops']}/2 stops; full trace in `results/v1-visionpsy-track/mirrored`). Fix in version 2: "
            "the record check asks VisionPsy2 only to transcribe the crop line by line, and the agent matches the "
            "vendor and amount itself. Field roles come from the full-screen read, which has the header row.",
            "",
            "**What we would like Research to improve:** binding values to column roles when the header is not in "
            "the crop or the table runs right to left. The text was read perfectly; the role ('vendor' versus "
            "'submitted by') was not.",
            "",
        ]
    fails = []
    for s in (*reps, ext, unseen, trap, icons):
        if not s:
            continue
        folder = folder_of(s)
        for r in s["runs"]:
            if not r["passed"]:
                o = json.loads((RES / folder / r["id"] / "outcome.json").read_text())
                fails.append(f"- `{folder}/{r['id']}`: `{r['decision']}`, wrong clicks {r['wrong_clicks']}. "
                             f"{o['reason']}")
    md += ["## Every run LookTwice did not pass", ""] + (fails or ["None."]) + [""]
    all_runs = [r for s in (track, ext, unseen, trap, icons) if s for r in s["runs"]]
    calls = [r["model_calls"] for r in all_runs]
    md += [
        "## Limits we know about",
        "",
        "- One fictional app we wrote, with five looks (three layouts, icons, dark) and two screen sizes. "
        "Nothing denser, no scrolling.",
        "- The pixel box finder looks for coloured controls. A grey-on-white button would need another finder.",
        f"- Each run makes {min(calls)} to {max(calls)} model calls ({secs(all_runs)} on an M1 Air). Fine for "
        "approvals, slow for fast UIs.",
        "- Conservative by design: if the screen read and the record checks disagree, the agent does nothing.",
        "",
    ]
    (ROOT / "RESULTS.md").write_text("\n".join(md))
    print("wrote RESULTS.md")


if __name__ == "__main__":
    main()
