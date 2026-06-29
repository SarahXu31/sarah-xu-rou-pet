#!/usr/bin/env python3
"""Extract clean per-row animation strips from the source pixel-art sheet.

Handles the source sheet quirks:
- Top title row + "FRAME 1-8" header row (skipped).
- Left label column for rows 2-9 (skipped).
- Magenta (#FF00FF) chroma-key background -> transparent.
- Thin black cell-grid borders (avoided by centering crop windows on each sprite).
Each sprite is detected, centered, cleaned and rendered into a 192x208 frame.
"""
from PIL import Image
import numpy as np
from scipy import ndimage
import os, json

SRC = "像素狗图生成规范.jpeg"
CELL_W, CELL_H = 192, 208
OUT_DECODED = "run/decoded"
os.makedirs(OUT_DECODED, exist_ok=True)

# (state, row_top, row_bottom, x_start)  x_start=label edge (135) for rows 2-9, 2 for idle
ROWS = [
    ("idle",          92,  208,   2),
    ("running-right", 208, 331, 135),
    ("running-left",  331, 451, 135),
    ("waving",        451, 571, 135),
    ("jumping",       571, 706, 135),
    ("failed",        706, 826, 135),
    ("waiting",       826, 949, 135),
    ("running",       949, 1073,135),
    ("review",        1073,1197,135),
]

im = Image.open(SRC).convert("RGB")
A = np.array(im).astype(int)
H, W, _ = A.shape
R, G, B = A[:, :, 0], A[:, :, 1], A[:, :, 2]
# Magenta background mask (robust: bright, blue & red clearly above green)
BG = (B > G + 28) & (R > G + 28) & (B > 110) & (R > 110)
# Brown sprite content (not background, not near-black)
DARK = (R < 70) & (G < 70) & (B < 70)
CONTENT = (~BG) & (~DARK)
# Brown dog-body mask (warm fur: red>green>blue). Used to anchor frames on the
# dog's body and ignore moving held-objects like the magnifier / clipboard
# (grey/blue/white), which otherwise skew the per-frame centroid and make the
# dog appear to slide left-right between frames.
BROWN = (R > G + 14) & (G > B + 6) & (R > 70) & (R < 205) & (B < 125) & (~BG)


