"""Generate SmartShelf's layered nebula artwork (run once).
Creates web/static/img/ridge.png and front.png in the SmartShelf palette."""
from pathlib import Path
import numpy as np
from PIL import Image

W, H = 1800, 1200
OUT = Path(__file__).resolve().parent.parent / "web" / "static" / "img"
rng = np.random.default_rng(7)
Y, X = np.mgrid[0:H, 0:W].astype(np.float32)


def value_noise(cells_x, cells_y):
    grid = (rng.random((cells_y, cells_x)) * 255).astype(np.float32)
    big = Image.fromarray(grid, mode="F").resize((W, H), Image.BICUBIC)
    return np.clip(np.asarray(big) / 255, 0, 1)


def fbm(base_x, base_y, octaves=6):
    total, amp, norm = 0, 1.0, 0
    for o in range(octaves):
        total += amp * value_noise(base_x * 2**o, base_y * 2**o)
        norm += amp
        amp *= 0.5
    return total / norm


def smoothstep(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def hex_rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32)


def save(rgb, alpha, name):
    img = np.dstack([np.clip(rgb, 0, 255), np.clip(alpha, 0, 1) * 255])
    Image.fromarray(img.astype(np.uint8), "RGBA").save(OUT / name, optimize=True)
    print("saved", OUT / name)


# Valley-shaped edge: high at the sides, dipping in the middle
warp = fbm(3, 2)
edge = H * (0.40 + 0.24 * np.exp(-((X / W - 0.5) / 0.2) ** 2)) + (warp - 0.5) * 320
fibres = 1 - np.abs(2 * fbm(5, 9) - 1)          # ridged noise -> filaments
detail = fbm(8, 6)

# Front layer: crimson nebula cliffs, fading to solid burgundy at the bottom
front_a = smoothstep(edge - 30, edge + 90, Y + (detail - 0.5) * 140)
light = fibres ** 3 * (1 - smoothstep(edge, edge + 500, Y))
front = (hex_rgb("#29080E")[None, None] * (1 - light[..., None])
         + hex_rgb("#B0283A")[None, None] * light[..., None])
front = front * (0.75 + 0.5 * detail[..., None])
bottom = smoothstep(H * 0.78, H, Y)[..., None]
front = front * (1 - bottom) + hex_rgb("#29080E") * bottom
save(front, front_a, "front.png")

# Ridge layer: champagne glow sitting just above the crimson edge
band = np.exp(-((Y - (edge - 40)) / 110) ** 2) * smoothstep(0.35, 0.8, fbm(4, 4))
ridge = hex_rgb("#C4A184") * (1 - fibres[..., None] * 0.4) + hex_rgb("#F5E6D8") * fibres[..., None] * 0.4
save(ridge, band * 0.9, "ridge.png")
