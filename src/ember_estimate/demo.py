"""Entirely fictional demonstration records and geometry images."""

import numpy as np
from PIL import Image, ImageDraw

from .evaluation.error_analysis import review_prediction

CLASSES = ["No visible damage", "Affected", "Minor", "Major", "Destroyed"]
WARNING = (
    "EmberEstimate provides preliminary research estimates from visible overhead imagery "
    "and auxiliary data. It is not an engineering inspection, property appraisal, "
    "insurance-adjustment decision or final determination of loss."
)


def demo_records():
    rows = []
    for event, latitude, longitude in [("Eaton", 34.19, -118.13), ("Palisades", 34.05, -118.53)]:
        for index in range(10):
            label, confidence = index % 5, 0.45 + (index % 5) * 0.1
            p = [(1 - confidence) / 4] * 5
            p[label] = confidence
            prediction = review_prediction(
                p,
                alignment="accept",
                association="matched",
                model_version="fictional-demo-no-trained-model",
                dataset_version="synthetic-app-v1",
                synthetic=True,
            )
            rows.append(
                {
                    "id": f"DEMO-{event.upper()}-{index + 1:02d}",
                    "event": event,
                    "latitude": latitude + index // 5 * 0.002,
                    "longitude": longitude + index % 5 * 0.002,
                    "structure_type": [
                        "Fictional residence",
                        "Fictional accessory",
                        "Fictional school",
                    ][index % 3],
                    "damage": CLASSES[label],
                    "prediction": prediction,
                    "confidence": confidence,
                    "synthetic": True,
                    "local_row": None,
                }
            )
    return rows


def demo_images(identifier):
    seed = sum(identifier.encode())
    background = np.random.default_rng(seed).integers(35, 70, (128, 128, 3), dtype=np.uint8)
    pre = Image.fromarray(background)
    draw = ImageDraw.Draw(pre)
    draw.rectangle((24, 30, 103, 97), fill="#e6c17a", outline="#faf3dd", width=3)
    post = pre.copy()
    draw = ImageDraw.Draw(post)
    draw.line((25, 31, 101, 96), fill="#f66b4c", width=7)
    mask = Image.new("L", (128, 128))
    ImageDraw.Draw(mask).rectangle((24, 30, 103, 97), fill=255)
    return pre, post, mask
