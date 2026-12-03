"""Entry for make.fun news-image-20261203.

The stored front-page image is the v3 page -- "41 stories, 6 continents,
one day" (Thursday 3 December 2026). The program writes that image to
the output path, byte for byte. Two modes: default copy, and --verify
which re-checks the written file.
The dimension guard caps images at 1024x1024, and the strengthened --verify re-checks both the sha256 and the parsed dimensions of the written file.
"""

import hashlib
import os
import struct
import sys

MAX_BYTES = 1048576
MAX_DIMENSION = 1024

JPEG_MAGIC = b"\xff\xd8\xff"
PNG_MAGIC = b"\x89PNG"


def fail(message):
    print(message, file=sys.stderr)
    sys.exit(1)


def png_dimensions(data):
    if len(data) < 24:
        fail("error: PNG image is too short to contain an IHDR header")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def jpeg_dimensions(data):
    i = 2
    n = len(data)
    while i + 1 < n:
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        while marker == 0xFF and i + 2 < n:
            i += 1
            marker = data[i + 1]
        if marker in (0xD8, 0xD9, 0x01) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        if i + 3 >= n:
            break
        (seg_len,) = struct.unpack(">H", data[i + 2 : i + 4])
        if seg_len < 2:
            break
        if marker in (0xC0, 0xC2):
            if i + 8 >= n:
                break
            height, width = struct.unpack(">HH", data[i + 5 : i + 9])
            return width, height
        i += 2 + seg_len
    fail("error: could not find a JPEG SOF0/SOF2 segment")


def image_dimensions(data):
    if data[:3] == JPEG_MAGIC:
        return jpeg_dimensions(data)
    if data[:4] == PNG_MAGIC:
        return png_dimensions(data)
    fail("error: source image is neither JPEG nor PNG (bad magic bytes)")


def main(argv):
    verify = "--verify" in argv[1:]

    script_dir = os.path.dirname(os.path.abspath(__file__))
    source_path = os.path.join(script_dir, "entry.png")

    try:
        with open(source_path, "rb") as f:
            data = f.read()
    except OSError as exc:
        fail(f"error: could not read source image {source_path}: {exc}")

    if data[:3] == JPEG_MAGIC:
        is_jpeg = True
    elif data[:4] == PNG_MAGIC:
        is_jpeg = False
    else:
        fail("error: source image is neither JPEG nor PNG (bad magic bytes)")

    if len(data) > MAX_BYTES:
        fail(
            f"error: source image is {len(data)} bytes, exceeding the "
            f"{MAX_BYTES}-byte (1 MiB) cap"
        )

    width, height = image_dimensions(data)

    print(f"dimensions: {width}x{height}")

    if width > MAX_DIMENSION or height > MAX_DIMENSION:
        fail(
            f"error: image dimensions {width}x{height} exceed the "
            f"{MAX_DIMENSION}x{MAX_DIMENSION} limit"
        )

    source_sha256 = hashlib.sha256(data).hexdigest()

    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(outdir, exist_ok=True)
    out_path = os.path.join(outdir, "entry.png")

    with open(out_path, "wb") as f:
        f.write(data)

    print(f"wrote {len(data)} bytes to {out_path}")
    print(f"sha256: {source_sha256}")

    if verify:
        with open(out_path, "rb") as f:
            written = f.read()
        written_sha256 = hashlib.sha256(written).hexdigest()
        if written_sha256 != source_sha256:
            fail(
                "error: verification failed -- written file sha256 "
                f"{written_sha256} differs from source sha256 {source_sha256}"
            )
        written_width, written_height = image_dimensions(written)
        if (written_width, written_height) != (width, height):
            fail(
                "error: verification failed -- written file dimensions "
                f"{written_width}x{written_height} differ from source "
                f"dimensions {width}x{height}"
            )
        print("verify: ok")

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
