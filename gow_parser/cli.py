"""CLI entry point for the animation asset parser."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from gow_parser.formats.header import (
    FORMAT_ANIMATION,
    FORMAT_BLEND_TREE,
    FORMAT_SKELETON,
    read_header,
)
from gow_parser.formats.animation import read_animation
from gow_parser.formats.blend_tree import read_blend_tree
from gow_parser.formats.skeleton import read_skeleton
from gow_parser.utils.binary_reader import BinaryReader
from gow_parser.utils.export import to_json, write_json

PARSERS = {
    FORMAT_SKELETON: ("skeleton", read_skeleton),
    FORMAT_ANIMATION: ("animation", read_animation),
    FORMAT_BLEND_TREE: ("blend_tree", read_blend_tree),
}


def _parse_file(path: Path, big_endian: bool) -> tuple[str, object]:
    with open(path, "rb") as f:
        reader = BinaryReader(f)
        if big_endian:
            reader.set_big_endian()

        header = read_header(reader)
        fmt_name, parse_fn = PARSERS.get(header.format_type, (None, None))
        if parse_fn is None:
            raise ValueError(f"unknown format_type {header.format_type} in {path}")

        result = parse_fn(reader, header)
        return fmt_name, result


def cmd_info(args: argparse.Namespace) -> None:
    """Print header summary without full parse."""
    for path in args.files:
        p = Path(path)
        with open(p, "rb") as f:
            reader = BinaryReader(f)
            if args.big_endian:
                reader.set_big_endian()
            header = read_header(reader)

        fmt_name = PARSERS.get(header.format_type, ("unknown",))[0]
        print(f"File:        {p.name}")
        print(f"Magic:       {header.magic.decode('ascii', errors='replace')}")
        print(f"Version:     {header.version}")
        print(f"Format:      {fmt_name} ({header.format_type})")
        print(f"Flags:       0x{header.flags:08X}")
        print(f"Chunks:      {header.chunk_count}")
        print(f"Data offset: {header.data_offset}")
        print(f"Data size:   {header.data_size}")
        print()


def cmd_parse(args: argparse.Namespace) -> None:
    """Full parse and optional JSON export."""
    for path in args.files:
        p = Path(path)
        fmt_name, result = _parse_file(p, args.big_endian)

        if args.output:
            out = Path(args.output)
            if out.is_dir():
                out = out / f"{p.stem}.{fmt_name}.json"
            write_json(result, out)
            print(f"wrote {out}")
        else:
            print(to_json(result))


def cmd_skeleton(args: argparse.Namespace) -> None:
    """Parse skeleton and print bone hierarchy."""
    for path in args.files:
        p = Path(path)
        _, skel = _parse_file(p, args.big_endian)
        print(f"--- {p.name} ({skel.bone_count} bones) ---")  # type: ignore[union-attr]
        print(skel.print_hierarchy())  # type: ignore[union-attr]
        print()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gow-parser",
        description="Parse animation asset binary structures.",
    )
    parser.add_argument(
        "--big-endian", "-b",
        action="store_true",
        help="read multi-byte values as big-endian",
    )

    sub = parser.add_subparsers(dest="command")

    # info
    p_info = sub.add_parser("info", help="show file header summary")
    p_info.add_argument("files", nargs="+", help="asset file paths")
    p_info.set_defaults(func=cmd_info)

    # parse
    p_parse = sub.add_parser("parse", help="full parse, output JSON")
    p_parse.add_argument("files", nargs="+", help="asset file paths")
    p_parse.add_argument("-o", "--output", help="output path (file or dir)")
    p_parse.set_defaults(func=cmd_parse)

    # skeleton
    p_skel = sub.add_parser("skeleton", help="parse & print bone hierarchy")
    p_skel.add_argument("files", nargs="+", help="skeleton asset file paths")
    p_skel.set_defaults(func=cmd_skeleton)

    return parser


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        sys.exit(1)

    try:
        args.func(args)
    except (ValueError, EOFError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)
