"""Avatar service: animator thread + HTTP API thread + demo window on the main thread.

    python -m avatar [--no-window] [--port 5055]
"""
import argparse
import logging
import queue
import threading

from werkzeug.serving import make_server

from avatar import config
from avatar.animator import Animator
from avatar.api import create_app
from avatar.framebuffer import FrameBuffer


def main():
    parser = argparse.ArgumentParser(prog="avatar")
    parser.add_argument("--no-window", action="store_true", help="headless: only render into the frame buffer")
    parser.add_argument("--host", default=config.API_HOST)
    parser.add_argument("--port", type=int, default=config.API_PORT)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")

    frames = FrameBuffer(config.FRAME_PATH, config.SCREEN_SIZE, create=True)
    commands = queue.Queue()
    animator = Animator(frames, commands)
    animator.start()

    server = make_server(args.host, args.port, create_app(commands, lambda: animator.status), threaded=True)
    threading.Thread(target=server.serve_forever, name="api", daemon=True).start()
    logging.info("api on http://%s:%d, frames at %s", args.host, args.port, config.FRAME_PATH)

    try:
        if args.no_window:
            animator.join()
        else:
            from avatar import viewer
            viewer.run(frames)
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
        animator.stop()


if __name__ == "__main__":
    main()
