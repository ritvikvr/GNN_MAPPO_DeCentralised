# Stage 5.22.1 — Experimental Data Audit

All numerical results in the Stage 5.22 manuscript were verified directly against the original CSV files:
- `results/adaptive_reservation_stage5_17/summary.csv` (30 matched seeds `2000000–2000029`, S0 & S4)
- `results/adaptive_reservation_stage5_4/summary.csv` (30 matched seeds `2000000–2000029`, E4 under S0 & S4)
- `results/adaptive_reservation_stage5_19/scalability_summary.csv` (10 seeds under S4, `6u_16t` to `16u_48t`)
- `results/adaptive_reservation_stage5_20/cbf_comparison.csv` (10 seeds under S4, `cbf_enabled` False vs. True)
- `results/adaptive_reservation_stage5_20/comm_loss_sweep.csv` (10 seeds, `loss_prob` $\in \{0.0, 0.2, 0.4\}$)

## Discrepancy Report
**Zero numerical discrepancies** were found between the Stage 5.22 tables/manuscript and the source CSVs. Note that Stage 5.4 `summary.csv` does not include `energy_per_task_mean` for `E4`, whereas `E0/E7/E9` in Stage 5.17 include `energy_per_task_mean`; this is explicitly noted in the manuscript.
# Stage 5.22.1 — Experimental Data Audit

All numerical results in the Stage 5.22 manuscript were verified directly against the original CSV files:
- `results/adaptive_reservation_stage5_17/summary.csv` (30 matched seeds `2000000–2000029`, S0 & S4)
- `results/adaptive_reservation_stage5_4/summary.csv` (30 matched seeds `2000000–2000029`, E4 under S0 & S4)
- `results/adaptive_reservation_stage5_19/scalability_summary.csv` (10 seeds under S4, `6u_16t` to `16u_48t`)
- `results/adaptive_reservation_stage5_20/cbf_comparison.csv` (10 seeds under S4, `cbf_enabled` False vs. True)
- `results/adaptive_reservation_stage5_20/comm_loss_sweep.csv` (10 seeds, `loss_prob` $\in \{0.0, 0.2, 0.4\}$)

## Discrepancy Report
**Zero numerical discrepancies** were found between the Stage 5.22 tables/manuscript and the source CSVs. Note that Stage 5.4 `summary.csv` does not include `energy_per_task_mean` for `E4`, whereas `E0/E7/E9` in Stage 5.17 include `energy_per_task_mean`; this is explicitly noted in the manuscript.
