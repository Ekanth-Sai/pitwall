import errno
from datetime import UTC, datetime
from pathlib import Path
from typing import IO

import pytest

from pitwall.eventlog.codec import decode, encode
from pitwall.eventlog.message import RawMessage, Topic
from pitwall.eventlog.segment import HEADER, HEADER_SIZE, SegmentWriter, check_header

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


def test_a_new_segment_is_just_its_header(tmp_path: Path) -> None:
    with SegmentWriter(tmp_path, 381005) as writer:
        assert writer.path == tmp_path / "00000000000000381005.seg"
        assert writer.size == HEADER_SIZE
        assert writer.path.read_bytes() == HEADER  # already on its way to disk


def test_append_returns_where_each_record_starts(tmp_path: Path) -> None:
    first, second = record(b"one"), record(b"second one")
    with SegmentWriter(tmp_path, 0) as writer:
        assert writer.append(first) == HEADER_SIZE
        assert writer.append(second) == HEADER_SIZE + len(first)
        assert writer.size == HEADER_SIZE + len(first) + len(second)
    assert writer.path.read_bytes() == HEADER + first + second


def test_the_file_can_be_read_back_with_the_codec(tmp_path: Path) -> None:
    with SegmentWriter(tmp_path, 0) as writer:
        position = writer.append(record(b"payload"))
        data = writer.path.read_bytes()
    check_header(data)
    message, end = decode(data, position)
    assert message.payload == b"payload"
    assert end == len(data)


def test_a_record_is_readable_before_the_writer_closes(tmp_path: Path) -> None:
    with SegmentWriter(tmp_path, 0) as writer:
        writer.append(record(b"x"))
        assert len(writer.path.read_bytes()) == writer.size


def test_an_existing_segment_is_never_overwritten(tmp_path: Path) -> None:
    with SegmentWriter(tmp_path, 0) as writer:
        writer.append(record(b"keep me"))
    before = writer.path.read_bytes()
    with pytest.raises(FileExistsError):
        SegmentWriter(tmp_path, 0)
    assert writer.path.read_bytes() == before


def test_a_bad_base_offset_creates_nothing(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="base offset"):
        SegmentWriter(tmp_path, -1)
    assert list(tmp_path.iterdir()) == []


def test_a_missing_directory_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        SegmentWriter(tmp_path / "nowhere", 0)


def test_append_after_close_raises(tmp_path: Path) -> None:
    writer = SegmentWriter(tmp_path, 0)
    writer.close()
    assert writer.closed
    with pytest.raises(ValueError, match="segment writer is closed"):
        writer.append(record(b"late"))
    assert writer.size == HEADER_SIZE
    assert writer.path.read_bytes() == HEADER


def test_close_twice_is_fine(tmp_path: Path) -> None:
    writer = SegmentWriter(tmp_path, 0)
    writer.close()
    writer.close()
    assert writer.closed


def test_leaving_the_block_closes_the_writer_even_after_an_error(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError), SegmentWriter(tmp_path, 0) as writer:
        raise RuntimeError("boom")
    assert writer.closed


@pytest.mark.parametrize(
    "error", [OSError(errno.ENOSPC, "No space left on device"), KeyboardInterrupt()]
)
def test_after_a_failed_append_the_writer_refuses_more(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, error: BaseException
) -> None:
    writer = SegmentWriter(tmp_path, 0)
    assert not writer.failed
    flaky = Flaky(writer._file)
    monkeypatch.setattr(writer, "_file", flaky)
    flaky.error = error
    one = record(b"one")
    with pytest.raises(type(error)):
        writer.append(one)
    assert writer.failed
    assert writer.size == HEADER_SIZE  # the failed record isn't counted
    flaky.error = None  # the disk has room again, but the file can't be trusted
    with pytest.raises(ValueError, match="failed earlier"):
        writer.append(record(b"two"))
    writer.close()
    assert writer.path.read_bytes() == HEADER + one[: len(one) // 2]


@pytest.mark.parametrize("close_fails", [False, True])
@pytest.mark.parametrize(
    "error", [OSError(errno.ENOSPC, "No space left on device"), KeyboardInterrupt()]
)
def test_a_header_that_cant_be_written_leaves_no_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, close_fails: bool, error: BaseException
) -> None:
    real_open = Path.open
    opened: list[Flaky] = []

    def open_flaky(self: Path, mode: str = "r") -> Flaky:
        flaky = Flaky(real_open(self, mode))
        flaky.error = error
        if close_fails:
            flaky.close_error = OSError(errno.EIO, "close failed")
        opened.append(flaky)
        return flaky

    monkeypatch.setattr(Path, "open", open_flaky)
    with pytest.raises(type(error)):
        SegmentWriter(tmp_path, 0)
    monkeypatch.undo()
    assert list(tmp_path.iterdir()) == []  # the half header is gone
    assert opened[0].closed
    with SegmentWriter(tmp_path, 0) as writer:  # so the same segment can be made again
        assert writer.size == HEADER_SIZE
