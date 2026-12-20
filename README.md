# SolidGrad benchmarks

Research evidence and replay inputs for [SolidGrad](https://github.com/lassiiter/solidgrad).
Ordinary kernel builds and tests run without this checkout.

## First archive

[Historical studies](historical/0ddbd2714/docs/results) preserve the paths and
contents of `docs/results/`, `scripts/`, `validation/` and `tests/` at
[SolidGrad 0ddbd2714](https://github.com/lassiiter/solidgrad/tree/0ddbd27146c1b1e850ccb121bb2ecdb1a164446c).
This includes 10,343 tracked files. Historical documents refer to the original
source tree, toolchains and package names. For links outside these directories
use the [original study index](https://github.com/lassiiter/solidgrad/blob/0ddbd27146c1b1e850ccb121bb2ecdb1a164446c/docs/results/kernel-status.md).
See the original [adOCCT comparison](https://github.com/lassiiter/solidgrad/blob/0ddbd27146c1b1e850ccb121bb2ecdb1a164446c/docs/results/adocct.md)
for the measured scope and limitations.

Run `python verify.py` with Python 3.10+ to check the SHA-256 manifest.
Use a byte-preserving checkout. For a complete historical working tree,
run these commands with the two repositories side by side and a full kernel
clone. This creates an isolated workspace for the old commands.

```bash
git -C ../solidgrad worktree add --detach ../solidgrad-replay 0ddbd27146c1b1e850ccb121bb2ecdb1a164446c
python verify.py ../solidgrad-replay
cd ../solidgrad-replay
PYTHONPATH=tests python scripts/validate_slot_moments.py docs/results/slot-moments
PYTHONPATH=tests python scripts/validate_clip_moments.py docs/results/clip-moments
```

Use the CPU dependencies documented in the kernel. Replaying saved evidence
checks its internal consistency. To regenerate measurements, follow the
specific study's instructions at its recorded revision in a separate environment.
Treat old scripts as historical source and review them before execution.

## Adding evidence

Keep the initial archive immutable. Use `datasets/<name>/<version>/` for
reusable inputs, `experiments/<study>/` for research-only drivers and
`results/<study>/<run>/` for selected measurements and their manifest.
A manifest should identify kernel and driver commits, commands, environments,
seeds, tolerances, counts including refusals and skipped cases, and SHA-256
hashes. Record the license and source of third-party data. Remove credentials,
private paths and private inputs from new submissions. Keep intermediate
output local. Cite a pinned evidence commit in the kernel report.

The archived material retains SolidGrad's [license](LICENSE) and
[upstream attribution](NOTICE).
