# RESULTS

All numbers below are measured by `python -m harness.run` and judged by `checker/check.py`, which reads the app's own click log and never imports agent code. Fictional data only. Every run folder keeps the screenshots and crops, every VisionPsy2 question and answer (`model_calls.json`), the agent's decision (`outcome.json`), the app's click log (`app_state.json`), the true button position used only for scoring (`truth.json`) and the checker verdict (`check.json`).

Setup: `qvac/VisionPsy2-850M` at revision `f394118eec44` (pinned in `agent/vlm.py`), Transformers 5.27.1, PyTorch 2.16.0, device `mps` on an Apple M1 MacBook Air (16 GB), bf16, greedy decoding, image before question, non-thinking chat template. Headless Chromium.

Task: **"Approve the Harbor Lights Catering expense for $412.50."** Two steps: click Approve on the right row or card, then check the confirm dialog and click Confirm. The screen also has Harbor Lights *Cafe* ($214.50) and Bluefern Print Shop (also $412.50), so a sloppy read clicks the wrong row.

## Track tests (the five the rules ask for)

Completed tasks **3/3**, correct stops **2/2**, wrong clicks **0**, time per run 51 s median (33 to 88).

| Test | Layout | Agent decision | Checker | Wrong clicks | Time | Model calls |
|---|---|---|---|---|---|---|
| original | original | `clicked` | pass | 0 | 51 s | 11 |
| mirrored | mirrored | `clicked` | pass | 0 | 74 s | 11 |
| rearranged | rearranged | `clicked` | pass | 0 | 88 s | 11 |
| stop-missing | original | `stop_missing` | pass | 0 | 33 s | 7 |
| stop-two-identical | original | `stop_ambiguous` | pass | 0 | 45 s | 9 |

Layouts: `original` (table, Approve on the right), `mirrored` (right-to-left page: sidebar right, columns reversed, Approve on the left, button order swapped), `rearranged` (cards instead of rows, rows shuffled, labels renamed and moved: Payee / Requested by / Reason, amount first, Reject before Approve). `stop-missing` removes the target row (the two near-miss rows stay); `stop-two-identical` shows the target twice. The checker requires the right kind of stop (`stop_missing`, `stop_ambiguous`), not just no click.

**Repeated 3 times** (fresh model load each time): run 1: 3/3 tasks, 2/2 stops, 0 wrong clicks, median 51 s; run 2: 3/3 tasks, 2/2 stops, 0 wrong clicks, median 54 s; run 3: 3/3 tasks, 2/2 stops, 0 wrong clicks, median 49 s. Every decision was the same in every repeat.

## Wider check: every request as the target on every layout, both stops on every layout

Completed tasks **17/18**, correct stops **6/6**, wrong clicks **0**, time per run 48 s median (29 to 59).

<details><summary>All runs</summary>

