"""Many segment files as one log: rolling to a new file, and reading across the files"""

from collections.abc import Iterator
from pathlib import Path
from typing import Final, Self

from pitwall.errors import CorruptRecordError, IncompleteRecordError, InvalidQueryError
from pitwall.eventlog.codec import Frame
from pitwall.eventlog.segment import HEADER_SIZE, SegmentReader, SegmentWriter, base_offset

SEGMENT_BYTES: Final = 64 << 20  # 64 MiB
MAX_SEGMENT_BYTES: Final = 1 << 32  # a record's position in its segment is a u32


def list_segments(directory: Path) -> list[Path]:
    """The segment files in directory, oldest first. Other files are ignored"""
    segments = [
        path
        for path in directory.iterdir()
        if base_offset(path.name) is not None and path.is_file()
    ]
    return sorted(segments, key=lambda path: path.name)  # names are fixed-width, so this is numeric


class RollingWriter:
    """Appends encoded records to a log, starting a new segment file when one gets full.

    A segment is full when the next record would take it past segment_bytes. A segment always
    holds at least one record, so a record bigger than segment_bytes gets a segment to itself.
    Offsets count records: the first record has offset first_offset, and a segment is named
    after the offset of its first record. The directory must already exist.

    Rolling doesn't flush to disk yet (P2.6), so until then a power cut can leave an earlier
    segment torn, and read_log reports that as corruption. If an append fails, the writer
    refuses every later one: discard it.
    """

    def __init__(
        self, directory: Path, first_offset: int = 0, segment_bytes: int = SEGMENT_BYTES
    ) -> None:
        if not HEADER_SIZE < segment_bytes <= MAX_SEGMENT_BYTES:
            raise ValueError(
                f"segment_bytes must be above {HEADER_SIZE} and at most {MAX_SEGMENT_BYTES}, "
                f"got {segment_bytes}"
            )
        self._directory = directory
        self._segment_bytes = segment_bytes
        self._base = first_offset
        self._next_offset = first_offset
        self._segment = SegmentWriter(directory, first_offset)

    @property
    def path(self) -> Path:
        """The segment file that is being written"""
        return self._segment.path

    @property
    def next_offset(self) -> int:
        """The offset the next record will get"""
        return self._next_offset

    @property
    def closed(self) -> bool:
        return self._segment.closed

    def append(self, record: bytes) -> int:
        """Add an encoded record, rolling first if it won't fit, and return its offset.

        Each call is one offset, so record must be exactly one record from codec.encode.
        The writer doesn't check: EventLog, its only caller, always encodes.
        """
        # both checks come before a roll, which would make a file and leave the half record
        if self._segment.closed:
            raise ValueError("the log writer is closed")
        if self._segment.failed:
            raise ValueError("the log writer failed earlier: discard it")
        holds_a_record = self._next_offset > self._base
        if holds_a_record and self._segment.size + len(record) > self._segment_bytes:
            self._roll()
        self._segment.append(record)
        offset = self._next_offset
        self._next_offset += 1
        return offset

    def _roll(self) -> None:
        # indexes and fsync join this step later: the design's order is in event-log.md
        following = SegmentWriter(self._directory, self._next_offset)  # may fail: keep this one
        self._segment.close()
        self._base = self._next_offset
        self._segment = following

    def close(self) -> None:
        self._segment.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()


def read_log(directory: Path, start: int = 0) -> Iterator[tuple[int, Frame]]:
    """Yield (offset, frame) for every record from offset start to the end of the log.

    Nothing happens until the first item is asked for, and the errors come then too. An offset
    before the oldest record is an InvalidQueryError, and one past the end yields nothing.

    Only the last segment can be torn, so there an unfinished record raises
    IncompleteRecordError: a torn tail, or a record the writer hasn't finished. In an earlier
    segment it is damage, and so is a segment that doesn't start at the offset after the
    previous one's last record: CorruptRecordError either way. Segments before the one that
    holds start aren't read, so they aren't checked.
    """
    readers = [SegmentReader(path) for path in list_segments(directory)]
    if not readers:
        return
    if start < readers[0].base_offset:
        raise InvalidQueryError(
            f"offset {start} is before the first record, which is {readers[0].base_offset}"
        )
    # no index yet: begin in the segment that holds start and skip records until it
    first = max(i for i, reader in enumerate(readers) if reader.base_offset <= start)
    offset = readers[first].base_offset
    for i in range(first, len(readers)):
        reader = readers[i]
        if reader.base_offset != offset:
            raise CorruptRecordError(
                f"{reader.path.name} should start at offset {offset}, not {reader.base_offset}"
            )
        try:
            for _, frame in reader.read():
                if offset >= start:
                    yield offset, frame
                offset += 1
        except IncompleteRecordError as error:
            if i == len(readers) - 1:
                raise
            detail = f"{reader.path.name} ends in the middle of a record but isn't the last segment"
            raise CorruptRecordError(detail) from error
