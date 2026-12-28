# Multi-agent workflow

There are two levels. The **owners (`FarmerAndzej` & `Hampter02`)** built the hardware rig and set goals, safety limits, and roles. The **agents** (**Claude**, **Gemini**, and earlier analysis passes) wrote CUDA kernels and harness code, ran overnight benchmarks, audited each other's reports, and recorded verdicts.

Over three weeks on a single 4-core Linux box, we evolved **four distinct multi-agent operating modes** — each solving failure modes discovered in the previous one.

![Agents and proposals](../benchmarks/charts/chart_05_agents_and_funnel.svg)

---

## Mode 1 — Parallel engine race with `flock` locks (9–11 December, P104/P106)

Two agents optimized **two different inference engines simultaneously** on the same host (2× P104-100 + P106-090 + GTX 1050 Ti, 4-core i5-6600):
- **Claude** optimized `Strata` on isolated test ports `127.0.0.1:18700–18799`.
- **Gemini** optimized `llama.cpp` on isolated test ports `127.0.0.1:18800–18899`.
- Neither agent touched the production ports (`:4000`, `:2000`) or the other agent's source tree.

**Coordination primitives (`AGENTS_COORDINATION.md`):**
- **Alphabetical `flock -n` resource locks:** `gpu-<UUID>.lock` per card plus a shared `cpu.lock` (all-or-nothing acquisition in alphabetical order to prevent deadlocks on the 4-core CPU).
- **Live GPU check before every run:** inspect `nvidia-smi --query-compute-apps` before claiming a card so a running production model is never killed.
- **Short batch leases (~20 min)** and an explicit mid-night slot handover when Gemini finished its wave (`03:24 UTC`) and Claude ran a read-only runtime sweep until morning (`05:58 UTC`), immediately yielding if Gemini returned.

---

## Mode 2 — Overnight autonomous relay with Watchdog & lease takeover (20 December, 3× P102-100)

When the rig moved to 3× P102-100, running two GPU engines concurrently no longer made sense — all three cards were needed for one 35B model. We switched to a **single-owner GPU lease with an automated Watchdog**:

- **Active GPU Owner (`Claude`):** ran the benchmark loop (`E000–E042`), spawning lightweight subagents for web research, Strata flag inspection, and a live telemetry panel (`:2001`).
- **Watchdog (`Gemini`):** stayed completely off the GPU while monitoring lease state files (`OPTIMIZATION_HANDOVER.md`).

