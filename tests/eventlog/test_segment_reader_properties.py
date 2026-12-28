import tempfile
from datetime import UTC, datetime
from pathlib import Path

from hypothesis import given
from hypothesis import strategies as st

from pitwall.eventlog.codec import encode
from pitwall.eventlog.message import RawMessage, Topic
from pitwall.eventlog.segment import SegmentReader, SegmentWriter

NOW = datetime(2024, 9, 1, 13, 0, tzinfo=UTC)


def record(payload: bytes) -> bytes:
    return encode(RawMessage(Topic.LOCATION, payload, NOW, NOW))


@given(
    st.lists(st.binary(max_size=300), max_size=20),
    st.integers(min_value=1, max_value=400),
)
def test_whatever_the_chunk_size_the_reader_returns_what_was_written(
    payloads: list[bytes], chunk_size: int
) -> None:
    with tempfile.TemporaryDirectory() as name:
        with SegmentWriter(Path(name), 0) as writer:
            positions = [writer.append(record(payload)) for payload in payloads]
        reader = SegmentReader(writer.path, chunk_size)
        assert [(p, f.payload) for p, f in reader.read()] == list(
            zip(positions, payloads, strict=True)
        )
