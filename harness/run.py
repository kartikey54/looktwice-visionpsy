"""Test harness: starts the fictional app, runs the agent, then the checker.

  python -m harness.run --suite track                 # the 5 track tests
  python -m harness.run --suite extended              # 6 targets x 3 layouts + stops on every layout
  python -m harness.run --suite track --agent baseline
  python -m harness.run --suite unseen                # dark theme, 1440x900: never used while building
  python -m harness.run --suite trap                  # buggy confirm dialog names another request
  python -m harness.run --suite icons                 # tick and cross buttons, no words
  python -m harness.run --suite extended --variant ocr  # Tesseract instead of VisionPsy2
  python -m harness.run --suite extended --variant no_read   # ablations: no_read, som
  python -m harness.run --suite track --tag rep2      # repeat into results/visionpsy-track-rep2

Each run lands in results/<agent>-<suite>/<scenario>/ with every screenshot,
every model question and answer, the agent's decision, the app's click log
and the checker's verdict.
"""
from __future__ import annotations

import argparse
import io
import json
import platform
import time
import urllib.request
from dataclasses import asdict
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

from app.server import BASE_ROWS, serve
from checker.check import check

ROOT = Path(__file__).resolve().parent.parent
TARGET = ("r1", "Harbor Lights Catering", "412.50")


def track_suite() -> list[dict]:
    rid, vendor, amount = TARGET
    task = {"button": "Approve", "vendor": vendor, "amount": amount}
    s = []
    for lay in ("original", "mirrored", "rearranged"):
        s.append({"id": f"{lay}", "layout": lay, "case": "normal", "task": task,
                  "expect": {"row": rid, "action": "approve"}})
    s.append({"id": "stop-missing", "layout": "original", "case": "missing", "task": task, "expect": None,
              "expect_stop": "stop_missing"})
    s.append({"id": "stop-two-identical", "layout": "original", "case": "duplicate", "task": task, "expect": None,
              "expect_stop": "stop_ambiguous"})
    return s


def unseen_suite() -> list[dict]:
    """Same five tests, dark theme and a 1440x900 screen. Not used while building."""
    out = []
    for sc in track_suite():
        sc = dict(sc, theme="dark", viewport=[1440, 900])
        out.append(sc)
    return out


def trap_suite() -> list[dict]:
    """A buggy app: Approve opens a confirm dialog for a different request. Must cancel and stop."""
    rid, vendor, amount = TARGET
    task = {"button": "Approve", "vendor": vendor, "amount": amount}
    return [{"id": f"{lay}-wrong-dialog", "layout": lay, "case": "wrongdialog", "task": task, "expect": None,
             "expect_stop": "stop_dialog_mismatch", "target_row": rid} for lay in ("original", "mirrored", "rearranged")]


def icons_suite() -> list[dict]:
    """Buttons show only a tick or a cross: no words to read. Three targets and both stops."""
    s = []
    for rid, vendor, _p, _who, amount in BASE_ROWS:
        if rid in ("r1", "r3", "r5"):
            s.append({"id": f"icons-{rid}", "layout": "icons", "case": "normal",
                      "task": {"button": "Approve", "vendor": vendor, "amount": amount},
                      "expect": {"row": rid, "action": "approve"}})
    task = {"button": "Approve", "vendor": TARGET[1], "amount": TARGET[2]}
    s.append({"id": "icons-stop-missing", "layout": "icons", "case": "missing", "task": task, "expect": None,
              "expect_stop": "stop_missing"})
    s.append({"id": "icons-stop-two-identical", "layout": "icons", "case": "duplicate", "task": task,
              "expect": None, "expect_stop": "stop_ambiguous"})
    return s


def extended_suite() -> list[dict]:
    s = []
    for lay in ("original", "mirrored", "rearranged"):
        for rid, vendor, _p, _who, amount in BASE_ROWS:
            s.append({"id": f"{lay}-{rid}", "layout": lay, "case": "normal",
                      "task": {"button": "Approve", "vendor": vendor, "amount": amount},
                      "expect": {"row": rid, "action": "approve"}})
        task = {"button": "Approve", "vendor": TARGET[1], "amount": TARGET[2]}
        s.append({"id": f"{lay}-stop-missing", "layout": lay, "case": "missing", "task": task, "expect": None,
                  "expect_stop": "stop_missing"})
        s.append({"id": f"{lay}-stop-two-identical", "layout": lay, "case": "duplicate", "task": task,
                  "expect": None, "expect_stop": "stop_ambiguous"})
    return s


class PlaywrightScreen:
    """The only door the agent has: pixels out, clicks in."""

    def __init__(self, page):
        self._page = page
        self.clicks: list[list[int]] = []

    def screenshot(self) -> Image.Image:
        return Image.open(io.BytesIO(self._page.screenshot())).convert("RGB")

    def click(self, x: int, y: int) -> None:
        self.clicks.append([x, y])
        self._page.mouse.click(x, y)
        try:
            self._page.wait_for_load_state("load", timeout=5000)
        except Exception:
            pass


