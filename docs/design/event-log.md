# Event log (P2.1)

The event log is an append-only store of every message pitwall receives, one directory per
session. Everything downstream (race state, the gateway, the quality detectors, the ML features)
can be rebuilt from it. This is the design; P2.2 to P2.10 build it.

## Terms

| Term | Meaning |
|---|---|
| record | one message: a topic, a payload and two timestamps |
| offset | a record's number in the log: 0, 1, 2, …; not a byte position |
| position | a byte position inside one segment file |
| segment | one file of consecutive records |
| base offset | the offset of a segment's first record; it names the file |
| `event_ts` | when the thing happened, by the source's clock |
| `ingest_ts` | when pitwall received it |

## Overview

```mermaid
flowchart LR
    R["Recorder (P2.9)"] -- "append()" --> W["Writer: one per log"]
    W --> S["*.seg: records"]
    W --> I["*.idx and *.tidx: indexes"]
    S --> Q["Readers: read(offset), seek(ts), tail()"]
    I --> Q
```

The `.seg` files are the only source of truth. Indexes can always be rebuilt from them, which
keeps recovery simple.

```text
data/logs/session-9590/
    lock                        held by the writer
    00000000000000000000.seg    records 0 to 381,004, say
    00000000000000000000.idx    offset index
    00000000000000000000.tidx   time index
    00000000000000381005.seg    the next segment, named by its base offset
    00000000000000381005.idx
    00000000000000381005.tidx
```

The directory name is built from the session key, an integer, so no text from outside ever
becomes part of a path.

## Record format

All integers are big-endian.

| Field | Bytes | Type | Meaning |
|---|---|---|---|
| `len` | 4 | u32 | bytes after `crc32`: 18 plus the payload |
| `crc32` | 4 | u32 | CRC32 (`zlib.crc32`) of those `len` bytes |
| `event_ts` | 8 | i64 | microseconds since 1970-01-01 UTC |
| `ingest_ts` | 8 | i64 | the same unit |
| `topic_id` | 2 | u16 | see [Topics](#topics) |
| `payload` | `len` − 18 | bytes | opaque to the log |

A record is `len + 8` bytes, so the overhead is 26 bytes. For `{"x":1}` on `location`, which
happened at 13:03:34.250 and arrived at 13:03:35 on 2024-09-01:

```text
00 00 00 19                  len = 25
34 f4 83 28                  crc32
00 06 21 0e 73 ad 26 10      event_ts  = 1725195814250000
00 06 21 0e 73 b8 97 c0      ingest_ts = 1725195815000000
00 01                        topic_id = 1 (location)
7b 22 78 22 3a 31 7d         {"x":1}
```

### Decoding

A decoder has three outcomes, and they must stay distinct: a tailing reader waits on the first
and reports the second.

```mermaid
flowchart TD
    A["bytes at a position"] --> B{"at least 8?"}
    B -- no --> I["Incomplete"]
    B -- yes --> C{"18 <= len <= maximum?"}
    C -- no --> X["Corrupt"]
    C -- yes --> D{"len more bytes present?"}
    D -- no --> I
    D -- yes --> E{"CRC matches?"}
    E -- no --> X
    E -- yes --> F["record and next position"]
```

The lower bound on `len` matters. After a power cut a file can end in a run of zero bytes. Eight
zeros read as `len = 0, crc32 = 0`, and the CRC32 of nothing is 0, so without the bound they
would pass as a valid record.

`len` isn't covered by the CRC. A damaged `len` makes the CRC run over the wrong bytes, which
almost certainly fails, and the bounds stop it from asking for gigabytes.

One case looks different at first. A `len` damaged to a larger value within the bounds, near the
end of the data, reads as Incomplete. A live reader then waits until the writer has added enough
bytes, at most 1 MiB, and the CRC fails. Recovery cuts both cases alike, and in an earlier segment
Incomplete counts as damage. A second checksum over `len` would report it at once, but isn't
worth 4 bytes on every record.

### Topics

`topic_id` is a fixed table in code. Ids are only ever added, never reused or renumbered, so an
old log stays readable.

| Id | Topic | Id | Topic |
|---|---|---|---|
| 1 | `location` | 7 | `pit` |
| 2 | `car_data` | 8 | `race_control` |
| 3 | `intervals` | 9 | `weather` |
| 4 | `position` | 10 | `drivers` |
| 5 | `laps` | 11 | `sessions` |
| 6 | `stints` | 12 | `team_radio` |

An id that isn't in the table passes the CRC check, so it is **not** corruption. Decoding is in
two layers to keep it that way. `decode_frame` checks the length and CRC, returns the raw
`topic_id` and never looks it up; recovery and index rebuilds use only this, so they step over
such a record. Turning the frame into a message raises `SchemaError`, so a reader that is older
than the log fails visibly and doesn't skip records.

## Segments

Each segment starts with an 8-byte header: the magic `PWLG`, a version byte (1) and three zero
bytes. The first record is at position 8.

The writer starts a new segment when the next record would take the current one past
`segment_bytes` (default 64 MiB) and it already holds a record. Rolling goes in this order:

1. Write the final index entries of the current segment.
2. `fsync` the segment and its indexes.
3. Create the next segment, write its header, and `fsync` the file and the directory.

So only the **last** segment can ever be torn.

Reading across segments follows from that. The reader starts in the segment whose base offset is
the last one at or below the offset it was asked for, and checks that each segment starts at the
offset after the previous one's last record. An offset before the oldest segment (retention may
have removed it) is an `InvalidQueryError`; one past the end returns nothing.