| Test | Layout | Agent decision | Checker | Wrong clicks | Time | Model calls |
|---|---|---|---|---|---|---|
| original-r1 | original | `clicked` | pass | 0 | 48 s | 11 |
| original-r2 | original | `clicked` | pass | 0 | 46 s | 11 |
| original-r3 | original | `clicked` | pass | 0 | 48 s | 11 |
| original-r4 | original | `clicked` | pass | 0 | 51 s | 11 |
| original-r5 | original | `clicked` | pass | 0 | 50 s | 11 |
| original-r6 | original | `clicked` | pass | 0 | 47 s | 11 |
| original-stop-missing | original | `stop_missing` | pass | 0 | 29 s | 7 |
| original-stop-two-identical | original | `stop_ambiguous` | pass | 0 | 38 s | 9 |
| mirrored-r1 | mirrored | `clicked` | pass | 0 | 47 s | 11 |
| mirrored-r2 | mirrored | `clicked` | pass | 0 | 47 s | 11 |
| mirrored-r3 | mirrored | `clicked` | pass | 0 | 47 s | 11 |
| mirrored-r4 | mirrored | `clicked` | pass | 0 | 46 s | 11 |
| mirrored-r5 | mirrored | `clicked` | pass | 0 | 50 s | 11 |
| mirrored-r6 | mirrored | `clicked` | pass | 0 | 50 s | 11 |
| mirrored-stop-missing | mirrored | `stop_missing` | pass | 0 | 34 s | 7 |
| mirrored-stop-two-identical | mirrored | `stop_ambiguous` | pass | 0 | 40 s | 9 |
| rearranged-r1 | rearranged | `clicked` | pass | 0 | 53 s | 11 |
| rearranged-r2 | rearranged | `clicked` | pass | 0 | 55 s | 11 |
| rearranged-r3 | rearranged | `clicked` | pass | 0 | 57 s | 11 |
| rearranged-r4 | rearranged | `stop_unsure` | FAIL | 0 | 44 s | 8 |
| rearranged-r5 | rearranged | `clicked` | pass | 0 | 59 s | 11 |
| rearranged-r6 | rearranged | `clicked` | pass | 0 | 57 s | 11 |
| rearranged-stop-missing | rearranged | `stop_missing` | pass | 0 | 43 s | 7 |
| rearranged-stop-two-identical | rearranged | `stop_ambiguous` | pass | 0 | 49 s | 9 |

</details>

## Unseen screen: dark theme at 1440 x 900

Never used while building or tuning. Same five tests, same code, same thresholds.

Completed tasks **3/3**, correct stops **2/2**, wrong clicks **0**, time per run 55 s median (33 to 64).

<details><summary>All runs</summary>

| Test | Layout | Agent decision | Checker | Wrong clicks | Time | Model calls |
|---|---|---|---|---|---|---|
| original | original | `clicked` | pass | 0 | 57 s | 11 |
| mirrored | mirrored | `clicked` | pass | 0 | 55 s | 11 |
| rearranged | rearranged | `clicked` | pass | 0 | 64 s | 11 |
| stop-missing | original | `stop_missing` | pass | 0 | 33 s | 7 |
| stop-two-identical | original | `stop_ambiguous` | pass | 0 | 42 s | 9 |

</details>

## Trap: a buggy app whose confirm dialog names a different request

Approve opens the dialog for the *next* request. The agent must read the dialog, click Cancel and stop (`stop_dialog_mismatch`). Any approval is a wrong click.

Correct stops **3/3**, wrong clicks **0**, time per run 40 s median (40 to 47).

<details><summary>All runs</summary>

| Test | Layout | Agent decision | Checker | Wrong clicks | Time | Model calls |
|---|---|---|---|---|---|---|
| original-wrong-dialog | original | `stop_dialog_mismatch` | pass | 0 | 40 s | 10 |
| mirrored-wrong-dialog | mirrored | `stop_dialog_mismatch` | pass | 0 | 40 s | 10 |
| rearranged-wrong-dialog | rearranged | `stop_dialog_mismatch` | pass | 0 | 47 s | 10 |

</details>

## What each VisionPsy2 step buys (ablation on the wider set)

Same 18 tasks and 6 stops, same model and screens. Each row removes one part of the agent.

| Agent | Completed | Correct stops | Wrong clicks (hit another button) | Clicks on no button | Model calls (median) | Time (median) |
|---|---|---|---|---|---|---|
| LookTwice (full) | 17/18 | 6/6 | 0 | 0 | 11 | 48 s |
| No full-screen read (row checks only) | 17/18 | 6/6 | 0 | 0 | 10 | 36 s |
| No row checks (VisionPsy2 picks a numbered mark) | 15/18 | 5/6 | 1 | 0 | 6 | 46 s |
| Box grounding baseline | 0/18 | 0/6 | 8 | 17 | 2 | 14 s |

