# Benchmark data

| File in `data/` | Contents |
|---|---|
| `experiments.jsonl` | 383 summary rows for 382 experiment ids |
| `charted_runs.jsonl` | Every single run of the main experiments named in the documents |
| `counts.json` | Number of ids and runs, and which agent ran them |
| `curated.json` | The few values that exist only in reports, each with its source |
| `results_z0.jsonl` | Stock engines against COMBO3 (**not measured yet**) |
| `conv_cache_test.json` | Returning to a conversation after a side task (**not measured yet**) |

Each row keeps `source_line`, its line in the original log. Paths, card ids, environment variables and engine output were removed. Experiment names are the agents' own notes, partly in Polish.

## Tests

| Test | Prompt |
|---|---|
| S | Four short prompts: Polish text, code, maths, JSON |
| A / B / C / D | About 650 / 2130 / 8300 / 17 400 tokens |
| L32 / L64 / L128 | 37 351 / 76 505 / 152 604 tokens |

## Reading the numbers

- **Suites repeat S a different number of times:** `quick` and `full` 12, `decode` 20, `long` and `pf` 4.
- **`sampling` is missing in the oldest rows.** Those runs were greedy.
- **Acceptance** is the share of drafted tokens the model kept. When it is high by luck, tok/s is too.
- **E079** is invalid, and **E233** ran with a profiler. Use neither for speed.