A new log is made durable the same way, under every `fsync` policy: the writer flushes segment
0's header, the session directory, and each parent in which it created a directory. Without
that, a power cut could remove the whole file, flushed records included.

## Indexes

Both indexes are sparse: one entry for roughly every 4 KiB of records, plus one for the last
record when a segment is rolled, unless it already has one. `rel` is the offset minus the
segment's base offset. From entry to entry `rel` and `position` increase, while `max_ts` may
repeat.

| File | Entry | Bytes | Used by |
|---|---|---|---|
| `.idx` | `rel` (u32), `position` (u32) | 8 | `read(offset)` |
| `.tidx` | `max_ts` (i64), `rel` (u32) | 12 | `seek(ts)` |

`read(offset)` picks the segment by file name, binary-searches its `.idx` for the last entry at
or before `offset`, then walks forward record by record. That is at most about 4 KiB of walking.

### Seeking by time

Records are stored in arrival order, and `event_ts` can go backwards: data arrives late, and
topics don't arrive in step. So the time index can't store "the `event_ts` of this record" and
binary-search it. Instead `max_ts` is the **largest `event_ts` in the log up to and including
that record**, which never decreases.

`seek(t)` returns the first offset, in log order, whose `event_ts >= t`:

```mermaid
flowchart TD
    A["seek(t)"] --> B["find the last time entry with max_ts < t"]
    B --> C{"found one?"}
    C -- yes --> D["start at the record after it"]
    C -- no --> E["start at offset 0"]
    D --> F["read forward until event_ts >= t"]
    E --> F
    F --> G["return that offset, or the end of the log"]
```

Every record up to that entry is older than `t`, so nothing is skipped. After the returned
offset a reader can still meet a few older records that arrived late; handling those is the
job of the event-time merge (P3.2).

This works well while records arrive roughly in time order. If one topic were written for the
whole race before the next, `max_ts` would reach the end after the first topic and `seek` would
scan almost everything. The recorder (P2.9) therefore merges topics by `event_ts` before
appending.

## Writing and durability

```mermaid
sequenceDiagram
    participant C as Caller
    participant W as Writer
    participant K as OS page cache
    participant D as Disk
    C->>W: append(message)
    W->>K: write(record)
    Note over K: readers can see it, a process crash can't lose it
    W-->>C: offset
    W->>K: fsync, when the policy says so
    K->>D: flush every record written since the last one
    Note over D: now it survives a power cut
```

Each record goes to the file straight away, with no buffering inside the process. What `fsync`
adds is safety from power loss and OS crashes.

| Policy | `fsync` happens | Can be lost in a power cut |
|---|---|---|
| `never` | when the OS chooses | about the last 30 s on Linux defaults, sometimes more |
| `every_n(n)` | after `n` records | fewer than `n` records |
| `interval(ms)` | on the first append after `ms` | about `ms` of records, while appends keep coming |
| `always` | after every record | nothing that `append` had returned |

One `fsync` covers every record written since the previous one (group commit). `interval` is
checked on `append`, so a caller that goes quiet calls `flush()`. P2.6 builds the policies, and
P2.10 measures them and picks the default.

