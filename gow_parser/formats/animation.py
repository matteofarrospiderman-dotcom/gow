"""Parser for animation clip binary assets.

Expected chunk layout (after the common header):

Clip header (32 bytes):
    name           : 32 bytes null-padded — OR u32 string-table offset
    ... followed by:
    duration       : f32
    frame_rate     : f32
    frame_count    : u32
    channel_count  : u32
    flags          : u32
    _reserved      : 12 bytes

Channel table (per channel):
    bone_index     : u16
    target         : u8   (0=translation, 1=rotation, 2=scale)
    interpolation  : u8
    keyframe_count : u32

Keyframe table (per keyframe in each channel):
    time           : f32
    value          : N x f32  (3 for translation/scale, 4 for rotation)
    [if cubic]:
        in_tangent : N x f32
        out_tangent: N x f32
"""

from __future__ import annotations

from gow_parser.formats.header import AssetHeader
from gow_parser.models.animation import (
    AnimationChannel,
    AnimationClip,
    ChannelTarget,
    InterpolationType,
    Keyframe,
)
from gow_parser.utils.binary_reader import BinaryReader


def _value_count(target: ChannelTarget) -> int:
    return 4 if target == ChannelTarget.ROTATION else 3


def read_animation(reader: BinaryReader, header: AssetHeader) -> AnimationClip:
    reader.seek(header.data_offset)

    name = reader.fixed_string(32)
    duration = reader.f32()
    frame_rate = reader.f32()
    frame_count = reader.u32()
    channel_count = reader.u32()
    flags = reader.u32()
    reader.skip(12)

    channels: list[AnimationChannel] = []
    for _ in range(channel_count):
        bone_index = reader.u16()
        target = ChannelTarget(reader.u8())
        interp = InterpolationType(reader.u8())
        keyframe_count = reader.u32()

        keyframes: list[Keyframe] = []
        n_values = _value_count(target)

        for _ in range(keyframe_count):
            time = reader.f32()
            value = tuple(reader.array("f32", n_values))

            in_tan = out_tan = None
            if interp == InterpolationType.CUBIC:
                in_tan = tuple(reader.array("f32", n_values))
                out_tan = tuple(reader.array("f32", n_values))

            keyframes.append(
                Keyframe(
                    time=time,
                    value=value,
                    interpolation=interp,
                    in_tangent=in_tan,
                    out_tangent=out_tan,
                )
            )

        channels.append(
            AnimationChannel(
                bone_index=bone_index,
                target=target,
                keyframes=keyframes,
            )
        )

    return AnimationClip(
        version=header.version,
        name=name or "Clip_Unknown",
        duration=duration,
        frame_rate=frame_rate,
        frame_count=frame_count,
        channel_count=channel_count,
        channels=channels,
        flags=flags,
    )
