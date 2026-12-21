"""Thin wrapper around VisionPsy2 850M (Hugging Face Transformers).

Follows the official example: image first, then the question, and
enable_thinking=False. Every call is logged so a run can be replayed.
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass, field

MODEL_ID = os.environ.get("VISIONPSY_MODEL", "qvac/VisionPsy2-850M")
# Pinned Hugging Face commit, so results can be repeated with the exact weights.
REVISION = os.environ.get("VISIONPSY_REVISION", "f394118eec4441c9a3f3e282402778f550ca8241")


@dataclass
class Call:
    purpose: str
    question: str
    answer: str
    seconds: float
    image: str = ""


@dataclass
class VisionModel:
    device: str = ""
    calls: list[Call] = field(default_factory=list)

    def __post_init__(self) -> None:
        import torch
        from transformers import AutoModelForImageTextToText, AutoProcessor

        if not self.device:
            if torch.cuda.is_available():
                self.device = "cuda"
            elif torch.backends.mps.is_available():
                self.device = "mps"
            else:
                self.device = "cpu"
        dtype = torch.float32 if self.device == "cpu" else torch.bfloat16
        self._torch = torch
        self.processor = AutoProcessor.from_pretrained(MODEL_ID, revision=REVISION)
        self.model = (
            AutoModelForImageTextToText.from_pretrained(MODEL_ID, revision=REVISION, dtype=dtype).to(self.device).eval()
        )

    def ask(self, image, question: str, purpose: str, max_new_tokens: int = 200, image_name: str = "") -> str:
        """image: PIL.Image or a file path."""
        content = [{"type": "image", "image": image} if not isinstance(image, str) else {"type": "image", "url": image}]
        content.append({"type": "text", "text": question})
        messages = [{"role": "user", "content": content}]
        inputs = self.processor.apply_chat_template(
            messages,
            add_generation_prompt=True,
            tokenize=True,
            return_dict=True,
            return_tensors="pt",
            enable_thinking=False,
        ).to(self.device)
        t0 = time.time()
        with self._torch.no_grad():
            out = self.model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
        answer = self.processor.decode(out[0, inputs["input_ids"].shape[1]:], skip_special_tokens=True).strip()
        self.calls.append(Call(purpose, question, answer, round(time.time() - t0, 2), image_name))
        return answer
