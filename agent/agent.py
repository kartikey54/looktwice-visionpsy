"""Screen agent: reads the screen with VisionPsy2, clicks only when sure.

The agent gets a Screen with exactly two abilities: screenshot() and
click(x, y). It never reads the page source, never calls the app's API and
has no fixed coordinates. Every point it clicks comes from the current
screenshot.

Pipeline (one task):
  1. READ     VisionPsy2 lists every request on the screen (vendor, amount).
  2. FIND     pixel tool proposes small coloured boxes; VisionPsy2 reads the
              text of all of them in one call (a numbered montage).
  3. CHECK    for every box whose text is the wanted button, a pixel tool
              grows the box to its row or card; VisionPsy2 reads that crop.
  4. DECIDE   click only if the full-screen read and the crop reads agree on
              exactly one match. Missing or doubled targets stop the agent.
  5. DIALOG   if a confirm dialog opens, read it; click Confirm only if it
              names the same request, else Cancel and stop.
  6. CONFIRM  re-read the same row or card after the click.
"""
from __future__ import annotations

import json
import re
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Protocol

from PIL import Image

from .screen_tools import Box, container_of, find_candidates, mark, montage


class Screen(Protocol):
    def screenshot(self) -> Image.Image: ...

    def click(self, x: int, y: int) -> None: ...


@dataclass
class Task:
    button: str
    vendor: str
    amount: str

    @property
    def text(self) -> str:
        return f'{self.button} the {self.vendor} expense for ${self.amount}.'


@dataclass
class Outcome:
    decision: str  # "clicked" | "stop_missing" | "stop_ambiguous" | "stop_unsure"
    reason: str
    click: list[int] | None = None
    confirmed: bool | None = None
    seconds: float = 0.0
    steps: list[dict] = field(default_factory=list)


