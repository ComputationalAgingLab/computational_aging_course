# Polycomb drift: blood, skin layers and reprogramming

Computational Biology of Aging, Skoltech, 2026

Project presented by Oxana Gritsenko, Nadezhda Kuzovkina, Maryna Matsiushenka

The pictures are not included due to file size limitations. The corresponding figures are available in the presentation.

With age, a group of CpGs gains methylation, and these CpGs are mostly targets of Polycomb repressive complex 2 (PRC2) in embryonic stem cells. The project asks what drives this gain. The report has three parts:

- **Blood.** Is the age signal at PRC2 targets a shift in the mean, a growth of variance between people, or both, and can a simple stochastic drift model reproduce it?
- **Skin.** Does methylation at PRC2 targets rise more with age in the fast-renewing epidermis than in the dermis, as the cell-division hypothesis predicts?
- **Reprogramming.** Do age-related PRC2 CpGs reverse when fibroblasts are reprogrammed to iPSC, beyond what the change of cell identity explains?

## 1. Data

| Part          | Dataset                           | Platform | Samples              | Design                                                                                                          |
| ------------- | --------------------------------- | -------- | -------------------- | --------------------------------------------------------------------------------------------------------------- |
| Blood         | GSE87571 (Johansson et al., 2013) | HM450    | 729                  | Whole blood, ages ~15–90, includes a young group                                                               |
| Blood         | GSE40279 (Hannum et al., 2013)    | HM450    | 651                  | Whole blood, mostly older donors (~55–75), no young anchor                                                     |
| Skin          | GSE51954 (Vandiver et al., 2015)  | HM450    | 60 arrays, 15 donors | Epidermis and dermis from sun-protected and sun-exposed skin of each donor; 7 young (20–29 y), 8 older (67+ y) |
| Reprogramming | GSE54848 (Ohnuki et al., 2014)    | HM450    | 30 arrays            | One fibroblast donor of unknown age: day 0, days 3–28, iPSC passages p1–p3; references H9 ESC and 201B7 iPSC  |

Skin β values were preprocessed by Evgeny.

## 2. Annotation

### 2.1 Functional annotation: which CpGs are PRC2 targets

PRC2 binding has not been measured in adult skin or in these fibroblasts, so targets are defined from chromatin states in embryonic stem cells. Probe coordinates on hg38 (Zhou et al., 2017) are intersected with the Roadmap ChromHMM 15-state map of H1 ESC (E003).

| ChromHMM states                  | Class                   | Meaning                                                                               |
| -------------------------------- | ----------------------- | ------------------------------------------------------------------------------------- |
| 10 TssBiv, 11 BivFlnk, 12 EnhBiv | Bivalent                | H3K4me3 and H3K27me3 together: developmental genes kept silent but ready to switch on |
| 13 ReprPC                        | Polycomb-repressed      | Broad H3K27me3                                                                        |
| 14 ReprPCWk                      | Weak Polycomb-repressed | Weaker, broader H3K27me3                                                              |
| all other states                 | Background              | Used for matching and as controls                                                     |

In the blood and skin parts, the PRC2 set is states 10–14, analysed as a whole and split into bivalent (10–12) and ReprPC (13–14). In the reprogramming part, the classes are bivalent (10–12) and ReprPC (13), and state 14 is left out of the main analysis because it is broad and weak.

The annotation behaves as expected in the reprogramming data. Bivalent promoters are unmethylated in both H9 and fibroblasts (median β 0.05–0.10), while ReprPC regions are more methylated in H9 than in D0 (0.75 vs 0.64).

In reprogramming, bivalent and ReprPC CpGs are further split by their β in day-0 fibroblasts: low (β < 0.2) or high (β > 0.6). The two groups move in opposite directions and would cancel out in a class average.

| Class    | Low in D0 | High in D0 |
| -------- | --------- | ---------- |
| Bivalent | 40,786    | 6,546      |
| ReprPC   | 2,053     | 5,525      |

### 2.2 Technical annotation: which probes are used

| Filter                          | Source                           | Why                                                                  |
| ------------------------------- | -------------------------------- | -------------------------------------------------------------------- |
| Non-CpG probes (`ch`, `rs`) | Probe ID                         | Not CpG methylation                                                  |
| Probes with a SNP               | HM450 manifest, both SNP columns | Genotype can mimic a methylation difference                          |
| Cross-reactive probes           | Chen et al., 2013                | Bind several genomic locations                                       |
| ≤ 5% missing values            | Data                             | Stable estimates; on chrX checked separately in women and men        |
| chrY                            | Annotation                       | Only 3 eligible targets in skin, so matching uses autosomes and chrX |

Two more probe features enter the comparison rather than the filtering: **probe type** (Infinium I or II, which differ in β distribution) and **CpG-island context** (island, shore, shelf, open sea).

