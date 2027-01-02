"""Generate the Discord icon from the official Johns Hopkins shield asset."""

from __future__ import annotations

import argparse
import binascii
import hashlib
import math
import struct
import zlib
from functools import lru_cache
from pathlib import Path

SIZE = 512
HERITAGE_BLUE = (0, 45, 114, 255)
TRANSPARENT = (0, 0, 0, 0)
ICON_RADIUS = 250.0
SHIELD_X = 36.0
SHIELD_Y = 36.0
SHIELD_SIZE = 440.0

ROOT = Path(__file__).resolve().parents[1]
OFFICIAL_DIRECTORY = ROOT / "branding" / "official"
OFFICIAL_SHIELD_SVG = OFFICIAL_DIRECTORY / "university.shield.rgb.white.svg"
OFFICIAL_SHIELD_PNG = OFFICIAL_DIRECTORY / "university.shield.rgb.white.png"
OFFICIAL_SHIELD_SVG_SHA256 = "3d14d7a191757c4aa897c5b489eafb44dec45461a3bc97673381deaf3df352fc"
OFFICIAL_SHIELD_PNG_SHA256 = "b388a29afc52070edd234a0f18d3cc9d24b9d2afc0a3ce604890a70875cb5ce8"


def _verify_asset(path: Path, expected_sha256: str) -> bytes:
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != expected_sha256:
        raise ValueError(f"{path} does not match the pinned official JHU asset")
    return data


def _official_svg_text() -> str:
    return _verify_asset(OFFICIAL_SHIELD_SVG, OFFICIAL_SHIELD_SVG_SHA256).decode("utf-8")


def _paeth(left: int, above: int, upper_left: int) -> int:
    estimate = left + above - upper_left
    left_distance = abs(estimate - left)
    above_distance = abs(estimate - above)
    upper_left_distance = abs(estimate - upper_left)
    if left_distance <= above_distance and left_distance <= upper_left_distance:
        return left
    if above_distance <= upper_left_distance:
        return above
    return upper_left


