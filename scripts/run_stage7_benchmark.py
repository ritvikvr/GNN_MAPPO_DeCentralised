"""Stage 7 comparative benchmark: GNN-MAPPO/GATv2 vs decentralized baselines & CBBA Oracle.

Evaluates 5 methods across 30 matched held-out seeds (2000000-2000029) under
S0_nominal and S4_combined_stress (300 episodes total), writing genuine simulator
outputs to `results/stage7_gnn_mappo_comparison/`.
"""
from __future__ import annotations

import argparse
import datetime
import os
import subprocess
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
    parser.add_argument("--checkpoint", type=str, default="checkpoints/trained/best_gatv2_mappo.pt")
    parser.add_argument("--out-dir", type=str, default="results/stage7_gnn_mappo_comparison")
    args = parser.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    seeds = seeds_from(0, args.n_seeds)
    methods = [
        "cbba_oracle",
        "decentralized_cbba",
        "decentralized_acbba",
        "decentralized_qian_fu_lease",
        "gnn_mappo",
    ]
    scenarios = ["S0_nominal", "S4_combined_stress"]

    all_dfs = []
    for scen in scenarios:
        cfg = build_scenario_cfg(scen)
        for m in methods:
            ck = args.checkpoint if m == "gnn_mappo" else None
            print(f"Running {m} on {scen} ({len(seeds)} seeds)...")
            df = evaluate_method(m, cfg, seeds, checkpoint=ck, condition=scen)
            df["scenario"] = scen
            all_dfs.append(df)

    ep_df = pd.concat(all_dfs, ignore_index=True)
    ep_df.to_csv(os.path.join(args.out_dir, "episodes.csv"), index=False)

    summary_cols = [
        "weighted_completion_rate",
        "duplicate_rate",
        "energy_per_task",
        "bytes_per_uav_min",
        "deadline_success_rate",
        "wall_s",
    ]
    avail_cols = [c for c in summary_cols if c in ep_df.columns]
    sum_df = ep_df.groupby(["scenario", "method", "controller"], as_index=False)[avail_cols].agg(["mean", "std"])
    sum_df.columns = ["_".join(c).strip("_") for c in sum_df.columns.values]
    sum_df.to_csv(os.path.join(args.out_dir, "summary.csv"), index=False)

    # Paired Wilcoxon comparisons: gnn_mappo vs each baseline
    rng = np.random.default_rng(42)
    stat_rows = []
    for scen in scenarios:
        ref = ep_df[(ep_df["scenario"] == scen) & (ep_df["method"] == "gnn_mappo")].sort_values("seed")
        for m in ["cbba_oracle", "decentralized_cbba", "decentralized_acbba", "decentralized_qian_fu_lease"]:
            cur = ep_df[(ep_df["scenario"] == scen) & (ep_df["method"] == m)].sort_values("seed")
            for met in ["weighted_completion_rate", "duplicate_rate"]:
                if met not in ep_df.columns:
                    continue
                diff = ref[met].values - cur[met].values
                n = len(diff)
                sd = float(np.std(diff, ddof=1)) if n > 1 else 0.0
                dz = float(np.mean(diff) / sd) if sd > 0 else 0.0
                boots = [np.mean(rng.choice(diff, size=n, replace=True)) for _ in range(2000)]
                ci_l, ci_h = float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))
                try:
                    _, p = (1.0, 1.0) if np.allclose(diff, 0) else stats.wilcoxon(diff, zero_method="wilcox")
                except Exception:
                    p = 1.0
                stat_rows.append({
                    "scenario": scen,
                    "comparison": f"gnn_mappo vs {m}",
                    "metric": met,
                    "n_seeds": n,
                    "mean_diff": float(np.mean(diff)),
                    "ci_95_low": ci_l,
                    "ci_95_high": ci_h,
                    "cohens_dz": dz,
                    "raw_p": float(p),
                })

    stat_df = pd.DataFrame(stat_rows)
    # Holm-Bonferroni correction
    m_hyp = len(stat_df)
    order = np.argsort(stat_df["raw_p"].values)
    holm = np.empty(m_hyp)
    run_max = 0.0
    for rank, idx in enumerate(order):
        adj = min(1.0, stat_df.loc[idx, "raw_p"] * (m_hyp - rank))
        run_max = max(run_max, adj)
        holm[idx] = run_max
    stat_df["holm_p"] = holm
    stat_df.to_csv(os.path.join(args.out_dir, "statistical_comparisons.csv"), index=False)

    commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"]).decode().strip()
    branch = subprocess.check_output(["git", "rev-parse", "--abbrev-ref", "HEAD"]).decode().strip()
    pd.DataFrame([{
        "git_commit": commit,
        "branch": branch,
        "checkpoint": args.checkpoint,
        "timestamp": datetime.datetime.now().isoformat(),
        "n_seeds": args.n_seeds,
        "seed_range": f"{seeds[0]}-{seeds[-1]}",
        "scenarios": ";".join(scenarios),
        "methods": ";".join(methods),
    }]).to_csv(os.path.join(args.out_dir, "experiment_manifest.csv"), index=False)

    print(f"Saved {len(ep_df)} episodes to {args.out_dir}/episodes.csv")


if __name__ == "__main__":
    main()
