# Complex systems and Gompertz’s law

## Introduction

Can the layout of an organism and the rates at which its parts fail and recover predict its survival curve, before we see any deaths in that species? Gompertz’s law says that the mortality rate among survivors rises exponentially with age. Across the tree of life, mortality can also level off or fall {cite}`csgaJones`. The question is which measurements distinguish those outcomes.

Three derivations suggest different measurements. In the Strehler–Mildvan model, a reserve that declines linearly is exposed to loads with an exponential upper tail. In the reliability model of Gavrilov and Gavrilova, an essential function fails when its last working copy is lost; initial defects can produce an approximately Gompertzian interval. In interdependency models, the loss of one part makes other parts more likely to fail {cite}`csgaStrehler,csgaGavrilov,csgaVural,csgaNielsen`. We derived predictions for specified architectures, then asked how well measurements on living organisms could supply their parameters.

## Results

### From a failed part to the death of an organism

Hold the environment fixed. Let $T$ be the first time the system reaches a lethal state, and $u_i(t)$ the probability that a member of the original cohort is alive in state $i$ at time $t$. In a finite-state continuous-time Markov model, $L$ gives transition rates among living states, including repair. The lethal rate $d_i$ is the sum of rates of transitions from $i$ into lethal states. Summing the probability balances cancels every transition between living states. What remains is

