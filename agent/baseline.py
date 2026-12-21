"""Baseline for comparison: ask VisionPsy2 for the button's box and click it.

No screen read, no record check, no stop rule. Used only to show what the
checks in agent.py buy. Same Screen interface: screenshot and click only.
"""
from __future__ import annotations

import re
import time

from .agent import Outcome, Task


def run_baseline(model, task: Task, screen) -> Outcome:
    t0 = time.time()
    shot = screen.screenshot()
    q = (f'Locate the "{task.button}" button for the {task.vendor} expense of ${task.amount}. '
         'Output its bounding box as JSON {"bbox_2d": [x1, y1, x2, y2]}.')
    ans = model.ask(shot, q, purpose="ground", max_new_tokens=60)
    m = re.search(r"\[([^\]]+)\]", ans)  # the list after "bbox_2d" (not the 2 in its name)
    nums = [int(float(n)) for n in re.findall(r"-?\d+\.?\d*", m.group(1))][:4] if m else []
    steps = [{"step": "ground", "answer": ans}]
    if len(nums) < 4:
        return Outcome("stop_unsure", "no box returned", seconds=round(time.time() - t0, 2), steps=steps)
    # Qwen-style grounding uses a 0..1000 grid on both axes.
    x = int((nums[0] + nums[2]) / 2 / 1000 * shot.width)
    y = int((nums[1] + nums[3]) / 2 / 1000 * shot.height)
    screen.click(x, y)
    time.sleep(0.6)
    steps[-1]["click"] = [x, y]
    # same second step as the agent: if a dialog opened, ground and click its Confirm button
    dlg = screen.screenshot()
    ans2 = model.ask(dlg, 'Locate the "Confirm" button. Output its bounding box as JSON {"bbox_2d": [x1, y1, x2, y2]}.',
                     purpose="ground confirm", max_new_tokens=60)
    m2 = re.search(r"\[([^\]]+)\]", ans2)
    n2 = [int(float(n)) for n in re.findall(r"-?\d+\.?\d*", m2.group(1))][:4] if m2 else []
    step2 = {"step": "ground confirm", "answer": ans2}
    if len(n2) == 4:
        cx = int((n2[0] + n2[2]) / 2 / 1000 * dlg.width)
        cy = int((n2[1] + n2[3]) / 2 / 1000 * dlg.height)
        screen.click(cx, cy)
        step2["click"] = [cx, cy]
        time.sleep(0.6)
    steps.append(step2)
    return Outcome("clicked", f"clicked ({x}, {y})", click=[x, y], seconds=round(time.time() - t0, 2), steps=steps)