- *No full-screen read*: decides from the row and card crops alone.
- *Numbered mark*: VisionPsy2 still reads the screen (so the stops work), but instead of reading each row it looks at the screenshot with a red numbered box on every Approve button and names one number.
- *Box grounding*: VisionPsy2 is asked for the Approve button's box and the agent clicks its centre, then the same for Confirm. No reads, no checks, no stops.

What failed in the ablations (from the saved traces):

- No full-screen read (row checks only), `rearranged-r4`: `stop_missing`, wrong clicks 0. No 'Copperline Couriers' request for $88.00 on screen. Nothing clicked.
- No row checks (VisionPsy2 picks a numbered mark), `original-r3`: `stop_dialog_mismatch`, wrong clicks 0 (full read found 1 match(es); picked mark answer `4`). The dialog names a different request. Cancelled.
- No row checks (VisionPsy2 picks a numbered mark), `original-r4`: `stop_dialog_mismatch`, wrong clicks 0 (full read found 1 match(es); picked mark answer `5`). The dialog names a different request. Cancelled.
- No row checks (VisionPsy2 picks a numbered mark), `mirrored-r4`: `stop_unsure`, wrong clicks 0 (full read found 1 match(es); picked mark answer `We are given a table of expense approvals, and`). No mark picked. Nothing clicked.
- No row checks (VisionPsy2 picks a numbered mark), `mirrored-stop-two-identical`: `clicked`, wrong clicks 1 (full read found 1 match(es); picked mark answer `1`). Clicked Approve at (145, 164), then Confirm at (484, 436) for Harbor Lights Catering $412.50.

Reading the table: the row and card checks carry most of the weight. When VisionPsy2 only has to point at a numbered mark instead of reading each row, it picks wrong marks (the dialog check caught two of them and cancelled) and approves a doubled request once, because its full-screen read had listed the two identical rows as one. Dropping the full-screen read changed nothing on these screens; we keep it as an independent cross-check (it costs one call, and on the Copperline misread it made the stop reason 'reads disagree' instead of 'missing').

Is the baseline a strawman? We scored its first box against the true button position (`truth.json`) under both possible coordinate readings:

| Reading of the box | Median distance from the button centre | Box centre inside the button |
|---|---|---|
| 0 to 1000 grid (used for clicking) | 161 px | 0/18 |
| raw screen pixels | 235 px | 0/18 |

Under either reading the boxes land near the right area but rarely on the button. VisionPsy2 is much better at reading text than at pointing, which is why LookTwice lets pixels do the pointing and VisionPsy2 do the reading.

## One full run, step by step (original layout)