def detect_centers(y0, y1, x0):
    mask = np.zeros((H, W), bool)
    mask[y0 + 3:y1 - 3, x0 + 2:W - 2] = CONTENT[y0 + 3:y1 - 3, x0 + 2:W - 2]
    lab, n = ndimage.label(mask)
    boxes = []
    for i in range(1, n + 1):
        xs = np.where(lab == i)[1]
        if len(xs) < 200:
            continue
        x_min, x_max = xs.min(), xs.max()
        if x_max - x_min < 45:  # skip thin grid-line fragments
            continue
        boxes.append([x_min, x_max])
    boxes.sort()
    # merge overlapping / touching boxes (sprite split by its own dark outline)
    merged = []
    for bx in boxes:
        if merged and bx[0] <= merged[-1][1] + 8:
            merged[-1][1] = max(merged[-1][1], bx[1])
        else:
            merged.append(bx)
    centers = [(b[0] + b[1]) // 2 for b in merged]
    return centers


def clean_cell(arr):
    """arr: HxWx3 int -> RGBA uint8 with magenta removed (tongue-safe).

    Key insight: magenta background has R ~= B (both high, green low). The dog's
    pink tongue / nose / paw-pads are RED-dominant (R >> B), so we additionally
    require |R-B| to be small to treat a pixel as background. This keeps the
    tongue. Any residual enclosed holes are filled afterwards as a safety net.
    """
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    diff_rb = np.abs(r - b)
    # Pure magenta background: green is essentially 0 (measured max ~59), while
    # the dog's pink tongue/nose has green >= ~70. Keying only very-low-green
    # pixels keeps the tongue intact even when it is bright/saturated.
    base_mag = (g < 65) & (b > g + 30) & (r > g + 30) & (b > 95) & (r > 95) & (diff_rb < 70)
    # Magenta JPEG halo blended into the fur edge: purplish, both R & B high and
    # B clearly above green. The tongue (mid blue ~127) is excluded by b > 150.
    halo = (g < 110) & (b > 150) & (r > 150) & (diff_rb < 45) & (b > g + 80)
    bg = base_mag | halo
    alpha = (~bg)
    # erode 1px to remove JPEG halo fringe around the sprite edge
    alpha = ndimage.binary_erosion(alpha, iterations=1, border_value=0)
    # fill enclosed transparent holes (e.g. tongue pixels wrongly keyed out)
    alpha = ndimage.binary_fill_holes(alpha)
    # trim 4px from left/right edges to kill residual grid-border fringe lines
    alpha[:, :4] = False
    alpha[:, -4:] = False
    h, w = r.shape
    out = np.zeros((h, w, 4), np.uint8)
    out[:, :, 0] = r
    out[:, :, 1] = g
    out[:, :, 2] = b
    out[:, :, 3] = np.where(alpha, 255, 0).astype(np.uint8)
    return out


specs = []
for state, y0, y1, x0 in ROWS:
    centers = detect_centers(y0, y1, x0)
    n = len(centers)
    if n >= 2:
        gaps = [centers[i + 1] - centers[i] for i in range(n - 1)]
        pitch = int(np.median(gaps))
    else:
        pitch = 112
    half = int(pitch * 0.46)
    band_top, band_bot = y0 + 2, y1 - 2
    read_left = x0 if x0 > 2 else 0   # never read into the dark label column
    # Align frames on an evenly-spaced grid (linear fit of detected centers).
    # This removes the frame-to-frame horizontal jitter that motion-dust clouds
    # would otherwise introduce when centering on each blob's centroid.
    if n >= 2:
        idx = np.arange(n)
        slope, intercept = np.polyfit(idx, centers, 1)
        crop_centers = [int(round(intercept + slope * k)) for k in range(n)]
    else:
        crop_centers = centers
    # Re-anchor frames on the brown dog-body centroid for rows where the plain
    # blob centre is unreliable:
    #  - "review": the moving magnifier/clipboard drag the centroid around;
    #  - "running-left/right": the first sprite sits next to the dark label
    #    column, so JPEG noise there pulls its detected centre too far left,
    #    making frame 0 right-shifted/narrow and the walk cycle stutter on loop.
    # Anchoring on the body keeps every frame centred identically.
    if state in ("review", "running-left", "running-right"):
        win = int(pitch * 0.62)
        body_centers = []
        for c in crop_centers:
            wx0 = max(read_left, c - win)
            wx1 = min(W - 2, c + win)
            cols = BROWN[band_top:band_bot, wx0:wx1].sum(axis=0).astype(float)
            if cols.sum() > 0:
                xs = np.arange(wx1 - wx0)
                body_centers.append(int(round((cols * xs).sum() / cols.sum())) + wx0)
            else:
                body_centers.append(c)
        crop_centers = body_centers
    frames = []
    for c in crop_centers:
        cell = np.zeros((band_bot - band_top, 2 * half, 3), int)
        # magenta fill default so out-of-bounds becomes transparent after cleaning
        cell[:, :, 0] = 255; cell[:, :, 1] = 0; cell[:, :, 2] = 255
        sx0, sx1 = c - half, c + half
        gx0 = max(read_left, sx0)
        gx1 = min(W - 2, sx1)
        dx0 = gx0 - sx0
        dx1 = dx0 + (gx1 - gx0)
        cell[:, dx0:dx1, :] = A[band_top:band_bot, gx0:gx1, :]
        rgba = clean_cell(cell)
        frame = Image.fromarray(rgba, "RGBA").resize((CELL_W, CELL_H), Image.Resampling.NEAREST)
        frames.append(frame)
    strip = Image.new("RGBA", (CELL_W * len(frames), CELL_H), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        strip.paste(f, (i * CELL_W, 0), f)
    strip.save(os.path.join(OUT_DECODED, f"{state}.png"))
    specs.append((state, len(frames)))
    print(f"{state:14s} frames={len(frames)} pitch={pitch} centers={centers}")

print("\nFRAME_COUNTS =", {s: n for s, n in specs})
with open("out/frame_counts.json", "w") as f:
    json.dump({s: n for s, n in specs}, f)
