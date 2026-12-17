# Pharmacogene expression and survival across hematologic malignancies

## Introduction

Genes involved in drug transport, metabolism and action may help explain why survival varies among patients receiving similar treatments {cite}`pg26-neary`. We tested this idea in two blood cancers treated with anthracyclines, diffuse large B-cell lymphoma (DLBCL) and acute myeloid leukemia (AML).

We hypothesized that expression of a doxorubicin gene panel (DOX) would improve prediction of overall survival beyond age and other clinical factors in both diseases. We also asked how much of the gain from the whole transcriptome DOX could capture.

## Results

### Patients and treatment records

We linked raw STAR RNA-seq counts from the NCI Genomic Data Commons to clinical records, retaining one sample per patient.

| Cohort | Patients | Median age (years) | Deaths | Train | Test (deaths) |
|:---|---:|---:|---:|---:|---:|
| [NCI DLBCL](https://portal.gdc.cancer.gov/projects/NCICCR-DLBCL) | 234 | 61 | 98 | 187 | 47 (20) |
| [Beat AML](https://portal.gdc.cancer.gov/projects/BEATAML1.0-COHORT) | 255 | 56 | 118 | 204 | 51 (24) |

**DLBCL.** Of 489 patients, 461 had pretreatment RNA-seq and 234 also had usable survival data. [Table S9](https://gdc.cancer.gov/about-data/publications/DLBCL-2018) lists immunochemotherapy for all 234. A footnote defines this as rituximab plus CHOP or a similar regimen {cite}`pg26-schmitz`. [Standard R-CHOP](https://www.cancer.gov/about-cancer/treatment/drugs/r-chop) includes doxorubicin, cyclophosphamide, vincristine and prednisone. S9 gives follow-up in years but leaves the time origin and individual chemotherapy components unspecified.

**AML.** Of 653 patients with RNA-seq, 363 adults met diagnostic and sample criteria. We retained 255 with diagnostic samples and a regimen consistent with anthracycline induction in their [treatment histories](https://github.com/biodev/beataml2.0_data) {cite}`pg26-bottomly`. The {download}`regimen records <aml_regimens.csv>` named cytarabine for 248 patients, idarubicin for 207 and daunorubicin for 42. One patient had both anthracyclines listed. For seven patients, the specific anthracycline was unclear. Additional agents included sorafenib and midostaurin. Survival was measured in days from diagnosis.

### Model comparison

Both clinical Cox models used age and sex. DLBCL also used stage, performance status, lactate dehydrogenase and extranodal involvement. AML used European LeukemiaNet 2017 risk, marrow blast percentage and white blood cell count. The adjusted hazard ratio per decade of age in training was 1.44 in DLBCL and 1.46 in AML.

Our 28 DOX genes came from ClinPGx [pharmacokinetic](https://www.clinpgx.org/pathway/PA165292177) and [pharmacodynamic](https://www.clinpgx.org/pathway/PA165292163) pathways. Filtering retained 27 in DLBCL and 26 in AML, with 26 shared. Comparators included the whole filtered transcriptome, KEGG [glutathione metabolism](https://www.kegg.jp/pathway/hsa00480) and [oxidative phosphorylation](https://www.kegg.jp/pathway/hsa00190). In DLBCL we also explored a four-gene rituximab panel. One study used to select these genes included patients from this cohort.

Each cohort had one fixed 80/20 split stratified by event status. We retained genes with at least ten reads in at least 10% of the patients in each training subset. Within each of five cross-validation folds, we fit the gene filter, PyDESeq2 variance-stabilizing transformation, imputation and scaling on training patients only {cite}`pg26-muzellec`. PCA + Cox added principal components of expression. Coxnet penalized individual gene coefficients while retaining unpenalized clinical predictors {cite}`pg26-simon`. Optuna selected the number of principal components and tested 30 Coxnet penalty settings per gene set. We chose the settings with the highest mean validation concordance. We refit each model on the full training set before testing.

### Held-out survival prediction

Harrell’s C-index is the fraction of comparable patient pairs ranked correctly by risk. Clinical Cox scored **0.7054 in DLBCL** (467/662 pairs) and **0.7445 in AML** (510/685).

| Added expression | DLBCL PCA + Cox | DLBCL Coxnet | AML PCA + Cox | AML Coxnet |
|:---|---:|---:|---:|---:|
| Doxorubicin | 0.7341 | 0.7085 | 0.7299 | **0.7533** |
| Transcriptome | 0.7054 | **0.7477** | 0.7489 | 0.7270 |
| Glutathione metabolism | 0.6918 | 0.6903 | 0.7358 | 0.7474 |
| Oxidative phosphorylation | 0.7024 | 0.7039 | 0.7358 | 0.7504 |
| Rituximab | 0.6873 | 0.6903 | — | — |

**DOX with Coxnet gained two correctly ranked pairs in DLBCL and six in AML.** The respective C-index changes were +0.0030 and +0.0088. With PCA, DOX gained 19 pairs in DLBCL and lost 10 in AML. All 18 paired 95% intervals for differences from clinical Cox included zero ({numref}`pg26-gains`).

```{figure} figs/test_gains.png
:name: pg26-gains
:alt: Changes in test concordance for five DLBCL and four AML gene sets. All intervals touch or cross zero.

Change in held-out C-index after adding expression. Lines show 95% percentile intervals from 10,000 paired resamples of test patients with model parameters fixed. Positive values favor adding expression.
```

### How much of the transcriptome gain did DOX capture?

Only DLBCL Coxnet gained pairs with both gene sets. DOX gained two pairs compared with 28 for the transcriptome, a ratio of 7.1%. Transcriptome-wide PCA broke even in DLBCL and gained three pairs in AML, where DOX lost ten. Transcriptome-wide Coxnet lost twelve pairs in AML.

## Discussion

The added prognostic value of DOX remains uncertain. Its Coxnet gains had 95% intervals of −0.0103 to +0.0229 in DLBCL and −0.0195 to +0.0388 in AML. The final models selected different genes. *CBR3* appeared in two of five DLBCL training folds and *NDUFS7* in all five AML folds. The AML oxidative phosphorylation model also selected *NDUFS7*.

We used DOX as a proxy for the anthracycline class in AML. Individual doxorubicin exposure in DLBCL and treatment order in AML remain unresolved. These data support a prognostic comparison. Estimating drug benefit would require a comparison across treatments.

Each test set contained only 20–24 deaths. DLBCL selection favored patients with lower clinical risk. AML diagnostics suggested that associations with age, sex and adverse genetic risk may vary over time. An independent cohort with dated treatment records could test whether the findings recur under a specific regimen.

## Credits

**Anna Arinicheva** analyzed DLBCL and compiled the gene panels. **Arseniy Afanasyev** analyzed AML. Both used a common protocol for the 2026 Computational Biology of Aging course.

To reproduce the figure, save the {download}`comparison notebook <comparison.ipynb>` and {download}`aggregate results <metrics.csv>` together. The {download}`reproduction guide <README.md>` covers the {download}`DLBCL notebook <dlbcl/DLBCL.ipynb>`, {download}`AML notebook <aml/03_AML_modeling.ipynb>` and {download}`gene sources <panel_sources.csv>` in `projects/2026/pharmacogenes/`.

## References

```{bibliography}
:style: plain
:filter: docname in docnames
```
