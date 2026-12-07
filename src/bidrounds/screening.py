"""Rank rounds or blocks for your company with weighted criteria, and test the weights.

Each company weighs acreage differently, so nothing here is pre-scored. You supply a
table with one row per candidate (round or block) and columns for the criteria you care
about, for example:

    prospectivity           your geoscience score, 0-1           (higher is better)
    government_take_pct     from the fiscal terms                (lower is better)
    water_depth_m           from bathymetry                      (lower is better)
    dist_infrastructure_km  from blocks.distance_km              (lower is better)
    competition             expected bidders, past rounds        (lower is better)
    political_risk          your country-risk score              (lower is better)

``score`` rescales each criterion to 0-1 (min-max), flips the ones where lower is better,
and takes the weighted sum. ``weight_sensitivity`` perturbs the weights to show how stable
the shortlist is: if a candidate is in the top k only under one exact weighting, say so
before the bid committee does.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

EXAMPLE_CRITERIA = {
    "prospectivity": ("max", 0.35),
    "government_take_pct": ("min", 0.20),
    "water_depth_m": ("min", 0.10),
    "dist_infrastructure_km": ("min", 0.15),
    "competition": ("min", 0.10),
    "political_risk": ("min", 0.10),
}


def _weights(criteria: dict) -> np.ndarray:
    w = np.array([criteria[c][1] for c in criteria], float)
    bad = [c for c in criteria if criteria[c][0] not in ("max", "min")]
    if bad:
        raise ValueError(f"direction must be 'max' or 'min' for {bad}")
    if not np.all(np.isfinite(w)) or (w < 0).any() or w.sum() <= 0:
        raise ValueError("weights must be non-negative numbers with a positive sum")
    return w / w.sum()


def _normalise(df: pd.DataFrame, criteria: dict) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    for c, (direction, _) in criteria.items():
        x = pd.to_numeric(df[c], errors="coerce").astype(float)
        rng = x.max() - x.min()
        z = (x - x.min()) / rng if rng > 0 else pd.Series(0.5, index=x.index)
        out[c] = z if direction == "max" else 1 - z
    return out


def score(df: pd.DataFrame, criteria: dict = EXAMPLE_CRITERIA, id_col: str | None = None) -> pd.DataFrame:
    """Weighted score (0-1) and rank. Missing criterion values count as the worst value."""
    missing = [c for c in criteria if c not in df]
    if missing:
        raise KeyError(f"missing criteria columns: {missing}")
    w = _weights(criteria)
    z = _normalise(df, criteria).fillna(0.0)
    out = df.copy()
    out["score"] = z.to_numpy() @ w
    for c in criteria:
        out[f"part_{c}"] = z[c] * w[list(criteria).index(c)]
    out["rank"] = out["score"].rank(ascending=False, method="min").astype(int)
    return out.sort_values("rank")


def weight_sensitivity(df: pd.DataFrame, criteria: dict = EXAMPLE_CRITERIA, top_k: int = 3,
                       n: int = 2000, concentration: float = 20.0, seed: int = 0) -> pd.Series:
    """Share of random weightings (Dirichlet around your weights) that put each row in the top k.

    ``concentration`` controls how far the weights wander: 20 keeps them near yours, 5
    lets them move a lot.
    """
    rng = np.random.default_rng(seed)
    base = _weights(criteria)
    if (base == 0).any():
        raise ValueError("weight_sensitivity needs every weight above zero (the Dirichlet draw "
                         "is undefined for a zero weight); drop that criterion instead")
    z = _normalise(df, criteria).fillna(0.0).to_numpy()
    hits = np.zeros(len(df))
    for _ in range(n):
        w = rng.dirichlet(base * concentration)
        s = z @ w
        hits[np.argsort(-s)[:top_k]] += 1
    return pd.Series(hits / n, index=df.index, name=f"p_top{top_k}")
