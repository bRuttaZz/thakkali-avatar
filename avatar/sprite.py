import math
import random
from dataclasses import dataclass

from PIL import Image, ImageChops, ImageDraw, ImageFilter

W, H = 76, 68
FLOOR = H - 1
SEAT = 46                # top of the seat cushion
CX = 44
RX, RY = 13, 11
DESK_DROP = 3            # lowers the whole desk set relative to the floor
CY = SEAT + 1 - RY

PAL = {
    "outline": (38, 13, 28),
    "red": (228, 59, 68),
    "red_dark": (162, 38, 51),
    "red_light": (247, 118, 104),
    "red_deep": (118, 22, 42),
    "shine": (255, 200, 190),
    "blush": (255, 150, 160),
    "leaf": (99, 199, 77),
    "leaf_mid": (62, 150, 70),
    "leaf_dark": (38, 92, 66),
    "eye": (24, 20, 37),
    "white": (255, 255, 255),
    "sparkle": (120, 110, 150),
    "mouth": (104, 20, 40),
    "chair": (58, 68, 102),
    "chair_light": (90, 105, 136),
    "chair_dark": (38, 43, 68),
    "wood": (184, 111, 80),
    "wood_dark": (115, 62, 57),
    "wood_lit": (232, 165, 110),
    "crt": (226, 220, 200),
    "crt_light": (250, 248, 238),
    "crt_dark": (170, 160, 140),
    "screen": (20, 22, 28),
    "phosphor": (235, 235, 225),
    "phosphor_dim": (110, 116, 128),
    "lamp": (38, 128, 120),
    "lamp_dark": (20, 76, 78),
    "glow": (255, 231, 140),
    "pot": (190, 92, 60),
    "pot_dark": (130, 60, 45),
    "bin": (139, 155, 180),
    "bin_dark": (90, 105, 136),
    "paper": (240, 240, 230),
    "paper_shade": (192, 203, 220),
    "leg": (70, 150, 70),
}


@dataclass
class Pose:
    chair: float = 0         # seat rotation: 0 back to us, 180 facing us
    head: float = 0          # extra head turn on top of the seat
    eyes: str = "open"       # open | closed | up | happy | sleepy | asleep
    mouth: int = 0           # 0 smile, 1 small, 2 open
    hand_chin: bool = False
    rest_arms: bool = False  # arms hanging down even while facing the desk
    typing: int = 0
    tick: int = 0            # drives leg swing
    screen: int = 0          # monitor content frame; advance only while working
    bob: int = 0
    swing: float = 0.0       # leg swing amplitude, phase follows tick
    zzz: float | None = None  # floating z phase 0..1, None hides them

    @property
    def facing(self):
        return min(180, self.chair + self.head)


def _rgba(name):
    return PAL[name] + (255,)


def _shift(mask, dx, dy):
    out = Image.new("L", mask.size, 0)
    out.paste(mask, (dx, dy))
    return out


