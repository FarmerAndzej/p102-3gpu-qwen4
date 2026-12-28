# Coding-harness benchmarks

Can a local model do real coding work, and does the tool around it matter? All runs use the same model, Qwen4-35B-A3B Q5_K_S, with no paid services. Hidden tests decide whether a task passes.

**Status:** measured 26–28 December 2026. Market tools and the final add-on have **one trial per task**, so gaps of one to three tests can be chance.

## Unmodified tools and our final add-on

Passed or best test count, then time.

| Tool | 01 clear | 04 unclear | 06 hard | 07 hard |
|---|---|---|---|---|
| Pi 1.12.0 | pass, 22 s | 1/6 tests | 19/22, 353 s | 16/20, 345 s |
| Qwen Code 0.32.0 | pass, 78 s | 2/6 | 21/22, 400 s | 19/20, 590 s |
| OpenCode 1.19.6 | pass, 55 s | 3/6 | 19/22, 290 s | 18/20, 491 s |
| Cline 4.1.30 (01 and 04: three trials) | 3/3, 85 s | 0/3, best 4/6 | 18/22, 552 s | **pass**, 828 s |
| **Our final add-on** | pass, 56 s | **pass**, 92 s, 2 questions | 19/22, 493 s | 19/20, 488 s |

- **Asking is what helped.** No unmodified tool asked about the unclear request, and all of them failed it. With our short prompt the model asked, and passed 4 of 5 earlier trials.
- **Hard tasks stay unreliable.** Single full passes happened, with stock Cline and with some of our variants, but no variant passes them consistently. Our add-on is not better than stock tools here.

The add-on was run through its engine, not inside a VS Code window.

## An earlier version of our add-on against stock Cline

This version used a long prompt and a separate reviewer. The final one replaced both.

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

## Shortening long conversations

One long chat reads seven large files, then follows an instruction from its first message. The limit was set to 44K tokens.

| | Limit broken | Limit working |
|---|---:|---:|
| Largest prompt | 93 472 tokens | 42 317 tokens |
| Input tokens in total | 1 161 319 | 523 016 |
| Time | 238 s | 244 s |

The first live run showed that our limits never reached the session, although all unit tests passed. We fixed it and added a regression test. The default limit of 128K tokens has not been reached in a live run.

## PC assistant

An OpenCode setup with read-only commands and a sandbox, against plain OpenCode.

| Task | Plain OpenCode | PC assistant |
|---|---:|---:|
| 05, diagnose a USB Wi-Fi adapter | 2/3 | 2/3 |
| 01, code fix | 2/2 | 2/2 |

It is not measurably better at solving tasks. Its purpose is isolation, and the real sandbox could not be started on the test machine. One failed plain run was cut off by our own 30-second client timeout.

## Looking at pages

A small vision model on the GTX 1050 Ti checks a screenshot. It rejected a page with a covered delivery date 4 out of 4 times and let a correct page through 4 out of 4 times. Repeats gave the same answers, so this is really two checks.
