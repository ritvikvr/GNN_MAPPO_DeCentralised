#!/usr/bin/env python
"""Reproducible 6-UAV, 16-Task, 1-Base scaled experimental evaluation framework.

Compares:
  1. Greedy allocation
  2. Hungarian allocation
  3. Independent PPO (MLP actor, decentralized, no coordination)
  4. Standard MAPPO (MLP actor + coordination)
  5. GCN-MAPPO (Graph mean-aggregation actor)
  6. Complete GATv2-MAPPO (our full framework with checkpoints/best.pt)
"""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

from uav_allocation.algorithms.rollout import ActorPolicy, run_episode
from uav_allocation.config import Config, load_config, with_changes
from uav_allocation.environment.simulator import UAVTaskEnv
from uav_allocation.evaluation.evaluate import evaluate_method, make_policy, seeds_from
from uav_allocation.graph.features import feature_dims
from uav_allocation.models.graph_actor import GraphActor
from uav_allocation.utils import get_device, get_logger

log = get_logger("scaled_benchmark")


def bootstrap_ci(arr: np.ndarray, n_boot: int = 5000, ci: float = 0.95) -> Tuple[float, float]:
    if len(arr) <= 1 or np.allclose(arr, arr[0]):
        m = float(np.mean(arr))
        return m, m
    rng = np.random.default_rng(42)
    boot = rng.choice(arr, size=(n_boot, len(arr)), replace=True).mean(axis=1)
    lo = float(np.percentile(boot, (1.0 - ci) / 2.0 * 100.0))
    hi = float(np.percentile(boot, (1.0 + ci) / 2.0 * 100.0))
    return lo, hi


