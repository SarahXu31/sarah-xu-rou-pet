#!/usr/bin/env python3
"""Assemble the rourou (肉肉) sprite atlas from per-action animation strips.

Reads run/decoded/<state>.png (already chroma-keyed, transparent, frames are
192x208 each), composites them into a single 8-col x 9-row atlas, and emits:
  run/spritesheet.png   - the atlas (RGBA)
  run/spritesheet.webp  - lossless WebP copy
  run/qa/contact-sheet.png - labelled QA sheet
  run/pet.json          - metadata consumed by preview.html / Electron app

Paths are resolved relative to this script, so it works in any location.
"""
from PIL import Image
import os
import json

CELL_W = 192
CELL_H = 208
COLS = 8
ROWS = 10
ATLAS_W = COLS * CELL_W
ATLAS_H = ROWS * CELL_H

# (state, row index, frame count)
# NOTE: the source reference sheet labelled some rows 8/6 frames, but only
# 7/5 sprites were actually drawn (the extra intended frames were clipped off
# the 896px-wide canvas). We use the real visible frame counts below.
ROW_SPECS = [
    ("idle", 0, 8),
    ("running-right", 1, 7),
    ("running-left", 2, 7),
    ("waving", 3, 4),
    ("jumping", 4, 5),
    ("failed", 5, 7),
    ("waiting", 6, 5),
    ("running", 7, 5),
    ("review", 8, 5),
    ("sleeping", 9, 8),
]

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DECODED_DIR = os.path.join(BASE_DIR, "run", "decoded")
OUT_DIR = os.path.join(BASE_DIR, "run")


def chroma_key_to_alpha(img, key=(255, 0, 255), tolerance=60):
    """Make magenta-ish pixels transparent (kept for robustness; strips are
    already keyed, so this is essentially a no-op safety pass)."""
    img = img.convert("RGBA")
    pixels = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = pixels[x, y]
            if abs(r - key[0]) + abs(g - key[1]) + abs(b - key[2]) < tolerance:
                pixels[x, y] = (0, 0, 0, 0)
    return img


def assemble_atlas():
    atlas = Image.new("RGBA", (ATLAS_W, ATLAS_H), (0, 0, 0, 0))
    for state, row_idx, frame_count in ROW_SPECS:
        strip_path = os.path.join(DECODED_DIR, f"{state}.png")
        if not os.path.exists(strip_path):
            print(f"WARNING: {strip_path} not found, skipping")
            continue
        strip = Image.open(strip_path).convert("RGBA")
        strip_w = strip.width // frame_count
        for col in range(frame_count):
            left = col * strip_w
            frame = strip.crop((left, 0, left + strip_w, strip.height))
            if frame.width != CELL_W or frame.height != CELL_H:
                frame = frame.resize((CELL_W, CELL_H), Image.Resampling.NEAREST)
            atlas.paste(frame, (col * CELL_W, row_idx * CELL_H), frame)
        print(f"  Row {row_idx}: {state} ({frame_count} frames)")
    return atlas


def clear_transparent_rgb(image):
    """Zero out RGB of fully-transparent pixels (cleaner WebP / no color halo)."""
    rgba = image.convert("RGBA")
    data = bytearray(rgba.tobytes())
    for i in range(0, len(data), 4):
        if data[i + 3] == 0:
            data[i] = data[i + 1] = data[i + 2] = 0
    return Image.frombytes("RGBA", rgba.size, bytes(data))


def make_contact_sheet(atlas):
    from PIL import ImageDraw, ImageFont
    label_h = 30
    sheet_w = ATLAS_W + 20
    sheet_h = ATLAS_H + len(ROW_SPECS) * label_h + 40
    sheet = Image.new("RGB", (sheet_w, sheet_h), (240, 240, 240))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 14)
    except Exception:
        try:
            font = ImageFont.truetype("DejaVuSans.ttf", 14)
        except Exception:
            font = ImageFont.load_default()
    sheet.paste(atlas.convert("RGB"), (10, 10 + len(ROW_SPECS) * label_h + 20))
    y = 10
    for state, row_idx, frame_count in ROW_SPECS:
        draw.text((15, y), f"Row {row_idx}: {state} ({frame_count}f)", fill=(30, 30, 30), font=font)
        y += label_h
    return sheet


def write_pet_json():
    pet_data = {
        "id": "rourou",
        "name": "肉肉",
        "description": "A cute brown poodle (teddy dog) desktop pet",
        "atlas": {
            "width": ATLAS_W,
            "height": ATLAS_H,
            "cell_width": CELL_W,
            "cell_height": CELL_H,
            "columns": COLS,
            "rows": ROWS,
        },
        "states": [
            {"name": state, "row": row, "frames": frames}
            for state, row, frames in ROW_SPECS
        ],
    }
    path = os.path.join(OUT_DIR, "pet.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(pet_data, f, indent=2, ensure_ascii=False)
    print(f"  pet.json -> {path}")


if __name__ == "__main__":
    print("Assembling atlas from strips...")
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(os.path.join(OUT_DIR, "qa"), exist_ok=True)
    atlas = assemble_atlas()
    atlas = clear_transparent_rgb(atlas)

    png_path = os.path.join(OUT_DIR, "spritesheet.png")
    atlas.save(png_path)
    print(f"\nSpritesheet saved: {png_path}")

    webp_path = os.path.join(OUT_DIR, "spritesheet.webp")
    atlas.save(webp_path, format="WEBP", lossless=True, quality=100, method=6)
    print(f"WebP saved: {webp_path}")

    print("\nGenerating contact sheet...")
    contact = make_contact_sheet(atlas)
    contact_path = os.path.join(OUT_DIR, "qa", "contact-sheet.png")
    contact.save(contact_path)
    print(f"Contact sheet: {contact_path}")

    write_pet_json()
    print(f"\nDone! All files in: {OUT_DIR}")