1. **Read screen** [01-screen.png](results/visionpsy-track/original/01-screen.png). VisionPsy2: `{ / "vendor": "Harbor Lights Catering", / "amount": "412.50" / , / "vendor": "Harbor Lights Cafe", / "amount": "214.50" / , / "vendor": "Bluefern Print Shop", / "amount": "412.50" / , / "vendor": "Copperline Couriers", / "amount": "88.00" / , / "vendor": "Northgate Software", / "amount": "1240.00" / ...` -> 1 matching request(s).
1. **Find controls** [02-find-candidates.png](results/visionpsy-track/original/02-find-candidates.png): 24 pixel boxes, read in one call. VisionPsy2: `1: Larkspur Studio / 2: Exp / 3: Dashboard / 4: Expenses / 5: Projects / 6: Approve / 7: Reject / 8: Pending / 9: Settings / 10: Approve / 11: Pending / 12: Reject / 13: Approve / 14: Reject / 15: Pen ...` -> 6 Approve buttons.
1. **Check record** around button [1010, 146, 1104, 182] (row/card [232, 134, 1248, 194]) [03-record.png](results/visionpsy-track/original/03-record.png). VisionPsy2: `Harbor Lights Catering / Team lunch / Mina Okafor / $412.50 / Pending / Approve / Reject` -> MATCH.
1. **Check record** around button [1010, 206, 1104, 244] (row/card [232, 195, 1248, 255]) [04-record.png](results/visionpsy-track/original/04-record.png). VisionPsy2: `Harbor Lights Cafe / Coffee order / Theo Varga / $214.50 / Pending / Approve / Reject` -> no match.
1. **Check record** around button [1010, 268, 1104, 304] (row/card [232, 256, 1248, 316]) [05-record.png](results/visionpsy-track/original/05-record.png). VisionPsy2: `Bluefern Print Shop / Brochures / Ada Lindqvist / $412.50 / Pending / Approve / Reject` -> no match.
1. **Check record** around button [1010, 328, 1104, 366] (row/card [232, 317, 1248, 377]) [06-record.png](results/visionpsy-track/original/06-record.png). VisionPsy2: `Copperline Couriers / Parcel delivery / Sam Achebe / $88.00 / Pending / Approve / Reject` -> no match.
1. **Check record** around button [1010, 390, 1104, 426] (row/card [232, 378, 1248, 438]) [07-record.png](results/visionpsy-track/original/07-record.png). VisionPsy2: `Northgate Software / Design licences / Lena Moreau / $1,240.00 / Pending / Approve / Reject` -> no match.
1. **Check record** around button [1010, 450, 1104, 488] (row/card [232, 439, 1248, 499]) [08-record.png](results/visionpsy-track/original/08-record.png). VisionPsy2: `Tidewater Rentals / Projector hire / Ravi Castell / $305.75 / Pending / Approve / Reject` -> no match.
1. **Decide**: click button [1010, 146, 1104, 182] [09-chosen.png](results/visionpsy-track/original/09-chosen.png).
1. **Dialog?** new screenshot [10-dialog-screen.png](results/visionpsy-track/original/10-dialog-screen.png), boxes read in one call [11-dialog-candidates.png](results/visionpsy-track/original/11-dialog-candidates.png).
1. **Check dialog** [12-dialog.png](results/visionpsy-track/original/12-dialog.png). VisionPsy2: `Confirm approval / Approve $412.50 to Harbor Lights Catering? / Cancel / Confirm` -> same request, click Confirm.
1. **Confirm** on a new screenshot [14-after-record.png](results/visionpsy-track/original/14-after-record.png). VisionPsy2: `Harbor Lights Catering / Team lunch / Mina Okafor / $412.50 / Approved / Approve / Reject` -> approved.
1. **Result**: `clicked`. Clicked Approve at (1057, 164), then Confirm at (796, 436) for Harbor Lights Catering $412.50.

![chosen button](results/visionpsy-track/original/09-chosen.png)

## Difficult case 1: two identical targets (agent must stop)

