import json

import numpy as np
import pytest
from sklearn.ensemble import RandomForestClassifier

from src.features import NAMES
from src.scoring import score
from src.train import export, metrics, prepare, split


def test_cleaning_and_split():
    records = [
        dict(URL=f"https://{sub}.site{i}.org", label=str(i % 2))
        for sub in ["www", "mail"]
        for i in range(20)
    ]
    x, y, g, info = prepare(records + [records[0], dict(URL="", label="1")])
    assert info == dict(total=42, duplicates=1, invalid=[1, 0])
    assert y[:2].tolist() == [1, 0]
    a, b = split(x, y, g)
    assert not set(g[a]).intersection(g[b])
    assert len(a) + len(b) == 40
    with pytest.raises(ValueError):
        prepare([records[0], records[0] | {"label": "1"}])


def test_metrics():
    m = metrics([0, 0, 1, 1], np.array([0.1, 0.5, 0.7, 0.2]))
    assert m["matrix"] == [[1, 1], [1, 1]]
    assert m["f1"] == 0.5


def test_export_and_explanation():
    x = np.random.default_rng(42).random((150, len(NAMES)))
    y = x[:, 0] + x[:, 2] > 1
    forest = RandomForestClassifier(n_estimators=7, random_state=42).fit(x, y)
    trees = json.loads(json.dumps(export(forest)))["trees"]
    for row, expected in zip(x, forest.predict_proba(x)[:, 1], strict=True):
        actual, base, changes = score(trees, row)
        assert actual == pytest.approx(expected)
        assert base + sum(changes) == pytest.approx(actual)


def test_training_offline(monkeypatch, tmp_path):
    from src import train

    records = [
        dict(
            URL=f"https://site{i}.org/" + ("login/" if i % 2 else ""), label=str(i % 2)
        )
        for i in range(600)
    ]
    monkeypatch.setattr(train, "ROOT", tmp_path)
    monkeypatch.setattr(train, "dataset", lambda: iter(records))
    train.main()
    report = json.loads((tmp_path / "reports/metrics.json").read_text())
    assert report["max_score_error"] < 1e-12
    assert report["train"]["groups"] + report["test"]["groups"] == 600
