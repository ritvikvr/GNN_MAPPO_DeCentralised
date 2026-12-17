# Reproducibility Guide (WP7)

```bash
# 1. Run full test suite (57 tests)
PYTHONPATH=src python -m pytest tests/

# 2. Run 10-seed prioritized ablations (S4)
PYTHONPATH=src python scripts/run_prioritized_ablations.py --seeds 10

# 3. Run 10-seed standalone protocol evaluation (S4)
PYTHONPATH=src python scripts/run_protocol_contribution_eval.py --seeds 10

# 4. Run 10-seed R0-R6 reservation benchmark & cooldown sweep
PYTHONPATH=src python scripts/run_reservation_benchmark.py --seeds 10

# 5. Run 20-seed distributed-systems study (CBBA, ACBBA, Qian-Fu, lease sweep, clock skew)
PYTHONPATH=src python scripts/run_distributed_systems_study.py --seeds 20
```
