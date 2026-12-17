#!/usr/bin/env python
"""Diagnostic trace for E6 vs E5 vs E0 on seeds 2000000-2000001."""
from __future__ import annotations

from pathlib import Path
import pandas as pd

from uav_allocation.algorithms.rollout import ActorPolicy, run_episode
from uav_allocation.config import load_config, with_changes
from uav_allocation.coordination.reservations import ResStatus
from uav_allocation.environment.simulator import UAVTaskEnv
from uav_allocation.evaluation.evaluate import load_actor
from uav_allocation.utils import get_device

out_dir = Path("results/e6_diagnostic")
out_dir.mkdir(parents=True, exist_ok=True)

base_cfg = with_changes(load_config("configs/default.yaml"), {
    "env": {"n_uavs": 6, "n_tasks": 16, "n_bases": 1, "arena": 500.0}
})
scenarios = {
    "S0_nominal": {"comm": {"loss_prob": 0.05, "delay_min": 0, "delay_max": 2, "partition_prob": 0.0}, "env": {"failure_rate": 0.0}},
    "S4_combined_stress": {"comm": {"loss_prob": 0.35, "delay_min": 1, "delay_max": 4, "partition_prob": 0.05, "partition_duration": 40}, "env": {"failure_rate": 0.002}},
}
variants = {
    "E0_baseline": {"coordination": {"no_protocol": True, "no_comm_gate": True}},
    "E5_comm_aware_adaptive": {"coordination": {"adaptive_lease": True, "confidence_weighted": True, "no_comm_gate": False}},
    "E6_full_proposed": {"coordination": {"adaptive_lease": True, "confidence_weighted": True, "challenge_enabled": True}},
}

device = get_device("auto")
actor, ck_cfg, dims = load_actor("checkpoints/best.pt", device)
policy = ActorPolicy(actor, dims, device, deterministic=True)

diag_rows = []
for s_name, s_ch in scenarios.items():
    scfg = with_changes(base_cfg, s_ch)
    for v_name, v_ch in variants.items():
        vcfg = with_changes(scfg, v_ch)
        vcfg = with_changes(vcfg, {"model": ck_cfg.to_dict()["model"]})
        for seed in [2000000, 2000001]:
            env = UAVTaskEnv(vcfg)
            m = run_episode(env, policy, seed)
            diag_rows.append({
                "scenario": s_name,
                "variant": v_name,
                "seed": seed,
                "completion": m["weighted_completion_rate"],
                "duplicate_rate": m["duplicate_rate"],
                "yields": m["yields"],
                "challenges": float(env.coord.metrics.get("challenges", 0.0)) if env.mode != "centralized" else 0.0,
                "conflicts": m.get("conflicts", 0.0),
                "bytes_per_uav_min": m["bytes_per_uav_min"],
            })

df = pd.DataFrame(diag_rows)
df.to_csv(out_dir / "challenge_analysis.csv", index=False)
print(df.to_string(index=False))
