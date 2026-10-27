"""Training-only majority, stratified random and simple image-change baselines."""

import numpy as np
from sklearn.linear_model import LogisticRegression


def prior_predictions(training_labels, count, classes, *, stratified=False, seed=17):
    counts = np.bincount(training_labels, minlength=classes).astype(float)
    if not counts.sum():
        raise ValueError("Training labels required")
    prediction = (
        np.random.default_rng(seed).choice(classes, count, p=counts / counts.sum())
        if stratified
        else np.repeat(counts.argmax(), count)
    )
    return np.eye(classes)[prediction]


def difference_features(dataset):
    result = []
    for row in dataset:
        difference = (row["post"] - row["pre"]).abs().numpy()
        result.append(np.r_[difference.mean((1, 2)), difference.std((1, 2))])
    return np.array(result)


def fit_difference(training_dataset):
    model = LogisticRegression(max_iter=300, random_state=17)
    return model.fit(
        difference_features(training_dataset),
        [row["label_index"] for row in training_dataset.records],
    )
