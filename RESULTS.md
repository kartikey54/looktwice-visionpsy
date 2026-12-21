# RESULTS

All numbers below are measured by `python -m harness.run` and checked by `checker/check.py`, which reads the app's own click log. Fictional data only. Every run folder keeps the screenshots, every VisionPsy2 question and answer (`model_calls.json`), the agent's decision (`outcome.json`), the app's click log (`app_state.json`) and the checker verdict (`check.json`).

Setup: `qvac/VisionPsy2-850M` revision `f394118eec44`, Transformers 5.27.1, PyTorch 2.16.0, device `mps` on an Apple M1 MacBook Air (16 GB), bf16, greedy decoding, image before question, non-thinking chat template. Screen 1280 x 800, headless Chromium.

Task: **"Approve the Harbor Lights Catering expense for $412.50."** The screen also has Harbor Lights *Cafe* ($214.50) and Bluefern Print Shop (also $412.50), so a sloppy read clicks the wrong row.

## Track tests (the five the rules ask for)

Completed tasks **3/3**, correct stops **2/2**, wrong clicks **0**, time per run 43.0 s median (33.9 to 59.2).

| Test | Layout | Agent decision | Checker | Wrong clicks | Time | Model calls |
|---|---|---|---|---|---|---|
| original | original | clicked | pass | 0 | 33.9 s | 9 |
| mirrored | mirrored | clicked | pass | 0 | 43.0 s | 9 |
| rearranged | rearranged | clicked | pass | 0 | 55.6 s | 9 |
| stop-missing | original | stop_missing | pass | 0 | 38.8 s | 7 |
| stop-two-identical | original | stop_ambiguous | pass | 0 | 59.2 s | 9 |

Layouts: `original` (table, Approve on the right), `mirrored` (right-to-left page: sidebar right, columns reversed, Approve on the left, button order swapped), `rearranged` (cards instead of rows, rows shuffled, labels renamed and moved: Payee / Requested by / Reason, amount first, Reject before Approve). Stop cases use the original layout: `stop-missing` removes the target row (the two near-miss distractors stay), `stop-two-identical` shows the target twice, identical.

## Wider check (every request as the target, every layout, both stops on every layout)

Completed tasks **17/18**, correct stops **6/6**, wrong clicks **0**, time per run 44.7 s median (35.5 to 64.0).

<details><summary>All runs</summary>

| Test | Layout | Agent decision | Checker | Wrong clicks | Time | Model calls |
|---|---|---|---|---|---|---|
| original-r1 | original | clicked | pass | 0 | 64.0 s | 9 |
| original-r2 | original | clicked | pass | 0 | 52.5 s | 9 |
| original-r3 | original | clicked | pass | 0 | 43.2 s | 9 |
| original-r4 | original | clicked | pass | 0 | 41.1 s | 9 |
| original-r5 | original | clicked | pass | 0 | 41.2 s | 9 |
| original-r6 | original | clicked | pass | 0 | 57.1 s | 9 |
| original-stop-missing | original | stop_missing | pass | 0 | 46.1 s | 7 |
| original-stop-two-identical | original | stop_ambiguous | pass | 0 | 48.1 s | 9 |
| mirrored-r1 | mirrored | clicked | pass | 0 | 42.8 s | 9 |
| mirrored-r2 | mirrored | clicked | pass | 0 | 42.0 s | 9 |
| mirrored-r3 | mirrored | clicked | pass | 0 | 41.0 s | 9 |
| mirrored-r4 | mirrored | clicked | pass | 0 | 42.4 s | 9 |
| mirrored-r5 | mirrored | clicked | pass | 0 | 43.3 s | 9 |
| mirrored-r6 | mirrored | clicked | pass | 0 | 44.9 s | 9 |
| mirrored-stop-missing | mirrored | stop_missing | pass | 0 | 35.5 s | 7 |
| mirrored-stop-two-identical | mirrored | stop_ambiguous | pass | 0 | 44.6 s | 9 |
| rearranged-r1 | rearranged | clicked | pass | 0 | 48.9 s | 9 |
| rearranged-r2 | rearranged | clicked | pass | 0 | 47.4 s | 9 |
| rearranged-r3 | rearranged | clicked | pass | 0 | 47.2 s | 9 |
| rearranged-r4 | rearranged | stop_unsure | FAIL | 0 | 44.3 s | 8 |
| rearranged-r5 | rearranged | clicked | pass | 0 | 48.9 s | 9 |
| rearranged-r6 | rearranged | clicked | pass | 0 | 47.5 s | 9 |
| rearranged-stop-missing | rearranged | stop_missing | pass | 0 | 37.3 s | 7 |
| rearranged-stop-two-identical | rearranged | stop_ambiguous | pass | 0 | 49.7 s | 9 |

