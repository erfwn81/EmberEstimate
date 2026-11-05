"""Phase 3 (.npz) building crops: pre, post and footprint mask with paired augmentation.

Records come from a frozen emberestimate-palisades version. Labels are the DINS-derived
``y_binary`` / ``y_3class``; nothing is relabelled from imagery.
"""

import json
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import Dataset

TASKS = {"binary": ("y_binary", [0, 1]),
         "3class": ("y_3class", ["no_damage", "damaged", "destroyed"])}
MEAN = np.array([0.485, 0.456, 0.406], np.float32)[:, None, None]
STD = np.array([0.229, 0.224, 0.225], np.float32)[:, None, None]


def load_records(version_dir, variant="uniform_naip"):
    path = Path(version_dir) / variant / "records.json"
    return json.loads(path.read_text()), Path(version_dir)


def select(records, splits, tiers):
    return [r for r in records if r["dataset_split"] in splits and r["tier"] in tiers]


def label_index(record, task):
    field, values = TASKS[task]
    return values.index(record[field])


def color_jitter(image, rng, strength=0.2):
    """Brightness, contrast and saturation jitter on a (3, H, W) float image in [0, 1]."""
    brightness = 1 + rng.uniform(-strength, strength)
    contrast = 1 + rng.uniform(-strength, strength)
    saturation = 1 + rng.uniform(-strength, strength)
    image = image * brightness
    mean = image.mean()
    image = (image - mean) * contrast + mean
    gray = image.mean(0, keepdims=True)
    image = (image - gray) * saturation + gray
    return np.clip(image, 0, 1)


def translate(image, dx, dy):
    """Integer translation with zero fill (no wrap-around), for (C, H, W) arrays."""
    result = np.zeros_like(image)
    height, width = image.shape[1:]
    src_y = slice(max(0, -dy), min(height, height - dy))
    src_x = slice(max(0, -dx), min(width, width - dx))
    dst_y = slice(max(0, dy), min(height, height + dy))
    dst_x = slice(max(0, dx), min(width, width + dx))
    result[:, dst_y, dst_x] = image[:, src_y, src_x]
    return result


def augment(pre, post, mask, rng, jitter_px=10, color=True):
    """Same flips/90° rotations for all inputs; independent colour jitter; pre-vs-post shift."""
    if rng.random() < 0.5:
        pre, post, mask = pre[:, :, ::-1], post[:, :, ::-1], mask[:, :, ::-1]
    if rng.random() < 0.5:
        pre, post, mask = pre[:, ::-1], post[:, ::-1], mask[:, ::-1]
    turns = int(rng.integers(4))
    pre, post, mask = (np.rot90(a, turns, axes=(1, 2)) for a in (pre, post, mask))
    if color:
        pre, post = color_jitter(pre, rng), color_jitter(post, rng)
    if jitter_px:
        dx, dy = (int(v) for v in rng.integers(-jitter_px, jitter_px + 1, 2))
        pre = translate(np.ascontiguousarray(pre), dx, dy)
    return (np.ascontiguousarray(a) for a in (pre, post, mask))


class Phase3Dataset(Dataset):
    def __init__(self, records, root, task="binary", train=False, seed=17, jitter_px=10,
                 pre_key="pre"):
        if task not in TASKS:
            raise ValueError(f"Unknown task {task}")
        self.records, self.root = list(records), Path(root).resolve()
        self.task, self.train, self.seed = task, train, seed
        self.jitter_px, self.pre_key, self.epoch = jitter_px, pre_key, 0
        self.labels = [label_index(r, task) for r in self.records]

    def __len__(self):
        return len(self.records)

    def __getitem__(self, index):
        row = self.records[index]
        path = (self.root / row["pre_image_path"]).resolve()
        if not path.is_relative_to(self.root):
            raise ValueError("Asset escapes dataset directory")
        with np.load(path) as crop:
            pre = crop[self.pre_key].astype(np.float32) / 255
            post = crop["post"].astype(np.float32) / 255
            mask = crop["mask"].astype(np.float32)
        if self.train:
            rng = np.random.default_rng((self.seed, self.epoch, index))
            pre, post, mask = augment(pre, post, mask, rng, self.jitter_px)
        return {"pre": torch.from_numpy((pre - MEAN) / STD),
                "post": torch.from_numpy((post - MEAN) / STD),
                "mask": torch.from_numpy(mask),
                "label": torch.tensor(self.labels[index], dtype=torch.long),
                "record_id": row["record_id"]}
