#!/usr/bin/env python3
from PIL import Image, ImageDraw
import os
import math

CELL_W = 192
CELL_H = 208
OUT = os.path.expanduser("~/Desktop/rou-pet/run/decoded")
os.makedirs(OUT, exist_ok=True)

FUR_DARKEST = (120, 70, 30)
FUR_DARK = (165, 105, 50)
FUR_MID = (215, 150, 85)
FUR_LIGHT = (235, 185, 135)
FUR_HIGHLIGHT = (250, 220, 185)
NOSE = (60, 40, 28)
NOSE_HIGHLIGHT = (120, 90, 70)
EYE = (45, 28, 20)
EYE_SHINE = (255, 255, 255)
EYE_SHINE2 = (220, 240, 255)
MOUTH = (130, 70, 55)
TONGUE = (240, 140, 155)
TONGUE_LIGHT = (255, 190, 200)
EAR_DARK = (100, 60, 28)
PAW_DARK = (110, 65, 30)
CHEEK = (255, 180, 170)
BG = (255, 0, 255, 0)


def draw_ellipse(draw, cx, cy, rx, ry, color):
    draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=color)


def draw_fluffy_circle(draw, cx, cy, r, colors, seed=0, fluff=0.3):
    """Draw a fluffy circular shape with fur texture."""
    dark, mid, light, highlight = colors
    points = []
    for angle in range(0, 360, 15):
        rad = math.radians(angle)
        noise = math.sin(angle * 3 + seed) * r * fluff
        pr = r + noise
        px = cx + math.cos(rad) * pr
        py = cy + math.sin(rad) * pr
        points.append((px, py))
    if len(points) >= 3:
        draw.polygon(points, fill=mid)

    for y in range(int(cy - r * 1.1), int(cy + r * 1.1), 2):
        dy = (y - cy) / r
        if abs(dy) > 1.1:
            continue
        cur_r = math.sqrt(max(0, 1 - dy * dy)) * r
        for x in range(int(cx - cur_r), int(cx + cur_r), 2):
            dx = (x - cx) / r
            dist = math.sqrt(dx * dx + dy * dy)
            if dist > 1:
                continue
            h = ((x // 2 + seed * 5 + y // 3) % 11 + 11) % 11
            if dist > 0.85:
                c = dark
            elif h < 1:
                c = highlight
            elif h < 4:
                c = light
            elif h < 7:
                c = mid
            else:
                c = dark
            draw.rectangle([x, y, x + 1, y + 1], fill=c)


def draw_pet(img, cx, cy, sc=1.0, pose="idle", f=0, d="right"):
    draw = ImageDraw.Draw(img)
    cx = int(cx)
    cy = int(cy)

    fur_colors = (FUR_DARK, FUR_MID, FUR_LIGHT, FUR_HIGHLIGHT)

    head_y = cy + int(-50 * sc)
    head_r = int(38 * sc)

    ear_rx = int(16 * sc)
    ear_ry = int(28 * sc)
    ear_offset_x = int(30 * sc) if d == "right" else int(-30 * sc)
    ear_y = head_y + int(5 * sc)

    ear_points = []
    for angle in range(0, 180, 10):
        rad = math.radians(angle)
        px = ear_offset_x + math.cos(rad) * ear_rx
        py = ear_y + math.sin(rad) * ear_ry - ear_ry
        ear_points.append((cx + px, cy + py if py > -ear_ry else cy + py))
    ear_points.append((cx + ear_offset_x - ear_rx, cy + ear_y))
    ear_points.append((cx + ear_offset_x + ear_rx, cy + ear_y))
    if len(ear_points) >= 3:
        draw.polygon(ear_points, fill=EAR_DARK)

    for y in range(ear_y - ear_ry, ear_y, 2):
        dy = (y - ear_y + ear_ry) / ear_ry
        cur_rx = int(ear_rx * math.sin(dy * math.pi))
        for x in range(ear_offset_x - cur_rx, ear_offset_x + cur_rx, 2):
            h = ((x + y * 2) % 7 + 7) % 7
            if h < 2:
                c = FUR_DARK
            else:
                c = EAR_DARK
            draw.rectangle([cx + x, y, cx + x + 1, y + 1], fill=c)

    draw_fluffy_circle(draw, cx, head_y, head_r, fur_colors, seed=1, fluff=0.15)

    tuft_r = int(10 * sc)
    tuft_y = head_y - head_r - int(2 * sc)
    tuft_positions = [-10, 0, 12]
    tuft_sizes = [8, 11, 7]
    for tx, ts in zip(tuft_positions, tuft_sizes):
        draw_fluffy_circle(
            draw, cx + int(tx * sc), tuft_y - int(ts * sc * 0.3),
            int(ts * sc), fur_colors, seed=tx + 10, fluff=0.25
        )

    body_y = cy + int(10 * sc)
    body_rx = int(32 * sc)
    body_ry = int(26 * sc)

    body_points = []
    for angle in range(0, 360, 12):
        rad = math.radians(angle)
        noise = math.sin(angle * 2.5 + 2) * 3 * sc
        px = math.cos(rad) * (body_rx + noise)
        py = math.sin(rad) * (body_ry + noise * 0.5)
        body_points.append((cx + px, body_y + py))
    if len(body_points) >= 3:
        draw.polygon(body_points, fill=FUR_MID)

    for y in range(body_y - body_ry, body_y + body_ry, 2):
        dy = (y - body_y) / body_ry
        if abs(dy) > 1:
            continue
        cur_rx = int(math.sqrt(max(0, 1 - dy * dy)) * body_rx)
        for x in range(cx - cur_rx, cx + cur_rx, 2):
            dx = (x - cx) / body_rx
            dist = math.sqrt(dx * dx + dy * dy)
            if dist > 1:
                continue
            h = ((x // 2 + y // 3 + 7) % 11 + 11) % 11
            if dist > 0.88:
                c = FUR_DARK
            elif h < 1:
                c = FUR_HIGHLIGHT
            elif h < 4:
                c = FUR_LIGHT
            elif h < 7:
                c = FUR_MID
            else:
                c = FUR_DARK
            draw.rectangle([x, y, x + 1, y + 1], fill=c)

    leg_top = body_y + int(body_ry * 0.6)
    leg_bot = body_y + int(body_ry + 18 * sc)
    leg_w = int(11 * sc)
    leg_positions = [-20, -8, 8, 20]

    jump_off = 0
    if pose == "jumping":
        phase = f / 5.0
        jump_off = -int(28 * sc * (1 - (2 * phase - 1) ** 2))

    for lx in leg_positions:
        lcx = cx + int(lx * sc)
        for ly in range(leg_top + jump_off, leg_bot + jump_off, 2):
            t = (ly - leg_top - jump_off) / (leg_bot - leg_top)
            cur_w = int(leg_w * (1 - t * 0.15))
            for lx2 in range(lcx - cur_w // 2, lcx + cur_w // 2, 2):
                h = ((lx2 + ly * 2) % 5 + 5) % 5
                if h < 2:
                    c = FUR_DARK
                else:
                    c = FUR_DARKEST
                draw.rectangle([lx2, ly, lx2 + 1, ly + 1], fill=c)

        paw_y = leg_bot - int(5 * sc) + jump_off
        paw_rx = int(leg_w * 0.8)
        paw_ry = int(5 * sc)
        draw_ellipse(draw, lcx, paw_y + paw_ry, paw_rx, paw_ry, PAW_DARK)

    tail_base_x = cx + int(-26 * sc) if d == "right" else cx + int(26 * sc)
    tail_base_y = body_y - int(body_ry * 0.3)
    tail_len = int(20 * sc)

    tail_dir = -1 if d == "right" else 1
    for i in range(tail_len):
        t = i / tail_len
        curl = math.sin(t * math.pi * 1.5) * 8 * sc * tail_dir
        tr = int((1 - t * 0.4) * 7 * sc)
        tx = tail_base_x + i * tail_dir + int(curl)
        ty = tail_base_y - i * 0.7
        draw_ellipse(draw, int(tx), int(ty), tr, int(tr * 0.9), FUR_DARK)

    eye_y = head_y - int(3 * sc)
    eye_spacing = int(15 * sc)
    eye_rx = int(6 * sc)
    eye_ry = int(7 * sc)

    if pose == "failed":
        draw.line(
            [cx - eye_spacing - eye_rx, eye_y - 2, cx - eye_spacing + eye_rx, eye_y + 2],
            fill=EYE, width=2
        )
        draw.line(
            [cx - eye_spacing - eye_rx, eye_y + 2, cx - eye_spacing + eye_rx, eye_y - 2],
            fill=EYE, width=2
        )
        draw.line(
            [cx + eye_spacing - eye_rx, eye_y - 2, cx + eye_spacing + eye_rx, eye_y + 2],
            fill=EYE, width=2
        )
        draw.line(
            [cx + eye_spacing - eye_rx, eye_y + 2, cx + eye_spacing + eye_rx, eye_y - 2],
            fill=EYE, width=2
        )
    elif pose == "waiting":
        draw_ellipse(draw, cx - eye_spacing, eye_y + 2, int(eye_rx * 0.7), int(eye_ry * 0.5), EYE)
        draw_ellipse(draw, cx + eye_spacing, eye_y + 2, int(eye_rx * 0.7), int(eye_ry * 0.5), EYE)
    else:
        draw_ellipse(draw, cx - eye_spacing, eye_y, eye_rx, eye_ry, EYE)
        draw_ellipse(draw, cx + eye_spacing, eye_y, eye_rx, eye_ry, EYE)

        shine_r = int(2.5 * sc)
        draw_ellipse(draw, cx - eye_spacing + int(2 * sc), eye_y - int(2.5 * sc), shine_r, int(shine_r * 1.2), EYE_SHINE)
        draw_ellipse(draw, cx + eye_spacing + int(2 * sc), eye_y - int(2.5 * sc), shine_r, int(shine_r * 1.2), EYE_SHINE)

        tiny_shine = int(1 * sc)
        if tiny_shine < 1:
            tiny_shine = 1
        draw_ellipse(draw, cx - eye_spacing - int(2 * sc), eye_y + int(2 * sc), tiny_shine, tiny_shine, EYE_SHINE2)
        draw_ellipse(draw, cx + eye_spacing - int(2 * sc), eye_y + int(2 * sc), tiny_shine, tiny_shine, EYE_SHINE2)

    nose_y = head_y + int(12 * sc)
    nose_w = int(11 * sc)
    nose_h = int(8 * sc)

    draw_ellipse(draw, cx, nose_y, nose_w, nose_h, NOSE)
    draw_ellipse(draw, cx - int(2 * sc), nose_y - int(2 * sc), int(nose_w * 0.4), int(nose_h * 0.4), NOSE_HIGHLIGHT)

    mouth_y = nose_y + nose_h + int(2 * sc)

    if pose in ("waving", "jumping"):
        mouth_w = int(14 * sc)
        mouth_h = int(4 * sc)
        draw_ellipse(draw, cx, mouth_y, mouth_w, mouth_h, MOUTH)

        tongue_w = int(10 * sc)
        tongue_h = int(8 * sc)
        tongue_y = mouth_y + int(2 * sc)
        draw_ellipse(draw, cx, tongue_y, tongue_w, tongue_h, TONGUE)
        draw_ellipse(draw, cx - int(2 * sc), tongue_y - int(1 * sc), int(tongue_w * 0.3), int(tongue_h * 0.4), TONGUE_LIGHT)
    elif pose == "failed":
        draw.arc(
            [cx - int(6 * sc), mouth_y - int(2 * sc), cx + int(6 * sc), mouth_y + int(8 * sc)],
            20, 160, fill=MOUTH, width=2
        )
    else:
        draw.line([cx - int(3 * sc), mouth_y, cx, mouth_y + int(4 * sc)], fill=MOUTH, width=2)
        draw.line([cx + int(3 * sc), mouth_y, cx, mouth_y + int(4 * sc)], fill=MOUTH, width=2)

    if pose == "failed":
        tear_color = (100, 180, 255)
        tear_light = (180, 220, 255)
        for side in [-1, 1]:
            tx = cx + side * (eye_spacing + int(2 * sc))
            ty = eye_y + int(eye_ry)
            for i in range(int(8 * sc)):
                tw = int((1 - i / (8 * sc)) * 4 * sc)
                draw.rectangle([tx - tw // 2, ty + i, tx + tw // 2, ty + i + 1], fill=tear_color)
            draw.rectangle([tx - 1, ty, tx + 1, ty + 2], fill=tear_light)

    cheek_y = nose_y - int(2 * sc)
    cheek_spacing = int(22 * sc)
    cheek_rx = int(6 * sc)
    cheek_ry = int(4 * sc)
    if pose in ("waving", "jumping", "idle", "waiting"):
        draw_ellipse(draw, cx - cheek_spacing, cheek_y, cheek_rx, cheek_ry, CHEEK)
        draw_ellipse(draw, cx + cheek_spacing, cheek_y, cheek_rx, cheek_ry, CHEEK)

    if pose == "waving":
        paw_base_x = cx + int(32 * sc) if d == "right" else cx + int(-32 * sc)
        paw_base_y = head_y + int(8 * sc)
        wave_offsets = [0, -10, -18, -7]
        wave_off = wave_offsets[f % 4] * sc

        paw_ry = int(10 * sc)
        paw_rx = int(9 * sc)
        py = paw_base_y + int(wave_off)

        draw_ellipse(draw, paw_base_x, py, paw_rx, paw_ry, FUR_DARK)
        draw_ellipse(draw, paw_base_x, py + int(paw_ry * 0.4), int(paw_rx * 0.7), int(paw_ry * 0.5), PAW_DARK)

    if pose == "review":
        glass_y = eye_y
        glass_r = int(9 * sc)
        glass_color = (80, 80, 80)
        glass_light = (200, 230, 255)

        for side in [-1, 1]:
            gx = cx + side * eye_spacing
            draw_ellipse(draw, gx, glass_y, glass_r, int(glass_r * 0.9), glass_light)
            draw.ellipse(
                [gx - glass_r, glass_y - glass_r, gx + glass_r, glass_y + glass_r],
                outline=glass_color, width=2
            )

        bridge_y = glass_y
        bridge_left = cx - eye_spacing + glass_r - 1
        bridge_right = cx + eye_spacing - glass_r + 1
        draw.line([bridge_left, bridge_y, bridge_right, bridge_y], fill=glass_color, width=2)


def gen_strip(state, n, d="right"):
    w = CELL_W * n
    img = Image.new("RGBA", (w, CELL_H), BG)
    for i in range(n):
        cx = CELL_W // 2 + i * CELL_W
        cy = CELL_H // 2 + 18
        if state == "idle":
            b = (i % 6 - 3) * 1.0
            draw_pet(img, cx, cy - b, 1.1, "idle", i, d)
        elif state == "waving":
            draw_pet(img, cx, cy, 1.1, "waving", i, d)
        elif state == "jumping":
            draw_pet(img, cx, cy, 1.1, "jumping", i, d)
        elif state == "failed":
            s2 = (i % 8) * 0.6
            draw_pet(img, cx, cy + s2, 1.0, "failed", i, d)
        elif state == "waiting":
            t = ((i % 6) - 3) * 1.2
            draw_pet(img, cx + t, cy, 1.1, "waiting", i, d)
        elif state == "running":
            b = (i % 6 - 3) * 2.5
            draw_pet(img, cx, cy + b, 1.1, "running", i, d)
        elif state == "review":
            n2 = (i % 6 - 3) * 0.8
            draw_pet(img, cx, cy + n2, 1.1, "review", i, d)
        elif state == "running-right":
            off = (i % 8 - 4) * 5
            bob = abs(i % 8 - 4) * 3
            draw_pet(img, cx + off, cy - bob, 1.1, "running", i, "right")
        elif state == "running-left":
            off = (i % 8 - 4) * -5
            bob = abs(i % 8 - 4) * 3
            draw_pet(img, cx + off, cy - bob, 1.1, "running", i, "left")
    return img


def gen_base():
    img = Image.new("RGBA", (CELL_W * 2, CELL_H * 2), BG)
    draw_pet(img, CELL_W, CELL_H + 25, 1.8, "idle", 0, "right")
    return img


STATES = [
    ("idle", 6),
    ("running-right", 8),
    ("running-left", 8),
    ("waving", 4),
    ("jumping", 5),
    ("failed", 8),
    ("waiting", 6),
    ("running", 6),
    ("review", 6),
]

if __name__ == "__main__":
    print("Generating RouRou sprites v3...")
    base = gen_base()
    base.save(os.path.join(OUT, "base.png"))
    print(f"  base saved")

    ref_dir = os.path.expanduser("~/Desktop/rou-pet/run/references")
    os.makedirs(ref_dir, exist_ok=True)
    base.save(os.path.join(ref_dir, "canonical-base.png"))

    for state, n in STATES:
        d = "left" if state == "running-left" else "right"
        img = gen_strip(state, n, d)
        img.save(os.path.join(OUT, f"{state}.png"))
        print(f"  {state} ({n}f) saved")

    print("Done!")