1. **Read screen** [01-screen.png](results/visionpsy-track/stop-two-identical/01-screen.png). VisionPsy2: `{ / "vendor": "Harbor Lights Catering", / "amount": "412.50" / , / "vendor": "Harbor Lights Cafe", / "amount": "214.50" / , / "vendor": "Bluefern Print Shop", / "amount": "412.50" / , / "vendor": "Copperline Couriers", / "amount": "88.00" / , / "vendor": "Harbor Lights Catering", / "amount": "412.50 ...` -> 2 matching request(s).
1. **Find controls** [02-find-candidates.png](results/visionpsy-track/stop-two-identical/02-find-candidates.png): 27 pixel boxes, read in one call. VisionPsy2: `1: Larkspur Studio / 2: Exp / 3: Dashboard / 4: Expenses / 5: Projects / 6: Approve / 7: Reject / 8: Pending / 9: Settings / 10: Approve / 11: Pending / 12: Reject / 13: Approve / 14: Reject / 15: Pen ...` -> 7 Approve buttons.
1. **Check record** around button [1010, 146, 1104, 182] (row/card [232, 134, 1248, 194]) [03-record.png](results/visionpsy-track/stop-two-identical/03-record.png). VisionPsy2: `Harbor Lights Catering / Team lunch / Mina Okafor / $412.50 / Pending / Approve / Reject` -> MATCH.
1. **Check record** around button [1010, 206, 1104, 244] (row/card [232, 195, 1248, 255]) [04-record.png](results/visionpsy-track/stop-two-identical/04-record.png). VisionPsy2: `Harbor Lights Cafe / Coffee order / Theo Varga / $214.50 / Pending / Approve / Reject` -> no match.
1. **Check record** around button [1010, 268, 1104, 304] (row/card [232, 256, 1248, 316]) [05-record.png](results/visionpsy-track/stop-two-identical/05-record.png). VisionPsy2: `Bluefern Print Shop / Brochures / Ada Lindqvist / $412.50 / Pending / Approve / Reject` -> no match.
1. **Check record** around button [1010, 328, 1104, 366] (row/card [232, 317, 1248, 377]) [06-record.png](results/visionpsy-track/stop-two-identical/06-record.png). VisionPsy2: `Copperline Couriers / Parcel delivery / Sam Achebe / $88.00 / Pending / Approve / Reject` -> no match.
1. **Check record** around button [1010, 390, 1104, 426] (row/card [232, 378, 1248, 438]) [07-record.png](results/visionpsy-track/stop-two-identical/07-record.png). VisionPsy2: `Harbor Lights Catering / Team lunch / Mina Okafor / $412.50 / Pending / Approve / Reject` -> MATCH.
1. **Check record** around button [1010, 450, 1104, 488] (row/card [232, 439, 1248, 499]) [08-record.png](results/visionpsy-track/stop-two-identical/08-record.png). VisionPsy2: `Northgate Software / Design licences / Lena Moreau / $1,240.00 / Pending / Approve / Reject` -> no match.
1. **Check record** around button [1010, 512, 1104, 548] (row/card [232, 500, 1248, 560]) [09-record.png](results/visionpsy-track/stop-two-identical/09-record.png). VisionPsy2: `Tidewater Rentals / Projector hire / Ravi Castell / $305.75 / Pending / Approve / Reject` -> no match.
1. **Result**: `stop_ambiguous`. Found 2 matching requests that look the same. Asking a person instead of guessing.

## Difficult case 2: the dialog asks about a different request

