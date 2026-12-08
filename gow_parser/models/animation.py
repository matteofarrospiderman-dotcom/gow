"""Data models for animation clip structures."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum


class InterpolationType(IntEnum):
    STEP = 0
    LINEAR = 1
    CUBIC = 2  # hermite / bezier


class ChannelTarget(IntEnum):
    TRANSLATION = 0
    ROTATION = 1
    SCALE = 2


@dataclass
class Keyframe:
    time: float
    value: tuple[float, ...]
    interpolation: InterpolationType = InterpolationType.LINEAR
    in_tangent: tuple[float, ...] | None = None
    out_tangent: tuple[float, ...] | None = None


@dataclass
class AnimationChannel:
    """One animated property for one bone."""

    bone_index: int
    target: ChannelTarget
    keyframes: list[Keyframe] = field(default_factory=list)


@dataclass
class AnimationClip:
    """A single animation clip (e.g. one take, one action)."""

    version: int = 0
    name: str = ""
    duration: float = 0.0
    frame_rate: float = 30.0
    frame_count: int = 0
    channel_count: int = 0
    channels: list[AnimationChannel] = field(default_factory=list)
    flags: int = 0  # looping, additive, etc. — bitmask

    @property
    def is_looping(self) -> bool:
        return bool(self.flags & 0x01)

    @property
    def is_additive(self) -> bool:
        return bool(self.flags & 0x02)