@lru_cache(maxsize=1)
def _official_rgba() -> tuple[int, int, bytes]:
    data = _verify_asset(OFFICIAL_SHIELD_PNG, OFFICIAL_SHIELD_PNG_SHA256)
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("official shield PNG has an invalid signature")

    chunks: list[bytes] = []
    width = 0
    height = 0
    position = 8
    while position < len(data):
        length = struct.unpack(">I", data[position : position + 4])[0]
        kind = data[position + 4 : position + 8]
        payload = data[position + 8 : position + 8 + length]
        if kind == b"IHDR":
            width, height, bit_depth, color_type, compression, filtering, interlace = struct.unpack(
                ">IIBBBBB", payload
            )
            if (bit_depth, color_type, compression, filtering, interlace) != (8, 6, 0, 0, 0):
                raise ValueError("official shield PNG must be 8-bit RGBA")
        elif kind == b"IDAT":
            chunks.append(payload)
        elif kind == b"IEND":
            break
        position += 12 + length

    if not width or not height or not chunks:
        raise ValueError("official shield PNG is missing image data")

    scanlines = zlib.decompress(b"".join(chunks))
    stride = width * 4
    if len(scanlines) != height * (stride + 1):
        raise ValueError("official shield PNG has unexpected scanline data")

    pixels = bytearray(stride * height)
    previous = bytearray(stride)
    for y in range(height):
        source_offset = y * (stride + 1)
        filter_type = scanlines[source_offset]
        row = bytearray(scanlines[source_offset + 1 : source_offset + 1 + stride])
        if filter_type == 1:
            for index in range(4, stride):
                row[index] = (row[index] + row[index - 4]) & 255
        elif filter_type == 2:
            row = bytearray(
                (value + prior) & 255 for value, prior in zip(row, previous, strict=True)
            )
        elif filter_type == 3:
            for index in range(stride):
                left = row[index - 4] if index >= 4 else 0
                row[index] = (row[index] + ((left + previous[index]) // 2)) & 255
        elif filter_type == 4:
            for index in range(stride):
                left = row[index - 4] if index >= 4 else 0
                upper_left = previous[index - 4] if index >= 4 else 0
                row[index] = (row[index] + _paeth(left, previous[index], upper_left)) & 255
        elif filter_type != 0:
            raise ValueError(f"official shield PNG uses unsupported filter {filter_type}")
        pixels[y * stride : (y + 1) * stride] = row
        previous = row
    return width, height, bytes(pixels)


def _bilinear_channel(
    pixels: bytes,
    source_width: int,
    source_height: int,
    x: float,
    y: float,
    channel: int,
) -> int:
    left = max(0, min(source_width - 1, math.floor(x)))
    top = max(0, min(source_height - 1, math.floor(y)))
    right = min(source_width - 1, left + 1)
    bottom = min(source_height - 1, top + 1)
    x_weight = max(0.0, min(1.0, x - left))
    y_weight = max(0.0, min(1.0, y - top))

    def value(pixel_x: int, pixel_y: int) -> int:
        return pixels[(pixel_y * source_width + pixel_x) * 4 + channel]

    upper = value(left, top) * (1 - x_weight) + value(right, top) * x_weight
    lower = value(left, bottom) * (1 - x_weight) + value(right, bottom) * x_weight
    return round(upper * (1 - y_weight) + lower * y_weight)


def _shield_pixel(x: float, y: float) -> tuple[int, int, int, int] | None:
    if not (SHIELD_X <= x < SHIELD_X + SHIELD_SIZE and SHIELD_Y <= y < SHIELD_Y + SHIELD_SIZE):
        return None
    width, height, pixels = _official_rgba()
    source_x = (x - SHIELD_X) * width / SHIELD_SIZE - 0.5
    source_y = (y - SHIELD_Y) * height / SHIELD_SIZE - 0.5
    return tuple(
        _bilinear_channel(pixels, width, height, source_x, source_y, channel)
        for channel in range(4)
    )  # type: ignore[return-value]


def _inside_circle(x: float, y: float) -> bool:
    center = SIZE / 2
    return (x - center) ** 2 + (y - center) ** 2 <= ICON_RADIUS**2


def _sample_at(x: float, y: float) -> tuple[int, int, int, int]:
    if not _inside_circle(x, y):
        return TRANSPARENT
    shield = _shield_pixel(x, y)
    if shield is None or shield[3] == 0:
        return HERITAGE_BLUE
    alpha = shield[3]
    return (
        *(
            round((shield[channel] * alpha + HERITAGE_BLUE[channel] * (255 - alpha)) / 255)
            for channel in range(3)
        ),
        255,
    )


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
    official_svg = _official_svg_text()
    svg_start = official_svg.index("<svg")
    content_start = official_svg.index(">", svg_start) + 1
    content_end = official_svg.rindex("</svg>")
    shield_content = "\n".join(
        line.rstrip() for line in official_svg[content_start:content_end].splitlines()
    )
    description = (
        "The official white Johns Hopkins University shield from the university "
        "brand download package, centered intact on a Heritage Blue field for an "
        "unofficial student-and-alumni community."
    )
    svg_open = (
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{SIZE}" height="{SIZE}" viewBox="0 0 {SIZE} {SIZE}" '
        'role="img" aria-labelledby="title description">'
    )
    shield_open = (
        f'<svg x="{SHIELD_X:g}" y="{SHIELD_Y:g}" '
        f'width="{SHIELD_SIZE:g}" height="{SHIELD_SIZE:g}" '
        'viewBox="0 0 1000 1000">'
    )
    return f"""{svg_open}
  <title id="title">JHU EP community official shield mark</title>
  <description id="description">{description}</description>
  <circle cx="256" cy="256" r="{ICON_RADIUS:g}" fill="#002D72" />
  {shield_open}
{shield_content}
  </svg>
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
        description="Generate the Discord icon from the official JHU shield mark."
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
