"""Atomic local checkpoints. Only load checkpoints you created or otherwise trust."""

import os
from pathlib import Path

import torch


def save_checkpoint(path, model, optimizer, **metadata):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    torch.save(
        {
            "model": model.state_dict(),
            "optimizer": optimizer.state_dict(),
            "rng_torch": torch.get_rng_state(),
            **metadata,
        },
        temporary,
    )
    os.replace(temporary, path)


def load_checkpoint(path):
    return torch.load(path, map_location="cpu", weights_only=True)
