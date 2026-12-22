"""Average difference between two groups inside cells of equal people."""

import numpy as np
import pandas as pd


def gap(cells: pd.DataFrame, a: str, b: str, repeats: int = 1000) -> dict:
    """How much group `a` earns compared with group `b` in the same cell, in percent, weighted by the size of `a`.

    The interval draws occupation-and-state blocks again, because cells of the same market are alike.
    """
    d = cells[(cells[a] > 0) & (cells[b] > 0)]
    w = d[a].to_numpy(float)
    block = d.groupby(["occupation", "state"]).ngroup().to_numpy()
    top = np.bincount(block, w * (d[f"{a}_log_pay"] - d[f"{b}_log_pay"]).to_numpy(float))
    bottom = np.bincount(block, w)
    pick = np.random.default_rng(1).integers(0, len(top), (repeats, len(top)))
    draws = top[pick].sum(axis=1) / bottom[pick].sum(axis=1)
    return {"percent": 100 * float(np.expm1(top.sum() / bottom.sum())), "low": 100 * float(np.expm1(np.quantile(draws, 0.025))), "high": 100 * float(np.expm1(np.quantile(draws, 0.975))),
            "people": int(w.sum()), "cells": len(d)}


def raw_gap(cells: pd.DataFrame, a: str, b: str) -> float:
    """The same difference without comparing like with like."""
    mean = {g: np.average(cells.loc[cells[g] > 0, f"{g}_log_pay"], weights=cells.loc[cells[g] > 0, g]) for g in (a, b)}
    return 100 * float(np.expm1(mean[a] - mean[b]))


def against_state(cells: pd.DataFrame, reference: str = "SP", enough: int = 200, repeats: int = 1000) -> pd.DataFrame:
    """Pay of the same profile in each state compared with the reference state, in percent. States with few people are left out."""
    key = ["family", "occupation", "schooling", "age_band", "size"]
    base = cells[cells.state == reference].set_index(key).log_pay.rename("reference")
    d = cells[cells.state != reference].join(base, on=key, how="inner")
    rows, rng = [], np.random.default_rng(1)
    for (family, state), g in d.groupby(["family", "state"]):
        if g.workers.sum() < enough:
            continue
        w, diff = g.workers.to_numpy(float), (g.log_pay - g.reference).to_numpy(float)
        pick = rng.integers(0, len(g), (repeats, len(g)))
        draws = (w * diff)[pick].sum(axis=1) / w[pick].sum(axis=1)
        low, high = np.quantile(draws, [0.025, 0.975])
        rows.append({"family": family, "state": state, "workers": int(w.sum()), "percent": 100 * np.expm1((w * diff).sum() / w.sum()), "low": 100 * np.expm1(low), "high": 100 * np.expm1(high)})
    return pd.DataFrame(rows)