Skin filtering, step by step:

| Step                                              | CpGs    |
| ------------------------------------------------- | ------- |
| Probes in the matrix                              | 485,577 |
| `cg` probes with ≤ 5% missing                  | 453,054 |
| ChromHMM states 10–14                            | 102,167 |
| Eligible after technical masks (autosomes + chrX) | 366,171 |
| Eligible PRC2 targets                             | 85,095  |
| PRC2 targets after matching                       | 85,053  |

Blood uses autosomal `cg` probes with a known chromatin state; samples must pass QC, have no sex mismatch and have known age and sex. In reprogramming, 361,409 CpGs remain after the team masks; 65 `rs` probes are used only to check that all time-course arrays come from one donor (correlations 0.94–1.00).

### 2.3 Matched background

PRC2 targets sit mostly in CpG islands and are lowly methylated, so they have more room to gain methylation than an average CpG. To compare like with like, CpGs are grouped into strata by chromosome group × probe type × island context × quintile of young-donor β in each layer. In a stratum with $n_P$ targets and $n_B$ background CpGs, each target gets weight 1 and each background CpG gets $n_P/n_B$.

In protected skin this keeps 85,053 targets and 280,564 background CpGs (effective size ≈ 148,800). The remaining imbalance in mean β is below 0.011 standardized units in every version of the matching.

*Figure.* Absolute standardized mean difference in β between targets and weighted background after each matching variant, for dermis and epidermis; the dashed line marks 0.10. All values are close to zero. (We didn't manage to put figures, but we've put the discription so that the fugure could be identified in the presentation and notebook)

Blood uses strata of baseline β decile × probe type × island context, where baseline is the mean β of the youngest 20% of donors. The reprogramming part uses the same idea with strata defined by D0 β decile × probe type × island context.

## 3. Blood: mean, variance and drift

### 3.1 Cohorts

*Figure.* Age histograms (a, c) and number of women and men (b, d) in GSE87571 and GSE40279.

Both cohorts are sex-balanced, but their age ranges differ. The youngest 20% of GSE87571 are about 20–25 years old; in GSE40279 they are already 55–60. Baseline methylation $q_0$ is the mean β of the youngest 20%, so in GSE40279 the baseline is shifted upwards and age effects are smaller.

### 3.2 Mean and variance change with age

**Mean.** Each CpG is fitted with limma on M-values, $M \sim \mathrm{Age} + \mathrm{Sex}$. The age coefficient is the change in M per year.

**Variance.** β is regressed on age and sex, and the squared residuals $E^2$ measure how far each person is from the expected value. Their correlation with age shows whether people diverge:

$$
r_{\mathrm{var}}=\operatorname{cor}\left(E^2-\overline{E^2},\;\mathrm{Age}-\overline{\mathrm{Age}}\right)
$$

$r_{\mathrm{var}} > 0$ means people become more different with age, $r_{\mathrm{var}} < 0$ means they converge.

*Figure.* Volcano plots of mean effects (a, c: $\log_2$FC on M against $-\log_{10}$ FDR) and variance effects (b, d: $r_{\mathrm{var}}$ against $-\log_{10}$ FDR) in GSE87571 (top) and GSE40279 (bottom); points are coloured by bivalent, ReprPC and background.

Thousands of CpGs shift their mean at FDR < 5%, in both directions, with small effects ($|\log_2\mathrm{FC}| \le 0.04$ per year on M). $r_{\mathrm{var}}$ ranges from about −0.8 to +0.8 in GSE87571 and ±0.35 in GSE40279. Bivalent CpGs reach further along the positive variance branch.

### 3.3 At bivalent CpGs, mean and variance change together

If methylation drifts stochastically, CpGs with a larger mean shift should also show more divergence between people. Within each chromatin group, we correlate the mean shift and $r_{\mathrm{var}}$ across CpGs (Spearman).

*Figure.* (a) $r_{\mathrm{var}}$ against the mean shift for every CpG, with a regression line per group, in both cohorts. (b) Spearman $\rho$ between the two per group.

| Group      | GSE87571        | GSE40279        |
| ---------- | --------------- | --------------- |
| Bivalent   | **+0.57** | **+0.11** |
| ReprPC     | −0.03          | −0.28          |
| Background | −0.20          | −0.24          |

The coupling is positive only at bivalent CpGs, which is the signature expected from stochastic drift.

### 3.4 PRC2 targets stay enriched after stratification

CpGs are stratified by baseline decile × probe type × island context. Enrichment is measured as a stratified odds ratio (logistic regression with stratum as a factor) and as observed/expected hits:

$$
\mathrm{O/E}=\frac{\sum_s k_t}{\sum_s n_t\,p_b},
$$

