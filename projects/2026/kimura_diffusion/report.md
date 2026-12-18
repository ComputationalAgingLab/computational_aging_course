# Kimura Diffusion and Lifespan Limits

*Regenerating liver* · {download}`Presentation <presentation.pdf>` · {download}`Computational notebook <analysis.ipynb>`

## Introduction

In the Kimura model, $y$ is the frequency of allele $A$ and $1-y$ is the frequency of allele $a$. Mutation from $a$ to $A$ occurs at rate $u$, selection acts with coefficient $s$, and the effective population size $N_e$ sets the strength of random drift. Here $W_t$ is a Wiener process.

$$
dy=[u(1-y)+s y(1-y)]\,dt+\sqrt{\frac{y(1-y)}{N_e}}\,dW_t.
$$

In the initial liver model, $X$ counts living cells and $P$ measures their average remaining number of divisions. The division rate $\rho$ depends on both the remaining reserve and the space available for growth. The lethal mutation rate is $\mu$, the initial reserve is $H$, the liver capacity is $K$ and $r$ sets the division rate scale.

$$
\frac{dX}{dt}=(\rho-\mu)X,\qquad
\frac{dP}{dt}=-2\rho,\qquad
\rho=r\frac{P}{H}\left(1-\frac{X}{K}\right).
$$

We use $y$ for the fraction of living cells with impaired function. The relative proliferative advantage $\varepsilon$ acts through cell division. Mutant cells can expand into free space without displacing living cells.

$$
dy=[u(1-y)+\varepsilon\rho y(1-y)]\,dt+
\sqrt{\frac{(\rho+\mu)y(1-y)}{N_e}}\,dW_t.
$$

We represent mutant clones by one average phenotype. Both cell classes share the same lethal mutation rate and replicative reserve. The model omits fluctuations in the number of new mutations, which may matter when mutants are rare.

Each mutant cell retains a fraction $\alpha$ of normal function. The liver fails when its functional capacity $F$ first falls to 20% of its initial capacity.

$$
F=X[1-(1-\alpha)y],\qquad T=\inf\{t\geq 0:F(t)\leq 0.2K\}.
$$

### Parameter interpretation

The new parameters were not estimated in this project. The mutation rate, functional impairment and proliferative advantage must describe the same phenotype. For single-nucleotide variants and insertions or deletions, let $p_M$ denote the probability that a mutation leaves a cell viable with the specified impairment. Then

$$
u=\mu_0^{\mathrm{SNV}}p_M^{\mathrm{SNV}}+\mu_0^{\mathrm{indel}}p_M^{\mathrm{indel}}.
$$

SomaMutDB includes functional impact predictions {cite}`kimuraSomamut`. Counting every nonlethal mutation would give $u\approx53.94$ per year. Even without selection, 99% of cells would enter the mutant class in about 31 days.

Estimating $N_e$ from variation in offspring numbers would require tracking individual cell lineages over time in humans. An alternative is to model spatial clone distributions. In normal human liver, the model used by Passman et al. (2023) {cite}`kimuraPassman` had limited sensitivity to the number of progenitor cells. We found no statistically significant evidence for a proliferative advantage of mildly impaired, nonmalignant clones in healthy liver.

## Results

### When can mutant accumulation alone cause failure?

While $X\approx K$, the critical mutant fraction is approximately

$$
y_{\mathrm{crit}}\approx\frac{0.8}{1-\alpha}.
$$

At $\alpha=0.2$, reaching the threshold at $X=K$ requires every cell to be impaired. Above 0.2, even a fully mutant liver stays above the threshold at $X=K$. The late decline in cell number then determines when the liver can fail ({numref}`kimura-function`).

```{figure} figures/liver-function.png
:name: kimura-function
:alt: Liver function crosses the threshold earlier when mutants retain little function.

Deterministic liver function for five levels of retained function. The dashed curve shows the initial model. Dots mark threshold crossings.
```

