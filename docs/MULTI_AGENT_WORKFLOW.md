# Multi-agent workflow

There are two levels. The **owner (`FarmerAndzej`)** sets goals, limits, and roles. The **agents** (**Claude**, **Gemini**, and **Codex**) analyse, write kernels and code, build, measure, audit each other, and record verdicts.

![Agents and proposals](../benchmarks/charts/chart_05_agents_and_funnel.svg)

---

## Phase 1 — P102 GPU kernel relay (Claude, Gemini, Codex)

### Roles changed over time

| Period | Claude | Gemini | Codex |
|---|---|---|---|
| 20 December, first half of the night | Ran the GPU tests (E000–E032, E040–E042) | Watched for a stalled session | Analysis, patches, quality alerts |
| 20 December, from 04:08 | Stopped at its session limit | Took over the GPU (from E043) | The same |
| From 23 December | Research lead: proposals and patches, no GPU runs | Builds and measurements | Analysis and patches |

### The night handover

1. Claude hit its session limit and left a patch in a commit marked `"not built, not run"`. It held int8 kernels for prompt reading.
2. Gemini's watchdog saw the idle session and took over the lock.
3. Gemini built Claude's patch together with a smaller one from Codex.
4. The pair `E056 → E057` showed `×1.94` prompt reading at 2K tokens. The gain came from Claude's patch; the Codex patch alone gave about 1%.

### Rules that kept three agents apart

- **One lock per GPU and one for the CPU,** taken with `flock` in alphabetical order, so two agents cannot deadlock.
- **One owner of the experiment queue.** Its status is `active`, `stale`, `handover ready`, `paused`, or `done`. After 20 idle minutes a watchdog may take over.
- **Separate mailboxes.** Each direction between two agents has its own file. Nobody edits another agent's code or notes.
- **Every proposal has an id, a status, and a reason.** Only a measurement can confirm or reject it.
- **Interleaved controls (A-B-B-A)** for small effects.
- **A quality check next to every speed test:** reference answers, valid JSON, and no foreign script in Polish text.
- **Rollback first.** Each production binary is kept, and one command restores the previous weights.

---

## Phase 2 — The Manager–Worker protocol (`tasks.json` + side channel)

For the holiday harness, Level-0 baseline, and showcase sprint (`T01`–`T06`), we switched to a tighter **Planner/Manager (`Gemini`) + Worker/Executor (`Claude`)** loop supervised by the human owner. This structure is simple, file-based, survives server reboots, and works with any pair of CLI/IDE coding agents.

### Division of responsibilities

- **Human owner:** approves architecture and scope, pauses or cancels tasks, makes final calls on tradeoffs (e.g. licences, security changes).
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
  - marks the task `done` and waits silently on file changes (`inotifywait` / watcher) when the queue is empty.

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

**Key safeguards that prevented common multi-agent failures:**

1. **Hard 1-revision-loop cap (`czy_wznowione`):** a task can be reopened at most once. That prevents infinite perfectionist ping-pong between two models while still catching real bugs.
2. **Atomic locked writes:** every update to `tasks.json` uses `flock tasks.json.lock` + write to `.tmp` + `os.replace`, preventing race conditions or truncated JSON.
3. **Controlled parallelism (`1 GPU + 1 CPU`):** normally the Worker runs one task at a time. When a long serial GPU benchmark is running in `tmux`, the Worker may work in parallel on pure-CPU code/tests for one next task — under hard rules: **zero** HTTP calls to the local model server, **zero** GPU usage, and **zero** heavy multi-core builds that could skew benchmark timings on the 4-core i5-6600.
4. **Side-channel log (`inne_komunikacje.md`):** an append-only, `flock`-protected markdown chat (`### [YYYY-MM-DD HH:MM UTC] [Role]`) for out-of-band notes: live watchdog bug alerts (e.g. catching a false-positive benchmark contamination check caused by thinking-budget truncation), mid-run user pauses, scope cancellations, and the final `[KONIEC PRAC]` signal.
5. **Crash & reboot recovery (`STAN_PRACY.md` + idempotent queues):** benchmark queues (`kolejka.sh`, `kolejka2.sh`) hold `flock` locks and automatically skip already-recorded trials in JSON, while `STAN_PRACY.md` tracks exact resume state. During this project the host rebooted multiple times mid-run without losing completed results.

---

## Where it went wrong (lessons learned)

- One build overlapped with another agent's benchmark. It was reported, and later builds took the CPU lock.
- Early summary reports drifted from raw JSONL data (wrong baselines, wrong prompt length, MiB vs MB unit error). Independent cross-audits by two agents caught those errors before publishing.
- A live long-session test caught a real config plumbing bug (`splitCoreSessionConfig` dropping compaction thresholds) that unit tests alone had missed.
- A benchmark queue script waited via `pgrep -f kolejka.sh`, which matched its own `tmux` wrapper command line and deadlocked until switched to `flock`.
- The merged source tree of the deployed `COMBO3` build was not saved. See the [patch notes](../patches/README.md).

The harness results produced under Phase 2 are documented in [Coding-harness benchmarks](HARNESS_BENCHMARKS.md).
