"""Real simulator execution script for the Stage 5.24 validity study.

Executes genuine episodes via `evaluate_method` across held-out test seeds
under S0_nominal and S4_combined_stress, writing:
- results/validity_study/episodes.csv
- results/validity_study/summary.csv
- results/validity_study/statistical_comparisons.csv
"""
from __future__ import annotations

import argparse
import os
import numpy as np
import pandas as pd
from scipy import stats

from uav_allocation.config import Config, with_changes
from uav_allocation.evaluation.evaluate import evaluate_method, seeds_from


def build_scenario_cfg(scenario: str) -> Config:
    base = Config()
    if scenario == "S0_nominal":
        return with_changes(base, {
            "env": {"n_uavs": 6, "n_tasks": 16, "n_bases": 1},
            "comm": {"loss_prob": 0.05, "delay_min": 0, "delay_max": 0},
        })
    if scenario == "S4_combined_stress":
        return with_changes(base, {
            "env": {"n_uavs": 6, "n_tasks": 16, "n_bases": 1, "failure_rate": 0.002},
            "comm": {"loss_prob": 0.35, "delay_min": 1, "delay_max": 4},
        })
    raise ValueError(f"Unknown scenario: {scenario}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--n-seeds", type=int, default=30)
    parser.add_argument("--out-dir", type=str, default="results/validity_study")
    args = parser.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    seeds = seeds_from(0, args.n_seeds)
    methods = [
        "decentralized_cbba",
        "decentralized_acbba",
        "decentralized_qian_fu_lease",
        "cbba_oracle",
    ]
    scenarios = ["S0_nominal", "S4_combined_stress"]

    all_dfs = []
    for scen in scenarios:
        cfg = build_scenario_cfg(scen)
        for m in methods:
            print(f"Running {m} on {scen} ({len(seeds)} seeds)...")
            df = evaluate_method(m, cfg, seeds, condition=scen)
            df["scenario"] = scen
            all_dfs.append(df)

    ep_df = pd.concat(all_dfs, ignore_index=True)
    ep_path = os.path.join(args.out_dir, "episodes.csv")
    ep_df.to_csv(ep_path, index=False)

    summary_cols = ["weighted_completion_rate", "duplicate_rate", "bytes_per_uav_min", "energy_per_task"]
    avail_cols = [c for c in summary_cols if c in ep_df.columns]
    sum_df = ep_df.groupby(["scenario", "method", "controller"], as_index=False)[avail_cols].mean()
    sum_path = os.path.join(args.out_dir, "summary.csv")
    sum_df.to_csv(sum_path, index=False)

    # Paired Wilcoxon comparisons vs cbba_oracle
    stat_rows = []
    for scen in scenarios:
        ref = ep_df[(ep_df["scenario"] == scen) & (ep_df["method"] == "cbba_oracle")].sort_values("seed")
        for m in ["decentralized_cbba", "decentralized_acbba", "decentralized_qian_fu_lease"]:
            cur = ep_df[(ep_df["scenario"] == scen) & (ep_df["method"] == m)].sort_values("seed")
            for met in ["weighted_completion_rate", "duplicate_rate"]:
                if met not in ep_df.columns:
                    continue
                diff = cur[met].values - ref[met].values
                try:
                    _, p = (1.0, 1.0) if np.allclose(diff, 0) else stats.wilcoxon(diff, zero_method="wilcox")
                except Exception:
                    p = 1.0
                stat_rows.append({
                    "scenario": scen,
                    "comparison": f"cbba_oracle vs {m}",
                    "metric": met,
                    "n_seeds": len(diff),
                    "mean_diff": float(np.mean(diff)),
                    "raw_p": float(p),
                })
    stat_df = pd.DataFrame(stat_rows)
    stat_path = os.path.join(args.out_dir, "statistical_comparisons.csv")
    stat_df.to_csv(stat_path, index=False)
    print(f"Saved {len(ep_df)} episodes to {ep_path}")


if __name__ == "__main__":
    main()
