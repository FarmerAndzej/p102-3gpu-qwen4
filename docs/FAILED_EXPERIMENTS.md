# Failed experiments

Of 17 written proposals, 3 were confirmed, 10 rejected and 4 are still open.

## The record that was not real: E079

A new kernel that paired two sub-rows gave 114.7 tok/s, the best number of that week. The quality check failed: all four reference answers had changed, and the text repeated itself. The cause was an indexing error. This weight format uses a step of 2, the code assumed 1, and half of the entries were skipped.

The agents withdrew the result the same day, fixed the kernel and measured it again in an interleaved test. The correct version was **2.3% slower** and was dropped. E079 appears in no chart here, but it stays in the data file.

## Rejected ideas

| Idea | Result | Evidence |
|---|---|---|
| Two decode windows in flight | 85.8 and 80.0 against 101.2 tok/s; acceptance fell | E133, E134 against E130 |
| Fixed draft length of 4 or 5 | 91.8 and 90.5 against 97.2 tok/s; other draft flags changed too | E128, E129 against E093 |
| Layer-major prompt mode on Q5 | 31% slower at 8K tokens | CL-001 |
| CPU share of prompt work | No effect in three series | CL-008 |
| One layer computed on three cards at once | Waiting between cards cost too much | CL-015 |
| Token embeddings in VRAM | Illegal memory access in the drafter | E189, E190 |
| Smaller KV format `k8v4` | Slower (106.9 against 111.8) and 3 of 4 answers changed | E053 |
| Asynchronous verify launch with overlap | Deadlock, 0 of 17 requests finished | E052 |
| 1024-token chunks before the new split | 2K prompt reading fell from 555 to 415 tok/s | E055 |
| Arithmetic sign masks instead of a table | 2.5% slower on the mean | E078 against E081 |
| Another drafter, DFlash2 | Slower in both pairs; one more flag differed | E260/E275, E279/E277 |
| Cost-based draft length switched off | 103.5 against 119.0 tok/s | E371 against E370 |

## What we learned

- **Check the text, not only the speed.** E079 was fast because it skipped work.
- **A good setting can turn bad.** Layer-major mode helped on the old server and hurt on the new one.
- **Repeat the control.** Identical GSQ setups ranged from 110.2 to 113.3 tok/s, so a 2% gain without a pair is noise.
- **Do not trust automatic verdicts.** The benchmark script marked E069 and E387 as "reject" although both were adopted.
