import pytest

from pitwall.errors import IncompleteRecordError, SegmentFormatError
from pitwall.eventlog.segment import (
    HEADER,
    HEADER_SIZE,
    MAGIC,
    MAX_OFFSET,
    base_offset,
    check_header,
    segment_name,
)


def test_the_header_is_eight_bytes() -> None:
    assert HEADER == b"PWLG\x01\x00\x00\x00"
    assert HEADER_SIZE == 8


def test_a_good_header_passes() -> None:
    check_header(HEADER)


def test_records_after_the_header_are_ignored() -> None:
    check_header(HEADER + b"the first record")


@pytest.mark.parametrize("size", range(HEADER_SIZE))
def test_a_short_header_is_incomplete(size: int) -> None:
    with pytest.raises(IncompleteRecordError, match="not all there"):
        check_header(HEADER[:size])


@pytest.mark.parametrize("size", [HEADER_SIZE, 100])
def test_a_zero_filled_header_is_incomplete(size: int) -> None:
    with pytest.raises(IncompleteRecordError, match="not all there"):
        check_header(bytes(size))


@pytest.mark.parametrize("data", [b"x", b"foo", b"PWLX", b"PWLG\x02", b"\x00\x00PWLG"])
def test_a_short_file_that_doesnt_start_like_ours_is_refused(data: bytes) -> None:
    with pytest.raises(SegmentFormatError):
        check_header(data)


def test_a_wrong_magic_is_refused() -> None:
    with pytest.raises(SegmentFormatError, match="not a pitwall segment"):
        check_header(b"PWLX" + HEADER[4:])


@pytest.mark.parametrize("version", [0, 2, 255])
def test_a_wrong_version_is_refused(version: int) -> None:
    with pytest.raises(SegmentFormatError, match=f"version {version}, expected 1"):
        check_header(MAGIC + bytes([version, 0, 0, 0]))


@pytest.mark.parametrize("index", [5, 6, 7])
def test_reserved_bytes_must_be_zero(index: int) -> None:
    header = bytearray(HEADER)
    header[index] = 1
    with pytest.raises(SegmentFormatError, match="reserved"):
        check_header(bytes(header))


def test_a_name_is_the_base_offset_in_twenty_digits() -> None:
    assert segment_name(0) == "00000000000000000000.seg"
    assert segment_name(381005) == "00000000000000381005.seg"
    assert segment_name(MAX_OFFSET) == "18446744073709551615.seg"


@pytest.mark.parametrize("offset", [-1, MAX_OFFSET + 1])
def test_an_offset_out_of_range_has_no_name(offset: int) -> None:
    with pytest.raises(ValueError, match="base offset must be"):
        segment_name(offset)


def test_a_name_gives_back_the_offset() -> None:
    assert base_offset("00000000000000381005.seg") == 381005
    assert base_offset(segment_name(0)) == 0


@pytest.mark.parametrize(
    "name",
    [
        "lock",
        "",
        "00000000000000000000.idx",
        "00000000000000000000.seg.torn",
        "0000000000000000000.seg",  # 19 digits
        "000000000000000000000.seg",  # 21 digits
        "0000000000000000000a.seg",
        "0000000000000000000\u00b2.seg",  # a superscript two, which str.isdigit() accepts
        "00000000000000000000xseg",  # the dot must be a dot
        "00000000000000000000.seg\n",
        "99999999999999999999.seg",  # 20 digits, but more than 64 bits
    ],
)
def test_a_file_that_is_not_a_segment_has_no_offset(name: str) -> None:
    assert base_offset(name) is None
