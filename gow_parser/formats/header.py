"""Common asset file header shared across format types.

Expected binary layout (40 bytes):
    magic       : 4 bytes  (ascii identifier)
    version     : u32
    format_type : u32      (0=skeleton, 1=animation, 2=blend_tree)
    flags       : u32
    chunk_count : u32
    _reserved   : u32
    data_offset : u64      (offset to first data chunk from file start)
    data_size   : u64      (total size of all data chunks)
"""

from __future__ import annotations

from dataclasses import dataclass

from gow_parser.utils.binary_reader import BinaryReader

MAGIC_SKELETON = b"SKEL"
MAGIC_ANIMATION = b"ANIM"
MAGIC_BLEND_TREE = b"BLND"

FORMAT_SKELETON = 0
FORMAT_ANIMATION = 1
FORMAT_BLEND_TREE = 2

MAGIC_BY_FORMAT = {
    FORMAT_SKELETON: MAGIC_SKELETON,
    FORMAT_ANIMATION: MAGIC_ANIMATION,
    FORMAT_BLEND_TREE: MAGIC_BLEND_TREE,
}


@dataclass
class AssetHeader:
    magic: bytes
    version: int
    format_type: int
    flags: int
    chunk_count: int
    data_offset: int
    data_size: int


def read_header(reader: BinaryReader) -> AssetHeader:
    magic = reader.read(4)
    if magic not in MAGIC_BY_FORMAT.values():
        raise ValueError(
            f"unrecognised magic bytes {magic!r} at offset 0 "
            f"(expected one of {list(MAGIC_BY_FORMAT.values())})"
        )
    version = reader.u32()
    format_type = reader.u32()
    flags = reader.u32()
    chunk_count = reader.u32()
    reader.skip(4)  # reserved
    return AssetHeader(
        magic=magic,
        version=version,
        format_type=format_type,
        flags=flags,
        chunk_count=chunk_count,
        data_offset=reader.u64(),
        data_size=reader.u64(),
    )
