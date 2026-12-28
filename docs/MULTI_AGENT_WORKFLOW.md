# Multi-agent workflow

There are two levels. The **owner** sets goals, limits and roles. The **agents** (Claude, Codex and Gemini) analyse, write kernels, build, measure and record the verdict.

![Agents and proposals](../benchmarks/charts/chart_05_agents_and_funnel.svg)

## Roles changed over time

| Period | Claude | Gemini | Codex |
|---|---|---|---|
| 20 December, first half of the night | Ran the GPU tests (E000–E032, E040–E042) | Watched for a stalled session | Analysis, patches, quality alerts |
| 20 December, from 04:08 | Stopped at its session limit | Took over the GPU (from E043) | The same |
| From 23 December | Research lead: proposals and patches, no GPU runs | Builds and measurements | Analysis and patches |

## The night handover

1. Claude hit its session limit and left a patch in a commit marked "not built, not run". It held int8 kernels for prompt reading.
2. Gemini's watchdog saw the idle session and took over the lock.
3. Gemini built Claude's patch together with a smaller one from Codex.
4. The pair E056 → E057 showed ×1.94 prompt reading at 2K tokens. The gain came from Claude's patch; the Codex patch alone gave about 1%.

## Rules that kept three agents apart

- **One lock per GPU and one for the CPU,** taken with `flock` in alphabetical order, so two agents cannot block each other.
- **One owner of the experiment queue.** Its status is active, stale, handover ready, paused or done. After 20 idle minutes a watchdog may take over.
- **Separate mailboxes.** Each direction between two agents has its own file. Nobody edits another agent's code or notes.
- **Every proposal has an id, a status and a reason.** Only a measurement can confirm or reject it.
- **Interleaved controls (A-B-B-A)** for small effects.
- **A quality check next to every speed test:** reference answers, valid JSON, and no foreign script in Polish text.
- **Rollback first.** Each production binary is kept, and one command restores the previous weights.

## Where it went wrong

- One build overlapped with another agent's benchmark. It was reported, and later builds took the CPU lock.
- Reports drifted from the data: wrong baselines, a wrong prompt length, a unit error. A separate audit by two agents found most of them.
- The merged source tree of the deployed build was not saved. See the [patch notes](../patches/README.md).

## The December harness work

The same pattern then ran a second project. Gemini wrote tasks and accepted results, Claude executed them, and a JSON file held the status of each task. The results are in [Coding-harness benchmarks](HARNESS_BENCHMARKS.md).
