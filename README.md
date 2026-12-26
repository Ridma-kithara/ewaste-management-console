# Automated E-Waste Management System (Console)

**Green Lantern Corps Recyclers - Automated E-Waste Management System (AEWMS)** is a
Python console application that records e-waste items, tracks storage capacity and
recycling status, flags long-stored hazardous waste, calculates customer recycling
bills and writes summary reports. It was originally written as an individual
Fundamentals of Programming coursework assignment and uses only the Python standard
library.

> **Published as a Public GitHub repository:**
> https://github.com/Ridma-kithara/ewaste-management-console
> Published with the owner's explicit approval. This repository contains only the
> program, sample data/report and tests; assessment briefs, student-ID documents
> and marking material are not included. The code is released under the MIT
> License (see `LICENSE`).

The original assignment described a fictional recycling client called "Green
Lantern Corps Recyclers"; that name remains in the console banner, report text and
module docstring. No logos, artwork or other third-party assets are included, and
this project is not affiliated with or endorsed by any comics publisher or
recycling company.

## Features

- Add e-waste items with an auto-generated ID (`WST` + 4 digits), device name,
  category (Recyclable / Hazardous / Non-Recyclable), weight and fee per kg.
- List all stored items.
- Update an item's weight, with capacity re-validation.
- Delete an item.
- Mark an item as recycled.
- Search by item ID or exact device name (case-insensitive).
- Sort items by weight (descending) or category.
- Calculate a recycling bill for one or more items, with a 5% discount when total
  selected weight is over 50 kg.
- Show storage usage against the 1000 kg limit with >= 80% warning and full status.
- Hazard alerts for Hazardous items stored for more than 30 days.
- Save/load data as JSON (saved automatically on exit) and write a text report.

## Requirements

- Python 3.8 or newer (tested with Python 3.10.13 on Windows).
- No third-party packages.

## Run

```bash
python main.py
```

The program reads and writes `ewaste_data.json` and `ewaste_report.txt` in the
current working directory. The repository includes the original sample data file
(two sample items); delete or edit it to start with an empty register.

Menu options: `1` add, `2` display, `3` update, `4` delete, `5` mark recycled,
`6` search, `7` sort, `8` calculate fee, `9` storage status, `10` hazard alerts,
`11` generate report, `12` save and exit.

## Tests

The standard-library `unittest` suite exercises persistence and error handling,
validation in add/update, storage limits, delete/recycle/search/sort, billing and
discount rules, hazard alerts, report generation and the main menu loop.

```bash
python -m unittest -v test_main.py
python -m py_compile main.py test_main.py
```

Result at audit time (Python 3.10.13, 2026-12-25): **33 tests passed**,
`py_compile` passed, and a scripted CLI smoke run (`12` to exit) completed.

## Project Structure

```
LICENSE            MIT License
main.py            Console application and all business logic
test_main.py       Unit tests (unittest)
ewaste_data.json   Sample/source data file
ewaste_report.txt  Sample report output
```

## Licence

MIT License — see `LICENSE`. The project uses only the Python standard library,
so there are no third-party dependencies to license. The `main.py` module
docstring, the `test_main.py` suite, the README and the sample data are the
owner's own work.

## Audit Fixes

The original single-file assessment implementation was preserved and corrected in
place:

- Removed the unconditional `main()` call at import time so the module can be
  tested without side effects; it now runs under `if __name__ == "__main__"`.
- Rejected empty device names and non-finite weights/fees; checks storage capacity
  on weight updates as well as adds (previously an update could exceed the limit).
- Fixed corrupt or non-list JSON loading so stale in-memory data is not left
  behind.
- Changed delete to remove by index safely, trimmed search/input values, and made
  search by device name case-insensitive with surrounding whitespace ignored.
- Made the "add another item" prompt accept only `Y`/`N`, handled an empty
  selection without printing an all-zero bill, and fixed the hazard age
  calculation to compare dates rather than a date with a date-time.
- Replaced generic not-found/storage exceptions with `ValueError` so messages are
  reported consistently as validation errors.
- Explicit UTF-8 file encoding and named file constants.

## Known Limitations

- Storage usage counts every item in the register, including items marked as
  Recycled, matching the original assignment behaviour.
- A bill can include the same item more than once; discount is based on the
  summed weight of the selected entries.
- Only weight can be updated; category, fee per kg and device name are not editable.
- The program assumes a single local user; there is no authentication, database or
  concurrency protection.
- JSON data is trusted after loading; malformed entries inside a valid list are
  not individually validated.
- Currency is not labelled in outputs.