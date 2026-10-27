"""Cached RGB crop dataset with explicit scientific-use metadata."""

import json
from pathlib import Path

import torch
from PIL import Image
from torch.utils.data import Dataset

from .transforms import transform_pair


class BuildingDataset(Dataset):
    def __init__(self, manifest, split, size=224, augment=False, seed=17, context_dim=0):
        self.path = Path(manifest)
        self.root = self.path.parent.resolve()
        self.records = [
            row for row in json.loads(self.path.read_text()) if row["dataset_split"] == split
        ]
        self.size, self.augment, self.seed = size, augment, seed
        self.context_dim, self.epoch = context_dim, 0

    def __len__(self):
        return len(self.records)

    def asset(self, name):
        path = (self.root / name).resolve()
        if not path.is_relative_to(self.root):
            raise ValueError("Asset escapes dataset directory")
        return path

    def __getitem__(self, index):
        row = self.records[index]
        with Image.open(self.asset(row["pre_image_path"])) as image:
            pre = image.convert("RGB")
        with Image.open(self.asset(row["post_image_path"])) as image:
            post = image.convert("RGB")
        if row.get("mask_path"):
            with Image.open(self.asset(row["mask_path"])) as image:
                mask = image.convert("L")
        else:
            mask = Image.new("L", pre.size)
        pre, post, mask = transform_pair(
            pre,
            post,
            mask,
            self.size,
            augment=self.augment,
            seed=self.seed + self.epoch * 1000003 + index,
        )
        context = row.get("context", []) if self.context_dim else []
        if context and len(context) != self.context_dim:
            raise ValueError("Context dimension does not match configuration")
        return {
            "pre": pre,
            "post": post,
            "mask": mask,
            "context": torch.tensor(context or [0.0] * self.context_dim, dtype=torch.float32),
            "label": torch.tensor(row["label_index"], dtype=torch.long),
            "record_id": row["record_id"],
            "building_id": row["building_id"],
            "fire_id": row["fire_id"],
            "structure_type": row.get("structure_type", "unknown"),
            "structure_index": torch.tensor(row.get("structure_index", 0), dtype=torch.long),
            "quality_flags": json.dumps(row.get("quality_flags", [])),
            "nasa_auxiliary_features": json.dumps(row.get("nasa_auxiliary_features", {})),
            "taxonomy": row.get("taxonomy", "unknown"),
            "mask_present": bool(row.get("mask_path")),
            "context_present": bool(context),
        }
