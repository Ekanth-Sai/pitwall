import tempfile
from datetime import UTC, datetime
from pathlib import Path

from hypothesis import given
from hypothesis import strategies as st

from pitwall.eventlog.codec import encode
from pitwall.eventlog.message import RawMessage, Topic
from pitwall.eventlog.rolling import RollingWriter, read_log
from pitwall.eventlog.segment import HEADER_SIZE

NOW = datetime(2024, 9, 1, 13, 0, tzinfo=UTC)


def record(payload: bytes) -> bytes:
    return encode(RawMessage(Topic.LOCATION, payload, NOW, NOW))


@given(
    st.lists(st.binary(max_size=60), max_size=30),
    st.integers(min_value=HEADER_SIZE + 1, max_value=600),
    st.integers(min_value=0, max_value=40),
    st.integers(min_value=0, max_value=1000),
)
def test_any_segment_size_and_start_read_back_the_tail_of_what_was_written(
    payloads: list[bytes], segment_bytes: int, start: int, first: int
) -> None:
    with tempfile.TemporaryDirectory() as name:
        directory = Path(name)
        with RollingWriter(directory, first, segment_bytes) as writer:
            offsets = [writer.append(record(payload)) for payload in payloads]
        assert offsets == list(range(first, first + len(payloads)))
        wanted = [(o, p) for o, p in zip(offsets, payloads, strict=True) if o >= first + start]
        got = [(o, f.payload) for o, f in read_log(directory, first + start)]
        assert got == wanted