where in stratum $s$, $n_t$ is the number of targets, $k_t$ the number of significant targets and $p_b$ the share of significant background CpGs.

*Figure.* (a) Stratified odds ratios with 95% CI (log scale) for PRC2, bivalent and ReprPC, separately for mean and variance effects in each cohort. (b) Observed/expected ratio for the same groups. The dashed line marks no enrichment.

| Group         | OR, GSE87571 | OR, GSE40279 |
| ------------- | ------------ | ------------ |
| PRC2 (10–14) | 3.0–3.1     | 1.5–2.0     |
| Bivalent      | 3.1–3.4     | 1.6–2.1     |
| ReprPC        | ≈ 1.0–1.5  | ≈ 1.0–1.5  |

Bivalent CpGs drive the enrichment; ReprPC is weak. O/E for PRC2 in GSE87571 is 1.5–1.85, and 1.25–1.85 across all groups and cohorts. Variance enrichment is at least as strong as mean enrichment and in GSE40279 exceeds it (OR 1.7–2.1 for variance vs 1.6–1.9 for mean).

### 3.5 Stochastic drift simulator

Each CpG is modelled as a two-state Markov chain: an unmethylated copy becomes methylated at rate $p_m$, a methylated copy loses methylation at rate $p_d$. Starting from the young level $q_0$, the expected methylation is

$$
k=p_m+p_d,\qquad \xi=\frac{p_m}{k},\qquad x(t)=\xi+(q_0-\xi)\,e^{-kt},
$$

so each CpG relaxes from $q_0$ towards the equilibrium $\xi$ at speed $k$.

| Model | Adds                                                                                                          | Tests                         |
| ----- | ------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| M0    | Nothing ($p_m=p_d=0$)                                                                                       | No change with age            |
| M1    | Global $p_m=p_d$                                                                                            | Symmetric drift to 0.5        |
| M2    | Global $p_m\neq p_d$                                                                                        | Asymmetric drift              |
| M3    | Group-specific rates, probe heterogeneity $h$, technical noise $N$, baseline individual variation $s_0$ | Polycomb specificity          |
| M4    | M3 + individual pace of ageing $c_v$                                                                        | People age at different rates |
| M5    | M3 without technical noise                                                                                    | Is noise needed?              |

Rates are calibrated on GSE87571 from the initial slope $dx/dt|_{t=0}=p_m(1-q_0)-p_d\,q_0$. Each model is scored on eight summary statistics (share of hyper- and variance-increasing CpGs, mean and variance odds ratios, coupling $\rho$ and pace variation):

$$
\mathrm{score}_m=\frac{1}{|K|}\sum_{k\in K}\left|\log\frac{v_k^{\mathrm{sim}}(m)}{v_k^{\mathrm{real}}}\right|,\qquad\text{lower is better}.
$$

*Figure.* (a) Heatmap of $\log(\mathrm{sim}/\mathrm{real})$ for each summary statistic, model and group: blue means the model underestimates, red overestimates; grey cells are statistics that are exactly zero in a model, where the log-ratio is undefined. (b) Mean $|\log(\mathrm{sim}/\mathrm{real})|$ per model; lower is better.

M4 fits best (score 0.52), ahead of M3 (0.90), M1 and M2 (≈ 1.2), M0 and M5 (≈ 1.3). Drift, group-specific rates, probe heterogeneity, technical noise and individual pace are all needed. Gaps remain: pace variation is underestimated 4–8×, and M3–M5 overestimate the odds ratios and $\rho$ 2–4×.

### 3.6 Cross-cohort validation

*Figure.* (a) Mean age effects in GSE87571 against GSE40279 for 441,811 shared CpGs. (b) Heatmap of $\log(\mathrm{sim}/\mathrm{real})$ on GSE40279 with parameters from GSE87571. (c) Fit score per model on GSE40279.

Mean age effects agree between cohorts: Spearman $\rho = 0.338$ over 441,811 shared CpGs. With parameters trained on GSE87571, M4 still fits GSE40279 best. Without a young anchor, mean–variance coupling and enrichment are overestimated in the older cohort.

### 3.7 Summary for blood

| Question                                              | Result                                                                         |
| ----------------------------------------------------- | ------------------------------------------------------------------------------ |
| Is the PRC2 signal in the mean, the variance or both? | Both; variance enrichment is at least as strong as mean enrichment             |
| Do PRC2 targets stay enriched after stratification?   | Yes, driven by bivalent CpGs (OR 3.1–3.4 in GSE87571, 1.6–2.1 in GSE40279)   |
| Are mean and variance coupled?                        | Only at bivalent CpGs ($\rho$ = +0.57 and +0.11)                             |
| Does a stochastic drift model reproduce the data?     | Yes, M4 with individual pace of ageing fits best and transfers between cohorts |

