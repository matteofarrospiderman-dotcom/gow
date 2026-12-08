"""Parser for blend tree / state machine binary assets.

Expected chunk layout (after the common header):

Tree header (variable):
    name             : 32 bytes null-padded
    parameter_count  : u32
    node_count       : u32
    transition_count : u32
    entry_node       : u32
    _reserved        : 8 bytes

Parameter table (per parameter):
    name             : 32 bytes null-padded
    default_value    : f32
    min_value        : f32
    max_value        : f32

Node table (per node):
    index            : u32
    name             : 32 bytes null-padded
    node_type        : u8
    blend_mode       : u8
    _padding         : 2 bytes
    clip_index       : i32
    parameter_index  : i32
    child_count      : u32
    [child_count x]:
        child_index  : u32
        child_weight : f32

Transition table (per transition):
    source_node      : u32
    dest_node        : u32
    duration         : f32
    condition_count  : u32
    [condition_count x]:
        param_index  : u32
        threshold    : f32
        comparison   : u32
"""

from __future__ import annotations

from gow_parser.formats.header import AssetHeader
from gow_parser.models.blend_tree import (
    BlendMode,
    BlendNode,
    BlendParameter,
    BlendTree,
    NodeType,
    Transition,
    TransitionCondition,
)
from gow_parser.utils.binary_reader import BinaryReader


def read_blend_tree(reader: BinaryReader, header: AssetHeader) -> BlendTree:
    reader.seek(header.data_offset)

    name = reader.fixed_string(32)
    param_count = reader.u32()
    node_count = reader.u32()
    transition_count = reader.u32()
    entry_node = reader.u32()
    reader.skip(8)

    parameters: list[BlendParameter] = []
    for _ in range(param_count):
        p_name = reader.fixed_string(32)
        parameters.append(
            BlendParameter(
                name=p_name,
                default_value=reader.f32(),
                min_value=reader.f32(),
                max_value=reader.f32(),
            )
        )

    nodes: list[BlendNode] = []
    for _ in range(node_count):
        idx = reader.u32()
        n_name = reader.fixed_string(32)
        n_type = NodeType(reader.u8())
        b_mode = BlendMode(reader.u8())
        reader.skip(2)
        clip_idx = reader.i32()
        param_idx = reader.i32()
        child_count = reader.u32()

        child_indices: list[int] = []
        child_weights: list[float] = []
        for _ in range(child_count):
            child_indices.append(reader.u32())
            child_weights.append(reader.f32())

        nodes.append(
            BlendNode(
                index=idx,
                name=n_name,
                node_type=n_type,
                clip_index=clip_idx,
                blend_mode=b_mode,
                child_indices=child_indices,
                child_weights=child_weights,
                parameter_index=param_idx,
            )
        )

    transitions: list[Transition] = []
    for _ in range(transition_count):
        src = reader.u32()
        dst = reader.u32()
        dur = reader.f32()
        cond_count = reader.u32()

        conditions: list[TransitionCondition] = []
        for _ in range(cond_count):
            conditions.append(
                TransitionCondition(
                    parameter_index=reader.u32(),
                    threshold=reader.f32(),
                    comparison=reader.u32(),
                )
            )

        transitions.append(
            Transition(
                source_node=src,
                dest_node=dst,
                duration=dur,
                conditions=conditions,
            )
        )

    return BlendTree(
        version=header.version,
        name=name or "BlendTree_Unknown",
        parameters=parameters,
        nodes=nodes,
        transitions=transitions,
        entry_node=entry_node,
    )
