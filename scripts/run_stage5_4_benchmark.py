#!/usr/bin/env python
"""Stage 5.4: RNG-controlled 30-seed evaluation of E0, E4, E6, and Corrected E7 under S0 and S4."""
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

log = get_logger("stage5_4")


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
    out_dir = Path("results/adaptive_reservation_stage5_4")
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
        ("E4_confidence_weighted", {"coordination": {"confidence_weighted": True}}),
        ("E6_full_proposed", {"coordination": {"adaptive_lease": True, "confidence_weighted": True, "challenge_enabled": True, "reliability_adaptive_e7": False}}),
        ("E7_corrected", {"coordination": {"adaptive_lease": True, "confidence_weighted": True, "challenge_enabled": True, "reliability_adaptive_e7": True}}),
    ]

    eff_cfgs: Dict[str, dict] = {}
    dfs: List[pd.DataFrame] = []
    for s_name, s_ch in scenarios.items():
        scfg = with_changes(base_cfg, s_ch)
        for v_name, v_ch in variants:
            vcfg = with_changes(scfg, v_ch)
            eff_cfgs[f"{s_name}__{v_name}"] = vcfg.coordination.__dict__.copy()
            log.info("Running %s | %s (30 seeds, RNG-controlled)...", s_name, v_name)
            reset_all_rngs(0)
            df = evaluate_method("gnn_mappo", vcfg, seeds, checkpoint="checkpoints/best.pt", condition=s_name)
            df["scenario"] = s_name
            df["variant"] = v_name
            dfs.append(df)

    with open(out_dir / "effective_config.json", "w") as f:
        json.dump({"seeds": seeds, "rng_reset_seed": 0, "variants": eff_cfgs}, f, indent=2)

    ep_df = pd.concat(dfs, ignore_index=True)
    ep_df.to_csv(out_dir / "episodes.csv", index=False)

    sum_rows = []
    for (scn, v), grp in ep_df.groupby(["scenario", "variant"]):
        row: Dict[str, object] = {"scenario": scn, "variant": v, "episodes": len(grp)}
        for met in ["weighted_completion_rate", "duplicate_rate", "yields", "bytes_per_uav_min"]:
            arr = grp[met].to_numpy(dtype=float)
            lo, hi = bootstrap_ci(arr)
            row[f"{met}_mean"] = float(np.mean(arr))
            row[f"{met}_std"] = float(np.std(arr, ddof=1))
            row[f"{met}_ci_low"] = lo
            row[f"{met}_ci_high"] = hi
        sum_rows.append(row)
    sum_df = pd.DataFrame(sum_rows)
    sum_df.to_csv(out_dir / "summary.csv", index=False)

    # Paired stats: E7_corrected vs E0, E4, E6
    stat_rows = []
    for scn in scenarios:
        e7 = ep_df[(ep_df["scenario"] == scn) & (ep_df["variant"] == "E7_corrected")].sort_values("seed")
        p_vals = []
        tmp = []
        for ref in ["E0_baseline", "E4_confidence_weighted", "E6_full_proposed"]:
            rv = ep_df[(ep_df["scenario"] == scn) & (ep_df["variant"] == ref)].sort_values("seed")
            diff = e7["weighted_completion_rate"].to_numpy() - rv["weighted_completion_rate"].to_numpy()
            try:
                _, p = stats.wilcoxon(diff)
            except ValueError:
                p = 1.0
            p_vals.append(float(p))
            lo, hi = bootstrap_ci(diff)
            tmp.append({"scenario": scn, "comparison": f"E7_corrected vs {ref}", "diff_mean": float(np.mean(diff)), "ci_low": lo, "ci_high": hi, "raw_p": float(p)})
        order = np.argsort(p_vals)
        for rank, idx in enumerate(order):
            tmp[idx]["holm_p"] = min(1.0, p_vals[idx] * (len(p_vals) - rank))
        stat_rows.extend(tmp)
    pd.DataFrame(stat_rows).to_csv(out_dir / "statistical_comparisons.csv", index=False)

    # Plot
    plt_dir = out_dir / "plots"
    plt_dir.mkdir(exist_ok=True)
    v_names = ["E0_baseline", "E4_confidence_weighted", "E6_full_proposed", "E7_corrected"]
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=200)
    x = np.arange(len(v_names))
    w = 0.35
    s0_v = [sum_df[(sum_df["scenario"] == "S0_nominal") & (sum_df["variant"] == v)]["weighted_completion_rate_mean"].values[0] * 100 for v in v_names]
    s4_v = [sum_df[(sum_df["scenario"] == "S4_combined_stress") & (sum_df["variant"] == v)]["weighted_completion_rate_mean"].values[0] * 100 for v in v_names]
    ax.bar(x - w/2, s0_v, w, label="S0 Nominal", color="#2563eb")
    ax.bar(x + w/2, s4_v, w, label="S4 Combined Stress", color="#dc2626")
    ax.set_xticks(x)
    ax.set_xticklabels(v_names, rotation=15, ha="right")
    ax.set_ylabel("Weighted Task Completion (%)")
    ax.set_title("Stage 5.4: RNG-Controlled E0, E4, E6, and Corrected E7 (30 Seeds)")
    ax.set_ylim(0, 105)
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(plt_dir / "stage5_4_comparison.png")
    plt.savefig(plt_dir / "stage5_4_comparison.pdf")
    plt.close(fig)
    log.info("Stage 5.4 benchmark complete! Saved to %s", out_dir)


if __name__ == "__main__":
    main()
