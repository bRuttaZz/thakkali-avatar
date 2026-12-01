import time
from functools import cache

from PIL import Image, ImageDraw, ImageFont

from avatar import config
from avatar.sprite import Pose, render, zzz_pixels

ROLE_COLOR = {"user": config.USER_FG, "assistant": config.FG, "thought": config.THOUGHT_FG}


@cache
def font():
    return ImageFont.truetype(config.FONT_PATH, config.FONT_SIZE)


def wrap(text, width):
    lines, line = [], ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if line and font().getlength(candidate) > width:
            lines.append(line)
            line = word
        else:
            line = candidate
    return lines + [line] if line else lines


def layout(entries, width):
    """[(role, text)] -> ([(y, color, line)], total_height)."""
    out, y = [], 0
    for role, text in entries:
        lines = wrap(text, width)
        if not lines:
            continue
        if out:
            y += config.ENTRY_GAP
        for line in lines:
            out.append((y, ROLE_COLOR.get(role, config.FG), line))
            y += config.LINE_HEIGHT
    return out, y


def rest_offset(lines, total, height):
    """Smallest scroll that shows the last line while keeping the top line whole."""
    need = total - height
    return next((y for y, _, _ in lines if y >= need), 0) if need > 0 else 0


class TextView:
    """Keeps the newest lines in view, easing the scroll when text grows."""

    def __init__(self):
        self.offset = 0.0
        self.entries = None

    def step(self, entries):
        x0, y0, x1, y1 = config.TEXT_BOX
        lines, total = layout(entries, x1 - x0)
        target = rest_offset(lines, total, y1 - y0)
        if self.entries is None or entries[:1] != self.entries[:1]:
            self.offset = target
        else:
            self.offset += (target - self.offset) * config.SCROLL_EASE
            if abs(target - self.offset) < 0.5:
                self.offset = target
        self.entries = list(entries)
        return round(self.offset)


def compose(pose: Pose, entries, state: str, offset=None) -> Image.Image:
    img = Image.new("RGB", config.SCREEN_SIZE, config.BG)
    x0, y0, x1, y1 = config.TEXT_BOX
    lines, total = layout(entries, x1 - x0)
    if offset is None:
        offset = rest_offset(lines, total, y1 - y0)
    box = Image.new("RGB", (x1 - x0, y1 - y0), config.BG)
    bd = ImageDraw.Draw(box)
    bd.fontmode = "1"
    for y, color, line in lines:
        if -config.LINE_HEIGHT < y - offset < y1 - y0:
            bd.text((0, y - offset), line, font=font(), fill=color)
    img.paste(box, (x0, y0))

    sprite = render(pose, config.SPRITE_SCALE)
    img.paste(sprite, config.AVATAR_POS, sprite)
    d = ImageDraw.Draw(img)
    if pose.zzz is not None:
        k, (ax, ay) = config.SPRITE_SCALE, config.AVATAR_POS
        for x, y, color in zzz_pixels(pose.zzz):
            d.rectangle((ax + x * k, ay + y * k, ax + x * k + k - 1, ay + y * k + k - 1), fill=color)
    d.fontmode = "1"
    d.text(config.STATUS_POS, f"{time.strftime('%H:%M')} {state}", font=font(), fill=config.DIM, anchor="rd")
    return img