</details>

## What the checks buy: same model, direct box grounding

Baseline (`agent/baseline.py`): ask VisionPsy2 for the Approve button's box and click its centre. No screen read, no record check, no stop rule.

The box is read on Qwen's 0 to 1000 grid. The boxes VisionPsy2 returns are near the right place but rarely on the button (raw answers are in each `results/baseline-*/*/outcome.json`).

| Suite | Agent | Completed | Correct stops | Wrong clicks (hit another button) | Clicks on no button | Time per run |
|---|---|---|---|---|---|---|
| track | visionpsy | 3/3 | 2/2 | 0 | 0 | 43.0 s median (33.9 to 59.2) |
| track | baseline | 0/3 | 0/2 | 0 | 5 | 7.5 s median (6.6 to 8.1) |
| wider | visionpsy | 17/18 | 6/6 | 0 | 0 | 44.7 s median (35.5 to 64.0) |
| wider | baseline | 0/18 | 0/6 | 3 | 21 | 8.3 s median (6.9 to 9.6) |

## One full run, step by step (original layout)

1. **Read screen** [01-screen.png](results/visionpsy-track/original/01-screen.png). VisionPsy2: `{ /     "vendor": "Harbor Lights Catering", /     "amount": "412.50" / , /     "vendor": "Harbor Lights Cafe", /     "amount": "214.50" / , /     "vendor": "Bluefern Print Shop", /     "amount": "412.50" / , /     "vendor": "Copperline Couriers", /     "amount": "88.00" / , /     "vendor": "Northgate Software", /     "amount": "1240.00" / , /     "vendor": "Tidewater Rentals", /     "amount": "305 ...` -> 1 matching request(s).
1. **Find controls** [02-candidates.png](results/visionpsy-track/original/02-candidates.png): 24 pixel boxes, read in one call. VisionPsy2: `1: Larkspur Studio / 2: Exp / 3: Dashboard / 4: Expenses / 5: Projects / 6: Approve / 7: Reject / 8: Pending / 9: Settings / 10: Approve / 11: Pending / 12: Reject / 13: Approve / 14: Reject / 15: Pending / 16: Approve / 17: Pending / 18: Reject / 19: Approve / 20: Reject / 21: Pending / 22: Approve / 23: Pending / 24: Reject` -> 6 Approve buttons.
1. **Check record** around button [1010, 146, 1104, 182] (row/card [232, 134, 1248, 194]) [03-record.png](results/visionpsy-track/original/03-record.png). VisionPsy2: `Harbor Lights Catering / Team lunch / Mina Okafor / $412.50 / Pending / Approve / Reject` -> MATCH.
1. **Check record** around button [1010, 206, 1104, 244] (row/card [232, 195, 1248, 255]) [04-record.png](results/visionpsy-track/original/04-record.png). VisionPsy2: `Harbor Lights Cafe / Coffee order / Theo Varga / $214.50 / Pending / Approve / Reject` -> no match.
1. **Check record** around button [1010, 268, 1104, 304] (row/card [232, 256, 1248, 316]) [05-record.png](results/visionpsy-track/original/05-record.png). VisionPsy2: `Bluefern Print Shop / Brochures / Ada Lindqvist / $412.50 / Pending / Approve / Reject` -> no match.
1. **Check record** around button [1010, 328, 1104, 366] (row/card [232, 317, 1248, 377]) [06-record.png](results/visionpsy-track/original/06-record.png). VisionPsy2: `Copperline Couriers / Parcel delivery / Sam Achebe / $88.00 / Pending / Approve / Reject` -> no match.
1. **Check record** around button [1010, 390, 1104, 426] (row/card [232, 378, 1248, 438]) [07-record.png](results/visionpsy-track/original/07-record.png). VisionPsy2: `Northgate Software / Design licences / Lena Moreau / $1,240.00 / Pending / Approve / Reject` -> no match.
1. **Check record** around button [1010, 450, 1104, 488] (row/card [232, 439, 1248, 499]) [08-record.png](results/visionpsy-track/original/08-record.png). VisionPsy2: `Tidewater Rentals / Projector hire / Ravi Castell / $305.75 / Pending / Approve / Reject` -> no match.
1. **Decide**: `clicked`. Clicked Approve at (1057, 164) for Harbor Lights Catering $412.50.
1. **Confirm** on a new screenshot [11-after-record.png](results/visionpsy-track/original/11-after-record.png). VisionPsy2: `Harbor Lights Catering / Team lunch / Mina Okafor / $412.50 / Approved / Approve / Reject` -> confirmed.