## 4. Skin: epidermis vs dermis

### 4.1 Design

*Figure.* Each symbol is one donor (triangles women, squares men). Boxes show the middle 50% and median of the known ages (n = 14), whiskers the full known range; the shaded area marks the donor recorded as ">90". (slide 18)

Fifteen donors gave all four samples. Fourteen have an exact age; one older donor is recorded as ">90". There are no donors between 30 and 66 years.

### 4.2 Genome-wide age effects

Each CpG is fitted with limma on M-values, with one mean per age group × layer × site + sex, and donor as a block (within-donor correlation 0.041). p-values are BH-adjusted within each contrast.

*Figure.* Number of CpGs at FDR < 5% higher (pink) and lower (purple) in older donors, per layer and site.

| Contrast (older vs young) | FDR < 5% | Higher in older | Lower in older |
| ------------------------- | -------- | --------------- | -------------- |
| Dermis, protected         | 1,905    | 1,627           | 278            |
| Dermis, exposed           | 4,200    | 3,058           | 1,142          |
| Epidermis, protected      | 22,568   | 16,835          | 5,733          |
| Epidermis, exposed        | 54,240   | 22,643          | 31,597         |

The epidermis has many more age-associated CpGs, but a count alone does not say whether PRC2 targets change more than comparable CpGs.

### 4.3 Enrichment at PRC2 targets

*Figure.* Odds ratios with 95% CI (log scale) for age-related hypermethylation at PRC2 targets, before matching (open circles) and after matching (filled circles), per site and layer. (slide 19))

CpGs that gain methylation with age are enriched at PRC2 targets in both layers and both sites. Matching roughly halves the odds ratio, so part of the raw enrichment comes from probe design and baseline methylation. Hypomethylated CpGs are not enriched.

| Site, layer          | OR before matching | OR after matching (Mantel–Haenszel) |
| -------------------- | ------------------ | ------------------------------------ |
| Protected, dermis    | 6.47               | 3.42 (3.02–3.88)                    |
| Protected, epidermis | 3.75               | 2.44 (2.34–2.54)                    |
| Exposed, dermis      | 6.77               | 3.41 (3.11–3.74)                    |
| Exposed, epidermis   | 4.61               | 2.95 (2.84–3.06)                    |

### 4.4 Is the PRC2-specific age gain larger in epidermis?

For each sample, the PRC2-specific score is the mean of all matched targets minus the weighted mean of the background:

$$
S=\overline{M}_{\mathrm{targets}}-\frac{\sum_j w_j M_j}{\sum_j w_j}
$$

For each donor, $D=S_{\mathrm{epidermis}}-S_{\mathrm{dermis}}$, and the age effect is

$$
D=\alpha+T\,I(\mathrm{older})+\gamma\,I(\mathrm{male})+\varepsilon .
$$

$T > 0$ means the PRC2-specific age gain is larger in epidermis.

*Figure.* Left: individual $D$ on the M scale by age group (triangles women, squares men). Right: sex-adjusted older − young difference $T$ with 95% CI; the dashed line marks zero.

*Figure.* The same on the β scale, in percentage points. (slide 20)

| Protected skin    | T        | 95% CI            | p      | Permutation p |
| ----------------- | -------- | ----------------- | ------ | ------------- |
| M scale (primary) | 0.0125   | −0.022 to 0.047  | 0.445  | 0.447         |
| β scale          | 0.316 pp | 0.101 to 0.532 pp | 0.0077 | 0.010         |

The direction is the expected one on both scales, but only the β estimate excludes zero. Taken separately, targets in epidermis gain 1.22 pp with age (p = 0.011) while targets in dermis do not change (−0.03 pp), and the PRC2-specific score $S$ rises in both layers.

The β result holds in every robustness check: autosomes only (0.318 pp, p = 0.007), no sex term (0.326 pp, p = 0.007), matching on all donors (0.287 pp, p = 0.008) and bootstrap over donors (0.119–0.500 pp). Leaving out one donor at a time keeps the M estimate between 0.005 and 0.022.

### 4.5 Why M and β disagree

*Figure.* M as a function of β, with three one-percentage-point steps (0.01 → 0.02, 0.05 → 0.06, 0.50 → 0.51) and the resulting change in M. (slide 21)

A gain from β = 0.01 to 0.02 changes M by 1.01, whereas a gain from 0.50 to 0.51 changes it by 0.06, about 18 times less. CpGs near 0 therefore dominate the mean M-value.

*Figure.* $T$ for each mean-β range: M on the left axis (purple), β in percentage points on the right axis (pink); whiskers show 95% CIs, and the number of targets is given under each range. The two axes have different units, so bars should be compared within one colour. (slide 22)

