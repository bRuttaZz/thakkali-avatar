"""Double-buffered RGB frame in a memory-mapped file, readable from any thread or process.

Layout: 32-byte header (magic, width, height, published slot, seq) then two RGB888 slots.
seq is a seqlock counter: odd while a frame is being written, even once published.
The published slot is always (seq // 2) % 2; the writer only ever fills the other one.
Readers retry if seq moved by more than one while they copied.
"""
import mmap
import os
import struct
import time

MAGIC = b"TKAV"
HEADER = struct.Struct("<4sHHIQ")
HEADER_SIZE = 32
SEQ = struct.Struct("<Q")
SEQ_OFFSET = 12


class FrameBuffer:
    def __init__(self, path, size, create=False):
        self.path, self.size = path, size
        self.frame_bytes = size[0] * size[1] * 3
        total = HEADER_SIZE + 2 * self.frame_bytes
        flags = os.O_RDWR | (os.O_CREAT | os.O_TRUNC if create else 0)
        fd = os.open(path, flags, 0o644)
        try:
            if create:
                os.ftruncate(fd, total)
            self.mm = mmap.mmap(fd, total)
        finally:
            os.close(fd)
        if create:
            self._header(0, 0)
        elif self.mm[:4] != MAGIC:
            raise ValueError(f"{path} is not an avatar frame buffer")

    @classmethod
    def attach(cls, path, timeout=None):
        """Open an existing buffer, waiting for the writer to create it; size comes from the header."""
        start = time.monotonic()
        while True:
            try:
                with open(path, "rb") as f:
                    magic, w, h, _, _ = HEADER.unpack(f.read(HEADER.size))
                if magic == MAGIC:
                    return cls(path, (w, h))
            except (FileNotFoundError, struct.error):
                pass
            if timeout is not None and time.monotonic() - start > timeout:
                raise TimeoutError(f"no frame buffer at {path}")
            time.sleep(0.2)

    def _header(self, active, seq):
        self.mm[:HEADER.size] = HEADER.pack(MAGIC, *self.size, active, seq)

    def _seq(self):
        return SEQ.unpack_from(self.mm, SEQ_OFFSET)[0]

    def _set_seq(self, seq):
        SEQ.pack_into(self.mm, SEQ_OFFSET, seq)

    def _slot(self, i):
        start = HEADER_SIZE + i * self.frame_bytes
        return start, start + self.frame_bytes

    def write(self, rgb: bytes):
        seq = self._seq()
        target = (seq // 2 + 1) % 2
        self._set_seq(seq + 1)
        a, b = self._slot(target)
        self.mm[a:b] = rgb
        self._header(target, seq + 2)

    def read(self):
        """Return (frame number, rgb bytes) of the latest complete frame."""
        while True:
            seq = self._seq()
            a, b = self._slot(seq // 2 % 2)
            data = self.mm[a:b]
            if self._seq() - seq <= 1:
                return seq // 2, data

    @property
    def frame(self):
        return self._seq() // 2

    def close(self):
        self.mm.close()
