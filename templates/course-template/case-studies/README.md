# Real-World Case Studies ("Break & Fix")

Each case study in this folder is distilled from a real engineering incident or debugging session (sanitized for open educational use). Reading why real systems break — and how telemetry revealed the true root cause — builds stronger engineering intuition than textbook examples alone.

## Case Study Template

When adding a new case study (`cs-01-<short-name>.md`), include these six sections:

1. **Context & Setup:** What the system was trying to do (minimal diagram).
2. **The Symptom:** What failed visibly (exact error, hang, or wrong output).
3. **The Misleading Clue:** What *looked* like the cause at first glance (and why it was wrong).
4. **Telemetry & Ground Truth:** The exact counters, logs, traces, or measurements that exposed the real mechanism.
5. **Root Cause & Fix:** The complete causal chain and the minimal, principled fix.
6. **Try It Yourself:** A small reproducible command or lab exercise where students can trigger the same failure class and verify the fix.
