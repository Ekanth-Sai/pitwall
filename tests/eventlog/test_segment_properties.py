"""Properties that must hold for any segment name, checked on generated input"""

from hypothesis import given
from hypothesis import strategies as st

from pitwall.eventlog.segment import MAX_OFFSET, base_offset, segment_name

offsets = st.integers(0, MAX_OFFSET)


@given(offsets)
def test_a_name_gives_back_its_offset(offset: int) -> None:
    assert base_offset(segment_name(offset)) == offset


@given(offsets, offsets)
def test_names_sort_in_offset_order(a: int, b: int) -> None:
    assert (segment_name(a) < segment_name(b)) == (a < b)


@given(st.text())
def test_any_name_is_a_canonical_segment_name_or_not_one(name: str) -> None:
    offset = base_offset(name)
    assert offset is None or segment_name(offset) == name
