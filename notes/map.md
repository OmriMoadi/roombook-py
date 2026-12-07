# roombook — code map

A map of the repo: the folder tree, what each module does, the path of `roombook book` from the
command line to `data/bookings.json`, and where the code disagrees with
`docs/specs/0000-booking-rules.md`.

Line references were checked against commit `6216fac`. If the code changes, they will drift.

## Folder tree

```
roombook-py/
├── src/roombook/          application code (see "Modules")
│   ├── __init__.py
│   ├── models.py
│   ├── rules.py
│   ├── service.py
│   ├── store.py
│   └── cli.py
├── tests/                 pytest
│   ├── conftest.py          shared fixtures and dates (SUNDAY, FRIDAY, SATURDAY, ...)
│   ├── test_rules.py        tests for the rule functions
│   └── test_service.py      tests for BookingService, JsonStore and the CLI
├── data/                  the "database"; don't edit by hand
│   ├── rooms.json           the 8 rooms (R101–R302)
│   └── bookings.json        all bookings, including cancelled ones
├── docs/
│   ├── specs/0000-booking-rules.md   approved spec for rules R1–R5
│   ├── adr/0001-json-file-storage.md why data lives in JSON files
│   ├── issues/001-back-to-back.md    workshop bug: back-to-back bookings rejected
│   ├── issues/002-friday-hours.md    workshop bug: Friday hours
│   ├── arena/                        core-rules.md, tunable-rules.md (workshop material)
│   └── architecture-{light,dark}.png layer diagram used in README
├── checkpoints/           catch-up patches (s2-fix.patch, s2-fast-track.patch) and apply.sh
├── notes/                 team notes (about-us.md, this file)
├── .github/workflows/ci.yml   CI
├── pyproject.toml         package config; `roombook` command → roombook.cli:main
└── setup-report.txt       workshop setup report
```

## Modules

Each layer only calls the one below it: **CLI → BookingService → rules and store**.

| File | Role | Main contents |
|---|---|---|
| `src/roombook/__init__.py` | Package entry point. Re-exports the public API and sets `__version__ = "0.1.0"`. | `Booking`, `Room`, `overlaps`, `validate_booking`, `BookingError`, `BookingService` |
| `src/roombook/models.py` | Data types. | `Room` (frozen dataclass, `models.py:10`); `Booking` (`models.py:19`) with the properties `day` (`:29`) and `minutes` (`:33`), and `to_dict` (`:36`) / `from_dict` (`:48`) for JSON |
| `src/roombook/rules.py` | Rules R1–R5 as pure functions. They don't read files or keep state. | Constants (`:10-22`), `opening_hours` (`:25`), `overlaps` (`:32`), `_on_slot` (`:37`), `validate_booking` (`:41`) |
| `src/roombook/service.py` | Application behaviour. Receives a store when it's created. | `BookingError` (`:12`), `UnknownRoom` (`:18`), `BookingService` (`:22`): `rooms` (`:27`), `room` (`:30`), `create_booking` (`:37`), `cancel_booking` (`:62`), `list_bookings` (`:71`), `free_slots` (`:81`) |
| `src/roombook/store.py` | Storage. Two versions with the same methods: `load_rooms`, `load_bookings`, `save_bookings`. | `MemoryStore` (`:11`, for tests); `JsonStore` (`:26`, reads and writes `data/*.json`) |
| `src/roombook/cli.py` | The `roombook` command. Only reads arguments and prints results. | `MESSAGES` (`:12-19`, error code → readable text), `build_parser` (`:22`), `main` (`:50`) |

### Constants in `rules.py`

| Name | Value | Line |
|---|---|---|
| `SLOT_MINUTES` | `30` | `rules.py:10` |
| `MIN_MINUTES` | `30` | `rules.py:11` |
| `MAX_MINUTES` | `180` | `rules.py:12` |
| `DAILY_LIMIT` | `2` | `rules.py:13` |
| `OUTSIDE_HOURS` | `"OUTSIDE_HOURS"` | `rules.py:15` |
| `BAD_LENGTH` | `"BAD_LENGTH"` | `rules.py:16` |
| `NOT_ON_SLOT` | `"NOT_ON_SLOT"` | `rules.py:17` |
| `OVERLAP` | `"OVERLAP"` | `rules.py:18` |
| `DAILY_LIMIT_REACHED` | `"DAILY_LIMIT"` | `rules.py:19` |
| `OVER_CAPACITY` | `"OVER_CAPACITY"` | `rules.py:20` |
| `SATURDAY` | `5` (`date.weekday()`, Monday = 0) | `rules.py:22` |

