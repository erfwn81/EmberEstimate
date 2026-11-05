"""One shared encoder; paired features preserve before, after and absolute change."""

import copy

import torch
from torch import nn

from .backbones import encoder
from .heads import classification_head


class DamageClassifier(nn.Module):
    def __init__(
        self,
        backbone="resnet18",
        classes=5,
        mode="paired",
        pretrained=False,
        use_mask=False,
        context_dim=0,
        structure_classes=0,
        mask_channel=False,
        domain_bn=False,
    ):
        super().__init__()
        if mode not in {"post", "pre", "difference", "paired"}:
            raise ValueError("Unknown input mode")
        if use_mask and mask_channel:
            raise ValueError("Choose mask multiplication or a mask channel, not both")
        self.encoder, features = encoder(backbone, pretrained, mask_channel)
        self.mode, self.use_mask, self.context_dim = mode, use_mask, context_dim
        self.mask_channel = mask_channel
        self.pre_encoder = None
        if domain_bn and mode == "paired":
            # Shared convolution/linear weights, separate BatchNorm for pre and post images:
            # one set of running statistics cannot describe two sensors (NAIP vs Maxar).
            self.pre_encoder = copy.deepcopy(self.encoder)
            for (_, pre_module), (_, module) in zip(self.pre_encoder.named_modules(),
                                                    self.encoder.named_modules(), strict=True):
                if isinstance(module, nn.modules.batchnorm._BatchNorm):
                    continue
                for name, parameter in list(module.named_parameters(recurse=False)):
                    setattr(pre_module, name, parameter)
        self.structure = nn.Embedding(structure_classes, 4) if structure_classes else None
        dimension = features * (3 if mode == "paired" else 1)
        dimension += context_dim + 1 if context_dim else 0
        dimension += 4 if self.structure is not None else 0
        self.head = classification_head(dimension, classes)

    def forward(self, batch):
        pre, post = batch["pre"], batch["post"]
        if self.use_mask:
            pre, post = pre * batch["mask"], post * batch["mask"]
        def encode(image, network=None):
            if self.mask_channel:
                image = torch.cat([image, batch["mask"]], dim=1)
            return (network or self.encoder)(image)

        if self.mode == "paired":
            a, b = encode(pre, self.pre_encoder), encode(post)
            features = torch.cat([a, b, (b - a).abs()], dim=1)
        else:
            image = {"pre": pre, "post": post, "difference": (post - pre).abs()}[self.mode]
            features = encode(image)
        extra = [features]
        if self.context_dim:
            extra.extend([batch["context"], batch["context_present"].float().reshape(-1, 1)])
        if self.structure is not None:
            extra.append(self.structure(batch["structure_index"]))
        return self.head(torch.cat(extra, dim=1))
