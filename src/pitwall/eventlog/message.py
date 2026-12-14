"""What goes into the log: a topic, a payload and two timestamps"""

from dataclasses import dataclass
from datetime import datetime
from enum import IntEnum


class Topic(IntEnum):
    """Stored on disk as a number: ids are only ever added, never reused or renumbered"""

    LOCATION = 1
    CAR_DATA = 2
    INTERVALS = 3
    POSITION = 4
    LAPS = 5
    STINTS = 6
    PIT = 7
    RACE_CONTROL = 8
    WEATHER = 9
    DRIVERS = 10
    SESSIONS = 11
    TEAM_RADIO = 12


@dataclass(frozen=True)
class RawMessage:
    """One message as it was received. The log never looks inside the payload"""

    topic: Topic
    payload: bytes
    event_ts: datetime  # when it happened, timezone-aware
    ingest_ts: datetime  # when pitwall received it, timezone-aware
