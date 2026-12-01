"""Save the current avatar frame from the shared frame buffer (works from any process)."""
import sys
from pathlib import Path

from PIL import Image

from avatar import config
from avatar.framebuffer import FrameBuffer

if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "out/snapshot.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    fb = FrameBuffer.attach(config.FRAME_PATH, timeout=10)
    frame, data = fb.read()
    Image.frombytes("RGB", fb.size, data).save(out)
    print(f"frame {frame} -> {out}")
