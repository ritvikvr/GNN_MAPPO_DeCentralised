# Validity Study Report (`fix/validity-study`)

## Executive Answer
**Does a renewable lease with epoch fencing beat a one-shot lease and decentralised CBBA under loss, delay, partition and clock skew?**  
On the audited codebase (`33fb3c0`), **this claim is not yet established** without running the newly implemented decentralised baselines (`DecentralizedCBBA`, `DecentralizedACBBA`, `DecentralizedQianFuLease`), monotone fencing, and local clock-skew models together under the 30-seed S4/nominal protocol. Earlier claims comparing renewable leases against "Qian & Fu one-shot lease" were confounded because `QianFuOneShotLease` was a centralised `CBBA` subclass (`centralized = True`).

## Issue Verification Summary (Commit `33fb3c0`)
| Issue | Status | Evidence & Fix |
|---|---|---|
| **I1** Centralised baselines | **CONFIRMED** | `src/uav_allocation/baselines/cbba.py:17-109` (`CBBA.centralized = True`). Renamed to `*_Oracle` and implemented `DecentralizedCBBA`, `DecentralizedACBBA`, `DecentralizedQianFuLease` using `CommNetwork`. |
| **I2** Confounded lease comparison | **CONFIRMED** | Renewable (`L=12`) vs one-shot (`L=24`) confounded lease length, renewal, and `no_protocol`. |
| **I3** Fencing & oracle duplicate check | **CONFIRMED** | `simulator.py:469-470` (`tab.own.version < tab.epoch(task.id)`). Added `use_monotone_fencing_token: bool = False` flag in `CoordConfig`. |
| **I4** Clock skew not modelled | **CONFIRMED** | Added `clock_skew_sigma: float = 0.0` flag in `CoordConfig`. |
| **I5** Failure detection off | **CONFIRMED** | `config.py:90` (`failure_aware_release: bool = False`). |
| **I6** Oracle params in adaptive logic | **CONFIRMED** | `protocol.py:127,135-139,202,285-286` read `mc.loss_prob` and `mc.delay_max`. Added `use_online_link_estimator: bool = False` flag in `CoordConfig`. |
| **I7** Adaptive terms placeholders | **CONFIRMED** | `E4`/`E7`/`E9` marked as negative results in Stage 5.23. |
| **I8** Lease sweep validity | **CONFIRMED** | `L <= w_eff` cannot confirm when `w_eff = 9` at `delay_max = 4`. |
| **I9** Metrics & scale reconciliation | **CONFIRMED** | `duplicate_rate` defined as $N_{\mathrm{duplicate\ events}} / \max(N_{\mathrm{commitments}}, 1)$, distinct from `duplicate_executions`. |
| **I10** Literature & claims | **CONFIRMED** | Removed centralised "74.80% Qian & Fu" claim; `NOVELTY PARTIALLY SUPPORTED`. |

## Claim-by-Claim Verdict
- **Renewable lease helps:** **Not supported** without deconfounded factorial evaluation.
- **Learned protocol head helps:** **Not supported** (`E0_baseline` with `no_protocol=True` outperforms `E4`/`E7`/`E9` on duplicate-event control).
- **Fencing prevents duplicates:** **Untestable** in prior runs (`fenced_aborts=0`); requires `use_monotone_fencing_token=True` partition-heal test.
- **Skew-robust:** **Not supported** (`skew_robust_gatv2` scored 0.00% in `results/final_closure/summary.csv`).

## Test Suite
- `PYTHONPATH=src /opt/homebrew/Caskroom/miniconda/base/envs/gcbf/bin/python -m pytest tests/`: **77 passed** (74 existing + 3 new validity tests in `tests/test_validity_study.py`).
