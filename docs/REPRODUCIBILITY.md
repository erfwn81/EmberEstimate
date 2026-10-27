# Reproducibility checklist

- [x] Src-based package, minimal runtime, environment diagnostics and CPU smoke tests.
- [x] Bounded metadata retrieval with hashes, timestamps, URL and content type.
- [x] Address-free public pilot queries and repeatable, local-only inspection command.
- [x] Label crosswalk, source/license register and versioned decisions.
- [x] Codex visually reviewed 28 candidates; 20 accepted for local feasibility, eight for expert review.
- [ ] Resolve public dataset/derivative redistribution terms.
- [ ] Freeze dataset version, imagery/footprint/inspection snapshots and exclusion reasons.
- [ ] Quantify alignment residuals and label/footprint conflicts.
- [ ] Establish event-disjoint development and evaluation protocol.
- [ ] Record working GPU, VRAM, driver, CUDA and compatible PyTorch environment.
- [ ] Train compact baselines with seeds/configs/checkpoint resumption.
- [ ] Record calibration, structure-type evaluation, severe-damage errors and efficiency.
- [ ] Validate cost basis, year, assumptions and uncertainty propagation.
- [ ] Produce measured paper/thesis results and application with approved demonstration data.

Development versions used locally are captured in requirements/phase1-python314.txt. This is an
observed environment snapshot, not a universal GPU lockfile. CI tests other Python versions;
check actual run status on GitHub rather than inferring success from workflow presence.
