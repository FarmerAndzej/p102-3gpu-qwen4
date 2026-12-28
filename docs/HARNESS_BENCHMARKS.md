# Coding-harness benchmarks

Can a local model do real coding work, and does the tool around it matter? All runs use the same model, Qwen4-35B-A3B Q5_K_S, with no paid services. Hidden tests decide whether a task passes.

**Status:** the first two sections are final. The comparison of market tools and the PC assistant is still being measured.

## Our VS Code add-on against stock Cline

Three trials per task. Time is the median.

| Task | Stock Cline | Ours |
|---|---:|---:|
| 01, clear request | 3/3, 85 s | 3/3, 116 s |
| 02, clear request | 3/3, 339 s | 3/3, 424 s |
| 03, clear request | 3/3, 136 s | 3/3, 223 s |
| 04, unclear request | 0/3, 108 s | 1/3, 213 s |

- **Unclear requests got better.** Stock Cline asked nothing in all three trials of task 04. Ours asked 2 or 3 questions each time. The rule was tuned on this task, so we checked it on a new one: stock asked 0, 0 and 0 questions, ours 1, 3 and 2.
- **Clear requests got slower,** by 25–64%, with no gain in quality.

## Do checking loops help?

Two hard tasks, three trials each. Every loop started from the same first solution.

| Loop | Fully passed | Tests passed | Extra time |
|---|---:|---:|---:|
| None | 0/6 | 111/126 | – |
| Run the project's tests | 0/6 | 111/126 | 0 s |
| Tests and a self-check in the same chat | 0/6 | 113/126 | 130 s |
| Separate reviewer, thinking off | 0/6 | 111/126 | 37 s |
| Separate reviewer, thinking on | 1/6 | 114/126 | 267 s |

- The reviewer without thinking said PASS six times out of six. All six solutions had bugs.
- A separate reviewer pushes the main conversation out of the engine's cache. The first token after it took 38.6 s, against 0.2 s in the same chat.

## Does the prompt style matter?

| Style | Fully passed | Time for all three tasks |
|---|---:|---:|
| Short, 677 characters | 5/15 | 930 s |
| Compact, 1289 characters | 0/9 | 1135 s |
| Long, with roles, 4380 characters | 3/15 | 1178 s |

The gap between 5/15 and 3/15 can be chance. The time difference is the stronger reason to choose the short prompt.

**Our default is therefore the short prompt plus the project's tests.** The self-check and the separate reviewer stay available for important work.
