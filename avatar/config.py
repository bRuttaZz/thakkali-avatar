import os
from pathlib import Path

HERE = Path(__file__).resolve().parent

# display
SCREEN_SIZE = (320, 240)
SPRITE_SCALE = 2
FPS = 12

AVATAR_POS = (0, 104)
TEXT_BOX = (76, 10, 312, 96)
STATUS_POS = (316, 236)

FONT_PATH = os.environ.get("AVATAR_FONT", str(HERE / "fonts" / "unifont.otf"))
FONT_SIZE = 16
LINE_HEIGHT = 19

BG = (0, 0, 0)
FG = (234, 230, 220)
DIM = (90, 105, 136)
USER_FG = (130, 134, 145)
THOUGHT_FG = (196, 140, 140)
ENTRY_GAP = 6
SCROLL_EASE = 0.35

# life
BLINK_EVERY = (2.0, 5.0)      # seconds between blinks
DOUBLE_BLINK = 0.2
BREATH = (3.0, 4.5)           # seconds per breath, picked randomly each cycle
SLEEP_BREATH = (4.5, 6.0)

# behaviour (seconds)
WAKE_TIMEOUT = 4.0            # wakeword peek without a confirmed listen -> back to work
LISTEN_TIMEOUT = 10.0         # listening/interrupted with no new speech -> back to work
THINK_TIMEOUT = 30.0
TALK_TIMEOUT = 60.0           # talking with no updates -> back to work
HAPPY_SECS = 1.0              # happy squint after talking, before turning back
SLEEP_AFTER = 300.0           # idle this long -> doze off at the desk
WAKE_AFTER = 300.0            # asleep this long -> wake up and get back to work (and thoughts)
IDLE_TEXT_HOLD = 8.0          # keep the last exchange on screen this long after going idle
THOUGHT_EVERY = 20.0          # rotate idle thoughts
TALK_WPS = 2.6                # words revealed per second while talking
THOUGHTS = [
    "hmm, maybe the wakeword model needs more negative samples...",
    "should I water the plant today?",
    "refactoring is just tidying up my thoughts",
    "one more line and then a tea break",
]

# shared frame buffer: any process can attach and read frames
FRAME_PATH = os.environ.get("AVATAR_FRAME_PATH", "/dev/shm/thakkali-avatar.frame")

# api / window
API_HOST = os.environ.get("AVATAR_HOST", "0.0.0.0")
API_PORT = int(os.environ.get("AVATAR_PORT", "5055"))
SECRET = os.environ.get("THAKKALI_SECRET", "")   # when set, requests need "Authorization: Bearer <secret>"
WINDOW_TITLE = "thakkali demo-window"
WINDOW_SCALE = int(os.environ.get("AVATAR_WINDOW_SCALE", "2"))
