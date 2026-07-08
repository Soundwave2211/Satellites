from __future__ import annotations

import numpy as np


def make_sequences(X: np.ndarray, window: int = 16) -> np.ndarray:
    if len(X) == 0:
        return np.empty((0, window, 0))
    if len(X) < window:
        pad = np.repeat(X[:1], window - len(X), axis=0)
        return np.expand_dims(np.vstack([pad, X]), 0)
    return np.stack([X[i : i + window] for i in range(len(X) - window + 1)])


def sequence_scores_to_rows(scores: np.ndarray, n_rows: int, window: int = 16) -> np.ndarray:
    if n_rows == 0:
        return np.array([])
    row_scores = np.zeros(n_rows)
    counts = np.zeros(n_rows)
    for i, score in enumerate(scores):
        row_scores[i : min(i + window, n_rows)] += score
        counts[i : min(i + window, n_rows)] += 1
    counts[counts == 0] = 1
    return row_scores / counts

