"""Post-image baseline using the same encoder/head family as paired comparisons."""

from .siamese import DamageClassifier


def post_only(**kwargs):
    return DamageClassifier(mode="post", **kwargs)
