# Cookbook — See It With Your Own Eyes

Short commands for the terminal. They read, or start harmless little programs that end by themselves. Tested on Linux; the notes say what is different on macOS.

---

## 1. A Limit of 1 Second That Takes 5

```bash
time x=$(timeout 1 sh -c "sleep 5 & echo hi")                  # 5 s: sleep holds the pipe
time x=$(timeout 1 sh -c "sleep 5 > /dev/null & echo hi")      # 0 s: sleep has another output
time x=$(timeout 1 sh -c "sleep 5 & echo hi; sleep 9")         # 1 s: see below
```

The third line is the interesting one. Here `sh` is still alive when the time is over, so `timeout` acts, and it sends its signal to the *whole process group*. That also ends the `sleep` in the background. In the first line `sh` had already ended, and `timeout` had nothing to do any more.

macOS has no `timeout`. `brew install coreutils` brings it as `gtimeout`.

---

## 2. Who Holds the Pipe?

Start this in the folder of [Lab 01](../labs/lab-01-ask-without-freezing/README.md), and use the next commands within 5 seconds, in a second terminal:

```bash
python3 fake_quota.py stuck report | cat
```

```bash
ps -e -o pid,ppid,pgid,stat,args | grep '[f]ake_quota'
for pid in $(pgrep -f fake_quota.py); do echo "$pid $(readlink /proc/$pid/fd/1)"; done
```

**You should see:** two processes with the same number in the column `PGID` (the group), and the same `pipe:[…]` for both. That is the copy that the helper has inherited.

macOS has no `/proc`. Use `lsof -p <pid>` and look for the lines with `PIPE`.

---

## 3. Make a Zombie

```bash
python3 -c "import subprocess, time; subprocess.Popen(['true']); time.sleep(5)" &
sleep 1; ps -e -o pid,ppid,stat,args | grep 'true.*[d]efunct'
```

**You should see** a line with `Z` and `<defunct>`. `true` ended long ago, but the Python program hasn't collected it. After 5 seconds the parent ends too, and the zombie disappears.

---

## 4. How Much Fits Into a Pipe?

```bash
python3 - <<'END'
import os
r, w = os.pipe()
os.set_blocking(w, False)
n = 0
try:
    while True:
        n += os.write(w, b"x" * 1024)
except BlockingIOError:
    print(n, "bytes fit into the pipe")
END
```

A program that writes more than this into a pipe that nobody reads stops there and waits, perhaps for ever.

---

## 5. A Pattern to Take Away

The complete function is `ask()` in the [solution of Lab 01](../labs/lab-01-ask-without-freezing/solution/ask.py), about 80 lines with comments. If you need it in a small script without an event loop, and the tool leaves no helpers behind, this is enough:

```python
import subprocess
try:
    done = subprocess.run(["git", "--version"], stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=5)
    print(done.stdout if done.returncode == 0 else "unknown")
except (subprocess.TimeoutExpired, OSError):
    print("unknown")
```