def eval_custom_actor(label: str, cfg: Config, seeds: List[int], condition: str, device) -> pd.DataFrame:
    dims = feature_dims(cfg)
    actor = GraphActor(dims, cfg.model).to(device)
    actor.eval()
    policy = ActorPolicy(actor, dims, device, deterministic=True)
    rows = []
    for s in seeds:
        env = UAVTaskEnv(cfg)
        m = run_episode(env, policy, s)
        rows.append({"method": label, "condition": condition, "seed": s, "controller": "decentralized", **m})
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=30)
    parser.add_argument("--checkpoint", type=str, default="checkpoints/best.pt")
    parser.add_argument("--out", type=str, default="results/scaled_6uav_16task")
    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    seeds = seeds_from(0, args.seeds)
    device = get_device("auto")

    base_cfg = load_config("configs/default.yaml")
    scaled_cfg = with_changes(base_cfg, {
        "env": {"n_uavs": 6, "n_tasks": 16, "n_bases": 1, "arena": 500.0}
    })

    scenarios = {
        "S0_nominal": {
            "comm": {"loss_prob": 0.05, "delay_min": 0, "delay_max": 2, "partition_prob": 0.0},
            "env": {"failure_rate": 0.0},
        },
        "S4_combined_stress": {
            "comm": {"loss_prob": 0.35, "delay_min": 1, "delay_max": 4, "partition_prob": 0.05, "partition_duration": 40},
            "env": {"failure_rate": 0.002},
        },
    }

    all_dfs: List[pd.DataFrame] = []
    for s_name, s_changes in scenarios.items():
        scfg = with_changes(scaled_cfg, s_changes)
        log.info("=== Running %s (6 UAVs, 16 Tasks, 1 Base, 500m arena) ===", s_name)

        for m_name in ["greedy", "hungarian"]:
            df = evaluate_method(m_name, scfg, seeds, condition=s_name)
            df["method_label"] = m_name
            all_dfs.append(df)

        # Independent PPO (MLP, no protocol/comm gate)
        ippo_cfg = with_changes(scfg, {"model": {"actor_type": "mlp"}, "coordination": {"no_protocol": True, "no_comm_gate": True}})
        df_ippo = eval_custom_actor("ippo", ippo_cfg, seeds, s_name, device)
        df_ippo["method_label"] = "ippo"
        all_dfs.append(df_ippo)

        # Standard MAPPO (MLP + coordination)
        mappo_cfg = with_changes(scfg, {"model": {"actor_type": "mlp"}, "coordination": {"no_protocol": False, "no_comm_gate": False}})
        df_mappo = eval_custom_actor("standard_mappo", mappo_cfg, seeds, s_name, device)
        df_mappo["method_label"] = "standard_mappo"
        all_dfs.append(df_mappo)

        # GCN-MAPPO (mean aggregation)
        gcn_cfg = with_changes(scfg, {"model": {"actor_type": "gnn", "aggregation": "mean"}})
        df_gcn = eval_custom_actor("gcn_mappo", gcn_cfg, seeds, s_name, device)
        df_gcn["method_label"] = "gcn_mappo"
        all_dfs.append(df_gcn)

        # Complete GATv2-MAPPO
        df_gat = evaluate_method("gnn_mappo", scfg, seeds, checkpoint=args.checkpoint, condition=s_name)
        df_gat["method_label"] = "gatv2_mappo"
        all_dfs.append(df_gat)

    ep_df = pd.concat(all_dfs, ignore_index=True)
    ep_df.to_csv(out_dir / "episodes.csv", index=False)

    # Summary table
    metrics = ["weighted_completion_rate", "duplicate_rate", "bytes_per_uav_min", "energy_per_task", "makespan"]
    sum_rows = []
    for (cond, m), grp in ep_df.groupby(["condition", "method_label"]):
        row: Dict[str, object] = {"condition": cond, "method": m, "episodes": len(grp)}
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

    # Paired statistical tests vs gatv2_mappo
    stat_rows = []
    for cond in scenarios:
        ref = ep_df[(ep_df["condition"] == cond) & (ep_df["method_label"] == "gatv2_mappo")].sort_values("seed")
        for m in ["greedy", "hungarian", "ippo", "standard_mappo", "gcn_mappo"]:
            other = ep_df[(ep_df["condition"] == cond) & (ep_df["method_label"] == m)].sort_values("seed")
            diff = ref["weighted_completion_rate"].to_numpy() - other["weighted_completion_rate"].to_numpy()
            lo, hi = bootstrap_ci(diff)
            try:
                _, p_val = stats.wilcoxon(diff)
            except ValueError:
                p_val = 1.0
            stat_rows.append({
                "condition": cond,
                "comparison": f"gatv2_mappo vs {m}",
                "completion_diff_mean": float(np.mean(diff)),
                "diff_ci95_low": lo,
                "diff_ci95_high": hi,
                "wilcoxon_p": float(p_val),
            })
    stat_df = pd.DataFrame(stat_rows)
    stat_df.to_csv(out_dir / "statistical_comparisons.csv", index=False)

    # Plot comparison
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), dpi=200)
    for ax, cond in zip(axes, ["S0_nominal", "S4_combined_stress"]):
        sub = sum_df[sum_df["condition"] == cond].sort_values("weighted_completion_rate_mean")
        y = np.arange(len(sub))
        ax.barh(y, sub["weighted_completion_rate_mean"] * 100.0, xerr=[
            (sub["weighted_completion_rate_mean"] - sub["weighted_completion_rate_ci_low"]) * 100.0,
            (sub["weighted_completion_rate_ci_high"] - sub["weighted_completion_rate_mean"]) * 100.0,
        ], capsize=4, color="#2563eb", alpha=0.85)
        ax.set_yticks(y)
        ax.set_yticklabels(sub["method"])
        ax.set_xlabel("Weighted Task Completion (%)")
        ax.set_title(f"{cond} (6 UAVs, 16 Tasks, 1 Base)")
        ax.set_xlim(0, 100)
        ax.grid(axis="x", alpha=0.3)
    plt.tight_layout()
    plt.savefig(out_dir / "scaled_comparison.png", dpi=200)
    plt.close(fig)
    log.info("Saved scaled benchmark results to %s", out_dir)


if __name__ == "__main__":
    main()
