"""Generate synthetic binary test assets for the parser.

Run:  python -m tests.generate_test_assets [output_dir]
"""

from __future__ import annotations

import math
import struct
import sys
from pathlib import Path


def _pack_header(magic: bytes, version: int, fmt: int, flags: int,
                 chunks: int, data_offset: int, data_size: int) -> bytes:
    return struct.pack(
        "<4sIIIIIQQ",
        magic, version, fmt, flags, chunks, 0, data_offset, data_size,
    )


def _pad_string(s: str, length: int) -> bytes:
    encoded = s.encode("utf-8")[:length]
    return encoded + b"\x00" * (length - len(encoded))


# ---------------------------------------------------------------------------
# skeleton
# ---------------------------------------------------------------------------

def build_skeleton(bone_count: int = 8) -> bytes:
    bones_data = bytearray()
    for i in range(bone_count):
        parent = -1 if i == 0 else (i - 1) // 2
        name = f"Bone_{i:02d}"
        bones_data += struct.pack("<hh", i, parent)
        bones_data += _pad_string(name, 32)
        bones_data += struct.pack("<3f", 0.0, float(i) * 0.5, 0.0)       # translation
        bones_data += struct.pack("<4f", 0.0, 0.0, 0.0, 1.0)             # rotation
        bones_data += struct.pack("<3f", 1.0, 1.0, 1.0)                  # scale
        bones_data += struct.pack("<HH", 0, 0)                           # flags + pad

    preamble = struct.pack("<II QQ", bone_count, 0, 0, 0)  # no inv-bind, reserved
    # preamble is 24 bytes but we wrote QQ which is 16 bytes + II which is 8 bytes = 24
    # Actually: II = 8 bytes, QQ = 16 bytes → 24 bytes. But read code expects u32 u32 skip(8) = 16 bytes.
    # Fix: match the reader — u32 bone_count, u32 has_inv_bind, skip(8)
    preamble = struct.pack("<II", bone_count, 0) + b"\x00" * 8

    data = preamble + bytes(bones_data)
    header_size = 40
    header = _pack_header(b"SKEL", 1, 0, 0, 1, header_size, len(data))
    return header + data


# ---------------------------------------------------------------------------
# animation
# ---------------------------------------------------------------------------

def build_animation(bone_count: int = 4, frame_count: int = 30) -> bytes:
    clip_data = bytearray()
    clip_data += _pad_string("Anim_Idle_01", 32)
    duration = frame_count / 30.0
    channel_count = bone_count  # one translation channel per bone
    clip_data += struct.pack("<ffIII", duration, 30.0, frame_count, channel_count, 0x01)
    clip_data += b"\x00" * 12  # reserved

    for b in range(bone_count):
        clip_data += struct.pack("<HBB I", b, 0, 1, frame_count)  # translation, linear
        for f in range(frame_count):
            t = f / 30.0
            clip_data += struct.pack("<f", t)
            clip_data += struct.pack("<3f", math.sin(t) * 0.1, float(b) * 0.5, 0.0)

    header_size = 40
    header = _pack_header(b"ANIM", 1, 1, 0, 1, header_size, len(clip_data))
    return header + bytes(clip_data)


# ---------------------------------------------------------------------------
# blend tree
# ---------------------------------------------------------------------------

def build_blend_tree() -> bytes:
    data = bytearray()
    data += _pad_string("BlendTree_Locomotion", 32)

    param_count = 1
    node_count = 3  # idle, walk, blend-1d root
    transition_count = 0
    entry_node = 2
    data += struct.pack("<IIII", param_count, node_count, transition_count, entry_node)
    data += b"\x00" * 8

    # parameter
    data += _pad_string("Speed", 32)
    data += struct.pack("<fff", 0.0, 0.0, 1.0)

    # node 0 — clip (idle)
    data += struct.pack("<I", 0)
    data += _pad_string("Node_Idle", 32)
    data += struct.pack("<BB HiiI", 0, 0, 0, 0, -1, 0)  # CLIP, REPLACE, pad, clip0, no param, 0 children

    # node 1 — clip (walk)
    data += struct.pack("<I", 1)
    data += _pad_string("Node_Walk", 32)
    data += struct.pack("<BB HiiI", 0, 0, 0, 1, -1, 0)

    # node 2 — blend 1d root
    data += struct.pack("<I", 2)
    data += _pad_string("Node_Blend_Speed", 32)
    data += struct.pack("<BB HiiI", 1, 0, 0, -1, 0, 2)  # BLEND_1D, param 0, 2 children
    data += struct.pack("<If", 0, 0.0)  # child 0, weight 0
    data += struct.pack("<If", 1, 1.0)  # child 1, weight 1

    header_size = 40
    header = _pack_header(b"BLND", 1, 2, 0, 1, header_size, len(data))
    return header + bytes(data)


def main() -> None:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("test_assets")
    out_dir.mkdir(parents=True, exist_ok=True)

    (out_dir / "sample_skeleton.skel").write_bytes(build_skeleton())
    (out_dir / "sample_animation.anim").write_bytes(build_animation())
    (out_dir / "sample_blend_tree.blnd").write_bytes(build_blend_tree())
    print(f"wrote 3 test assets to {out_dir}/")


if __name__ == "__main__":
    main()
