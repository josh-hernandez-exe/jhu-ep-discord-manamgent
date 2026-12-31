"""Generate the original unofficial JHU EP community server icon."""

from __future__ import annotations

import argparse
import binascii
import struct
import zlib
from pathlib import Path

SIZE = 512
HERITAGE_BLUE = (0, 45, 114, 255)
SPIRIT_BLUE = (104, 172, 229, 255)
WHITE = (255, 255, 255, 255)
TRANSPARENT = (0, 0, 0, 0)

E_RECTS = (
    (112, 188, 28, 168),
    (112, 188, 112, 28),
    (112, 258, 94, 28),
    (112, 328, 112, 28),
)
P_RECTS = (
    (286, 188, 28, 168),
    (286, 188, 112, 28),
    (286, 258, 94, 28),
    (370, 188, 28, 98),
)
J_RECTS = (
    (143, 98, 65, 12),
    (193, 98, 15, 42),
    (158, 128, 50, 12),
    (143, 116, 15, 24),
)
H_RECTS = (
    (229, 98, 14, 42),
    (267, 98, 14, 42),
    (229, 113, 52, 12),
)
U_RECTS = (
    (302, 98, 14, 30),
    (340, 98, 14, 30),
    (302, 128, 52, 12),
)
COMMUNITY_DOTS = ((206, 400, 10), (256, 400, 10), (306, 400, 10))


def _inside_circle(x: float, y: float, center: float, radius: float) -> bool:
    return (x - center) ** 2 + (y - center) ** 2 <= radius**2


def _inside_rect(x: float, y: float, rect: tuple[int, int, int, int]) -> bool:
    left, top, width, height = rect
    return left <= x < left + width and top <= y < top + height


def _inside_dot(x: float, y: float, dot: tuple[int, int, int]) -> bool:
    center_x, center_y, radius = dot
    return (x - center_x) ** 2 + (y - center_y) ** 2 <= radius**2


def _sample_at(x: float, y: float) -> tuple[int, int, int, int]:
    center = SIZE / 2
    if not _inside_circle(x, y, center, 240):
        return TRANSPARENT
    distance_squared = (x - center) ** 2 + (y - center) ** 2
    if distance_squared >= 220**2:
        return SPIRIT_BLUE
    if any(_inside_rect(x, y, rect) for rect in (*J_RECTS, *H_RECTS, *U_RECTS, *E_RECTS, *P_RECTS)):
        return WHITE
    if 178 <= x <= 334 and 410 <= y < 418:
        return SPIRIT_BLUE
    if any(_inside_dot(x, y, dot) for dot in COMMUNITY_DOTS):
        return WHITE
    return HERITAGE_BLUE


def _antialiased_pixel(x: int, y: int) -> tuple[int, int, int, int]:
    samples = 3
    totals = [0, 0, 0, 0]
    for sub_y in range(samples):
        for sub_x in range(samples):
            color = _sample_at(
                x + (sub_x + 0.5) / samples,
                y + (sub_y + 0.5) / samples,
            )
            for index in range(4):
                totals[index] += color[index]
    return tuple(round(total / (samples * samples)) for total in totals)  # type: ignore[return-value]


def svg_text() -> str:
    letter_rects = "\n".join(
        f'    <rect x="{x}" y="{y}" width="{width}" height="{height}" />'
        for x, y, width, height in (
            *J_RECTS,
            *H_RECTS,
            *U_RECTS,
            *E_RECTS,
            *P_RECTS,
        )
    )
    dot_circles = "\n".join(
        f'    <circle cx="{x}" cy="{y}" r="{radius}" />' for x, y, radius in COMMUNITY_DOTS
    )
    svg_open = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE}" '
        f'height="{SIZE}" viewBox="0 0 {SIZE} {SIZE}" role="img" '
        'aria-labelledby="title description">'
    )
    description = (
        "An original stacked JHU EP community mark on a Heritage Blue field. "
        "Three nodes represent students, faculty, and alumni. It is not an "
        "official Johns Hopkins logo."
    )
    return f"""{svg_open}
  <title id="title">JHU EP community original mark</title>
  <description id="description">{description}</description>
  <circle cx="256" cy="256" r="240" fill="#002D72" />
  <circle cx="256" cy="256" r="230" fill="none" stroke="#68ACE5" stroke-width="20" />
  <g fill="#FFFFFF">
{letter_rects}
{dot_circles}
  </g>
  <path d="M178 414H334" fill="none" stroke="#68ACE5" stroke-width="8" />
</svg>
"""


def png_bytes() -> bytes:
    raw = bytearray()
    for y in range(SIZE):
        raw.append(0)
        for x in range(SIZE):
            raw.extend(_antialiased_pixel(x, y))

    def chunk(kind: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + kind
            + data
            + struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF)
        )

    header = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(bytes(raw), level=9))
        + chunk(b"IEND", b"")
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate the original JHU EP community server icon."
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("branding"),
        help="Output directory (default: branding)",
    )
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "server-icon.svg").write_text(svg_text(), encoding="utf-8")
    (args.out / "server-icon.png").write_bytes(png_bytes())
    print(f"generated {args.out / 'server-icon.svg'}")
    print(f"generated {args.out / 'server-icon.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
