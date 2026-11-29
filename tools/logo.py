import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from avatar.sprite import Pose, render_head

OUT = Path(__file__).resolve().parents[1] / "assets"
CREAM = (250, 240, 222)
SHADOW = (226, 206, 180)
SIZE, RADIUS = 40, 8


def logo():
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, SIZE - 1, SIZE - 1), radius=RADIUS, fill=CREAM)
    head = render_head(Pose(chair=180))
    x, y = (SIZE - head.width) // 2, (SIZE - head.height) // 2 + 1
    d.ellipse((x + 3, y + head.height - 2, x + head.width - 3, y + head.height + 1), fill=SHADOW)
    img.alpha_composite(head, (x, y))
    return img


def main():
    OUT.mkdir(exist_ok=True)
    img = logo()
    for scale in (1, 4, 12):
        img.resize((SIZE * scale, SIZE * scale), Image.NEAREST).save(OUT / f"logo-{SIZE * scale}.png")


if __name__ == "__main__":
    main()
