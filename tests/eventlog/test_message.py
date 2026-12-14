from dataclasses import FrozenInstanceError
from datetime import UTC, datetime

import pytest

from pitwall.eventlog.message import RawMessage, Topic


def test_topic_ids_are_the_ones_on_disk() -> None:
    # changing a number would make old logs read as the wrong topic
    assert {topic.name.lower(): topic.value for topic in Topic} == {
        "location": 1,
        "car_data": 2,
        "intervals": 3,
        "position": 4,
        "laps": 5,
        "stints": 6,
        "pit": 7,
        "race_control": 8,
        "weather": 9,
        "drivers": 10,
        "sessions": 11,
        "team_radio": 12,
    }


def test_a_message_cannot_be_changed() -> None:
    now = datetime(2024, 9, 1, tzinfo=UTC)
    message = RawMessage(Topic.PIT, b"{}", now, now)
    with pytest.raises(FrozenInstanceError):
        message.payload = b""  # type: ignore[misc]
