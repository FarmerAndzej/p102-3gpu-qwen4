# A 35B model on three retired mining cards

Qwen4-35B-A3B runs at home on three NVIDIA P102-100 cards: Pascal, no tensor cores, 10 GB each, 0.8 GB/s per PCIe link.
AI agents wrote the CUDA kernels for them and measured the results. A person set the goals and the rules.

**What runs today:** Q5_K_S weights and a build called COMBO3.

| Measured on the deployed build | Result | Evidence |
|---|---|---|
| Decode, short prompts, greedy | 114 tok/s median, 113 mean | E387, n=12 |
| Decode, short prompts, production sampling | 109 tok/s median, 111 mean | E389, n=20 |
| Decode with a 153K-token prompt | 86 tok/s | E388, one run |
| Context limit | 262 144 tokens configured; the longest prompt we measured has 152 604 | E388 |

**Against stock engines,** measured in one session on the same cards and original Q5 weights (greedy, short prompts, n=12):

| Engine | Decode, median | Reading a 2.1K-token prompt | First token of that prompt |
|---|---:|---:|---:|
| Stock llama.cpp b13269 | 44.7 tok/s | **907 tok/s** | **3.2 s** |
| Stock Strata 0.1.77 | 63.3 tok/s | 249 tok/s | 8.6 s |
| COMBO3 | **109.8 tok/s** | 291 tok/s | 7.4 s |

COMBO3 writes about 2.5 times faster than stock llama.cpp. **Stock llama.cpp reads a prompt of this size about three times faster than we do.** These are whole setups: context length and draft heads differ, see the [data notes](benchmarks/README.md).

![From stock engines to the current build](benchmarks/charts/chart_01_zero_to_hero.svg)

## The biggest measured gain

In one night, reading an 8K-token prompt went from 417 to 1512 tok/s on the smaller GSQ model file. Of that ×3.6, ×1.75 came from switching off a setting of our own that hurt on these cards. New int8 kernels and a better split gave the other ×2.1.

![Prompt reading and time to first token](benchmarks/charts/chart_02_gsq_night_prefill_ttft.svg)

## What we do not claim

- We are not faster at everything: stock llama.cpp wins at reading a 2.1K-token prompt. We did not compare longer prompts.
- A larger conversation cache returns to a 44K-token chat in 0.9 s instead of 68 s, but the answers are not bit-exact. We do not know the cause or whether quality changes, so it is not deployed.
- The Q5 gain under production sampling is small and not proven: +2.5% median between two different sessions. What is clear is the draft step, 30% shorter than in an earlier build of the same week.
- Our best number, 118.6 tok/s (E365), belongs to a build that was never deployed.
- Results for the GSQ and Q5 files are never compared with each other. They are different models on disk.

## Read more

| Document | What is in it |
|---|---|
| [Hardware and limits](docs/HARDWARE_AND_LIMITS.md) | The cards, the slow links, heat, memory |
| [Optimization log](docs/OPTIMIZATION_LOG.md) | What changed, in order, with experiment ids |
| [Failed experiments](docs/FAILED_EXPERIMENTS.md) | Rejected ideas, and a record the agents withdrew |
| [Multi-agent workflow](docs/MULTI_AGENT_WORKFLOW.md) | How Claude, Codex and Gemini shared one machine |
| [Coding-harness benchmarks](docs/HARNESS_BENCHMARKS.md) | The same local model inside coding tools |
| [Patches](patches/README.md) | Our changes to the Strata engine |

## Rebuild the charts

```bash
python3 benchmarks/generate_charts.py
```

It needs only Python 3 and reads `benchmarks/data/`. The [data notes](benchmarks/README.md) explain every file.

## Credits, license, and trademarks

The inference engine is [Strata](https://github.com/Niko1221/Strata), MIT licence, by Niko1221 and the Strata contributors (`patches/LICENSE-Strata`). We added kernels, patches, and tuning; the engine is not ours. No model weights or binaries are included.

Our original documentation, scripts, charts, and patches in this repository are licensed under the **MIT License** (see [LICENSE](LICENSE)). Our independent community VS Code agent fork (based on Cline v4.1.30, Apache-2.0) is maintained in a separate repository.

All third-party names and trademarks (NVIDIA, P102-100, GTX 1050 Ti, CUDA, Qwen, Cline, OpenCode, Visual Studio Code, Claude, OpenAI/Codex, Gemini, and others) belong to their respective owners; see [NOTICE](NOTICE) for full attributions and trademark disclaimers. This is an independent community project, not affiliated with or endorsed by any of those companies or projects.

## Po polsku

Model Qwen4-35B-A3B działa w polskim domu na trzech w polsce kupionych kartach P102-100 z koparek. Kernele CUDA pisali i mierzyli zakupieni za polskie pieniądze agenci AI, a cele i zasady ustalał polski człowiek. Repozytorium pokazuje wyniki razem z nieudanymi próbami: 10 z 17 spisanych pomysłów odrzucono, a jeden „rekord” agenci sami unieważnili.
