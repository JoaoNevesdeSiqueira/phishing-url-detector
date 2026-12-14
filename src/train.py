"""Reproduce the evaluation and export a data-only forest."""

import csv
import hashlib
import json
from io import TextIOWrapper
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .features import NAMES, extract

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (
    "https://archive.ics.uci.edu/static/public/967/phiusiil+phishing+url+dataset.zip"
)
DIGEST = "0a639fd03aea6308c5b1c10c92aa23c2ce1505447a9137271865cd0badc9a59a"
SEED = 42


def dataset():
    path = ROOT / "data/source.zip"
    path.parent.mkdir(exist_ok=True)
    if not path.exists():
        with urlopen(SOURCE, timeout=90) as response:
            body = response.read()
        if hashlib.sha256(body).hexdigest() != DIGEST:
            raise ValueError("Unexpected download")
        path.write_bytes(body)
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Source changed")
    with (
        ZipFile(path) as archive,
        archive.open("PhiUSIIL_Phishing_URL_Dataset.csv") as f,
    ):
        yield from csv.DictReader(TextIOWrapper(f, encoding="utf-8-sig", newline=""))


def prepare(records):
    rows, labels, groups = [], [], []
    seen = {}
    rejected = [0, 0]
    total = 0
    for record in records:
        total += 1
        url = record["URL"]
        label = {"0": 1, "1": 0}[record["label"]]
        if url in seen:
            if seen[url] != label:
                raise ValueError("Conflicting labels")
            continue
        seen[url] = label
        try:
            group, values = extract(url)
        except ValueError:
            rejected[label] += 1
            continue
        rows.append(values)
        labels.append(label)
        groups.append(group)
    return (
        np.asarray(rows, dtype=np.float32),
        np.array(labels),
        np.array(groups),
        dict(total=total, duplicates=total - len(seen), invalid=rejected),
    )


def split(x, y, g):
    train, test = next(
        GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=SEED).split(x, y, g)
    )
    if set(g[train]) & set(g[test]):
        raise ValueError("Domain leakage")
    return train, test


def metrics(y, scores):
    pred = scores >= 0.5
    return dict(
        precision=precision_score(y, pred),
        recall=recall_score(y, pred),
        f1=f1_score(y, pred),
        auc=roc_auc_score(y, scores),
        matrix=confusion_matrix(y, pred).tolist(),
    )


def export(forest):
    trees = []
    for est in forest.estimators_:
        t = est.tree_
        trees.append(
            [
                [int(f), float(th), int(left), int(right), float(v[0, 1] / v.sum())]
                for f, th, left, right, v in zip(
                    t.feature,
                    t.threshold,
                    t.children_left,
                    t.children_right,
                    t.value,
                    strict=True,
                )
            ]
        )
    return {"features": list(NAMES), "trees": trees}


def main():
    x, y, g, report = prepare(dataset())
    train, test = split(x, y, g)
    for name, idx in [("train", train), ("test", test)]:
        report[name] = dict(
            rows=len(idx), phishing=int(y[idx].sum()), groups=len(set(g[idx]))
        )
    print(report, flush=True)
    baseline = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
    forest = RandomForestClassifier(
        n_estimators=64, max_depth=10, min_samples_leaf=25, n_jobs=2, random_state=SEED
    )
    for name, clf in [("baseline", baseline), ("forest", forest)]:
        clf.fit(x[train], y[train])
        scores = clf.predict_proba(x[test])[:, 1]
        report[name] = metrics(y[test], scores)
        print(name, report[name], flush=True)
    report["importance"] = dict(
        zip(NAMES, forest.feature_importances_.tolist(), strict=True)
    )
    model = export(forest)
    from .scoring import score

    served = np.array([score(model["trees"], row)[0] for row in x[test]])
    np.testing.assert_allclose(served, scores, atol=1e-12, rtol=0)
    report["max_score_error"] = float(np.abs(served - scores).max())
    _, indices, counts = np.unique(g[test], return_inverse=True, return_counts=True)
    major = indices == counts.argmax()
    report["largest_group"] = {
        "rows": int(major.sum()),
        "phishing": int(y[test][major].sum()),
        "missed": int(((served[major] < 0.5) & (y[test][major] == 1)).sum()),
    }
    report["forest_domain_weighted_recall"] = recall_score(
        y[test], served >= 0.5, sample_weight=1 / counts[indices]
    )
    (ROOT / "model").mkdir(exist_ok=True)
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "model/forest.json").write_text(
        json.dumps(model, separators=(",", ":")) + "\n", encoding="utf8"
    )
    (ROOT / "reports/metrics.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf8"
    )


if __name__ == "__main__":
    main()
