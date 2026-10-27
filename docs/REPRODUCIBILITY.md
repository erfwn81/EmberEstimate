# Reproducibility checklist

- [x] Src-based package, minimal runtime, environment diagnostics and CPU smoke tests.
- [x] Bounded metadata retrieval with hashes, timestamps, URL and content type.
- [x] Address-free public pilot queries and repeatable, local-only inspection command.
- [x] Label crosswalk, source/license register and versioned decisions.
- [x] Codex visually reviewed 28 candidates; 20 accepted for local feasibility, eight for expert review.
- [ ] Resolve public dataset/derivative redistribution terms.
- [x] Freeze local v0.1 QC snapshot with source/asset hashes, dispositions and limitations.
- [x] Quantify supported alignment residuals; flag missing local measurements and conflicts.
- [x] Document event-disjoint development recommendation; splits remain unassigned.
- [x] Verify host GPU, VRAM and driver; initial sandbox failure corrected.
- [ ] Establish compatible PyTorch/CUDA and a training-ready, permission-cleared dataset.
- [ ] Train compact baselines with seeds/configs/checkpoint resumption.
- [ ] Record calibration, structure-type evaluation, severe-damage errors and efficiency.
- [ ] Validate cost basis, year, assumptions and uncertainty propagation.
- [ ] Produce measured paper/thesis results and application with approved demonstration data.

Development versions used locally are captured in requirements/phase1-python314.txt. This is an
observed environment snapshot, not a universal GPU lockfile. CI tests other Python versions;
check actual run status on GitHub rather than inferring success from workflow presence.

Phase 2 adds requirements/phase2-python314.txt. Its 31 tests plus four subtests pass locally;
new CI has not run remotely because pushing is not authorized. Metadata/asset checks pass,
but 146 records remain review and Palisades has no accepted full-QC example yet. The
reproducibility milestone is a QC snapshot, not completion of training-data readiness.