Splitting targets by mean β (exploratory, ranges chosen after the main result) shows where the effect is:

| Mean β  | Targets | T, M    | T, β (pp) | BH p (β) |
| -------- | ------- | ------- | ---------- | --------- |
| 0–0.1   | 28,816  | −0.020 | −0.017    | 0.86      |
| 0.1–0.2 | 14,023  | 0.044   | 0.394      | 0.077     |
| 0.2–0.4 | 12,535  | 0.062   | 0.757      | 0.0007    |
| 0.4–0.6 | 8,760   | 0.041   | 0.587      | 0.023     |
| 0.6–0.8 | 11,275  | 0.013   | 0.171      | 0.18      |
| 0.8–0.9 | 7,829   | 0.007   | 0.081      | 0.41      |
| 0.9–1.0 | 1,715   | 0.010   | −0.019    | 0.83      |

The layer difference is strongest at intermediate methylation (0.2–0.6) and absent below 0.1, where a third of the targets lie. These low-methylated CpGs pull the overall M estimate towards zero. The direct contrast "middle minus low" is significant on both scales (M p = 0.007, β p = 0.001). Bivalent targets alone give 0.371 pp on β (p = 0.039); Polycomb-repressed targets alone give 0.193 pp (p = 0.075).

Looking at the two layers separately (protected skin) shows why the scales disagree:

| Mean β  | Age difference at targets, epidermis (pp) | Age difference at targets, dermis (pp) | T on β (pp) | T on M  |
| -------- | ----------------------------------------- | -------------------------------------- | ------------ | ------- |
| 0–0.1   | +0.51                                     | +0.65                                  | −0.017      | −0.020 |
| 0.2–0.4 | +2.68                                     | +0.65                                  | +0.757       | +0.062  |
| 0.4–0.6 | +1.79                                     | −1.00                                 | +0.587       | +0.041  |

At low methylation (34% of targets) both layers gain a little, and after subtracting the background the gains are nearly identical (+0.375 vs +0.392 pp). At intermediate methylation the epidermis gains clearly more than background, and this difference is significant on both scales (FDR < 0.05). Because a 1 pp step from β = 0.01 changes M about 18 times more than the same step from β = 0.50, the small changes at low β weaken the overall layer difference on M.

### 4.6 epiTOC mitotic clock

*Figure.* Small points are samples, lines join group means (not the same person over time). Labels give the modelled age difference in each layer in percentage points. The stars are BH-adjusted values from the original GSE51954 report (** FDR < 0.01, *** FDR < 0.001), not values computed here. (slide 24)

epiTOC (Yang et al., 2016) is the mean β of 385 PRC2-target CpGs that are unmethylated in fetal tissue; 380 are measured in all samples here. It rises with age by about 2 pp in both layers and both sites. The age gain is not larger in epidermis (layer difference p = 0.945 in protected and 0.911 in exposed skin, permutation test). 83% of epiTOC CpGs have β below 0.1, the range where the PRC2 layer contrast is also absent. This suggests that epiTOC may be less sensitive to differences in cell division rates between skin layers because it mainly captures low-methylated CpGs.

### 4.7 Sun-protected vs sun-exposed skin

*Figure.* $T$ on the β scale with 95% CI in sun-protected and sun-exposed skin, using one shared set of targets and weights; the box below gives the paired difference ΔT.

With one shared set of targets and weights, $T$ on the β scale is 0.321 pp in protected and 0.556 pp in exposed skin. The paired difference between sites, ΔT = +0.235 pp (95% CI −0.247 to 0.717, p = 0.309), is not significant; on M it is p = 0.420. Sun exposure goes together with biopsy site, so sunlight and anatomy cannot be separated.

### 4.8 Other checks

- **Age in years.** For the 14 donors with an exact age, the yearly slope rescaled to the 49.6-year gap between groups has the same sign as the group contrast in every case (β, protected: 0.37 pp vs 0.37 pp).
- **Sample labels.** On 5,000 variable non-PRC2 CpGs, every sample is closer to its own layer than to the opposite one.
- **Cell composition.** EpiDISH separates the layers as expected (epidermis 85% epithelial, dermis 52% fibroblasts and 31% immune). Adding the composition difference or the label-similarity score to the donor model changes $T$ on β by at most 0.04 pp in protected and 0.07 pp in exposed skin.

### 4.9 Summary for skin

| Question                                                              | Result                                                                                                                                      |
| --------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| Are age-hypermethylated CpGs enriched at PRC2 targets after matching? | Yes, in both layers (OR 3.42 in dermis, 2.44 in epidermis, protected skin)                                                                  |
| Is the PRC2-specific age gain larger in epidermis?                    | On β yes (0.316 pp, p = 0.008), on the primary M scale not significant (p = 0.445); the effect is concentrated at intermediate methylation |
| Does epiTOC rise faster in epidermis?                                 | No; it rises equally in both layers                                                                                                         |
| Does sun exposure change the layer contrast?                          | No clear difference (p = 0.31)                                                                                                              |

