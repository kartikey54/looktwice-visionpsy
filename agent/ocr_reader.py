"""Plain OCR stand-in for VisionPsy2, used only for the ablation (--variant ocr).

Same ask() interface as VisionModel, but it ignores the question and returns
Tesseract's text for the image. It cannot answer a question about meaning,
so the agent runs without the full-screen read and without the icon fallback.
Needs the `tesseract` binary (brew install tesseract / apt install tesseract-ocr).
"""
from __future__ import annotations

import subprocess
import tempfile
import time
from dataclasses import dataclass, field

from .vlm import Call


@dataclass
class TesseractReader:
    device: str = "cpu (tesseract)"
    calls: list[Call] = field(default_factory=list)

    def ask(self, image, question: str, purpose: str, max_new_tokens: int = 0, image_name: str = "") -> str:
        t0 = time.time()
        with tempfile.NamedTemporaryFile(suffix=".png") as f:
            image.save(f.name)
            out = subprocess.run(["tesseract", f.name, "-", "--psm", "6"], capture_output=True, text=True).stdout
        out = out.strip()
        self.calls.append(Call(purpose, "(tesseract --psm 6)", out, round(time.time() - t0, 2), image_name))
        return out
