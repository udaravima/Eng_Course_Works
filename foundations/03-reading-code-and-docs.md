# 03 — Reading Code, Manuals & Technical Specifications

> **Goal:** Learn how to enter an unfamiliar codebase, protocol spec, or hardware datasheet and extract the exact mental model you need without reading every page from start to finish.

## How to Map an Unfamiliar Codebase in 10 Minutes

Do **not** open files alphabetically and read top to bottom. Instead, read **outside-in**:

1. **Start at the boundaries:** Read `README.md`, build files (`Makefile`, `CMakeLists.txt`, `package.json`, `pyproject.toml`, `Cargo.toml`), and directory names to see the major components.
2. **Find the entry point:** Locate `main()`, the HTTP router, the event loop, or the CLI parser.
3. **Trace one real request or data packet end-to-end:** Follow a single concrete input from where it enters the system, through state changes, to where output leaves. Sketch a 5-box diagram on paper.
4. **Separate mechanism from plumbing:** Identify where the core invariants live vs. boilerplate (logging, config parsing, serialization).
5. **Read the tests:** Good unit/integration tests are executable documentation of how the code is supposed to behave.

---

## How to Read Primary Documentation

### Linux Manual Pages (`man`)
Manual pages are grouped into numbered sections:
- Section `1`: User commands (`man 1 grep`)
- Section `2`: Kernel system calls (`man 2 poll`, `man 2 open`)
- Section `3`: C library functions (`man 3 snprintf`)
- Section `5`: File formats & config files (`man 5 crontab`)
- Section `7`: Overviews & conventions (`man 7 socket`, `man 7 signal`)

When reading a `man 2`/`man 3` page, always check three sections: **SYNOPSIS** (exact types), **RETURN VALUE** (what `0`, `-1`, or `NULL` actually means), and **ERRORS** (`EINTR`, `EAGAIN`, `EPIPE`).

### Protocol Specs (RFCs)
- Start with the **Abstract**, **Terminology** (`MUST` / `SHOULD` / `MAY` per RFC 2119), **Message Format** diagrams, and **State Machine**.
- Treat edge cases (timeouts, retries, malformed frames) as first-class requirements — that is where real bugs live.

### Hardware Datasheets (for Embedded & Electronics Courses)
Never read a 400-page datasheet cover-to-cover. Extract in this order:
1. **Features & Block Diagram** (what the chip actually contains)
2. **Absolute Maximum Ratings** (what permanently destroys the chip)
3. **Recommended Operating Conditions** (voltage, temperature, clock limits)
4. **Pinout & Pin Descriptions** (power, reset, enable thresholds, active-low signals)
5. **Timing Diagrams & Register Map** (exact sequences needed in software)

---

## You Are Ready!

Head back to [**CATALOG.md**](../CATALOG.md) and pick your first course.
