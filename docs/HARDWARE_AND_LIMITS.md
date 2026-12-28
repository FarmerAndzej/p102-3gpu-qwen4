# Hardware and limits

| Part | What we have | Why it matters |
|---|---|---|
| Main GPUs | 3× NVIDIA P102-100, 10 GB each, Pascal (`sm_61`) | No tensor cores and no fast FP16. The useful fast path is `DP4A`, an int8 dot product |
| Links | PCIe Gen1 x4, about 0.8 GB/s per card | Anything that crosses the bus during decode is expensive |
| Fourth GPU | GTX 1050 Ti, 4 GB | Used for vision only |
| CPU | Intel Core i5-6600, 4 cores, no hyper-threading | Little room to compute experts on the CPU |
| RAM | 22.9 GiB visible to the system | Holds older conversation state and file cache |
| Power limit | 200 W per card | Set in software |

## What this forces

- **All experts must fit in VRAM.** The model has 10 240 experts. When some are missing, they come over the slow link.
- **The model is split by layers.** Each card holds a range of layers, so a window of tokens visits the cards one after another.
- **Conversation state competes with experts.** Moving older KV cells to RAM (`--kv-resident`) made room for every expert. The price: decode at 153K tokens was 8.5% slower in the test that introduced it (E140 against E152, one run each).
- **Short prompts used to be slow.** A fixed cost of about 2 s per request went away after one threshold changed (`--short-read`).

## Memory bandwidth

The profiler shows the new draft-head kernel reading 68.2 MiB in 0.202 ms. That is about 354 GB/s. Our internal reports say 338 GB/s, because they counted MiB as MB. The nominal limit is about 440 GB/s, assuming a 320-bit bus at the measured 5508 MHz memory clock. So the kernel reaches roughly 80% of the limit, not the peak.

## Heat and stability

- A compute test on 19 December found 0 calculation errors and no driver errors.
- The test on all three cards was meant to last 10 minutes. The temperature guard stopped it after 2 minutes 10 seconds.
- One card reached 87 °C and slowed itself down. Long full load is therefore not verified.
- Model work is lighter: the full benchmark of the deployed build peaked at 64 °C (E387).