def _room(d, tick):
    d.rectangle((2, 32, 74, 34), fill=PAL["wood"], outline=PAL["outline"])
    d.line((3, 35, 73, 35), fill=PAL["wood_dark"])
    d.line((10, 33, 24, 33), fill=PAL["wood_lit"])
    for x in (3, 69):
        d.rectangle((x, 35, x + 3, FLOOR), fill=PAL["wood_dark"], outline=PAL["outline"])

    d.rectangle((6, 30, 13, 31), fill=PAL["lamp_dark"], outline=PAL["outline"])
    d.line((9, 30, 7, 22, 12, 15), fill=PAL["lamp_dark"], width=2)
    d.polygon([(11, 12), (16, 10), (21, 17), (13, 19)], fill=PAL["lamp"], outline=PAL["outline"])
    d.line((14, 18, 20, 17), fill=PAL["glow"])

    d.rounded_rectangle((28, 3, 60, 31), radius=3, fill=PAL["crt"], outline=PAL["outline"])
    d.line((30, 4, 57, 4), fill=PAL["crt_light"])
    d.line((59, 6, 59, 29), fill=PAL["crt_dark"])
    d.line((30, 30, 58, 30), fill=PAL["crt_dark"])
    d.rounded_rectangle((31, 6, 57, 24), radius=3, fill=PAL["crt_dark"])
    d.rounded_rectangle((32, 7, 56, 23), radius=3, fill=PAL["screen"])
    for i, y in enumerate(range(9, 22, 2)):
        r = random.Random(i * 31 + tick // 3)
        indent = r.choice((0, 2, 4))
        d.line((34 + indent, y, 34 + indent + r.randint(3, 17 - indent), y),
               fill=PAL["phosphor"] if r.random() < 0.6 else PAL["phosphor_dim"])
    if tick % 6 < 3:
        d.rectangle((52, 20, 53, 21), fill=PAL["phosphor"])
    d.point((34, 8), fill=PAL["crt_light"])
    d.line((33, 27, 39, 27), fill=PAL["crt_dark"])
    d.line((33, 28, 39, 28), fill=PAL["crt_dark"])
    d.rectangle((53, 27, 54, 27), fill=PAL["leaf"])
    d.rectangle((34, 30, 54, 31), fill=PAL["crt"], outline=PAL["outline"])

    for box, c in (((60, 16, 65, 21), "leaf"), ((65, 12, 70, 18), "leaf"), ((69, 16, 74, 21), "leaf_dark"), ((63, 19, 67, 23), "leaf_dark")):
        d.ellipse(box, fill=PAL[c], outline=PAL["leaf_dark"])
    d.line((67, 24, 67, 17), fill=PAL["leaf_dark"])
    d.polygon([(62, 26), (72, 26), (71, 31), (63, 31)], fill=PAL["pot"], outline=PAL["outline"])
    d.rectangle((61, 24, 73, 26), fill=PAL["pot"], outline=PAL["outline"])
    d.line((70, 27, 69, 30), fill=PAL["pot_dark"])


def _bin(d):
    top = FLOOR - 12
    d.polygon([(8, top), (17, top), (16, FLOOR), (9, FLOOR)], fill=PAL["bin"], outline=PAL["outline"])
    for x in (11, 14):
        d.line((x, top + 2, x, FLOOR - 2), fill=PAL["bin_dark"])
    d.ellipse((8, top - 5, 13, top), fill=PAL["paper"], outline=PAL["outline"])
    d.ellipse((12, top - 6, 17, top - 1), fill=PAL["paper_shade"], outline=PAL["outline"])
    d.ellipse((19, FLOOR - 4, 23, FLOOR), fill=PAL["paper"], outline=PAL["outline"])


def _body_mask(cy):
    """Squat tomato: widest a bit above the middle, flat top, narrower bottom."""
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    for y in range(-RY, RY + 1):
        v = y / RY
        u = (v + 0.15) / (1.15 if v > -0.15 else 0.85)
        w = RX * max(0.0, 1 - abs(u) ** 2.6) ** (1 / 2.6) * (1 - 0.25 * max(0.0, v))
        if w >= 1:
            d.line((CX - round(w), cy + y, CX + round(w), cy + y), fill=255)
    return m


def _body(img, pose):
    cy = CY + pose.bob
    m = _body_mask(cy)
    full = (0, 0, W, H)

    def region(*box):
        r = Image.new("L", (W, H), 0)
        ImageDraw.Draw(r).ellipse(box, fill=255)
        return ImageChops.multiply(m, r)

    img.paste(_rgba("outline"), full, m.filter(ImageFilter.MaxFilter(3)))
    img.paste(_rgba("red_deep"), full, m)
    img.paste(_rgba("red_dark"), full, ImageChops.multiply(m, _shift(m, -1, -1)))
    img.paste(_rgba("red"), full, ImageChops.multiply(m, _shift(m, -3, -3)))
    img.paste(_rgba("red_light"), full, region(CX - 10, cy - 8, CX - 5, cy - 4))
    ImageDraw.Draw(img).point((CX - 8, cy - 7), fill=PAL["shine"])

    face = Image.new("RGBA", img.size, (0, 0, 0, 0))
    _face(ImageDraw.Draw(face), pose, cy)
    img.paste(face, (0, 0), ImageChops.multiply(face.getchannel("A"), m))


FACE = {"eye_y": -2, "eye_h": 4, "spread": 26}


def _face(d, pose, cy):
    phi = 180 - pose.facing

    def project(angle):
        a = math.radians(angle)
        return round(CX - RX * 0.8 * math.sin(a)), math.cos(a)

    ey, eh = cy + FACE["eye_y"], FACE["eye_h"]
    fx, fdepth = project(phi)
    for off in (-FACE["spread"], FACE["spread"]):
        x, depth = project(phi + off)
        if depth <= 0.05:
            continue
        w = 1 if depth < 0.45 else 2
        if pose.eyes == "closed":
            d.line((x - 1, ey + 2, x + w - 2, ey + 2), fill=PAL["eye"])
        elif pose.eyes == "asleep":
            d.line((x - 2, ey + 2, x - 1, ey + 3, x + w - 2, ey + 3, x + w - 1, ey + 2), fill=PAL["eye"])
        elif pose.eyes == "sleepy":
            d.line((x - 2, ey + 1, x + w - 1, ey + 1), fill=PAL["red_dark"])
            d.rectangle((x - 1, ey + 2, x + w - 2, ey + eh - 1), fill=PAL["eye"])
        elif pose.eyes == "happy":
            d.line((x - 2, ey + 2, x - 1, ey + 1, x, ey + 1, x + w - 1, ey + 2), fill=PAL["eye"])
        else:
            top = ey - (pose.eyes == "up")
            d.rectangle((x - 1, top, x + w - 2, top + eh - 1), fill=PAL["eye"])
            d.point((x - 1, top), fill=PAL["white"])
            if w == 2:
                d.point((x, top + eh - 1), fill=PAL["sparkle"])

    if fdepth > 0.2:
        my = ey + eh
        if pose.mouth:
            d.rectangle((fx - 1, my, fx + 1, my + pose.mouth), fill=PAL["mouth"])
            d.point((fx, my + pose.mouth), fill=PAL["blush"])
        else:
            d.line((fx - 1, my + 1, fx + 1, my + 1), fill=PAL["mouth"])
            d.point((fx - 2, my), fill=PAL["mouth"])
            d.point((fx + 2, my), fill=PAL["mouth"])


def _crown(d, pose):
    top = CY - RY + 2 + pose.bob
    for dx, dy in ((-7, 1), (-4, 3), (0, 4), (4, 3), (7, 1), (-3, -1), (3, -1)):
        d.line((CX, top, CX + dx, top + dy), fill=PAL["leaf"])
        d.line((CX, top, CX + dx // 2, top + dy // 2), fill=PAL["leaf_mid"], width=2)
    d.rectangle((CX - 1, top - 1, CX + 1, top), fill=PAL["leaf_dark"])
    d.line((CX, top - 1, CX, top - 4), fill=PAL["leaf_mid"], width=2)
    d.point((CX + 1, top - 5), fill=PAL["leaf"])


# limb keyframes: (angle from face direction, radius, y offset from body centre)
ARM_TYPING = ((95, RX, 1), (115, RX + 3, 3), (35, RX - 3, 3))
ARM_REST = ((90, RX, 1), (95, RX + 2, 4), (85, RX + 2, 7))
ARM_CHIN = ((85, RX, 1), (40, RX + 1, 9), (10, RX + 1, 5))


def _project(pose, beta, r, y):
    a = math.radians(180 + beta + pose.chair)
    return (round(CX + r * math.sin(a)), round(y)), math.cos(a)


def _limbs(pose):
    """Arms and legs as (depth, draw_fn) so they can sit in front of or behind the body."""
    cy = CY + pose.bob
    k = 1.0 if pose.rest_arms else min(1.0, max(0.0, pose.chair / 60))
    ops = []

    def seg(p0, p1, color, width):
        (a, da), (b, db) = p0, p1
        ops.append(((da + db) / 2, lambda d: d.line((a, b), fill=color, width=width)))

    for s in (-1, 1):
        keys = ARM_CHIN if pose.hand_chin and s == -1 else [
            tuple(t + (r - t) * k for t, r in zip(a, b)) for a, b in zip(ARM_TYPING, ARM_REST)]
        lift = 1 if k < 0.5 and pose.typing == (s > 0) else 0
        pts = [_project(pose, s * beta, r, cy + dy - (lift if i else 0)) for i, (beta, r, dy) in enumerate(keys)]
        for p0, p1 in zip(pts, pts[1:]):
            seg(p0, p1, PAL["leg"], 1)
        (hx, hy), hd = pts[-1]
        ops.append((hd, lambda d, hx=hx, hy=hy: d.rectangle((hx - 1, hy, hx, hy + 1), fill=PAL["leaf"])))

        dy = round(pose.swing * s * math.sin(pose.tick * 0.7))
        hip = _project(pose, s * 35, 5, SEAT - 1)
        knee = _project(pose, s * 35, 11, SEAT + 1)
        foot = _project(pose, s * 22, 11 + dy, SEAT + 8 + dy)
        seg(hip, knee, PAL["leg"], 1)
        seg(knee, foot, PAL["leg"], 1)
        (fx, fy), fd = foot

        def shoe(d, fx=fx, fy=fy):
            d.rectangle((fx - 2, fy, fx + 1, fy + 1), fill=PAL["paper"])
            d.line((fx - 2, fy + 2, fx + 1, fy + 2), fill=PAL["paper_shade"])
        ops.append((fd, shoe))
    return ops


def _chair_back(d, pose):
    a = math.radians(pose.chair)
    hw = max(1, round(11 * abs(math.cos(a))))
    bx = CX + round(9 * math.sin(a))
    front = math.cos(a) >= 0
    d.rounded_rectangle((bx - hw, SEAT - 6, bx + hw, SEAT + 6), radius=min(3, hw),
                        fill=PAL["chair"] if front else PAL["chair_dark"], outline=PAL["outline"])
    if front and hw > 3:
        d.line((bx - hw + 2, SEAT - 4, bx + hw - 2, SEAT - 4), fill=PAL["chair_light"])
        d.line((bx - hw + 2, SEAT + 4, bx + hw - 2, SEAT + 4), fill=PAL["chair_dark"])


def _seat(d):
    d.rounded_rectangle((CX - 11, SEAT, CX + 11, SEAT + 4), radius=2, fill=PAL["chair"], outline=PAL["outline"])
    d.line((CX - 9, SEAT + 1, CX + 9, SEAT + 1), fill=PAL["chair_light"])


def _base(d):
    d.rectangle((CX - 1, SEAT + 5, CX + 1, FLOOR - 5), fill=PAL["chair_dark"], outline=PAL["outline"])
    d.line((CX - 10, FLOOR - 4, CX + 10, FLOOR - 4), fill=PAL["chair_dark"], width=2)
    for x in (CX - 10, CX, CX + 10):
        d.rectangle((x - 1, FLOOR - 2, x, FLOOR - 1), fill=PAL["outline"])


Z_SMALL = ("###", ".#.", "###")
Z_BIG = ("####", "..#.", ".#..", "####")
Z_COLORS = ((170, 195, 255), (120, 140, 200), (70, 80, 120))


def zzz_pixels(phase):
    """Floating z's in sprite coordinates (may go above the canvas): [(x, y, color)]."""
    out = []
    for i in range(3):
        p = (phase + i / 3) % 1
        x = CX + 9 + round(12 * p + math.sin(p * 7))
        y = CY - 12 - round(40 * p)
        glyph = Z_SMALL if p < 0.4 else Z_BIG
        color = Z_COLORS[0 if p < 0.6 else 1 if p < 0.85 else 2]
        out += [(x + gx, y + gy, color) for gy, row in enumerate(glyph) for gx, c in enumerate(row) if c == "#"]
    return out


def render(pose: Pose, scale: int = 1) -> Image.Image:
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    room = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    _room(ImageDraw.Draw(room), pose.screen)
    img.paste(room, (0, DESK_DROP), room)
    d = ImageDraw.Draw(img)
    _bin(d)

    ops = _limbs(pose)
    far = [fn for depth, fn in ops if depth < 0]
    near = [fn for depth, fn in ops if depth >= 0]
    facing_us = math.cos(math.radians(pose.chair)) < 0
    if facing_us:
        _base(d)
        _chair_back(d, pose)
    for fn in far:
        fn(d)
    if not facing_us:
        _base(d)
    _seat(d)
    _body(img, pose)
    _crown(d, pose)
    for fn in near:
        fn(d)
    if not facing_us:
        _chair_back(d, pose)
    if scale != 1:
        img = img.resize((W * scale, H * scale), Image.NEAREST)
    return img


def render_head(pose: Pose = None, scale: int = 1) -> Image.Image:
    """Just the tomato (body, face, crown), cropped tight; used for logos and icons."""
    pose = pose or Pose(chair=180)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    _body(img, pose)
    _crown(ImageDraw.Draw(img), pose)
    img = img.crop(img.getbbox())
    return img.resize((img.width * scale, img.height * scale), Image.NEAREST) if scale != 1 else img


POSES = {
    "idle": Pose(swing=1.5),
    "peek": Pose(head=95),
    "turning": Pose(chair=60, head=40),
    "listening": Pose(chair=180),
    "thinking": Pose(chair=180, eyes="up", hand_chin=True),
    "talking": Pose(chair=180, mouth=2),
    "happy": Pose(chair=180, eyes="happy"),
    "dozing": Pose(bob=2, rest_arms=True),
    "asleep": Pose(bob=1, rest_arms=True, zzz=0.2),
}
