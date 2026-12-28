# Patches

Our changes to [Strata](https://github.com/Niko1221/Strata) (MIT, see `LICENSE-Strata`). They apply in order to commit `3f72fa2`, version 0.1.77:

```bash
git checkout 3f72fa2
for p in ../patches/engine-sm61/*.patch; do git apply "$p"; done
```

| Patch | What it does | Author |
|---|---|---|
| 01 | Prompt reading on Pascal | Claude |
| 02 | Asynchronous commit and overlap on a layer split | Claude |
| 03 | Int8 prompt kernels for the GSQ file, the ×1.94 step | Claude |
| 04 | Sign-mask table for IQ3_S | Codex |
| 05 | CPU share (no effect, off by default) and split output head | Claude |
| 06 | Fix for the drafter after the head split | Claude |
| 07 | Exact top-k merge for the split head | Claude |
| 08 | Int8 small matrix products, interleaved rows, paired rows | Gemini |
| 09 | Q5_K expert kernel without register spills | Gemini |
| 10 | Int8 attention scores | Gemini |
| 11 | Kernel for the 4-bit draft head | Gemini |

Most changes are off by default and are switched on with `STRATA_*` variables.

## This is not proven to be the deployed build

COMBO3 combines all of these changes, but its merged source tree was not saved. We rebuilt the series from the separate component trees. It applies cleanly in this order. **We have not compiled the result or compared it with the deployed binary.** Patches 01 to 07 come from commits, 08 to 11 from uncommitted work.

## Not in the final build

`not-in-final-build/` holds a rejected proposal (CL014), two trial patches around the start of a window (CL017d, a diagnostic, and CL017f, no gain above noise) and a Codex variant of the int8 kernel. They do not belong to the series above.
