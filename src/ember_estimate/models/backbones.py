"""Torchvision feature encoders; pretrained downloads are explicit opt-in."""

from torch import nn
from torchvision import models


def encoder(name="resnet18", pretrained=False):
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
