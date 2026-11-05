# Phase 3 run log

Times are UTC. Heavy jobs run one at a time under `systemd-run --user --scope -p MemoryMax=12G`.

| when | stage | event |
|---|---|---|
| 2026-11-05 08:11–08:34 | R1 | Binary seed 17: baselines, post-only, difference, Siamese (shared BN, defect), Siamese domain-BN. Stratified baseline loop bug fixed and rerun. |
| 2026-11-05 08:43 | R2 | Grid started: 45 runs (R2.1 seeds, 3-class, efficiency, GE01, ablations), est. 3.5 GPU-h. |
| 2026-11-05 08:49 | R3 | Eaton metadata: 18,428 DINS (count verified), 42,008 ORNL + 40,821 MS footprints; D026 sources; 58 blocks, est. 1.02 GB; downloads started. |
| 2026-11-05 08:54 | R3 | Eaton imagery complete: 58/58 blocks verified; Eaton transfer ≈ 1.57 GB; cumulative Phase 3 ≈ 3.7 GB. |
| 2026-11-05 11:20 | R2 | 22/45 grid runs done (R2.1 seeds, R2.3 3-class, R2.4 EfficientNet/MobileNet in progress), 0 failures; ~6–8 min per run, CPU-bound npz decoding. |
| 2026-11-05 14:03 | R2 | Grid finished: 45/45 runs ok, 0 failures (08:42–14:03). |
| 2026-11-05 14:07 | R2 | Committed 6719356 and pushed. |
| 2026-11-05 14:41 | R3 | Eaton crops: 58 blocks (9 initially failed on missing post coverage; fixed by listing 223 uncovered buildings), finalized eaton-v0.1 (18,205 / 18,205 / 12,241 records); G2 and G4 pass. |
| 2026-11-05 15:12 | R3 | Zero-shot: 21 frozen runs scored on Eaton; leakage check for >0.99 (EffNet Siamese, Maxar pre): no overlap, explained by near-nadir WV03 post. Fine-tune (3 seeds) +0.010 on 5 Eaton test blocks. |
| 2026-11-05 15:13 | R3 | Committed 04143d7 and pushed. R4 started. |
| 2026-11-05 15:16 | R4 | Committed e2f5aa8 and pushed. R5 started. |
| 2026-11-05 15:30 | R5 | predict tool + tests, all-record predictions, illustrative loss, end-to-end benchmark (266 bldg/s GPU), real-model app pages browser-checked (2 map bugs fixed). |
| 2026-11-05 15:30 | R5 | Committed 69fece3 and pushed. R6 started. |
| 2026-11-05 15:45 | R6 | Docs, cards, paper/thesis (compile not possible: no TeX), presentation updated; release audit 0 findings; v0.2/v0.3/eaton-v0.1 validation pass; pytest 76 passed, ruff clean. |
