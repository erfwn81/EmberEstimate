# Engineering efficiency report

Measured on the host RTX 4070, Python 3.14.4, torch 2.14.1+cu130, CUDA runtime 13.0.
These are **random-weight architecture measurements on synthetic inputs**, not classifier
performance. All heads have five outputs. No pretrained weights or real wildfire data are used.
The encoders discard torchvision's original classifier stacks and use this project's dropout
plus linear head. In particular, MobileNet's original classifier MLP is removed. Parameter
counts and timings describe these feature-encoder variants, not stock ImageNet classifiers.

32 cases = four backbone/mode combinations × image sizes 64/224 × batches 1/8 × FP32/FP16.
Each uses five warmups and 20 repetitions, explicit CUDA synchronization, eval/inference mode
and seeded initialization. Model-only timing excludes loading/transfers; end-to-end includes
cached PNG reads, resizing, normalization, transfer and inference with a warm OS cache.
This is a desktop GPU session, not an exclusive-device laboratory benchmark. No power/energy
measurement is available, so no carbon or environmental-efficiency number is claimed.

224 px, batch 1, FP32:

| Architecture | Mode | Parameters | State bytes | Median ms | p10–p90 ms | End-to-end ms | Peak allocated bytes | Peak reserved bytes |
|---|---|---:|---:|---:|---|---:|---:|---:|
| ResNet-18 | post | 11,179,077 | 44,796,619 | 0.741 | 0.736–0.905 | 2.099 | 76,660,224 | 88,080,384 |
| EfficientNet-B0 | post | 4,013,953 | 16,359,279 | 1.746 | 1.722–1.783 | 3.211 | 46,594,048 | 75,497,472 |
| MobileNetV3-small | post | 929,893 | 3,855,771 | 1.111 | 1.104–1.160 | 2.567 | 25,690,624 | 44,040,192 |
| ResNet-18 | paired/shared | 11,184,197 | 44,817,099 | 1.453 | 1.448–1.611 | 2.841 | 76,682,752 | 88,080,384 |

At 224 px/batch 8, model medians change FP32 → FP16: post ResNet 2.444 → 1.621 ms,
EfficientNet 2.695 → 2.320 ms, MobileNet 1.162 → 1.409 ms, paired ResNet 4.870 → 3.404 ms.
FP16 is not universally faster in these small eager workloads; launch overhead and operator
mix matter. No general speedup claim follows from parameter count alone.

Full exact results: reports/efficiency/benchmark.csv. It includes throughput, all/trainable
parameters, serialized state size, allocated/reserved inference memory, process-wide peak
CPU RSS and one synthetic training-epoch time per case. The epoch timer is a generated-data
engineering workload using SGD, not scientific baseline training. Total real training time
and predictive accuracy remain unmeasured. CSV null accuracy values are intentional.

The original tiny smoke runs took 0.692 s paired and 0.503 s post-only for three epochs on
40 generated records (validation 15, test 15). They are separate from architecture benchmarking.
Runtime varies between runs. Source/config provenance and report_kind remain attached.

No model is scientifically selected. Future rule: within 0.02 validation macro F1 of the
best and meeting an expert-approved severe-recall requirement, choose lowest median batch-1
latency. This rule cannot be applied until real validated accuracy exists. Accuracy-versus-
latency/memory/parameters figures explicitly say “not yet measured”; they contain no invented
accuracy points. No quantization, pruning or distillation claim is made.

Reproduce with a fresh configured output filename:
`.venv/bin/python -m ember_estimate.evaluation.efficiency --config configs/eval/efficiency.yaml`.
Do not run concurrent GPU training during a timing run. Prior CSVs are preserved.
