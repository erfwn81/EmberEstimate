"""R4: label-noise audit, validation-only final model selection, frozen release + ONNX.

  audit   flag val/test records where every seed of post-only AND Siamese ResNet-18 predicts
          the other class with p > 0.9; write galleries for visual review (labels unchanged)
  select  D025: best mean validation macro-F1; within 0.005, lowest GPU batch-1 latency
  freeze  copy checkpoint/config/temperature + checksums to outputs/release/final_model/,
          export ONNX and check max |ONNX - PyTorch| on 200 test crops
"""

import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw

from ember_estimate.data.phase3 import Phase3Dataset, load_records, select
from ember_estimate.training.checkpointing import load_checkpoint
from ember_estimate.training.phase3 import build_model, loader, predict

RUNS = Path("outputs/training/phase3")
PALISADES = Path("data/phase3/emberestimate-palisades-v0.3")
EATON = Path("data/phase3/emberestimate-eaton-v0.1")
AUDIT_MODELS = ("post_only_resnet18", "siamese_resnet18_dbn")
SEEDS = (17, 23, 42)
# Candidates share the main validation rows (uniform_naip, tier_A + tier_B). The tier_A-only
# ablation validates on different rows and the GE01 variant on different images: excluded.
CANDIDATES = ["post_only_resnet18", "difference_resnet18", "siamese_resnet18_dbn",
              "post_only_efficientnet_b0", "siamese_efficientnet_b0_dbn",
              "post_only_mobilenet_v3_small", "siamese_mobilenet_v3_small_dbn",
              "siamese_resnet18_dbn_nomask", "siamese_resnet18_dbn_focal",
              "siamese_resnet18_dbn_nojitter", "post_only_resnet18_nomask"]
TOLERANCE = 0.005


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def probabilities(logits, temperature):
    z = logits / temperature
    z = np.exp(z - z.max(1, keepdims=True))
    return z / z.sum(1, keepdims=True)


def val_predictions(run_dir):
    """Validation predictions of a frozen run (recomputed; nothing is fitted)."""
    cache = run_dir / "predictions_val.npz"
    if not cache.exists():
        config = json.loads((run_dir / "run.json").read_text())["config"]
        temperature = json.loads((run_dir / "evaluation.json").read_text())["temperature"]
        device = torch.device("cuda")
        model = build_model(config | {"model": config["model"] | {"pretrained": False}},
                            device)
        model.load_state_dict(load_checkpoint(run_dir / "best.pt")["model"])
        records, root = load_records(config["dataset"], config.get("variant", "uniform_naip"))
        dataset = Phase3Dataset(select(records, {"val"}, config["train_tiers"]), root,
                                config["task"])
        logits, labels, ids = predict(model, loader(dataset, config, False, 17), device, True)
        np.savez_compressed(cache, logits=logits.numpy(), labels=labels, ids=np.array(ids),
                            temperature=temperature)
    data = np.load(cache)
    return data