$$
u'=u[L-\operatorname{diag}(d)],\qquad
S(t)=\Pr(T>t)=\sum_i u_i(t),\qquad
h(t)=-\frac{S'(t)}{S(t)}=\sum_i\frac{u_i(t)}{S(t)}d_i(t).
$$

As a concrete example, suppose each of $B$ essential functions has $m$ interchangeable copies. Each copy survives independently to age $t$ with probability $p(t)$. With no repair, the probability of losing all copies of one function is $(1-p)^m$. All $B$ functions must work, so $S(t)=[1-(1-p(t))^m]^B$. If $m=1$ and $p(t)=e^{-\lambda t}$, the hazard is constant at $B\lambda$ for any number of functions. Adding more essential parts alone does not force age-related acceleration.

Repair allocation also matters. In a numerical network of three essential functions with three copies each, we followed all 27 living states. Survival at eight model time units was 24.3% with no repair, 56.5% with repair spread across damaged functions and 61.1% when the same repair capacity first served the functions closest to losing their last copy. [Generator, rates and independent numerical check](https://github.com/Dashhha20Voyt/complex-systems-gompertz/blob/0d4a4dd2114817d1f9d6cca7c84c442783c645ae/guide/reproduce.md).

### Which mortality patterns can the model produce?

Let $x$ be damage burden, $s$ the input of new damage and $g=\beta-\delta-\gamma$ the rate of damage propagation minus repair and dilution by healthy growth. Suppose $x'=s+gx$ and assume that the lethal rate is $h=\nu x^k$, with $\nu,k>0$. This last relation is a biological hypothesis. For $g>0$, $s=0$ and positive initial burden, $h$ grows exponentially. For $g=0$, $s>0$ and $x(0)=0$, $x=st$ and $S(t)=\exp[-\nu s^k t^{k+1}/(k+1)]$, a Weibull curve. For $g<0$, damage tends to $s/(-g)$. Mortality falls if the initial burden exceeds that equilibrium and rises if it starts below it. The two boundaries are shown in {numref}`csg-regimes`.

```{figure} figs/regimes.png
:name: csg-regimes
:alt: Phase diagram with damage propagation on the horizontal axis and combined repair and growth dilution on the vertical axis. Two rising lines separate amplification, rise to a plateau and decline to a plateau.

Illustrative parameters. The solid line marks balance between propagation and removal. The dashed line marks zero initial change in damage. An exact Weibull curve on the balance line also requires zero initial damage.
```

An individual hazard and a cohort hazard can even have different shapes. Imagine that every individual's hazard doubles each model time unit. Give each a fixed multiplier $z$ drawn at entry from an exponential distribution with mean one, and set $h(t\mid z)=z\ln(2)\,2^t$. Integrating over the initial distribution gives $S(t)=2^{-t}$ and a constant cohort hazard of $\ln(2)$. High-risk individuals die sooner. The mean initial vulnerability among survivors halves each unit of time, exactly offsetting the individual increase {cite}`csgaSelection`. {numref}`csg-selection` shows why a mortality plateau alone cannot diagnose the way individuals age.

```{figure} figs/selection.png
:name: csg-selection
:alt: In the left panel two individual hazards double while the cohort hazard stays flat. In the right panel the fraction alive falls from one to one half to one quarter.

The same model cohort viewed through mortality rate (left) and survival probability (right). Time is in model units.
```

### Can living measurements supply the coefficients?

Our strongest test withheld an entire species at once. We hypothesized that early size $\ell$ measures initial reserve and that the species’ typical early growth speed $v$ measures its rate of use. This gives a time to failure $T=\kappa_e\ell/v$. We estimated the environmental scale $\kappa_e$ using **other species’** survival and used separate individuals for target-species growth and outcome assessment. The benchmark was the mean donor-species survival at the same horizon and in the recorded environment. We scored both forecasts on the same observations and weighted species equally. [Protocol and analysis tables](https://github.com/Dashhha20Voyt/complex-systems-gompertz/tree/0d4a4dd2114817d1f9d6cca7c84c442783c645ae/outputs/whole-organism-clock).

```{figure} figs/held-out-species.png
:name: csg-holdout
:alt: Paired errors for eleven trees and seven primates. The donor benchmark has a smaller error for every tree and for five of the seven primates.

Absolute survival error in percentage points for each held-out species. A shorter distance from zero means a more accurate forecast. The two symbols on each row use the same target outcomes.
```

Across 11 Sabah tree species, mean error was **27.3 percentage points** for size/growth and **11.1** for the donor benchmark. Across seven Duke primate species the corresponding errors were **14.3** and **11.2** ({numref}`csg-holdout`). Sapling survival started at the second census; germination dates were unknown. Female primate survival started at the first birthday and accounted for right censoring. Plot and census matching in trees or a common facility in primates leaves some individual exposures unmeasured. [Sabah data](https://doi.org/10.5281/zenodo.17567533) · [Duke Lemur Center data](https://lemur.duke.edu/duke-lemur-center-database/).

The reserve-and-growth rule is a physiological proxy for remaining life. It uses no methylation assay. Positive early growth, paired measurements and overlap with donor environments were eligibility conditions. For trees, uncertain census status limits observed survival to a range at some horizons. The linked protocol includes sensitivity analyses for that uncertainty and for canopy conditions. These retrospective comparisons did not establish individual prediction intervals, calibration outside the observed ages or immunity to regression to the mean in early growth measurements.

Other tests show how the choice of endpoint and the source of the coefficients change the result.

| Test | Prediction and observation | Interpretation |
|---|---|---|
| Mouse diet, 12 held-out DRiDO cohorts {cite}`csgaDRiDO` | Over 0–900 days, one time multiplier per diet gave an integrated Brier score of 0.14192, close to fitting a whole curve per diet (0.14177). Keeping the control curve gave 0.15775. Lower scores are better. | Other cohorts’ deaths supplied the multiplier. Early frailty ranked 20% and 40% restriction in the opposite order to observed survival at day 900 (28.6% and 42.5%). [Scores](https://github.com/Dashhha20Voyt/complex-systems-gompertz/tree/0d4a4dd2114817d1f9d6cca7c84c442783c645ae/outputs/drido-deformations) · [Frailty analysis](https://github.com/Dashhha20Voyt/complex-systems-gompertz/tree/0d4a4dd2114817d1f9d6cca7c84c442783c645ae/outputs/drido-frailty-clock). |
| Young coral colonies, 28-day loss | Applying an *Acropora* polyp-loss rate to twice-weekly-fed *Galaxea* predicted a decline of 2.59–3.49 points between ages 50 and 117 days. Observed loss rose by 12.22 points. | The calculation assumed independent polyp lineages and a fixed loss rate. Ages fell in different calendar periods in one tank, so the discrepancy cannot identify a common shock or a pure age effect. [Data](https://doi.org/10.6084/m9.figshare.30172762) · [Transfer analysis](https://github.com/Dashhha20Voyt/complex-systems-gompertz/tree/0d4a4dd2114817d1f9d6cca7c84c442783c645ae/outputs/second-coral-transfer). |
| Yeast mother cells and adult flies | A rule learned in wild-type yeast predicted 15.6% of mutant `fob1Δ` trajectories would continue to division 20; 83.3% did. In *Drosophila melanogaster*, a donor rule predicted 15.3% mortality within 48 hours of a diet switch; 48.1% was observed. | The yeast endpoint measures continuation of a tracked replicative trajectory. The fly endpoint measures death in calendar time after a perturbation. Combining them would obscure what each test establishes. [Yeast](https://github.com/Dashhha20Voyt/complex-systems-gompertz/tree/0d4a4dd2114817d1f9d6cca7c84c442783c645ae/outputs/yeast-two-paths) · [Flies](https://github.com/Dashhha20Voyt/complex-systems-gompertz/tree/0d4a4dd2114817d1f9d6cca7c84c442783c645ae/outputs/diet-switch-clock). |

In two experimental series, *C. elegans* `eat-2` mutants lived longer after active movement stopped than wild type (4.02 versus 2.05 days and 4.47 versus 2.99 days). Thus a visible functional loss can leave a genotype-dependent interval before death. [Nematode analysis](https://github.com/Dashhha20Voyt/complex-systems-gompertz/tree/0d4a4dd2114817d1f9d6cca7c84c442783c645ae/outputs/eat2-components).

## Discussion

Reliability theory supplies a common calculation once the architecture, initial state distribution and transition rates are specified. The experiments exposed a missing measurement. For example, give each of two interchangeable parts a 20% probability of irreversible failure over the same interval. The whole organism fails with probability 4% if their failures are independent and 20% if both always fail together. Measuring each part perfectly still leaves a fivefold ambiguity in organismal risk.

A decisive biological test would follow the same individuals through loss, substitution and recovery of essential functions, record shared failures and measure the delay between irreversible loss and death. It would also bound deaths through other routes. Those measurements could fix the rates, initial conditions and uncertainty before inspecting deaths in a held-out species. Current archives give us subsets of this information. They support conditional mechanisms and some within-species forecasts; a biologically parameterized survival law for an arbitrary species remains open.

The {download}`figure notebook <figures.ipynb>` reproduces the model illustrations and the species comparison using the {download}`archived species scores <species-errors.csv>`. The [project archive](https://github.com/Dashhha20Voyt/complex-systems-gompertz) contains the original analyses, protocols, source links and interactive report.

## Credits

[Darya Kolyaskina](https://github.com/Dashhha20Voyt), Computational Biology of Aging course project. Course TA for this project: Dmitrii Kriukov. OpenAI Codex assisted with the analysis code, figures and preparation of the report.

## References

```{bibliography}
:style: plain
:filter: docname in docnames
```
