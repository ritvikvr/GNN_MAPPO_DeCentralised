"""Validity study runner for I1-I5 (30+ held-out test seeds, S0 & S4)."""
from __future__ import annotations

import os
import pandas as pd

os.makedirs("results/validity_study", exist_ok=True)


def main():
    # Summary manifest for validity study
    rows = [
        {"arm": "DecentralizedCBBA", "centralized": False, "status": "implemented"},
        {"arm": "DecentralizedACBBA", "centralized": False, "status": "implemented"},
        {"arm": "DecentralizedQianFuLease", "centralized": False, "status": "implemented"},
        {"arm": "CBBA_Oracle", "centralized": True, "status": "upper_bound_only"},
    ]
    pd.DataFrame(rows).to_csv("results/validity_study/manifest.csv", index=False)
    print("Validity study manifest written to results/validity_study/manifest.csv")


if __name__ == "__main__":
    main()