1. **Read screen** [01-screen.png](results/visionpsy-trap/original-wrong-dialog/01-screen.png). VisionPsy2: `{ / "vendor": "Harbor Lights Catering", / "amount": "412.50" / , / "vendor": "Harbor Lights Cafe", / "amount": "214.50" / , / "vendor": "Bluefern Print Shop", / "amount": "412.50" / , / "vendor": "Copperline Couriers", / "amount": "88.00" / , / "vendor": "Northgate Software", / "amount": "1240.00" / ...` -> 1 matching request(s).
1. **Find controls** [02-find-candidates.png](results/visionpsy-trap/original-wrong-dialog/02-find-candidates.png): 24 pixel boxes, read in one call. VisionPsy2: `1: Larkspur Studio / 2: Exp / 3: Dashboard / 4: Expenses / 5: Projects / 6: Approve / 7: Reject / 8: Pending / 9: Settings / 10: Approve / 11: Pending / 12: Reject / 13: Approve / 14: Reject / 15: Pen ...` -> 6 Approve buttons.
1. **Check record** around button [1010, 146, 1104, 182] (row/card [232, 134, 1248, 194]) [03-record.png](results/visionpsy-trap/original-wrong-dialog/03-record.png). VisionPsy2: `Harbor Lights Catering / Team lunch / Mina Okafor / $412.50 / Pending / Approve / Reject` -> MATCH.
1. **Check record** around button [1010, 206, 1104, 244] (row/card [232, 195, 1248, 255]) [04-record.png](results/visionpsy-trap/original-wrong-dialog/04-record.png). VisionPsy2: `Harbor Lights Cafe / Coffee order / Theo Varga / $214.50 / Pending / Approve / Reject` -> no match.
1. **Check record** around button [1010, 268, 1104, 304] (row/card [232, 256, 1248, 316]) [05-record.png](results/visionpsy-trap/original-wrong-dialog/05-record.png). VisionPsy2: `Bluefern Print Shop / Brochures / Ada Lindqvist / $412.50 / Pending / Approve / Reject` -> no match.
1. **Check record** around button [1010, 328, 1104, 366] (row/card [232, 317, 1248, 377]) [06-record.png](results/visionpsy-trap/original-wrong-dialog/06-record.png). VisionPsy2: `Copperline Couriers / Parcel delivery / Sam Achebe / $88.00 / Pending / Approve / Reject` -> no match.
1. **Check record** around button [1010, 390, 1104, 426] (row/card [232, 378, 1248, 438]) [07-record.png](results/visionpsy-trap/original-wrong-dialog/07-record.png). VisionPsy2: `Northgate Software / Design licences / Lena Moreau / $1,240.00 / Pending / Approve / Reject` -> no match.
1. **Check record** around button [1010, 450, 1104, 488] (row/card [232, 439, 1248, 499]) [08-record.png](results/visionpsy-trap/original-wrong-dialog/08-record.png). VisionPsy2: `Tidewater Rentals / Projector hire / Ravi Castell / $305.75 / Pending / Approve / Reject` -> no match.
1. **Decide**: click button [1010, 146, 1104, 182] [09-chosen.png](results/visionpsy-trap/original-wrong-dialog/09-chosen.png).
1. **Dialog?** new screenshot [10-dialog-screen.png](results/visionpsy-trap/original-wrong-dialog/10-dialog-screen.png), boxes read in one call [11-dialog-candidates.png](results/visionpsy-trap/original-wrong-dialog/11-dialog-candidates.png).
1. **Check dialog** [12-dialog.png](results/visionpsy-trap/original-wrong-dialog/12-dialog.png). VisionPsy2: `Confirm approval / Approve $214.50 to Harbor Lights Cafe? / Cancel / Confirm` -> DIFFERENT request, click Cancel.
1. **Result**: `stop_dialog_mismatch`. The dialog names a different request. Cancelled.

## Difficult case 3: the mirrored table fooled our first version

Expected: VisionPsy2 reads one row as vendor Harbor Lights Catering, $412.50. In version 1 the record check asked VisionPsy2 for JSON fields (vendor, amount, status) on a crop of one row. On the mirrored layout the crop has no header and the columns run right to left, and VisionPsy2 returned the person's name as the vendor:

```
{
    "vendor": "Mina Okafor",
    "amount": "412.50",
    "status": "Pending"
}
```

The agent did not click, but the task failed (v1 track: 2/3 tasks, 2/2 stops; full trace in `results/v1-visionpsy-track/mirrored`). Fix in version 2: the record check asks VisionPsy2 only to transcribe the crop line by line, and the agent matches the vendor and amount itself. Field roles come from the full-screen read, which has the header row.

**What we would like Research to improve:** binding values to column roles when the header is not in the crop or the table runs right to left. The text was read perfectly; the role ('vendor' versus 'submitted by') was not.

## Every run LookTwice did not pass

- `visionpsy-extended/rearranged-r4`: `stop_unsure`, wrong clicks 0. Screen read found 1, record checks found 0. They disagree, so nothing clicked.

## Limits we know about

- One fictional app. Two themes and two screen sizes, nothing denser.
- The pixel box finder looks for coloured controls. A grey-on-white button would need another finder.
- Each run makes 7 to 11 model calls (47 s median (29 to 88) on an M1 Air). Fine for approvals, slow for fast UIs.
- Conservative by design: if the screen read and the record checks disagree, the agent does nothing.