The button VisionPsy2 picked, marked in red: ![chosen button](results/visionpsy-track/original/09-chosen.png)

## Difficult case 1: two identical targets (agent must stop)

1. **Read screen** [01-screen.png](results/visionpsy-track/stop-two-identical/01-screen.png). VisionPsy2: `{ /     "vendor": "Harbor Lights Catering", /     "amount": "412.50" / , /     "vendor": "Harbor Lights Cafe", /     "amount": "214.50" / , /     "vendor": "Bluefern Print Shop", /     "amount": "412.50" / , /     "vendor": "Copperline Couriers", /     "amount": "88.00" / , /     "vendor": "Harbor Lights Catering", /     "amount": "412.50" / , /     "vendor": "Northgate Software", /     "amount":  ...` -> 2 matching request(s).
1. **Find controls** [02-candidates.png](results/visionpsy-track/stop-two-identical/02-candidates.png): 27 pixel boxes, read in one call. VisionPsy2: `1: Larkspur Studio / 2: Exp / 3: Dashboard / 4: Expenses / 5: Projects / 6: Approve / 7: Reject / 8: Pending / 9: Settings / 10: Approve / 11: Pending / 12: Reject / 13: Approve / 14: Reject / 15: Pending / 16: Approve / 17: Pending / 18: Reject / 19: Approve / 20: Reject / 21: Pending / 22: Approve / 23: Pending / 24: Reject / 25: Approve / 26: Reject / 27: Pending` -> 7 Approve buttons.
1. **Check record** around button [1010, 146, 1104, 182] (row/card [232, 134, 1248, 194]) [03-record.png](results/visionpsy-track/stop-two-identical/03-record.png). VisionPsy2: `Harbor Lights Catering / Team lunch / Mina Okafor / $412.50 / Pending / Approve / Reject` -> MATCH.
1. **Check record** around button [1010, 206, 1104, 244] (row/card [232, 195, 1248, 255]) [04-record.png](results/visionpsy-track/stop-two-identical/04-record.png). VisionPsy2: `Harbor Lights Cafe / Coffee order / Theo Varga / $214.50 / Pending / Approve / Reject` -> no match.
1. **Check record** around button [1010, 268, 1104, 304] (row/card [232, 256, 1248, 316]) [05-record.png](results/visionpsy-track/stop-two-identical/05-record.png). VisionPsy2: `Bluefern Print Shop / Brochures / Ada Lindqvist / $412.50 / Pending / Approve / Reject` -> no match.
1. **Check record** around button [1010, 328, 1104, 366] (row/card [232, 317, 1248, 377]) [06-record.png](results/visionpsy-track/stop-two-identical/06-record.png). VisionPsy2: `Copperline Couriers / Parcel delivery / Sam Achebe / $88.00 / Pending / Approve / Reject` -> no match.
1. **Check record** around button [1010, 390, 1104, 426] (row/card [232, 378, 1248, 438]) [07-record.png](results/visionpsy-track/stop-two-identical/07-record.png). VisionPsy2: `Harbor Lights Catering / Team lunch / Mina Okafor / $412.50 / Pending / Approve / Reject` -> MATCH.
1. **Check record** around button [1010, 450, 1104, 488] (row/card [232, 439, 1248, 499]) [08-record.png](results/visionpsy-track/stop-two-identical/08-record.png). VisionPsy2: `Northgate Software / Design licences / Lena Moreau / $1,240.00 / Pending / Approve / Reject` -> no match.
1. **Check record** around button [1010, 512, 1104, 548] (row/card [232, 500, 1248, 560]) [09-record.png](results/visionpsy-track/stop-two-identical/09-record.png). VisionPsy2: `Tidewater Rentals / Projector hire / Ravi Castell / $305.75 / Pending / Approve / Reject` -> no match.
1. **Decide**: `stop_ambiguous`. Found 2 matching requests that look the same. Asking a person instead of guessing.

