"""Classification and calibration metrics with explicit support/undefined handling."""

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score


def classification_metrics(labels, probabilities, severe_classes=None, bins=15):
    y, p = np.asarray(labels, dtype=int), np.asarray(probabilities, dtype=float)
    if p.ndim != 2 or len(y) != len(p) or not len(y):
        raise ValueError("Nonempty labels and N x C probabilities required")
    if not np.isfinite(p).all() or (p < 0).any() or not np.allclose(p.sum(1), 1, atol=1e-5):
        raise ValueError("Finite nonnegative normalized probabilities required")
    classes = p.shape[1]
    if ((y < 0) | (y >= classes)).any():
        raise ValueError("Label outside declared classes")
    predicted = p.argmax(1)
    confusion = np.zeros((classes, classes), dtype=int)
    np.add.at(confusion, (y, predicted), 1)
    per_class = []
    for index in range(classes):
        support = int(confusion[index].sum())
        predicted_count = int(confusion[:, index].sum())
        # Keep the true-positive count separate so absent classes stay explicit.
        tp = int(confusion[index, index])
        precision = tp / predicted_count if predicted_count else None
        recall = tp / support if support else None
        f1 = 2 * tp / (support + predicted_count) if support else None
        binary = y == index
        valid_ranking = binary.any() and not binary.all()
        per_class.append(
            {
                "class_index": index,
                "support": support,
                "predicted": predicted_count,
                "precision": precision,
                "recall": recall,
                "f1": f1,
                "roc_auc": float(roc_auc_score(binary, p[:, index])) if valid_ranking else None,
                "average_precision": float(average_precision_score(binary, p[:, index]))
                if valid_ranking
                else None,
                "ranking_undefined_reason": None
                if valid_ranking
                else "positive_or_negative_class_absent",
            }
        )
    confidence, correct = p.max(1), predicted == y
    reliability, ece = [], 0.0
    assignments = np.minimum((confidence * bins).astype(int), bins - 1)
    for index in range(bins):
        selected = assignments == index
        n = int(selected.sum())
        accuracy = float(correct[selected].mean()) if n else None
        mean_confidence = float(confidence[selected].mean()) if n else None
        if n:
            ece += n / len(y) * abs(accuracy - mean_confidence)
        reliability.append(
            {"bin": index, "count": n, "accuracy": accuracy, "confidence": mean_confidence}
        )
    severe = severe_classes if severe_classes is not None else [classes - 1]
    actual_severe, predicted_severe = np.isin(y, severe), np.isin(predicted, severe)
    severe_recall = float(predicted_severe[actual_severe].mean()) if actual_severe.any() else None
    supported = [row for row in per_class if row["support"]]
    return {
        "accuracy": float(correct.mean()),
        "macro_f1": float(np.mean([row["f1"] for row in supported])),
        "weighted_f1": float(sum(row["f1"] * row["support"] for row in supported) / len(y)),
        "balanced_accuracy": float(np.mean([row["recall"] for row in supported])),
        "per_class": per_class,
        "confusion_matrix": confusion.tolist(),
        "absent_classes": [row["class_index"] for row in per_class if not row["support"]],
        "macro_scope": "classes_with_true_support; inspect absent_classes",
        "severe_recall": severe_recall,
        "severe_false_negative_rate": 1 - severe_recall if severe_recall is not None else None,
        "severe_undefined_reason": None if severe_recall is not None else "severe_class_absent",
        "brier_score": float(np.mean(np.sum((p - np.eye(classes)[y]) ** 2, axis=1))),
        "nll": float(-np.log(np.clip(p[np.arange(len(y)), y], 1e-12, 1)).mean()),
        "ece": float(ece),
        "reliability": reliability,
        "records": len(y),
    }