## 5. Reprogramming: reversal or identity change?

### 5.1 Design and QC

| Group         | Stages                                        | Arrays |
| ------------- | --------------------------------------------- | ------ |
| D0            | Day-0 fibroblasts                             | 3      |
| Reprogramming | Day 3 (EGFP+), days 7–28 (TRA-1-60+), p1–p3 | 24     |
| H9 ESC        | Endpoint reference                            | 2      |
| 201B7 iPSC    | Reference iPSC line                           | 1      |

All 27 time-course arrays come from one donor whose age is not reported. Exact days of p1–p3 are not in GEO; they are placed on an approximate 7-day scale. Arrays have 30–35k missing values, mostly the common quality mask; Day7_2 has the most (44.6k, about 3%).

*Figure.* Density of β for every array: D0 (solid), reprogramming (dotted), H9 (dashed) and 201B7 (dash-dot).

All arrays have a normal bimodal β distribution. Pluripotent cells have a sharper peak of methylated CpGs than fibroblasts.

### 5.2 PC1 is the fibroblast-to-pluripotency axis

*Figure.* PC1 against PC2 for all 30 arrays, labelled by sample; circles D0, squares reprogramming, triangles H9, diamond 201B7.

On the 20,000 most variable CpGs, PC1 explains 96% of the variance and orders samples from D0 to H9 and 201B7. PC2 (1%) separates days 11–20 from both ends, a transient intermediate state; it persists without Day15_1. Replicates of one day can sit far apart (Day15_1 vs Day15_2, Day28_3), so the day is a poor measure of progress.

### 5.3 Identity score

Each sample gets its own position on PC1, rescaled so that D0 = 0 and H9 = 1:

$$
\mathrm{id}=\frac{PC_1-PC_1^{D0}}{PC_1^{H9}-PC_1^{D0}}
$$

For the tests, PC1 is recomputed on non-PRC2 CpGs only, so that targets are not tested against an axis built from themselves. The two versions agree (r = 1.00, largest difference 0.014).

*Figure.* Identity score of each array against day or passage. The dotted line is the median per stage, the dashed line H9 = 1, and the vertical dotted line separates days from passages.

Identity stays below 0.05 until day 7 and then switches along a logistic curve:

$$
\mathrm{id}(t)=\frac{1}{1+e^{-k(t-t_{50})}},\qquad t_{50}=16.2\pm0.3,\; k=0.51,\; t_{10}=11.9,\; t_{90}=20.5\ \text{days}.
$$

At day 15 the replicates diverge (0.17 and 0.46); p1–p3 reach the H9 level.

### 5.4 PRC2 classes follow the identity-only expectation

If PRC2 targets change only because the cell type changes, each sample's β should lie on the straight line between D0 and H9:

$$
\beta_{\mathrm{exp}}=\beta_{D0}+\mathrm{id}\cdot(\beta_{H9}-\beta_{D0})
$$

*Figure.* Mean β of each class per array against day (top, a) and against identity score (bottom, b). The dashed line in b is the identity-only expectation. Circles D0, squares reprogramming, triangles H9, diamond 201B7.

| Class         | D0   | H9   |
| ------------- | ---- | ---- |
| Bivalent high | 0.82 | 0.45 |
| ReprPC high   | 0.84 | 0.75 |
| ReprPC low    | 0.09 | 0.38 |
| Bivalent low  | 0.06 | 0.11 |

All four classes stay on the expectation line when plotted against identity (b). The changes are large, but they are explained by the change of cell identity. Small deviations: ReprPC high falls slightly early, and bivalent low overshoots H9 at days 20–28.

### 5.5 Age-associated CpGs and convergence on PRC2

Age-hypermethylated CpGs are taken from the dermis limma analysis of GSE51954 (FDR < 5%, replicated in protected and exposed dermis): 547 CpGs, 62% of them PRC2 targets (OR 7.2 vs other CpGs, Fisher test). Their median β falls from 0.050 in D0 to 0.037 in H9.

Following Camacho et al. (2026), we ask which CpGs change in partial (days 3–11, |Δβ| ≥ 0.1) and full reprogramming (p1–p3, |Δβ| ≥ 0.2), and compare with a matched expectation (strata: D0 β decile × probe type × island context, optionally plus chromatin class; binomial test).

