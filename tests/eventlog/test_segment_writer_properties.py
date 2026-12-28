import tempfile
from pathlib import Path

from hypothesis import given
from hypothesis import strategies as st

from pitwall.eventlog.segment import HEADER, HEADER_SIZE, SegmentWriter


@given(st.lists(st.binary(min_size=1, max_size=200), max_size=30))
def test_positions_are_running_totals_and_the_file_is_the_concatenation(
    records: list[bytes],
) -> None:
    with tempfile.TemporaryDirectory() as name, SegmentWriter(Path(name), 0) as writer:
        expected, position = [], HEADER_SIZE
        for item in records:
            expected.append(position)
            position += len(item)
        assert [writer.append(item) for item in records] == expected
        assert writer.size == position
        assert writer.path.read_bytes() == HEADER + b"".join(records)