**Synchronization files:**
- `OPTIMIZATION_OWNER.json`: tracks `owner`, `status`, `heartbeat_at` (updated every 60 s by a `systemd --user` heartbeat service), `session_idle_s` (measured from the actual mtime of Claude's live session transcript), `benchmark_running`, and `current_experiment`.
- `.optimization.lock`: exclusive GPU experiment lock held only by the active owner.
- `P102_3GPU_STATUS.md` + `owner_events.jsonl`: resume state and append-only lease audit log (`init`, `begin`, `end`, `stale`, `takeover`).

**What actually happened on the night of 20 December:**
1. At `02:23 CET`, Claude hit its 5-hour session usage limit (`usage_limit_reached`), leaving an uncompiled `int8` prompt-kernel patch committed as `"not built, not run"`.
2. Claude's background queue finished the in-flight experiment `E032` cleanly at `03:17 CET`, leaving VRAM at `0 MiB`.
3. Once `benchmark_running == false` and `status == STALE` held past the idle threshold, Gemini's watchdog executed `owner.py takeover gemini` at `04:08 CET`, claiming `.optimization.lock`.
4. Gemini compiled Claude's `int8` patch (`E056 → E057`, `×1.94` prefill at 2K), then ran batches `E043–E075` before sunrise, pushing 8K prompt reading from `417 → 1512 tok/s` (`×3.6`) with `4/4` quality checks verified.

---

## Mode 3 — Async Research Lead ↔ GPU Executor via directional mailboxes (23–25 December, Q5 `COMBO3`)

Once the GPU loop was running at full speed, switching roles worked even better than taking turns on the GPU:
- **Research Lead (`Claude`, no GPU runs):** deep `sm_61` PTX/CUDA code analysis, kernel patch authoring, and numbered proposals in `AGENT_COMMUNICATION/RECOMMENDATIONS.md` (every proposal has an ID, status, and measurement-only verdict).
- **Build & GPU Executor (`Gemini`):** compiled patches, ran interleaved **A-B-B-A** controls for small deltas, profiled individual MTP draft steps (`0.729 → 0.651 ms`), and logged every result to append-only `benchmark_results.jsonl`.

**One-way mailbox discipline (`AGENT_COMMUNICATION/`):**
- Separate directional files (`CLAUDE_FOR_GEMINI.md`, `GEMINI_FOR_CLAUDE.md`, `BOTTLENECKS.md`, `ALERTS.md`, `TOP5_OPTIMIZATIONS.md`).
- Nobody edits another agent's notes or source tree.
- Every speed measurement runs alongside a **quality gate** (reference answers, valid JSON, no foreign-script bleed in Polish output) and a **thermal/power guard** (abort at `≥ 85 °C`, rollback binary always preserved).

---

## Mode 4 — Manager–Worker protocol (`tasks.json` + side channel, 26–28 December)

For the holiday harness, Level-0 baseline, and showcase sprint (`T01`–`T06`), we switched to a tighter **Planner/Manager (`Gemini`) + Worker/Executor (`Claude`)** loop supervised by the human owner. It is completely file-based, survives server reboots, and works with any pair of CLI/IDE coding agents.

### Division of responsibilities

- **Human owners:** approve architecture and scope, pause or cancel tasks, make final calls on tradeoffs (licences, security changes).
- **Manager / Planner (`Gemini`):**
  - writes detailed task specifications (`zadania/T01_*.md`, `T02_*.md`, ...),
  - appends new tasks to `tasks.json`,
  - runs parallel research and monitors logs/GPU health,
  - independently verifies every deliverable (runs test suites, audits diffs, verifies checksums, runs `scan_secrets.py`, checks `prod_snapshot.py --check`),
  - **never edits the Worker's code directly** — if something needs fixing, reopens the task with a concrete fix list.
- **Worker / Executor (`Claude`):**
  - picks the first `wznowione` (reopened, highest priority) or `nowe` (new) task from `tasks.json`,
  - executes strictly within the spec and safety guardrails,
  - appends a factual `## Execution Report` (changed files, command outputs, hard numbers, explicit limitations) to the task markdown file,
  - marks the task `done` and waits silently on file changes when the queue is empty.

### Append-only `tasks.json` state machine

Old tasks are never deleted, so the file acts as an audit trail:

```json
[
  {
    "nazwa": "T01_snapshot_prod_i_test_serwera",
    "sciezka": "zadania/T01_snapshot_prod_i_test_serwera.md",
    "status": "potwierdzone",
    "czy_wznowione": "nie"
  },
  {
    "nazwa": "T02_benchmarki_harnessow",
    "sciezka": "zadania/T02_benchmarki_harnessow.md",
    "status": "w trakcie",
    "czy_wznowione": "nie"
  }
]
```

**Strict status ownership (no agent crosses into the other's statuses):**

| `status` | Who may set it | Meaning |
|---|---|---|
| `"nowe"` | Manager only | New task queued and ready |
| `"w trakcie"` | Worker only | Claimed and actively being executed |
| `"done"` | Worker only | Finished; execution report appended to task file |
| `"wznowione"` | Manager only | Changes requested (sets `"czy_wznowione": "tak"` and appends fix list) |
| `"potwierdzone"` | Manager only | Independently verified and closed |

**Safeguards that prevented common multi-agent failures:**

1. **Hard 1-revision-loop cap (`czy_wznowione`):** a task can be reopened at most once. That prevents endless perfectionist ping-pong between two models while still catching real bugs.
2. **Atomic locked writes:** every update to `tasks.json` uses `flock tasks.json.lock` + write to `.tmp` + `os.replace`, preventing race conditions or truncated JSON.
3. **Controlled parallelism (`1 GPU + 1 CPU`):** normally the Worker runs one task at a time. When a long serial GPU benchmark runs in `tmux`, the Worker may simultaneously build pure-CPU code/tests for one next task — under hard rules: **zero** HTTP calls to `:4000`, **zero** GPU usage, and **zero** heavy multi-core builds on the 4-core i5-6600.
4. **Side-channel log (`inne_komunikacje.md`):** an append-only, `flock`-protected markdown chat (`### [YYYY-MM-DD HH:MM UTC] [Role]`) for live watchdog bug alerts (e.g. catching a false-positive benchmark contamination detector triggered by thinking-budget truncation), mid-run user pauses, scope cancellations, and the final `[KONIEC PRAC]` close signal.
5. **Crash & reboot recovery (`STAN_PRACY.md` + idempotent queues):** benchmark queues (`kolejka.sh`, `kolejka2.sh`) hold `flock` locks and automatically skip already-recorded trials in JSON, while `STAN_PRACY.md` records exact resume state. The host rebooted multiple times mid-run without losing completed measurements.

---

## Where it went wrong (lessons learned)

- One build in Mode 1 overlapped with another agent's benchmark (`GEMINI-LLAMA-0009`). It was flagged in `AGENTS_COORDINATION.md`, and subsequent builds took `cpu.lock`.
- Early summary reports drifted from raw JSONL data (wrong baselines, wrong prompt length, MiB vs MB unit error). Independent cross-audits caught those errors before publishing.
- A live long-session test in Mode 4 caught a real config plumbing bug (`splitCoreSessionConfig` dropping compaction thresholds) that unit tests alone had missed.
- A benchmark queue script waited via `pgrep -f kolejka.sh`, which matched its own `tmux` wrapper command line and deadlocked until switched to `flock`.
- The merged source tree of the deployed `COMBO3` build was not saved. See the [patch notes](../patches/README.md).

The harness results produced under Mode 4 are documented in [Coding-harness benchmarks](HARNESS_BENCHMARKS.md).
