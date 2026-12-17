#!/usr/bin/env python
"""P2: Separate reservation benchmark (R0-R6) and cooldown sweep (0, 2, 4, 8, 16)."""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

from uav_allocation.algorithms.rollout import ActorPolicy, run_episode
from uav_allocation.config import Config, load_config, with_changes
from uav_allocation.environment.simulator import UAVTaskEnv
from uav_allocation.evaluation.evaluate import load_actor, seeds_from
from uav_allocation.utils import get_device, get_logger

log = get_logger("res_bench")


def bootstrap_ci(arr: np.ndarray, n_boot: int = 5000, ci: float = 0.95) -> Tuple[float, float]:
    if len(arr) <= 1 or np.allclose(arr, arr[0]):
        m = float(np.mean(arr))
        return m, m
    rng = np.random.default_rng(42)
    boot = rng.choice(arr, size=(n_boot, len(arr)), replace=True).mean(axis=1)
    return float(np.percentile(boot, (1.0 - ci) / 2.0 * 100.0)), float(np.percentile(boot, (1.0 + ci) / 2.0 * 100.0))


def eval_variant(
    name: str,
    cfg: Config,
    seeds: List[int],
    checkpoint: str,
    stale_protection: bool = True,
    cooldown_steps: int = 8,
) -> pd.DataFrame:
    device = get_device("auto")
    actor, ck_cfg, dims = load_actor(checkpoint, device)
    merged = with_changes(cfg, {"model": ck_cfg.to_dict()["model"]})
    policy = ActorPolicy(actor, dims, device, deterministic=True)
    rows = []
    for s in seeds:
        env = UAVTaskEnv(merged)
        orig_reset = env.reset

        def patched_reset(*a, **kw):
            res = orig_reset(*a, **kw)
            for tab in env.coord.tables:
                tab.stale_protection = stale_protection
                tab.cooldown_steps = cooldown_steps
            return res

        env.reset = patched_reset
        m = run_episode(env, policy, s)
        completed = max(1.0, float(env.m.get("completed", 1.0)))
        rows.append({
            "variant": name,
            "seed": s,
            "weighted_completion_rate": m["weighted_completion_rate"],
            "duplicate_rate": m["duplicate_rate"],
            "reassignment_rate": m.get("reassignment_rate", 0.0),
            "yields": m.get("yields", 0.0),
            "bytes_per_completed_task": float(env.comm.stats.get("bytes", 0.0)) / completed,
        })
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=10)
    parser.add_argument("--checkpoint", type=str, default="checkpoints/best.pt")
    parser.add_argument("--out", type=str, default="results/reservation_benchmark")
    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    seeds = seeds_from(0, args.seeds)

    base_cfg = load_config("configs/default.yaml")
    s4_cfg = with_changes(base_cfg, {
        "comm": {"loss_prob": 0.35, "delay_min": 1, "delay_max": 4, "partition_prob": 0.05, "partition_duration": 40},
        "env": {"failure_rate": 0.002},
    })

    variants = [
        ("R0_no_coord", with_changes(s4_cfg, {"coordination": {"enabled": False}}), False, 0),
        ("R1_det_lease", with_changes(s4_cfg, {"coordination": {"no_adaptive_window": True, "no_protocol": True, "no_comm_gate": True}}), False, 0),
        ("R2_lease_epoch_stale", with_changes(s4_cfg, {"coordination": {"no_adaptive_window": True, "no_protocol": True, "no_comm_gate": True}}), True, 0),
        ("R3_plus_adaptive_win", with_changes(s4_cfg, {"coordination": {"no_protocol": True, "no_comm_gate": True}}), True, 0),
        ("R4_plus_proto_head", with_changes(s4_cfg, {"coordination": {"no_comm_gate": True}}), True, 0),
        ("R5_plus_cooldown_8", with_changes(s4_cfg, {"coordination": {"no_comm_gate": True}}), True, 8),
        ("R6_full_reconcile", s4_cfg, True, 8),
    ]

    r_dfs = [eval_variant(n, c, seeds, args.checkpoint, st, cd) for n, c, st, cd in variants]
    ep_r = pd.concat(r_dfs, ignore_index=True)
    ep_r.to_csv(out_dir / "r0_r6_episodes.csv", index=False)

    cd_dfs = [eval_variant(f"cooldown_{cd}", s4_cfg, seeds, args.checkpoint, True, cd) for cd in [0, 2, 4, 8, 16]]
    ep_cd = pd.concat(cd_dfs, ignore_index=True)
    ep_cd.to_csv(out_dir / "cooldown_sweep_episodes.csv", index=False)

    for tag, df in [("r0_r6_summary.csv", ep_r), ("cooldown_sweep_summary.csv", ep_cd)]:
        rows = []
        for v, grp in df.groupby("variant"):
            row: Dict[str, object] = {"variant": v, "episodes": len(grp)}
            for met in ["weighted_completion_rate", "duplicate_rate", "reassignment_rate", "yields", "bytes_per_completed_task"]:
                arr = grp[met].to_numpy(dtype=float)
                lo, hi = bootstrap_ci(arr)
                row[f"{met}_mean"] = float(np.mean(arr))
                row[f"{met}_ci_low"] = lo
                row[f"{met}_ci_high"] = hi
            rows.append(row)
        pd.DataFrame(rows).to_csv(out_dir / tag, index=False)
    log.info("Reservation benchmark complete! Saved to %s", out_dir)


if __name__ == "__main__":
    main()