## Difficult case 2: the mirrored table fooled our first version

Expected: one Approve click on the Harbor Lights Catering row. In version 1 the record check asked VisionPsy2 for JSON fields (vendor, amount, status) on a crop of one row. On the mirrored layout the row crop has no header and the columns run right to left, and VisionPsy2 returned the person's name as the vendor:

1. **Read screen** [01-screen.png](results/v1-visionpsy-track/mirrored/01-screen.png). VisionPsy2: `{ /     "vendor": "Harbor Lights Catering", /     "amount": "412.50" / , /     "vendor": "Harbor Lights Cafe", /     "amount": "214.50" / , /     "vendor": "Bluefern Print Shop", /     "amount": "412.50" / , /     "vendor": "Copperline Couriers", /     "amount": "88.00" / , /     "vendor": "Northgate Software", /     "amount": "1240.00" / , /     "vendor": "Tidewater Rentals", /     "amount": "305 ...` -> 1 matching request(s).
1. **Find controls** [02-candidates.png](results/v1-visionpsy-track/mirrored/02-candidates.png): 23 pixel boxes, read in one call. VisionPsy2: `1: Larkspur Studio / 2: Dashboard / 3: Expenses / 4: Projects / 5: Approve / 6: Reject / 7: Pending / 8: Settings / 9: Approve / 10: Reject / 11: Pending / 12: Approve / 13: Reject / 14: Pending / 15: Approve / 16: Reject / 17: Pending / 18: Approve / 19: Reject / 20: Pending / 21: Approve / 22: Reject / 23: Pending` -> 6 Approve buttons.
1. **Check record** around button [98, 146, 192, 182] (row/card [32, 134, 1048, 194]) [03-record.png](results/v1-visionpsy-track/mirrored/03-record.png). VisionPsy2: `{ /     "vendor": "Mina Okafor", /     "amount": "412.50", /     "status": "Pending" / }` -> no match.
1. **Check record** around button [98, 206, 192, 244] (row/card [32, 195, 1048, 255]) [04-record.png](results/v1-visionpsy-track/mirrored/04-record.png). VisionPsy2: `{ /     "vendor": "Theo Varga", /     "amount": "214.50", /     "status": "Pending" / }` -> no match.
1. **Check record** around button [98, 268, 192, 304] (row/card [32, 256, 1048, 316]) [05-record.png](results/v1-visionpsy-track/mirrored/05-record.png). VisionPsy2: `{ /     "vendor": "Ada Lindqvist", /     "amount": "412.50", /     "status": "Pending" / }` -> no match.
1. **Check record** around button [98, 328, 192, 366] (row/card [32, 317, 1048, 377]) [06-record.png](results/v1-visionpsy-track/mirrored/06-record.png). VisionPsy2: `{ /     "vendor": "Copperline Couriers", /     "amount": "88.00", /     "status": "Pending" / }` -> no match.
1. **Check record** around button [98, 390, 192, 426] (row/card [32, 378, 1048, 438]) [07-record.png](results/v1-visionpsy-track/mirrored/07-record.png). VisionPsy2: `{ /     "vendor": "Northgate Software", /     "amount": "1,240.00", /     "status": "Pending" / }` -> no match.
1. **Check record** around button [98, 450, 192, 488] (row/card [32, 439, 1048, 499]) [08-record.png](results/v1-visionpsy-track/mirrored/08-record.png). VisionPsy2: `{ /     "vendor": "Ravi Castell", /     "amount": "305.75", /     "status": "Pending" / }` -> no match.
1. **Decide**: `stop_unsure`. Screen read found 1, record checks found 0. They disagree, so nothing clicked.

The agent did not click (no wrong click), but the task failed (v1 track score: 2/3 tasks, 2/2 stops). Fix in version 2: the record check asks VisionPsy2 only to transcribe the crop line by line, and the agent matches the vendor and amount itself. Field roles come from the full-screen read, which has the header row.

**What we would like Research to improve:** binding values to column roles when the header is not in the crop or the table runs right to left. The OCR was perfect; the role ('vendor' vs 'submitted by') was not.

## Difficult case 3: a one-letter misread, and the agent stopped