def step_audit(out_dir):
    sets = {"palisades_val": "val", "palisades_spatial_test": "spatial_test_naip",
            "palisades_west_test": "west_test_maxar_pre",
            "eaton_uniform_naip": "eaton_uniform_naip", "eaton_maxar_pre": "eaton_maxar_pre"}
    records = {}
    for root in (PALISADES, EATON):
        for variant in ("uniform_naip", "maxar_pre"):
            path = root / variant / "records.json"
            if path.exists():
                for record in json.loads(path.read_text()):
                    records[record["record_id"]] = record | {"_root": str(root)}
    flagged, totals = [], {}
    for set_name, file_tag in sets.items():
        opinions = {}
        for model in AUDIT_MODELS:
            for seed in SEEDS:
                run_dir = RUNS / f"{model}-binary-s{seed}"
                if file_tag == "val":
                    data = val_predictions(run_dir)
                else:
                    path = run_dir / f"predictions_{file_tag}.npz"
                    if not path.exists():
                        continue
                    data = np.load(path)
                p = probabilities(data["logits"], float(data["temperature"]))[:, 1]
                for identifier, label, prob in zip(data["ids"], data["labels"], p, strict=True):
                    opinions.setdefault(str(identifier), {"label": int(label), "p": []})
                    opinions[str(identifier)]["p"].append(float(prob))
        need = len(AUDIT_MODELS) * len(SEEDS)
        complete = {k: v for k, v in opinions.items() if len(v["p"]) == need}
        totals[set_name] = len(complete)
        for identifier, opinion in complete.items():
            p = np.array(opinion["p"])
            disagree = (p < 0.1).all() if opinion["label"] == 1 else (p > 0.9).all()
            if disagree:
                record = records[identifier]
                flagged.append({"set": set_name, "record_id": identifier,
                                "label_binary": opinion["label"],
                                "dins_label": record["damage_label_original"],
                                "p_destroyed_min": float(p.min()),
                                "p_destroyed_max": float(p.max()),
                                "structure": record["structure_type_normalized"],
                                "assoc_status": record["assoc_status"], "tier": record["tier"],
                                "post_source": record["post_source"],
                                "coarse_confident": record["coarse_confident"],
                                "category": None})
    out_dir.mkdir(parents=True, exist_ok=True)
    columns, cell_w, cell_h = 3, 470, 250
    for start in range(0, len(flagged), 30):
        chunk = flagged[start:start + 30]
        sheet = Image.new("RGB", (columns * cell_w, max(1, -(-len(chunk) // columns)) * cell_h),
                          "white")
        draw = ImageDraw.Draw(sheet)
        for i, item in enumerate(chunk):
            record = records[item["record_id"]]
            with np.load(Path(record["_root"]) / record["pre_image_path"]) as crop:
                tiles = []
                mask = crop["mask"][0].astype(bool)
                for key in ("pre", "post"):
                    rgb = np.moveaxis(crop[key], 0, -1).copy()
                    inner = np.zeros_like(mask)
                    inner[1:-1, 1:-1] = (mask[1:-1, 1:-1] & mask[:-2, 1:-1] & mask[2:, 1:-1]
                                         & mask[1:-1, :-2] & mask[1:-1, 2:])
                    rgb[mask & ~inner] = (255, 0, 0)
                    tiles.append(Image.fromarray(rgb).crop((32, 32, 192, 192)).resize((224, 224)))
            x, y = (i % columns) * cell_w, (i // columns) * cell_h
            sheet.paste(tiles[0], (x + 4, y + 22))
            sheet.paste(tiles[1], (x + 236, y + 22))
            draw.text((x + 4, y + 4), f"#{start + i} {item['set'][:14]} DINS "
                      f"{item['dins_label'][:12]} p={item['p_destroyed_min']:.2f}-"
                      f"{item['p_destroyed_max']:.2f} {item['assoc_status'][:10]}", fill="black")
        sheet.save(out_dir / f"label_audit_{start // 30:02d}.png")
    (out_dir / "label_audit.json").write_text(json.dumps(
        {"rule": "all 3 seeds of post-only AND Siamese ResNet-18 predict the other class "
                 "with p > 0.9 (p(destroyed) < 0.1 for destroyed labels)",
         "records_considered": totals, "flagged": flagged}, indent=2) + "\n")
    print({k: sum(f["set"] == k for f in flagged) for k in sets}, "of", totals)


# Loss and augmentation ablations share the base architecture (identical latency).
SAME_ARCHITECTURE = {"siamese_resnet18_dbn_focal": "siamese_resnet18_dbn",
                     "siamese_resnet18_dbn_nojitter": "siamese_resnet18_dbn"}
LATENCY_TIE = 0.05  # latencies within 5% are treated as equal (timing noise)


def efficiency(model):
    path = Path("reports/experiments/phase3_efficiency.json")
    return json.loads(path.read_text())[SAME_ARCHITECTURE.get(model, model)]


def latency(model):
    return efficiency(model)["gpu_batch1_ms_median"]


def step_select(task):
    rows = []
    candidates = CANDIDATES if task == "binary" else ["post_only_resnet18",
                                                      "siamese_resnet18_dbn"]
    for model in candidates:
        values = []
        for seed in SEEDS:
            path = RUNS / f"{model}-{task}-s{seed}" / "train.json"
            if path.exists():
                history = json.loads(path.read_text())["history"]
                values.append(max(h["val_macro_f1"] for h in history))
        if len(values) == len(SEEDS):
            rows.append({"model": model, "val_mean": float(np.mean(values)),
                         "val_sd": float(np.std(values)), "val_by_seed": values,
                         "gpu_batch1_ms": latency(model), "params": efficiency(model)["params"]})
    best = max(r["val_mean"] for r in rows)
    close = [r for r in rows if r["val_mean"] >= best - TOLERANCE]
    fastest = min(r["gpu_batch1_ms"] for r in close)
    tied = [r for r in close if r["gpu_batch1_ms"] <= fastest * (1 + LATENCY_TIE)]
    # Among equally fast candidates: fewer parameters, then higher validation macro-F1.
    chosen = min(tied, key=lambda r: (r["params"], -r["val_mean"]))
    seed = SEEDS[int(np.argmax(chosen["val_by_seed"]))]
    decision = {"task": task, "rule": f"best mean validation macro-F1; within {TOLERANCE}, "
                                      "lowest median GPU batch-1 latency (within 5% = tie, then "
                                      "fewer parameters, then higher val); seed with best val",
                "latency_tied": [r["model"] for r in tied],
                "candidates": sorted(rows, key=lambda r: -r["val_mean"]),
                "best_val_mean": best, "within_tolerance": [r["model"] for r in close],
                "chosen_model": chosen["model"], "chosen_seed": seed,
                "run": f"{chosen['model']}-{task}-s{seed}"}
    path = Path("outputs/release") / f"selection_{task}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(decision, indent=2) + "\n")
    for r in decision["candidates"]:
        mark = "  *" if r["model"] in decision["within_tolerance"] else ""
        print(f"{r['model']:34} val {r['val_mean']:.4f} ± {r['val_sd']:.4f}  "
              f"b1 {r['gpu_batch1_ms']:.2f} ms{mark}")
    print("chosen:", decision["run"])
    return decision


class Wrapper(torch.nn.Module):
    """Positional-input wrapper for export: (pre, post, mask) -> calibrated logits."""

    def __init__(self, model, temperature):
        super().__init__()
        self.model, self.temperature = model, temperature

    def forward(self, pre, post, mask):
        return self.model({"pre": pre, "post": post, "mask": mask}) / self.temperature


def step_freeze(task):
    import onnxruntime

    decision = json.loads((Path("outputs/release") / f"selection_{task}.json").read_text())
    run_dir = RUNS / decision["run"]
    out = Path("outputs/release") / ("final_model" if task == "binary" else f"final_model_{task}")
    if out.exists():
        raise FileExistsError(f"{out} exists; releases are immutable")
    out.mkdir(parents=True)
    run = json.loads((run_dir / "run.json").read_text())
    config = run["config"]
    temperature = json.loads((run_dir / "evaluation.json").read_text())["temperature"]
    shutil.copy2(run_dir / "best.pt", out / "model.pt")
    for name in ("run.json", "train.json", "evaluation.json"):
        shutil.copy2(run_dir / name, out / name)
    dataset = Path(config["dataset"])
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    (out / "release.json").write_text(json.dumps({
        "selection": decision, "temperature": temperature, "config": config,
        "dataset_manifests": {v: sha256(dataset / v / "manifest.json")
                              for v in ("uniform_naip", "maxar_pre")},
        "code_commit": commit, "inputs": "pre (3x224x224), post (3x224x224), mask "
        "(1x224x224); ImageNet-normalized RGB, 0.305 m posting; output logits / T",
        "intended_use": "research only; see docs/RESPONSIBLE_USE.md"}, indent=2) + "\n")
    model = build_model(config | {"model": config["model"] | {"pretrained": False}}, "cpu")
    model.load_state_dict(load_checkpoint(out / "model.pt")["model"])
    wrapper = Wrapper(model.eval(), temperature).eval()
    records, root = load_records(dataset, "uniform_naip")
    rows = select(records, {"test"}, {"tier_A", "tier_B"})[:200]
    data = Phase3Dataset(rows, root, config["task"])
    items = [data[i] for i in range(len(data))]
    pre = torch.stack([x["pre"] for x in items])
    post = torch.stack([x["post"] for x in items])
    mask = torch.stack([x["mask"] for x in items])
    torch.onnx.export(wrapper, (pre[:2], post[:2], mask[:2]), str(out / "model.onnx"),
                      input_names=["pre", "post", "mask"], output_names=["logits"],
                      dynamic_axes={"pre": {0: "n"}, "post": {0: "n"}, "mask": {0: "n"},
                                    "logits": {0: "n"}}, opset_version=17, dynamo=False)
    with torch.no_grad():
        reference = torch.cat([wrapper(pre[i:i + 50], post[i:i + 50], mask[i:i + 50])
                               for i in range(0, 200, 50)]).numpy()
    session = onnxruntime.InferenceSession(str(out / "model.onnx"),
                                           providers=["CPUExecutionProvider"])
    names = {i.name for i in session.get_inputs()}  # unused inputs (mask) may be pruned
    exported = np.concatenate([session.run(None, {k: v[i:i + 50].numpy() for k, v in
                                                  (("pre", pre), ("post", post), ("mask", mask))
                                                  if k in names})[0]
                               for i in range(0, 200, 50)])
    difference = float(np.abs(exported - reference).max())
    (out / "onnx_check.json").write_text(json.dumps(
        {"crops": len(rows), "max_abs_logit_difference": difference, "tolerance": 1e-4,
         "passed": difference < 1e-4, "onnxruntime": onnxruntime.__version__}, indent=2) + "\n")
    files = sorted(p for p in out.iterdir() if p.name != "SHA256SUMS")
    (out / "SHA256SUMS").write_text("".join(f"{sha256(p)}  {p.name}\n" for p in files))
    print(out, "ONNX max abs diff", difference)
    if difference >= 1e-4:
        raise SystemExit("ONNX parity check failed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=["audit", "select", "freeze"])
    parser.add_argument("--task", default="binary", choices=["binary", "3class"])
    parser.add_argument("--out", type=Path, default=Path("outputs/phase3/label_audit"))
    args = parser.parse_args()
    if args.step == "audit":
        step_audit(args.out)
    elif args.step == "select":
        step_select(args.task)
    else:
        step_freeze(args.task)


if __name__ == "__main__":
    main()
