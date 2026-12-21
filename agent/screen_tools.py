"""Pixel-only helpers. No page data, no fixed coordinates.

find_candidates() looks at the screenshot pixels and returns boxes around
small coloured blobs (buttons, badges, coloured words). It knows nothing
about the app; VisionPsy2 decides what each box is.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw, ImageFont


@dataclass(frozen=True)
class Box:
    x1: int
    y1: int
    x2: int
    y2: int

    @property
    def center(self) -> tuple[int, int]:
        return ((self.x1 + self.x2) // 2, (self.y1 + self.y2) // 2)

    @property
    def w(self) -> int:
        return self.x2 - self.x1

    @property
    def h(self) -> int:
        return self.y2 - self.y1

    def as_list(self) -> list[int]:
        return [self.x1, self.y1, self.x2, self.y2]


def _colour_mask(img: Image.Image) -> np.ndarray:
    a = np.asarray(img.convert("RGB")).astype(np.float32) / 255.0
    mx, mn = a.max(axis=2), a.min(axis=2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    # coloured and not too dark: buttons, coloured labels, coloured borders
    return (sat > 0.2) & (mx > 0.3)


def _dilate(mask: np.ndarray, rx: int, ry: int) -> np.ndarray:
    out = mask.copy()
    for dx in range(-rx, rx + 1):
        out |= np.roll(mask, dx, axis=1)
    m2 = out.copy()
    for dy in range(-ry, ry + 1):
        out |= np.roll(m2, dy, axis=0)
    return out


def _components(mask: np.ndarray) -> list[Box]:
    """Bounding boxes of 4-connected components (iterative, no scipy)."""
    h, w = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    boxes = []
    ys, xs = np.nonzero(mask)
    for y0, x0 in zip(ys, xs):
        if seen[y0, x0]:
            continue
        stack = [(y0, x0)]
        seen[y0, x0] = True
        x1 = x2 = x0
        y1 = y2 = y0
        while stack:
            y, x = stack.pop()
            x1, x2, y1, y2 = min(x1, x), max(x2, x), min(y1, y), max(y2, y)
            for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((ny, nx))
        boxes.append(Box(int(x1), int(y1), int(x2) + 1, int(y2) + 1))
    return boxes


def find_candidates(img: Image.Image, scale: int = 2) -> list[Box]:
    """Return candidate clickable boxes in screenshot pixel coordinates."""
    small = img.convert("RGB").resize((img.width // scale, img.height // scale))
    mask = _colour_mask(small)
    mask = _dilate(mask, 3, 1)
    boxes = []
    for b in _components(mask):
        bw, bh = b.w * scale, b.h * scale
        if 24 <= bw <= 260 and 14 <= bh <= 64:
            boxes.append(Box(b.x1 * scale, b.y1 * scale, b.x2 * scale, b.y2 * scale))
    boxes.sort(key=lambda b: (b.y1, b.x1))
    return boxes


def _font(size: int):
    for p in ("/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/System/Library/Fonts/Helvetica.ttc",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    return ImageFont.load_default()


def montage(img: Image.Image, boxes: list[Box], pad: int = 4) -> Image.Image:
    """Stack each candidate crop on its own numbered line, for one OCR call."""
    crops = [img.crop((b.x1 - pad, b.y1 - pad, b.x2 + pad, b.y2 + pad)) for b in boxes]
    row_h = max((c.height for c in crops), default=20) + 12
    width = max((c.width for c in crops), default=100) + 90
    sheet = Image.new("RGB", (width, row_h * max(len(crops), 1)), "white")
    d = ImageDraw.Draw(sheet)
    f = _font(22)
    for i, c in enumerate(crops):
        y = i * row_h + 6
        d.text((8, y + (c.height - 22) // 2), f"{i + 1}.", fill="black", font=f)
        sheet.paste(c, (70, y))
    return sheet


def mark(img: Image.Image, box: Box, grow: int = 6) -> Image.Image:
    """Draw a thick red rectangle around one box."""
    out = img.convert("RGB").copy()
    d = ImageDraw.Draw(out)
    d.rectangle((box.x1 - grow, box.y1 - grow, box.x2 + grow, box.y2 + grow), outline=(230, 0, 0), width=4)
    return out


def container_of(img: Image.Image, box: Box, pad: int = 12, thresh: float = 0.9, diff: int = 6) -> Box:
    """Grow from a control to the nearest enclosing lines (table row or card).

    A 'line' is a pixel row (or column) where the brightness changes along
    almost the whole span around the control. Text never does that; borders,
    row dividers and panel edges do. Pure pixels, no page data.
    """
    g = np.asarray(img.convert("L")).astype(np.int16)
    h, w = g.shape
    cx, cy = box.center
    # test lines only over the control's own width (plus a little): any border
    # that encloses the control must cross at least that span
    xa, xb = max(box.x1 - pad, 1), min(box.x2 + pad, w - 1)

    def hline(y: int) -> bool:
        return np.mean(np.abs(g[y, xa:xb] - g[y - 1, xa:xb]) > diff) > thresh

    top = box.y1 - 2
    while top > 1 and not hline(top):
        top -= 1
    bot = box.y2 + 2
    while bot < h - 1 and not hline(bot):
        bot += 1
    ya, yb = top + 2, max(bot - 2, top + 3)

    def vline(x: int) -> bool:
        return np.mean(np.abs(g[ya:yb, x] - g[ya:yb, x - 1]) > diff) > thresh

    left = box.x1 - 2
    while left > 1 and not vline(left):
        left -= 1
    right = box.x2 + 2
    while right < w - 1 and not vline(right):
        right += 1
    return Box(left, top, right, bot)
