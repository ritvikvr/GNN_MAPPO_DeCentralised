#!/usr/bin/env python
"""20-seed distributed-systems study:
1. Decentralised baselines (CBBA, ACBBA, Qian & Fu one-shot, claim-timeout-only, GATv2-MAPPO)
2. Lease duration x renew period sweep against loss, outage, and partition rates
3. Clock skew + executor-side fencing check measuring duplicate-execution rate
"""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

from uav_allocation.algorithms.rollout import ActorPolicy, run_episode
from uav_allocation.config import Config, load_config, with_changes
from uav_allocation.environment.simulator import UAVTaskEnv
from uav_allocation.evaluation.evaluate import evaluate_method, load_actor, seeds_from
from uav_allocation.utils import get_device, get_logger

log = get_logger("dist_study")


def bootstrap_ci(arr: np.ndarray, n_boot: int = 5000, ci: float = 0.95) -> Tuple[float, float]:
    if len(arr) <= 1 or np.allclose(arr, arr[0]):
        m = float(np.mean(arr))
        return m, m
    rng = np.random.default_rng(42)
    boot = rng.choice(arr, size=(n_boot, len(arr)), replace=True).mean(axis=1)
    return float(np.percentile(boot, (1.0 - ci) / 2.0 * 100.0)), float(np.percentile(boot, (1.0 + ci) / 2.0 * 100.0))


def agg_ci(df: pd.DataFrame, group_cols: List[str], metrics: List[str]) -> pd.DataFrame:
    rows = []
    for keys, grp in df.groupby(group_cols):
        if not isinstance(keys, tuple):
            keys = (keys,)
        row: Dict[str, object] = {k: v for k, v in zip(group_cols, keys)}
        row["episodes"] = len(grp)
        for met in metrics:
            if met not in grp.columns:
                continue
            arr = grp[met].to_numpy(dtype=float)
            lo, hi = bootstrap_ci(arr)
            row[f"{met}_mean"] = float(np.mean(arr))
            row[f"{met}_ci_low"] = lo
            row[f"{met}_ci_high"] = hi
        rows.append(row)
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=20)
    parser.add_argument("--checkpoint", type=str, default="checkpoints/best.pt")
    parser.add_argument("--out", type=str, default="results/distributed_systems_study")
    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    seeds = seeds_from(0, args.seeds)
    base_cfg = load_config("configs/default.yaml")
    s4_cfg = with_changes(base_cfg, {
        "comm": {"loss_prob": 0.35, "delay_min": 1, "delay_max": 4, "partition_prob": 0.05, "partition_duration": 40},
        "env": {"failure_rate": 0.002},
    })

    # 1. Decentralised Baselines + Claim-Timeout-Only Ablation
    log.info("=== Part 1: Decentralised Baselines (20 seeds) ===")
    base_dfs = []
    for label, m_type, cfg_m, ckpt in [
        ("gatv2_mappo", "gnn_mappo", s4_cfg, args.checkpoint),
        ("claim_timeout_only", "gnn_mappo", with_changes(s4_cfg, {"coordination": {"no_protocol": True, "lease_duration": 12, "renew_period": 11}}), args.checkpoint),
        ("cbba", "cbba", s4_cfg, None),
        ("acbba", "acbba", s4_cfg, None),
        ("qian_fu_oneshot", "qian_fu_oneshot", s4_cfg, None),
    ]:
        df = evaluate_method(m_type, cfg_m, seeds, checkpoint=ckpt, condition="S4")
        df["method_label"] = label
        base_dfs.append(df)
    ep_base = pd.concat(base_dfs, ignore_index=True)
    ep_base.to_csv(out_dir / "baselines_episodes.csv", index=False)
    agg_ci(ep_base, ["method_label"], ["weighted_completion_rate", "duplicate_rate", "bytes_per_uav_min"]).to_csv(
        out_dir / "baselines_summary.csv", index=False
    )

    # 2. Lease Duration x Renew Period Sweep against Loss, Outage, Partition
    log.info("=== Part 2: Lease & Renew Sweep (20 seeds) ===")
    sweep_dfs = []
    impairments = [
        ("nominal", {"loss_prob": 0.05, "outage_prob": 0.0, "partition_prob": 0.0}),
        ("high_loss_outage_part", {"loss_prob": 0.35, "outage_prob": 0.05, "partition_prob": 0.05, "partition_duration": 40}),
    ]
    for imp_name, comm_ch in impairments:
        for lease in [6, 12, 24]:
            for renew in [2, 4, 8]:
                if renew >= lease:
                    continue
                scfg = with_changes(s4_cfg, {"comm": comm_ch, "coordination": {"lease_duration": lease, "renew_period": renew}})
                df = evaluate_method("gnn_mappo", scfg, seeds, checkpoint=args.checkpoint, condition=imp_name)
                df["impairment"] = imp_name
                df["lease_duration"] = lease
                df["renew_period"] = renew
                sweep_dfs.append(df)
    ep_sweep = pd.concat(sweep_dfs, ignore_index=True)
    ep_sweep.to_csv(out_dir / "lease_sweep_episodes.csv", index=False)
    agg_ci(ep_sweep, ["impairment", "lease_duration", "renew_period"], ["weighted_completion_rate", "duplicate_rate", "bytes_per_uav_min"]).to_csv(
        out_dir / "lease_sweep_summary.csv", index=False
    )

    # 3. Clock Skew & Executor-Side Fencing Check
    log.info("=== Part 3: Clock Skew & Fencing Check (20 seeds) ===")
    device = get_device("auto")
    actor, ck_cfg, dims = load_actor(args.checkpoint, device)
    merged = with_changes(s4_cfg, {"model": ck_cfg.to_dict()["model"]})
    policy = ActorPolicy(actor, dims, device, deterministic=True)
    fence_rows = []
    for skew_std in [0.0, 2.0]:
        for fencing in [False, True]:
            for s in seeds:
                env = UAVTaskEnv(merged)
                env.fencing_check = fencing
                rng = np.random.default_rng(s + 999)
                offsets = rng.normal(0.0, skew_std, size=merged.env.n_uavs).round().astype(int)

                def on_step(e: UAVTaskEnv) -> None:
                    if skew_std > 0:
                        for tab in e.coord.tables:
                            if tab.own is not None:
                                tab.own = tab.own.__class__(**{**tab.own.__dict__, "timestamp": max(0, tab.own.timestamp + int(offsets[tab.uav_id]))})

                m = run_episode(env, policy, s, on_step=on_step)
                fence_rows.append({
                    "skew_std": skew_std,
                    "fencing_check": fencing,
                    "seed": s,
                    "weighted_completion_rate": m["weighted_completion_rate"],
                    "duplicate_rate": m["duplicate_rate"],
                    "duplicate_executions": float(env.m.get("duplicate_executions", 0.0)),
                    "fenced_aborts": float(env.m.get("fenced_aborts", 0.0)),
                })
    ep_fence = pd.DataFrame(fence_rows)
    ep_fence.to_csv(out_dir / "fencing_episodes.csv", index=False)
    agg_ci(ep_fence, ["skew_std", "fencing_check"], ["weighted_completion_rate", "duplicate_rate", "duplicate_executions", "fenced_aborts"]).to_csv(
        out_dir / "fencing_summary.csv", index=False
    )
    log.info("Distributed systems study complete! Saved to %s", out_dir)


if __name__ == "__main__":
    main()
