"""Cutest Kitten Picture Showdown (make.fun bounty
u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115).

Deterministic entry program: copies the bundled AI-generated kitten
picture (kitten.jpg, a tiny cream kitten asleep in a knitted mitten)
byte-for-byte to /output/entry.png. No randomness, no network, no
generation at run time, so running it twice produces byte-identical
output. The output is a whole JPEG at 1024x1024, under the 1 MiB gate.
"""

import hashlib
import os
import struct
import sys

SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kitten.jpg")
OUTPUT_DIR = "/output"
OUTPUT_PATH = os.path.join(OUTPUT_DIR, "entry.png")
MAX_BYTES = 1_048_576
MAX_DIM = 1024


def png_dimensions(data):
    """Return (width, height) from a PNG IHDR chunk, or None."""
    if len(data) < 33 or data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    if data[12:16] != b"IHDR":
        return None
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def jpeg_dimensions(data):
    """Return (width, height) from JPEG SOF markers, or None if not found."""
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        return None
    i = 2
    while i + 9 < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        if i + 4 > len(data):
            return None
        length = struct.unpack(">H", data[i + 2:i + 4])[0]
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            if i + 9 <= len(data):
                height, width = struct.unpack(">HH", data[i + 5:i + 9])
                return width, height
            return None
        i += 2 + length
    return None


def validate(data):
    """Check the image is a whole PNG/JPEG within the gate limits."""
    if not data:
        raise ValueError("bundled image is empty")
    if len(data) > MAX_BYTES:
        raise ValueError(
            "bundled image is %d bytes, over the 1 MiB gate" % len(data)
        )
    dims = png_dimensions(data) or jpeg_dimensions(data)
    if dims is None:
        raise ValueError("bundled image is not a whole PNG or JPEG")
    # A JPEG must end with its EOI marker; without it the file is truncated.
    if data[:2] == b"\xff\xd8" and data[-2:] != b"\xff\xd9":
        raise ValueError("bundled JPEG is truncated (missing EOI marker)")
    width, height = dims
    if width > MAX_DIM or height > MAX_DIM:
        raise ValueError(
            "bundled image is %dx%d, over the 1024x1024 gate" % (width, height)
        )
    return dims


def main():
    with open(SOURCE, "rb") as fh:
        data = fh.read()
    width, height = validate(data)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    with open(OUTPUT_PATH, "wb") as fh:
        fh.write(data)
    digest = hashlib.sha256(data).hexdigest()
    print("wrote %s (%dx%d, %d bytes, sha256 %s)"
          % (OUTPUT_PATH, width, height, len(data), digest))
    return 0


if __name__ == "__main__":
    sys.exit(main())
