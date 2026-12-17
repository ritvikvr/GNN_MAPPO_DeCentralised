# Stage 5.22 Reproducibility Checklist

## 1. Environment & Dependencies
- **Python Environment:** `/opt/homebrew/Caskroom/miniconda/base/envs/gcbf/bin/python`
- **PYTHONPATH:** `src`
- **Test Suite Command:**
  ```bash
  PYTHONPATH=src /opt/homebrew/Caskroom/miniconda/base/envs/gcbf/bin/python -m pytest tests/
  ```

## 2. Frozen Configuration
- **Primary Operating Configuration:** `E0_baseline`
- **Comparison Configuration:** `E4_confidence_weighted`
- **Experimental Reference:** `E7_corrected`
- **Diagnostic Instrumentation Only:** `E8_proactive_yield`
- **Frozen Negative Result:** `E9_actual_mobility`

## 3. Matched Held-Out Seeds & RNG Control
- **30-Seed Benchmark Range:** `2000000–2000029`
- **RNG Streams Reset Per Episode:** Python `random`, `numpy.random`, `torch.manual_seed`, and `torch.cuda.manual_seed_all` (when CUDA is available).

## 4. Verified Benchmark Artifacts
- `results/adaptive_reservation_stage5_4/{episodes.csv, summary.csv, statistical_comparisons.csv}`
- `results/adaptive_reservation_stage5_17/{episodes.csv, summary.csv, statistical_comparisons.csv}`
- `results/adaptive_reservation_stage5_19/{scalability_episodes.csv, scalability_summary.csv}`
- `results/adaptive_reservation_stage5_20/{cbf_comparison.csv, comm_loss_sweep.csv}`
- `reports/adaptive_reservation_stage5_21/{research_novelty_audit.md, literature_comparison_matrix.csv, references.bib}`
- `reports/adaptive_reservation_stage5_22/{claim_evidence_audit.csv, final_research_assessment.md, reproducibility_checklist.md}`
- `reports/adaptive_reservation_stage5_22/tables/` and `reports/adaptive_reservation_stage5_22/figures/`
- `reports/adaptive_reservation_stage5_22/manuscript/research_paper_draft.md`
