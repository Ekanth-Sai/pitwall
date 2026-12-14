import struct
import zlib
from datetime import UTC, datetime, timedelta, timezone

import pytest

from pitwall.errors import CorruptRecordError, IncompleteRecordError, SchemaError
from pitwall.eventlog.codec import MAX_PAYLOAD, Frame, decode, decode_frame, encode, to_message
from pitwall.eventlog.message import RawMessage, Topic

EVENT = datetime(2024, 9, 1, 13, 3, 34, 250_000, tzinfo=UTC)
INGEST = datetime(2024, 9, 1, 13, 3, 35, tzinfo=UTC)
MESSAGE = RawMessage(Topic.LOCATION, b'{"x":1}', EVENT, INGEST)

# the worked example in docs/design/event-log.md
RECORD = bytes.fromhex("00000019 34f48328 0006210e73ad2610 0006210e73b897c0 0001 7b2278223a317d")


def record_with_body(body: bytes) -> bytes:
    return struct.pack(">II", len(body), zlib.crc32(body)) + body


def test_encode_matches_the_documented_bytes() -> None:
    assert encode(MESSAGE) == RECORD


def test_decode_frame_reads_the_fields_and_the_next_position() -> None:
    frame, end = decode_frame(RECORD)
    assert frame == Frame(1, b'{"x":1}', 1_725_195_814_250_000, 1_725_195_815_000_000)
    assert end == len(RECORD)


def test_records_are_read_one_after_another() -> None:
    buffer = RECORD + encode(RawMessage(Topic.PIT, b"", EVENT, INGEST))
    _, position = decode_frame(buffer)
    second, end = decode_frame(buffer, position)
    assert (second.topic_id, second.payload, end) == (Topic.PIT, b"", len(buffer))


def test_another_timezone_stores_the_same_instant() -> None:
    ist = timezone(timedelta(hours=5, minutes=30))
    moved = RawMessage(Topic.LOCATION, b'{"x":1}', EVENT.astimezone(ist), INGEST)
    assert encode(moved) == RECORD


def test_the_largest_payload_is_accepted() -> None:
    payload = bytes(MAX_PAYLOAD)
    frame, _ = decode_frame(encode(RawMessage(Topic.LOCATION, payload, EVENT, INGEST)))
    assert frame.payload == payload


def test_a_payload_over_the_limit_is_refused() -> None:
    with pytest.raises(ValueError, match="limit"):
        encode(RawMessage(Topic.LOCATION, bytes(MAX_PAYLOAD + 1), EVENT, INGEST))


@pytest.mark.parametrize(
    "moment",
    [
        datetime(2024, 9, 1),  # naive on purpose
        datetime.min.replace(tzinfo=timezone(timedelta(hours=1))),  # before year 1 in UTC
        datetime.max.replace(tzinfo=timezone(-timedelta(hours=1))),  # after year 9999 in UTC
    ],
)
@pytest.mark.parametrize("field", ["event_ts", "ingest_ts"])
def test_a_time_that_could_not_be_read_back_is_refused(moment: datetime, field: str) -> None:
    times = {"event_ts": EVENT, "ingest_ts": INGEST} | {field: moment}
    with pytest.raises(ValueError, match="timestamp"):
        encode(RawMessage(Topic.LOCATION, b"", **times))


@pytest.mark.parametrize("size", [0, 7, 8, len(RECORD) - 1])
def test_a_cut_off_record_is_incomplete(size: int) -> None:
    with pytest.raises(IncompleteRecordError):
        decode_frame(RECORD[:size])


@pytest.mark.parametrize(
    "buffer",
    [
        bytes(8),  # zeros left by a power cut: length 0 and CRC 0
        record_with_body(bytes(17)),  # one byte short of the fixed fields
        struct.pack(">II", 18 + MAX_PAYLOAD + 1, 0),  # refused before asking for the bytes
    ],
)
def test_an_impossible_length_is_corrupt(buffer: bytes) -> None:
    with pytest.raises(CorruptRecordError, match="length"):
        decode_frame(buffer)


def test_a_changed_byte_fails_the_checksum() -> None:
    with pytest.raises(CorruptRecordError, match="checksum"):
        decode_frame(RECORD[:-1] + b"~")


def test_a_negative_position_is_a_caller_bug() -> None:
    with pytest.raises(ValueError, match="negative"):
        decode_frame(RECORD, -1)


def test_decode_gives_the_message_back() -> None:
    assert decode(RECORD) == (MESSAGE, len(RECORD))


def test_an_unknown_topic_is_a_good_frame_but_not_a_message() -> None:
    buffer = record_with_body(struct.pack(">qqH", 0, 0, 99))
    frame, end = decode_frame(buffer)
    assert (frame.topic_id, end) == (99, len(buffer))
    with pytest.raises(SchemaError, match="99"):
        to_message(frame)


@pytest.mark.parametrize(("event_us", "ingest_us"), [(2**63 - 1, 0), (0, -(2**63))])
def test_a_time_datetime_cannot_hold_is_a_schema_error(event_us: int, ingest_us: int) -> None:
    with pytest.raises(SchemaError):
        decode(record_with_body(struct.pack(">qqH", event_us, ingest_us, 1)))


def test_an_unknown_topic_is_refused_when_encoding() -> None:
    with pytest.raises(ValueError, match="99"):
        encode(RawMessage(99, b"", EVENT, INGEST))  # type: ignore[arg-type]
