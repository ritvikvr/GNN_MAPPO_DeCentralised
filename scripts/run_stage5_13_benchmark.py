#!/usr/bin/env python
"""Stage 5.13: 180-episode RNG-controlled benchmark comparing E0, E7, and E9 under S0 and S4."""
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

log = get_logger("stage5_13")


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
    out_dir = Path("results/adaptive_reservation_stage5_13")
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
        ("E7_corrected", {"coordination": {"adaptive_lease": True, "confidence_weighted": True, "challenge_enabled": True, "reliability_adaptive_e7": True, "mobility_aware_e9": False}}),
        ("E9_mobility_aware", {"coordination": {"adaptive_lease": True, "confidence_weighted": True, "challenge_enabled": True, "reliability_adaptive_e7": True, "mobility_aware_e9": True}}),
    ]

    manifest: Dict[str, dict] = {}
    dfs: List[pd.DataFrame] = []
    for s_name, s_ch in scenarios.items():
        scfg = with_changes(base_cfg, s_ch)
        for v_name, v_ch in variants:
            vcfg = with_changes(scfg, v_ch)
            manifest[f"{s_name}__{v_name}"] = vcfg.coordination.__dict__.copy()
            log.info("Running %s | %s (30 seeds, RNG-controlled)...", s_name, v_name)
            reset_all_rngs(0)
            df = evaluate_method("gnn_mappo", vcfg, seeds, checkpoint="checkpoints/best.pt", condition=s_name)
            df["scenario"] = s_name
            df["variant"] = v_name
            dfs.append(df)

    with open(out_dir / "configuration_manifest.json", "w") as f:
        json.dump({"seeds": seeds, "rng_reset_seed": 0, "variants": manifest}, f, indent=2)

    ep_df = pd.concat(dfs, ignore_index=True)
    ep_df.to_csv(out_dir / "episodes.csv", index=False)

    metrics = ["weighted_completion_rate", "duplicate_rate", "duplicates", "yields", "energy_per_task", "bytes_per_uav_min"]
    sum_rows = []
    for (scn, v), grp in ep_df.groupby(["scenario", "variant"]):
        row: Dict[str, object] = {"scenario": scn, "variant": v, "episodes": len(grp)}
        for met in metrics:
            arr = grp[met].to_numpy(dtype=float)
            lo, hi = bootstrap_ci(arr)
            row[f"{met}_mean"] = float(np.mean(arr))
            row[f"{met}_std"] = float(np.std(arr, ddof=1))
            row[f"{met}_ci_low"] = lo
            row[f"{met}_ci_high"] = hi
        sum_rows.append(row)
    sum_df = pd.DataFrame(sum_rows)
    sum_df.to_csv(out_dir / "summary.csv", index=False)

    stat_rows = []
    for scn in scenarios:
        for a, b in [("E9_mobility_aware", "E0_baseline"), ("E9_mobility_aware", "E7_corrected"), ("E7_corrected", "E0_baseline")]:
            da = ep_df[(ep_df["scenario"] == scn) & (ep_df["variant"] == a)].sort_values("seed")
            db = ep_df[(ep_df["scenario"] == scn) & (ep_df["variant"] == b)].sort_values("seed")
            for met in ["weighted_completion_rate", "duplicate_rate", "energy_per_task", "bytes_per_uav_min"]:
                diff = da[met].to_numpy() - db[met].to_numpy()
                try:
                    _, p = stats.wilcoxon(diff)
                except ValueError:
                    p = 1.0
                lo, hi = bootstrap_ci(diff)
                stat_rows.append({"scenario": scn, "metric": met, "comparison": f"{a} vs {b}", "diff_mean": float(np.mean(diff)), "ci_low": lo, "ci_high": hi, "raw_p": float(p)})
    pd.DataFrame(stat_rows).to_csv(out_dir / "statistical_comparisons.csv", index=False)

    # Plots
    v_names = ["E0_baseline", "E7_corrected", "E9_mobility_aware"]
    for fname, met, title, ylabel, mult in [
        ("completion_comparison.png", "weighted_completion_rate_mean", "Weighted Task Completion (%)", "Completion (%)", 100.0),
        ("duplicate_breakdown.png", "duplicate_rate_mean", "Duplicate Rate (%)", "Duplicate Rate (%)", 100.0),
        ("energy_comparison.png", "energy_per_task_mean", "Energy per Task (J)", "Energy / Task (J)", 1.0),
        ("communication_overhead.png", "bytes_per_uav_min_mean", "Communication Overhead (B/UAV/min)", "Bytes / UAV / min", 1.0),
    ]:
        fig, ax = plt.subplots(figsize=(7, 4), dpi=200)
        x = np.arange(len(v_names))
        w = 0.35
        s0_v = [sum_df[(sum_df["scenario"] == "S0_nominal") & (sum_df["variant"] == v)][met].values[0] * mult for v in v_names]
        s4_v = [sum_df[(sum_df["scenario"] == "S4_combined_stress") & (sum_df["variant"] == v)][met].values[0] * mult for v in v_names]
        ax.bar(x - w/2, s0_v, w, label="S0 Nominal", color="#2563eb")
        ax.bar(x + w/2, s4_v, w, label="S4 Combined Stress", color="#dc2626")
        ax.set_xticks(x)
        ax.set_xticklabels(v_names)
        ax.set_ylabel(ylabel)
        ax.set_title(title)
        ax.legend()
        ax.grid(axis="y", alpha=0.3)
        plt.tight_layout()
        plt.savefig(out_dir / fname)
        plt.close(fig)

    log.info("Stage 5.13 benchmark complete! Saved to %s", out_dir)


if __name__ == "__main__":
    main()
