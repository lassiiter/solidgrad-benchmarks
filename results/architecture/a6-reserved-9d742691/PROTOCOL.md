# A6 reserved slot confirmation

Freeze this plan and confirm.py before sampling. The driver was exercised
on the development fit at radius 1.3, span 5.7, angle 25°, shift 0.32.
This is internal confirmation on synthetic shapes. Section 9 requires
separate independent evaluation.

## Inputs and methods

- Kernel 9d742691a757be193b09554dec6aab77475bbf7e. Run at
  8e501a4a05395592ec8eb8510ad9040f80e974e0 with unchanged code.
  The release extension has SHA-256
  246b3de42df0e474240ccbb43f0adc21852b3de467de2201a483379dabbff7c5.
  Use validation/adocct/bench.py for slot_plan with pose enabled.
  No adOCCT execution. Use the independent rectangle and semicircle
  integrals in ../a6-inertia-d0023465/formula.py at benchmarks
  4b0593528e47f82a8d9579b9afb1a06f6daa3427 with PyTorch float64
  differentiation through the parallel axis shift and world rotation.
- Use the confirmation loop in historical/0ddbd2714/docs/results/slot-moments/study136.py.gz
  with Python random.Random(137218). Draw 24 placements. Each draws
  uniform angle in [-80,80] degrees, radius in [0.6,2.1], span in
  [2,7] and x shift in [-1.5,1.5] mm, in order. Each yields a
  standalone 12 mm extrusion then a through cut in 20 × 15 × 10 mm
  stock, each with unsplit then split semicircles. Keep all 96 first
  results, including any failures. Never resample or tune on this cohort.
- Use radius, span, angle, shift in that parameter order. Unit density,
  world centroidal inertia xx, yy, zz, xy, xz, yz with negative mixed
  second moments. Use signed weights [0.3, -0.7, 0.4, -0.2, 0.8, -0.5].
  Evaluate both default and shared reverse methods on fresh and retained
  captures at 48 and 128 segments, 384 pairs or 768 method evaluations.

## Acceptance

Require every program and setting to pass. Missing results, refusals,
exceptions and nonfinite values fail. For numerical comparisons use
absolute difference divided by max(1, absolute reference) at most
1e-8 for every component. Record maxima and denominators.

1. Compare values, 6 × 4 Jacobians from six unit losses and signed
   gradients to the independent formula. Compare signed gradients
   to the contraction of the corresponding measured Jacobian. Require
   positive principal moments. For retained handles also check native
   columns and native signed pullback against the formula, plus volume
   and the three first moments.
2. Import one native 48-segment capture STEP per program with CadQuery
   and OCCT. Require a valid shape with one solid and analytical bounds.
   Compare volume, center and all six tensor entries at OCCT integration
   tolerance 1e-14. Report 1e-10 and 1e-12 separately as diagnostics.
3. As a diagnostic, rebuild at 48 segments in both directions along
   each parameter at absolute steps 1e-3, 1e-4, 1e-5. Count programs
   exceeding 1e-6 scaled against the fresh shared Jacobian at each step.
   Keep count and mesh layout changes visible. These differences do
   not decide analytical accuracy.

From the SolidGrad checkout with the release extension loaded, run once
into a new output file. Preserve the file before analysis.

```bash
export PYTHONPATH=. RAYON_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
a=../solidgrad-benchmarks/results/architecture/a6-reserved-9d742691
mkdir -p target/review/a6-reserved
python -B "$a/confirm.py" >target/review/a6-reserved/first.jsonl
```
