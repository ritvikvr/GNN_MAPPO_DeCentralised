# Stage 5.23 — Reproducibility Appendix

- **Python Environment:** `/opt/homebrew/Caskroom/miniconda/base/envs/gcbf/bin/python`
- **PYTHONPATH:** `src`
- **Test Command & Result:** `PYTHONPATH=src /opt/homebrew/Caskroom/miniconda/base/envs/gcbf/bin/python -m pytest tests/` -> `74 passed in 11.11s`
- **Matched Held-Out Seeds:** `2000000–2000029` (30 seeds for S0/S4; 10 seeds for CBF, loss sweep, and scalability)
- **RNG Control:** Python `random`, `numpy.random`, `torch.manual_seed`, and `torch.cuda.manual_seed_all` reset per episode.
- **Primary Outputs:** `results/adaptive_reservation_stage5_{4,17,19,20}/` and `reports/adaptive_reservation_stage5_23/`
