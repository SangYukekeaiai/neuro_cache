# Papers

## gustavsnn_hpca26.pdf

- Citation: Hwang, Lee, Koo, Kung, "GustavSNN: Unleashing the Power of Gustavson's Algorithm on SNN Acceleration with Column-Parallel Tick-Batch Dataflow", HPCA 2026.
- Link: not recorded in the repository.
- PDF: not kept on this branch; readable at the tag `archive-2026-12` under `zoo/fig12_edp/ref/gustavsnn_hpca26.pdf`.
- SHA-256: `a6fcf549cbaa450d32b6aafd0bb22037ce13545d1eec1f6880c254c6eb9468af`
- Used by: `../gustavsnn_energy.md`.
- Parts used:
  - Fig. 9: the per-PE potential register file ("Potential REG") that holds the LIF state, and the fetch stage (the Skipping Module of leading-one detectors, the merger tree with NR=4, W REG staging).
  - Table II and Fig. 17: the published design of 64 PEs (8 COUT tiles x 8 HO rows).
  - Eq. 1: the soft-reset evaluation.
  - The "tick-batch" dataflow, which batches timesteps.
