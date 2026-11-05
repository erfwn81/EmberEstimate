"""Torchvision feature encoders; pretrained downloads are explicit opt-in."""

import torch
from torch import nn
from torchvision import models


def first_conv_parent(model, name):
    if name == "resnet18":
        return model, "conv1"
    return model.features[0], "0"


def add_input_channel(model, name):
    """Accept a fourth (footprint mask) channel; its weights start at zero so pretrained
    RGB behaviour is unchanged at initialisation."""
    parent, attribute = first_conv_parent(model, name)
    old = getattr(parent, attribute)
    new = nn.Conv2d(old.in_channels + 1, old.out_channels, old.kernel_size, old.stride,
                    old.padding, old.dilation, old.groups, old.bias is not None)
    with torch.no_grad():
        new.weight.zero_()
        new.weight[:, : old.in_channels] = old.weight
        if old.bias is not None:
            new.bias.copy_(old.bias)
    setattr(parent, attribute, new)
    return model


def encoder(name="resnet18", pretrained=False, mask_channel=False):
    if name == "tiny":
        return nn.Sequential(
            nn.Conv2d(3, 8, 3, padding=1),
            nn.ReLU(),
            nn.AvgPool2d(2),
            nn.Conv2d(8, 16, 3, padding=1),
            nn.ReLU(),
            nn.AdaptiveAvgPool2d(1),
            nn.Flatten(),
        ), 16
    if name not in {"resnet18", "efficientnet_b0", "mobilenet_v3_small"}:
        raise ValueError("Unsupported backbone")
    weights = models.get_model_weights(name).DEFAULT if pretrained else None
    model = models.get_model(name, weights=weights)
    if mask_channel:
        add_input_channel(model, name)
    if name == "resnet18":
        dimension, model.fc = model.fc.in_features, nn.Identity()
    else:
        dimension = (
            model.classifier[-1].in_features
            if name == "efficientnet_b0"
            else model.classifier[0].in_features
        )
        model.classifier = nn.Identity()
    return model, dimension
