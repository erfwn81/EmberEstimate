"""Temperature scaling on a declared non-test calibration split."""

import torch
from torch.nn import functional as F


def fit_temperature(logits, labels, *, split="calibration"):
    if split != "calibration":
        raise ValueError("Use an explicit calibration split, never final tests")
    logits, labels = logits.detach().float(), torch.as_tensor(labels, dtype=torch.long)
    if logits.ndim != 2 or len(logits) != len(labels) or len(torch.unique(labels)) < 2:
        raise ValueError("Calibration needs finite logits and at least two observed classes")
    if not torch.isfinite(logits).all():
        raise ValueError("Invalid logits")
    log_temperature = torch.zeros((), requires_grad=True)
    optimizer = torch.optim.LBFGS([log_temperature], lr=0.1, max_iter=50)

    def closure():
        optimizer.zero_grad()
        loss = F.cross_entropy(logits / log_temperature.clamp(-3, 3).exp(), labels)
        loss.backward()
        return loss

    optimizer.step(closure)
    temperature = float(log_temperature.detach().clamp(-3, 3).exp())
    if F.cross_entropy(logits / temperature, labels) > F.cross_entropy(logits, labels):
        return 1.0
    return temperature
