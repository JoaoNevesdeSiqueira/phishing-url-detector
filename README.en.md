# ![Phishing URL triage](docs/img/cover-en.svg)

A local FastAPI demo scores URL text without fetching pages or resolving addresses. Run `uv run --locked --no-dev uvicorn src.api:app --port 8525 --no-access-log` and open [the demo](http://127.0.0.1:8525/).

The [UCI PhiUSIIL dataset](https://archive.ics.uci.edu/dataset/967/phiusiil%2Bphishing%2Burl%2Bdataset) by Prasad and Chandra is licensed under CC BY 4.0. We grouped inputs by domain before splitting. The random forest achieved 91.03% precision, 62.34% recall, 74.00% F1 and 0.8617 ROC-AUC. Logistic regression achieved higher ROC-AUC at 0.8987. Inverse group-size weighting reduced forest recall to 44.05%.

Use only for educational review. A low score cannot establish safety. See the [model card](MODEL_CARD.md), [metrics](reports/metrics.json) and [Portuguese documentation](README.md).
