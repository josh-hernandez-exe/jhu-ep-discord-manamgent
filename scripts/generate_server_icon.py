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

OUTER_SHIELD = (
    (256, 64),
    (388, 108),
    (382, 258),
    (354, 326),
    (304, 386),
    (256, 426),
    (208, 386),
    (158, 326),
    (130, 258),
    (124, 108),
)
INNER_SHIELD = (
    (256, 94),
    (362, 129),
    (356, 247),
    (335, 306),
    (292, 354),
    (256, 386),
    (220, 354),
    (177, 306),
    (156, 247),
    (150, 129),
)
COMMUNITY_CHEVRON = (
    (168, 218),
    (204, 190),
    (256, 242),
    (308, 190),
    (344, 218),
    (344, 246),
    (256, 334),
    (168, 246),
)
COMMUNITY_DOTS = ((198, 168, 20), (314, 168, 20), (256, 356, 20))


def _inside_circle(x: float, y: float, center: float, radius: float) -> bool:
    return (x - center) ** 2 + (y - center) ** 2 <= radius**2


def _inside_polygon(x: float, y: float, points: tuple[tuple[int, int], ...]) -> bool:
    inside = False
    previous_x, previous_y = points[-1]
    for current_x, current_y in points:
        if (current_y > y) != (previous_y > y):
            intersection_x = (previous_x - current_x) * (y - current_y) / (
                previous_y - current_y
            ) + current_x
            if x < intersection_x:
                inside = not inside
        previous_x, previous_y = current_x, current_y
    return inside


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
    if _inside_polygon(x, y, INNER_SHIELD):
        if any(_inside_dot(x, y, dot) for dot in COMMUNITY_DOTS):
            return WHITE
        if _inside_polygon(x, y, COMMUNITY_CHEVRON):
            return SPIRIT_BLUE
        return HERITAGE_BLUE
    if _inside_polygon(x, y, OUTER_SHIELD):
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
    dot_circles = "\n".join(
        f'    <circle cx="{x}" cy="{y}" r="{radius}" />' for x, y, radius in COMMUNITY_DOTS
    )
    outer_points = " ".join(f"{x},{y}" for x, y in OUTER_SHIELD)
    inner_points = " ".join(f"{x},{y}" for x, y in INNER_SHIELD)
    chevron_points = " ".join(f"{x},{y}" for x, y in COMMUNITY_CHEVRON)
    svg_open = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE}" '
        f'height="{SIZE}" viewBox="0 0 {SIZE} {SIZE}" role="img" '
        'aria-labelledby="title description">'
    )
    description = (
        "An original shield-led JHU EP community mark on a Heritage Blue field. "
        "Three nodes represent students, faculty, and alumni. The silhouette is "
        "an original community graphic, not the official Johns Hopkins shield."
    )
    return f"""{svg_open}
  <title id="title">JHU EP community shield-led mark</title>
  <description id="description">{description}</description>
  <circle cx="256" cy="256" r="240" fill="#002D72" />
  <circle cx="256" cy="256" r="230" fill="none" stroke="#68ACE5" stroke-width="20" />
  <polygon points="{outer_points}" fill="#FFFFFF" />
  <polygon points="{inner_points}" fill="#002D72" />
  <polygon points="{chevron_points}" fill="#68ACE5" />
  <g fill="#FFFFFF">
{dot_circles}
  </g>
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
        description="Generate the original shield-led JHU EP community server icon."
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
