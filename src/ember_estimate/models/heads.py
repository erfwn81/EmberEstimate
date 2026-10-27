"""Classifier head shared across comparable input modes."""

from torch import nn


def classification_head(features, classes):
    return nn.Sequential(nn.Dropout(0.2), nn.Linear(features, classes))
