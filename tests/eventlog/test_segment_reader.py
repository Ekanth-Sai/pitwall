import struct
import zlib
from datetime import UTC, datetime
from pathlib import Path

import pytest

from pitwall.errors import CorruptRecordError, IncompleteRecordError, SegmentFormatError
from pitwall.eventlog.codec import encode
from pitwall.eventlog.message import RawMessage, Topic
from pitwall.eventlog.segment import HEADER, HEADER_SIZE, SegmentReader, SegmentWriter

NOW = datetime(2024, 9, 1, 13, 0, tzinfo=UTC)
PAYLOADS = [b"one", b"second record", b"3"]


def record(payload: bytes) -> bytes:
    return encode(RawMessage(Topic.LOCATION, payload, NOW, NOW))


def make_segment(directory: Path, payloads: list[bytes], base: int = 0) -> tuple[Path, list[int]]:
    with SegmentWriter(directory, base) as writer:
        positions = [writer.append(record(payload)) for payload in payloads]
    return writer.path, positions


def payloads_of(reader: SegmentReader, start: int = HEADER_SIZE) -> list[tuple[int, bytes]]:
    return [(position, frame.payload) for position, frame in reader.read(start)]


def drain(reader: SegmentReader, seen: list[int]) -> None:
    """Read to the end, noting each position, so the test sees what came out before an error"""
    for position, _ in reader.read():
        seen.append(position)


def test_it_reads_back_what_the_writer_wrote(tmp_path: Path) -> None:
    path, positions = make_segment(tmp_path, PAYLOADS)
    assert payloads_of(SegmentReader(path)) == list(zip(positions, PAYLOADS, strict=True))


def test_an_empty_segment_has_no_records(tmp_path: Path) -> None:
    path, _ = make_segment(tmp_path, [])
    assert payloads_of(SegmentReader(path)) == []


def test_reading_can_start_at_any_record(tmp_path: Path) -> None:
    path, positions = make_segment(tmp_path, PAYLOADS)
    assert payloads_of(SegmentReader(path), positions[1]) == [
        (positions[1], PAYLOADS[1]),
        (positions[2], PAYLOADS[2]),
    ]


def test_starting_at_the_end_reads_nothing(tmp_path: Path) -> None:
    path, _ = make_segment(tmp_path, PAYLOADS)
    assert payloads_of(SegmentReader(path), path.stat().st_size) == []


def test_starting_past_the_end_is_an_error(tmp_path: Path) -> None:
    path, _ = make_segment(tmp_path, PAYLOADS)
    size = path.stat().st_size
    with pytest.raises(ValueError, match=f"position {size + 1} is past the end"):
        payloads_of(SegmentReader(path), size + 1)


def test_starting_inside_the_header_is_an_error(tmp_path: Path) -> None:
    path, _ = make_segment(tmp_path, PAYLOADS)
    with pytest.raises(ValueError, match="inside the header"):
        payloads_of(SegmentReader(path), HEADER_SIZE - 1)


def test_the_reader_knows_its_segments_base_offset(tmp_path: Path) -> None:
    path, _ = make_segment(tmp_path, PAYLOADS, base=381005)
    reader = SegmentReader(path)
    assert reader.base_offset == 381005
    assert reader.path == path


def test_a_file_not_named_like_a_segment_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match=r"not a segment file name: notes\.txt"):
        SegmentReader(tmp_path / "notes.txt")


def test_a_chunk_size_below_one_is_refused(tmp_path: Path) -> None:
    path, _ = make_segment(tmp_path, PAYLOADS)
    with pytest.raises(ValueError, match="chunk size must be at least 1, got 0"):
        SegmentReader(path, chunk_size=0)


