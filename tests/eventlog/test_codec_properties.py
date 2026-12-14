"""Properties that must hold for any record, checked on generated input"""

import struct
import zlib
from contextlib import suppress
from datetime import UTC

from hypothesis import given
from hypothesis import strategies as st

from pitwall.errors import CorruptRecordError, IncompleteRecordError, SchemaError
from pitwall.eventlog.codec import Frame, decode, decode_frame, encode, to_message
from pitwall.eventlog.message import RawMessage, Topic

times = st.datetimes(timezones=st.just(UTC))
messages = st.builds(
    RawMessage,
    topic=st.sampled_from(Topic),
    payload=st.binary(max_size=200),
    event_ts=times,
    ingest_ts=times,
)
BAD = (IncompleteRecordError, CorruptRecordError)
int64 = st.integers(-(2**63), 2**63 - 1)


@given(messages)
def test_what_is_encoded_is_decoded(message: RawMessage) -> None:
    record = encode(message)
    assert decode(record) == (message, len(record))


@given(messages, st.data())
def test_any_cut_is_incomplete(message: RawMessage, data: st.DataObject) -> None:
    record = encode(message)
    cut = record[: data.draw(st.integers(0, len(record) - 1))]
    try:
        decode_frame(cut)
    except IncompleteRecordError:
        return
    raise AssertionError("a cut record was accepted or called corrupt")


@given(messages, st.data())
def test_no_flipped_bit_gets_through(message: RawMessage, data: st.DataObject) -> None:
    record = bytearray(encode(message))
    bit = data.draw(st.integers(0, len(record) * 8 - 1))
    record[bit // 8] ^= 1 << (bit % 8)
    try:
        decode_frame(bytes(record))
    except BAD:
        return
    raise AssertionError(f"accepted a record with bit {bit} flipped")


@given(st.binary(max_size=100))
def test_junk_only_ever_raises_the_two_record_errors(junk: bytes) -> None:
    try:
        frame, end = decode_frame(junk)
    except BAD:
        return
    assert end <= len(junk)
    assert frame.payload in junk


# random junk almost never passes the checksum, so build records that do
@given(int64, int64, st.integers(0, 2**16 - 1), st.binary(max_size=100))
def test_any_intact_record_is_a_message_or_a_schema_error(
    event_us: int, ingest_us: int, topic_id: int, payload: bytes
) -> None:
    body = struct.pack(">qqH", event_us, ingest_us, topic_id) + payload
    record = struct.pack(">II", len(body), zlib.crc32(body)) + body
    frame, end = decode_frame(record)
    assert (frame, end) == (Frame(topic_id, payload, event_us, ingest_us), len(record))
    with suppress(SchemaError):
        to_message(frame)
