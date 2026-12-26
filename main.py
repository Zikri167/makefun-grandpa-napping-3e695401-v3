#!/usr/bin/env python3
"""Deliver the grandpa illustration to the expected output location.

The picture ships next to this script as artwork.png. Running the
script checks that the file really is a 1024x1024 PNG and then writes
an exact copy to /output/entry.png.
"""

import hashlib
import os
import struct
import sys
from pathlib import Path

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
EXPECTED_SIZE = (1024, 1024)
MAX_BYTES = 1024 * 1024  # the bounty caps the entry at 1 MiB


def png_dimensions(data):
    """Return (width, height) from the IHDR chunk of PNG bytes."""
    if len(data) < 24 or not data.startswith(PNG_MAGIC):
        raise ValueError("artwork.png does not start with a PNG signature")
    if data[12:16] != b"IHDR":
        raise ValueError("first PNG chunk is not IHDR")
    # Bytes 16..24 of a PNG hold the big-endian width and height.
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def main():
    here = Path(__file__).resolve().parent
    source = here / "artwork.png"
    if not source.is_file():
        print(f"missing bundled artwork: {source}", file=sys.stderr)
        return 1

    payload = source.read_bytes()
    if len(payload) > MAX_BYTES:
        print(f"artwork is {len(payload)} bytes, over the 1 MiB cap",
              file=sys.stderr)
        return 1
    size = png_dimensions(payload)
    if size != EXPECTED_SIZE:
        print(f"expected {EXPECTED_SIZE}, found {size}", file=sys.stderr)
        return 1

    out_dir = Path(os.environ.get("ENTRY_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.png"
    # Write beside the target first, then swap it in, so an interrupted
    # run can never leave a half-written entry.png behind.
    staging = out_dir / ".entry.png.tmp"
    staging.write_bytes(payload)
    os.replace(staging, target)
    digest = hashlib.sha256(payload).hexdigest()
    if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
        print("written entry.png does not match artwork.png", file=sys.stderr)
        return 1
    print(f"wrote {target} ({len(payload)} bytes, {size[0]}x{size[1]}, "
          f"sha256 {digest})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
