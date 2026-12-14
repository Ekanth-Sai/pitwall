"""Records to bytes and back: len | crc32 | event_ts | ingest_ts | topic_id | payload.
The format is described in docs/design/event-log.md"""

import struct
import zlib
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from pitwall.errors import CorruptRecordError, IncompleteRecordError, SchemaError
from pitwall.eventlog.message import RawMessage, Topic

MAX_PAYLOAD = 1 << 20  # 1 MiB, so a damaged length can't ask for gigabytes

_PREFIX = struct.Struct(">II")  # len, crc32
_FIELDS = struct.Struct(">qqH")  # event_ts, ingest_ts, topic_id

_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
_MICROSECOND = timedelta(microseconds=1)
_OLDEST = datetime.min.replace(tzinfo=UTC)
_NEWEST = datetime.max.replace(tzinfo=UTC)


@dataclass(frozen=True)
class Frame:
    """A record whose checksum passed, not yet interpreted"""

    topic_id: int
    payload: bytes
    event_us: int  # microseconds since 1970 UTC
    ingest_us: int


def encode(message: RawMessage) -> bytes:
    """The record for a message. Raises ValueError for a message that can't be stored"""
    if len(message.payload) > MAX_PAYLOAD:
        raise ValueError(f"payload is {len(message.payload)} bytes, the limit is {MAX_PAYLOAD}")
    topic = Topic(message.topic)  # ValueError for an id that couldn't be read back
    fields = _FIELDS.pack(_micros(message.event_ts), _micros(message.ingest_ts), topic)
    body = fields + message.payload
    return _PREFIX.pack(len(body), zlib.crc32(body)) + body


def decode_frame(buffer: bytes, position: int = 0) -> tuple[Frame, int]:
    """The record at position and the position of the next one.
    The topic id isn't looked up, so recovery can step over a topic it doesn't know"""
    if position < 0:
        raise ValueError(f"position must not be negative, got {position}")
    start = position + _PREFIX.size
    if len(buffer) < start:
        raise IncompleteRecordError(f"no whole record prefix at {position}")
    length, crc = _PREFIX.unpack_from(buffer, position)
    # the lower bound also rejects a run of zeros, whose length and CRC would both read as 0
    if not _FIELDS.size <= length <= _FIELDS.size + MAX_PAYLOAD:
        raise CorruptRecordError(f"impossible length {length} at {position}")
    end = start + length
    if len(buffer) < end:
        raise IncompleteRecordError(f"record at {position} needs {end - len(buffer)} more bytes")
    body = buffer[start:end]
    if zlib.crc32(body) != crc:
        raise CorruptRecordError(f"checksum mismatch at {position}")
    event_us, ingest_us, topic_id = _FIELDS.unpack_from(body)
    return Frame(topic_id, body[_FIELDS.size :], event_us, ingest_us), end


def to_message(frame: Frame) -> RawMessage:
    """Interpret a frame. Raises SchemaError for values this version can't represent"""
    try:
        topic = Topic(frame.topic_id)
        event_ts = _EPOCH + frame.event_us * _MICROSECOND
        ingest_ts = _EPOCH + frame.ingest_us * _MICROSECOND
    except (ValueError, OverflowError) as error:
        detail = f"topic id {frame.topic_id}, times {frame.event_us} and {frame.ingest_us}"
        raise SchemaError(f"can't read record ({detail}): {error}") from error
    return RawMessage(topic, frame.payload, event_ts, ingest_ts)


def decode(buffer: bytes, position: int = 0) -> tuple[RawMessage, int]:
    """The message at position and the position of the next record"""
    frame, end = decode_frame(buffer, position)
    return to_message(frame), end


def _micros(moment: datetime) -> int:
    """Whole microseconds since 1970, in integers so nothing is lost to float rounding"""
    # the range check keeps out times like year 1 at UTC+5, which couldn't be read back
    if moment.utcoffset() is None or not _OLDEST <= moment <= _NEWEST:
        raise ValueError(f"timestamp needs a timezone and a UTC year of 1 to 9999: {moment!r}")
    return (moment - _EPOCH) // _MICROSECOND
