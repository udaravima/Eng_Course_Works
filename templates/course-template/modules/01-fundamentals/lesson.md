# Module 01: Fundamentals

> **Prerequisites:** [Environment Setup](../../setup/README.md)
> **Estimated Reading Time:** 30–45 minutes
> **Paired Lab:** [Lab 01](../../labs/lab-01-starter/README.md)
> **Reference Blueprint:** [Hardware / System Blueprint](../../reference/hardware-blueprint.md)

---

## 1. The Problem & Stakes (Why This Exists)

*Lead with the real-world problem. What breaks, fails silently, or becomes impossible without the concept in this module? Give a concrete scenario before introducing terminology.*

---

## 2. Core Mental Model & Causal Chain

*Explain how the mechanism works from first principles. Define every new term on first use. Include a clear Mermaid or ASCII diagram showing data/control flow and never skip a link in the causal chain.*

```mermaid
flowchart LR
    Input["Input / Stimulus"] --> Mechanism["Core Mechanism"]
    Mechanism --> Output["Observable Effect"]
```

---

## 3. Worked Example

*Walk through one small, concrete example step by step with exact numbers, units, and intermediate states.*

---

## 4. Common Traps & Counterintuitive Behavior

*Call out the non-obvious pitfalls engineers actually hit: unit mismatches (ms vs. s, bits vs. bytes), silent defaults, race conditions, or boundary conditions.*

| Trap | What It Looks Like | What Actually Happens | How to Avoid It |
| :--- | :--- | :--- | :--- |
| *Example trap* | *Symptom* | *True causal mechanism* | *Concrete guardrail* |

---

> **[Hardware / Hobbyist Track]**
> *Add concrete CLI diagnostic commands, real register/pin references (linking to `../../reference/hardware-blueprint.md`), or a safe experiment a maker can run on their own machine or board.*

---

> **[Grad / Honors Extension]**
> *Add deeper theoretical analysis, formal invariants, kernel/protocol internals, complexity/performance bounds, or primary-source papers/RFCs to read here.*

---

## Next Steps

1. Test your understanding with [check-yourself.md](./check-yourself.md).
2. Apply what you learned in [Lab 01](../../labs/lab-01-starter/README.md).
