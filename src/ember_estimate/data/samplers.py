"""Training-label-only class weights and deterministic balanced sampling."""

import torch
from torch.utils.data import WeightedRandomSampler


def class_weights(labels, classes):
    counts = torch.bincount(torch.tensor(labels), minlength=classes).float()
    return torch.where(counts > 0, counts.sum() / (classes * counts.clamp_min(1)), 0.0)


def balanced_sampler(labels, classes, seed=17):
    weights = class_weights(labels, classes)[labels]
    return WeightedRandomSampler(
        weights, len(labels), replacement=True, generator=torch.Generator().manual_seed(seed)
    )
