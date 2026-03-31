from __future__ import annotations

import hashlib
import math
import random
from io import BytesIO

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from app.generator.base import GenerationInput, GenerationOutput, ImageGenerator


class OfflineEwasteGenerator(ImageGenerator):
    """
    Offline fallback generator.
    Produces a deterministic, “AI-like” e-waste collage image from prompt+seed.
    This keeps the project fully functional without external APIs/GPUs.
    """

    provider_name = "offline"

    def generate(self, inp: GenerationInput) -> GenerationOutput:
        seed = inp.seed or _stable_seed(inp)
        rng = random.Random(seed)

        img = Image.new("RGB", (inp.width, inp.height), (10, 10, 12))
        draw = ImageDraw.Draw(img, "RGBA")

        palette = _palette(inp.palette)

        # Background: smoky gradient + scanlines
        _draw_gradient(draw, inp.width, inp.height, rng, palette)
        _draw_scanlines(draw, inp.width, inp.height, rng)

        # Circuit traces
        for _ in range(120):
            _draw_trace(draw, inp.width, inp.height, rng, palette)

        # “Components”: chips, capacitors, resistors, screws
        for _ in range(55):
            _draw_component(draw, inp.width, inp.height, rng, palette)

        # Glitch triangles
        for _ in range(25):
            _draw_glitch(draw, inp.width, inp.height, rng, palette)

        # Subtle blur + sharpen to feel “rendered”
        img = img.filter(ImageFilter.GaussianBlur(radius=0.8))
        img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=130, threshold=3))

        # Stamp prompt keywords (optional, subtle)
        _stamp_text(img, inp, rng, palette)

        out = BytesIO()
        img.save(out, format="PNG", optimize=True)
        return GenerationOutput(image_bytes=out.getvalue(), mime_type="image/png")


def _stable_seed(inp: GenerationInput) -> int:
    h = hashlib.sha256(
        f"{inp.prompt}|{inp.negative_prompt}|{inp.style}|{inp.palette}|{','.join(inp.materials)}|{inp.width}x{inp.height}".encode(
            "utf-8"
        )
    ).digest()
    return int.from_bytes(h[:4], "big") & 0x7FFFFFFF


def _palette(name: str) -> list[tuple[int, int, int]]:
    n = name.lower().strip()
    if "cyber" in n or "neon" in n:
        return [(0, 255, 209), (255, 0, 140), (145, 70, 255), (255, 214, 0), (30, 30, 40)]
    if "rust" in n or "copper" in n:
        return [(220, 120, 45), (170, 80, 25), (95, 45, 20), (30, 30, 35), (240, 210, 160)]
    if "mono" in n or "noir" in n:
        return [(245, 245, 245), (175, 175, 175), (95, 95, 95), (40, 40, 40), (10, 10, 12)]
    return [(80, 255, 120), (60, 170, 255), (255, 80, 80), (255, 230, 120), (15, 15, 20)]


