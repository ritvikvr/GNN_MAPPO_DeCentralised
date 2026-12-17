#!/usr/bin/env python
"""Final Research Closure: 30-seed matched evaluation, skew generalization, CBF & wind revalidation."""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

from uav_allocation.config import load_config, with_changes
from uav_allocation.evaluation.evaluate import evaluate_method, seeds_from
from uav_allocation.utils import get_logger

log = get_logger("final_closure")


def bootstrap_ci(arr: np.ndarray, n_boot: int = 5000, ci: float = 0.95) -> Tuple[float, float]:
    if len(arr) <= 1 or np.allclose(arr, arr[0]):
        m = float(np.mean(arr))
        return m, m
    rng = np.random.default_rng(42)
    boot = rng.choice(arr, size=(n_boot, len(arr)), replace=True).mean(axis=1)
    return float(np.percentile(boot, (1.0 - ci) / 2.0 * 100.0)), float(np.percentile(boot, (1.0 + ci) / 2.0 * 100.0))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=30)
    parser.add_argument("--out", type=str, default="results/final_closure")
    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    seeds = seeds_from(0, args.seeds)

    base_cfg = load_config("configs/default.yaml")
    s4_cfg = with_changes(base_cfg, {
        "comm": {"loss_prob": 0.35, "delay_min": 1, "delay_max": 4, "partition_prob": 0.05, "partition_duration": 40},
        "env": {"failure_rate": 0.002},
    })

    arms = [
        ("gatv2_renewable", "gnn_mappo", s4_cfg, "checkpoints/best.pt"),
        ("gatv2_qian_fu_oneshot", "gnn_mappo", with_changes(s4_cfg, {"coordination": {"no_protocol": True, "lease_duration": 24, "renew_period": 23}}), "checkpoints/best.pt"),
        ("gatv2_claim_timeout", "gnn_mappo", with_changes(s4_cfg, {"coordination": {"no_protocol": True, "lease_duration": 12, "renew_period": 11}}), "checkpoints/best.pt"),
        ("cbba", "cbba", s4_cfg, None),
        ("acbba", "acbba", s4_cfg, None),
        ("skew_robust_gatv2", "gnn_mappo", s4_cfg, "checkpoints/trained/best_skew_robust.pt"),
        ("cbf_disabled_s4", "gnn_mappo", with_changes(s4_cfg, {"safety": {"cbf_enabled": False}}), "checkpoints/best.pt"),
        ("wind_disabled_s4", "gnn_mappo", with_changes(s4_cfg, {"safety": {"wind_aware_energy": False}}), "checkpoints/best.pt"),
    ]

    all_dfs = []
    for label, m_type, cfg_arm, ckpt in arms:
        log.info("Running 30-seed arm: %s", label)
        df = evaluate_method(m_type, cfg_arm, seeds, checkpoint=ckpt, condition="S4")
        df["arm"] = label
        all_dfs.append(df)

    ep_df = pd.concat(all_dfs, ignore_index=True)
    ep_df.to_csv(out_dir / "episodes.csv", index=False)

    metrics = ["weighted_completion_rate", "duplicate_rate", "bytes_per_uav_min", "yields", "energy_per_task"]
    sum_rows = []
    for arm_name, grp in ep_df.groupby("arm"):
        row: Dict[str, object] = {"arm": arm_name, "episodes": len(grp)}
        for met in metrics:
            arr = grp[met].to_numpy(dtype=float)
            lo, hi = bootstrap_ci(arr)
            row[f"{met}_mean"] = float(np.mean(arr))
            row[f"{met}_ci_low"] = lo
            row[f"{met}_ci_high"] = hi
        sum_rows.append(row)
    pd.DataFrame(sum_rows).to_csv(out_dir / "summary.csv", index=False)
    log.info("Final closure evaluation complete! Saved to %s", out_dir)


if __name__ == "__main__":
    main()
