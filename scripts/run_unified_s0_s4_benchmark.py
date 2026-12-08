#!/usr/bin/env python
"""Unified S0-S4 benchmark at 6 and 20 drones with trained checkpoints and 95% CIs."""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

from uav_allocation.config import load_config, with_changes
from uav_allocation.evaluation.evaluate import evaluate_method, seeds_from
from uav_allocation.utils import get_logger

log = get_logger("unified_benchmark")


def bootstrap_ci(arr: np.ndarray, n_boot: int = 5000, ci: float = 0.95) -> Tuple[float, float]:
    if len(arr) <= 1 or np.allclose(arr, arr[0]):
        m = float(np.mean(arr))
        return m, m
    rng = np.random.default_rng(42)
    boot = rng.choice(arr, size=(n_boot, len(arr)), replace=True).mean(axis=1)
    return float(np.percentile(boot, (1.0 - ci) / 2.0 * 100.0)), float(np.percentile(boot, (1.0 + ci) / 2.0 * 100.0))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=10)
    parser.add_argument("--out", type=str, default="results/unified_s0_s4")
    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    seeds = seeds_from(0, args.seeds)
    base_cfg = load_config("configs/default.yaml")

    fleet_scales = {
        "6_drones": {"env": {"n_uavs": 6, "n_tasks": 16, "n_bases": 1, "arena": 500.0}},
        "20_drones": {"env": {"n_uavs": 20, "n_tasks": 80, "n_bases": 2, "arena": 1000.0}},
    }

    scenarios = {
        "S0_normal": {"comm": {"loss_prob": 0.05, "delay_min": 0, "delay_max": 2, "partition_prob": 0.0}, "env": {"failure_rate": 0.0}},
        "S1_degraded_comm": {"comm": {"loss_prob": 0.35, "delay_min": 1, "delay_max": 4, "partition_prob": 0.0}, "env": {"failure_rate": 0.0}},
        "S2_partition": {"comm": {"loss_prob": 0.05, "delay_min": 0, "delay_max": 2, "partition_prob": 0.05, "partition_duration": 40}, "env": {"failure_rate": 0.0}},
        "S3_uav_failure": {"comm": {"loss_prob": 0.05, "delay_min": 0, "delay_max": 2, "partition_prob": 0.0}, "env": {"failure_rate": 0.002}},
        "S4_combined_stress": {"comm": {"loss_prob": 0.35, "delay_min": 1, "delay_max": 4, "partition_prob": 0.05, "partition_duration": 40}, "env": {"failure_rate": 0.002}},
    }

    methods = [
        ("gatv2_mappo", "gnn_mappo", "checkpoints/best.pt"),
        ("ippo", "gnn_mappo", "checkpoints/trained/best_ippo.pt"),
        ("standard_mappo", "gnn_mappo", "checkpoints/trained/best_standard_mappo.pt"),
        ("gcn_mappo", "gnn_mappo", "checkpoints/trained/best_gcn_mappo.pt"),
        ("greedy", "greedy", None),
        ("hungarian", "hungarian", None),
    ]

    all_dfs: List[pd.DataFrame] = []
    for scale_name, scale_changes in fleet_scales.items():
        scale_cfg = with_changes(base_cfg, scale_changes)
        for s_name, s_changes in scenarios.items():
            scfg = with_changes(scale_cfg, s_changes)
            log.info("=== %s | %s ===", scale_name, s_name)
            for label, m_type, ckpt in methods:
                df = evaluate_method(m_type, scfg, seeds, checkpoint=ckpt, condition=s_name)
                df["scale"] = scale_name
                df["scenario"] = s_name
                df["method_label"] = label
                all_dfs.append(df)

    ep_df = pd.concat(all_dfs, ignore_index=True)
    ep_df.to_csv(out_dir / "episodes.csv", index=False)

    metrics = ["weighted_completion_rate", "duplicate_rate", "bytes_per_uav_min", "energy_per_task"]
    sum_rows = []
    for (scale, scn, m), grp in ep_df.groupby(["scale", "scenario", "method_label"]):
        row: Dict[str, object] = {"scale": scale, "scenario": scn, "method": m, "episodes": len(grp)}
        for met in metrics:
            arr = grp[met].to_numpy(dtype=float)
            lo, hi = bootstrap_ci(arr)
            row[f"{met}_mean"] = float(np.mean(arr))
            row[f"{met}_ci_low"] = lo
            row[f"{met}_ci_high"] = hi
        sum_rows.append(row)
    sum_df = pd.DataFrame(sum_rows)
    sum_df.to_csv(out_dir / "summary_with_ci.csv", index=False)
    log.info("Unified benchmark complete! Saved to %s", out_dir)


if __name__ == "__main__":
    main()
