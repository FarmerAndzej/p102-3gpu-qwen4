# Optimization log

Percentages are given only inside one stage: same model file, weights, sampling and cards. "S" means four short prompts. Decode values are medians, with means where both matter.

## Stage 1: one P106-090, 5 December, UD-Q4_K_XL

This is the only stage whose work started from a stock engine with a full record on the same card. On the P102 cards the stock engines were measured afterwards, on 28 December.

| Step | Prompt reading, 1.8K tokens | First token, 6.5K prompt | Decode |
|---|---:|---:|---:|
| Stock Strata 0.1.74 | 9.0 tok/s | 701 s | 15.2 tok/s |
| Our build, reference | 9.0 | – | 16.8 |
| Best prompt settings | 66.6 | 47 s | 16.7 |
| Draft tokens (MTP) and a draft vocabulary | – | – | 22.4 |

The stock run used the launcher's own settings, so part of the gain is tuning and not new code.

## Stage 2: P104-100 cards, 6 to 19 December

Moving to a server with a weaker CPU first made short decode 29% slower on the same card. Later work recovered it. On two P104-100 cards our build reached 46–82 tok/s where stock Strata 0.1.77 gave 27–53, both as ranges from one session. We have no finer data for this stage.

## Stage 3: three P102-100, night of 20 December, GSQ IQ3_XXS

| Metric | E000 | E075 | Change |
|---|---:|---:|---:|
| Decode S, median / mean | 95.1 / 93.4 | 110.4 / 105.2 | +16.1% / +12.6% |
| Prompt reading, 8K | 412 tok/s | 1494 tok/s | ×3.6 |
| First token, 8K prompt | 20.2 s | 5.6 s | −72% |

E000 was our production build with 19 tuning variables, not a stock engine.

The prompt gain came in three steps on test C: E025 417 → E026 728 → E059 1338 → E069 1512 tok/s.

1. **Layer-major mode off (×1.75).** The same mode had helped a lot on the old server, where experts did not fit in VRAM. Here they all fit, and it only got in the way.
2. **Int8 prompt kernels (×1.84).** The cleanest evidence is one pair, E056 → E057: ×1.94 at 2K tokens.
3. **A new layer split and 768-token chunks (×1.13).**

![Prompt reading and time to first token](../benchmarks/charts/chart_02_gsq_night_prefill_ttft.svg)

## Stage 4: three P102-100, 23 to 25 December, Q5_K_S

Q5_K_S is a heavier and better file. Speeds must not be compared with stage 3.

**Original weights, greedy, quick suite.** E093 → E157: 97.2 → 105.1 median (+8.2%), 96.4 → 110.1 mean. Two changes did it: older KV cells moved to RAM, and the output head was split across two cards.

**Production weights, greedy, full suite.** The production weights are an uncensored variant of the same model with a Polish adapter merged in. They were never speed-tested against the original weights in a pair.

| Experiment | Change | Median / mean | Accepted drafts |
|---|---|---:|---:|
| E259 | Baseline of the day | 106.8 / 106.8 | 0.71 |
| E283 | Int8 kernels for small matrix products | 111.2 / 112.4 | 0.70 |
| E310 | Paired rows, 4-bit draft head | 112.8 / 113.7 | 0.71 |
| E365 | COMBO, the peak, **not deployed** | 118.6 / 116.6 | 0.72 |
| **E387** | **COMBO3, deployed** | **114.2 / 113.0** | 0.68 |

E259 → E387 is +6.9% median and +5.9% mean. At 8K tokens it is +18.8%. E259 is the reference of that day, not the previous production binary.

**Production weights, production sampling.** This is what a user feels. E234 → E389 is +2.5% median and +4.4% mean, from different sessions. E285 had a higher median than COMBO3 (113.8 against 108.9) and a lower mean. A paired test is still missing. The draft step did get shorter: 2.33 → 1.63 ms per window (E285 → E389, −30%).

![Q5 progress](../benchmarks/charts/chart_03_q5_honest_progress.svg)

## Level 0, measured afterwards

One session on 28 December, Q5_K_S, greedy, `quick` suite.

| Setup | Decode S: median / mean | Prompt reading, 2.1K tokens | First token, 2.1K prompt |
|---|---:|---:|---:|
| Stock llama.cpp b13269 | 44.7 / 44.5 | 907 | 3.2 s |
| Stock Strata 0.1.77, no tuning variables | 63.3 / 63.1 | 249 | 8.6 s |
| COMBO3, same original weights | 109.8 / 108.5 | 291 | 7.4 s |
| COMBO3 as deployed | 114.7 / 112.7 | 265 | 8.3 s |

Decode more than doubled against llama.cpp, but prompt reading at this length is about three times slower. The setups also differ in context length and draft heads.

## Long prompts

Every point is one run. COMBO3 decodes at 98.8, 90.7 and 86.5 tok/s with 37K, 77K and 153K tokens of prompt. Acceptance differs between runs, so small gaps between builds mean little.

![Long prompts](../benchmarks/charts/chart_04_long_context_and_cache.svg)

## What is inside COMBO3

| Change | Effect we measured |
|---|---|
| `STRATA_GR_Q8_DP4A=7`: int8 dot products in small gated projections | Part of E259 → E283 |
| `STRATA_SM61_QPAIR=1`: two rows share one read of the activations | Part of E283 → E310 |
| `STRATA_SM61_D13=2`: a Q5_K expert kernel without register spills | +1.2 tok/s, −0.26 ms per window (E358, interleaved test) |
| `STRATA_SM61_ATTN_DP4A=5`: int8 attention scores | +2.8 tok/s in the full suite, according to the agents' report |
| `STRATA_SM61_Q40HEAD=1`: a new kernel for the 4-bit draft head | Head 0.272 → 0.202 ms per draft step |

Some kernels give bit-identical results to the originals. The int8 attention and the 4-bit draft layers do not, so the build as a whole is not bit-exact.

## Earlier reports we corrected

An internal COMBO3 report compared Q5 with the GSQ baseline (+24.7%) and with a run that used other weights and sampling. It also labelled a 651-token test as 2K. This log uses none of those numbers.
