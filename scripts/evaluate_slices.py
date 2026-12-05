"""Slice-level MAE on the held-out test set for XGBoost and the inductive GNN.

Slices: price quartile, waterfront, latitude band (3 tertile bands).
Output: artifacts/evaluation/slices.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from kingsight.data.dataset import load_raw, load_cleaned, load_splits, FEATURE_COLUMNS
from kingsight.models.tabular import TabularRegressor
from kingsight.models.graph import GraphRegressor


def mae_usd(y_true_log: np.ndarray, y_pred_log: np.ndarray) -> float:
    return float(np.mean(np.abs(np.exp(y_true_log) - np.exp(y_pred_log))))


def main() -> None:
    raw = load_raw()
    cleaned = load_cleaned()
    splits = load_splits()
    test_idx = np.array(splits["test"], dtype=np.int64)

    xgb = TabularRegressor.load()
    gnn = GraphRegressor.load()

    # Features as stored in kc_cleaned_data.csv:
    # zipcode = raw ZIP integer, other 17 columns = z-scored.
    # Both XGBoost and GNN expect this format directly (no extra scaling).
    features_all = cleaned.loc[:, FEATURE_COLUMNS].to_numpy(dtype=np.float64)
    log_price = cleaned["log_price"].to_numpy(dtype=np.float64)
    price_usd = np.exp(log_price)

    # Raw lat/long for GNN coordinate lookup
    lat = raw["lat"].to_numpy(dtype=np.float64)
    lon = raw["long"].to_numpy(dtype=np.float64)

    test_features = features_all[test_idx]
    test_log = log_price[test_idx]
    test_price = price_usd[test_idx]
    test_lat = lat[test_idx]
    test_lon = lon[test_idx]
    # Use raw waterfront (0/1 integer) for slice masks; cleaned version is z-scored
    waterfront = raw["waterfront"].to_numpy(dtype=np.float64)[test_idx]

    # --- predictions ---
    print(f"Computing XGBoost predictions for {len(test_idx)} test homes …")
    xgb_pred = np.array([xgb.predict_log_price(test_features[i]) for i in range(len(test_idx))])

    print(f"Computing GNN predictions for {len(test_idx)} test homes …")
    gnn_pred = np.array([
        gnn.predict_log_price(test_features[i], test_lat[i], test_lon[i])
        for i in range(len(test_idx))
    ])

    rows: list[dict] = []

    # --- Price quartile slices ---
    quartile_bounds = np.percentile(test_price, [25, 50, 75])
    quartile_labels = ["Q1 (lowest)", "Q2", "Q3", "Q4 (highest)"]
    quartile_masks = [
        test_price <= quartile_bounds[0],
        (test_price > quartile_bounds[0]) & (test_price <= quartile_bounds[1]),
        (test_price > quartile_bounds[1]) & (test_price <= quartile_bounds[2]),
        test_price > quartile_bounds[2],
    ]
    for label, mask in zip(quartile_labels, quartile_masks):
        n = int(mask.sum())
        rows.append({"slice_type": "price_quartile", "slice": label, "model_id": "xgboost", "n": n, "mae_usd": mae_usd(test_log[mask], xgb_pred[mask])})
        rows.append({"slice_type": "price_quartile", "slice": label, "model_id": "gnn_inductive", "n": n, "mae_usd": mae_usd(test_log[mask], gnn_pred[mask])})

    # --- Waterfront slices ---
    for wf_val, wf_label in [(0, "non-waterfront"), (1, "waterfront")]:
        mask = waterfront == wf_val
        n = int(mask.sum())
        if n > 0:
            rows.append({"slice_type": "waterfront", "slice": wf_label, "model_id": "xgboost", "n": n, "mae_usd": mae_usd(test_log[mask], xgb_pred[mask])})
            rows.append({"slice_type": "waterfront", "slice": wf_label, "model_id": "gnn_inductive", "n": n, "mae_usd": mae_usd(test_log[mask], gnn_pred[mask])})

    # --- Latitude band slices (3 tertile bands on test lat) ---
    lat_bounds = np.percentile(test_lat, [33.3, 66.7])
    lat_labels = [f"south (lat<={lat_bounds[0]:.3f})", f"central ({lat_bounds[0]:.3f}<lat<={lat_bounds[1]:.3f})", f"north (lat>{lat_bounds[1]:.3f})"]
    lat_masks = [
        test_lat <= lat_bounds[0],
        (test_lat > lat_bounds[0]) & (test_lat <= lat_bounds[1]),
        test_lat > lat_bounds[1],
    ]
    for label, mask in zip(lat_labels, lat_masks):
        n = int(mask.sum())
        rows.append({"slice_type": "latitude_band", "slice": label, "model_id": "xgboost", "n": n, "mae_usd": mae_usd(test_log[mask], xgb_pred[mask])})
        rows.append({"slice_type": "latitude_band", "slice": label, "model_id": "gnn_inductive", "n": n, "mae_usd": mae_usd(test_log[mask], gnn_pred[mask])})

    out_dir = ROOT / "artifacts" / "evaluation"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "slices.json").write_text(json.dumps(rows, indent=2))
    print(f"Wrote {len(rows)} rows to {out_dir / 'slices.json'}")
    for r in rows:
        print(f"  {r['slice_type']:15s} {r['slice']:40s} {r['model_id']:14s} n={r['n']:4d} mae=${r['mae_usd']:,.0f}")


if __name__ == "__main__":
    main()
