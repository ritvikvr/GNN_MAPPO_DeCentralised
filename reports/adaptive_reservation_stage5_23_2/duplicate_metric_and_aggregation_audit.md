# Stage 5.23.2 — Duplicate-Event Metric & Aggregation Audit

## 1. Source-Code Event Taxonomy (`src/uav_allocation/environment/simulator.py`)
1. **E8 Proactive Yields:** `self.m["proactive_yields"] += 1` (`line 606`) and `self.m["duplicates"] += 1` (`line 608`) only when E8 diagnostic proactive yielding is enabled. In Stage 5.17 (`E0`, `E7`, `E9`) and Stage 5.4 (`E4`), E8 proactive yielding is **not** activated (`proactive_yields` is not in `episodes.csv`).
2. **Simultaneous Duplicate Executions:** `self.m["duplicate_executions"] += 1` (`line 463`) also invokes `self._abort_duplicate(u, t, comp, task)` (`line 464`), which increments `self.m["duplicates"] += 1` (`line 480`). Thus `duplicate_executions` is a strict subset of `duplicates` (`0.0` across all Stage 5.17 S0/S4 episodes).
3. **Abstract Numerator Alignment:** For the Stage 5.17 (`E0`, `E7`, `E9`) and Stage 5.4 (`E4`) benchmarks, the numerator `m["duplicates"]` comprises **physics-level duplicate aborts** (`line 393`) and **arrival-time duplicate aborts** (`lines 464, 471`).

## 2. Aggregation Verification
Verified directly against `results/adaptive_reservation_stage5_17/episodes.csv` and `summary.csv`:
- `ep17[(scenario=='S0_nominal') & (variant=='E0_baseline')]['duplicate_rate'].mean()` = `0.03958677330581354`
- `s17['duplicate_rate_mean']` = `0.0395867733058135`
- **Conclusion:** Reported percentages represent the **mean of episode-level ratios** (one episode per seed, so identical to the mean of seed-level ratios), **not** the ratio of aggregated event counts.