### Why does variability first increase and then decrease?

At $N_e=1{,}000$, the standard deviation rises from 3,166.1 years at $\alpha=0$ to 4,387.9 years at $\alpha=0.1$ ({numref}`kimura-dispersion`). The higher threshold requires a larger mutant fraction. Mutants accumulate more slowly there, so a fluctuation in their fraction can shift the crossing time further.

```{figure} figures/liver-dispersion.png
:name: kimura-dispersion
:alt: The largest standard deviation among the five cases occurs at alpha 0.1.

Standard deviation of failure time at $N_e=1{,}000$.
```

At $\alpha=0.4$, rapid cell loss after depletion of the division reserve largely determines the crossing time. Fluctuations in the mutant fraction then have little effect. The standard deviation falls to 38.3 years.

### How does the mechanism change survival?

The survival probability $S(t)=\Pr(T>t)$ gives the probability that the liver still functions at time $t$. At $N_e=1{,}000$, increasing $\alpha$ from 0.1 to 0.2 shifts the median from 26,013 to 36,429 years ({numref}`kimura-survival`).

```{figure} figures/liver-survival.png
:name: kimura-survival
:alt: Survival declines gradually at low retained function and sharply at high retained function.

Liver survival at five values of $\alpha$. All curves reach zero by 37,588 years because $F\leq X$.
```

| Time in years         |  α = 0 | α = 0.1 | α = 0.2 | α = 0.4 | α = 0.8 |
| :-------------------- | -----: | ------: | ------: | ------: | ------: |
| Deterministic median  | 20,113 |  27,448 |  36,446 |  36,910 |  37,418 |
| 50% survival (median) | 19,343 |  26,013 |  36,429 |  36,904 |  37,417 |
| 1% survival           | 28,706 |  36,434 |  36,682 |  37,016 |  37,438 |
| 0.001% survival       | 36,536 |  36,738 |  36,888 |  37,124 |  37,460 |

The first row gives the deterministic limit of the modified model. The remaining rows use $N_e=1{,}000$.

### Can the upper tail move while the median barely changes?

At $\alpha=0$ and $N_e=5{,}000$, drift shortens the median by 0.85% but increases the time at which survival falls to one in 100,000 by 40.22% ({numref}`kimura-tail`).

```{figure} figures/drift-7.png
:name: kimura-tail
:alt: The median changes little while the upper tail extends well beyond the deterministic time.

Survival at $\alpha=0$. The logarithmic scale on the right shows the time at which $S(t)=10^{-5}$. The dashed line marks the deterministic limit of the modified model.
```

| Failure time (years) | Deterministic limit | Nₑ = 5,000 |  Change |
| :------------------- | ------------------: | ---------: | ------: |
| Mean                 |              20,113 |     20,027 |  −0.43% |
| Median               |              20,113 |     19,942 |  −0.85% |
| 0.001% survival      |              20,113 |     28,202 | +40.22% |

At $\alpha=0.8$, the survival curves cluster near the deterministic failure time. The horizontal scale in {numref}`kimura-retained` spans a much shorter interval.

```{figure} figures/drift-08.png
:name: kimura-retained
:alt: At alpha 0.8 the curves separate over a narrow interval near the deterministic limit.

Survival and upper tail at $\alpha=0.8$. Both horizontal axes show time in years.
```

In the separate comparison at $\alpha=0.9$ and $N_e=5{,}000$, the median decreases by 0.00027% and the upper quantile increases by 0.019%.

## Discussion

The dominant failure mechanism determines how much the upper tail responds to genetic drift. When mutant accumulation drives failure, the median alone can hide a substantial extension of the upper tail. When rapid cell loss drives failure, even the upper quantile changes little. These comparisons describe the chosen parameter values. The effective population size and properties of the impaired cells remain uncalibrated.

## Credits

Anastasia Poroshina

## References

```{bibliography}
:style: plain
:filter: docname in docnames
```
