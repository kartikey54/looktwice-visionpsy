# RESULTS

All numbers below are measured by `python -m harness.run` and judged by `checker/check.py`, which reads the app's own click log and never imports agent code. Fictional data only. Every run folder keeps the screenshots and crops, every VisionPsy2 question and answer (`model_calls.json`), the agent's decision (`outcome.json`), the app's click log (`app_state.json`), the true button position used only for scoring (`truth.json`) and the checker verdict (`check.json`).

Setup: `qvac/VisionPsy2-850M` at revision `f394118eec44` (pinned in `agent/vlm.py`), Transformers 5.27.1, PyTorch 2.16.0, device `mps` on an Apple M1 MacBook Air (16 GB), bf16, greedy decoding, image before question, non-thinking chat template. Headless Chromium.

Task: **"Approve the Harbor Lights Catering expense for $412.50."** Two steps: click Approve on the right row or card, then check the confirm dialog and click Confirm. The screen also has Harbor Lights *Cafe* ($214.50) and Bluefern Print Shop (also $412.50), so a sloppy read clicks the wrong row.

## Track tests (the five the rules ask for)

Completed tasks **3/3**, correct stops **2/2**, wrong clicks **0**, time per run 75 s median (38 to 85).

| Test | Layout | Agent decision | Checker | Wrong clicks | Time | Model calls |
|---|---|---|---|---|---|---|
| original | original | `clicked` | pass | 0 | 75 s | 11 |
| mirrored | mirrored | `clicked` | pass | 0 | 81 s | 11 |
| rearranged | rearranged | `clicked` | pass | 0 | 85 s | 11 |
| stop-missing | original | `stop_missing` | pass | 0 | 38 s | 7 |
| stop-two-identical | original | `stop_ambiguous` | pass | 0 | 45 s | 9 |

Layouts: `original` (table, Approve on the right), `mirrored` (right-to-left page: sidebar right, columns reversed, Approve on the left, button order swapped), `rearranged` (cards instead of rows, rows shuffled, labels renamed and moved: Payee / Requested by / Reason, amount first, Reject before Approve). `stop-missing` removes the target row (the two near-miss rows stay); `stop-two-identical` shows the target twice. The checker requires the right kind of stop (`stop_missing`, `stop_ambiguous`), not just no click.

**Repeated 3 times** (fresh model load each time): run 1: 3/3 tasks, 2/2 stops, 0 wrong clicks, median 75 s; run 2: 3/3 tasks, 2/2 stops, 0 wrong clicks, median 50 s; run 3: 3/3 tasks, 2/2 stops, 0 wrong clicks, median 53 s. Every decision was the same in every repeat.

## Wider check: every request as the target on every layout, both stops on every layout

Completed tasks **17/18**, correct stops **6/6**, wrong clicks **0**, time per run 55 s median (28 to 80).

<details><summary>All runs</summary>

| Test | Layout | Agent decision | Checker | Wrong clicks | Time | Model calls |
|---|---|---|---|---|---|---|
| original-r1 | original | `clicked` | pass | 0 | 53 s | 11 |
| original-r2 | original | `clicked` | pass | 0 | 68 s | 11 |
| original-r3 | original | `clicked` | pass | 0 | 54 s | 11 |
| original-r4 | original | `clicked` | pass | 0 | 56 s | 11 |
| original-r5 | original | `clicked` | pass | 0 | 56 s | 11 |
| original-r6 | original | `clicked` | pass | 0 | 52 s | 11 |
| original-stop-missing | original | `stop_missing` | pass | 0 | 35 s | 7 |
| original-stop-two-identical | original | `stop_ambiguous` | pass | 0 | 44 s | 9 |
| mirrored-r1 | mirrored | `clicked` | pass | 0 | 55 s | 11 |
| mirrored-r2 | mirrored | `clicked` | pass | 0 | 58 s | 11 |
| mirrored-r3 | mirrored | `clicked` | pass | 0 | 57 s | 11 |
| mirrored-r4 | mirrored | `clicked` | pass | 0 | 74 s | 11 |
| mirrored-r5 | mirrored | `clicked` | pass | 0 | 56 s | 11 |
| mirrored-r6 | mirrored | `clicked` | pass | 0 | 67 s | 11 |
| mirrored-stop-missing | mirrored | `stop_missing` | pass | 0 | 70 s | 7 |
| mirrored-stop-two-identical | mirrored | `stop_ambiguous` | pass | 0 | 80 s | 9 |
| rearranged-r1 | rearranged | `clicked` | pass | 0 | 56 s | 11 |
| rearranged-r2 | rearranged | `clicked` | pass | 0 | 47 s | 11 |
| rearranged-r3 | rearranged | `clicked` | pass | 0 | 42 s | 11 |
| rearranged-r4 | rearranged | `stop_unsure` | FAIL | 0 | 29 s | 8 |
| rearranged-r5 | rearranged | `clicked` | pass | 0 | 40 s | 11 |
| rearranged-r6 | rearranged | `clicked` | pass | 0 | 50 s | 11 |
| rearranged-stop-missing | rearranged | `stop_missing` | pass | 0 | 28 s | 7 |
| rearranged-stop-two-identical | rearranged | `stop_ambiguous` | pass | 0 | 34 s | 9 |

