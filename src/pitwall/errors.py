"""Exception hierarchy for pitwall.
Catch PitwallError to handle anything this package raises on purpose.
Programmer mistakes (bad arguments) raise ValueError instead"""


class PitwallError(Exception):
    """Base class for all pitwall errors"""


class SourceError(PitwallError):
    """An upstream data source failed: network, auth, or server error"""


class InvalidQueryError(PitwallError):
    """A query was rejected before being sent (unknown endpoint or field)"""


class SchemaError(PitwallError):
    """Data from a source did not have the expected shape"""


class InsufficientDataError(PitwallError):
    """The data is well-formed but can't answer the question, example: no clean lap to draw"""


class IncompleteRecordError(PitwallError):
    """A record's bytes aren't all there: a torn write, or one still being written"""


class CorruptRecordError(PitwallError):
    """A record's length or checksum is wrong"""


class SegmentFormatError(PitwallError):
    """A segment file's header says it isn't one of ours, or isn't a version we can read"""
