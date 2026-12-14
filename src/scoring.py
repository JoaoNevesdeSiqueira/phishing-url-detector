"""Reproduce scikit-learn tree traversal using a JSON artifact."""

from struct import pack, unpack

from .features import NAMES


def score(trees, values):
    # scikit-learn compares float32 inputs against float64 thresholds.
    row = unpack(f"{len(values)}f", pack(f"{len(values)}f", *values))
    changes = [0.0] * len(NAMES)
    total = base = 0.0
    for tree in trees:
        node = tree[0]
        base += node[4]
        while node[0] >= 0:
            feature, threshold, left, right, before = node
            node = tree[left if row[feature] <= threshold else right]
            changes[feature] += node[4] - before
        total += node[4]
    size = len(trees)
    return total / size, base / size, [v / size for v in changes]