The Python name `DAILY_LIMIT_REACHED` holds the error code `"DAILY_LIMIT"`. `DAILY_LIMIT` is the
number 2. The two are easy to mix up.

## Flow: `roombook book` → saved booking

Example: `roombook book --room R101 --student 315000111 --start 2026-12-06T12:00 --end 2026-12-06T13:00 --group 3`

### 1. Entry point
- `pyproject.toml:12`: `roombook = "roombook.cli:main"`, so the shell runs `main()`.
- Running `python -m roombook.cli` goes through `cli.py:85-86` instead.

### 2. CLI (`cli.py`)
1. `main()`, `cli.py:50`.
2. `cli.py:51`: `build_parser().parse_args(argv)`. `build_parser` is at `cli.py:22-47`, and the
   `book` subcommand is set up at `cli.py:38-43` (`--group` is converted to `int`).
3. `cli.py:52`: `BookingService(JsonStore(args.data))`. `JsonStore.__init__` (`store.py:27-30`)
   only works out the file paths. Nothing is read yet.
4. `cli.py:64-71`: the `book` branch converts `--start` and `--end` with `datetime.fromisoformat`
   and calls `svc.create_booking(...)`.

### 3. Service (`service.py`, `create_booking` at line 37)
1. `service.py:45`: `self.room(room_id)` (`:30`) calls `self.rooms()` (`:27-28`), which calls
   `JsonStore.load_rooms()` (`store.py:32-34`) and reads `rooms.json`. If no room has that id,
   `UnknownRoom` is raised (`service.py:34`).
2. `service.py:46`: `JsonStore.load_bookings()` (`store.py:36-40`) reads `bookings.json` (or
   returns `[]` if the file is missing) and builds each booking with `Booking.from_dict`
   (`models.py:48`).
3. `service.py:47-54`: builds the new `Booking`, with `id = uuid.uuid4().hex[:8]`.
4. `service.py:55`: `validate_booking(booking, room, existing, group_size)` (section 4).
5. `service.py:56-57`: if there are any errors, raises `BookingError(errors)`.
6. `service.py:58-59`: otherwise appends the booking and calls `self.store.save_bookings(existing)`.
7. `service.py:60`: returns the booking.

### 4. Rules (`rules.py`, `validate_booking` at line 41)
The checks run in this order. Every failing check adds its code, so all errors come back together
(`rules.py:85`).

| Step | Lines | Check | Error code constant |
|---|---|---|---|
| R1 | `rules.py:52-59` | `opening_hours()` (`:25-29`), same day, within opening hours | `OUTSIDE_HOURS` |
| R2 | `rules.py:62-63` | end after start and `MIN_MINUTES <= minutes <= MAX_MINUTES` (uses `Booking.minutes`, `models.py:33`) | `BAD_LENGTH` |
| R2 | `rules.py:64-65` | `_on_slot()` (`:37-38`) on start and end | `NOT_ON_SLOT` |
| — | `rules.py:67` | drop cancelled bookings (and the booking itself, by id) | — |
| R3 | `rules.py:70-74` | `overlaps()` (`:32-34`) against active bookings in the same room | `OVERLAP` |
| R4 | `rules.py:77-79` | the student already has `>= DAILY_LIMIT` active bookings that day (uses `Booking.day`, `models.py:29`) | `DAILY_LIMIT_REACHED` |
| R5 | `rules.py:82-83` | `size > room.capacity` | `OVER_CAPACITY` |

### 5. Saving (`store.py`, `JsonStore.save_bookings` at line 42)
1. `store.py:43`: creates `data/` if it doesn't exist.
2. `store.py:44`: calls `Booking.to_dict()` (`models.py:36`) on every booking.
3. `store.py:45-46`: `json.dumps(..., ensure_ascii=False, indent=2)` and overwrites all of
   `bookings.json`.

### 6. Back in the CLI
- Success: `cli.py:72` prints `Booked: <id> | <room> | <dd/mm HH:MM>-<HH:MM>`. `main` returns `0`
  (`cli.py:82`).
- `BookingError`: `cli.py:75-78` prints one line per code to stderr, using `MESSAGES`, and returns `2`.
- `UnknownRoom`: `cli.py:79-81` prints `no such room: ...` to stderr and returns `2`.

### Call order

