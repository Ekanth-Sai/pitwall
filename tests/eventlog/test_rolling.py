import errno
from datetime import UTC, datetime
from pathlib import Path
from typing import IO

import pytest

from pitwall.errors import CorruptRecordError, IncompleteRecordError, InvalidQueryError
from pitwall.eventlog.codec import encode
from pitwall.eventlog.message import RawMessage, Topic
from pitwall.eventlog.rolling import (
    MAX_SEGMENT_BYTES,
    RollingWriter,
    list_segments,
    read_log,
)
from pitwall.eventlog.segment import HEADER_SIZE, SegmentWriter, segment_name

NOW = datetime(2024, 9, 1, 13, 0, tzinfo=UTC)


def record(payload: bytes) -> bytes:
    return encode(RawMessage(Topic.LOCATION, payload, NOW, NOW))


class Flaky:
    """Passes everything to a real file, except that a write or close can be made to fail.

    A failing write puts half of the bytes in the file first, like a disk that fills up.
    """

    def __init__(self, real: IO[bytes]) -> None:
        self.real = real
        self.error: BaseException | None = None
        self.close_error: OSError | None = None

    def write(self, data: bytes) -> int:
        if self.error is not None:
            self.real.write(data[: len(data) // 2])
            self.real.flush()
            raise self.error
        return self.real.write(data)

    def close(self) -> None:
        self.real.close()
        if self.close_error is not None:
            raise self.close_error

    def __getattr__(self, name: str) -> object:
        return getattr(self.real, name)


def payload(n: int) -> bytes:
    return f"{n:010d}".encode()  # always 10 bytes, so every record is the same size


SIZE = len(record(payload(0)))


def limit_for(records: int) -> int:
    """segment_bytes that holds exactly this many of our records"""
    return HEADER_SIZE + records * SIZE


def write_log(directory: Path, count: int, per_segment: int = 2, first: int = 0) -> list[int]:
    with RollingWriter(directory, first, limit_for(per_segment)) as writer:
        return [writer.append(record(payload(n))) for n in range(count)]


def bases(directory: Path) -> list[int]:
    return [int(path.stem) for path in sorted(directory.glob("*.seg"))]


def read(directory: Path, start: int = 0) -> list[tuple[int, bytes]]:
    return [(offset, frame.payload) for offset, frame in read_log(directory, start)]


def drain(directory: Path, seen: list[int]) -> None:
    """Read to the end, noting each offset, so the test sees what came out before an error"""
    for offset, _ in read_log(directory):
        seen.append(offset)


def test_a_new_log_is_one_segment_named_after_its_first_offset(tmp_path: Path) -> None:
    with RollingWriter(tmp_path, 381005) as writer:
        assert writer.path == tmp_path / "00000000000000381005.seg"
        assert writer.next_offset == 381005
    assert bases(tmp_path) == [381005]


def test_append_returns_consecutive_offsets(tmp_path: Path) -> None:
    assert write_log(tmp_path, 5, first=100) == [100, 101, 102, 103, 104]


def test_next_offset_counts_the_records(tmp_path: Path) -> None:
    with RollingWriter(tmp_path, 10, limit_for(2)) as writer:
        for n in range(3):
            writer.append(record(payload(n)))
        assert writer.next_offset == 13


def test_a_full_segment_rolls_to_one_named_after_the_next_offset(tmp_path: Path) -> None:
    write_log(tmp_path, 5, per_segment=2)
    assert bases(tmp_path) == [0, 2, 4]


def test_a_record_that_fits_exactly_stays_in_the_segment(tmp_path: Path) -> None:
    write_log(tmp_path, 2, per_segment=2)
    assert bases(tmp_path) == [0]


def test_a_record_one_byte_too_big_rolls(tmp_path: Path) -> None:
    with RollingWriter(tmp_path, 0, limit_for(2) - 1) as writer:
        for n in range(3):
            writer.append(record(payload(n)))
    assert bases(tmp_path) == [0, 1, 2]


def test_a_record_bigger_than_the_limit_gets_a_segment_to_itself(tmp_path: Path) -> None:
    with RollingWriter(tmp_path, 0, HEADER_SIZE + 1) as writer:
        for n in range(3):
            writer.append(record(payload(n)))
    assert bases(tmp_path) == [0, 1, 2]  # and no empty segment before the first record


def test_the_writer_follows_the_segment_it_is_in(tmp_path: Path) -> None:
    with RollingWriter(tmp_path, 0, limit_for(1)) as writer:
        writer.append(record(payload(0)))
        assert writer.path == tmp_path / segment_name(0)
        writer.append(record(payload(1)))
        assert writer.path == tmp_path / segment_name(1)


@pytest.mark.parametrize("segment_bytes", [-1, 0, HEADER_SIZE, MAX_SEGMENT_BYTES + 1])
def test_a_segment_size_out_of_range_is_refused(tmp_path: Path, segment_bytes: int) -> None:
    with pytest.raises(ValueError, match=r"segment_bytes must be above 8 and at most"):
        RollingWriter(tmp_path, 0, segment_bytes)
    assert bases(tmp_path) == []  # and no file was made


@pytest.mark.parametrize("segment_bytes", [HEADER_SIZE + 1, MAX_SEGMENT_BYTES])
def test_the_ends_of_the_allowed_range_are_accepted(tmp_path: Path, segment_bytes: int) -> None:
    with RollingWriter(tmp_path, 0, segment_bytes) as writer:
        assert not writer.closed


def test_closing_closes_the_current_segment(tmp_path: Path) -> None:
    writer = RollingWriter(tmp_path)
    assert not writer.closed
    writer.close()
    assert writer.closed


def test_append_after_close_raises_and_makes_no_new_segment(tmp_path: Path) -> None:
    writer = RollingWriter(tmp_path, 0, limit_for(1))
    writer.append(record(payload(0)))
    writer.close()
    with pytest.raises(ValueError, match="the log writer is closed"):
        writer.append(record(payload(1)))  # this one would have rolled
    assert bases(tmp_path) == [0]


def test_rolling_into_a_segment_that_exists_is_refused_and_can_be_retried(tmp_path: Path) -> None:
    blocker = tmp_path / segment_name(1)
    blocker.write_bytes(b"")
    with RollingWriter(tmp_path, 0, limit_for(1)) as writer:
        writer.append(record(payload(0)))
        with pytest.raises(FileExistsError):
            writer.append(record(payload(1)))
        assert not writer.closed  # the segment it was in is still open
        assert writer.path == tmp_path / segment_name(0)
        blocker.unlink()
        assert writer.append(record(payload(1))) == 1
    assert read(tmp_path) == [(0, payload(0)), (1, payload(1))]


def test_the_segments_of_a_log_are_listed_oldest_first_and_nothing_else(tmp_path: Path) -> None:
    for base in (30, 5, 1000):
        (tmp_path / segment_name(base)).write_bytes(b"")
    for other in ("notes.txt", "00000000000000000005.idx", "lock"):
        (tmp_path / other).write_bytes(b"")
    (tmp_path / segment_name(7)).mkdir()  # named like a segment, but a directory
    assert [path.name for path in list_segments(tmp_path)] == [
        segment_name(5),
        segment_name(30),
        segment_name(1000),
    ]


def test_listing_a_missing_directory_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        list_segments(tmp_path / "nope")


def test_it_reads_across_segments_in_offset_order(tmp_path: Path) -> None:
    write_log(tmp_path, 7, per_segment=2)
    assert read(tmp_path) == [(n, payload(n)) for n in range(7)]


@pytest.mark.parametrize("start", [0, 1, 2, 3, 5, 6])
def test_reading_can_start_at_any_offset(tmp_path: Path, start: int) -> None:
    write_log(tmp_path, 7, per_segment=2)
    assert read(tmp_path, start) == [(n, payload(n)) for n in range(start, 7)]


def test_a_log_that_starts_above_zero_reads_from_there(tmp_path: Path) -> None:
    write_log(tmp_path, 5, per_segment=2, first=100)
    assert read(tmp_path, 100) == [(100 + n, payload(n)) for n in range(5)]
    assert read(tmp_path, 102) == [(100 + n, payload(n)) for n in range(2, 5)]


def test_an_offset_before_the_first_record_is_an_invalid_query(tmp_path: Path) -> None:
    write_log(tmp_path, 3, first=100)
    with pytest.raises(
        InvalidQueryError, match="offset 99 is before the first record, which is 100"
    ):
        read(tmp_path, 99)


@pytest.mark.parametrize("start", [5, 6, 1000])
def test_an_offset_at_or_past_the_end_reads_nothing(tmp_path: Path, start: int) -> None:
    write_log(tmp_path, 5, per_segment=2)
    assert read(tmp_path, start) == []


def test_a_directory_with_no_segments_reads_nothing(tmp_path: Path) -> None:
    (tmp_path / "notes.txt").write_bytes(b"x")
    assert read(tmp_path) == []


def test_a_log_with_no_records_reads_nothing(tmp_path: Path) -> None:
    RollingWriter(tmp_path).close()
    assert read(tmp_path) == []


def test_a_torn_tail_in_the_last_segment_is_incomplete(tmp_path: Path) -> None:
    write_log(tmp_path, 6, per_segment=2)
    last = tmp_path / segment_name(4)
    last.write_bytes(last.read_bytes()[:-5])
    seen: list[int] = []
    with pytest.raises(IncompleteRecordError):
        drain(tmp_path, seen)
    assert seen == [0, 1, 2, 3, 4]


def test_a_torn_tail_in_an_earlier_segment_is_corruption(tmp_path: Path) -> None:
    write_log(tmp_path, 6, per_segment=2)
    earlier = tmp_path / segment_name(0)
    earlier.write_bytes(earlier.read_bytes()[:-5])
    seen: list[int] = []
    with pytest.raises(
        CorruptRecordError, match=r"00000000000000000000\.seg ends in the middle of a record"
    ) as caught:
        drain(tmp_path, seen)
    assert seen == [0]
    assert isinstance(caught.value.__cause__, IncompleteRecordError)


def test_a_damaged_record_in_an_earlier_segment_is_corruption(tmp_path: Path) -> None:
    write_log(tmp_path, 6, per_segment=2)
    earlier = tmp_path / segment_name(2)
    data = bytearray(earlier.read_bytes())
    data[-1] ^= 0xFF  # the last byte of the segment's last record
    earlier.write_bytes(data)
    seen: list[int] = []
    with pytest.raises(CorruptRecordError, match="damaged record"):
        drain(tmp_path, seen)
    assert seen == [0, 1, 2]


def test_a_missing_segment_is_corruption(tmp_path: Path) -> None:
    write_log(tmp_path, 6, per_segment=2)
    (tmp_path / segment_name(2)).unlink()
    seen: list[int] = []
    with pytest.raises(
        CorruptRecordError, match=r"00000000000000000004\.seg should start at offset 2, not 4"
    ):
        drain(tmp_path, seen)
    assert seen == [0, 1]


@pytest.mark.parametrize("next_base", [2, 4])
def test_a_segment_that_starts_in_the_wrong_place_is_corruption(
    tmp_path: Path, next_base: int
) -> None:
    with SegmentWriter(tmp_path, 0) as writer:
        for n in range(3):
            writer.append(record(payload(n)))
    with SegmentWriter(tmp_path, next_base) as writer:
        writer.append(record(payload(3)))
    with pytest.raises(CorruptRecordError, match=f"should start at offset 3, not {next_base}"):
        read(tmp_path)


def test_an_empty_segment_before_the_last_is_corruption(tmp_path: Path) -> None:
    SegmentWriter(tmp_path, 0).close()  # a header and nothing else
    with SegmentWriter(tmp_path, 1) as writer:
        writer.append(record(payload(0)))
    with pytest.raises(CorruptRecordError, match="should start at offset 0, not 1"):
        read(tmp_path)


def test_a_log_that_is_being_written_can_be_read(tmp_path: Path) -> None:
    with RollingWriter(tmp_path, 0, limit_for(2)) as writer:
        for n in range(3):
            writer.append(record(payload(n)))
        assert read(tmp_path) == [(n, payload(n)) for n in range(3)]


def test_rolling_closes_the_segment_it_leaves(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    made: list[SegmentWriter] = []

    class Spy(SegmentWriter):
        def __init__(self, directory: Path, base: int) -> None:
            super().__init__(directory, base)
            made.append(self)

    monkeypatch.setattr("pitwall.eventlog.rolling.SegmentWriter", Spy)
    with RollingWriter(tmp_path, 0, limit_for(1)) as writer:
        for n in range(3):
            writer.append(record(payload(n)))
        assert [segment.closed for segment in made] == [True, True, False]


def test_reading_from_a_later_offset_never_opens_the_earlier_segments(tmp_path: Path) -> None:
    write_log(tmp_path, 6, per_segment=2)
    earlier = tmp_path / segment_name(0)
    data = bytearray(earlier.read_bytes())
    data[-1] ^= 0xFF  # damage that only a reader of this segment would notice
    earlier.write_bytes(data)
    assert read(tmp_path, 3) == [(n, payload(n)) for n in range(3, 6)]


def test_after_a_failed_append_the_log_writer_refuses_more_and_does_not_roll(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with RollingWriter(tmp_path, 0, limit_for(2)) as writer:
        writer.append(record(payload(0)))
        flaky = Flaky(writer._segment._file)
        monkeypatch.setattr(writer._segment, "_file", flaky)
        flaky.error = OSError(errno.ENOSPC, "No space left on device")
        with pytest.raises(OSError, match="No space left"):
            writer.append(record(payload(1)))
        flaky.error = None
        assert writer.next_offset == 1  # the failed record has no offset
        with pytest.raises(ValueError, match="the log writer failed earlier"):
            writer.append(record(b"x" * 100))  # too big for what is left, so it would roll
    assert bases(tmp_path) == [0]
