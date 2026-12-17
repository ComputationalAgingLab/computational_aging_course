# Reproducing the DLBCL and AML analyses

Anna Arinicheva (DLBCL) and Arseniy Afanasyev (AML), 2026.

## Inspect the results

Open the [DLBCL notebook](dlbcl/DLBCL.ipynb) or the [AML notebook](aml/03_AML_modeling.ipynb) on GitHub to view the figures below the code that generated them. Both include VST diagnostics, clinical hazard ratios, Schoenfeld residuals and test performance. The DLBCL notebook also shows changes in concordance across validation folds.

The [comparison notebook](comparison.ipynb) shows all 20 model scores, changes in pairwise rankings and the figure in `report.md`. To regenerate `figs/test_gains.png` offline, place `metrics.csv` alongside the notebook and run it with pandas, NumPy and Matplotlib.

`aml_regimens.csv` counts unique patients per matching regimen label. A patient can appear in several rows, so the counts do not sum to the cohort size. A trial label containing alternatives does not resolve which optional agent the patient received. `panel_sources.csv` maps each gene list to GDC identifiers. `mapped` indicates a match, `no_HGNC_link` indicates a missing HGNC link, and `no_matrix_id` indicates a missing matrix identifier.

## Refit the models

Start in `projects/2026/pharmacogenes/` in the [course repository](https://github.com/ComputationalAgingLab/computational_aging_course). Run each cohort in its own Python environment. The two analyses used different versions of PyDESeq2, scikit-survival and Optuna. The dependency files are local to this project. The book renders the report without training the models.

Run all cells in order from the directory containing the notebook. The initial download needs internet access and several GB of disk space. Clinical records, raw counts, fitted models and individual predictions stay local.

### DLBCL

Use Python 3.12 or 3.13. In a new environment run the following commands.

```sh
cd dlbcl
python -m pip install -r requirements.txt
```

On Windows with Python 3.13 also run `python -m pip install --no-deps scikit-survival==0.26.0`. This configuration uses the Cox solvers and concordance metric without ECOS. Python 3.12 supports a standard installation.

Open `DLBCL.ipynb` in Jupyter. Its default mode downloads [NCICCR-DLBCL](https://portal.gdc.cancer.gov/projects/NCICCR-DLBCL) and [Schmitz et al., Table S9](https://gdc.cancer.gov/about-data/publications/DLBCL-2018). For subsequent offline runs set `DLBCL_SOURCE=local` before starting the kernel. Expected sample sizes are 187 training patients and 47 test patients.

### AML

Use a fresh Python 3.12 environment. The original run used Python 3.12.16. Starting from the project directory, run the following commands.

```sh
cd aml
python -m pip install -r requirements.txt
python data/01_inspect_gdc_clinical.py
python data/02_build_aml_tables.py
```

The scripts fetch the [GDC registry](https://portal.gdc.cancer.gov/projects/BEATAML1.0-COHORT) and [Beat AML clinical supplements](https://github.com/biodev/beataml2.0_data), apply the eligibility criteria and verify the selected STAR counts against GDC checksums. Open `03_AML_modeling.ipynb` in Jupyter using the same environment. Expected sample sizes are 204 training patients and 51 test patients.

## Check the outputs

Both notebooks regenerate the patient splits with seed 42, check the split hashes, then check model choices against `frozen_choices.json`. A mismatch can indicate changed source data or package versions. The test sets have already been evaluated. The reported bootstrap intervals are conditional on the fitted models.

From the project directory, run `python collect_results.py` in either analysis environment. This checks concordance directly from the saved patient scores, counts ranking reversals and compares the two regenerated aggregate tables in `recomputed/` with the submitted tables. For a ranking reversal, `corrected` counts pairs that move from incorrect to correct relative to clinical Cox, and `lost` counts the reverse. Only comparable pairs enter the calculation.

Before sharing a rerun, remove patient-level outputs and local file paths. Keep the figures and aggregate results.
