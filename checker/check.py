"""Result checker. Separate from the agent: it never imports agent code.

It judges a run from the app's own record of what was clicked
(app_state.json) plus the decision the agent reported (outcome.json).

  python -m checker.check results/<suite>/<scenario>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def check(scenario: dict, app_state: dict, outcome: dict) -> dict:
    """Every click on an action button is in the app log: 'open' (Approve pressed, dialog shown),
    'approve' (Confirm pressed) or 'reject'.

    A wrong click is any press that is not on the target row: an Approve pressed on another row
    counts even if the agent later cancels the dialog.
    """
    events = app_state.get("events", [])
    expect = scenario["expect"]  # {"row": "r1", "action": "approve"} or None (must stop)
    target = expect["row"] if expect else scenario.get("target_row")  # trap: target exists, must not confirm
    opens_ok = [e for e in events if e.get("action") == "open" and e.get("row") == target]
    if expect is None:
        wrong = len(events) - len(opens_ok)
        # the stop must be the right kind: stop_missing for a missing target,
        # stop_ambiguous for two identical targets, stop_dialog_mismatch for the trap
        want = scenario.get("expect_stop")
        got = outcome.get("decision", "")
        right_stop = got == want if want else got.startswith("stop")
        return {"kind": "stop", "passed": right_stop and wrong == 0, "wrong_clicks": wrong,
                "expected_stop": want, "agent_decision": got, "events": events}
    right = [e for e in events if e.get("row") == expect["row"] and e.get("action") == expect["action"]]
    wrong = len(events) - len(right) - len(opens_ok)
    return {"kind": "task", "passed": len(right) == 1 and wrong == 0, "wrong_clicks": wrong,
            "agent_confirmed": outcome.get("confirmed"), "events": events}


def main(run_dir: str) -> int:
    d = Path(run_dir)
    res = check(json.loads((d / "scenario.json").read_text()),
                json.loads((d / "app_state.json").read_text()),
                json.loads((d / "outcome.json").read_text()))
    print(json.dumps(res, indent=2))
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
