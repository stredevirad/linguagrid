"""Write the PWA icons web/public/icon-192.png and icon-512.png (Chrome needs PNG icons to offer "Install app").

Pure Python (zlib + struct), no Pillow: an amber rounded square with a white 3x3 grid - "LinguaGrid".
The icon keeps its drawing inside the middle 80%, so it also works as a "maskable" icon (Android crops the edges).
Run: .venv\\Scripts\\python scripts\\make_icons.py   (the PNGs are committed; re-run only to change the design)
"""
from __future__ import annotations

import struct
import zlib
from pathlib import Path

PUBLIC = Path(__file__).resolve().parent.parent / "web" / "public"
AMBER = (245, 158, 11)
DARK = (30, 41, 59)
WHITE = (255, 255, 255)


def pixel(x: float, y: float) -> tuple[int, int, int]:
    """Colour at (x, y), both in 0..1 of the icon size."""
    # Full-bleed amber background (maskable icons must not be transparent at the edges).
    inner = 0.2 <= x <= 0.8 and 0.2 <= y <= 0.8
    if not inner:
        return AMBER
    # A 3x3 grid of rounded white cells with dark gaps; the middle cell is dark, like an "offline" dot.
    gx, gy = (x - 0.2) / 0.6 * 3, (y - 0.2) / 0.6 * 3
    cx, cy = gx - int(min(gx, 2.999)), gy - int(min(gy, 2.999))
    if not (0.08 <= cx <= 0.92 and 0.08 <= cy <= 0.92):
        return AMBER
    if int(min(gx, 2.999)) == 1 and int(min(gy, 2.999)) == 1:
        return DARK
    return WHITE


def png(size: int) -> bytes:
    rows = bytearray()
    for j in range(size):
        rows.append(0)  # filter type: none
        for i in range(size):
            rows.extend(pixel((i + 0.5) / size, (j + 0.5) / size))

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)  # 8-bit RGB
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(bytes(rows), 9)) + chunk(b"IEND", b"")


if __name__ == "__main__":
    for size in (192, 512):
        out = PUBLIC / f"icon-{size}.png"
        out.write_bytes(png(size))
        print(f"wrote {out} ({out.stat().st_size} bytes)")