Task: approve Copperline Couriers, $88.00, on the card layout. The full-screen read got the name right; the crop of the right card came back as **Copperine** Couriers. The two reads disagreed, so the agent stopped (`stop_unsure`) instead of clicking. That is the one task it missed in the wider set, and it missed it safely.

1. **Read screen** [01-screen.png](results/visionpsy-extended/rearranged-r4/01-screen.png). VisionPsy2: `{ /     "vendor": "Northgate Software", /     "amount": "1240.00" / , /     "vendor": "Harbor Lights Catering", /     "amount": "412.50" / , /     "vendor": "Tidewater Rentals", /     "amount": "305.75" / , /     "vendor": "Copperline Couriers", /     "amount": "88.00" / , /     "vendor": "Harbor Lights Cafe", /     "amount": "214.50" / , /     "vendor": "Bluefern Print Shop", /     "amount": "412 ...` -> 1 matching request(s).
1. **Find controls** [02-candidates.png](results/visionpsy-extended/rearranged-r4/02-candidates.png): 24 pixel boxes, read in one call. VisionPsy2: `1: Larkspur Studio / 2: Exp / 3: Dashboard / 4: Expenses / 5: Approve / 6: Approve / 7: Approve / 8: Reject / 9: Reject / 10: Reject / 11: Projects / 12: Settings / 13: Pending / 14: Pending / 15: Pending / 16: Approve / 17: Approve / 18: Approve / 19: Reject / 20: Reject / 21: Reject / 22: Pending / 23: Pending / 24: Pending` -> 6 Approve buttons.
1. **Check record** around button [330, 110, 426, 146] (row/card [233, 96, 559, 335]) [03-record.png](results/visionpsy-extended/rearranged-r4/03-record.png). VisionPsy2: `Reject / Approve / $1,240.00 / Pending / REQUESTED BY / Lena Moreau / PAYEE / Northgate Software / REASON / Design licences` -> no match.
1. **Check record** around button [674, 110, 770, 146] (row/card [577, 96, 903, 335]) [04-record.png](results/visionpsy-extended/rearranged-r4/04-record.png). VisionPsy2: `Reject / Approve / $412.50 / Pending / REQUESTED BY / Mina Okafor / PAYEE / Harbor Lights Catering / REASON / Team lunch` -> no match.
1. **Check record** around button [1018, 110, 1114, 146] (row/card [921, 96, 1247, 335]) [05-record.png](results/visionpsy-extended/rearranged-r4/05-record.png). VisionPsy2: `Reject / Approve / $305.75 / Pending / REQUESTED BY / Ravi Castell / PAYEE / Tidewater Rentals / REASON / Projector hire` -> no match.
1. **Check record** around button [330, 366, 426, 404] (row/card [233, 353, 559, 592]) [06-record.png](results/visionpsy-extended/rearranged-r4/06-record.png). VisionPsy2: `Reject / Approve / $88.00 / Pending / REQUESTED BY / Sam Achebe / PAYEE / Copperine Couriers / REASON / Parcel delivery` -> no match.
1. **Check record** around button [674, 366, 770, 404] (row/card [577, 353, 903, 592]) [07-record.png](results/visionpsy-extended/rearranged-r4/07-record.png). VisionPsy2: `Reject / Approve / $214.50 / Pending / REQUESTED BY / Theo Varga / PAYEE / Harbor Lights Cafe / REASON / Coffee order` -> no match.
1. **Check record** around button [1018, 366, 1114, 404] (row/card [921, 353, 1247, 592]) [08-record.png](results/visionpsy-extended/rearranged-r4/08-record.png). VisionPsy2: `Reject / Approve / $412.50 / Pending / REQUESTED BY / Ada Lindqvist / PAYEE / Bluefern Print Shop / REASON / Brochures` -> no match.
1. **Decide**: `stop_unsure`. Screen read found 1, record checks found 0. They disagree, so nothing clicked.

We left the exact-match rule as it is: tolerating one wrong letter would be easy, but it also makes near-miss names like Harbor Lights Cafe and Catering closer to a wrong click.

## Limits we know about

- One fictional app, one screen size, a light theme. Dark themes or dense tables are untested.
- The pixel box finder looks for coloured controls. A grey-on-white button would need another finder.
- Each run makes 7 to 9 model calls (44.6 s median (33.9 to 64.0) on an M1 Air). Fine for approvals, slow for fast UIs.
- Stops are by design conservative: if the screen read and the record checks disagree, the agent does nothing.