| Change        | PRC2 share, observed vs expected | Age-hyper CpGs, observed | Expected (array) | Expected (array + class) |
| ------------- | -------------------------------- | ------------------------ | ---------------- | ------------------------ |
| Full, loss    | 51% vs 22%                       | 21                       | 12.3 (p = 0.020) | 14.6 (p = 0.109)         |
| Full, gain    | 12% vs 16%                       | 36                       | 53.6 (p = 0.010) | 52.6 (p = 0.014)         |
| Partial, loss | 17% vs 14%                       | 8                        | 4.4 (p = 0.093)  | 4.7 (p = 0.155)          |

CpGs that lose methylation in full reprogramming converge on PRC2 targets, as in Camacho et al. The extra loss at age-hyper CpGs disappears once chromatin class is matched, so it is a property of PRC2 chromatin during the identity change, not of age-associated CpGs. The only age-specific effect is that age-hyper CpGs gain methylation in iPSC less often than expected. CpG-level tests treat neighbouring CpGs as independent, so the p-values are approximate.

### 5.6 Methylation entropy

Camacho et al. report that PRC2 targets gain methylation entropy with age and that partial reprogramming reduces it. They measure entropy from WGBS reads. An array gives one β per CpG, so we use the Shannon entropy of β:

$$
H(\beta)=-\beta\log_2\beta-(1-\beta)\log_2(1-\beta)
$$

It is 0 when all copies agree (β = 0 or 1) and 1 bit at β = 0.5, the most mixed population. For each array and class, we take the mean $H$ of the observed β minus the mean $H$ of the identity-only expectation, and report the median per window. Positive values mean more heterogeneous than the change of cell type predicts. The reference SD is the spread of the same value among the five D0 and H9 arrays.

| Class                | Days 3–11 | Days 15–20 | Day 28  | p1–p3  | Reference SD |
| -------------------- | ---------- | ----------- | ------- | ------- | ------------ |
| ReprPC high          | −0.003    | −0.024     | −0.045 | −0.039 | 0.013        |
| ReprPC low           | −0.003    | −0.016     | −0.011 | +0.001  | 0.008        |
| Bivalent high        | −0.016    | +0.006      | +0.022  | +0.013  | 0.003        |
| Bivalent low         | +0.002     | +0.011      | +0.011  | +0.013  | 0.009        |
| Age-hyper            | −0.016    | −0.010     | −0.016 | +0.014  | 0.013        |
| Other high (control) | +0.014     | +0.008      | −0.048 | −0.058 | 0.024        |
| Other low (control)  | −0.004    | −0.014     | 0.000   | +0.016  | 0.009        |

All medians are within ±0.06 bits. Highly methylated ReprPC CpGs become more uniform than expected after day 28, but non-PRC2 controls do the same. Age-hyper CpGs stay within the reference spread. There is no PRC2-specific change of entropy beyond the identity change. Array entropy is a function of β itself, so it is only a rough analogue of read-level entropy.

### 5.7 Epigenetic clocks

Five clocks were run with pyaging on β values:

| Clock                                                | Trained on                                                          | Why used                                                       |
| ---------------------------------------------------- | ------------------------------------------------------------------- | -------------------------------------------------------------- |
| Skin & Blood (Horvath 2018)                          | ~900 samples incl. cultured fibroblasts and keratinocytes; 391 CpGs | Main clock for fibroblasts                                     |
| Horvath 2013                                         | ~8,000 samples from 51 tissues and cell types; 353 CpGs             | Pan-tissue standard; Olova et al. 2019 scored the same samples |
| PC Skin & Blood, PC Horvath 2013 (Higgins-Chen 2022) | Same clocks rebuilt on principal components of thousands of CpGs    | Less sensitive to noise and missing probes                     |
| epiTOC1 (Yang 2016)                                  | Mean β of 385 PRC2-target CpGs unmethylated in fetal tissue        | Mitotic clock built on PRC2 targets                            |

None of the clocks was trained on reprogramming intermediates, so trends are more meaningful than exact ages.

*Figure.* Predicted age by each of the four age clocks against day or passage, with H9 and 201B7 at the right; markers as in the class figure.

On D0 the clocks disagree: Skin & Blood gives about 10 years, the PC clocks 33–34 and Horvath 2013 56. The clock best suited to fibroblasts places the donor as young. All clocks fall to about 0 after day 20, together with the identity switch.

With one donor of unknown and probably young age, there is little age-related methylation to reverse. Whether PRC2 targets change because of reprogramming or because of reversed age cannot be separated in these data.

### 5.8 epiTOC1 peaks at day 20

*Figure.* Median epiTOC1 per stage, bars starting at zero; day 20 is highlighted.

epiTOC1 nearly doubles at day 20 (0.099 vs 0.053 in D0; n = 2), stays raised in p1–p3 and returns to the D0 level in the established lines H9 (0.058) and 201B7 (0.054). A mixture of fibroblasts and pluripotent cells would give a value between 0.053 and 0.058, so the peak is not explained by mixing. It coincides with the fastest identity change and is a transient effect of reprogramming, not of age. Cell divisions and a wave of de novo methylation cannot be told apart here.

