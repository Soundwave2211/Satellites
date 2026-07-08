from __future__ import annotations

import numpy as np


def create_sliding_windows(X: np.ndarray, window_length: int = 16, stride: int = 1) -> np.ndarray:
    if len(X) == 0:
        return np.empty((0, window_length, 0))
    if len(X) < window_length:
        pad = np.repeat(X[:1], window_length - len(X), axis=0)
        return np.expand_dims(np.vstack([pad, X]), 0)
    return np.stack([X[i : i + window_length] for i in range(0, len(X) - window_length + 1, max(stride, 1))])


def window_scores_to_rows(scores: np.ndarray, n_rows: int, window_length: int = 16, stride: int = 1) -> np.ndarray:
    row_scores = np.zeros(n_rows)
    counts = np.zeros(n_rows)
    for idx, score in enumerate(scores):
        start = idx * max(stride, 1)
        end = min(start + window_length, n_rows)
        row_scores[start:end] += float(score)
        counts[start:end] += 1
    counts[counts == 0] = 1
    return row_scores / counts

