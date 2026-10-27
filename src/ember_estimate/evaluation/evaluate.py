"""Evaluate a fixed checkpoint; calibration is optional and isolated from final tests."""

import argparse
import hashlib
import json
from pathlib import Path

import torch
from torch.utils.data import DataLoader

from ..data.datasets import BuildingDataset
from ..data.splits import image_digest, validate_splits
from ..data.validation import validate_training_records
from ..models.siamese import DamageClassifier
from ..training.checkpointing import load_checkpoint
from ..training.engine import predict
from ..training.train import read_config
from .calibration import fit_temperature
from .error_analysis import grouped_metrics, review_prediction
from .metrics import classification_metrics


def evaluate(config, checkpoint_path):
    manifest = Path(config["manifest"])
    records = json.loads(manifest.read_text())
    external = config.get("external_evaluation", False)
    gate = validate_training_records(
        records,
        scientific=config.get("scientific", False),
        classes=config["model"]["classes"],
        root=manifest.parent,
        require_development_splits=not external,
    )
    checkpoint = load_checkpoint(checkpoint_path)
    checkpoint_digest = hashlib.sha256(Path(checkpoint_path).read_bytes()).hexdigest()
    model_version = (
        config["model"]["backbone"] + "-" + config["model"]["mode"] + "-" + checkpoint_digest[:12]
    )
    development_path = Path(checkpoint["config"]["manifest"])
    development_hash = hashlib.sha256(development_path.read_bytes()).hexdigest()
    if development_hash != checkpoint["dataset_sha256"]:
        raise ValueError("Original development manifest changed")
    development = json.loads(development_path.read_text())
    taxonomy = checkpoint.get("taxonomy", development[0]["taxonomy"])
    if any(row["taxonomy"] != taxonomy for row in records):
        raise ValueError("No automatic cross-source damage-taxonomy mapping")
    if checkpoint["config"]["model"] != config["model"]:
        raise ValueError("Checkpoint architecture/task differs from evaluation configuration")
    if checkpoint["dataset_sha256"] != hashlib.sha256(manifest.read_bytes()).hexdigest():
        protocol = config.get("protocol")
        if (
            not external
            or not protocol
            or hashlib.sha256(Path(protocol).read_bytes()).hexdigest()
            != checkpoint.get("protocol_sha256")
        ):
            raise ValueError("External evaluation needs the unchanged preregistered protocol")
        if any(row["dataset_split"] != "test" for row in records):
            raise ValueError("External final evaluation manifest must be test-only")
        validate_splits(development + records)
        fingerprints = []
        for root, rows in [(development_path.parent, development), (manifest.parent, records)]:
            fingerprints.append(
                {
                    image_digest(root / row[field])
                    for row in rows
                    for field in ("pre_image_path", "post_image_path")
                }
            )
        if fingerprints[0] & fingerprints[1]:
            raise ValueError("External evaluation reuses development image content")
    model = DamageClassifier(**(config["model"] | {"pretrained": False}))
    model.load_state_dict(checkpoint["model"])
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    torch.set_num_threads(config.get("cpu_threads", 2))
    kwargs = {
        "size": config.get("image_size", 224),
        "context_dim": config["model"].get("context_dim", 0),
    }
    split = config.get("split", "test")
    dataset = BuildingDataset(manifest, split, **kwargs)
    loader = DataLoader(dataset, batch_size=config.get("batch_size", 4), shuffle=False)
    logits, labels, identifiers = predict(model, loader, device)
    temperature, calibrated = 1.0, False
    if config.get("fit_temperature"):
        calibration = BuildingDataset(manifest, "calibration", **kwargs)
        calibration_logits, calibration_labels, _ = predict(
            model, DataLoader(calibration, batch_size=config.get("batch_size", 4)), device
        )
        temperature = fit_temperature(calibration_logits, calibration_labels)
        calibrated = True
    probabilities = (logits / temperature).softmax(1).numpy()
    output = Path(config.get("evaluation_output", "outputs/evaluation"))
    output.mkdir(parents=True, exist_ok=False)
    result = {
        "model_version": model_version,
        "checkpoint_sha256": checkpoint_digest,
        "dataset_version": config.get("dataset_version", "unverified"),
        "dataset_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
        "taxonomy": taxonomy,
        "kind": "scientific" if gate["scientific"] else "software_smoke_only",
        "split": split,
        "gate": gate,
        "temperature": temperature,
        "calibration_status": "fitted_on_calibration_only" if calibrated else "unfitted",
        "metrics": classification_metrics(labels, probabilities),
        "by_event": grouped_metrics(labels, probabilities, [r["fire_id"] for r in dataset.records]),
        "by_type": grouped_metrics(
            labels, probabilities, [r.get("structure_type", "unknown") for r in dataset.records]
        ),
    }
    predictions = []
    for row, identifier, probability in zip(
        dataset.records, identifiers, probabilities, strict=True
    ):
        prediction = review_prediction(
            probability,
            quality_flags=row.get("quality_flags", []),
            model_version=model_version,
            dataset_version=config.get("dataset_version", "unverified"),
            synthetic=row.get("synthetic", False),
            calibrated=calibrated,
        )
        predictions.append(
            {"record_id": identifier, "true_class_index": row["label_index"], **prediction}
        )
    (output / "metrics.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    (output / "predictions.json").write_text(json.dumps(predictions, indent=2) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--checkpoint", required=True, type=Path)
    parser.add_argument("--output", type=Path, help="Fresh evaluation directory")
    args = parser.parse_args()
    config = read_config(args.config)
    if args.output:
        config["evaluation_output"] = str(args.output)
    result = evaluate(config, args.checkpoint)
    print(result["kind"], "records", result["metrics"]["records"])


if __name__ == "__main__":
    main()