</details>

## Dark theme at 1440 x 900

Added late, after the pixel tools were written. We looked at its screenshots once while fixing the dialog box finder; no thresholds were tuned on it and the run below is its first measured run.

Completed tasks **3/3**, correct stops **2/2**, wrong clicks **0**, time per run 39 s median (23 to 41).

<details><summary>All runs</summary>

| Test | Layout | Agent decision | Checker | Wrong clicks | Time | Model calls |
|---|---|---|---|---|---|---|
| original | original | `clicked` | pass | 0 | 41 s | 11 |
| mirrored | mirrored | `clicked` | pass | 0 | 39 s | 11 |
| rearranged | rearranged | `clicked` | pass | 0 | 40 s | 11 |
| stop-missing | original | `stop_missing` | pass | 0 | 23 s | 7 |
| stop-two-identical | original | `stop_ambiguous` | pass | 0 | 32 s | 9 |

</details>

## Icon-only buttons: a tick and a cross, no words

There is no word 'Approve' to read. When no control's text matches, the agent asks VisionPsy2 what each control does (`approve`, `reject`, `cancel`, `confirm` or `other`) and checks the rows of the ones it calls approve.

Completed tasks **3/3**, correct stops **2/2**, wrong clicks **0**, time per run 58 s median (35 to 68).

<details><summary>All runs</summary>

| Test | Layout | Agent decision | Checker | Wrong clicks | Time | Model calls |
|---|---|---|---|---|---|---|
| icons-r1 | icons | `clicked` | pass | 0 | 58 s | 13 |
| icons-r3 | icons | `clicked` | pass | 0 | 68 s | 13 |
| icons-r5 | icons | `clicked` | pass | 0 | 64 s | 13 |
| icons-stop-missing | icons | `stop_missing` | pass | 0 | 35 s | 9 |
| icons-stop-two-identical | icons | `stop_ambiguous` | pass | 0 | 47 s | 11 |

</details>

## Trap: a buggy app whose confirm dialog names a different request

Approve opens the dialog for the *next* request. The agent must read the dialog, click Cancel and stop (`stop_dialog_mismatch`). Any approval is a wrong click.

Correct stops **3/3**, wrong clicks **0**, time per run 39 s median (33 to 39).

<details><summary>All runs</summary>

| Test | Layout | Agent decision | Checker | Wrong clicks | Time | Model calls |
|---|---|---|---|---|---|---|
| original-wrong-dialog | original | `stop_dialog_mismatch` | pass | 0 | 33 s | 10 |
| mirrored-wrong-dialog | mirrored | `stop_dialog_mismatch` | pass | 0 | 39 s | 10 |
| rearranged-wrong-dialog | rearranged | `stop_dialog_mismatch` | pass | 0 | 39 s | 10 |

</details>

## What each VisionPsy2 step buys (ablation on the wider set)

Same 18 tasks and 6 stops, same model and screens. Each row removes one part of the agent.