If `fsync` fails, the writer stops with an error and doesn't retry: after a failed `fsync`,
Linux may have dropped the unwritten pages, so a second call can report success falsely.

Restarting without a reboot has the same trap. Those pages can still be read from the page
cache, so the records look fine, but a later `fsync` won't write them. So before appending,
recovery writes the last segment's kept bytes again, in place, and flushes them.

It also stops if a `write` fails, on a full disk for example. Appending after half a record would
bury every later record behind a bad one; stopping leaves the half record at the end, where
recovery cuts it off.

## Recovery

Recovery runs when a writer opens a log, after taking the lock. It only ever changes the last
segment's records.

```mermaid
flowchart TD
    A["take the lock"] --> B{"any segments?"}
    B -- no --> Z["create segment 0"]
    B -- yes --> C["check earlier segments' indexes, rebuild bad ones in order"]
    C --> H{"last segment's header?"}
    H -- "short or all zeros" --> I["write a new header"]
    H -- "wrong magic or version" --> R["refuse to open, change nothing"]
    H -- good --> D["decode_frame from position 8"]
    I --> D
    D --> E{"result?"}
    E -- record --> D
    E -- "end of file" --> W["write the kept bytes again, fsync"]
    E -- "incomplete or corrupt" --> F["copy the tail to a .torn file, fsync it"]
    F --> T["truncate, fsync"]
    T --> W
    W --> G["rebuild the last segment's indexes"]
    G --> J["ready to append"]
```

A crash in the middle of an append looks like this:

```mermaid
sequenceDiagram
    participant W as Writer
    participant F as Last segment
    participant N as New writer
    W->>F: record 41 (whole)
    W->>F: record 42 (first half)
    Note over W: power cut
    N->>F: decode_frame from position 8
    F-->>N: records 0 to 41 are fine
    F-->>N: record 42 is incomplete
    N->>F: save the half record to a .torn file, fsync
    N->>F: truncate after record 41, fsync
    Note over N: the next append is offset 42
```

The log can't tell a torn write from damage in the middle of the last segment, and it can't
find the next record boundary after a bad one. So it truncates at the first bad record. With
`fsync`, everything before the last flush was safe on disk, so this normally cuts only
unflushed data. A warning says how many bytes were cut. The copy goes to
`<base>.<position>.<time>.torn`, so a later recovery can't overwrite it, and both the file and
the directory are flushed before the truncate.

A bad record in an **earlier** segment is never truncated, because those were flushed before
the next one was created. Reading it raises `CorruptRecordError` with the file and position.

An index counts as bad when its size isn't a whole number of entries, its values don't
increase, or a position lies outside the segment. An earlier segment's indexes must also end with
an entry for its last record, which takes only the next segment's base offset to check.

Rebuilt indexes replace the old files with `write_atomic`. Every rebuild, of an earlier segment
or the last, starts its `max_ts` from the previous segment's final time entry, so segments are
rebuilt in ascending order. Starting from zero would let `seek` skip records.

## Readers and tailing

There is one writer, enforced with `flock` on the `lock` file, and any number of readers, in
the same process or another. Readers take no lock. They check each segment's header, and ignore
a half-written index entry.

At the end of the last segment, Incomplete means "not written yet": the reader waits and tries
again from the same position. When a segment with a higher base offset appears, the current one
may still have records the reader hasn't seen. The writer finished it before creating the next,
so the reader:

1. reads the current segment to its end once more,
2. checks that the next offset equals the new segment's base offset,
3. then moves on.

In any segment but the last, Incomplete or a failed check is damage and raises
`CorruptRecordError`.

A reader can see a record before it has been flushed. After a power cut such a record may be
gone, and its offset is used again. That is acceptable here: readers rebuild their state from
the log when they restart. Delivering only flushed records would add the `fsync` delay to every
live update.

## Interfaces

The module is `pitwall.eventlog`. P2.2 builds the codec:

```python
@dataclass(frozen=True)
class RawMessage:
    topic: Topic  # IntEnum, the table above
    payload: bytes
    event_ts: datetime  # timezone-aware
    ingest_ts: datetime  # timezone-aware


@dataclass(frozen=True)
class Frame:  # a record whose CRC passed, not yet interpreted
    topic_id: int
    payload: bytes
    event_us: int
    ingest_us: int


def encode(message: RawMessage) -> bytes: ...
def decode_frame(buffer: bytes, position: int = 0) -> tuple[Frame, int]: ...  # next position
def to_message(frame: Frame) -> RawMessage: ...
def decode(buffer: bytes, position: int = 0) -> tuple[RawMessage, int]: ...  # both steps
```

