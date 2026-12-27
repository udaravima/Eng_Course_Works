# Blueprint — Processes, Pipes and Time Limits

This course has no hardware. This page collects the exact facts behind [Module 01](../modules/01-asking-another-program/lesson.md), so that the lesson can stay short.

---

## 1. The Life of a Child Process

| Step | Call (Linux, macOS) | In Python | What goes wrong without it |
| :--- | :--- | :--- | :--- |
| Make a pipe | `pipe()` | `os.pipe()`, or `stdout=PIPE` | — |
| Start | `fork()` + `exec()` | `asyncio.create_subprocess_exec` | — |
| Close your copy of the writing end | `close()` | `os.close(write_end)`; `PIPE` does it for you | The output never seems to end |
| Own session and group | `setsid()` | `start_new_session=True` | Helpers don't get the signal |
| Ask it to end | `killpg(group, SIGTERM)` | `os.killpg` | It can't tidy up |
| Force it to end | `killpg(group, SIGKILL)` | `os.killpg` | It goes on if it ignores `TERM` |
| Collect | `waitpid()` | `wait()` | A zombie stays |

A `0` as an exit code means success. In Python, a negative `returncode` means that a signal ended the process: `-15` is `TERM`, `-9` is `KILL`.

---

## 2. When Does Each Call Return?

| Call | Returns when |
| :--- | :--- |
| `readline()` | a whole line is there, or the output ends |
| `read()` | **every** copy of the writing end is closed |
| `communicate()` | the output has ended **and** the child has ended |
| `Popen.wait()` | the child has ended |
| `asyncio` child `.wait()`, Python 3.9 | the child has ended |
| `asyncio` child `.wait()`, Python 3.11 to 3.14 | the child has ended **and** the pipes that `asyncio` made are closed at the other end |

### Measured

A tool leaves a helper that holds the pipe for 6 seconds. The limit is 2 seconds. Linux, one run for each cell.

| Way of asking | Python 3.11 | 3.12 | 3.13 | 3.14 |
| :--- | :--- | :--- | :--- | :--- |
| `run(timeout=2)`, the answer comes at once | 2.0 s, error | 2.0 s, error | 2.0 s, error | 2.0 s, error |
| `run(timeout=2)`, no answer | 2.0 s | 2.0 s | 2.0 s | 2.0 s |
| Kill timer and `read()`, no answer | 6.0 s | 6.0 s | 6.0 s | 6.0 s |
| `communicate(2)`, `kill()`, `communicate()`, no answer | 6.0 s | 6.0 s | 6.0 s | 6.0 s |
| `asyncio` `readline()` and `wait()`, the answer comes at once | 6.0 s | 6.1 s | 6.1 s | 6.0 s |
| `asyncio` `readline()`, `kill()`, `wait()`, no answer | 6.0 s | 6.0 s | 6.0 s | 6.0 s |

---

## 3. Numbers Worth Knowing

| What | Value |
| :--- | :--- |
| Size of a pipe on Linux | Usually 65,536 bytes (64 KB). If one user has very many pipes open, a new one gets only 8,192 bytes. We measured exactly this on a busy computer |
| Longest line of an `asyncio.StreamReader` | 64 KB by default; `readline()` raises `ValueError` above that |
| `TERM` / `KILL` | Signals 15 and 9 |
| Exit code of the shell command `timeout` when the time is over | 124 |

---

## 4. Linux, macOS and Windows

| | Linux | macOS | Windows |
| :--- | :--- | :--- | :--- |
| Process groups, `os.killpg` | Yes | Yes. `PermissionError` is possible if only ended processes are left | **No** |
| A polite end (`TERM`) | Yes | Yes | No. `terminate()` and `kill()` are the same, and both are the hard way |
| End a whole family | `killpg`; safest: a control group | `killpg` | `taskkill /T /F /PID …`; safest: a job object |
| Zombies | Yes | Yes | No. An ended process goes when the last handle to it is closed |
| `connect_read_pipe` with `os.pipe()` | Yes | Yes | No. It needs a special kind of pipe there |
| `subprocess.run(timeout=…)` with a helper that holds the pipe | Keeps the limit | Keeps the limit, by the same code | Python calls `communicate()` again after the kill, so it may wait for the helper |

**Tested:** only Linux. The columns for macOS and Windows come from the documentation and the source code of Python.

---

## 5. What the Symptom Tells You

| Symptom | First suspect |
| :--- | :--- |
| The window freezes and comes back after exactly the time limit | A blocking call in the event loop |
| The window freezes for longer than the time limit | A helper holds the pipe |
| The tool stops in the middle of a long output | Nobody reads one of its pipes, and it is full |
| It works in the terminal and hangs from your program | The tool waits for input. Close it: `stdin=DEVNULL` |
| More and more `<defunct>` lines in the process list | Nobody collects the children |
| The screen shows 0 after an update of the tool | A default value hides a change of the format |
