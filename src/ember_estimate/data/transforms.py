"""Joint, deterministic geometric transforms for paired images and masks."""

import numpy as np
import torch
from PIL import Image


def transform_pair(pre, post, mask, size, *, augment=False, seed=0):
    pre, post = [
        image.convert("RGB").resize((size, size), Image.Resampling.BILINEAR)
        for image in (pre, post)
    ]
    mask = mask.convert("L").resize((size, size), Image.Resampling.NEAREST)
    if augment:
        rng = np.random.default_rng(seed)
        for operation in [Image.Transpose.FLIP_LEFT_RIGHT, Image.Transpose.FLIP_TOP_BOTTOM]:
            if rng.random() < 0.5:
                pre, post, mask = [image.transpose(operation) for image in (pre, post, mask)]
    mean = torch.tensor([0.485, 0.456, 0.406])[:, None, None]
    std = torch.tensor([0.229, 0.224, 0.225])[:, None, None]
    images = [
        (torch.from_numpy(np.array(image, dtype=np.float32)).permute(2, 0, 1) / 255 - mean) / std
        for image in (pre, post)
    ]
    return *images, torch.from_numpy((np.array(mask) > 0).astype(np.float32))[None]
