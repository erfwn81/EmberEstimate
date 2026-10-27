# Local release audit checklist

This is a local software delivery, not permission to publish data, weights or a scientific
damage-classification result. No GitHub push is authorized.

- [x] Existing v0.1 preserved; checksum independently revalidated.
- [x] Real-data training gate fails honestly; synthetic fallback is explicitly labeled.
- [x] CPU/GPU/AMP environment checks and dependency snapshot recorded.
- [x] Seeded synthetic training/checkpoint/evaluation and all backbone forward checks.
- [x] Leakage, metadata, metrics, calibration and loss tests.
- [x] Eight-page application smoke test, local-QC smoke test and browser overview verification.
- [x] Rights matrix, cards, preregistration, sensitivity assumptions and WRF design.
- [x] Source-free manuscripts and presentation outline; no restricted imagery embedded.
- [ ] LaTeX PDF compilation/layout verification: app compiler bundle is uncached and cannot
      be retrieved. Sources remain saved/open; no compilation success is claimed.
- [ ] Acquire permitted external data and resolve DINS/radar/weight downstream permissions.
- [ ] Expert local identity/control/label adjudication and adequate accepted class support.
- [ ] Real event-disjoint training, calibration, final evaluation and loss validation.
- [ ] Owner-approved project code license and publication/weight-release decision.
- [ ] Remote CI run: configured only, not executed because no push.

Run scripts/audit_release.py to inspect all tracked and non-ignored candidate files for
forbidden data/image/checkpoint artifacts, oversized files and common credential signatures.
Suspected content is not printed; user files are not deleted. Manually review any finding
before publication. Aggregate audit tables, source URLs, generated test fixtures and source
code are distinct from raw DINS rows or restricted imagery.

Ignored local material includes data/phase2 source pixels/records, the frozen dataset,
data/synthetic, outputs/training checkpoints, outputs/evaluation, environment/recovery/release
JSON, generated reports/figures/CSVs and outputs/screenshots. Ignore rules do not establish
source rights. Never stage with force to bypass them.
