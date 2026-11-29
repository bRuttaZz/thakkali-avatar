import sys
from dataclasses import replace
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config
from avatar.animator import quick_turn
from avatar.life import Life
from avatar.scene import TextView, compose, font
from avatar.sprite import POSES, W, H, Pose, render

OUT = Path(__file__).resolve().parents[1] / "out"

THOUGHT = "hmm, maybe the wakeword model needs more negative samples..."
HEARD = "hey what's the weather like in kochi tomorrow"
WAKE_HEARD = "hey sleepyhead, are you awake?"
REPLY = ("Tomorrow in Kochi expect light rain in the morning and a warm afternoon around 31 degrees. "
         "Carry an umbrella if you head out early, and the evening should clear up nicely.")


def sheet(scale=4):
    cell_w, cell_h = W * scale + 16, H * scale + 30
    rows = (len(POSES) + 2) // 3
    img = Image.new("RGB", (cell_w * 3, cell_h * rows), config.BG)
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    for i, (name, pose) in enumerate(POSES.items()):
        x, y = (i % 3) * cell_w + 8, (i // 3) * cell_h + 8
        s = render(replace(pose, tick=5, screen=5), scale)
        img.paste(s, (x, y), s)
        d.text((x, y + H * scale + 6), name, font=font(), fill=config.FG)
    return img


def words(text, k, total):
    w = text.split()
    return " ".join(w[: max(1, round(len(w) * k / total))])


def recorder(frames, seed=7):
    view, life = TextView(), Life(seed)

    def add(pose, entries, state):
        blinking, bob = life.step(asleep=pose.zzz is not None)
        if blinking and pose.eyes in ("open", "up"):
            pose = replace(pose, eyes="closed")
        if blinking and pose.eyes == "sleepy":
            pose = replace(pose, eyes="asleep")
        pose = replace(pose, bob=pose.bob + bob)
        frames.append(compose(pose, entries, state, view.step(entries)))
    return add


def story():
    frames = []
    add = recorder(frames)

    thought = [("thought", THOUGHT)]
    for t in range(24):
        add(Pose(typing=t // 4 % 2, tick=t, screen=t, swing=1.5), thought, "idle")
    for t in range(8):
        add(Pose(head=min(95, t * 32), tick=24 + t, screen=23), thought, "wakeword?")
    for t, c in enumerate(quick_turn(0, 180)):
        add(Pose(chair=c, head=max(0, 95 - c), tick=32 + t, screen=23), [], "listening")
    for t in range(18):
        add(Pose(chair=180, tick=41 + t, screen=23),
            [("user", words(HEARD, t + 1, 14))], "listening")
    for t in range(14):
        add(Pose(chair=180, eyes="up", hand_chin=True, tick=59 + t, screen=23),
            [("user", HEARD), ("assistant", "." * (t // 3 % 3 + 1))], "thinking")
    for t in range(48):
        add(Pose(chair=180, mouth=(0, 1, 2, 1)[t % 4], tick=73 + t, screen=23),
            [("user", HEARD), ("assistant", words(REPLY, t + 1, 44))], "talking")
    for t in range(10):
        add(Pose(chair=180, eyes="happy", tick=121 + t, screen=23), [("user", HEARD), ("assistant", REPLY)], "talking")
    for t, c in enumerate(quick_turn(180, 0)):
        add(Pose(chair=c, tick=121 + t, screen=23), [("user", HEARD), ("assistant", REPLY)], "idle")
    for t in range(24):
        add(Pose(typing=t // 4 % 2, tick=127 + t, screen=24 + t, swing=1.5), thought, "idle")
    sleep_segment(add, 151, 48)
    return [f.resize((640, 480), Image.NEAREST) for f in frames]


def sleep_segment(add, t0, screen0):
    """Work slows and stops, arms drop, nods off at the desk, sleeps; a wakeword wakes it."""
    thought = [("thought", THOUGHT)]
    yawn = [("thought", "*yawn*")]
    for t in range(16):
        add(Pose(typing=t // 8 % 2, tick=t0 + t, screen=screen0 + t // 3, swing=0.8), thought, "idle")
    screen = screen0 + 5
    for t in range(12):
        add(Pose(rest_arms=True, screen=screen), yawn, "idle")
    for nod in (2, 2, 1):
        for b in (1, 1, 2, 2, 2, 2) + (nod,) * 6 + (0, 0, 0, 0):
            add(Pose(rest_arms=True, bob=b, screen=screen), yawn, "sleepy")
    for t in range(72):
        add(Pose(rest_arms=True, bob=1, screen=screen, zzz=t / 36 % 1), [], "sleeping")
    for b in (-1, -1, 0):
        add(Pose(bob=b, screen=screen), [], "wakeword?")
    for t in range(6):
        add(Pose(head=min(95, t * 32), screen=screen), [], "wakeword?")
    for t, c in enumerate(quick_turn(0, 180)):
        add(Pose(chair=c, head=max(0, 95 - c), screen=screen), [], "listening")
    for t in range(16):
        add(Pose(chair=180, screen=screen), [("user", words(WAKE_HEARD, t + 1, 10))], "listening")


def sleep_story():
    frames = []
    add = recorder(frames, seed=3)
    for t in range(24):
        add(Pose(typing=t // 4 % 2, tick=t, screen=t, swing=1.5), [("thought", THOUGHT)], "idle")
    sleep_segment(add, 24, 24)
    return [f.resize((640, 480), Image.NEAREST) for f in frames]


def turn_gif(scale=4):
    chairs = [0] * 8 + quick_turn(0, 180) + [180] * 10 + quick_turn(180, 0)
    frames = []
    for t, c in enumerate(chairs):
        s = render(Pose(chair=c, tick=t, screen=min(t, 7), typing=t // 4 % 2 if c == 0 else 0, swing=1.5 if c == 0 else 0), scale)
        f = Image.new("RGB", s.size, config.BG)
        f.paste(s, (0, 0), s)
        frames.append(f)
    return frames


def main():
    OUT.mkdir(exist_ok=True)
    sheet().save(OUT / "poses.png")
    turn = turn_gif()
    turn[0].save(OUT / "turn.gif", save_all=True, append_images=turn[1:], duration=1000 // config.FPS, loop=0)
    frames = story()
    for name, i in (("idle", 5), ("listening", 55), ("thinking", 65), ("talking", 95), ("talking_end", 120)):
        frames[i].save(OUT / f"screen_{name}.png")
    frames[0].save(OUT / "story.gif", save_all=True, append_images=frames[1:], duration=1000 // config.FPS, loop=0)
    sleep = sleep_story()
    sleep[110].save(OUT / "screen_asleep.png")
    sleep[0].save(OUT / "sleep.gif", save_all=True, append_images=sleep[1:], duration=1000 // config.FPS, loop=0)


if __name__ == "__main__":
    main()
