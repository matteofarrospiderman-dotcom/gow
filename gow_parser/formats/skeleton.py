"""Parser for skeleton / rig binary assets.

Expected chunk layout (after the common header):

Bone table (per bone, 92 bytes each):
    index          : u16
    parent_index   : i16   (-1 for root)
    name           : 32 bytes, null-padded ascii
    translation    : 3 x f32  (12 bytes)
    rotation       : 4 x f32  (16 bytes, quaternion xyzw)
    scale          : 3 x f32  (12 bytes)
    flags          : u16
    _padding       : 2 bytes

Optional inverse-bind-matrix table (per bone, 64 bytes each):
    matrix         : 16 x f32  (4x4 column-major)
"""

from __future__ import annotations

from gow_parser.formats.header import AssetHeader
from gow_parser.models.skeleton import Bone, BoneTransform, Skeleton
from gow_parser.utils.binary_reader import BinaryReader

BONE_RECORD_SIZE = 92


def _generic_bone_name(index: int) -> str:
    return f"Bone_{index:02d}"


def read_skeleton(reader: BinaryReader, header: AssetHeader) -> Skeleton:
    reader.seek(header.data_offset)

    bone_count = reader.u32()
    has_inverse_bind = bool(reader.u32())
    reader.skip(8)  # reserved

    bones: list[Bone] = []
    for _ in range(bone_count):
        idx = reader.u16()
        parent = reader.i16()
        raw_name = reader.fixed_string(32)
        name = raw_name if raw_name else _generic_bone_name(idx)

        tx, ty, tz = reader.vec3()
        rx, ry, rz, rw = reader.quat()
        sx, sy, sz = reader.vec3()

        _flags = reader.u16()
        reader.skip(2)

        bones.append(
            Bone(
                index=idx,
                name=name,
                parent_index=parent,
                bind_pose=BoneTransform(
                    translation=(tx, ty, tz),
                    rotation=(rx, ry, rz, rw),
                    scale=(sx, sy, sz),
                ),
            )
        )

    if has_inverse_bind:
        for bone in bones:
            bone.inverse_bind_matrix = reader.mat4x4()

    return Skeleton(version=header.version, bone_count=bone_count, bones=bones)
