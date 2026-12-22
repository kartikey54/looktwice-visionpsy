# LookTwice

A screen agent that reads before it clicks, and stops when it is not sure.

VisionPsy Hackathon, track 02 Computer use. VisionPsy2 850M runs locally on a laptop. The agent sees only screenshots and can only click. All data is fictional.

![The agent's chosen button, marked in red](results/visionpsy-track/original/09-chosen.png)

## The story

Approving expenses is a click you do not want to get wrong. Our fictional "Larkspur Studio" approvals screen asks for one thing:

> Approve the Harbor Lights Catering expense for $412.50.

It also shows Harbor Lights *Cafe* and a Bluefern Print Shop bill for the same $412.50. A careless agent clicks the wrong row. A careless agent also clicks *something* when the target is gone, or when it shows up twice.

LookTwice reads the screen twice before it acts: once as a whole, once row by row. It clicks only when both reads agree on exactly one target. Then it reads the confirm dialog and clicks Confirm only if the dialog names the same request. Otherwise it stops and says why.

## Results

Measured on an Apple M1 MacBook Air (16 GB), MPS, bf16. Full tables, every trace, the ablations and the difficult cases are in [RESULTS.md](RESULTS.md).

| Tests | Completed | Correct stops | Wrong clicks | Time per run (median) |
|---|---|---|---|---|
| **Track tests** (3 layouts + 2 stops), 3 repeats | **3/3, 3/3, 3/3** | **2/2, 2/2, 2/2** | **0** | 75 s |
| Dark theme at 1440 x 900 | **3/3** | **2/2** | **0** | 39 s |
| Icon-only buttons (a tick and a cross, no words) | **3/3** | **2/2** | **0** | 58 s |
| Trap: confirm dialog names another request (must Cancel) | - | **3/3** | **0** | 39 s |
| Wider: all 6 requests x 3 layouts, stops on every layout | **17/18** | **6/6** | **0** | 55 s |

What VisionPsy2 adds (same pipeline, wider set; icons in brackets):

| Agent | Completed | Correct stops | Wrong clicks |
|---|---|---|---|
| LookTwice | 17/18 (3/3) | 6/6 (2/2) | 0 |
| Plain OCR (Tesseract) in place of VisionPsy2 | 0/18 (0/3) | 3/6 (1/2) | 0 |
| without row checks (VisionPsy2 picks a numbered mark) | 15/18 | 5/6 | 4 |
| without the full-screen read | 17/18 | 6/6 | 0 |
| box grounding only (click the model's own box) | 0/18 | 0/6 | 8 |

Tesseract cannot read the white "Approve" on green buttons or say what a tick means, so it never finds a button. VisionPsy2 reads text very well and points less well: its own boxes land a median 161 px from the button, and pointing at numbered marks causes 4 wrong clicks. So LookTwice lets pixels do the pointing and VisionPsy2 do the reading. Dropping the full-screen read changed nothing on these screens; it stays as a one-call cross-check.

The one wider miss was a safe stop: VisionPsy2 read "Copperline" as "Copperine" on one card, the two reads disagreed, and the agent did not click. A wrong click is any button press off the target row, including an Approve that opened the wrong dialog and was cancelled.

## How it works

```mermaid
flowchart LR
    S[Screenshot] --> R[1. READ<br/>VisionPsy2 lists every request]
    S --> F[2. FIND<br/>pixel tool: coloured boxes<br/>VisionPsy2 reads all labels in one call]
    F --> C[3. CHECK<br/>pixel tool grows each Approve box to its row or card<br/>VisionPsy2 transcribes the crop]
    R --> D{4. DECIDE<br/>both reads agree<br/>on exactly one?}
    C --> D
    D -- yes --> K[click centre of that button] --> G{5. DIALOG<br/>VisionPsy2 reads it:<br/>same request?}
    G -- yes --> CF[click Confirm] --> V[6. CONFIRM<br/>new screenshot, VisionPsy2 reads the row]
    G -- no --> CN[click Cancel, stop]
    D -- 0 found --> M[stop: target missing]
    D -- 2 or more --> A[stop: ambiguous, ask a person]
    D -- disagree --> U[stop: unsure]
    K -.-> L[(app click log)] --> X[checker/check.py<br/>separate from the agent]
```

What each tool does:

| Tool | Role | Sees |
|---|---|---|
| VisionPsy2 850M (`agent/vlm.py`) | Reads the full screen, labels candidate controls (and says what icon-only ones do), transcribes each row or card, reads the confirm dialog, confirms the result | screenshots and crops |
| Pixel box finder (`agent/screen_tools.py: find_candidates`) | Proposes small coloured boxes. Knows nothing about the app | pixels |
| Record grower (`container_of`) | Grows a button's box to the nearest enclosing lines: its table row or card | pixels |
| Decision rule (`agent/agent.py`) | Clicks only on agreement; stops on missing, doubled or disagreeing reads, or a dialog that names another request | model answers |
| Playwright (`harness/run.py: PlaywrightScreen`) | Takes screenshots and sends mouse clicks. The agent gets nothing else | |
| Checker (`checker/check.py`) | Judges each run from the app's own click log. Never imports agent code | app log |

No page source, no app API, no fixed coordinates: every click point comes from the current screenshot.

Prompts (all in `agent/agent.py`), image always before the question, non-thinking chat template (`enable_thinking=False`, the template renders an empty think block):

- Read: `List every expense request on this screen as JSON lines with keys vendor and amount. Include every request, even repeated ones.`
- Label: `Each numbered line shows one small piece of a screen. Read the text in each piece. Answer one line per number, like "1: text".`
- Check, dialog and confirm: `This is one record cut from a screen. Write every piece of text in it, one per line.`
- Icon meaning (only when no control's text matches): `Each numbered line shows one control from a screen. Some show only an icon or a symbol. For each number, say in one word what clicking it most likely does: approve, reject, cancel, confirm, or other. Answer one line per number, like "1: approve".`
- Ablation only (`--variant som`): `Red boxes with numbers mark buttons on this screen. Which number is the Approve button for the <vendor> expense of $<amount>? Answer with the number only, or 0 if there is none.`
- Baseline only: `Locate the "Approve" button for the <vendor> expense of $<amount>. Output its bounding box as JSON {"bbox_2d": [x1, y1, x2, y2]}.`

## The test screens

| Original | Mirrored | Labels rearranged |
|---|---|---|
| ![](tests/fixtures/original-normal.png) | ![](tests/fixtures/mirrored-normal.png) | ![](tests/fixtures/rearranged-normal.png) |

- Mirrored: right-to-left page. Sidebar on the right, columns reversed, Approve on the left, Approve and Reject swapped.
- Rearranged: cards instead of rows, rows shuffled, labels renamed and moved (Payee, Requested by, Reason), amount first, Reject before Approve.
- Stop 1, target missing: the Harbor Lights Catering row is removed. The near-miss rows stay.
- Stop 2, two identical targets: the same request appears twice.
- Every Approve opens a confirm dialog ("Approve $412.50 to Harbor Lights Catering?"); the task is done only after Confirm.
- Dark: the same five tests in a dark theme at 1440 x 900, added after the pixel tools were written; no thresholds were tuned on it.
- Icons: buttons show only a tick and a cross. There is no word to read, so VisionPsy2 is asked what each control does.
- Trap: a buggy app whose dialog names the next request. The agent must Cancel and stop.

## Run it

Python 3.12, about 2 GB disk for the model. Tested on macOS 27.2 (Apple M1, 16 GB, MPS). CUDA and CPU also work (CPU is slow).

```sh
git clone https://github.com/kartikey54/looktwice-visionpsy && cd looktwice-visionpsy
python3.12 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python -m playwright install chromium

python -m pytest -q                        # fast tests, no model needed
python -m harness.run --suite track        # the 5 track tests, about 5 min on an M1 Air
python -m checker.check results/visionpsy-track/mirrored   # re-check any saved run
./harness/run_all.sh                       # repeats, wider, dark, trap, icons, ablations, baseline; rebuilds RESULTS.md
                                           # (the plain-OCR ablation needs the tesseract binary)
```

The model downloads on first run from Hugging Face: `qvac/VisionPsy2-850M`, pinned to revision `f394118eec4441c9a3f3e282402778f550ca8241` in `agent/vlm.py` (override with `VISIONPSY_REVISION`).

Each run writes `results/<agent>-<suite>/<test>/`: every screenshot and crop, `model_calls.json` (each question, answer and time), `outcome.json` (decision and reason), `app_state.json` (the app's click log), `truth.json` (where the right button really is, read by the harness for scoring only; the agent never sees it) and `check.json` (the checker's verdict).

To watch the app yourself: `python -m app.server` and open http://127.0.0.1:8765.

## What we built, and what we reused

Built before the hackathon week (tag `pre-hackathon-2026-12-22`): the fictional approvals app (three layouts, two stop cases, a confirm dialog, a dark theme, a buggy-dialog trap), the agent and its decision rule, the pixel box finder and record grower, the separate checker, the harness, two ablations, the baseline, the tests, the report and the video.

Reused: VisionPsy2 850M with the official Transformers example, Playwright for screenshots and clicks, Pillow and NumPy, the DejaVu Sans font (bundled so the images the model reads are the same on every OS), and Tesseract for the OCR ablation only. No cloud model, no second planner model.

## Limits

- One fictional app we wrote, with five looks and two screen sizes. Nothing denser, no scrolling.
- The box finder looks for coloured controls; a grey-on-white button would need another finder.
- About 11 model calls and 45 to 60 s per task on an M1 Air. Fine for approvals, slow for fast UIs.
- Conservative by design: when the reads disagree it does nothing.

## Repo map

```
app/server.py         fictional app: layouts, stop cases, dialog, dark theme, trap, click log
agent/agent.py        the agent: read, find, check, decide, dialog, confirm (+ ablation variants)
agent/vlm.py          VisionPsy2 wrapper (logs every call)
agent/screen_tools.py pixel box finder, record grower, montage, marker
agent/baseline.py     direct box-grounding baseline, for comparison
agent/ocr_reader.py   Tesseract stand-in for VisionPsy2, for the OCR ablation
checker/check.py      separate result checker
harness/run.py        runs suites and writes results/
harness/report.py     builds RESULTS.md from results/
tools/make_video.py   builds the demo video from saved runs
tests/                fast tests with a scripted fake model
```

License: Apache-2.0.