def _draw_gradient(draw: ImageDraw.ImageDraw, w: int, h: int, rng: random.Random, pal: list[tuple[int, int, int]]):
    c1 = pal[0]
    c2 = pal[1]
    for y in range(h):
        t = y / max(1, h - 1)
        r = int(c1[0] * (1 - t) + c2[0] * t)
        g = int(c1[1] * (1 - t) + c2[1] * t)
        b = int(c1[2] * (1 - t) + c2[2] * t)
        a = 35 + int(25 * math.sin(t * math.pi))
        draw.line([(0, y), (w, y)], fill=(r, g, b, a))

    # add fog blobs
    for _ in range(25):
        x = rng.randint(-w // 6, w + w // 6)
        y = rng.randint(-h // 6, h + h // 6)
        r = rng.randint(w // 10, w // 3)
        col = rng.choice(pal[:3])
        draw.ellipse([x - r, y - r, x + r, y + r], fill=(*col, rng.randint(10, 28)))


def _draw_scanlines(draw: ImageDraw.ImageDraw, w: int, h: int, rng: random.Random):
    step = rng.choice([2, 3, 4])
    for y in range(0, h, step):
        draw.line([(0, y), (w, y)], fill=(255, 255, 255, rng.randint(6, 14)))


def _draw_trace(draw: ImageDraw.ImageDraw, w: int, h: int, rng: random.Random, pal: list[tuple[int, int, int]]):
    x = rng.randint(0, w)
    y = rng.randint(0, h)
    segments = rng.randint(4, 9)
    thickness = rng.randint(1, 4)
    color = rng.choice(pal[:4])

    points = [(x, y)]
    for _ in range(segments):
        if rng.random() < 0.5:
            x += rng.randint(-w // 6, w // 6)
        else:
            y += rng.randint(-h // 6, h // 6)
        x = max(0, min(w, x))
        y = max(0, min(h, y))
        points.append((x, y))

    draw.line(points, fill=(*color, rng.randint(80, 140)), width=thickness, joint="curve")

    # pads
    for (px, py) in rng.sample(points, k=min(3, len(points))):
        r = rng.randint(2, 6)
        draw.ellipse([px - r, py - r, px + r, py + r], fill=(*color, rng.randint(120, 200)))


def _draw_component(draw: ImageDraw.ImageDraw, w: int, h: int, rng: random.Random, pal: list[tuple[int, int, int]]):
    kind = rng.choice(["chip", "cap", "res", "screw"])
    x = rng.randint(0, w)
    y = rng.randint(0, h)
    size = rng.randint(18, 90)
    color = rng.choice(pal[:4])
    stroke = (*rng.choice(pal[:4]), rng.randint(80, 140))

    if kind == "chip":
        bw = size
        bh = int(size * rng.uniform(0.55, 0.9))
        x0, y0 = x - bw // 2, y - bh // 2
        x1, y1 = x0 + bw, y0 + bh
        draw.rounded_rectangle([x0, y0, x1, y1], radius=8, fill=(25, 25, 30, 170), outline=stroke, width=2)
        # pins
        for i in range(rng.randint(6, 14)):
            py = y0 + int((i + 1) * bh / (rng.randint(8, 16)))
            draw.line([(x0 - 10, py), (x0, py)], fill=(*color, 150), width=2)
            draw.line([(x1, py), (x1 + 10, py)], fill=(*color, 150), width=2)

    elif kind == "cap":
        r = size // 3
        draw.ellipse([x - r, y - r, x + r, y + r], fill=(20, 20, 26, 150), outline=stroke, width=2)
        draw.line([(x, y - r), (x, y + r)], fill=(*color, 160), width=2)

    elif kind == "res":
        bw = int(size * 1.2)
        bh = int(size * 0.25)
        x0, y0 = x - bw // 2, y - bh // 2
        x1, y1 = x0 + bw, y0 + bh
        draw.rounded_rectangle([x0, y0, x1, y1], radius=6, fill=(30, 26, 20, 160), outline=stroke, width=2)
        for i in range(rng.randint(3, 6)):
            rx = x0 + int((i + 1) * bw / 7)
            draw.line([(rx, y0), (rx, y1)], fill=(*color, 140), width=2)

    else:  # screw
        r = size // 4
        draw.ellipse([x - r, y - r, x + r, y + r], fill=(18, 18, 22, 160), outline=stroke, width=2)
        draw.line([(x - r + 2, y), (x + r - 2, y)], fill=(240, 240, 240, 120), width=2)
        draw.line([(x, y - r + 2), (x, y + r - 2)], fill=(240, 240, 240, 120), width=2)


def _draw_glitch(draw: ImageDraw.ImageDraw, w: int, h: int, rng: random.Random, pal: list[tuple[int, int, int]]):
    x = rng.randint(0, w)
    y = rng.randint(0, h)
    s = rng.randint(20, 140)
    color = rng.choice(pal[:3])
    pts = [(x, y), (x + s, y + rng.randint(-s // 3, s // 3)), (x + rng.randint(-s // 3, s // 3), y + s)]
    draw.polygon(pts, fill=(*color, rng.randint(18, 45)))


def _stamp_text(img: Image.Image, inp: GenerationInput, rng: random.Random, pal: list[tuple[int, int, int]]):
    if rng.random() < 0.35:
        return
    d = ImageDraw.Draw(img, "RGBA")
    tokens = [t.strip() for t in inp.prompt.replace(",", " ").split() if len(t.strip()) >= 4]
    if not tokens:
        return
    phrase = " / ".join(tokens[: rng.randint(3, 7)])

    try:
        font = ImageFont.truetype("arial.ttf", size=rng.randint(14, 22))
    except Exception:
        font = ImageFont.load_default()

    pad = 12
    w, h = img.size
    x = rng.randint(pad, max(pad, w - 260))
    y = rng.randint(pad, max(pad, h - 60))
    col = rng.choice(pal[:3])
    d.rectangle([x - 8, y - 6, x + 260, y + 28], fill=(0, 0, 0, 90))
    d.text((x, y), phrase[:45], fill=(*col, 160), font=font)

