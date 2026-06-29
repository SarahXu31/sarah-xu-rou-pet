#!/usr/bin/env python3
"""Extract the sleeping animation (8 frames) from the secondary sprite sheet.

The sleeping sheet lays the dog out as a 4-row x 2-col grid (a lying-down dog
that gradually drifts into deep sleep, with Z / ZZ bubbles fading in). We:
  - anchor every frame on the brown dog-body centroid so the body stays still
    frame-to-frame (only the Z bubbles move),
  - keep the wide lying pose's real pixel aspect ratio (fit-to-width, then
    bottom-align inside the 192x208 cell so it "sleeps on the floor"),
  - tongue-safe chroma-key the magenta (#FF00FF) background to transparent.
Output: run/decoded/sleeping.png  (8 frames, 192x208 each).
"""
from PIL import Image
import numpy as np
from scipy import ndimage
import os

SRC = "sleeping_src.jpeg"
CELL_W, CELL_H = 192, 208
OUT = "run/decoded/sleeping.png"

# Detected 2-col x 4-row grid of the source sheet.
COLS = [(53, 413), (497, 857)]
ROWS = [(149, 324), (415, 591), (697, 886), (1015, 1196)]
# Animation play order: top->bottom, left->right.
ORDER = [(0, 0), (0, 1), (1, 0), (1, 1), (2, 0), (2, 1), (3, 0), (3, 1)]

# Fixed crop window (source px). Aspect ratio matches 192:208 so no distortion.
WIN_W = 392
WIN_H = int(round(WIN_W * CELL_H / CELL_W))   # ~425
PAD_BOTTOM = 16   # keep a little floor below the dog

im = Image.open(SRC).convert("RGB")
A = np.array(im).astype(int)
H, W, _ = A.shape
# Blank out the title + "FRAME 1-8" header band so it can't bleed into the
# top-row crops (it's dark text, not magenta, so it would survive chroma-key).
A[:132, :, 0] = 255; A[:132, :, 1] = 0; A[:132, :, 2] = 255
R, G, B = A[:, :, 0], A[:, :, 1], A[:, :, 2]
BG = (B > G + 28) & (R > G + 28) & (B > 110) & (R > 110)
BROWN = (R > G + 14) & (G > B + 6) & (R > 70) & (R < 205) & (B < 125) & (~BG)


def clean_cell(arr):
    """RGBA with magenta removed; tongue/nose-safe (warm pixels kept)."""
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    diff_rb = np.abs(r - b)
    base_mag = (g < 65) & (b > g + 30) & (r > g + 30) & (b > 95) & (r > 95) & (diff_rb < 70)
    halo = (g < 110) & (b > 150) & (r > 150) & (diff_rb < 45) & (b > g + 80)
    bg = base_mag | halo
    alpha = ~bg
    alpha = ndimage.binary_erosion(alpha, iterations=1, border_value=0)
    alpha = ndimage.binary_fill_holes(alpha)
    out = np.zeros((*r.shape, 4), np.uint8)
    out[:, :, 0] = r; out[:, :, 1] = g; out[:, :, 2] = b
    out[:, :, 3] = np.where(alpha, 255, 0).astype(np.uint8)
    return out


def drop_upper_duplicate_dog(rgba):
    """Remove accidental bleed from the previous source row.

    The sleeping source sheet has rows packed vertically. Some frames include a
    full duplicate dog at the top of the crop. Real Z-bubbles are small, so keep
    small upper components and only remove large upper components that do not
    reach the sleeping dog near the floor.
    """
    alpha = rgba[:, :, 3] > 0
    h, w = alpha.shape
    seen = np.zeros_like(alpha, dtype=bool)
    for yy in range(h):
        for xx in range(w):
            if not alpha[yy, xx] or seen[yy, xx]:
                continue
            stack = [(xx, yy)]
            seen[yy, xx] = True
            pts = []
            for x, y in stack:
                pts.append((x, y))
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= nx < w and 0 <= ny < h and alpha[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((nx, ny))
            if len(pts) < 1200:
                continue
            ys = [y for _, y in pts]
            xs = [x for x, _ in pts]
            comp_h = max(ys) - min(ys) + 1
            comp_w = max(xs) - min(xs) + 1
            if max(ys) < h * 0.55 and comp_w > w * 0.35 and comp_h > h * 0.12:
                for x, y in pts:
                    rgba[y, x, :] = 0
    return rgba


def body_bbox(y0, x0, x1):
    sub = BROWN[max(0, y0 - 30):min(H, y0 + 230), x0:x1]
    ys, xs = np.where(sub)
    if len(xs) == 0:
        return None
    return (xs.min() + x0, xs.max() + x0,
            ys.min() + max(0, y0 - 30), ys.max() + max(0, y0 - 30))


frames = []
for ri, ci in ORDER:
    y0, y1 = ROWS[ri]; x0, x1 = COLS[ci]
    bb = body_bbox(y0, x0, x1)
    cx = (bb[0] + bb[1]) // 2 if bb else (x0 + x1) // 2
    by1 = bb[3] if bb else y1
    sx0 = cx - WIN_W // 2
    sy1 = by1 + PAD_BOTTOM
    sy0 = sy1 - WIN_H
    # magenta-filled canvas so out-of-bounds reads become transparent
    cell = np.empty((WIN_H, WIN_W, 3), int)
    cell[:, :, 0] = 255; cell[:, :, 1] = 0; cell[:, :, 2] = 255
    gx0, gx1 = max(0, sx0), min(W, sx0 + WIN_W)
    gy0, gy1 = max(0, sy0), min(H, sy0 + WIN_H)
    cell[gy0 - sy0:gy1 - sy0, gx0 - sx0:gx1 - sx0, :] = A[gy0:gy1, gx0:gx1, :]
    rgba = clean_cell(cell)
    rgba = drop_upper_duplicate_dog(rgba)
    frame = Image.fromarray(rgba, "RGBA").resize((CELL_W, CELL_H), Image.Resampling.NEAREST)
    frames.append(frame)

strip = Image.new("RGBA", (CELL_W * len(frames), CELL_H), (0, 0, 0, 0))
for i, f in enumerate(frames):
    strip.paste(f, (i * CELL_W, 0), f)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
strip.save(OUT)
print(f"sleeping frames={len(frames)} -> {OUT}")