@pytest.mark.parametrize("chunk_size", [1, 7, 26, 27, 28, 1000])
def test_records_that_straddle_chunks_come_out_whole(tmp_path: Path, chunk_size: int) -> None:
    payloads = [b"a" * n for n in (0, 1, 10, 40, 3, 100)]
    path, positions = make_segment(tmp_path, payloads)
    reader = SegmentReader(path, chunk_size)
    assert payloads_of(reader) == list(zip(positions, payloads, strict=True))


def test_a_record_the_writer_has_flushed_can_be_read_before_it_closes(tmp_path: Path) -> None:
    with SegmentWriter(tmp_path, 0) as writer:
        position = writer.append(record(b"live"))
        assert payloads_of(SegmentReader(writer.path)) == [(position, b"live")]


def test_a_topic_this_version_doesnt_know_is_still_returned(tmp_path: Path) -> None:
    body = bytearray(record(b"x")[8:])
    struct.pack_into(">H", body, 16, 999)  # topic id, after the two 8-byte timestamps
    unknown = struct.pack(">II", len(body), zlib.crc32(body)) + body
    with SegmentWriter(tmp_path, 0) as writer:
        writer.append(unknown)
    [(_, frame)] = SegmentReader(writer.path).read()
    assert frame.topic_id == 999
    assert frame.payload == b"x"


@pytest.mark.parametrize("cut", [1, 5, 8, 20, 25])
def test_a_torn_tail_is_incomplete_after_the_whole_records(tmp_path: Path, cut: int) -> None:
    path, positions = make_segment(tmp_path, PAYLOADS)
    path.write_bytes(path.read_bytes()[: positions[2] + cut])  # keep only part of the last one
    seen: list[int] = []
    with pytest.raises(
        IncompleteRecordError, match=f"position {positions[2]} of {path.name}"
    ) as caught:
        drain(SegmentReader(path), seen)
    assert seen == positions[:2]
    assert caught.value.__cause__ is not None  # the codec's own reason is kept


def test_stopping_exactly_after_a_record_is_a_normal_end(tmp_path: Path) -> None:
    path, positions = make_segment(tmp_path, PAYLOADS)
    path.write_bytes(path.read_bytes()[: positions[2]])
    assert [p for p, _ in payloads_of(SegmentReader(path))] == positions[:2]


def test_a_flipped_byte_is_corruption_at_that_record(tmp_path: Path) -> None:
    path, positions = make_segment(tmp_path, PAYLOADS)
    data = bytearray(path.read_bytes())
    data[positions[1] + 30] ^= 0xFF  # inside the second record's payload
    path.write_bytes(data)
    seen: list[int] = []
    with pytest.raises(
        CorruptRecordError, match=f"position {positions[1]} of {path.name}"
    ) as caught:
        drain(SegmentReader(path), seen)
    assert seen == positions[:1]
    assert caught.value.__cause__ is not None


def test_a_run_of_zeros_after_the_records_is_corruption(tmp_path: Path) -> None:
    path, positions = make_segment(tmp_path, PAYLOADS)
    zeros_at = path.stat().st_size
    path.write_bytes(path.read_bytes() + bytes(16))
    with pytest.raises(CorruptRecordError, match=f"position {zeros_at} of"):
        payloads_of(SegmentReader(path))
    assert positions  # the three records before it were fine


@pytest.mark.parametrize("header", [b"", b"PWL", bytes(8)])
def test_a_header_that_was_never_finished_is_incomplete(tmp_path: Path, header: bytes) -> None:
    path = tmp_path / "00000000000000000000.seg"
    path.write_bytes(header)
    with pytest.raises(IncompleteRecordError):
        payloads_of(SegmentReader(path))


def test_a_header_that_isnt_ours_is_a_format_error(tmp_path: Path) -> None:
    path = tmp_path / "00000000000000000000.seg"
    path.write_bytes(b"XXXX" + HEADER[4:] + record(b"x"))
    with pytest.raises(SegmentFormatError):
        payloads_of(SegmentReader(path))


def test_a_missing_file_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        payloads_of(SegmentReader(tmp_path / "00000000000000000000.seg"))
