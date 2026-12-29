"""Windows 32-bit BGRA DIB (.cur) and RIFF ACON (.ani) binary encoders and inspection decoders."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import struct

import numpy as np

CUR_SIZES: tuple[int, ...] = (32, 48, 64, 96, 128)
ANI_SIZES: tuple[int, ...] = (32, 48, 64, 96)

_AF_ICON = 0x01
_AF_SEQUENCE = 0x02
_AF_ICON_SEQUENCE = _AF_ICON | _AF_SEQUENCE


def unpremultiply_rgba(rgba: np.ndarray) -> np.ndarray:
    """Convert premultiplied float [0, 1] or uint8 RGBA image to straight uint8 RGBA.

    Transparent pixels (alpha == 0) are forced to [0, 0, 0, 0] so Windows user32
    does not double-darken semi-transparent anti-aliased edges during internal
    premultiplication.
    """
    arr = np.asarray(rgba)
    if arr.ndim != 3 or arr.shape[2] != 4:
        raise ValueError(f"Expected (H, W, 4) RGBA array, got shape {arr.shape}")

    if np.issubdtype(arr.dtype, np.floating):
        src = arr.astype(np.float64, copy=False)
        alpha = np.clip(src[..., 3], 0.0, 1.0)
        a_u8 = np.clip(np.round(alpha * 255.0), 0, 255).astype(np.uint8)
        rgb = np.zeros((*arr.shape[:2], 3), dtype=np.uint8)
        nz = a_u8 > 0
        if np.any(nz):
            safe_a = np.maximum(alpha[nz, None], 1e-6)
            straight_f = np.clip(src[nz, :3] / safe_a, 0.0, 1.0)
            rgb[nz] = np.clip(np.round(straight_f * 255.0), 0, 255).astype(np.uint8)
        out = np.zeros(arr.shape, dtype=np.uint8)
        out[..., :3] = rgb
        out[..., 3] = a_u8
        return out

    src_u8 = arr.astype(np.uint8, copy=False)
    a_u8 = src_u8[..., 3]
    out = np.zeros(arr.shape, dtype=np.uint8)
    nz = a_u8 > 0
    if np.any(nz):
        alpha_f = a_u8[nz, None].astype(np.float64) / 255.0
        rgb_f = src_u8[nz, :3].astype(np.float64) / alpha_f
        out[nz, :3] = np.clip(np.round(rgb_f), 0, 255).astype(np.uint8)
        out[nz, 3] = a_u8[nz]
    return out


def _encode_cur_dib(straight_rgba: np.ndarray) -> bytes:
    """Encode a straight uint8 (H, W, 4) RGBA image as a 32-bit BGRA DIB + 1-bit AND mask."""
    arr = np.asarray(straight_rgba)
    if arr.ndim != 3 or arr.shape[2] != 4 or arr.dtype != np.uint8:
        raise ValueError(
            f"Expected straight uint8 (H, W, 4) RGBA array, got {arr.shape} {arr.dtype}"
        )

    h, w, _ = arr.shape
    clean = arr.copy()
    zero_alpha = clean[..., 3] == 0
    clean[zero_alpha] = 0

    # Bottom-up BGRA XOR mask
    bottom_up = clean[::-1, :, :]
    bgra = np.ascontiguousarray(bottom_up[:, :, [2, 1, 0, 3]])
    xor_bytes = bgra.tobytes()

    # Bottom-up 1-bit AND mask: alpha == 0 -> 1 (transparent), alpha > 0 -> 0 (opaque/blended)
    and_stride = ((w + 31) // 32) * 4
    transparent_bits = (bottom_up[:, :, 3] == 0).astype(np.uint8)
    packed = np.packbits(transparent_bits, axis=1, bitorder="big")
    if packed.shape[1] < and_stride:
        pad_cols = and_stride - packed.shape[1]
        packed = np.pad(packed, ((0, 0), (0, pad_cols)), mode="constant", constant_values=0)
    and_bytes = np.ascontiguousarray(packed).tobytes()

    bi_size_image = len(xor_bytes) + len(and_bytes)
    header = struct.pack(
        "<IIIHHIIIIII",
        40,  # biSize
        w,  # biWidth
        2 * h,  # biHeight (XOR + AND)
        1,  # biPlanes
        32,  # biBitCount
        0,  # biCompression = BI_RGB
        bi_size_image,
        0,  # biXPelsPerMeter
        0,  # biYPelsPerMeter
        0,  # biClrUsed
        0,  # biClrImportant
    )
    return header + xor_bytes + and_bytes


def encode_cur(
    images_by_size: dict[int, np.ndarray],
    hotspots_by_size: dict[int, tuple[int, int]],
) -> bytes:
    """Encode multi-DPI straight RGBA images and hotspots into a Windows .cur binary."""
    if not images_by_size:
        raise ValueError("images_by_size cannot be empty")

    sizes = sorted(images_by_size.keys())
    count = len(sizes)
    dir_header = struct.pack("<HHH", 0, 2, count)

    dibs: list[bytes] = []
    entries: list[bytes] = []
    offset = 6 + 16 * count

    for size in sizes:
        img = images_by_size[size]
        if img.shape[0] != size or img.shape[1] != size:
            raise ValueError(f"Size {size} image has mismatched shape {img.shape}")
        if size not in hotspots_by_size:
            raise ValueError(f"Missing hotspot for size {size}")
        hx, hy = hotspots_by_size[size]
        if not (0 <= hx < size and 0 <= hy < size):
            raise ValueError(f"Hotspot {(hx, hy)} out of bounds for size {size}")

        dib = _encode_cur_dib(img)
        dibs.append(dib)
        bw = size if size < 256 else 0
        bh = size if size < 256 else 0
        entry = struct.pack(
            "<BBBBHHII",
            bw,
            bh,
            0,  # bColorCount
            0,  # bReserved
            int(hx),
            int(hy),
            len(dib),
            offset,
        )
        entries.append(entry)
        offset += len(dib)

    return dir_header + b"".join(entries) + b"".join(dibs)


def write_cur(
    path: str | Path,
    images_by_size: dict[int, np.ndarray],
    hotspots_by_size: dict[int, tuple[int, int]],
) -> Path:
    """Write multi-DPI .cur file to disk."""
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(encode_cur(images_by_size, hotspots_by_size))
    return out_path


def _riff_chunk(fourcc: bytes, payload: bytes) -> bytes:
    """Pack a RIFF subchunk with even-byte zero padding."""
    if len(fourcc) != 4:
        raise ValueError(f"FourCC must be 4 bytes, got {fourcc!r}")
    pad = b"\x00" if (len(payload) % 2) == 1 else b""
    return fourcc + struct.pack("<I", len(payload)) + payload + pad


def encode_ani(
    frame_cur_bytes_list: list[bytes],
    seq: list[int],
    rates: list[int],
    default_rate: int = 2,
) -> bytes:
    """Encode unique .cur frames with seq + rate tables into a RIFF ACON .ani binary."""
    if not frame_cur_bytes_list:
        raise ValueError("frame_cur_bytes_list cannot be empty")
    if not seq or len(seq) != len(rates):
        raise ValueError(
            f"seq and rates must be non-empty and equal length, got {len(seq)} vs {len(rates)}"
        )
    if default_rate <= 0:
        raise ValueError(f"default_rate must be positive, got {default_rate}")

    n_frames = len(frame_cur_bytes_list)
    n_steps = len(seq)

    for idx in seq:
        if not (0 <= idx < n_frames):
            raise ValueError(f"seq index {idx} out of range [0, {n_frames})")
    for r in rates:
        if r <= 0:
            raise ValueError(f"rate must be positive jiffies, got {r}")

    for i, cur_bytes in enumerate(frame_cur_bytes_list):
        if len(cur_bytes) < 22 or cur_bytes[:4] != b"\x00\x00\x02\x00":
            raise ValueError(f"Frame {i} is not a valid .cur binary")

    anih_payload = struct.pack(
        "<9I",
        36,  # cbSize
        n_frames,
        n_steps,
        0,  # iWidth (0 with AF_ICON)
        0,  # iHeight (0 with AF_ICON)
        32,  # iBitCount
        1,  # nPlanes
        int(default_rate),
        _AF_ICON_SEQUENCE,
    )
    rate_payload = struct.pack(f"<{n_steps}I", *[int(r) for r in rates])
    seq_payload = struct.pack(f"<{n_steps}I", *[int(s) for s in seq])
    fram_payload = b"fram" + b"".join(
        _riff_chunk(b"icon", cur_bytes) for cur_bytes in frame_cur_bytes_list
    )

    acon_body = (
        b"ACON"
        + _riff_chunk(b"anih", anih_payload)
        + _riff_chunk(b"rate", rate_payload)
        + _riff_chunk(b"seq ", seq_payload)
        + _riff_chunk(b"LIST", fram_payload)
    )
    return b"RIFF" + struct.pack("<I", len(acon_body)) + acon_body


def write_ani(
    path: str | Path,
    frame_cur_bytes_list: list[bytes],
    seq: list[int],
    rates: list[int],
    default_rate: int = 2,
) -> Path:
    """Write RIFF ACON .ani file to disk."""
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(encode_ani(frame_cur_bytes_list, seq, rates, default_rate=default_rate))
    return out_path


@dataclass(frozen=True, slots=True)
class CurImage:
    """Decoded single DPI entry from a .cur binary."""

    width: int
    height: int
    hotspot_x: int
    hotspot_y: int
    bit_count: int
    compression: int
    rgba: np.ndarray
    and_mask: np.ndarray


@dataclass(frozen=True, slots=True)
class CurFile:
    """Decoded .cur file container."""

    resource_type: int
    images: tuple[CurImage, ...]

    @property
    def sizes(self) -> tuple[int, ...]:
        return tuple(img.width for img in self.images)


@dataclass(frozen=True, slots=True)
class AniHeader:
    """Decoded ANIHEADER ('anih') chunk."""

    cb_size: int
    n_frames: int
    n_steps: int
    width: int
    height: int
    bit_count: int
    planes: int
    disp_rate: int
    attributes: int


@dataclass(frozen=True, slots=True)
class AniFile:
    """Decoded RIFF ACON .ani container."""

    header: AniHeader
    rates: tuple[int, ...]
    seq: tuple[int, ...]
    frames: tuple[CurFile, ...]


def read_cur(source: bytes | str | Path) -> CurFile:
    """Decode and validate a .cur binary or file path."""
    data = source if isinstance(source, (bytes, bytearray)) else Path(source).read_bytes()
    if len(data) < 6:
        raise ValueError("Truncated .cur header")

    reserved, res_type, count = struct.unpack_from("<HHH", data, 0)
    if reserved != 0 or res_type != 2 or count == 0:
        raise ValueError(f"Invalid ICONDIR header: {(reserved, res_type, count)}")

    images: list[CurImage] = []
    for i in range(count):
        off = 6 + i * 16
        if off + 16 > len(data):
            raise ValueError("Truncated ICONDIRENTRY")
        bw, bh, _cc, _res, hx, hy, bytes_in_res, img_off = struct.unpack_from(
            "<BBBBHHII", data, off
        )
        w = 256 if bw == 0 else bw
        h = 256 if bh == 0 else bh
        dib = data[img_off : img_off + bytes_in_res]
        if len(dib) < 40:
            raise ValueError(f"Truncated DIB at entry {i}")

        (
            bi_size,
            bi_w,
            bi_h,
            bi_planes,
            bi_bits,
            bi_comp,
            _bi_img,
            _,
            _,
            _,
            _,
        ) = struct.unpack_from("<IIIHHIIIIII", dib, 0)
        if bi_size != 40 or bi_w != w or bi_h != 2 * h or bi_planes != 1 or bi_bits != 32:
            raise ValueError(
                f"Unexpected DIB header at entry {i}: "
                f"{(bi_size, bi_w, bi_h, bi_planes, bi_bits)}"
            )

        xor_len = w * h * 4
        and_stride = ((w + 31) // 32) * 4
        and_len = and_stride * h
        if len(dib) < 40 + xor_len + and_len:
            raise ValueError(f"Truncated pixel/mask data at entry {i}")

        xor_arr = np.frombuffer(dib, dtype=np.uint8, count=xor_len, offset=40).reshape(h, w, 4)
        rgba_top_down = xor_arr[::-1, :, [2, 1, 0, 3]].copy()

        and_raw = np.frombuffer(
            dib, dtype=np.uint8, count=and_len, offset=40 + xor_len
        ).reshape(h, and_stride)
        and_bits = np.unpackbits(and_raw, axis=1, bitorder="big")[:, :w]
        and_top_down = and_bits[::-1, :].copy()

        images.append(
            CurImage(
                width=w,
                height=h,
                hotspot_x=hx,
                hotspot_y=hy,
                bit_count=bi_bits,
                compression=bi_comp,
                rgba=rgba_top_down,
                and_mask=and_top_down,
            )
        )

    return CurFile(resource_type=res_type, images=tuple(images))


def read_ani(source: bytes | str | Path) -> AniFile:
    """Decode and validate a RIFF ACON .ani binary or file path."""
    data = source if isinstance(source, (bytes, bytearray)) else Path(source).read_bytes()
    if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"ACON":
        raise ValueError("Not a valid RIFF ACON .ani file")

    riff_size = struct.unpack_from("<I", data, 4)[0]
    end_pos = min(len(data), 8 + riff_size)
    pos = 12

    header: AniHeader | None = None
    rates: tuple[int, ...] = ()
    seq: tuple[int, ...] = ()
    frames: list[CurFile] = []

    while pos + 8 <= end_pos:
        fourcc = data[pos : pos + 4]
        chunk_size = struct.unpack_from("<I", data, pos + 4)[0]
        payload_start = pos + 8
        payload_end = payload_start + chunk_size
        if payload_end > end_pos:
            raise ValueError(f"Truncated chunk {fourcc!r}")
        payload = data[payload_start:payload_end]

        if fourcc == b"anih":
            if len(payload) != 36:
                raise ValueError(f"Expected 36-byte anih, got {len(payload)}")
            vals = struct.unpack("<9I", payload)
            header = AniHeader(*vals)
        elif fourcc == b"rate":
            count = len(payload) // 4
            rates = struct.unpack(f"<{count}I", payload[: count * 4])
        elif fourcc == b"seq ":
            count = len(payload) // 4
            seq = struct.unpack(f"<{count}I", payload[: count * 4])
        elif fourcc == b"LIST" and len(payload) >= 4 and payload[:4] == b"fram":
            sub = 4
            while sub + 8 <= len(payload):
                sub_cc = payload[sub : sub + 4]
                sub_sz = struct.unpack_from("<I", payload, sub + 4)[0]
                sub_start = sub + 8
                sub_end = sub_start + sub_sz
                if sub_cc == b"icon":
                    frames.append(read_cur(payload[sub_start:sub_end]))
                sub = sub_end + (sub_sz % 2)

        pos = payload_end + (chunk_size % 2)

    if header is None:
        raise ValueError("Missing 'anih' chunk")

    return AniFile(
        header=header,
        rates=rates,
        seq=seq,
        frames=tuple(frames),
    )