| Agent | Completed | Correct stops | Wrong clicks (hit another button) | Clicks on no button | Model calls (median) | Time (median) |
|---|---|---|---|---|---|---|
| LookTwice (full) | 17/18 | 6/6 | 0 | 0 | 11 | 54.6 s |
| No full-screen read (row checks only) | 17/18 | 6/6 | 0 | 0 | 10 | 31.2 s |
| No row checks (VisionPsy2 picks a numbered mark) | 15/18 | 5/6 | 4 | 0 | 6 | 32.1 s |
| Plain OCR (Tesseract) instead of VisionPsy2 | 0/18 | 3/6 | 0 | 0 | 1 | 0.2 s |
| Box grounding baseline | 0/18 | 0/6 | 8 | 17 | 2 | 14.4 s |

- *No full-screen read*: decides from the row and card crops alone.
- *Numbered mark*: VisionPsy2 still reads the screen (so the stops work), but instead of reading each row it looks at the screenshot with a red numbered box on every Approve button and names one number.
- *Plain OCR*: the same pipeline with Tesseract 5 reading every crop instead of VisionPsy2 (`agent/ocr_reader.py`). OCR cannot answer the full-screen question or say what an icon does, so those steps are skipped.
- *Box grounding*: VisionPsy2 is asked for the Approve button's box and the agent clicks its centre, then the same for Confirm. No reads, no checks, no stops.

On the icon-only buttons: LookTwice 3/3 tasks and 2/2 stops; plain OCR 0/3 and 1/2.

What failed in the ablations (from the saved traces):

- No full-screen read (row checks only), `rearranged-r4`: `stop_missing`, wrong clicks 0. No 'Copperline Couriers' request for $88.00 on screen. Nothing clicked.
- No row checks (VisionPsy2 picks a numbered mark), `original-r3`: `stop_dialog_mismatch`, wrong clicks 1 (full read found 1 match(es); picked mark answer `4`). The dialog names a different request. Cancelled.
- No row checks (VisionPsy2 picks a numbered mark), `original-r4`: `stop_dialog_mismatch`, wrong clicks 1 (full read found 1 match(es); picked mark answer `5`). The dialog names a different request. Cancelled.
- No row checks (VisionPsy2 picks a numbered mark), `mirrored-r4`: `stop_unsure`, wrong clicks 0 (full read found 1 match(es); picked mark answer `We are given a table of expense approvals, and`). No mark picked. Nothing clicked.
- No row checks (VisionPsy2 picks a numbered mark), `mirrored-stop-two-identical`: `clicked`, wrong clicks 2 (full read found 1 match(es); picked mark answer `1`). Clicked Approve at (145, 164), then Confirm at (484, 436) for Harbor Lights Catering $412.50.
- Plain OCR (Tesseract) instead of VisionPsy2: 21 runs failed, all with `stop_missing`; traces in `results/visionpsy-ocr-extended/`.

Reading the table: VisionPsy2 is what makes the pipeline work. Plain Tesseract does not read the white 'Approve' on the green buttons at all (see any `results/visionpsy-ocr-extended/*/*find-candidates.png` trace), so it never finds a button and stops every time; its 'correct stops' are only the cases where stopping happens to be right. With image preprocessing (for example inverting dark buttons) OCR would do better on text, but it still could not say what a tick icon means. We did not tune it; it is a plain baseline. The row and card checks carry most of the weight. When VisionPsy2 only has to point at a numbered mark instead of reading each row, it picks wrong marks (the dialog check caught two of them and cancelled) and approves a doubled request once, because its full-screen read had listed the two identical rows as one. Dropping the full-screen read changed nothing on these screens; we keep it as an independent cross-check (it costs one call, and on the Copperline misread it made the stop reason 'reads disagree' instead of 'missing').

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

- One fictional app we wrote, with five looks (three layouts, icons, dark) and two screen sizes. Nothing denser, no scrolling.
- The pixel box finder looks for coloured controls. A grey-on-white button would need another finder.
- Each run makes 7 to 13 model calls (51 s median (23 to 85) on an M1 Air). Fine for approvals, slow for fast UIs.
- Conservative by design: if the screen read and the record checks disagree, the agent does nothing.
