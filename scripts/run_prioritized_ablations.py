#!/usr/bin/env python
"""Run the 7 prioritized ablations on S4 Combined Stress across matched test seeds."""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from uav_allocation.algorithms.rollout import ActorPolicy, run_episode
from uav_allocation.config import Config, load_config, with_changes
from uav_allocation.environment.simulator import UAVTaskEnv
from uav_allocation.evaluation.evaluate import load_actor, seeds_from
from uav_allocation.utils import get_device, get_logger

log = get_logger("prioritized_ablations")


def bootstrap_ci(arr: np.ndarray, n_boot: int = 5000, ci: float = 0.95) -> Tuple[float, float]:
    if len(arr) <= 1 or np.allclose(arr, arr[0]):
        m = float(np.mean(arr))
        return m, m
    rng = np.random.default_rng(42)
    boot = rng.choice(arr, size=(n_boot, len(arr)), replace=True).mean(axis=1)
    return float(np.percentile(boot, (1.0 - ci) / 2.0 * 100.0)), float(np.percentile(boot, (1.0 + ci) / 2.0 * 100.0))


def run_arm(
    name: str,
    cfg: Config,
    seeds: List[int],
    checkpoint: str,
    rel_mode: str = "proxy",
    stale_protection: bool = True,
    cooldown_steps: int = 8,
) -> pd.DataFrame:
    device = get_device("auto")
    actor, ck_cfg, dims = load_actor(checkpoint, device)
    for layer in actor.layers:
        layer.reliability_mode = rel_mode
    merged = with_changes(cfg, {"model": ck_cfg.to_dict()["model"]})
    policy = ActorPolicy(actor, dims, device, deterministic=True)

    rows = []
    for s in seeds:
        env = UAVTaskEnv(merged)
        orig_reset = env.reset
        def patched_reset(*args, **kwargs):
            res = orig_reset(*args, **kwargs)
            for tab in env.coord.tables:
                tab.stale_protection = stale_protection
                tab.cooldown_steps = cooldown_steps
            return res
        env.reset = patched_reset
        m = run_episode(env, policy, s)
        rows.append({"arm": name, "seed": s, **m})
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=10)
    parser.add_argument("--checkpoint", type=str, default="checkpoints/best.pt")
    parser.add_argument("--out", type=str, default="results/prioritized_ablations")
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
        ("0_full_proposed", s4_cfg, "proxy", True, 8),
        ("1_std_gatv2_no_rel", s4_cfg, "none", True, 8),
        ("2_actual_comm_rel", s4_cfg, "actual", True, 8),
        ("3_no_proto_window_comm_heads", with_changes(s4_cfg, {"coordination": {"no_protocol": True, "no_comm_gate": True}}), "proxy", True, 8),
        ("4_no_stale_protection", s4_cfg, "proxy", False, 8),
        ("5_no_yield_cooldown", s4_cfg, "proxy", True, 0),
        ("6_no_wind_energy", with_changes(s4_cfg, {"safety": {"wind_aware_energy": False}}), "proxy", True, 8),
        ("7_cbf_disabled", with_changes(s4_cfg, {"safety": {"cbf_enabled": False}}), "proxy", True, 8),
    ]

    all_dfs = []
    for name, cfg_arm, rel_mode, stale_prot, cd_steps in arms:
        log.info("Running ablation arm: %s", name)
        df = run_arm(name, cfg_arm, seeds, args.checkpoint, rel_mode=rel_mode, stale_protection=stale_prot, cooldown_steps=cd_steps)
        all_dfs.append(df)

    ep_df = pd.concat(all_dfs, ignore_index=True)
    ep_df.to_csv(out_dir / "episodes.csv", index=False)

    metrics = ["weighted_completion_rate", "duplicate_rate", "bytes_per_uav_min", "cbf_interventions", "cbf_qp_infeasible", "min_inter_uav_dist"]
    sum_rows = []
    for arm_name, grp in ep_df.groupby("arm"):
        row: Dict[str, object] = {"arm": arm_name, "episodes": len(grp)}
        for met in metrics:
            if met not in grp.columns:
                continue
            arr = grp[met].to_numpy(dtype=float)
            lo, hi = bootstrap_ci(arr)
            row[f"{met}_mean"] = float(np.mean(arr))
            row[f"{met}_ci_low"] = lo
            row[f"{met}_ci_high"] = hi
        sum_rows.append(row)
    sum_df = pd.DataFrame(sum_rows)
    sum_df.to_csv(out_dir / "summary.csv", index=False)
    log.info("Saved prioritized ablations to %s", out_dir)


if __name__ == "__main__":
    main()