```
main (cli.py:50)
  → build_parser (cli.py:22) → parse_args
  → JsonStore() (store.py:27) → BookingService() (service.py:23)
  → create_booking (service.py:37)
      → room (service.py:30) → rooms (:27) → JsonStore.load_rooms (store.py:32)   reads rooms.json
      → JsonStore.load_bookings (store.py:36) → Booking.from_dict (models.py:48)  reads bookings.json
      → Booking(...)
      → validate_booking (rules.py:41) → opening_hours (:25), _on_slot (:37), overlaps (:32)
      → JsonStore.save_bookings (store.py:42) → Booking.to_dict (models.py:36)    writes bookings.json
  → print (cli.py:72)
```

### Things to know about this path
- **No locking.** The program reads the whole file, changes it in memory and writes all of it back.
  If two `book` commands run at once, one booking can be lost.
- **Badly formatted dates crash.** A value like `--start 12:00` raises `ValueError` at
  `cli.py:68-69`. Nothing catches it, so you get a Python traceback instead of an error message.
- **Group size is passed twice.** `create_booking` passes it both inside the `Booking` and as the
  `group_size` argument (`service.py:55`). It's the same value, so this is only redundant.

## Spec vs. code

### Where each rule is implemented

| Rule | Spec | Code | Matches spec? |
|---|---|---|---|
| R1, opening hours | Sun–Thu 08:00–22:00, **Fri 08:00–14:00**, Saturday closed, start and end on the same day | `opening_hours` `rules.py:25-29`; check `rules.py:52-59` | ❌ Friday is wrong |
| R2, length and slots | 30 min to 3 h, start and end on :00 or :30 | `rules.py:62-65`, `_on_slot` `rules.py:37-38`, `MIN_MINUTES`/`MAX_MINUTES`/`SLOT_MINUTES` `rules.py:10-12` | ✅ |
| R3, no overlap | No overlap in the same room, **back-to-back allowed** | `overlaps` `rules.py:32-34`; check `rules.py:70-74` | ❌ Back-to-back is rejected |
| R4, daily limit | Up to 2 active bookings per student per day, across all rooms | `rules.py:77-79`, `DAILY_LIMIT` `rules.py:13` | ✅ |
| R5, capacity | Group size ≤ room capacity | `rules.py:82-83` | ✅ |
| Cancelled bookings don't count | applies to every rule | `rules.py:67`, before R3 and R4. R1, R2 and R5 only look at the new booking. | ✅ |

The rules are also used outside `create_booking`: `free_slots` calls `opening_hours` at
`service.py:84` and `validate_booking` at `service.py:95`, keeping slots where the result has no
`OVERLAP` (`service.py:96`).

### Mismatch 1: R1, Friday is treated like a weekday (issue 002)

`rules.py:27-29`:

```python
if day.weekday() == SATURDAY:
    return None
return (time(8, 0), time(22, 0))
```

Friday gets 08:00–22:00 instead of 08:00–14:00.
- The spec example "Friday 13:30–14:30 → `OUTSIDE_HOURS`" fails: the booking is accepted.
- `free_slots` offers Friday afternoon and evening slots.

### Mismatch 2: R3, back-to-back bookings count as overlapping (issue 001)

`rules.py:34`:

```python
return a_start <= b_end and b_start <= a_end
```

The comparison should be strict (`<`). With `<=`, 10:00–11:00 and 11:00–12:00 share the moment
11:00 and count as an overlap.
- The spec example "room 101 taken 10:00–11:00, booking 11:00–12:00 succeeds" fails with `OVERLAP`.
- `free_slots` hides slots that start right when a booking ends, or end right when one starts.

### Why CI doesn't catch them
- `test_friday_morning_is_open` (`tests/test_rules.py:42`) only checks Friday 09:00–10:00.
- The `overlaps` tests (`tests/test_rules.py:14`, `:18`, `:22`) cover partial overlap, a gap and
  containment, but not touching edges.

`checkpoints/s2-fast-track.patch` adds a test that fails because of the Friday bug, and
`checkpoints/s2-fix.patch` adds the back-to-back test together with the `<` fix.

### Not in the spec (not mismatches)
- The code doesn't check that group size is positive, so `--group 0` and negative values are
  accepted. The spec doesn't set a minimum.
- The data matches the spec examples: `data/rooms.json` has 8 rooms and `R102` has capacity 2.
  The spec says "room 101" and "room 102"; the code uses the ids `R101` and `R102`.
