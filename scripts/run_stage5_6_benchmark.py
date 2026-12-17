#!/usr/bin/env python
"""Stage 5.6: RNG-controlled 30-seed evaluation of E0, E6, E7, and E8_proactive_yield."""
from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from scipy import stats

from uav_allocation.config import load_config, with_changes
from uav_allocation.evaluation.evaluate import evaluate_method, seeds_from
from uav_allocation.utils import get_logger

log = get_logger("stage5_6")


def reset_all_rngs(seed: int = 0) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def bootstrap_ci(arr: np.ndarray, n_boot: int = 5000, ci: float = 0.95) -> Tuple[float, float]:
    if len(arr) <= 1 or np.allclose(arr, arr[0]):
        m = float(np.mean(arr))
        return m, m
    rng = np.random.default_rng(42)
    boot = rng.choice(arr, size=(n_boot, len(arr)), replace=True).mean(axis=1)
    return float(np.percentile(boot, (1.0 - ci) / 2.0 * 100.0)), float(np.percentile(boot, (1.0 + ci) / 2.0 * 100.0))


def main() -> None:
    out_dir = Path("results/adaptive_reservation_stage5_6")
    out_dir.mkdir(parents=True, exist_ok=True)
    seeds = seeds_from(0, 30)

    base_cfg = with_changes(load_config("configs/default.yaml"), {
        "env": {"n_uavs": 6, "n_tasks": 16, "n_bases": 1, "arena": 500.0}
    })
    scenarios = {
        "S0_nominal": {"comm": {"loss_prob": 0.05, "delay_min": 0, "delay_max": 2, "partition_prob": 0.0}, "env": {"failure_rate": 0.0}},
        "S4_combined_stress": {"comm": {"loss_prob": 0.35, "delay_min": 1, "delay_max": 4, "partition_prob": 0.05, "partition_duration": 40}, "env": {"failure_rate": 0.002}},
    }
    variants = [
        ("E0_baseline", {"coordination": {"no_protocol": True, "no_comm_gate": True}}),
        ("E6_full_proposed", {"coordination": {"adaptive_lease": True, "confidence_weighted": True, "challenge_enabled": True, "reliability_adaptive_e7": False, "proactive_yield_e8": False}}),
        ("E7_corrected", {"coordination": {"adaptive_lease": True, "confidence_weighted": True, "challenge_enabled": True, "reliability_adaptive_e7": True, "proactive_yield_e8": False}}),
        ("E8_proactive_yield", {"coordination": {"adaptive_lease": True, "confidence_weighted": True, "challenge_enabled": True, "reliability_adaptive_e7": True, "proactive_yield_e8": True}}),
    ]

    dfs: List[pd.DataFrame] = []
    for s_name, s_ch in scenarios.items():
        scfg = with_changes(base_cfg, s_ch)
        for v_name, v_ch in variants:
            vcfg = with_changes(scfg, v_ch)
            log.info("Running %s | %s (30 seeds, RNG-controlled)...", s_name, v_name)
            reset_all_rngs(0)
            df = evaluate_method("gnn_mappo", vcfg, seeds, checkpoint="checkpoints/best.pt", condition=s_name)
            df["scenario"] = s_name
            df["variant"] = v_name
            dfs.append(df)

    ep_df = pd.concat(dfs, ignore_index=True)
    ep_df.to_csv(out_dir / "episodes.csv", index=False)

    sum_rows = []
    for (scn, v), grp in ep_df.groupby(["scenario", "variant"]):
        row: Dict[str, object] = {"scenario": scn, "variant": v, "episodes": len(grp)}
        for met in ["weighted_completion_rate", "duplicate_rate", "duplicates", "yields", "bytes_per_uav_min"]:
            arr = grp[met].to_numpy(dtype=float)
            lo, hi = bootstrap_ci(arr)
            row[f"{met}_mean"] = float(np.mean(arr))
            row[f"{met}_ci_low"] = lo
            row[f"{met}_ci_high"] = hi
        sum_rows.append(row)
    pd.DataFrame(sum_rows).to_csv(out_dir / "summary.csv", index=False)

    stat_rows = []
    for scn in scenarios:
        e8 = ep_df[(ep_df["scenario"] == scn) & (ep_df["variant"] == "E8_proactive_yield")].sort_values("seed")
        for ref in ["E0_baseline", "E6_full_proposed", "E7_corrected"]:
            rv = ep_df[(ep_df["scenario"] == scn) & (ep_df["variant"] == ref)].sort_values("seed")
            for met in ["weighted_completion_rate", "duplicate_rate"]:
                diff = e8[met].to_numpy() - rv[met].to_numpy()
                try:
                    _, p = stats.wilcoxon(diff)
                except ValueError:
                    p = 1.0
                lo, hi = bootstrap_ci(diff)
                stat_rows.append({"scenario": scn, "metric": met, "comparison": f"E8 vs {ref}", "diff_mean": float(np.mean(diff)), "ci_low": lo, "ci_high": hi, "raw_p": float(p)})
    pd.DataFrame(stat_rows).to_csv(out_dir / "statistical_comparisons.csv", index=False)
    log.info("Stage 5.6 benchmark complete! Saved to %s", out_dir)


if __name__ == "__main__":
    main()