### 5.9 Summary for reprogramming

- Age-hyper CpGs lose methylation in iPSC, and CpGs demethylated in full reprogramming converge on PRC2 targets, as in Camacho et al.
- Beyond the identity change, nothing is reversed: PRC2 classes follow the identity-only line, the excess loss at age-hyper CpGs disappears after matching on chromatin class, and entropy shows no PRC2-specific change.
- The PRC2-based mitotic clock rises only transiently, at day 20.
- The donor is probably young, so reversal of age-related drift is not testable in this dataset.

## 6. Limitations and next steps

**Blood.** Both cohorts are cross-sectional, so variance growth within a person is not observed. GSE40279 has no young anchor, which shifts the baseline and weakens effects. Variance is not yet adjusted for blood cell composition, and the simulator still misses pace variation and overestimates enrichment.

**Skin.** Fifteen donors at one time point; no middle-aged donors; no direct measure of divisions or of PRC2 binding in adult skin; the two biopsy sites differ in anatomy as well as sun exposure. The intermediate-methylation result was found post hoc.

**Reprogramming.** One donor of unknown age; 1–3 arrays per stage; the middle of the transition is represented by one sample (Day15_1); clocks are out of distribution for intermediates; array entropy is only an approximation.

**Next steps.**

1. Repeat the identity-expectation test on reprogramming of older fibroblasts, e.g. Gill et al. 2022 (GSE165180).
2. Use several donors of known age to separate donor and reprogramming effects.
3. Explain the day-20 epiTOC1 peak with proliferation-matched controls or DNMT3A/B expression.
4. Use WGBS and single-cell methylation for read-level entropy and for the mixed populations at days 15–20.
5. Skin: compare bivalent and Polycomb-repressed targets directly against the same non-PRC2 background; recover donor IDs for the 14 unpaired arrays from probe correlations and confirm them with SNP probes; replicate in GSE244995 (shared 450K/EPIC sites in 20 donor pairs) and GSE90124 (paired skin layers) and pool comparable age effects by meta-analysis; adjust the layer comparison for estimated cell fractions.
6. Build a variance clock from age-related variance features in blood and test whether it adds to mean-based clocks; adjust variance for cell composition with EpiDISH; check variance growth longitudinally.

## References

- Polycomb drift presentation, Oxana Gritsenko,  Nadezhda Kuzovkina, Maryna Matsiushenka
- Camacho O, et al. Convergence of aging- and rejuvenation-related epigenetic alterations on PRC2 targets. bioRxiv 2026. doi:10.1101/2023.06.08.544045
- Chen YA, et al. Epigenetics 2013;8:203–209. doi:10.4161/epi.23470
- Du P, et al. BMC Bioinformatics 2010;11:587. doi:10.1186/1471-2105-11-587
- Gill D, et al. eLife 2022;11:e71624. doi:10.7554/eLife.71624
- Hannum G, et al. Mol Cell 2013;49:359–367. doi:10.1016/j.molcel.2012.10.016
- Higgins-Chen AT, et al. Nat Aging 2022;2:644–661. doi:10.1038/s43587-022-00248-2
- Horvath S. Genome Biol 2013;14:R115. doi:10.1186/gb-2013-14-10-r115
- Horvath S, et al. Aging 2018;10:1758–1775. doi:10.18632/aging.101508
- Johansson Å, et al. PLoS One 2013;8:e67378. doi:10.1371/journal.pone.0067378
- Ohnuki M, et al. PNAS 2014;111:12426–12431. doi:10.1073/pnas.1413299111
- Olova N, et al. Aging Cell 2019;18:e12877. doi:10.1111/acel.12877
- Rakyan VK, et al. Genome Res 2010;20:434–439. doi:10.1101/gr.103101.109
- Ritchie ME, et al. Nucleic Acids Res 2015;43:e47. doi:10.1093/nar/gkv007
- Roadmap Epigenomics Consortium. Nature 2015;518:317–330. doi:10.1038/nature14248
- Teschendorff AE, et al. Genome Res 2010;20:440–446. doi:10.1101/gr.103606.109
- Teschendorff AE, et al. BMC Bioinformatics 2017;18:105. doi:10.1186/s12859-017-1511-5
- Vandiver AR, et al. Genome Biol 2015;16:80. doi:10.1186/s13059-015-0644-y
- Yang Z, et al. Genome Biol 2016;17:205. doi:10.1186/s13059-016-1064-3
- Zhou W, Laird PW, Shen H. Nucleic Acids Res 2017;45:e22. doi:10.1093/nar/gkw967
