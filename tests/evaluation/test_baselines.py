"""Unit tests for scripts/evaluate_baselines.py – compute_neighbor_means."""

from __future__ import annotations

import numpy as np
import pytest


def test_neighbor_means_excludes_non_train_rows():
    """A query excludes itself, ignores non-train rows, averages only kept neighbors."""
    from scripts.evaluate_baselines import compute_neighbor_means

    # 4 nodes at known lat/lon positions within 5km of each other
    # Seattle area: (47.60, -122.33), (47.601, -122.331), (47.602, -122.332), (47.603, -122.333)
    lat = np.array([47.600, 47.601, 47.602, 47.603])
    lon = np.array([-122.330, -122.331, -122.332, -122.333])
    # features: [grade, sqft_living, yr_built] for building_age = 2015 - yr_built
    features_raw = np.array(
        [
            [7, 1200, 1980],
            [8, 1400, 1990],
            [9, 1600, 2000],
            [6, 1000, 1970],
        ],
        dtype=np.float64,
    )

    # Query is row 0; train is rows 1 and 2 only (not row 0 itself, not row 3)
    query_index = np.array([0])
    train_index = np.array([1, 2])

    result = compute_neighbor_means(lat, lon, features_raw, query_index, train_index)
    assert result.shape == (1, 3)

    # Expected: mean of rows 1 and 2
    expected_grade = (8 + 9) / 2
    expected_sqft = (1400 + 1600) / 2
    expected_age = ((2015 - 1990) + (2015 - 2000)) / 2
    np.testing.assert_allclose(result[0, 0], expected_grade, rtol=1e-5)
    np.testing.assert_allclose(result[0, 1], expected_sqft, rtol=1e-5)
    np.testing.assert_allclose(result[0, 2], expected_age, rtol=1e-5)


def test_neighbor_means_fallback_when_no_valid_neighbors():
    """A query with no train neighbors within radius falls back to train mean."""
    from scripts.evaluate_baselines import compute_neighbor_means

    # Two nodes far apart (> 5 km): Seattle vs. Tacoma
    lat = np.array([47.606, 47.253])
    lon = np.array([-122.332, -122.444])
    features_raw = np.array(
        [
            [8, 1500, 1990],
            [7, 1200, 1980],
        ],
        dtype=np.float64,
    )

    # Query row 0; train is row 1 only (> 5 km away)
    query_index = np.array([0])
    train_index = np.array([1])

    result = compute_neighbor_means(lat, lon, features_raw, query_index, train_index)
    assert result.shape == (1, 3)

    # Fallback = training mean = only row 1 → [7, 1200, 2015-1980=35]
    np.testing.assert_allclose(result[0, 0], 7.0, rtol=1e-5)
    np.testing.assert_allclose(result[0, 1], 1200.0, rtol=1e-5)
    np.testing.assert_allclose(result[0, 2], 35.0, rtol=1e-5)


def test_neighbor_means_self_exclusion_when_query_in_train():
    """When a query row is also in train_index it must not count itself."""
    from scripts.evaluate_baselines import compute_neighbor_means

    # 3 nodes all within 5 km (Seattle cluster)
    lat = np.array([47.600, 47.601, 47.602])
    lon = np.array([-122.330, -122.331, -122.332])
    features_raw = np.array(
        [
            [8, 1400, 1990],  # row 0 – also in train
            [9, 1600, 2000],  # row 1 – train
            [7, 1200, 1980],  # row 2 – train
        ],
        dtype=np.float64,
    )

    # Query = row 0, train = rows 0, 1, 2 (self included)
    query_index = np.array([0])
    train_index = np.array([0, 1, 2])

    result = compute_neighbor_means(lat, lon, features_raw, query_index, train_index)
    assert result.shape == (1, 3)

    # Row 0 excluded (self); mean of rows 1 and 2
    expected_grade = (9 + 7) / 2
    expected_sqft = (1600 + 1200) / 2
    expected_age = ((2015 - 2000) + (2015 - 1980)) / 2
    np.testing.assert_allclose(result[0, 0], expected_grade, rtol=1e-5)
    np.testing.assert_allclose(result[0, 1], expected_sqft, rtol=1e-5)
    np.testing.assert_allclose(result[0, 2], expected_age, rtol=1e-5)


def test_neighbor_means_multiple_queries():
    """Multiple query rows each get their own independent neighbor means."""
    from scripts.evaluate_baselines import compute_neighbor_means

    lat = np.array([47.600, 47.601, 47.602, 47.603])
    lon = np.array([-122.330, -122.331, -122.332, -122.333])
    features_raw = np.array(
        [
            [7, 1200, 1980],
            [8, 1400, 1990],
            [9, 1600, 2000],
            [6, 1000, 1970],
        ],
        dtype=np.float64,
    )

    # Query rows 0 and 3; train rows 1 and 2
    query_index = np.array([0, 3])
    train_index = np.array([1, 2])

    result = compute_neighbor_means(lat, lon, features_raw, query_index, train_index)
    assert result.shape == (2, 3)

    # Both queries have the same 2 valid train neighbors (rows 1 and 2)
    expected_grade = (8 + 9) / 2
    expected_sqft = (1400 + 1600) / 2
    expected_age = ((2015 - 1990) + (2015 - 2000)) / 2
    for row in range(2):
        np.testing.assert_allclose(result[row, 0], expected_grade, rtol=1e-5)
        np.testing.assert_allclose(result[row, 1], expected_sqft, rtol=1e-5)
        np.testing.assert_allclose(result[row, 2], expected_age, rtol=1e-5)
