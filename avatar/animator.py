import queue
import random
import threading
import time
from dataclasses import replace

from avatar import config
from avatar.life import Life
from avatar.scene import TextView, compose
from avatar.sprite import Pose

STATES = ("idle", "wakeword", "listening", "thinking", "talking", "interrupted", "sleeping")
FACING = {"listening", "thinking", "talking", "interrupted", "happy"}
ROLES = ("user", "assistant", "thought")
NODS = (1, 1, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 0, 0, 0, 0)


def quick_turn(a, b, n=5, overshoot=14):
    """Eased swivel from a to b, with an optional one-frame overshoot before settling."""
    eased = [a + (b - a) * (3 * t * t - 2 * t * t * t) for t in ((i + 1) / n for i in range(n))]
    if not overshoot:
        return eased
    return eased[:-1] + [b + overshoot * (1 if b > a else -1), b]


class Animator(threading.Thread):
    """Owns the avatar state; drains commands, renders a frame per tick into the frame buffer."""

    def __init__(self, frames, commands: queue.Queue, fps=config.FPS, seed=None):
        super().__init__(name="animator", daemon=True)
        self.frames, self.commands, self.fps = frames, commands, fps
        self.stop_event = threading.Event()
        self.rng = random.Random(seed)
        self.life = Life(seed)
        self.view = TextView()
        self.thoughts = list(config.THOUGHTS)
        self.entries = []
        self.status = {}
        self.tick = 0
        self.screen = 0
        self.chair = 0.0
        self.head = 0.0
        self.turn = []
        self.revealed = 0.0
        self.jolt = 0
        self.thought_at = 0.0
        self._enter("idle")
        self.thought_at = 0.0

    # ---- commands -------------------------------------------------------
    def _enter(self, state):
        now = time.monotonic()
        prev = getattr(self, "state", None)
        self.state, self.since, self.touched = state, now, now
        if prev == "sleeping" and state != "sleeping":
            self.jolt = 3
        if state == "thinking" and prev == "talking" and self.entries and self.entries[-1][0] == "assistant":
            self.revealed = float(len(self.entries[-1][1].split()))   # paused mid-reply: all of it was said
        if state == "sleeping":
            self.entries = []
        if state == "listening":
            self.entries = [e for e in self.entries if e[0] != "thought"]
        if state == "idle":
            self.thought_at = now + config.IDLE_TEXT_HOLD
        current = self.turn[-1] if self.turn else self.chair
        target = 180 if state in FACING else current if state == "wakeword" else 0
        if abs(current - target) > 1 and (not self.turn or self.turn[-1] != target):
            self.turn = quick_turn(self.chair, target)

    def _text(self, role, text, append):
        self.touched = time.monotonic()
        if role == "thought":
            self.entries = [("thought", text)]
            self.thought_at = time.monotonic() + config.THOUGHT_EVERY
            return
        roles = [r for r, _ in self.entries]
        if role == "user" and ("assistant" in roles or "thought" in roles):
            self.entries = []
        if self.entries and self.entries[-1][0] == role:
            old = self.entries[-1][1]
            self.entries[-1] = (role, f"{old} {text}".strip() if append else text)
        else:
            self.entries.append((role, text))
            if role == "assistant":
                self.revealed = 0.0

    def _command(self, cmd):
        kind, *args = cmd
        if kind == "state":
            self._enter(args[0])
        elif kind == "text":
            self._text(*args)
        elif kind == "clear":
            self.entries = []
        elif kind == "thoughts":
            self.thoughts = list(args[0])
        elif kind == "happy":
            self._enter("happy")
        elif kind == "sleep":
            self._enter("sleeping")
            self.since -= 10
        elif kind == "wake":
            self._enter("idle")

    def _drain(self):
        while True:
            try:
                self._command(self.commands.get_nowait())
            except queue.Empty:
                return

    # ---- automatic transitions ------------------------------------------
    def _auto(self, now):
        quiet = now - self.touched
        s = self.state
        if s == "wakeword" and quiet > config.WAKE_TIMEOUT:
            self._enter("idle")
        elif s in ("listening", "interrupted") and quiet > config.LISTEN_TIMEOUT:
            self._enter("idle")
        elif s == "thinking" and quiet > config.THINK_TIMEOUT:
            self._enter("idle")
        elif s == "talking" and quiet > config.TALK_TIMEOUT:
            self._enter("idle")
        elif s == "happy" and now - self.since > config.HAPPY_SECS:
            self._enter("idle")
        elif s == "idle" and now - self.since > config.SLEEP_AFTER:
            self._enter("sleeping")
        elif s == "sleeping" and now - self.since > config.WAKE_AFTER:
            self._enter("idle")
        if s == "idle" and now >= self.thought_at and self.thoughts:
            self.entries = [("thought", self.rng.choice(self.thoughts))]
            self.thought_at = now + config.THOUGHT_EVERY

    # ---- pose -------------------------------------------------------------
    def _pose(self, now):
        t = now - self.since
        s = self.state
        if self.turn:
            self.chair = self.turn.pop(0)
        head_target = 95 if s == "wakeword" and self.chair < 90 else 0
        self.head += max(-32, min(32, head_target - self.head))

        pose = Pose(chair=self.chair, head=self.head, tick=self.tick, screen=self.screen)
        if s == "idle" and not self.turn:
            self.screen += 1
            pose = replace(pose, typing=self.tick // 4 % 2, swing=1.5)
        elif s == "sleeping":
            pose = self._sleep_pose(pose, t)
        elif s == "thinking":
            pose = replace(pose, eyes="up", hand_chin=True)
        elif s == "talking":
            pose = replace(pose, mouth=(0, 1, 2, 1)[self.tick % 4])
            self.revealed += config.TALK_WPS / self.fps
        elif s == "happy":
            pose = replace(pose, eyes="happy")

        blinking, bob = self.life.step(asleep=pose.zzz is not None)
        if blinking and pose.eyes in ("open", "up"):
            pose = replace(pose, eyes="closed")
        if self.jolt:
            self.jolt -= 1
            bob = -1
        return replace(pose, bob=pose.bob + bob)

    def _sleep_pose(self, pose, t):
        if t < 2:
            if self.tick % 3 == 0:
                self.screen += 1
            return replace(pose, typing=self.tick // 8 % 2, swing=0.8)
        nod_frames = len(NODS) * 3
        frame = round((t - 3) * self.fps)
        if t < 3:
            return replace(pose, rest_arms=True)
        if frame < nod_frames:
            return replace(pose, rest_arms=True, bob=NODS[frame % len(NODS)])
        return replace(pose, rest_arms=True, bob=1, zzz=(frame - nod_frames) / (3 * self.fps) % 1)

    def _visible_entries(self):
        entries = list(self.entries)
        if self.state == "sleeping":
            t = time.monotonic() - self.since
            return [("thought", "*yawn*")] if 2 <= t < 5 else []
        replying = entries and entries[-1][0] == "assistant"
        if self.state in ("talking", "thinking") and replying:
            shown = int(self.revealed) if self.state == "thinking" else max(1, int(self.revealed))
            entries[-1] = ("assistant", " ".join(entries[-1][1].split()[:shown]))
        if self.state == "thinking":
            dots = "." * (self.tick // 4 % 3 + 1)
            if replying:
                entries[-1] = ("assistant", f"{entries[-1][1]} {dots}".strip())
            else:
                entries.append(("assistant", dots))
        return entries

    # ---- loop -------------------------------------------------------------
    def step(self):
        now = time.monotonic()
        self._drain()
        self._auto(now)
        pose = self._pose(now)
        entries = self._visible_entries()
        label = "idle" if self.state == "happy" else self.state
        img = compose(pose, entries, label, self.view.step(entries))
        self.frames.write(img.tobytes())
        self.status = {"state": self.state, "entries": self.entries, "chair": round(self.chair),
                       "frame": self.tick, "thoughts": len(self.thoughts)}
        self.tick += 1

    def run(self):
        period = 1 / self.fps
        deadline = time.monotonic()
        while not self.stop_event.is_set():
            self.step()
            deadline += period
            delay = deadline - time.monotonic()
            if delay < -period:
                deadline = time.monotonic()
            self.stop_event.wait(max(0.0, delay))

    def stop(self):
        self.stop_event.set()
