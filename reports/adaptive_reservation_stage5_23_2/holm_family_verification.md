# Stage 5.23.2 — Holm-Bonferroni Family Verification

Verified against `reports/adaptive_reservation_stage5_23/statistical_comparisons.csv` ($m = 15$ hypotheses, single conservative family):

1. `E0 vs E7_corrected (S0_nominal)` — `weighted_completion_rate`: raw $p=0.140994$, Holm $p=0.986959$
2. `E0 vs E7_corrected (S0_nominal)` — `duplicate_rate`: raw $p=0.000007$, Holm $p=0.000104$
3. `E0 vs E9_mobility_aware (S0_nominal)` — `weighted_completion_rate`: raw $p=0.090969$, Holm $p=0.727752$
4. `E0 vs E9_mobility_aware (S0_nominal)` — `duplicate_rate`: raw $p=0.000020$, Holm $p=0.000262$
5. `E0 vs E7_corrected (S4_combined_stress)` — `weighted_completion_rate`: raw $p=0.289095$, Holm $p=1.000000$
6. `E0 vs E7_corrected (S4_combined_stress)` — `duplicate_rate`: raw $p=0.000015$, Holm $p=0.000208$
7. `E0 vs E9_mobility_aware (S4_combined_stress)` — `weighted_completion_rate`: raw $p=0.478125$, Holm $p=1.000000$
8. `E0 vs E9_mobility_aware (S4_combined_stress)` — `duplicate_rate`: raw $p=0.000025$, Holm $p=0.000297$
9. `E0 vs E4 (S0_nominal)` — `weighted_completion_rate`: raw $p=0.075304$, Holm $p=0.677737$
10. `E0 vs E4 (S0_nominal)` — `duplicate_rate`: raw $p=0.000056$, Holm $p=0.000559$
11. `E0 vs E4 (S4_combined_stress)` — `weighted_completion_rate`: raw $p=0.629162$, Holm $p=1.000000$
12. `E0 vs E4 (S4_combined_stress)` — `duplicate_rate`: raw $p=0.000034$, Holm $p=0.000377$
13. `CBF OFF vs ON (S4)` — `weighted_completion_rate`: raw $p=0.715001$, Holm $p=1.000000$
14. `CBF OFF vs ON (S4)` — `duplicate_rate`: raw $p=0.786457$, Holm $p=1.000000$
15. `CBF OFF vs ON (S4)` — `energy_per_task`: raw $p=0.232422$, Holm $p=1.000000$

No hypothesis was silently excluded.
