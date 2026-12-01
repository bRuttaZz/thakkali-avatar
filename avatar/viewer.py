"""Demo window: shows frames from the shared frame buffer. Runs in-process or standalone:

    python -m avatar.viewer
"""
import tkinter as tk

from PIL import Image, ImageTk

from avatar import config
from avatar.framebuffer import FrameBuffer


def run(frames=None, scale=config.WINDOW_SCALE, title=config.WINDOW_TITLE):
    frames = frames or FrameBuffer.attach(config.FRAME_PATH)
    size = (frames.size[0] * scale, frames.size[1] * scale)
    root = tk.Tk()
    root.title(title)
    root.configure(bg="black")
    root.resizable(False, False)
    label = tk.Label(root, bg="black", bd=0, highlightthickness=0)
    label.pack()
    last = -1

    def refresh():
        nonlocal last
        frame, data = frames.read()
        if frame != last:
            last = frame
            img = Image.frombytes("RGB", frames.size, data).resize(size, Image.NEAREST)
            label.image = ImageTk.PhotoImage(img)
            label.configure(image=label.image)
        root.after(max(1, 500 // config.FPS), refresh)

    refresh()
    root.mainloop()


if __name__ == "__main__":
    run()
