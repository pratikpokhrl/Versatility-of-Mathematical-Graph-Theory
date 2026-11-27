# INSSC_conference: conference paper package

**Paper:** *Versatility of Mathematical Graph Theory in Social Science, Management and Engineering: When Does a Central Element Become a Critical One?*
**Authors:** Pratik Pokhrel (corresponding author, pratik.083bel026@acem.edu.np), Shanker Dhakal, Binayak Ojha, Bipun Man Pati, all at ACEM, Kathmandu.
**Package date:** 27 November 2026.

## Folders

| Folder | Contents |
|---|---|
| `01_manuscript/` | **`final_v3.pdf`** and **`final_v3.docx`**: the submission files. They are identical, because the PDF is exported from the Word file (10 pages, black, justified, Times New Roman 10 pt, margins 1.8 cm / 1.6 cm). `final_v3_latex_version.pdf` is the LaTeX typeset version, and `conference_v3.tex` is its source. |
| `02_figures/` | `pdf/` vector figures, `png/` 300-dpi images (used in the Word file), `tikz_source/` the drawn diagram (Fig. 1). |
| `03_data_csv/` | All data behind the figures and numbers (see the table below). |
| `04_tables_latex/` | The generated ministry table. |
| `05_numbers_macros/` | Every number printed in the paper, written by the code (`numbers*.tex`). |
| `06_references/` | `references.bib` (Crossref-verified DOIs), `references_local.bib` (web sources), `references_verified.csv` (verification log), `conference_v3.bbl` (the 44 references as used). |
| `07_code/` | Python code that creates every figure and number, plus the Word and PDF build scripts and `requirements.txt`. |

## Which data file is behind which figure

| Figure in the paper | Data file(s) in `04_data_csv/` | Made by (`08_code/`) |
|---|---|---|
| Fig. 1: connected vs reached in time | none (illustrative drawing) | `tikz_source/static_vs_temporal.tex` |
| Fig. 2: karate club and pair spreading | `social_seed_rules.csv`, `social_reach_probability.csv` | `generate_figures.py` |
| Fig. 3: single-starter spread vs centrality | `social_single_seed_spread.csv` | `generate_figures.py`, `analyses.py` |
| Fig. 4 and Table 4: ministry network | `nepal_ministries_2026.csv`, `nepal_ministry_events_2018.csv` | `ministry_network.py` |
| Fig. 5: supply network | `supply_node_criticality.csv` | `generate_figures.py`, `network_analysis.py` |
| Fig. 6: 300 random supply networks | `supply_ensemble.csv` | `analyses.py` |
| Fig. 7: warning-network placement rules | `ews_fig7_designs_13floods.csv` | `ews_case.py` |
| Fig. 8: algebraic connectivity vs coverage | `ews_fig8_lambda2_vs_coverage.csv` | `ews_case.py` |
| "144 of 287" result | `ews_timing_cuts_144_pairs.csv` | from the EWS study |
| Which EWS results are used | `ews_usage_register.csv` | `ews_case.py` |
| Numerical audit | `audit_v2.json` | `audit_v2.py`, `audit_ensemble_fix.py` |

Other files: `framework_metric_matrix.csv` (the 12-measure assessment behind Table 3), `social_kite_centrality.csv` (the kite example), and `literature_search*.csv` (the literature search log).

## Rebuilding

The code expects the original project layout (`Melamchi_EWS_Research/16_interdisciplinary-graph-theory`), so run it from there. The copies here are for reference and archiving.

```
pip install -r requirements.txt
python code/generate_figures.py      # karate and supply figures and numbers
python code/ministry_network.py      # ministry figure and table
python code/ews_case.py              # warning-network figures (needs ../11_phase10_publication)
python code/validation.py            # independent checks
python code/make_docx.py conference_v3   # Word file (set BODYPT=10, FIGSCALE=1.3 for the submitted layout)
powershell -File code/docx_to_pdf.ps1 conference_v3.docx final_v3.pdf
```
