"""Cross entropy and focal loss; class weights use training labels only."""

import torch
from torch.nn import functional as F


def classification_loss(logits, labels, *, weights=None, focal_gamma=0.0):
    nll = F.cross_entropy(logits, labels, reduction="none")
    loss = (1 - torch.softmax(logits, 1).gather(1, labels[:, None]).squeeze(1)) ** focal_gamma * nll
    if weights is not None:
        loss = loss * weights[labels]
    return loss.mean()
