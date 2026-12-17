#!/usr/bin/env python
"""Reproducible E0-E6 (S0 & S4) and A1-A7 (S4) benchmark on 6 UAVs, 16 Tasks, 1 Base, 500m x 500m."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from scipy import stats

from uav_allocation.config import load_config, with_changes
from uav_allocation.evaluation.evaluate import evaluate_method, seeds_from
from uav_allocation.utils import get_logger

log = get_logger("adaptive_res_bench")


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
    parser.add_argument("--checkpoint", type=str, default="checkpoints/best.pt")
    parser.add_argument("--out", type=str, default="results/adaptive_reservation_stage4")
    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    seeds = seeds_from(0, args.seeds)

    base_cfg = with_changes(load_config("configs/default.yaml"), {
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

    e_variants = [
        ("E0_baseline", {"coordination": {"no_protocol": True, "no_comm_gate": True}}),
        ("E1_fixed_res", {"coordination": {"no_adaptive_window": True, "no_protocol": True}}),
        ("E2_fixed_conflict", {"coordination": {"no_adaptive_window": True}}),
        ("E3_adaptive_lease", {"coordination": {"adaptive_lease": True}}),
        ("E4_confidence_weighted", {"coordination": {"confidence_weighted": True}}),
        ("E5_comm_aware_adaptive", {"coordination": {"adaptive_lease": True, "confidence_weighted": True, "no_comm_gate": False}}),
        ("E6_full_proposed", {"coordination": {"adaptive_lease": True, "confidence_weighted": True, "challenge_enabled": True}}),
    ]

    a_variants = [
        ("A1_no_conf_weight", {"coordination": {"adaptive_lease": True, "confidence_weighted": False, "challenge_enabled": True}}),
        ("A2_no_adaptive_lease", {"coordination": {"adaptive_lease": False, "confidence_weighted": True, "challenge_enabled": True}}),
        ("A3_no_comm_uncert", {"coordination": {"adaptive_lease": True, "confidence_weighted": True, "challenge_enabled": True, "no_comm_gate": True}}),
        ("A4_no_challenge", {"coordination": {"adaptive_lease": True, "confidence_weighted": True, "challenge_enabled": False}}),
        ("A5_no_hysteresis", {"coordination": {"adaptive_lease": True, "confidence_weighted": True, "challenge_enabled": True, "challenge_hysteresis": 0.0}}),
        ("A6_no_stability_win", {"coordination": {"adaptive_lease": True, "confidence_weighted": True, "challenge_enabled": True, "stability_window": 0}}),
        ("A7_fixed_bid_only", {"coordination": {"adaptive_lease": False, "confidence_weighted": False, "challenge_enabled": True}}),
    ]

    eff_configs: Dict[str, dict] = {}
    dfs: List[pd.DataFrame] = []

    for s_name, s_ch in scenarios.items():
        scfg = with_changes(base_cfg, s_ch)
        for v_name, v_ch in e_variants:
            vcfg = with_changes(scfg, v_ch)
            eff_configs[f"{s_name}__{v_name}"] = vcfg.coordination.__dict__.copy()
            log.info("Running %s | %s (%d seeds)...", s_name, v_name, len(seeds))
            df = evaluate_method("gnn_mappo", vcfg, seeds, checkpoint=args.checkpoint, condition=s_name)
            df["scenario"] = s_name
            df["variant"] = v_name
            dfs.append(df)

    s4_cfg = with_changes(base_cfg, scenarios["S4_combined_stress"])
    for a_name, a_ch in a_variants:
        acfg = with_changes(s4_cfg, a_ch)
        eff_configs[f"S4_combined_stress__{a_name}"] = acfg.coordination.__dict__.copy()
        log.info("Running S4_combined_stress | %s (%d seeds)...", a_name, len(seeds))
        df = evaluate_method("gnn_mappo", acfg, seeds, checkpoint=args.checkpoint, condition="S4_combined_stress")
        df["scenario"] = "S4_combined_stress"
        df["variant"] = a_name
        dfs.append(df)

    with open(out_dir / "effective_config.json", "w") as f:
        json.dump({"seeds": seeds, "variants": eff_configs}, f, indent=2)

    ep_df = pd.concat(dfs, ignore_index=True)
    ep_df.to_csv(out_dir / "episodes.csv", index=False)

    rows = []
    for (scn, v), grp in ep_df.groupby(["scenario", "variant"]):
        row: Dict[str, object] = {"scenario": scn, "variant": v, "episodes": len(grp)}
        for met in ["weighted_completion_rate", "duplicate_rate", "bytes_per_uav_min", "yields", "energy_per_task"]:
            arr = grp[met].to_numpy(dtype=float)
            lo, hi = bootstrap_ci(arr)
            row[f"{met}_mean"] = float(np.mean(arr))
            row[f"{met}_std"] = float(np.std(arr, ddof=1)) if len(arr) > 1 else 0.0
            row[f"{met}_ci_low"] = lo
            row[f"{met}_ci_high"] = hi
        rows.append(row)
    pd.DataFrame(rows).to_csv(out_dir / "summary.csv", index=False)
    log.info("Saved Stage 4 benchmark to %s", out_dir)


if __name__ == "__main__":
    main()
