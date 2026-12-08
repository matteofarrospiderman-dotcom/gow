"""Data models for skeleton / rig structures."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class BoneTransform:
    """Bind-pose transform for a single bone."""

    translation: tuple[float, float, float] = (0.0, 0.0, 0.0)
    rotation: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 1.0)  # quat xyzw
    scale: tuple[float, float, float] = (1.0, 1.0, 1.0)


@dataclass
class Bone:
    index: int
    name: str
    parent_index: int  # -1 for root
    bind_pose: BoneTransform = field(default_factory=BoneTransform)
    inverse_bind_matrix: list[list[float]] | None = None


@dataclass
class Skeleton:
    """Complete parsed skeleton / rig hierarchy."""

    version: int = 0
    bone_count: int = 0
    bones: list[Bone] = field(default_factory=list)

    def root_bones(self) -> list[Bone]:
        return [b for b in self.bones if b.parent_index == -1]

    def children_of(self, bone_index: int) -> list[Bone]:
        return [b for b in self.bones if b.parent_index == bone_index]

    def print_hierarchy(self, indent: int = 0, root_index: int = -1) -> str:
        lines: list[str] = []
        roots = self.root_bones() if root_index == -1 else [self.bones[root_index]]
        for bone in roots:
            lines.append(" " * indent + f"[{bone.index:03d}] {bone.name}")
            for child in self.children_of(bone.index):
                lines.append(self.print_hierarchy(indent + 2, child.index))
        return "\n".join(lines)
