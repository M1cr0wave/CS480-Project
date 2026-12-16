"""Threshold selection and rates for detector evaluation."""
from __future__ import annotations

from typing import Optional, Sequence

import numpy as np


def threshold_at_fpr(neg_scores: Sequence[float], fpr: float) -> float:
    """Smallest threshold t (decision: score > t) whose FPR on `neg_scores` is <= fpr."""
    s = np.sort(np.asarray(neg_scores, dtype=float))[::-1]   # descending
    if len(s) == 0:
        return 0.5
    k = int(np.floor(fpr * len(s)))      # number of negatives allowed above t
    if k >= len(s):
        return float(np.nextafter(s[-1], -np.inf))
    return float(s[k])                   # negatives strictly above s[k] are at most k


def rate_above(scores: Sequence[float], threshold: float) -> Optional[float]:
    s = np.asarray(scores, dtype=float)
    return None if len(s) == 0 else float((s > threshold).mean())


def auroc(pos_scores: Sequence[float], neg_scores: Sequence[float]) -> Optional[float]:
    if len(pos_scores) == 0 or len(neg_scores) == 0:
        return None
    from sklearn.metrics import roc_auc_score
    y = np.r_[np.ones(len(pos_scores)), np.zeros(len(neg_scores))]
    return float(roc_auc_score(y, np.r_[np.asarray(pos_scores, float),
                                        np.asarray(neg_scores, float)]))
