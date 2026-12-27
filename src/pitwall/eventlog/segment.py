"""A segment file's header and name. The layout is described in docs/design/event-log.md"""

import os
import re
from collections.abc import Iterator
from contextlib import suppress
from pathlib import Path
from typing import Final, Self

from pitwall.errors import CorruptRecordError, IncompleteRecordError, SegmentFormatError
from pitwall.eventlog.codec import Frame, decode_frame

MAGIC: Final = b"PWLG"
VERSION: Final = 1
HEADER: Final = MAGIC + bytes([VERSION, 0, 0, 0])
HEADER_SIZE: Final = len(HEADER)  # also the position of a segment's first record
MAX_OFFSET: Final = (1 << 64) - 1  # 20 digits are enough for any offset that fits in 64 bits

CHUNK_SIZE: Final = 1 << 16  # bytes read from the file at a time

_NAME = re.compile(r"[0-9]{20}\.seg")  # ASCII digits only: str.isdigit() accepts others


def check_header(data: bytes) -> None:
    """Return if data starts with this version's header, and raise if it doesn't.

    A header that is all zeros, or only the start of ours, is a write that never finished:
    IncompleteRecordError, and recovery can write it again. Any other difference, including a
    short file that doesn't start like ours, means the file isn't ours, or isn't a version we
    read: SegmentFormatError.
    """
    head = data[:HEADER_SIZE]
    if not any(head) or (len(head) < HEADER_SIZE and HEADER.startswith(head)):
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
    If a write fails, the file may end in half a record, so the writer refuses every later
    append. Discard it: recovery cuts the half record. If the header can't be written, the
    file is removed and the error is raised.
    """

    def __init__(self, directory: Path, base_offset: int) -> None:
        path = directory / segment_name(base_offset)
        # "x" refuses to touch a segment that exists, so a writer can't overwrite records
        self._file = path.open("xb")
        self._failed = False
        try:
            self._file.write(HEADER)
            self._file.flush()
        except BaseException:
            with suppress(OSError):
                self._file.close()
            path.unlink(missing_ok=True)
            raise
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

    @property
    def failed(self) -> bool:
        """True after an append failed: the file may end in half a record"""
        return self._failed

    def append(self, record: bytes) -> int:
        """Add an encoded record and return its position in the segment"""
        if self._file.closed:
            raise ValueError("the segment writer is closed")
        if self._failed:
            raise ValueError("the segment writer failed earlier: discard it")
        position = self._size
        try:
            self._file.write(record)
            self._file.flush()
        except BaseException:
            self._failed = True
            raise
        self._size += len(record)
        return position

    def close(self) -> None:
        self._file.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()


class SegmentReader:
    """Reads the records of one segment file, one at a time.

    Memory use is one chunk plus one record, however large the segment is. Records come out as
    frames, not messages, so a record with a topic this version doesn't know is still returned.
    Each call to read() opens the file again, so several can run at once, even while a writer
    is still adding records.
    """

    def __init__(self, path: Path, chunk_size: int = CHUNK_SIZE) -> None:
        if chunk_size < 1:
            raise ValueError(f"chunk size must be at least 1, got {chunk_size}")
        offset = base_offset(path.name)
        if offset is None:
            raise ValueError(f"not a segment file name: {path.name}")
        self._path = path
        self._base_offset = offset
        self._chunk_size = chunk_size

    @property
    def path(self) -> Path:
        return self._path

    @property
    def base_offset(self) -> int:
        """The offset of the segment's first record, from its file name"""
        return self._base_offset

    def read(self, start: int = HEADER_SIZE) -> Iterator[tuple[int, Frame]]:
        """Yield (position, frame) for each record from start, which must be where one begins.

        Nothing happens until the first item is asked for, and the errors come then too.
        Reaching the end exactly after a whole record is a normal end. If the end comes in the
        middle of a record the error is IncompleteRecordError: a torn tail, or in a live
        segment a record the writer hasn't finished. A bad length or checksum is
        CorruptRecordError. Both name the position. A bad header is SegmentFormatError, or
        IncompleteRecordError when it was never fully written.
        """
        if start < HEADER_SIZE:
            raise ValueError(f"position {start} is inside the header, which is {HEADER_SIZE} bytes")
        with self._path.open("rb") as file:
            check_header(file.read(HEADER_SIZE))
            size = os.fstat(file.fileno()).st_size
            if start > size:
                raise ValueError(f"position {start} is past the end of {self._path.name} ({size})")
            file.seek(start)
            buffer, cursor, position = b"", 0, start
            while True:
                try:
                    frame, end = decode_frame(buffer, cursor)
                except IncompleteRecordError as error:
                    more = file.read(self._chunk_size)
                    if more:
                        buffer, cursor = buffer[cursor:] + more, 0
                        continue
                    if cursor == len(buffer):
                        return
                    detail = f"record at position {position} of {self._path.name} isn't all there"
                    raise IncompleteRecordError(detail) from error
                except CorruptRecordError as error:
                    detail = f"damaged record at position {position} of {self._path.name}"
                    raise CorruptRecordError(detail) from error
                yield position, frame
                position += end - cursor
                cursor = end