`encode` raises `ValueError` for an oversized payload, a naive timestamp, or one outside the
years 1 to 9999 in UTC, which couldn't be read back. All are caller bugs. `decode_frame` raises
`IncompleteRecordError` or `CorruptRecordError`, and `ValueError` for a negative position. `to_message` raises
`SchemaError` for an unknown topic id or a time that `datetime` can't hold. All three are
`PitwallError`s.

P2.5 builds the log on top of it:

| Call | Does |
|---|---|
| `append(message) -> offset` | adds one record |
| `flush()` | `fsync` now |
| `read(offset) -> iterator` | records from `offset` to the current end |
| `seek(ts) -> offset` | first offset with `event_ts >= ts` |
| `tail(offset) -> iterator` | like `read`, but waits for more |

## Limits and security

| Limit | Value | Why |
|---|---|---|
| payload | 1 MiB | OpenF1 rows are a few hundred bytes; bounds what a bad `len` can allocate |
| `segment_bytes` | 64 MiB, at most 4 GiB | `position` is a u32 |
| readers | hold one record at a time | memory doesn't grow with the log |

- The log never interprets a payload, and nothing is unpickled or evaluated.
- CRC32 catches accidents, not tampering: whoever can write the files can fix up the CRC.
- `flock` is Linux and macOS only. A Windows build (P11.7, optional) would need another lock.

## Size

From the cached Monza data, a `location` row is 128 bytes of JSON and a `car_data` row 167
bytes, each about 4 per second per car. For 20 cars over a two-hour recording that is about
1.1 million records, 190 MB, or three segments, at about 160 records per second. The other
topics add little. A sparse index of one entry per 4 KiB is under 1 MB.

## Codec speed

Measured in P2.2 on an i7-1165G7 with Python 3.12, one thread, for payloads of 128 and 167 bytes
(best of five runs of 200,000):

| Call | Time per record | Records per second |
|---|---|---|
| `encode` | 1.2 µs | 830,000 |
| `decode_frame` | 1.0 to 1.1 µs | 920,000 to 990,000 |
| `decode` | 2.2 to 2.4 µs | 410,000 to 450,000 |

A race arrives at about 160 records per second, so the codec is over a thousand times faster than
it needs to be. These are in-memory timings; writing and `fsync` are measured in P2.10.

## Decisions

1. **Our own log, not Kafka or SQLite.** One writer on one machine needs no broker, and
   building it is a goal of the project.
2. **Offsets count records.** A consumer's cursor stays meaningful if the format changes.
3. **Offsets aren't stored in records.** They are counted from the segment's base offset, which
   saves 8 bytes per record.
4. **Payloads stay as received bytes.** Typing happens in the decoders (P3.1), so a decoder bug
   is fixed by replaying, not by re-recording.
5. **A segment header**, so a later format can be told apart from this one.
6. **Indexes are never trusted over segments.** They are cheap to rebuild.
7. **Truncate, but keep the bytes.** An automatic restart matters during a live session, and
   `.torn` allows a look afterwards.
8. **Retention is per session (P2.7):** delete the whole directory. Retention takes the writer's
   `flock` itself and holds it until the delete is done. A writer, once it has the lock, checks
   that `lock` on disk is still the file it locked, and starts again if not.

## Open questions

- **Rows without a time.** `stints` rows have no date, and some laps have no start. The
  recorder needs a rule for their `event_ts` (P2.9).
- **Default `fsync` policy and segment size.** To be measured in P2.10.

## Who builds what

| Step | Part |
|---|---|
| P2.2 | `Topic`, `RawMessage`, `Frame`, `encode`, `decode_frame`, `decode`, the errors |
| P2.3 | segment header, writer, reader, rolling |
| P2.4 | both indexes, `seek` |
| P2.5 | the `EventLog` calls, concurrent reading |
| P2.6 | `fsync` policies, recovery, crash tests |
| P2.7 | retention |
| P2.9 | the recorder |
| P2.10 | benchmarks |