def norm_vendor(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def norm_amount(s: str) -> str:
    s = re.sub(r"[^0-9.]", "", str(s))
    try:
        return f"{float(s):.2f}"
    except ValueError:
        return ""


def parse_records(text: str) -> list[tuple[str, str]]:
    """Pull (vendor, amount) pairs out of loose JSON the model writes."""
    vendors = re.findall(r'"(?:vendor|payee|company)"\s*:\s*"([^"]+)"', text, flags=re.I)
    amounts = re.findall(r'"amount"\s*:\s*"?\$?([0-9][0-9,]*\.?[0-9]*)', text, flags=re.I)
    return list(zip(vendors, amounts))


def record_has(text: str, vendor: str, amount: str) -> bool:
    """True if the OCR lines of one record contain both the vendor and the amount.

    Deliberately does not trust field names: in a mirrored table without its
    header row the model can call a person's name the vendor (seen in v1).
    """
    flat = norm_vendor(text)
    amounts = {norm_amount(m) for m in re.findall(r"\$?\s*([0-9][0-9,]*\.[0-9]{2})", text)}
    return norm_vendor(vendor) in flat and norm_amount(amount) in amounts


def parse_labels(text: str) -> dict[int, str]:
    out = {}
    for m in re.finditer(r"^\s*(\d+)\s*[:.)]\s*(.+?)\s*$", text, flags=re.M):
        out[int(m.group(1))] = m.group(2)
    return out


READ_Q = (
    "List every expense request on this screen as JSON lines with keys vendor and amount. "
    "Include every request, even repeated ones."
)
OCR_Q = (
    'Each numbered line shows one small piece of a screen. Read the text in each piece. '
    'Answer one line per number, like "1: text".'
)
CROP_Q = "This is one record cut from a screen. Write every piece of text in it, one per line."


SOM_Q = (
    "Red boxes with numbers mark buttons on this screen. Which number is the {button} button for the "
    "{vendor} expense of ${amount}? Answer with the number only, or 0 if there is none."
)
MEANING_Q = (
    "Each numbered line shows one control from a screen. Some show only an icon or a symbol. "
    "For each number, say in one word what clicking it most likely does: approve, reject, cancel, confirm, "
    'or other. Answer one line per number, like "1: approve".'
)
VARIANTS = ("full", "no_read", "som", "ocr")


class Agent:
    """variant: "full" (default), or an ablation:
    "no_read"  decide from the row/card checks only (skip the full-screen read)
    "som"      skip the row/card checks; VisionPsy2 picks a numbered mark instead
    "ocr"      plain OCR (Tesseract) in place of VisionPsy2: no full-screen read, no icon meaning
    """

    def __init__(self, model, out_dir: Path | None = None, variant: str = "full"):
        assert variant in VARIANTS
        self.model = model
        self.out_dir = out_dir
        self.variant = variant
        self._n = 0

    def _save(self, img: Image.Image, name: str) -> str:
        if not self.out_dir:
            return ""
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self._n += 1
        p = self.out_dir / f"{self._n:02d}-{name}.png"
        img.save(p)
        return p.name

    def _ask(self, img, q, purpose, n, name):
        return self.model.ask(img, q, purpose=purpose, max_new_tokens=n, image_name=name)

    def _label(self, shot: Image.Image, steps: list, step: str) -> tuple[list[Box], dict[int, str]]:
        """Pixel boxes plus one VisionPsy2 call that reads every box's text."""
        boxes = find_candidates(shot)
        sheet = montage(shot, boxes)
        sheet_name = self._save(sheet, f"{step}-candidates")
        ans = self._ask(sheet, OCR_Q, f"label candidates ({step})", 12 * len(boxes) + 20, sheet_name)
        labels = parse_labels(ans)
        steps.append({"step": step, "image": sheet_name, "answer": ans, "candidates": len(boxes),
                      "labels": {str(k): v for k, v in labels.items()}})
        self._sheet = (sheet, sheet_name, len(boxes))
        return boxes, labels

    def _meaning(self, steps: list, word: str) -> dict[int, str]:
        """No box says the word (icon-only buttons): ask VisionPsy2 what each control does."""
        sheet, sheet_name, n = self._sheet
        ans = self._ask(sheet, MEANING_Q, "control meaning", 8 * n + 20, sheet_name)
        meanings = parse_labels(ans)
        steps.append({"step": "meaning", "image": sheet_name, "answer": ans,
                      "labels": {str(k): v for k, v in meanings.items()}})
        return meanings

    @staticmethod
    def _with_label(boxes, labels, word: str) -> list[Box]:
        return [b for i, b in enumerate(boxes, 1) if norm_vendor(labels.get(i, "")) == norm_vendor(word)]

    def _som(self, shot, wanted, task, steps) -> Box | None:
        from PIL import ImageDraw

        from .screen_tools import _font
        im = shot.convert("RGB").copy()
        d = ImageDraw.Draw(im)
        f = _font(20)
        for i, b in enumerate(wanted, 1):
            d.rectangle((b.x1 - 4, b.y1 - 4, b.x2 + 4, b.y2 + 4), outline=(230, 0, 0), width=3)
            d.rectangle((b.x1 - 4, b.y1 - 28, b.x1 + 22, b.y1 - 4), fill=(230, 0, 0))
            d.text((b.x1 + 2, b.y1 - 27), str(i), fill="white", font=f)
        name = self._save(im, "marks")
        ans = self._ask(im, SOM_Q.format(button=task.button, vendor=task.vendor, amount=task.amount),
                        "pick mark", 10, name)
        m = re.search(r"\d+", ans)
        k = int(m.group()) if m else 0
        steps.append({"step": "pick", "image": name, "answer": ans, "picked": k})
        return wanted[k - 1] if 1 <= k <= len(wanted) else None

    def run(self, task: Task, screen: Screen) -> Outcome:
        t0 = time.time()
        steps: list[dict] = []
        want_v, want_a = norm_vendor(task.vendor), norm_amount(task.amount)

        def done(decision, reason, **kw) -> Outcome:
            steps.append({"step": "result", "decision": decision, "reason": reason})
            return Outcome(decision, reason, seconds=round(time.time() - t0, 2), steps=steps, **kw)

        shot = screen.screenshot()
        shot_name = self._save(shot, "screen")

        # 1. READ the whole screen
        read_hits = None
        if self.variant not in ("no_read", "ocr"):
            ans = self._ask(shot, READ_Q, "read screen", 400, shot_name)
            records = parse_records(ans)
            read_hits = sum(1 for v, a in records if norm_vendor(v) == want_v and norm_amount(a) == want_a)
            steps.append({"step": "read", "image": shot_name, "answer": ans,
                          "records": records, "matches": read_hits})

        # 2. FIND candidate controls by pixels, label them with one OCR call
        boxes, labels = self._label(shot, steps, "find")
        wanted = self._with_label(boxes, labels, task.button)
        find_step = steps[-1]
        if not wanted and self.variant != "ocr":
            meanings = {k: (v.split() or [""])[0] for k, v in self._meaning(steps, task.button).items()}
            wanted = self._with_label(boxes, meanings, task.button)
        find_step["wanted_buttons"] = [b.as_list() for b in wanted]

        # 3. CHECK the row or card around each wanted button
        hits: list[tuple[Box, Box]] = []
        if self.variant != "som":
            for b in wanted:
                cont = container_of(shot, b)
                crop = shot.crop(tuple(cont.as_list()))
                crop_name = self._save(crop, "record")
                ans = self._ask(crop, CROP_Q, "read record", 120, crop_name)
                ok = record_has(ans, task.vendor, task.amount)
                steps.append({"step": "check", "button": b.as_list(), "record_box": cont.as_list(),
                              "image": crop_name, "answer": ans, "match": ok})
                if ok:
                    hits.append((b, cont))

        # 4. DECIDE
        if self.variant == "som":
            if read_hits == 0:
                return done("stop_missing", f"No '{task.vendor}' request for ${task.amount} on screen. Nothing clicked.")
            if read_hits >= 2:
                return done("stop_ambiguous", f"Found {read_hits} matching requests that look the same. "
                                              "Asking a person instead of guessing.")
            picked = self._som(shot, wanted, task, steps)
            if picked is None:
                return done("stop_unsure", "No mark picked. Nothing clicked.")
            hits = [(picked, container_of(shot, picked))]
        else:
            n_read = len(hits) if read_hits is None else read_hits
            if n_read == 0 and not hits:
                return done("stop_missing", f"No '{task.vendor}' request for ${task.amount} on screen. Nothing clicked.")
            if n_read >= 2 or len(hits) >= 2:
                return done("stop_ambiguous",
                            f"Found {max(n_read, len(hits))} matching requests that look the same. "
                            "Asking a person instead of guessing.")
            if n_read != 1 or len(hits) != 1:
                return done("stop_unsure", f"Screen read found {n_read}, record checks found {len(hits)}. "
                                           "They disagree, so nothing clicked.")

        button, cont = hits[0]
        x, y = button.center
        steps.append({"step": "decide", "decision": "click", "button": button.as_list(),
                      "image": self._save(mark(shot, button), "chosen")})
        screen.click(x, y)
        time.sleep(0.6)
        clicks = [[x, y]]

        # 5. DIALOG: if a confirm dialog opened, check that it names the same request
        dlg = screen.screenshot()
        dlg_name = self._save(dlg, "dialog-screen")
        boxes, labels = self._label(dlg, steps, "dialog")
        steps[-1]["screen"] = dlg_name
        confirms = self._with_label(boxes, labels, "Confirm")
        if confirms:
            cb = confirms[0]
            box = container_of(dlg, cb)
            crop_name = self._save(dlg.crop(tuple(box.as_list())), "dialog")
            ans = self._ask(dlg.crop(tuple(box.as_list())), CROP_Q, "read dialog", 80, crop_name)
            ok = record_has(ans, task.vendor, task.amount)
            steps.append({"step": "dialog-check", "image": crop_name, "answer": ans, "match": ok,
                          "button": cb.as_list(), "dialog_box": box.as_list()})
            if not ok:
                cancels = self._with_label(boxes, labels, "Cancel")
                if cancels:
                    screen.click(*cancels[0].center)
                return done("stop_dialog_mismatch", "The dialog names a different request. Cancelled.",
                            click=clicks[0])
            screen.click(*cb.center)
            clicks.append(list(cb.center))
            time.sleep(0.6)

        # 6. CONFIRM on a fresh screenshot
        after = screen.screenshot()
        after_name = self._save(after, "after")
        crop = after.crop(tuple(cont.as_list()))
        crop_name = self._save(crop, "after-record")
        ans = self._ask(crop, CROP_Q, "confirm", 120, crop_name)
        done_word = {"approve": "approved", "reject": "rejected"}.get(task.button.lower(), task.button)
        confirmed = record_has(ans, task.vendor, task.amount) and done_word.lower() in ans.lower()
        steps.append({"step": "confirm", "image": crop_name, "screen": after_name,
                      "answer": ans, "confirmed": confirmed})
        return done("clicked", f"Clicked {task.button} at ({x}, {y})"
                    + (f", then Confirm at ({clicks[1][0]}, {clicks[1][1]})" if len(clicks) > 1 else "")
                    + f" for {task.vendor} ${task.amount}.", click=[x, y], confirmed=confirmed)


def outcome_json(o: Outcome) -> str:
    return json.dumps(asdict(o), indent=2)
