"""Data models for animation blend tree / state machine structures."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum


class BlendMode(IntEnum):
    REPLACE = 0
    ADDITIVE = 1
    OVERRIDE = 2


class NodeType(IntEnum):
    CLIP = 0           # leaf — plays a single clip
    BLEND_1D = 1       # 1-D blend by a parameter
    BLEND_2D = 2       # 2-D blend (e.g. directional)
    STATE_MACHINE = 3  # nested state machine


@dataclass
class BlendParameter:
    name: str
    default_value: float = 0.0
    min_value: float = 0.0
    max_value: float = 1.0


@dataclass
class TransitionCondition:
    parameter_index: int
    threshold: float
    comparison: int  # 0=less, 1=greater, 2=equal


@dataclass
class Transition:
    source_node: int
    dest_node: int
    duration: float = 0.25
    conditions: list[TransitionCondition] = field(default_factory=list)


@dataclass
class BlendNode:
    index: int
    name: str
    node_type: NodeType
    clip_index: int = -1  # for CLIP nodes
    blend_mode: BlendMode = BlendMode.REPLACE
    child_indices: list[int] = field(default_factory=list)
    child_weights: list[float] = field(default_factory=list)
    parameter_index: int = -1  # which BlendParameter drives this node


@dataclass
class BlendTree:
    """Top-level blend tree / state machine."""

    version: int = 0
    name: str = ""
    parameters: list[BlendParameter] = field(default_factory=list)
    nodes: list[BlendNode] = field(default_factory=list)
    transitions: list[Transition] = field(default_factory=list)
    entry_node: int = 0
