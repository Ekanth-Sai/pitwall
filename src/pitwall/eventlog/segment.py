"""A segment file's header and name. The layout is described in docs/design/event-log.md"""

import re
from typing import Final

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
