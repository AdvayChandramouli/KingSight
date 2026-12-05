"""Evaluate baselines for King County log-price prediction.

Steps
-----
1. Load ``data/kc_cleaned_data.csv`` and ``artifacts/splits.json``.
2. Copy XGBoost test metrics directly from ``artifacts/xgboost/manifest.json``
   (no retraining).
3. Fit sklearn LinearRegression on the train split (18 z-scored features →
   log_price) and report test metrics.
4. Compute train-only 8-NN / 5-km neighbor means for grade, sqft_living, and
   building_age (2015 − yr_built) using raw lat/lon from
   ``data/kc_house_data.csv``.
5. Fit XGBRegressor with 21 features (18 original + 3 neighbor means) and
   report test metrics.
6. Write ``artifacts/baselines/manifest.json``.

Usage
-----
    uv run python scripts/evaluate_baselines.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.neighbors import BallTree
from xgboost import XGBRegressor

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from kingsight.models.tabular import FEATURE_COLUMNS  # noqa: E402

DATA_PATH = ROOT / "data" / "kc_cleaned_data.csv"
RAW_DATA_PATH = ROOT / "data" / "kc_house_data.csv"
SPLITS_PATH = ROOT / "artifacts" / "splits.json"
XGB_MANIFEST_PATH = ROOT / "artifacts" / "xgboost" / "manifest.json"
ARTIFACT_DIR = ROOT / "artifacts" / "baselines"

TARGET = "log_price"
BUILDING_AGE_YEAR = 2015  # mirrors graph.py convention


# ---------------------------------------------------------------------------
# Public helper – importable for unit tests
# ---------------------------------------------------------------------------


def compute_neighbor_means(
    lat: np.ndarray,
    lon: np.ndarray,
    features: np.ndarray,
    query_index: np.ndarray,
    train_index: np.ndarray,
    k: int = 8,
    radius_m: float = 5000.0,
    earth_radius_m: float = 6371000.0,
) -> np.ndarray:
    """For each query row, find its k nearest train neighbors within radius_m
    and return the mean of ``features[:, [0, 1, 2]]`` where column 2 is
    ``yr_built`` and is converted to ``building_age = BUILDING_AGE_YEAR - yr_built``
    before averaging.

    Parameters
    ----------
    lat, lon:
        Raw-degree latitude and longitude for every row in the full dataset.
    features:
        Array of shape ``(n_rows, 3)`` with columns ``[grade, sqft_living, yr_built]``
        for every row.
    query_index:
        Row indices to compute means for (may overlap with train_index).
    train_index:
        Row indices that form the neighbor pool.  A query that appears in
        train_index is excluded from its own neighbor candidates (self-exclusion).
    k:
        Maximum number of nearest neighbors to average.
    radius_m:
        Haversine distance cut-off in metres.
    earth_radius_m:
        Earth radius used for the haversine formula.

    Returns
    -------
    np.ndarray of shape ``(len(query_index), 3)``
        Columns are ``[grade_mean, sqft_living_mean, building_age_mean]``.
        A query with no valid neighbors within the radius gets the
        training-set mean as a fallback.
    """
    lat = np.asarray(lat, dtype=np.float64)
    lon = np.asarray(lon, dtype=np.float64)
    features = np.asarray(features, dtype=np.float64)
    query_index = np.asarray(query_index, dtype=np.int64)
    train_index = np.asarray(train_index, dtype=np.int64)

    # Build BallTree on training rows only
    train_lat = lat[train_index]
    train_lon = lon[train_index]
    train_coords = np.radians(np.column_stack([train_lat, train_lon]))
    tree = BallTree(train_coords, metric="haversine")

    # Precompute fallback: training-set mean of [grade, sqft_living, building_age]
    train_feats = features[train_index].copy()
    train_feats[:, 2] = float(BUILDING_AGE_YEAR) - train_feats[:, 2]
    fallback = train_feats.mean(axis=0)

    result = np.empty((len(query_index), 3), dtype=np.float64)

    for i, qi in enumerate(query_index):
        query_coords = np.radians([[lat[qi], lon[qi]]])
        # Request k+1 to handle potential self in the pool
        k_req = min(k + 1, len(train_index))
        dist_rad, local_idx = tree.query(query_coords, k=k_req)
        dist_m = dist_rad[0] * earth_radius_m

        orig_idx = train_index[local_idx[0]]
        # Keep neighbors: within radius AND not the query itself
        valid_mask = (dist_m <= radius_m) & (orig_idx != qi)
        valid_orig = orig_idx[valid_mask][:k]

        if len(valid_orig) == 0:
            result[i] = fallback
        else:
            nbr_feats = features[valid_orig].copy()
            nbr_feats[:, 2] = float(BUILDING_AGE_YEAR) - nbr_feats[:, 2]
            result[i] = nbr_feats.mean(axis=0)

    return result


# ---------------------------------------------------------------------------
# Metric helpers
# ---------------------------------------------------------------------------


def regression_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    """Log-space R², RMSE, MAE plus dollar-space RMSE and MAE after exp."""
    y_true = np.asarray(y_true, dtype=np.float64)
    y_pred = np.asarray(y_pred, dtype=np.float64)
    err = y_pred - y_true
    sst = float(np.sum((y_true - y_true.mean()) ** 2))
    r2 = float("nan") if sst == 0 else float(1.0 - np.sum(err**2) / sst)
    usd_err = np.exp(y_pred) - np.exp(y_true)
    return {
        "r2_log": r2,
        "rmse_log": float(np.sqrt(np.mean(err**2))),
        "mae_log": float(np.mean(np.abs(err))),
        "rmse_usd": float(np.sqrt(np.mean(usd_err**2))),
        "mae_usd": float(np.mean(np.abs(usd_err))),
    }


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------


def main() -> None:
    # ------------------------------------------------------------------
    # 1. Load cleaned data (z-scored features) and raw lat/lon
    # ------------------------------------------------------------------
    print(f"Loading {DATA_PATH} …")
    frame = pd.read_csv(DATA_PATH)
    missing = [c for c in [*FEATURE_COLUMNS, TARGET] if c not in frame.columns]
    if missing:
        raise SystemExit(f"{DATA_PATH} is missing columns: {missing}")

    print(f"Loading raw coordinates from {RAW_DATA_PATH} …")
    raw_frame = pd.read_csv(
        RAW_DATA_PATH,
        usecols=["lat", "long", "grade", "sqft_living", "yr_built"],
    )
    if len(raw_frame) != len(frame):
        raise SystemExit(
            f"Row count mismatch: cleaned CSV has {len(frame)} rows, "
            f"raw CSV has {len(raw_frame)} rows."
        )

    # ------------------------------------------------------------------
    # 2. Load splits
    # ------------------------------------------------------------------
    splits = json.loads(SPLITS_PATH.read_text())
    train_idx = np.asarray(splits["train"], dtype=np.int64)
    val_idx = np.asarray(splits["val"], dtype=np.int64)
    test_idx = np.asarray(splits["test"], dtype=np.int64)
    seed = int(splits.get("seed", 42))
    print(
        f"Split: train={len(train_idx)}, val={len(val_idx)}, test={len(test_idx)}, seed={seed}"
    )

    # ------------------------------------------------------------------
    # 3. Copy XGBoost metrics (no retraining)
    # ------------------------------------------------------------------
    xgb_manifest = json.loads(XGB_MANIFEST_PATH.read_text())
    xgb_m = xgb_manifest["metrics"]
    xgb_metrics: dict[str, float] = {
        "r2_log": float(xgb_m["r2_log"]),
        "rmse_log": float(xgb_m["rmse_log"]),
        "mae_log": float(xgb_m["mae_log"]),
        "rmse_usd": float(xgb_m["rmse_usd"]),
        "mae_usd": float(xgb_m["mae_usd"]),
    }
    print(
        f"XGBoost (baseline):  R²={xgb_metrics['r2_log']:.6f}  "
        f"RMSE_log={xgb_metrics['rmse_log']:.6f}"
    )

    # ------------------------------------------------------------------
    # 4. Linear Regression baseline
    # ------------------------------------------------------------------
    X = frame[FEATURE_COLUMNS].to_numpy(dtype=np.float64)
    y = frame[TARGET].to_numpy(dtype=np.float64)

    print("Fitting LinearRegression …")
    lr = LinearRegression()
    lr.fit(X[train_idx], y[train_idx])
    linear_pred = lr.predict(X[test_idx])
    linear_metrics = regression_metrics(y[test_idx], linear_pred)
    print(
        f"LinearRegression:    R²={linear_metrics['r2_log']:.6f}  "
        f"RMSE_log={linear_metrics['rmse_log']:.6f}"
    )

    # ------------------------------------------------------------------
    # 5. Compute neighbor means for all rows
    # ------------------------------------------------------------------
    lat_raw = raw_frame["lat"].to_numpy(dtype=np.float64)
    lon_raw = raw_frame["long"].to_numpy(dtype=np.float64)
    # 3-column array: [grade, sqft_living, yr_built]  (raw, not z-scored)
    nbr_feat_cols = raw_frame[["grade", "sqft_living", "yr_built"]].to_numpy(dtype=np.float64)

    all_idx = np.arange(len(frame), dtype=np.int64)
    print(
        f"Computing neighbor means for all {len(all_idx)} rows "
        f"(k=8, radius=5 km, train-only pool) …"
    )
    nbr_means = compute_neighbor_means(lat_raw, lon_raw, nbr_feat_cols, all_idx, train_idx)
    print("  neighbor means computed.")

    # ------------------------------------------------------------------
    # 6. XGBoost with 21 features (18 original + 3 neighbor means)
    # ------------------------------------------------------------------
    X_21 = np.concatenate([X, nbr_means], axis=1)

    print("Fitting XGBRegressor (21 features) …")
    xgb_nbr = XGBRegressor(
        n_estimators=500,
        learning_rate=0.05,
        max_depth=6,
        subsample=0.8,
        colsample_bytree=0.8,
        early_stopping_rounds=50,
        random_state=42,
        n_jobs=-1,
    )
    xgb_nbr.fit(
        X_21[train_idx],
        y[train_idx],
        eval_set=[(X_21[val_idx], y[val_idx])],
        verbose=False,
    )
    xgb_nbr_pred = xgb_nbr.predict(X_21[test_idx])
    xgb_nbr_metrics = regression_metrics(y[test_idx], xgb_nbr_pred)
    print(
        f"XGBoost+neighbors:   R²={xgb_nbr_metrics['r2_log']:.6f}  "
        f"RMSE_log={xgb_nbr_metrics['rmse_log']:.6f}"
    )

    # ------------------------------------------------------------------
    # 7. Write manifest
    # ------------------------------------------------------------------
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    manifest = {
        "models": {
            "linear": linear_metrics,
            "xgboost_neighbors": xgb_nbr_metrics,
            "xgboost": xgb_metrics,
        },
        "split": "test",
        "n_test": int(len(test_idx)),
        "seed": seed,
        "provenance": "scripts/evaluate_baselines.py",
    }
    out_path = ARTIFACT_DIR / "manifest.json"
    out_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"\nWrote {out_path}")

    # Summary table
    print("\n--- Baseline comparison (test split) ---")
    print(f"{'Model':<22} {'R²_log':>9} {'RMSE_log':>10} {'MAE_log':>10} {'RMSE_usd':>12} {'MAE_usd':>12}")
    for name, m in manifest["models"].items():
        print(
            f"{name:<22} {m['r2_log']:9.6f} {m['rmse_log']:10.6f} "
            f"{m['mae_log']:10.6f} {m['rmse_usd']:12.2f} {m['mae_usd']:12.2f}"
        )


if __name__ == "__main__":
    main()
