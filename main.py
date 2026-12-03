"""Entry for make.fun competition news-image-20261203.

Writes the repo's stored front-page image to the output path, byte for byte.
Modes: default copy mode, and --verify mode (re-checks the written file's sha256).
"""

import hashlib
import os
import sys
from pathlib import Path


def main() -> int:
    script_dir = Path(__file__).resolve().parent
    source = script_dir / "entry.png"

    try:
        data = source.read_bytes()
    except OSError as exc:
        print(f"error: could not read {source}: {exc}", file=sys.stderr)
        return 1

    if len(data) > 1048576:
        print(
            f"error: source image is {len(data)} bytes, larger than the "
            "1048576-byte (1 MiB) competition cap",
            file=sys.stderr,
        )
        return 1

    is_jpeg = data[:3] == b"\xff\xd8\xff"
    is_png = data[:4] == b"\x89PNG"
    if not (is_jpeg or is_png):
        print(
            "error: entry.png is neither a JPEG nor a PNG image "
            "(unrecognized magic bytes)",
            file=sys.stderr,
        )
        return 1

    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")
    output_dir.mkdir(parents=True, exist_ok=True)

    dest = output_dir / "entry.png"
    dest.write_bytes(data)

    digest = hashlib.sha256(data).hexdigest()
    print(f"wrote {len(data)} bytes to {dest}")
    print(f"sha256: {digest}")

    if "--verify" in sys.argv[1:]:
        try:
            written = dest.read_bytes()
        except OSError as exc:
            print(f"error: could not re-read {dest}: {exc}", file=sys.stderr)
            return 1
        written_digest = hashlib.sha256(written).hexdigest()
        if written_digest != digest:
            print(
                f"error: verify failed: written file sha256 {written_digest} "
                f"differs from source sha256 {digest}",
                file=sys.stderr,
            )
            return 1
        print(f"verified sha256: {written_digest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
