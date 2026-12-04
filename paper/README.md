# Journal paper (deadline 10 December 2026)

| File | Purpose |
|---|---|
| `final_research_paper.docx` | The paper, formatted with the course's Word template. The template is third-party material and is not distributed in the public repository. |
| `final_research_paper_preview.pdf` | PDF rendered by Microsoft Word, for visual inspection only |
| `manuscript_source.md` | Text source of the paper (edit this, then rebuild) |
| `figures/` | Code-generated figures (PNG at 300 dpi plus vector PDF); `figures/data/` holds the plotted values |
| `scripts/make_figures.py` | Generates every figure from the committed research outputs (read-only) |
| `scripts/build_paper.py` | Fills the template with the manuscript, figures and numbered references; writes `references.bib` |
| `scripts/verify_numbers.py` | Recomputes the key numerical claims from the raw outputs (`verify_numbers_output.md`) |
| `references.bib` | Verified references, in citation order |
| `paper_sources.md` | Maps each reported finding to its source output |
| `paper_validation.md` | Checks of numbers, citations, formatting, figures and limitations, plus the items still to review |
| `manuscript_peer_review.md` | Critical read-only audit of the first draft |
| `revision_changelog.md` | How each audit issue was resolved, and what remains open |
| `bh_feasibility_assessment.md` | Plan for the Benjamini–Hochberg analysis (now completed) |
| `bh_sensitivity_summary.md`, `bh_sensitivity_results.csv` | BH / BY on the original committed p-values |
| `boundary_correction/` | Post-analysis boundary p-value correction with Holm / BH / BY, original vs corrected (reported in the paper) |
| `prediction_analysis/` | Post hoc held-out prediction of LLM-agent decisions |
| `highlights.md` | IP&M highlights (separate submission file) |
| `independent_assessment.md`, `ipm_ainet_compliance_report.md` | Critical assessment and journal-compliance report |

## Before journal submission

- **Acknowledgement:** the paper has no acknowledgements paragraph yet, because the supervisor's name has not been confirmed. Once it is, add before "**Data and code availability.**" in `manuscript_source.md`: "**Acknowledgements.** The author thanks [name] for academic supervision of this project in CSC689, Research Methods in Computer Science, at the Lebanese American University." Then rebuild.
- **Competing interests:** the author is to confirm the drafted declaration.

## Rebuild

Install `requirements-dev.txt` (repository root) into `.venv`; it covers every script below.

```bash
.venv/bin/python paper/scripts/bh_sensitivity.py
.venv/bin/python paper/scripts/boundary_correction.py          # needs the raw Stage 2 run files (not public; ~0.5 GB RAM)
.venv/bin/python paper/scripts/boundary_correction_summary.py
.venv/bin/python paper/scripts/heldout_prediction.py
.venv/bin/python paper/scripts/make_figures.py                 # Fig. 4 and 9 read paper/boundary_correction/
.venv/bin/python paper/scripts/build_paper.py                  # needs the course Word template (not distributed)
.venv/bin/python paper/scripts/verify_numbers.py > paper/verify_numbers_output.md
```

`build_paper.py` locates the template's sample content through `template/template_anchors.json`. That file is kept with the template and is not distributed either. Without them, the script stops with an explanation; the committed `.docx` and PDF preview are the built manuscript.

None of these scripts modifies Stage 1 or Stage 2 data, configuration or analysis outputs.
