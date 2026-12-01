import math
import random

from avatar import config


class Life:
    """Small random motions that make the avatar feel alive: blinks and breathing."""

    def __init__(self, seed=None, fps=config.FPS):
        self.rng = random.Random(seed)
        self.fps = fps
        self.frame = 0
        self.blink_at = self._next_blink()
        self.blink_left = 0
        self.breath = 0.0
        self.breath_period = self._next_period(False)

    def _next_blink(self):
        return self.frame + round(self.fps * self.rng.uniform(*config.BLINK_EVERY))

    def _next_period(self, asleep):
        lo, hi = config.SLEEP_BREATH if asleep else config.BREATH
        return self.rng.uniform(lo, hi)

    def step(self, asleep=False):
        """Advance one frame; returns (blinking, bob)."""
        self.frame += 1
        if self.frame >= self.blink_at:
            self.blink_left = 2
            double = self.rng.random() < config.DOUBLE_BLINK
            self.blink_at = self.frame + (4 if double else 0) + round(self.fps * self.rng.uniform(*config.BLINK_EVERY))
        blinking = self.blink_left > 0
        self.blink_left = max(0, self.blink_left - 1)

        self.breath += 2 * math.pi / (self.fps * self.breath_period)
        if self.breath >= 2 * math.pi:
            self.breath -= 2 * math.pi
            self.breath_period = self._next_period(asleep)
        inhale = math.sin(self.breath) > 0.2
        bob = (0 if inhale else 1) if asleep else (-1 if inhale else 0)
        return blinking, bob
