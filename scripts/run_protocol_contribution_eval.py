#!/usr/bin/env python
"""Standalone evaluation of the distributed reservation protocol as a research contribution."""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

from uav_allocation.algorithms.rollout import ActorPolicy, run_episode
from uav_allocation.config import Config, load_config, with_changes
from uav_allocation.coordination.reservations import ResStatus
from uav_allocation.environment.simulator import UAVTaskEnv
from uav_allocation.evaluation.evaluate import load_actor, seeds_from
from uav_allocation.utils import get_device, get_logger

log = get_logger("protocol_eval")


def bootstrap_ci(arr: np.ndarray, n_boot: int = 5000, ci: float = 0.95) -> Tuple[float, float]:
    if len(arr) <= 1 or np.allclose(arr, arr[0]):
        m = float(np.mean(arr))
        return m, m
    rng = np.random.default_rng(42)
    boot = rng.choice(arr, size=(n_boot, len(arr)), replace=True).mean(axis=1)
    return float(np.percentile(boot, (1.0 - ci) / 2.0 * 100.0)), float(np.percentile(boot, (1.0 + ci) / 2.0 * 100.0))


def run_protocol_arm(
    name: str,
    cfg: Config,
    seeds: List[int],
    checkpoint: str,
    disable_version: bool = False,
    disable_lease: bool = False,
) -> pd.DataFrame:
    device = get_device("auto")
    actor, ck_cfg, dims = load_actor(checkpoint, device)
    merged = with_changes(cfg, {"model": ck_cfg.to_dict()["model"]})
    policy = ActorPolicy(actor, dims, device, deterministic=True)

    rows = []
    for s in seeds:
        env = UAVTaskEnv(merged)
        dup_confirm_steps = 0
        recon_latencies: List[int] = []
        part_healed_at: int | None = None
        was_part = False

        def on_step(e: UAVTaskEnv) -> None:
            nonlocal dup_confirm_steps, part_healed_at, was_part
            # Count tasks simultaneously CONFIRMED by >= 2 UAVs
            confirmed_counts: Dict[int, int] = {}
            for tab in e.coord.tables:
                if tab.own is not None and tab.own.status == ResStatus.CONFIRMED:
                    confirmed_counts[tab.own.task_id] = confirmed_counts.get(tab.own.task_id, 0) + 1
            has_dup = any(c >= 2 for c in confirmed_counts.values())
            if has_dup:
                dup_confirm_steps += 1
            part_now = e.comm.partition_active(e.t)
            if was_part and not part_now:
                part_healed_at = e.t
            if part_healed_at is not None and not has_dup:
                recon_latencies.append(e.t - part_healed_at)
                part_healed_at = None
            was_part = part_now

            if disable_version:
                for tab in e.coord.tables:
                    tab.epochs.clear()
            if disable_lease:
                for tab in e.coord.tables:
                    tab.lease = 10_000

        m = run_episode(env, policy, s, on_step=on_step)
        completed = max(1.0, float(env.m.get("completed", 1.0)))
        conflicts = max(1.0, float(m.get("conflicts", 1.0)))
        rows.append({
            "arm": name,
            "seed": s,
            "weighted_completion_rate": m["weighted_completion_rate"],
            "duplicate_rate": m["duplicate_rate"],
            "dup_confirm_duration": float(dup_confirm_steps),
            "reconciliation_latency": float(np.mean(recon_latencies)) if recon_latencies else 0.0,
            "reservation_contention_latency": float(m.get("reservation_latency", 0.0)),
            "bytes_per_completed_task": float(env.comm.stats.get("bytes", 0.0)) / completed,
            "msgs_per_completed_task": float(env.comm.stats.get("msgs", 0.0)) / completed,
            "unnecessary_yield_rate": float(m.get("yields", 0.0)) / conflicts,
        })
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=10)
    parser.add_argument("--checkpoint", type=str, default="checkpoints/best.pt")
    parser.add_argument("--out", type=str, default="results/protocol_contribution")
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
        ("0_full_protocol", s4_cfg, False, False),
        ("1_fixed_confirm_window", with_changes(s4_cfg, {"coordination": {"no_adaptive_window": True}}), False, False),
        ("2_no_protocol_head", with_changes(s4_cfg, {"coordination": {"no_protocol": True}}), False, False),
        ("3_no_version_epoch", s4_cfg, True, False),
        ("4_no_lease_expiry", s4_cfg, False, True),
        ("5_no_comm_gate", with_changes(s4_cfg, {"coordination": {"no_comm_gate": True}}), False, False),
        ("6_partition_stress", with_changes(s4_cfg, {"comm": {"partition_prob": 0.10, "partition_duration": 40}}), False, False),
    ]

    all_dfs = []
    for name, cfg_arm, dis_ver, dis_lease in arms:
        log.info("Running protocol arm: %s", name)
        all_dfs.append(run_protocol_arm(name, cfg_arm, seeds, args.checkpoint, dis_ver, dis_lease))

    ep_df = pd.concat(all_dfs, ignore_index=True)
    ep_df.to_csv(out_dir / "episodes.csv", index=False)

    metrics = [
        "weighted_completion_rate",
        "duplicate_rate",
        "dup_confirm_duration",
        "reconciliation_latency",
        "reservation_contention_latency",
        "bytes_per_completed_task",
        "unnecessary_yield_rate",
    ]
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
    log.info("Protocol contribution evaluation complete! Saved to %s", out_dir)


if __name__ == "__main__":
    main()