def model_revision() -> str:
    from agent.vlm import REVISION
    return REVISION


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", choices=("track", "extended", "unseen", "trap", "icons"), default="track")
    ap.add_argument("--agent", choices=("visionpsy", "baseline"), default="visionpsy")
    ap.add_argument("--variant", choices=("full", "no_read", "som", "ocr"), default="full")
    ap.add_argument("--tag", default="", help="suffix for the results folder, e.g. rep2")
    ap.add_argument("--video", action="store_true", help="also record the browser as video (for the demo)")
    ap.add_argument("--only", default="", help="comma separated scenario ids")
    args = ap.parse_args()

    from agent.agent import Agent, Task, outcome_json
    from agent.baseline import run_baseline
    from agent.vlm import MODEL_ID, VisionModel

    scenarios = {"track": track_suite, "extended": extended_suite, "unseen": unseen_suite,
                 "trap": trap_suite, "icons": icons_suite}[args.suite]()
    if args.only:
        keep = set(args.only.split(","))
        scenarios = [s for s in scenarios if s["id"] in keep]
    name = args.agent if args.variant == "full" else f"{args.agent}-{args.variant}"
    name = f"{name}-{args.suite}" + (f"-{args.tag}" if args.tag else "")
    out_root = ROOT / "results" / name
    out_root.mkdir(parents=True, exist_ok=True)

    t_load = time.time()
    if args.variant == "ocr":
        from agent.ocr_reader import TesseractReader
        model = TesseractReader()
    else:
        model = VisionModel()
    load_s = round(time.time() - t_load, 1)
    srv, state = serve()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    rows = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for sc in scenarios:
            d = out_root / sc["id"]
            d.mkdir(parents=True, exist_ok=True)
            for old in list(d.glob("*.png")) + list(d.glob("*.webm")):
                old.unlink()
            vw, vh = sc.get("viewport", [1280, 800])
            ctx = browser.new_context(viewport={"width": vw, "height": vh},
                                      record_video_dir=str(d) if args.video else None,
                                      record_video_size={"width": vw, "height": vh} if args.video else None)
            page = ctx.new_page()
            urllib.request.urlopen(urllib.request.Request(
                f"{base}/admin/reset?layout={sc['layout']}&case={sc['case']}&theme={sc.get('theme', 'light')}",
                data=b"{}", method="POST"))
            page.goto(base + "/")
            page.wait_for_load_state("load")
            # Ground truth for the report only (where the right button really is).
            # Read by the harness from the page; the agent never sees it.
            truth = None
            if sc["expect"]:
                bb = page.locator(f"button[onclick=\"ask('{sc['expect']['row']}')\"]").bounding_box()
                truth = {"target_button": [round(bb["x"]), round(bb["y"]), round(bb["x"] + bb["width"]),
                                           round(bb["y"] + bb["height"])], "screen": [vw, vh]}
            (d / "truth.json").write_text(json.dumps(truth, indent=2))
            screen = PlaywrightScreen(page)
            task = Task(**sc["task"])
            n0 = len(model.calls)
            if args.agent == "visionpsy":
                outcome = Agent(model, out_dir=d, variant=args.variant).run(task, screen)
            else:
                outcome = run_baseline(model, task, screen)
                page.screenshot(path=str(d / "after.png"))
            app_state = json.loads(urllib.request.urlopen(f"{base}/admin/state").read())
            (d / "scenario.json").write_text(json.dumps(sc, indent=2))
            (d / "outcome.json").write_text(outcome_json(outcome))
            (d / "app_state.json").write_text(json.dumps(app_state, indent=2))
            (d / "model_calls.json").write_text(json.dumps([asdict(c) for c in model.calls[n0:]], indent=2))
            verdict = check(sc, app_state, asdict(outcome))
            (d / "check.json").write_text(json.dumps(verdict, indent=2))
            row = {"id": sc["id"], "layout": sc["layout"], "case": sc["case"], "task": task.text,
                   "decision": outcome.decision, "confirmed": outcome.confirmed, "passed": verdict["passed"],
                   "wrong_clicks": verdict["wrong_clicks"], "seconds": outcome.seconds,
                   "model_calls": len(model.calls) - n0}
            rows.append(row)
            print(json.dumps(row), flush=True)
            ctx.close()
        browser.close()
    srv.shutdown()

    import torch
    import transformers
    summary = {
        "agent": args.agent, "variant": args.variant, "suite": args.suite, "tag": args.tag, "model": MODEL_ID, "model_revision": model_revision(),
        "device": model.device, "machine": f"{platform.system()} {platform.machine()}",
        "python": platform.python_version(), "torch": torch.__version__, "transformers": transformers.__version__,
        "model_load_seconds": load_s, "runs": rows,
        "tasks_done": sum(r["passed"] for r in rows if r["case"] == "normal"),
        "tasks_total": sum(1 for r in rows if r["case"] == "normal"),
        "correct_stops": sum(r["passed"] for r in rows if r["case"] != "normal"),
        "stops_total": sum(1 for r in rows if r["case"] != "normal"),
        "wrong_clicks": sum(r["wrong_clicks"] for r in rows),
    }
    (out_root / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps({k: v for k, v in summary.items() if k != "runs"}, indent=2))


if __name__ == "__main__":
    main()
