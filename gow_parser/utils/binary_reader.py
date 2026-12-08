"""Low-level binary stream reader with endian-aware primitives."""

from __future__ import annotations

import struct
from io import BufferedIOBase, BytesIO
from typing import BinaryIO


class BinaryReader:
    """Sequential binary reader over a file or bytes buffer.

    All multi-byte reads default to little-endian, matching the target
    platform's native byte order.  Call *set_big_endian()* to switch.
    """

    def __init__(self, source: BinaryIO | bytes) -> None:
        self._stream: BinaryIO
        if isinstance(source, bytes):
            self._stream = BytesIO(source)
        else:
            self._stream = source
        self._endian = "<"

    # -- endian control -------------------------------------------------------

    def set_big_endian(self) -> None:
        self._endian = ">"

    def set_little_endian(self) -> None:
        self._endian = "<"

    # -- position -------------------------------------------------------------

    def tell(self) -> int:
        return self._stream.tell()

    def seek(self, offset: int, whence: int = 0) -> int:
        return self._stream.seek(offset, whence)

    def skip(self, n: int) -> None:
        self._stream.seek(n, 1)

    def align(self, boundary: int) -> None:
        pos = self._stream.tell()
        remainder = pos % boundary
        if remainder:
            self._stream.seek(boundary - remainder, 1)

    # -- raw ------------------------------------------------------------------

    def read(self, n: int) -> bytes:
        data = self._stream.read(n)
        if len(data) != n:
            raise EOFError(
                f"expected {n} bytes at offset {self.tell() - len(data)}, "
                f"got {len(data)}"
            )
        return data

    def read_remaining(self) -> bytes:
        return self._stream.read()

    # -- integers -------------------------------------------------------------

    def u8(self) -> int:
        return struct.unpack("B", self.read(1))[0]

    def i8(self) -> int:
        return struct.unpack("b", self.read(1))[0]

    def u16(self) -> int:
        return struct.unpack(f"{self._endian}H", self.read(2))[0]

    def i16(self) -> int:
        return struct.unpack(f"{self._endian}h", self.read(2))[0]

    def u32(self) -> int:
        return struct.unpack(f"{self._endian}I", self.read(4))[0]

    def i32(self) -> int:
        return struct.unpack(f"{self._endian}i", self.read(4))[0]

    def u64(self) -> int:
        return struct.unpack(f"{self._endian}Q", self.read(8))[0]

    def i64(self) -> int:
        return struct.unpack(f"{self._endian}q", self.read(8))[0]

    # -- floats ---------------------------------------------------------------

    def f16(self) -> float:
        return struct.unpack(f"{self._endian}e", self.read(2))[0]

    def f32(self) -> float:
        return struct.unpack(f"{self._endian}f", self.read(4))[0]

    def f64(self) -> float:
        return struct.unpack(f"{self._endian}d", self.read(8))[0]

    # -- vectors / matrices ---------------------------------------------------

    def vec3(self) -> tuple[float, float, float]:
        return struct.unpack(f"{self._endian}3f", self.read(12))

    def vec4(self) -> tuple[float, float, float, float]:
        return struct.unpack(f"{self._endian}4f", self.read(16))

    def quat(self) -> tuple[float, float, float, float]:
        """Quaternion as (x, y, z, w)."""
        return self.vec4()

    def mat4x4(self) -> list[list[float]]:
        flat = struct.unpack(f"{self._endian}16f", self.read(64))
        return [list(flat[i * 4 : i * 4 + 4]) for i in range(4)]

    # -- strings --------------------------------------------------------------

    def fixed_string(self, length: int, encoding: str = "utf-8") -> str:
        raw = self.read(length)
        return raw.split(b"\x00", 1)[0].decode(encoding)

    def null_terminated_string(self, encoding: str = "utf-8") -> str:
        chars: list[bytes] = []
        while True:
            b = self.read(1)
            if b == b"\x00":
                break
            chars.append(b)
        return b"".join(chars).decode(encoding)

    # -- bulk -----------------------------------------------------------------

    def array(self, reader_method: str, count: int) -> list:
        fn = getattr(self, reader_method)
        return [fn() for _ in range(count)]
