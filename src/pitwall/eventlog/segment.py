"""A segment file's header and name. The layout is described in docs/design/event-log.md"""

import re
from pathlib import Path
from typing import Final, Self

from pitwall.errors import IncompleteRecordError, SegmentFormatError

MAGIC: Final = b"PWLG"
VERSION: Final = 1
HEADER: Final = MAGIC + bytes([VERSION, 0, 0, 0])
HEADER_SIZE: Final = len(HEADER)  # also the position of a segment's first record
MAX_OFFSET: Final = (1 << 64) - 1  # 20 digits are enough for any offset that fits in 64 bits

_NAME = re.compile(r"[0-9]{20}\.seg")  # ASCII digits only: str.isdigit() accepts others


def check_header(data: bytes) -> None:
    """Return if data starts with this version's header, and raise if it doesn't.

    A header that is short, or all zeros, is a write that never finished: IncompleteRecordError,
    and recovery can write it again. Any other difference means the file isn't ours, or isn't
    a version we read: SegmentFormatError.
    """
    head = data[:HEADER_SIZE]
    if len(head) < HEADER_SIZE or not any(head):
        raise IncompleteRecordError(f"segment header is not all there: {head!r}")
    if head[:4] != MAGIC:
        raise SegmentFormatError(f"not a pitwall segment: starts with {head[:4]!r}")
    if head[4] != VERSION:
        raise SegmentFormatError(f"segment format version {head[4]}, expected {VERSION}")
    if any(head[5:]):
        raise SegmentFormatError(f"reserved header bytes are not zero: {head[5:]!r}")


def segment_name(base_offset: int) -> str:
    """The file name of the segment whose first record has offset base_offset"""
    if not 0 <= base_offset <= MAX_OFFSET:
        raise ValueError(f"base offset must be from 0 to {MAX_OFFSET}, got {base_offset}")
    return f"{base_offset:020d}.seg"


def base_offset(name: str) -> int | None:
    """The base offset in a segment's file name, or None if name isn't a segment's"""
    if _NAME.fullmatch(name) is None:
        return None
    value = int(name[:20])
    return value if value <= MAX_OFFSET else None


class SegmentWriter:
    """Creates one segment file and appends encoded records to it.

    Each append is flushed to the operating system, so another process can read it at once.
    It isn't flushed to disk: when to do that is a durability policy, which comes later.
    If a write fails, the file may end in half a record. Discard the writer: recovery cuts it.
    """

    def __init__(self, directory: Path, base_offset: int) -> None:
        # "x" refuses to touch a segment that exists, so a writer can't overwrite records
        self._file = (directory / segment_name(base_offset)).open("xb")
        self._file.write(HEADER)
        self._file.flush()
        self._size = HEADER_SIZE

    @property
    def path(self) -> Path:
        return Path(self._file.name)

    @property
    def size(self) -> int:
        """Bytes in the segment so far, which is also where the next record will start"""
        return self._size

    @property
    def closed(self) -> bool:
        return self._file.closed

    def append(self, record: bytes) -> int:
        """Add an encoded record and return its position in the segment"""
        if self._file.closed:
            raise ValueError("the segment writer is closed")
        position = self._size
        self._file.write(record)
        self._file.flush()
        self._size += len(record)
        return position

    def close(self) -> None:
        self._file.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()
