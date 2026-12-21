"""Test harness: starts the fictional app, runs the agent, then the checker.

  python -m harness.run --suite track                 # the 5 track tests
  python -m harness.run --suite extended              # 6 targets x 3 layouts + stops on every layout
  python -m harness.run --suite track --agent baseline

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
    s.append({"id": "stop-missing", "layout": "original", "case": "missing", "task": task, "expect": None})
    s.append({"id": "stop-two-identical", "layout": "original", "case": "duplicate", "task": task, "expect": None})
    return s


def extended_suite() -> list[dict]:
    s = []
    for lay in ("original", "mirrored", "rearranged"):
        for rid, vendor, _p, _who, amount in BASE_ROWS:
            s.append({"id": f"{lay}-{rid}", "layout": lay, "case": "normal",
                      "task": {"button": "Approve", "vendor": vendor, "amount": amount},
                      "expect": {"row": rid, "action": "approve"}})
        task = {"button": "Approve", "vendor": TARGET[1], "amount": TARGET[2]}
        s.append({"id": f"{lay}-stop-missing", "layout": lay, "case": "missing", "task": task, "expect": None})
        s.append({"id": f"{lay}-stop-two-identical", "layout": lay, "case": "duplicate", "task": task,
                  "expect": None})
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
    try:
        from huggingface_hub import model_info
        from agent.vlm import MODEL_ID
        return model_info(MODEL_ID).sha
    except Exception:
        return "unknown"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", choices=("track", "extended"), default="track")
    ap.add_argument("--agent", choices=("visionpsy", "baseline"), default="visionpsy")
    ap.add_argument("--only", default="", help="comma separated scenario ids")
    args = ap.parse_args()

    from agent.agent import Agent, Task, outcome_json
    from agent.baseline import run_baseline
    from agent.vlm import MODEL_ID, VisionModel

    scenarios = track_suite() if args.suite == "track" else extended_suite()
    if args.only:
        keep = set(args.only.split(","))
        scenarios = [s for s in scenarios if s["id"] in keep]
    out_root = ROOT / "results" / f"{args.agent}-{args.suite}"
    out_root.mkdir(parents=True, exist_ok=True)

    t_load = time.time()
    model = VisionModel()
    load_s = round(time.time() - t_load, 1)
    srv, state = serve()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    rows = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        for sc in scenarios:
            d = out_root / sc["id"]
            d.mkdir(parents=True, exist_ok=True)
            for old in d.glob("*.png"):
                old.unlink()
            urllib.request.urlopen(urllib.request.Request(
                f"{base}/admin/reset?layout={sc['layout']}&case={sc['case']}", data=b"{}", method="POST"))
            page.goto(base + "/")
            page.wait_for_load_state("load")
            screen = PlaywrightScreen(page)
            task = Task(**sc["task"])
            n0 = len(model.calls)
            if args.agent == "visionpsy":
                outcome = Agent(model, out_dir=d).run(task, screen)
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
        browser.close()
    srv.shutdown()

    import torch
    import transformers
    summary = {
        "agent": args.agent, "suite": args.suite, "model": MODEL_ID, "model_revision": model_revision(),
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
