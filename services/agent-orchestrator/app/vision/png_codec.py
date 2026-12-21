"""Stdlib-only PNG codec for the vision capture path (M-025 / F-087).

Decodes 8-bit RGB/RGBA non-interlaced PNGs (rejecting anything else with
``PngError``), encodes 8-bit RGB PNGs deterministically, and downscales by a
fixed nearest-neighbour factor. No third-party dependency is added.
"""
from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
#: Hard ceiling on decoded pixels (bounds zlib expansion of hostile headers).
MAX_PIXELS = 4_000_000
#: Byte size a 600x600 noise fixture downscales comfortably below.
DEFAULT_DOWNSCALE_FACTOR = 0.75
#: The smallest edge the cap loop may shrink an image to.
MIN_DIMENSION = 8


class PngError(Exception):
    """Decode/encode failure; ``outcome`` is the closed vision outcome to record."""

    def __init__(self, reason: str, outcome: str = "CAPTURE_FAILED") -> None:
        self.reason = reason
        self.outcome = outcome
        super().__init__(reason)


@dataclass
class ImagePixels:
    """Decoded 8-bit RGB image: ``rows[y]`` holds ``3 * width`` bytes."""

    width: int
    height: int
    rows: list[bytearray]


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def decode_png(data: bytes) -> ImagePixels:
    """Decode an 8-bit RGB/RGBA non-interlaced PNG into ``ImagePixels``."""
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise PngError("unsupported_image_format")
    raw_bytes = bytes(data)
    if not raw_bytes.startswith(PNG_SIGNATURE):
        raise PngError("unsupported_image_format")
    pos = len(PNG_SIGNATURE)
    ihdr: tuple[int, ...] | None = None
    idat_parts: list[bytes] = []
    seen_iend = False
    while pos + 8 <= len(raw_bytes):
        length = struct.unpack(">I", raw_bytes[pos : pos + 4])[0]
        tag = raw_bytes[pos + 4 : pos + 8]
        payload = raw_bytes[pos + 8 : pos + 8 + length]
        if len(payload) != length:
            raise PngError("corrupt_image")
        pos += 12 + length
        if tag == b"IHDR":
            if length != 13:
                raise PngError("corrupt_image")
            ihdr = struct.unpack(">IIBBBBB", payload)
        elif tag == b"IDAT":
            idat_parts.append(payload)
        elif tag == b"IEND":
            seen_iend = True
            break
    if ihdr is None or not seen_iend or not idat_parts:
        raise PngError("corrupt_image")
    width, height, depth, color_type, compression, filter_method, interlace = ihdr
    if depth != 8 or compression != 0 or filter_method != 0 or interlace != 0:
        raise PngError("unsupported_image_format")
    if color_type not in (2, 6):
        raise PngError("unsupported_image_format")
    if width <= 0 or height <= 0:
        raise PngError("corrupt_image")
    if width * height > MAX_PIXELS:
        raise PngError("image_too_large", outcome="IMAGE_TOO_LARGE")
    bpp = 3 if color_type == 2 else 4
    stride = width * bpp
    expected = height * (stride + 1)
    try:
        raw = zlib.decompress(b"".join(idat_parts))
    except zlib.error:
        raise PngError("corrupt_image") from None
    if len(raw) < expected:
        raise PngError("corrupt_image")
    prev = bytearray(stride)
    rows: list[bytearray] = []
    idx = 0
    for _y in range(height):
        filt = raw[idx]
        idx += 1
        line = bytearray(raw[idx : idx + stride])
        idx += stride
        if filt == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 0xFF
        elif filt == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif filt == 3:
            for i in range(stride):
                left = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif filt == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + _paeth(a, b, c)) & 0xFF
        elif filt != 0:
            raise PngError("corrupt_image")
        if bpp == 4:
            rgb = bytearray(width * 3)
            rgb[0::3] = line[0::4]
            rgb[1::3] = line[1::4]
            rgb[2::3] = line[2::4]
            rows.append(rgb)
            prev = line
        else:
            rows.append(line)
            prev = line
    return ImagePixels(width=width, height=height, rows=rows)


def _chunk(tag: bytes, payload: bytes) -> bytes:
    crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
    return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)


def encode_png(image: ImagePixels) -> bytes:
    """Encode an 8-bit RGB non-interlaced PNG (filter 0, zlib level 9)."""
    raw = bytearray()
    stride = image.width * 3
    for row in image.rows:
        raw.append(0)
        raw.extend(row[:stride])
    ihdr = struct.pack(">IIBBBBB", image.width, image.height, 8, 2, 0, 0, 0)
    return (
        PNG_SIGNATURE
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + _chunk(b"IEND", b"")
    )


def downscale_nearest(
    image: ImagePixels, factor: float = DEFAULT_DOWNSCALE_FACTOR
) -> ImagePixels:
    """Downscale deterministically by nearest neighbour, floored at 8 px."""
    new_w = max(MIN_DIMENSION, int(image.width * factor))
    new_h = max(MIN_DIMENSION, int(image.height * factor))
    if new_w >= image.width and new_h >= image.height:
        return image
    src_w, src_h = image.width, image.height
    rows: list[bytearray] = []
    for y in range(new_h):
        src_y = min(src_h - 1, (y * src_h) // new_h)
        src_row = image.rows[src_y]
        out = bytearray(new_w * 3)
        for x in range(new_w):
            src_x = min(src_w - 1, (x * src_w) // new_w)
            out[x * 3 : x * 3 + 3] = src_row[src_x * 3 : src_x * 3 + 3]
        rows.append(out)
    return ImagePixels(width=new_w, height=new_h, rows=rows)
