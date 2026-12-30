<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# an07 — Statistics

The reference for every statistical procedure of the analysis code, with its formula, its
code and where it is used. It covers the dataset study (the papers report 13 adults) and the
agreement statistics of the systems study (two participants). The unit of analysis is the
participant, and cohort values are medians or means with 95 % bootstrap intervals, tested
with signed-rank tests and Holm-adjusted within each family. The other analysis pages link
here for the formulas. The Index below maps each method to its section, and the last section
lists every rule that drops, masks or flags data.

Code: `biomech/stats/` (`core.py`, `families.py`, `waveforms.py`, `requirements.py`,
`cohort_*.py`), stages `stats_*`, `requirements`, `variability` and `camerafree_cohort`
(`biomech/stages.py`, `imu/stage_camerafree.py`), the decoding tests in the `ml` plugin
(`ml/biomech_stages.py`, `ml/protocols/`), the agreement statistics of the systems study in
`biomech/validation/` (an14) and the impedance associations in `biomech/qc/impedance.py`.

**Abbreviations.** BCa = bias-corrected and accelerated (bootstrap), CI = confidence interval,
SD = standard deviation, RMS(E) = root mean square (error), IQR = interquartile range, LoA =
limits of agreement, MOVER = method of variance estimates recovery, ICC = intraclass
correlation coefficient, SEM = standard error of measurement, MDC = minimal detectable change,
CCC = concordance correlation coefficient, SPM = statistical parametric mapping, RFT = random
field theory, CMC = coefficient of multiple correlation, LMM = linear mixed model, REML =
restricted maximum likelihood, HAC = heteroskedasticity and autocorrelation consistent, KDE =
kernel density estimate, IUT = intersection-union test, LOSO = leave one subject out, EMG =
electromyography, IMU = inertial measurement unit, MVC / RVC = maximal / reference voluntary
contraction, TKEO = Teager–Kaiser energy operator, TMJ = temporomandibular joint, SNR =
signal-to-noise ratio, QC = quality control, JTS-MM = the multimodal jaw tracking system of
this project.

**Software** (analysis environment `software/jtsmm/.venv`). SciPy 1.18.1, NumPy 2.5.1,
statsmodels 0.15.0, pingouin 0.7.0, spm1d 0.4.54. Where a result depends on a library
default, the default is named.

**Seeds.** Every random number comes from the study seed (`seed: 42` in `etc/biomech.yaml`
and both `experiments/*/study.yaml`). The cohort bootstraps and permutation tests receive it
as `ctx.config.seed` and build a fresh `numpy.random.default_rng(seed)` per call, so a table
does not depend on the order of the calls. The interval of a median needs no seed (§1.2).
Derived seeds:

| Procedure | Seed |
|---|---|
| participant stages (Monte Carlo nulls, observed-residual CI, an06) | `participant_seed(seed, pid)` = `crc32("<seed>:<pid>") & 0x7FFFFFFF` (`pipeline.py`), plus a fixed offset per null (`uncertainty/montecarlo.py`) |
| single-participant SPM permutation test | `crc32("masseter_L_vs_R\|<pid>")`, independent of the study seed |
| surrogates of the order of muscle and motion events, shift null (an05) | `surrogates.null_seed(seed, key)` = `default_rng([seed & 0x7FFFFFFF, crc32(key)])` |
| cycles needed (`stats.waveforms.cycles_needed`) | the study seed, passed by `cycles_needed_table`, the same stream for every participant and outcome |
| impedance association CIs (§16.1) | one `default_rng(seed)` shared by the six relations in `RELATIONS` order (`qc/impedance.py:associations`), so a skipped relation shifts the stream of the later ones |
| fixed-hinge requirement rows (`misalign_hinge_fit_mm`, `misalign_hinge_tmj_mm`) | study seed + 6 (`stats/requirements.py`), unused since the median interval is exact |
| declared seeds (IMU calibration starts, label-check windows, stereo thinning, every seed of the systems study) | `ctx.config.seed_of(key)` from the `seeds:` block of `biomech.yaml`, each key its own stream of the study seed (one visible seed, from run r20 / v18 on), listed in the [seed inventory](j33_b7_seed_inventory.md) |

## Notation

| Symbol | Meaning |
|---|---|
| $i = 1,\dots,n$ | participants entering a test (finite values only, $n$ counted after dropping NaN) |
| $x_i$, $d_i$ | per-participant value, per-participant paired difference ($a_i - b_i$) |
| $\bar x$, $s$ | mean, SD with divisor $n-1$ (`ddof = 1`) unless "1/$n$ moments" is stated |
| $\tilde x$, $Q_q(\cdot)$ | median, sample $q$-quantile by linear interpolation (`numpy.percentile` / `scipy.stats.quantile`, method `linear`, position $q(n-1)$ in the sorted 0-based sample) |
| $\hat\theta$, $\hat\theta^*_b$, $\hat\theta_{(-i)}$ | statistic on the data, on bootstrap resample $b = 1,\dots,B$, on the data without observation $i$ (jackknife) |
| $\Phi$, $z_q$ | standard normal CDF, $z_q = \Phi^{-1}(q)$ |
| $t_{q,\nu}$, $\chi^2_{q,\nu}$ | $q$-quantile of Student's $t$ / chi-square with $\nu$ degrees of freedom |
| $R_i$, $T^+$ | rank of $\lvert d_i\rvert$ among the non-zero $\lvert d\rvert$ (average ranks for ties), $T^+ = \sum_{d_i>0} R_i$ |
| $W_{(1)} \le \dots \le W_{(M)}$ | ordered Walsh averages $(d_i + d_j)/2$, $i \le j$, $M = n(n+1)/2$ |
| $N$, $k$ | Monte-Carlo draws (simulations, surrogates, permutations), draws at least as extreme as the observed |
| $p_{(1)} \le \dots \le p_{(m)}$ | ordered p values of a family of $m$ finite p values |
| $\alpha$ | 0.05 (two-sided intervals at 95 %) |
| $X_{(1)} \le \dots \le X_{(n)}$, $Q_p$ | order statistics, population $p$-quantile |
| $\mathbb{1}[\cdot]$, $\#\{\cdot\}$ | indicator, count |

## Index: method → section → where it is used

The claims of the dataset study, named as in the JNER paper, are misalignment of a fixed hinge against
its noise (C1), lead of muscle activity over motion (C2), agreement of the inertial with the
optical opening (C3a), decoding of movement intent in new users (C3b), requirements and
reference values (S1), variability and robustness of the data (S2). The order of muscle and
motion events is a post hoc family next to the lead, and the camera-free study tracks the jaw
without cameras (ICORR paper). The [glossary](README.md#glossary-of-codes) explains every
code.

| Method | Section | Used for |
|---|---|---|
| Descriptives, BCa CI of the mean or median | §1 | reference values, every cohort median |
| Percentile, cluster, block and moving-block bootstraps | §1.3 | Hedges *g*, Bland–Altman CIs, cycles needed, observed hinge residual, systems agreement, impedance ρ |
| Wilcoxon signed-rank | §2.1 | leads (also against the shift null), group envelopes (X2), release detector, cohort hinge test, order of events, camera-free contrasts, impedance change, decoding tests |
| Effect size $r = z/\sqrt{n}$ | §2.2 | lead, group-envelope and release rows |
| Hodges–Lehmann estimate, exact CI | §2.3 | camera-free contrasts |
| Monte-Carlo p, sign-flip permutation | §3 | hinge test per participant, shift null, surrogates of the order of events, decoding permutation |
| Holm, intersection-union test, serial gatekeeping | §4.1, §4.2 | every test family (table below) |
| Log-ratio and location tests | §4.3 | cohort hinge test, locking and location of the order of events |
| Hedges *g*, Spearman ρ, leave-one-out influence | §5 | reference values (exploratory), decoding accuracy against age |
| Linear mixed model, Friedman test | §6 | EMG activation, camera-free drift, decoding ablations |
| Timing families | §7 | lead |
| ICC(3,1), SEM, MDC95 | §8 | reliability, target of cycles needed |
| Bland–Altman, cluster bootstrap, MOVER | §9 | IMU opening, camera-free cycle amplitudes |
| SPM (RFT, permutation, ANOVA, Welch), CMC, variance ratio | §10 | EMG waveforms, frequency content (X1), systems waveforms |
| Specification curve, cycles needed | §11 | variability, onset robustness (an06) |
| Literature *z* | §12 | reference values against norms |
| Harrell–Davis P95, order-statistic bounds, coverage of the maximum | §13 | design values (E31), dynamic limits (X7), sample size of a future study (X8) |
| Null P99, Monte-Carlo p, signed-rank of log ratios | §14, an06 | fixed hinge |
| Verdict against a bound, drift slope | §15 | camera-free study |
| Rank association with fixed effects | §16.1 | impedance check |
| IQR locking, truncated-normal mixture, Theil–Sen slope | §16.2 | order of events (an05 §3.3) |
| Cohen's κ | §16.3 | label validity |
| Theil–Sen slope, LOSO median curve | §16.4 | coupling (X9) |
| Within-participant Bland–Altman, equivalence margin, CCC, ICC(A,1), HAC clock SEs, n = 2 rule | §17 | systems study (an14) |

No circular statistics are used ("circular shift" in an05 is a surrogate), and the only
binomial computations are the order-statistic bounds (§13).

## Reporting population

- **Analysis of record.** The primary store keeps all 14 analysed participants, including the
  participant recorded outside the protocol (flag, don't exclude). No paper item reads it.
- **Dataset papers.** Every artefact reports the 13 adults (reporting population, D35), read
  from the store of the sensitivity variant `reporting_population` (`variant:` in
  `paper_dataset.yaml`, an13). It recomputes every stage and cohort statistic without that
  participant (medians, CIs, tests, Holm, hinge counts, requirements, decoding LOSO folds), is
  frozen as its own snapshot (`biomech snapshot --variant reporting_population <name>`) and
  is pinned as `snapshot:` next to the analysis of record (`record_snapshot:`).
- **Sensitivity variants.** Every variant a paper quotes has `base: reporting_population`
  (`experiments/dataset_study/study.yaml`), inherits its cohort filter and overrides, seeds
  its cache from that store and is compared with it (`sensitivity.py:variant_config`,
  `_changes`, `base_config`).
- **IMU-based outcomes** are the same in both stores, since that participant has no jaw IMU.
  Only a generic LOSO model trained on optical data (the generic opening model and the
  camera-free generic model) included that participant in the analysis of record.
- **Systems paper.** Two adults T1 and T2, per participant plus the mean (§17.5).
- **Checks.** `check-outputs` bounds every participant count of a paper set by the cohort of
  the store it reads (an12).

## Evaluation stance

- **A near-miss is judged by its sampling error, not by the digit.** A criterion estimated
  from $N$ simulations or resamples (a coverage, a type I error rate, a Monte-Carlo p) is a
  binomial proportion $\hat p$ with standard error $\mathrm{SE}(\hat p) = \sqrt{\hat p(1-\hat p)/N}$.
  A miss within about one SE is resolved with more replicates of the same method, never a
  changed method. In the synthetic gates of the order of muscle and motion events, a type I
  error of the cycle-shuffle test of 0.10 over 30 simulated cohorts and a coverage of 0.85
  over 40 were re-run with at least 200 cohorts (0.095, and 0.888 to 0.933 at SE ≈ 0.02).
- **The decision follows the precise estimate and is recorded before the real-data run.**
  Either the criterion passes, or the deviation is documented with its direction and what it
  changes in the reading (for example the cohort p of the cycle-shuffle test withheld, or the
  mixture kept with δ = 17 ms).
- **Monte-Carlo p values carry their resolution.** $(k+1)/(N+1)$ is never 0, and its smallest
  value is 1/1001 for the hinge test and 1/201 for the surrogates of the order of events (§3).
- **Observed values are read with their interval.** A cohort median whose BCa CI includes the
  bound is reported as "compatible" or "inconclusive", not as passed or failed (§4.2, §15).

## Families and multiplicity

| Family | Tests | Multiplicity | Doc |
|---|---|---|---|
| fixed hinge (pre-specified) | per participant observed > P99 of the in-vivo null, cohort "k of n" | none (one decision rule). The hinge null variants (D24), the teeth-only hinge and plausible subset (D25), the hinge at the joint (D33) and the signed-rank test of log(observed / P99) are reported unadjusted next to it | §14, an06 |
| lead, confirmatory (pooled opener channel-cycles, D15) | one-sided Wilcoxon of the opening lead, TKEO, rules `first` and `drive`, tasks open_close and chewing | Holm over the four | §7, an05 §3 |
| lead against the shift null (D23) | observed − null per participant, one-sided Wilcoxon and sign-flip permutation | Holm within the families of the frozen tests | §3.2, an05 §3.0 |
| lead, exploratory | every other tested timing row | Holm within its metric | §7 |
| order of muscle and motion events (post hoc) | primary hypothesis (IUT of locking and location), then two secondary hypotheses | serial gatekeeping, supporting block Holm within itself, structure rows descriptive, sensitivity `p_holm_family` | §4.2, an05 §3.3 |
| release detector against chance | detected share (descriptive), two-sided signed-rank of anticipation against chance | none | an05 §3.2 |
| confirmatory SPM | masseter L vs R (chewing), openers vs closers (open_close) | Holm over the two minimum cluster p | §10 |
| decoding | Friedman, then two-sided Wilcoxon of EMG + IMU against each other set, few-shot per calibration amount | Holm over the pairwise tests, Holm over the amounts | §6, an05 §5 |
| camera-free | contrasts of the rotation steps, of the translation steps, of the drift, error decomposition, task model | Holm within each family | §15 |
| impedance (electrode impedance and jaw geometry, D21) | second − first take, associations | Holm within `check_vs_recorded` and `check_vs_check` | §16.1, an01 §3.4 |

The shared test path of the hinge test, the order of events, the camera-free contrasts and the
impedance test is `stats/families.py` (`wilcoxon_signed`, `wilcoxon_greater`,
`log_ratio_test`, `location_test`, `iut`, `gatekeeping`, `block_holm`, `paired_contrast`,
`hodges_lehmann`, `signed_rank_null`). The lead tests (`stats/cohort_misc.py`) use
`stats.core.wilcoxon_one_sample`, which leaves the choice of exact or approximate p to SciPy
(§2.1).

## 1. Descriptives and bootstrap intervals

### 1.1 `describe` (`stats/core.py:describe`)

One summary per participant set, with location, spread and a 95 % interval of the cohort mean
or median, without a normality assumption. On the finite values $x_1,\dots,x_n$:

- $n$, mean $\bar x$, SD $s = \sqrt{\sum_i (x_i - \bar x)^2/(n-1)}$ (NaN for $n = 1$), median
  $\tilde x$, quartiles $q_1 = Q_{0.25}$, $q_3 = Q_{0.75}$ (linear interpolation), min, max.
- A 95 % BCa bootstrap CI of the statistic `stat` (§1.2). For the mean $B = 4000$ resamples
  (`n_boot`), `scipy.stats.bootstrap(method="BCa")` with `default_rng(seed)`. For the median
  the exact bootstrap distribution, without resampling (`median_bca_exact`, §1.2), where
  `n_boot` and `seed` are unused.
- The CI only for $n \ge 4$ and non-constant values ($\max - \min > 0$), otherwise NaN.
- Where the BCa interval is undefined, the percentile interval is reported and `ci_percentile`
  marks the row (interval and model fallbacks, change log). For the mean SciPy returns NaN
  bounds when $\hat z_0$ or $\hat a$ cannot be computed, and the percentile interval of the
  same resamples is used. For the median the exact percentile interval is used when all
  jackknife medians are equal ($\hat a = 0/0$).

| `stat` | Tables |
|---|---|
| mean | `stats_kinematics.reference_values`, `stats_emg.indices`, `stats_emg.cci` |
| median | `stats_emg.activation_cohort`, `rest_activity`, `stats_kinematics.hinge_summary`, `hinge_noise_summary`, `hinge_noise_tests`, `fha_summary`, `condyle_sensitivity`, `stats_timing.timing_cohort`, `ensemble_cohort`, `release_cohort`, `c2e_cohort`, `stats_imu.imu_agreement_cohort`, `camerafree_cohort`, `requirements` (performance rows), `ml_eval.summary` |

The decoding variants (`ml/protocols/variants.py:summarize_variants`) report median [IQR]
only.

### 1.2 BCa interval (SciPy's implementation, Efron & Tibshirani 1993, §14.3 and Eq. 15.36)

With $B$ resamples drawn with replacement from $x_1,\dots,x_n$ and $\hat\theta^*_b$ the
statistic on resample $b$, the bias correction is the mid-rank of $\hat\theta$ among the
replicates,

$$
\hat z_0 = \Phi^{-1}\!\left(\frac{\#\{b:\hat\theta^*_b < \hat\theta\} + \#\{b:\hat\theta^*_b \le \hat\theta\}}{2B}\right),
$$

the acceleration comes from the leave-one-out jackknife with
$\bar\theta_{(\cdot)} = \frac1n\sum_i \hat\theta_{(-i)}$,

$$
\hat a = \frac{\sum_{i=1}^n \left(\bar\theta_{(\cdot)} - \hat\theta_{(-i)}\right)^3}
              {6\left[\sum_{i=1}^n \left(\bar\theta_{(\cdot)} - \hat\theta_{(-i)}\right)^2\right]^{3/2}}
$$

(SciPy computes it from $U_i = (n-1)(\bar\theta_{(\cdot)} - \hat\theta_{(-i)})$, and the
factors $(n-1)^3/n^3$ cancel), and the adjusted levels are

$$
\alpha_1 = \Phi\!\left(\hat z_0 + \frac{\hat z_0 + z_{\alpha/2}}{1 - \hat a(\hat z_0 + z_{\alpha/2})}\right),\qquad
\alpha_2 = \Phi\!\left(\hat z_0 + \frac{\hat z_0 + z_{1-\alpha/2}}{1 - \hat a(\hat z_0 + z_{1-\alpha/2})}\right).
$$

The interval is $[Q_{\alpha_1}(\hat\theta^*), Q_{\alpha_2}(\hat\theta^*)]$ (linear
interpolation). The **percentile** interval is the special case $\hat z_0 = \hat a = 0$,
$[Q_{0.025}(\hat\theta^*), Q_{0.975}(\hat\theta^*)]$.

**Exact interval of a median** (`stats/core.py:median_bca_exact`, exact bootstrap interval,
change log D40, from run r19 on). A resample of $n$ values drawn with replacement has its
median on an order statistic of the sample ($n$ odd) or on the mean of two of them ($n$ even),
so the bootstrap distribution of the median follows from binomial counts
(`median_boot_distribution`). For $n$ odd and $k = (n+1)/2$,
$P(\tilde x^* \le u) = P(\mathrm{Bin}(n, F(u)) \ge k)$ with $F$ the empirical distribution
function, and for $n$ even the joint distribution of the two middle order statistics is
enumerated. The BCa steps above stay the same. $\hat z_0$ comes from
$P^*(\tilde x^* < \tilde x) + \tfrac12 P^*(\tilde x^* = \tilde x)$ (the mid-rank rule),
$\hat a$ from the jackknife, and each end is the smallest support value whose cumulative
probability reaches $\alpha_1$ or $\alpha_2$. This is the limit of the Monte Carlo interval
for infinitely many resamples, so the printed interval no longer depends on the resampling
seed, whereas with 4000 resamples an end at $n \le 13$ could move to a neighbouring order
statistic. Before the switch the exact interval was compared with the stored intervals of run
r18a. All 14 intervals that the papers print were identical, no verdict against a bound and
no decision changed, and 5 of the 102 checked stored intervals, none of them printed, moved at
one end (the drift slope of the resets estimator against the reference clock and three rows of
the order of muscle and motion events). The requirements row `lead_first_ms`, not printed,
moved at its lower end in run r19a. The distribution-free order-statistic interval
$[X_{(3)}, X_{(11)}]$ was considered and not adopted, because it is wider and would have
changed two camera-free verdicts ([seed inventory](j33_b7_seed_inventory.md) §5).
`tests/test_j33_b10_exact_bca.py` compares the distribution with the enumeration of all
$n^n$ resamples for $n = 3$ to 7 and with SciPy's Monte Carlo BCa at $10^6$ resamples for
$n = 12$ and 13, and `scripts/audit_recompute/j33_b10_exact_bca.py` repeats the comparison
on a store.

*Assumptions.* The participants are exchangeable draws from the population. With $n$ = 13 the
interval of a median is coarse (it moves in steps between order statistics), which is why
results near a bound are read as "compatible" rather than decided (Evaluation stance).

### 1.3 Other bootstraps in the code

All are percentile intervals $[Q_{0.025}, Q_{0.975}]$ of the replicates unless stated.

| Bootstrap | What is resampled | $B$ | Code | Used for |
|---|---|---|---|---|
| independent groups | each group with replacement, separately | 4000 | `stats/core.py:hedges_g` | CI of Hedges *g* (§5) |
| participant cluster | participants with replacement, **all their cycles kept**, a participant drawn twice enters as two | 2000 | `stats/core.py:bland_altman_rm_ci`, `stats/cohort_misc.py:max_abs_loa_ci` | CIs of bias, LoA, proportional bias (§9), max \|LoA\| sensitivity |
| participant cluster (rank correlation) | participants with replacement, all their channels | 2000 | `qc/impedance.py:associations` | CI of the pooled Spearman ρ (§16.1) |
| cycles within a participant | cycles with replacement, $n$ of the available | 2000 per $n$ | `stats/waveforms.py:cycles_needed` | cycles needed (§11) |
| openings × landmark perturbation | openings with replacement, landmarks perturbed | 100 | `uncertainty/montecarlo.py:observed_ci` | CI of the observed hinge residual (an06 §3) |
| cycles (systems) | cycles with replacement | 2000 | `validation/agreement.py:ba_boot`, `run_ref_agreement` | LoA CIs, bias sensitivity, waveform band sensitivity `equiv_margin_boot` (§17) |
| moving block (systems) | overlapping blocks of 2 successive cycles (Künsch 1989) | 2000 | `validation/agreement.py:moving_block_means` | bias sensitivity (§17.1) |
| time blocks (systems) | 1-s blocks of frames | 1000 | `validation/evaluate.py:_block_ci`, `validation/stages_camerafree.py:_block_ci` | CIs of frame-level mean differences (fusion, camera-free check, an14) |
| time blocks (lever arm) | blocks of `block_s` of frames, OLS refitted | `n_boot` | `imu/lever.py` | lever-arm CI (an04, an14) |
| cycles (ensemble events) | cycles with replacement, median curve re-evaluated | `n_boot` | `timing/ensemble.py:ensemble_events` | CI of an event time of the group envelopes (an05), NaN unless more than half of the resamples find the event |

The moving-block bootstrap draws $\lceil n/\ell\rceil$ block starts uniformly from
$\{0,\dots,n-\ell\}$, concatenates the blocks $(d_s,\dots,d_{s+\ell-1})$, cuts to $n$ and
takes the mean ($\ell = 2$).

## 2. Signed-rank tests and the Hodges–Lehmann estimate

### 2.1 Wilcoxon signed-rank test

Tests whether the per-participant values (or paired differences) are centred at 0, or at a
margin $\delta$ by testing $x_i - \delta$, without a normality assumption. It is the standard
test for a median across 5 to 14 participants (Wilcoxon 1945).

Zeros are dropped (`zero_method="wilcox"`), and $n'$ is the number of non-zero values. The
statistic is $T^+ = \sum_{d_i > 0} R_i$. Under $H_0$ (symmetric about 0) without ties, $T^+$
has the exact distribution of $\sum_{r=1}^{n'} r\,B_r$ with $B_r$ independent
Bernoulli(1/2). The counts follow from the generating function $\prod_{r=1}^{n'}(1 + x^r)$,
computed by the recursion $c_r(t) = c_{r-1}(t) + c_{r-1}(t - r)$ (`families.signed_rank_null`),
and $P_0(T^+ = t) = c_{n'}(t)/2^{n'}$. The p values are

$$
p_{\text{greater}} = P_0(T^+ \ge t^+),\quad p_{\text{less}} = P_0(T^+ \le t^+),\quad
p_{\text{two-sided}} = \min\{1,\ 2\min(p_{\text{greater}}, p_{\text{less}})\}.
$$

**Normal approximation** (no continuity correction, SciPy's default `correction=False`):

$$
z = \frac{T^+ - n'(n'+1)/4}{\sqrt{\dfrac{n'(n'+1)(2n'+1)}{24} - \dfrac{\sum_g (t_g^3 - t_g)}{48}}},
$$

with $t_g$ the size of tie group $g$ among the $\lvert d\rvert$, and $p = 1 - \Phi(z)$
("greater"), $\Phi(z)$ ("less") or $2(1 - \Phi(\lvert z\rvert))$ (two-sided).

Three call paths decide between exact and approximate p differently:

| Function | Exact p when | Otherwise | Minimum n | Used by |
|---|---|---|---|---|
| `stats/core.py:wilcoxon_one_sample` (SciPy `method="auto"`) | $n \le 50$, no zeros, no ties | ties or zeros and $n \le 13$, exact **permutation** p over all $2^n$ sign vectors (`PermutationMethod`, deterministic), $n > 13$ normal approximation | 5 finite values (zeros counted) | leads and anticipation (`p`), shift null (`p_null`), group envelopes, release detector, release against chance |
| `stats/families.py:wilcoxon_signed` | no zeros and no ties (checked by the code, `method="exact"`) | normal approximation (`method="asymptotic"`, tie-corrected variance) | `min_n` (2 for the hinge test, 5 for the order of events, 2 for the camera-free contrasts, 6 for impedance) | cohort hinge test, order of events, camera-free, impedance |
| `ml/protocols/variants.py:_wilcoxon_p`, `ml/biomech_stages.py` (SciPy default) | as `wilcoxon_one_sample` | as `wilcoxon_one_sample` | 5 pairs and not all zero (few-shot), the Friedman gate $n \ge 5$ (ablations) | decoding tests |

The stored statistic `W` is $T^+$ for one-sided tests and $\min(T^+, T^-)$ for two-sided
tests (SciPy). The `exact` / `method` columns (hinge test, camera-free) record which p was
used.

*Assumption.* The differences are symmetric under $H_0$ (the test is then a test of the
median), and participants are independent.

### 2.2 Effect size $r$ (`stats/core.py:signed_rank_z`)

$r = z/\sqrt{n'}$ with $z$ the normal-approximation statistic of §2.1 (zeros dropped, average
ranks, tie-corrected variance) computed **from $T^+$ itself**, so it is valid for one-sided
tests (a one-sided p cannot be turned back into $z$ with $\Phi^{-1}(1 - p/2)$). It is signed
(positive when the values lie above 0), and $\lvert r\rvert \le \sqrt{3(n'+1)/(2(2n'+1))} < 1$.

### 2.3 Hodges–Lehmann estimate and its exact interval (`stats/families.py:hodges_lehmann`, `paired_contrast`)

The location estimate that goes with the signed-rank test is the median of the Walsh averages,
with a distribution-free interval obtained by inverting the test (Hodges & Lehmann 1963,
Hollander, Wolfe & Chicken 2014). The camera-free paired contrasts report a difference in
RMSE between two estimators with it.

$$
\hat\Delta_{\mathrm{HL}} = \operatorname{median}\left\{\frac{d_i + d_j}{2} : 1 \le i \le j \le n\right\}
$$

over the finite differences (zeros included). With
$c = \max\{t : P_0(T^+ \le t) \le \alpha/2\}$ from the exact null of §2.1 (no ties assumed),

$$
\mathrm{CI} = \left[W_{(c+1)},\ W_{(M-c)}\right] \quad (1\text{-based order statistics}),
$$

with coverage $1 - 2P_0(T^+ \le c) \ge 1 - \alpha$ (0.952 at $n = 13$, 0.951 at $n = 14$),
NaN when no $t$ qualifies ($2^{-n} > \alpha/2$, so $n \le 5$). An erratum (Hodges–Lehmann
interval) corrected the order statistics. The code had cut one more Walsh average at each end,
$[W_{(c+2)}, W_{(M-c-1)}]$, with coverage 0.943 at $n = 13$. The intervals became slightly
wider, and the estimates, p values and Holm decisions did not change.

`paired_contrast(d)` gives `p` = two-sided `wilcoxon_signed` of the finite **non-zero**
differences (`method` "exact" / "approx", or "" below 2 values) and `hl`, `hl_ci_lo`,
`hl_ci_hi` from all finite differences.

## 3. Monte-Carlo and permutation p values

### 3.1 Monte-Carlo p (`uncertainty/montecarlo.py:mc_pvalue`, `timing/surrogates.py:mc_p`)

When the null distribution is only available by simulation (a perfect hinge plus noise, EMG
surrogates, label permutations), the p value counts the simulated statistics at least as
extreme as the observed one. The observed value counts as one of the null draws, so the test
is exact for exchangeable draws and never returns 0 (Davison & Hinkley 1997, Phipson & Smyth
2010):

$$
p = \frac{1 + \#\{b : T^*_b \ge T_{\text{obs}}\}}{N + 1}
\qquad\left(\text{"less": } T^*_b \le T_{\text{obs}}\right),
$$

over the $N$ finite null draws (NaN without a finite draw or observation). The smallest
attainable value is $1/(N+1)$, and its Monte-Carlo standard error is about
$\sqrt{p(1-p)/N}$.

| Use | Statistic | $N$ | Direction |
|---|---|---|---|
| hinge test per participant `p_mc_<tag>` (an06 §3) | incisor RMS of the refitted hinge | `stages.uncertainty.n_sims` = 1000 (min p 1/1001) | greater |
| locking `p_lock`, cycle-shuffle `p_s2` (order of events, an05 §3.3) | IQR of the leads | `n_surrogates` = 200, `n_s2` = 200 (min 1/201) | less |
| release slope `p_s2` (order of events) | Theil–Sen slope | `n_s2` = 200 | greater |
| coupling `p_coupling` (order of events) | peak EMG-to-α cross-correlation | `coupling.n_null` = 200 | greater |
| decoding permutation `permutation\|lda\|emg_imu` (`ml/biomech_stages.py`) | cohort mean LOSO balanced accuracy | `ml_eval.n_perm` = 100 (min 1/101) | greater |

The decoding null refits the whole nested LOSO pipeline on labels circularly shifted per
participant by a uniform integer in $[L/4, 3L/4)$, with $L$ the participant's number of
windows (`ml/protocols/evaluate.py:shift_labels`), which keeps the label autocorrelation.

### 3.2 Sign-flip permutation test (`stats/cohort_misc.py:sign_flip_p`)

The second, distribution-free test of the lead against the shift null (observed lead − null
lead per participant, an05 §3.0). Under $H_0$ the sign of each difference is exchangeable.

$$
\bar d^*_b = \frac1n\sum_{i=1}^n s_{bi}\,\lvert d_i\rvert,\quad s_{bi} \in \{-1, +1\}\ \text{i.i.d. equiprobable},
\qquad p = \frac{1 + \#\{b : \bar d^*_b \ge \bar d - \epsilon\}}{1 + N},
$$

with $N$ = `N_PERM_NULL` = 10 000 random sign vectors (drawn with replacement, not the $2^n$
enumeration) and $\epsilon = 10^{-9}\max(1, \lvert\bar d\rvert)$, so ties at the observed
mean count as extreme. Study seed, NaN below 5 pairs, one-sided (> 0).

## 4. Multiplicity

### 4.1 Holm (`stats/core.py:holm`)

Controls the family-wise error rate within a claim family without assumptions on the
dependence between tests (Holm 1979). With the $m$ finite p values ordered
$p_{(1)} \le \dots \le p_{(m)}$ (NaN kept as NaN and not counted in $m$),

$$
\tilde p_{(j)} = \max_{l \le j}\ \min\left\{1,\ (m - l + 1)\,p_{(l)}\right\},
$$

a step-down procedure whose running maximum makes the adjusted p monotone. A hypothesis is
rejected when $\tilde p \le \alpha$ (the confirmatory SPM decision uses $< \alpha$, §10).

### 4.2 Intersection-union test and serial gatekeeping (`stats/families.py:iut`, `gatekeeping`, `block_holm`, `stats/cohort_c2e.py`)

**Intersection-union test (IUT).** The primary hypothesis of the order of muscle and motion
events holds only if each part holds, the closer onsets *locked* to closing **and** *located*
before it. It is rejected when every part is rejected at α, and the IUT p is the largest part
p (Berger 1982, Berger & Hsu 1996),

$$
p_{\mathrm{IUT}} = \max(p_{\text{lock}},\ p_{\text{loc}}) \quad(\text{NaN if any part is NaN}).
$$

The parts need no multiplicity adjustment, since the IUT is level α by construction.

**Serial gatekeeping** (Westfall & Krishen 2001, Dmitrienko et al. 2003). The primary
hypothesis is tested at α. Only if $p_{\mathrm{IUT},1} \le \alpha$ are the two secondary
hypotheses (closer release before opening in open-close and in chewing) tested,
Holm-adjusted between them:

$$
(\tilde p_2, \tilde p_3) =
\begin{cases}
\mathrm{Holm}(p_2, p_3) & p_1 \le \alpha\\
(\text{NaN}, \text{NaN}) \ (\text{not tested}) & \text{otherwise.}
\end{cases}
$$

Supporting rows are Holm-adjusted within their block (`block_holm`), and no claim rests on
them. A supporting row in `supporting_veto` with its upper CI below 0 vetoes the decision. Post
hoc sensitivity (decision of the authors, 2026-10-31), `p_holm_family` = Holm over the three
IUT p values, always computed. Decision rule (`stats/cohort_c2e.py:decide`):

- "shown (post hoc)" when the primary is rejected, the BCa lower bound of the median μ exceeds
  δ (`stages.timing.c2e.delta_ms` = 17), there is no veto and `gates_passed`,
- "inconclusive (underpowered)" when the primary is not rejected and `gate_power_40ms` < 0.5,
- "delta not fixed" without δ, else "not shown".

### 4.3 Log-ratio and location tests (`stats/families.py:log_ratio_test`, `location_test`)

- `log_ratio_test(ℓ, alternative)` takes per participant
  $\ell_i = \log(\text{observed}_i / \text{reference}_i)$ and reports $n$, $\tilde\ell$ with
  its BCa CI (§1.2) and the signed-rank test of $\ell_i$ against 0 (§2.1, `wilcoxon_signed`,
  `min_n` = 5). It serves the locking of the order of events
  ($\log(\mathrm{IQR}_{\text{obs}}/\operatorname{median}\mathrm{IQR}_{\text{shift}}) < 0$)
  and the release depth (> 0). The cohort hinge test applies the same idea inline
  (`stats/cohort_kinematics.py:hinge_noise_tests`, `wilcoxon_greater` of
  $\log(r_{\text{obs}}/ \hat q_{0.99})$ over participants with a finite positive ratio,
  `min_n` = 2).
- `location_test(x, δ)` reports $n$, $\tilde x$ with its BCa CI and the signed-rank test of
  $x_i - \delta$ (default "greater", NaN p without a margin).

The log makes the ratio symmetric (a doubling and a halving are equally far from 1), so the
symmetry assumption of the signed-rank test is more plausible on the log scale.

## 5. Descriptives and effect sizes (exploratory)

These serve the reference values and are all exploratory.

- **Hedges' *g*** for sex (F − M) (`stats/core.py:hedges_g`, Hedges 1981):

  $$
  g = J\,\frac{\bar x_F - \bar x_M}{s_p},\qquad
  s_p = \sqrt{\frac{(n_F - 1)s_F^2 + (n_M - 1)s_M^2}{n_F + n_M - 2}},\qquad
  J = 1 - \frac{3}{4(n_F + n_M) - 9},
  $$

  where $J = 1 - 3/(4\nu - 1)$ with $\nu = n_F + n_M - 2$ is the small-sample bias
  correction. It needs at least 2 per group and is NaN if $s_p = 0$. CI by percentile
  bootstrap, 4000 resamples, each group resampled separately (§1.3, replicates with
  $s_p = 0$ are NaN and ignored by `nanpercentile`).
- **Spearman correlation with age** (`scipy.stats.spearmanr`, ρ and its p from the
  *t*-approximation $t = \rho\sqrt{(n-2)/(1-\rho^2)}$ on $n - 2$ df) needs more than 3
  participants with both values. The decoding stage reports the same for balanced accuracy
  against age (`spearman_age_vs_ba`, at least 5 participants).
- **Leave-one-out influence** (`stats/cohort_kinematics.py:influence`, table
  `stats_kinematics.influence`) is the plain cohort mean without participant $j$ against the
  mean of all,

  $$
  \text{change\_pct}_j = 100\,\frac{\bar x_{(-j)} - \bar x}{\bar x},
  $$

  for 4 metrics (`opening_selfpaced_mm`, `protrusion_mm`, `laterotrusion_left_mm`,
  `peak_open_vel_dps`) and each of `stages.stats_kinematics.older_pids` (s02, s06, s08).

## 6. Models

- **Linear mixed model** (`stats/core.py:mixed_model`, table `stats_emg.activation_lmm`,
  Laird & Ware 1982):

  $$
  \log y_{ijk} = \beta_0 + \tau_j + \gamma_k + (\tau\gamma)_{jk} + u_i + \varepsilon_{ijk},\qquad
  u_i \sim \mathcal N(0, \sigma_u^2),\ \varepsilon_{ijk} \sim \mathcal N(0, \sigma^2),
  $$

  with participant $i$, task $j$ (treatment coding, `C(task)`), muscle $k$ (`C(muscle)`) and
  $y = \max(\texttt{median\_pct}, 0.1)$. statsmodels formula `log_pct ~ C(task) * C(muscle)`,
  random intercept per participant, fitted by **REML**. Fixed effects are tested by Wald
  tests, $z = \hat\beta/\mathrm{SE}$ with normal p and CI $\hat\beta \pm 1.96\,\mathrm{SE}$
  (statsmodels `MixedLMResults`).
  - Data. Amplitude-usable channels and tasks other than rest, run only with at least 5
    participants.
  - Optimizers are tried in the order lbfgs, bfgs, powell, nm (`MIXED_METHODS`). A fit is
    accepted only with a finite log-likelihood and finite fixed-effect SEs that are all
    below 10³, because statsmodels can flag a diverged fit as converged. If no optimizer
    passes, `mixed_model` raises `RuntimeError` and `activation_tables` writes one row
    `status = not converged` (`formula`, `n_participants`, `n_obs`, `note` = the error) in
    place of the fixed effects (interval and model fallbacks), so the other `stats_emg`
    tables are still written.
  - Columns `term`, `coef`, `se`, `z`, `p`, `ci_lo`, `ci_hi`, `optimizer`, `group_var`
    ($\hat\sigma_u^2$), `scale` ($\hat\sigma^2$), `llf`, `status` (`converged`).
  - The camera-free drift model uses the same function with `err_open_deg ~ t_min` (§15).
- **One-sample Wilcoxon** (`stats/core.py:wilcoxon_one_sample`) needs $n \ge 5$ finite
  values, p from SciPy `wilcoxon` (`method="auto"`, §2.1, alternative as stated, "greater"
  for leads), effect size $r = z/\sqrt{n'}$ (§2.2).
- **Friedman, then Wilcoxon with Holm, for the decoding ablations** (`ml/biomech_stages.py`,
  an05 §5). Per participant the LOSO balanced accuracy of the primary model
  (`ml_eval.primary_model` = svm) for each feature set. With at least 3 sets and 5 complete
  participants, `scipy.stats.friedmanchisquare` (Friedman 1937, chi-square approximation on
  $K - 1$ df for $K$ sets), then two-sided Wilcoxon (SciPy default) of emg_imu against each
  other set, Holm over those tests (`stat` = median difference). Few-shot
  (`ml/protocols/variants.py:few_shot_tests`) tests emg_imu − imu per calibration amount $k$,
  two-sided Wilcoxon, Holm over the $k$ with a finite p (`n_amounts`).

## 7. Timing families of the lead (`stats/cohort_misc.py`, stage `stats_timing`)

- **Per-participant value** (`per_participant_timing`). With
  `stages.stats_timing.aggregation: pooled` (primary, pooled opener channel-cycles) the median
  over the participant's usable channel-cycles of the direction's muscle group, pooled over
  channels. Participants with fewer than `min_cycles` (3) usable channel-cycles are excluded
  and counted (`n_excluded_min_cycles`). `muscle_mean` (the earlier rule, sensitivity
  `c2_muscle_mean` with `min_cycles: 1`) is the unweighted mean of the per-muscle medians.
  Details in an05 §3.
- **Tests.** One-sided Wilcoxon ("greater", `wilcoxon_one_sample`, §2.1) of `lead_ms` and
  `anticipation_ms` per task × direction × detector × rule, with the median and its BCa CI
  (`describe`).
- **Families** (`family`, `p_holm`, `_timing_family`). *Confirmatory* = `lead_ms`, opening,
  `tkeo`, both onset rules (`first` and `drive`, the driving-burst rule D6,
  `stages.stats_timing.confirmatory_rules`, default `CONFIRMATORY_RULES`), tasks `open_close`
  and `chewing`, Holm across these four tests. *Exploratory* = every other tested row, Holm
  within its metric (all task × direction × detector × rule rows of `lead_ms`, respectively
  `anticipation_ms`). *Descriptive* = the untested metrics (`lead_omega_ms`, `lead_acc_ms`,
  `lead_opt_ms`, `causal_delay_ms`, `p_holm` NaN). A tested row with n < 5 has p NaN, which
  Holm keeps as NaN and does not count. Before the pooled rule no p value of this table was
  adjusted.
- **Shift null** (shift null in open-close D23a, window bias D34, an05 §3.0).
  The `lead_ms` rows also carry the calibrated test of observed − null per participant
  (`p_null`, one-sided Wilcoxon > 0, and `p_null_perm`, sign-flip permutation with 10 000
  vectors, §3.2), Holm within the same families (`p_null_holm`, `p_null_perm_holm`). A
  participant's null needs at least `min_cycles` usable pseudo channel-cycles. The null
  quantifies the bias of the asymmetric search window and has no power for physiological
  leads, so the frozen test against 0 stays the primary.
- **Verdict.** The lead claim is "not confirmed" (both rules are needed). The post hoc family
  of the order of events (an05 §3.3) does not change it.
- **Release detector against chance** (`release_cohort`, `_vs_chance`). Per participant
  anticipation − chance anticipation, two-sided signed-rank test (`wilcoxon_one_sample`) over
  the participants with both values. Only the detection rate above chance carries a
  statement.

## 8. Reliability (`stats/core.py:icc_sem_mdc`, `stats_kinematics.reliability`, `ok` cycles)

- **Metrics.** open_close `opening_mm`, `theta_y_deg`, `peak_open_vel_dps`, chewing
  `opening_mm`, protrusion_retrusion `protrusion_mm`, left_right \|`lateral_mm`\| **per
  side** (laterotrusion cycle numbers restart per side).
- **ICC(3,1)** consistency (two-way mixed, single measurement, pingouin `ICC3` / `ICC(C,1)`,
  Shrout & Fleiss 1979, McGraw & Wong 1996) across the first $k = 8$ cycles by cycle number,
  cycles in the role of raters:

  $$
  \mathrm{ICC}(3,1) = \frac{MS_R - MS_E}{MS_R + (k-1)MS_E},
  $$

  with $MS_R$ the between-participant (rows) and $MS_E$ the residual mean square of the
  participant × cycle two-way ANOVA, and its 95 % CI from the *F* distribution (pingouin).
  Participants with fewer than 8 cycles are dropped, and it needs at least 3 participants.
- $\mathrm{SEM} = s\sqrt{\max(1 - \mathrm{ICC}, 0)}$, with $s$ the SD (ddof 1) of all
  participant × cycle values that entered the ICC (Weir 2005), and
  $\mathrm{MDC}_{95} = 1.96\sqrt2\,\mathrm{SEM}$.
- **Bland–Altman** limits of agreement for repeated cycles per participant
  (`bland_altman_rm`, §9, Bland & Altman 2007 "true value varies", limits of agreement for
  repeated cycles D7).
- **Between-day** (analysis plan §5.4). Sensitivity variant `s02_day2`
  (`base: reporting_population`, `cohort_swap: {s02: 1}`) analyses s02 from its second
  session in place of the first, re-runs only s02's units (`sensitivity.py:_changes`) and is
  compared with the 13-adult store like every variant.

## 9. Bland–Altman limits of agreement (dataset)

**Simple** (`stats/core.py:bland_altman`). $d_j = \text{est}_j - \text{ref}_j$, bias $\bar d$,
LoA $\bar d \pm 1.96\,s_d$, RMSE $\sqrt{\overline{d^2}}$, at least 3 pairs (Bland & Altman
1986).

**Repeated measures** (`stats/core.py:bland_altman_rm`, also `stats/cohort_misc.py:_ba_anova`,
Bland & Altman 2007 "true value varies"). Participant $i = 1,\dots,k$ has $m_i$ cycles
$d_{ij}$, with $N = \sum_i m_i$, participant means $\bar d_i$ and the cycle-weighted grand
mean $\bar d$:

$$
MS_B = \frac{\sum_i m_i(\bar d_i - \bar d)^2}{k-1},\qquad
MS_W = \frac{\sum_i\sum_j (d_{ij} - \bar d_i)^2}{N-k},\qquad
D = \frac{N^2 - \sum_i m_i^2}{(k-1)N},
$$

$$
\hat\sigma_B^2 = \max\!\left(\frac{MS_B - MS_W}{D},\ 0\right),\qquad
s = \sqrt{\hat\sigma_B^2 + MS_W},\qquad
\text{LoA} = \bar d \pm 1.96\,s.
$$

It needs $k \ge 2$ and $N - k \ge 1$. Pooling all cycles as if independent would make the
limits too narrow. Columns `bias`, `loa_lo`, `loa_hi`, `rmse`, `sd_within` ($\sqrt{MS_W}$),
`sd_between` ($\hat\sigma_B$).

**Participant-cluster bootstrap CIs** (`stats/core.py:bland_altman_rm_ci`, §1.3). Bias, both
LoA and the **proportional bias** (the OLS slope of $d$ on $(\text{est} + \text{ref})/2$ at
cycle level, `np.polyfit` degree 1, `prop_slope`) get 95 % percentile CIs from 2000 resamples
of participants with all their cycles (a participant drawn twice counts as two in the variance
components). It needs at least 3 participants and is stored in `stats_imu.imu_opening_ba`
(`*_ci_lo/hi`, `prop_slope`) and `camerafree_cohort.cf_cycles_ba`.

**Largest absolute limit with the MOVER interval** (`stats/cohort_misc.py:max_abs_loa_mover`,
Zou 2013 for limits of agreement with multiple observations per individual, Donner & Zou 2012
for the method of variance estimates recovery). The quantity a user must expect is

$$
\theta = \max(\lvert\bar d - 1.96 s\rvert, \lvert\bar d + 1.96 s\rvert) = \lvert\bar d\rvert + 1.96\,s .
$$

$s^2 = MS_B/D + (1 - 1/D)\,MS_W$ is a sum of scaled chi-square terms $c_r$ with $\nu_1 = k-1$
and $\nu_2 = N-k$ degrees of freedom. Each term's exact limits are
$[l_r, u_r] = \text{sort}\big(c_r\nu_r/\chi^2_{1-\alpha/2,\nu_r},\ c_r\nu_r/\chi^2_{\alpha/2,\nu_r}\big)$,
and

$$
L_{s^2} = s^2 - \sqrt{\textstyle\sum_r (c_r - l_r)^2},\qquad
U_{s^2} = s^2 + \sqrt{\textstyle\sum_r (u_r - c_r)^2},
$$

with $l_s = \sqrt{\max(L_{s^2}, 0)}$ and $u_s = \sqrt{U_{s^2}}$. When $\hat\sigma_B^2 = 0$ only
the $MS_W$ term is used ($s^2 = MS_W$). The bias has a *t* interval on $k - 1$ df with
$\mathrm{Var}(\bar d) = \hat\sigma_B^2\sum_i m_i^2/N^2 + MS_W/N$. The interval of
$\lvert\bar d\rvert$ is $[l_{\lvert\mu\rvert}, u_{\lvert\mu\rvert}]$ with
$u_{\lvert\mu\rvert} = \max(\lvert l_\mu\rvert, \lvert u_\mu\rvert)$, and
$l_{\lvert\mu\rvert} = 0$ if the bias interval contains 0, else
$\min(\lvert l_\mu\rvert, \lvert u_\mu\rvert)$. Then

$$
\theta_L = \theta - \sqrt{(\lvert\bar d\rvert - l_{\lvert\mu\rvert})^2 + 1.96^2(s - l_s)^2},\qquad
\theta_U = \theta + \sqrt{(u_{\lvert\mu\rvert} - \lvert\bar d\rvert)^2 + 1.96^2(u_s - s)^2}.
$$

The participant-cluster percentile bootstrap of $\theta$ is stored as a sensitivity
(`max_abs_loa_boot_ci_*`). With 13 clusters it under-covers. In a coverage simulation it
reached 85 % with 14 % upper misses against 2.5 % nominal, MOVER 97 % and 2.3 %
(`tests/test_r10_requirements.py::test_max_abs_loa_interval_coverage_13_clusters`).

## 10. Waveforms (spm1d 0.4, `stats/waveforms.py`, `stats/cohort_emg.py:spm_tests`)

Profiles are (cycles × 101) per participant, from the `emg` stage. Cycles with any NaN node are
dropped per test.

**SPM paired *t* (random field theory, Pataky 2012, Pataky et al. 2015).** At each node
$q = 0,\dots,100$ of the $n$ paired subject-mean curves,

$$
t(q) = \frac{\bar d(q)}{s_d(q)/\sqrt n},\qquad \nu = n - 1 .
$$

spm1d estimates the smoothness (FWHM) of the residual fields and sets the critical threshold
$t^*$ (`zstar`) so that $P\big(\max_q t(q) > t^*\big) = \alpha/2$ for a smooth Gaussian-based
*t* field of that FWHM (two-tailed, α/2 per tail). With `withBonf=True` the survival
probability is the smaller of the RFT and the Bonferroni value, so $t^*$ never exceeds the
Bonferroni threshold for very rough fields. Supra-threshold clusters are the intervals with
$\lvert t(q)\rvert > t^*$ (endpoints interpolated), each with p
$\min\{1, 2\,P_{\mathrm{RFT}}(\text{extent} \ge \text{observed resels} \mid t^*)\}$. A test
rejects $H_0$ when any cluster exists.

- **Paired t on subject means** (`paired_t`, the two confirmatory tests). It needs at least 5
  participants with complete pairs, α = 0.05, two-tailed.
  - Test 1. Masseter L vs R in chewing, normalized activity (% of the largest activity
    recorded, D11) averaged over cycles. Only participants with both masseters shape-usable
    enter.
  - Test 2. open_close, openers vs closers. Each curve is the mean over the shape-usable
    channels of the group, then over cycles, then divided by its maximum (peak = 1).
  - Holm across the two tests uses each test's minimum cluster p. A test that ran and found no
    cluster counts as p = 1, a test that did not run as NaN.
  - `h0reject` is the confirmatory decision, Holm-adjusted p (`p_holm`) < 0.05 (None if the
    test did not run, False if it ran but `p_holm` is NaN). `h0reject_raw` keeps spm1d's own
    per-test decision (interval and model fallbacks).
- **One-way ANOVA across participants** (`anova1_participants`, descriptive). $F(q)$ of the
  one-way model with participants as groups and cycles as repetitions, RFT threshold $F^*$,
  at least 3 participants with 3 complete cycles. Data are the open_close opening angle and
  the chewing masseter_r (shape-usable), and
  $\texttt{supra\_frac} = \frac{1}{101}\#\{q : F(q) > F^*\}$.
- **Nonparametric paired t per participant** (`paired_t_nonparam`, Nichols & Holmes 2002).
  Masseter L vs R in chewing with cycles paired. The same $t(q)$, the null of
  $\max_q\lvert t(q)\rvert$ from random sign flips of the cycle differences, $t^*$ its
  $1 - \alpha$ quantile, and cluster p from the permutation distribution of the cluster
  integral (spm1d default `MaxClusterIntegral`).
  - It needs at least 6 complete cycles. Permutations min(1000, 2ⁿ), two-tailed, α = 0.05.
  - Seeded (seeded single-participant SPM, change log). spm1d draws its permutations from
    numpy's global random state, so each test runs inside `seeded_global_rng(seed)`
    (`stats/waveforms.py`), which seeds the global state, restores it afterwards and holds a
    lock so concurrent stages cannot interleave draws. The seed is derived from the
    participant (Seeds), so a participant's result does not depend on which others are in
    the run.
  - The summary row counts the participants tested and those significant. The evidence is
    within-session and applies to that individual only.
- **Spectral SPM** (`stats/cohort_emg.py:spectral_tables`, frequency content, exploratory).
  The same `paired_t` and `anova1_participants` along the frequency axis (log power share per
  10-Hz bin, clusters converted to Hz).
- **Two-sample Welch SPM** (systems study, `validation/emg.py:ttest2_spm`).
  `spm1d.stats.ttest2(equal_var=False)`, cycles of the two sessions as independent groups, at
  least 3 per group.
- **Pointwise variance ratio** (`variance_ratio`).
  $\mathrm{between}(q) = \operatorname{Var}_i\big(\bar y_i(q)\big)$ (ddof 1, participant mean
  curves), $\mathrm{within}(q) = \frac1n\sum_i \operatorname{Var}_j\big(y_{ij}(q)\big)$
  (ddof 1), ratio = between / max(within, 10⁻¹²). It needs at least 3 cycles per participant
  and 3 participants.
- **CMC** (Kadaba et al. 1989, `cmc`) on the open_close angle, for $m$ curves $Y_{jq}$ of $n$
  nodes with node means $\bar Y_q$ and grand mean $\bar Y$:

  $$
  \mathrm{CMC} = \sqrt{1 - \frac{\sum_j\sum_q (Y_{jq} - \bar Y_q)^2 / \big(n(m-1)\big)}
                             {\sum_j\sum_q (Y_{jq} - \bar Y)^2 / (mn - 1)}},
  $$

  NaN if the radicand is negative or $m < 2$. *Within* is the median over participants of each
  participant's CMC over its cycles, *between* the CMC of the participant mean curves. The
  systems study uses the CMC of the two systems' curves per cycle
  (`validation/agreement.py:cmc_pair`).

## 11. Variability and data-collection requirements (stage `variability`)

- **Specification curve** (`stats/cohort_misc.py:spec_curve`, in the spirit of Simonsohn,
  Simmons & Nelson 2020). One value per participant and processing variant.
  - Variants. MIO (`kinematics.spec`): cycle start vs rest reference, 3D vs vertical, raw vs
    low-pass. Activation `median_pct` in open_close and chewing (`emg.spec`): normalized by
    the largest activity recorded, the frozen MVC/RVC p95 or the largest 1-s mean. Leads
    (`stats_timing.timing_spec`): 3 onset detectors × 4 mechanical sources (combined, ω,
    \|a\|, optical) × 3 onset rules (first, driving burst, in-task threshold
    `drive_taskbase`) = 36, with the per-participant values following
    `stages.stats_timing.aggregation` (pooled channel-cycles, participants below
    `min_cycles` left out).
  - With $\mu_v$ the plain mean over the participants that have variant $v$ and
    $s_{\text{primary}}$ the between-participant SD (ddof 1) of the **primary** variant,

    $$
    \text{spread} = \max_v \mu_v - \min_v \mu_v,\qquad
    \text{spread\_over\_sd} = \frac{\text{spread}}{s_{\text{primary}}}.
    $$
  - Primary variants are explicit. `mio_mm` → `cycle_start|vertical|lowpass`, `median_pct` →
    `norm=<signals.emg.reference>` (`max_recorded`), timing (keys `open_close`, `chewing`) →
    `detector=tkeo|mech=lead_ms|onset=<stages.timing.onset_rule>` (`drive`). If no variant
    starts with the primary string, the alphabetically first variant is used.
  - Tables `variability.spec_curve` (per outcome `n_variants`, `primary_variant`,
    `primary_mean`, `variant_min/max`, `spread`, `sd_between`, `spread_over_sd`) and
    `spec_values` (the per-participant values).
- **Cycles needed** (`stats/cohort_misc.py:cycles_needed_table`,
  `stats/waveforms.py:cycles_needed`), per participant.
  - Targets are the MDC95 per (task, metric, side) from `reliability`. Laterotrusion has its
    own side's cycles and MDC, and for left_right the values are \|·\|.
  - It needs at least 4 finite `ok` cycles.
  - For each $n = 2,\dots,n_{\text{avail}}$, $B = 2000$ resamples draw $n$ of the
    participant's cycles with replacement. The half-width is
    $h(n) = \tfrac12\big(Q_{0.975} - Q_{0.025}\big)$ of the resampled means.
  - $n_{\text{needed}} = \min\{n : h(n) \le \mathrm{MDC}_{95}/2\}$, or NaN if it never gets
    there (no extrapolation beyond the available cycles). Study seed (Seeds).
- **Protocol heterogeneity** (`variability.protocol`). Phase durations (experiment and MVC
  phases), `ok` cycles per task, median cycle duration per task, and per participant the
  largest masked share of an MVC/RVC reference phase (`emg.refs.mask_frac`, analysis mask),
  as min / median / max over participants.

## 12. Literature norms (`norms/literature.py`, stage `stats_kinematics`)

Each metric in `norms/norms.yaml` that exists in the subjects table is compared per
participant with the reference entry of the participant's sex, or with the pooled entry
(`sex: all`) if there is none. $\text{diff} = x - \mu_{\text{ref}}$ and
$z = (x - \mu_{\text{ref}})/\sigma_{\text{ref}}$, with $z$ NaN if the entry has no SD.
Tables `norms_subjects` (pid, metric, value, `ref_mean`, `ref_sd`, `ref_sex`, `diff`, `z`,
`source`) and `norms_summary` (per metric × `ref_mean` × source, n, `mean_diff` and `sd_diff`
with ddof 1).

## 13. Derived requirements (stage `requirements`, `stats/requirements.py`)

One table with one row per requirement, so the requirement tables of the papers are formatted
from stored numbers only. Columns (`COLUMNS`) `key, group, requirement, value, ci_lo, ci_hi,
median, unit, statistic, n, derivation, evidence, implication, note`, the design-value columns
`value_linear, lower_k, lower_conf, upper_note, sample_max, max_q, max_conf`, the
latency-budget columns of the lead `lead_null_ms, lead_minus_null_ms, p_null, p_null_holm,
chance_distinguishable, lead_omega_ms, lead_opt_ms`, and the IMU opening columns
`ci_method, ci_lo_boot, ci_hi_boot, value_insample`. Each row uses every participant with its
input (optical rows all with optics, IMU rows all with IMU data, `n` per row).

**Design values** (`p95_design`). The capacity rows (incisal opening, protrusion,
laterotrusion, opening rotation, translation to allow, peak angular velocity, movement
bandwidth `bandwidth_hz`) and the post hoc dynamic limits (`close_vel_dps`, `free_peak_open_vel_dps`,
`peak_acc_dps2`, `posterior_excursion_mm`, participant values in an02 §7 and §7a) report the
95th percentile across participants, so that a device accommodates 95 % of users. At n = 13
P95 lies between the two largest participants, and **no finite two-sided 95 % interval
exists**. The largest participant exceeds the population P95 only with probability
$1 - 0.95^{n}$ = `\numReqMaxAboveConf` (0.49), and a percentile bootstrap of so extreme a
quantile never reaches above the sample maximum. Per row:

- `value`, the **Harrell–Davis** estimate (`harrell_davis`, `scipy.stats.mstats.hdquantiles`,
  Harrell & Davis 1982), a weighted mean of all order statistics,

  $$
  \hat Q_p^{\mathrm{HD}} = \sum_{i=1}^n w_i X_{(i)},\qquad
  w_i = I_{i/n}(a, b) - I_{(i-1)/n}(a, b),\quad a = p(n+1),\ b = (1-p)(n+1),
  $$

  with $I_x(a,b)$ the regularized incomplete beta function and $p = 0.95$. `value_linear`
  keeps the linear-interpolation P95 (`numpy.percentile`, the earlier reported value).
- `ci_lo`, the exact distribution-free **one-sided lower 95 % bound** (`order_stat_lower`,
  David & Nagaraja 2003). Since $X_{(k)} \le Q_p$ exactly when at least $k$ of the $n$ values
  fall at or below $Q_p$,

  $$
  P(X_{(k)} \le Q_p) = P\big(\mathrm{Bin}(n, p) \ge k\big) = \sum_{j=k}^{n}\binom{n}{j}p^j(1-p)^{n-j},
  $$

  the bound is $X_{(k^*)}$ with $k^* = \max\{k : P(\mathrm{Bin}(n, 0.95) \ge k) \ge 0.95\}$
  (`lower_k`, achieved confidence `lower_conf`), here `\numReqLowerOrder` (11) of 13 with
  0.975.
- `ci_hi` NaN with `upper_note` "none finite at n = …". An upper bound $X_{(k)}$ needs
  $P(\mathrm{Bin}(n, p) \le k - 1) \ge 0.95$ (`order_stat_upper`), and even $k = n$ reaches
  this only for n ≥ `\numReqUpperMinN` (59).
- `sample_max` with $P\big(X_{(n)} > Q_{0.80}\big) = 1 - 0.8^{n}$ (`max_q`, `max_conf`,
  `\numReqMaxConf` (0.945) at n = 13), the confidence with which the maximum exceeds the
  population 80th percentile.
- `median` for orientation.

Reported as "P95 (lower 95 % bound, maximum)". Workspace values are lower bounds, because no
maximal opening was recorded (self-paced and largest opening).

**Performance rows** (fixed-hinge misalignment, the leads under both onset rules with their
shift-null columns, closer release, causal detection, IMU angle RMSE) are cohort medians with
BCa CIs (§1). The **IMU opening** row (own opening model out of sample, D26) is the largest
absolute repeated-measures limit of agreement $\lvert\bar d\rvert + 1.96 s$ with the MOVER
interval (§9, `ci_method` = `mover_zou2013`) and the cluster bootstrap in `ci_lo_boot` /
`ci_hi_boot`. The pre-specified generic LOSO model comes first, the own model is predicted
leave-one-cycle-out, and its in-sample fit is a sensitivity (`value_insample`). The post hoc
rows `c2e_h1_ms` "closer activation before closing" and `c2e_h2_ms` "closer release before
opening (null-calibrated)" come from the order of muscle and motion events (an05 §3.3).

**Evidence levels** (`evidence` column, from the one map `stats/evidence.py:REQUIREMENT_EVIDENCE`,
an unlisted key fails):

| Level | Rows |
|---|---|
| `descriptive` | `opening_mm`, `protrusion_mm`, `laterotrusion_mm`, `opening_angle_deg`, `translation_mm`, `peak_vel_dps`, `imu_angle_rmse_deg`, `imu_opening_loa_subject_mm` |
| `confirmatory` | `misalign_hinge_fit_mm` |
| `secondary_post_hoc` | `misalign_hinge_tmj_mm` (hinge at the joint) |
| `primary` | `imu_opening_loa_loso_mm` |
| `exploratory` | `bandwidth_hz`, `closer_release_ms`, `causal_release_ms` |
| `not_confirmed` | `lead_first_ms` |
| `not_confirmed_posthoc_rule` | `lead_drive_ms` |
| `post_hoc` | `c2e_h1_ms`, `c2e_h2_ms` |
| `post_hoc_descriptive` | the four dynamic-limit rows |

The reader words come from `etc/vocab.yaml` domain `evidence`, and the domain
`requirement_evidence` only overrides the level shown in the requirement table of the
conference paper. Decoding is added by the table view from `ml_eval.summary`.

**Sensitivities** (`requirements_sensitivity`). Variant `largest_cycle` recomputes the five
`UNIFORM` rows (`opening_mm`, `protrusion_mm`, `laterotrusion_mm`, `opening_angle_deg`,
`peak_vel_dps`) from the largest `ok` cycle of the task (largest-cycle and single-modality
sensitivities). The bandwidth f95 comes also from the IMU alone (`imu_only`), from the optics
alone (`optics_only`) and with the noise-limited rule at 1.5 and 3 Hz (`min_band_1.5hz`,
`min_band_3hz`).

**Coverage of the sample maximum** (sample size of a future study,
`requirements:max_coverage`, `coverage_table`, post hoc, no data). For $n$ = `COVERAGE_N` = 13
to 30 and $q$ ∈ `COVERAGE_Q` = {0.80, 0.90}, `p_max_exceeds` = $1 - q^n$ is the chance that the
largest of $n$ participants exceeds the population $q$-quantile, and the row with
`smallest_n` True is the smallest $n = \lceil\log 0.05/\log q\rceil$ with
$1 - q^n \ge$ `CONF` = 0.95.

## 14. Fixed hinge against the noise nulls (stages `uncertainty`, `stats_kinematics`)

- **Per participant** (`uncertainty.hinge_noise`, `uncertainty/montecarlo.py`, simulation in
  an06 §3). For every null (`bench`, `invivo` the pre-specified primary, the sensitivities
  `invivo_slow`, `invivo_motion`, `invivo_teeth`, and the post hoc condyle-hinge nulls
  `bench_tmj`, `invivo_tmj`) the median and P99 $\hat q_{0.99}$ (linear interpolation) of
  `uncertainty.n_sims` = 1000 draws (earlier 100). `above_<null>` = $r_{\text{obs}} > \hat q_{0.99}$
  (primary rule, unchanged), `ratio_<null>` = $r_{\text{obs}}/\hat q_{0.99}$ and the
  Monte-Carlo p `p_mc_<null>` = $(k+1)/(N+1)$, with $k$ the draws at or above the observed
  residual and $N$ the finite draws (§3.1, smallest attainable p 1/1001). The nulls (noise
  models, axes, padding, refits) and their seeds are specified in an06 §3. The hinge at the
  joint (`bench_tmj` / `invivo_tmj`, post hoc) tests "not a hinge at the TMJ" (axis through
  the condyle points, left minus right), the pre-specified best-fit axis tests "no fixed axis
  at all". For the dataset paper the condyle-hinge rows lead the claim, with the subset of
  plausible condyles (condyle depth check D18) and the Qualisys check (hinge models on
  Qualisys, VD21, an06 §4).
- **Cohort** (`stats_kinematics.hinge_noise_tests`, one row per null × group `all` /
  `plausible_condyles`). `n_tested`, `above_n` (the primary "k of n", a participant is tested
  only when its ratio is finite, `hinge_noise_counts`), the median ratio with its BCa CI, and
  the one-sided Wilcoxon signed-rank test of $\log(r_{\text{obs}}/\hat q_{0.99}) > 0$ over the
  tested participants (`wilcoxon_log_ratio_p`, exact without zeros or ties, else the normal
  approximation, `wilcoxon_log_ratio_exact`, `stats.families.wilcoxon_greater`, §2.1, §4.3),
  plus the median and largest per-participant Monte-Carlo p (`p_mc_median`, `p_mc_max`). The
  `hinge_noise_summary` row (primary) is unchanged. There is no multiplicity adjustment,
  because the primary decision is the pre-specified k of n and every other row is a
  sensitivity.
- **Values** (13 adults, the pinned paper store). Primary in-vivo null
  `\numHingeAboveInvivo` / `\numHingeTested` (11 / 13) above noise, median ratio
  `\numHingeRatio` (1.18) `\numHingeRatioCI` ([1.09, 1.46]), p `\numHingeInvivoP` (0.009).
  Slow-noise null `\numHingeSlowAbove` (6) above, p `\numHingeSlowP` (0.55). Motion null
  `\numHingeMotionAbove` (2) above, p `\numHingeMotionP` (0.99). Teeth-only null
  `\numHingeTeethAbove` (11) above, p `\numHingeTeethP` (0.0085). Hinge at the joint,
  in-vivo null `\numTmjInvivoAbove` / `\numTmjInvivoTested` (12 / 13) above, ratio
  `\numTmjInvivoRatio` (3.91), p `\numTmjInvivoP` (0.0002), bench null `\numTmjBenchAbove`
  (13) above, plausible condyles `\numTmjInvivoPlausibleAbove` /
  `\numTmjInvivoPlausibleTested` (10 / 10), p `\numTmjInvivoPlausibleP` (0.0010). an06 §3
  lists the values of the analysis of record.
- **Calibration test** of the null in an06 §3 (`tests/test_r10_c1_null.py`).
- **Condyle dependence** (teeth-only hinge and plausible subset,
  `stats_kinematics.condyle_sensitivity`). Every condyle-based row as median with BCa CI for
  all participants, the plausible ones, those without anatomy (`condyles_unknown`, when any)
  and the depth neighbours of the threshold sensitivity (`plausible_condyles_30mm`, `_50mm`).
  The rows are the condyle metrics and jaw geometry, the incisal residual of each hinge model
  including `hinge_teeth`, the translation as `translation_max_mm` (larger side, the
  requirement's value), `translation_mean_mm` (mean of the sides) and `translation_range_mm`
  (τ of the rotation-plus-translation fit, a bracket only, condyle-point translation D10), the
  condylar residual and the helical-axis distance `dist_tmj`.

## 15. Camera-free study (stage `camerafree_cohort`, `stats/cohort_camerafree.py`)

The camera-free study removes the cameras step by step, from the in-take fit (`E1`) over the
optical heading (`E2a`), the IMU heading (`E2b`) and the resets at detected rest poses (`E3a`,
`E3b`, the primary resets stored as `E3` = `E3b`) for the rotation, to the condyle hinge (`E4hinge`), the own and the generic translation
model (`E4own`, `E4gen`), the accelerometers (`E5`) and the accelerometers with the own model
(`E6`) for the translation (an04 §7). The step names in code spans are the keys of the stored
tables.

- **Per participant.** The median over the scored tasks of each task's RMSE (opening angle,
  geodesic rotation, incisor over all scored tasks, the rotational and the translational
  tasks).
- **Cohort.** Median with 95 % BCa CI (`describe`, `n_boot` = 4000, `DEFAULTS`) and the
  verdict against the bound $b$ (opening `\numCfOpenBound` (1.2°), incisor `\numCfIncBound`
  (2.0 mm), geodesic without bound), checked in this order (`verdict`):

  $$
  \text{verdict} =
  \begin{cases}
  \textit{within} & U < b\\
  \textit{exceeds} & L > b\\
  \textit{compatible} & \tilde x < b\\
  \textit{inconclusive} & \text{otherwise,}
  \end{cases}
  $$

  with $[L, U]$ the BCa CI and $\tilde x$ the median.
- **Paired contrasts** (`contrasts`, `stats.families.paired_contrast`, §2.3). Two-sided
  Wilcoxon signed-rank (exact without ties, normal approximation with ties), Hodges–Lehmann
  estimate with its exact 95 % CI, `n_a_better` = #(a − b < 0). Holm within the rotation
  family (`E2a-E1`, `E2b-E2a`, `E3-E2a` on the opening RMSE) and within the translation family
  (`E4own-E4gen`, `E4gen-E4hinge`, `E5-E4own`, `E6-E4own` on the incisor RMSE). The drift
  contrast (resets against the anchor clock vs optical heading against the reference clock,
  \|slope\|) is its own family.
- **Drift** (`drift`). Per participant and clock the OLS slope of the signed opening error
  against time (°/min),
  $\hat\beta = \sum_t (t - \bar t)(e_t - \bar e)/\sum_t (t - \bar t)^2$ (`np.polyfit`, at
  least 10 samples and a non-zero time span), against the time since the reference and since
  the last anchor. Cohort medians and a random-intercept mixed model per estimator and clock
  (`err_open_deg ~ t_min`, §6), descriptive, because 1 Hz samples are autocorrelated and its
  SE is optimistic.
- **Cycle amplitudes.** Repeated-measures Bland–Altman with the participant-cluster bootstrap
  CIs per estimator, quantity and task group (§9), `loa_within_bound` = max(\|LoA\|) ≤ bound.
- **Error decomposition and task model** (oracle analyses, never camera-free results). The
  same per-participant task medians for the decomposition rows (optical rotation with the own
  model, resets with optical translation) and for the task-conditioned model. Cohort medians
  with BCa CI (no bound verdict) and the paired contrasts `X5b_rotation-X5b_model` and
  `X5c-E4own`, Holm within each.
- **Generic model** (`E4gen`). Trained LOSO on every other participant of the store with an
  optical calibration block (`stats/cohort_camerafree.py`, `exclude_generic` empty, every
  participant with the input). In the analysis of record that includes the participant
  recorded outside the protocol, in the 13-adult paper store the 12 other adults. The
  movement-class model (`E7`) is not computed, and its rows say why.
- **Values** (13 adults, the pinned paper store, median and BCa CI). Opening RMSE in-take fit
  `\numCfOpenEOne` (0.83°) `\numCfOpenEOneCI` ([0.57, 0.93]), optical heading
  `\numCfOpenETwoA` (0.78°) `\numCfOpenETwoACI` ([0.74, 0.87]), resets `\numCfOpenEThreeB`
  (0.88°) `\numCfOpenEThreeBCI` ([0.77, 1.08]), all within the bound. Incisor RMSE of the
  pre-specified primary, the own model in open-close and chewing, `\numCfIncEFourOwnRot`
  (4.3 mm) `\numCfIncEFourOwnRotCI` ([3.4, 6.5]), over all scored tasks own model
  `\numCfIncEFourOwn` (4.8 mm) `\numCfIncEFourOwnCI` ([3.6, 6.1]), generic model
  `\numCfIncEFourGen` (5.2 mm) `\numCfIncEFourGenCI` ([4.3, 6.3]), condyle hinge
  `\numCfIncEFourHinge` (5.0 mm) `\numCfIncEFourHingeCI` ([4.5, 6.7]), accelerometers with
  the own model `\numCfIncESix` (4.3 mm) `\numCfIncESixCI` ([3.8, 5.9]), all exceeding the
  bound. Contrasts, resets − optical heading `\numCfConRotEThreeETwoA` (0.15°) with Holm p
  `\numCfConRotEThreeETwoAPHolm` (0.098), accelerometers − own model
  `\numCfConTransEFiveEFourOwn` (329 mm) with p `\numCfConTransEFiveEFourOwnPHolm` (0.001),
  drift `\numCfConDriftEThreeETwoA` (2.67 °/min) with p `\numCfConDriftEThreeETwoAPHolm`
  (0.001). Error decomposition, translation model `\numCfOracleModel` (2.5 mm)
  `\numCfOracleModelCI` ([1.9, 2.8]) and rotation `\numCfOracleRotation` (1.9 mm)
  `\numCfOracleRotationCI` ([1.5, 2.3]). Task model `\numCfOracleTask` (4.3 mm)
  `\numCfOracleTaskCI` ([3.6, 5.9]), task model − own model `\numCfOracleConTaskOwn`
  (−0.08 mm) with p `\numCfOracleConTaskOwnPHolm` (1.000).

## 16. Other procedures

### 16.1 Rank association with fixed effects (`qc/impedance.py:associations`)

Does the pre-recording impedance check predict the recorded rest signal? Channels are nested
in participants and muscles, so a pooled correlation mixes between-participant and
between-muscle differences into the association, and the slope with both held fixed is the one
to read. Over the $n$ channels of the `motion` take with both values (at least 6, with at
least 2 distinct values each):

- pooled Spearman $\rho$ (`scipy.stats.spearmanr`) with a 95 % participant-cluster percentile
  CI (2000 resamples, §1.3, one generator from the study seed shared by the relations in order,
  see Seeds),
- within-participant and within-muscle rank correlation, the Pearson correlation of the
  pooled ranks $r(x)$, $r(y)$ centred by their group means,
- the **rank slope with fixed effects** (`_adjusted`, `rho_adj`, a slope, not a
  correlation), OLS of $r(y)$ on $r(x)$ with participant and muscle dummies (drop-first),

  $$
  r(y)_c = \beta_0 + \beta_1\,r(x)_c + \sum_{p} \gamma_p\,\mathbb 1[\text{pid}_c = p] + \sum_{m} \eta_m\,\mathbb 1[\text{muscle}_c = m] + e_c,
  $$

  with design matrix $A$, $\mathrm{SE}(\hat\beta_1) = \sqrt{\hat\sigma^2 [(A^\top A)^{+}]_{11}}$,
  $\hat\sigma^2 = \mathrm{RSS}/(n - \operatorname{rank} A)$, and a two-sided *t* test on
  $n - \operatorname{rank} A$ df (`p_adj`), Holm within `check_vs_recorded` and
  `check_vs_check` (`holm_family`, `p_holm`).

Second − first take (impedance change test). Per participant the median over channels of
$Z_2 - Z_1$, two-sided Wilcoxon over participants (`wilcoxon_exact` →
`families.wilcoxon_signed`, zeros dropped, exact without ties, normal approximation
otherwise), NaN below 6 values because the smallest attainable two-sided exact p at n = 5 is
1/16.

### 16.2 Per-participant measures of the order of muscle and motion events (`timing/locking.py`, definitions in an05 §3.3)

- **Locking.** $\mathrm{IQR} = Q_{0.75} - Q_{0.25}$ of the usable per-cycle leads, and
  $\ell = \log(\mathrm{IQR}_{\text{obs}}/\operatorname{median}_s \mathrm{IQR}^{\text{shift}}_s)$
  over the circular-shift surrogates $s$ with at least `min_n` leads. `p_lock` is a
  Monte-Carlo p ("less", §3.1).
- **Location (mixture).** Maximum likelihood of

  $$
  f(\ell) = \pi\,\mathrm{TN}(\ell;\mu,\sigma,[\ell_{lo},\ell_{hi}]) + (1-\pi)\,f_{bg}(\ell),
  $$

  with TN the normal truncated to the search window $[\ell_{lo},\ell_{hi}]$ and $f_{bg}$ the
  density of the circular-shift surrogate leads (Gaussian KDE, bandwidth 20 ms, reflected at
  the window edges, mixed with 2 % uniform). $\sigma \in [5, 150]$ ms. The fit starts from a
  grid (μ every 5 ms, 8 log-spaced σ, π by 25 EM steps), then L-BFGS-B. μ is NaN when
  $\hat\pi < 0.1$ (`no_locked_component`) or with fewer than 5 leads.
- **Release slope.** Theil–Sen slope
  $b = \operatorname{median}_{i<j,\ x_i \ne x_j} (y_j - y_i)/(x_j - x_i)$ (Sen 1968) of
  $(t_{\text{EMG}} - a)$ on $(t_{\text{mech}} - a)$, with $a$ the anchor of the cycle-shuffle
  surrogate, at least 3 cycles.

### 16.3 Cohen's κ (`labels/kappa.py:kappa`)

From the joint proportions $m_{gh}$ of the two labellings over the frames labelled by both,
$\kappa = (p_o - p_e)/(1 - p_e)$ with $p_o = \sum_g m_{gg}$ and
$p_e = \sum_g m_{g\cdot}m_{\cdot g}$ (Cohen 1960), and κ = 1 when $p_e = 1$.

### 16.4 Coupling summary (`stats/cohort_kinematics.py:coupling_summary`, stage `stats_kinematics`)

Post hoc description of the coupling, no test (definitions in an02 §7). Per participant,
from the median curve of the anterior condyle-midpoint translation `tmj_mid_ant_mm` on the
opening-angle grid (angles with at least 3 cycles). `slope_mm_per_deg` is the Theil–Sen slope
(as §16.2) over `COUPLING_SLOPE_DEG` = 5 to 15° (at least 3 grid points). `generic_rms_mm`
is the RMS difference from the LOSO cohort median curve (an angle needs at least
max(3, ⌊(N−1)/2⌋) of the other participants, and at least 3 angles must be shared). The table
adds `angle_max_deg`, `n_angles` and `condyles_plausible`. It rests on the palpated condyle
points, and the plausibility flag is carried along.

## 17. Agreement statistics of the systems study (`validation/agreement.py`, `validation/sync.py`, an14)

### 17.1 Within-participant Bland–Altman over cycles (`ba_boot`, `bias_t_interval`, `n_effective`)

Per participant, task and feature, $d_j$ = JTS-MM − Qualisys of cycle $j$ in time order
(cycle start frames), at least 3 cycles. Bias $\bar d$, LoA $\bar d \pm 1.96 s_d$. **Bias CI**
(effective-sample-size interval EV6, primary). With the lag-1 autocorrelation
$\hat\rho_1 = \sum_j (d_j - \bar d)(d_{j+1} - \bar d)/\sum_j (d_j - \bar d)^2$ clipped to
$[0, 0.99]$,

$$
n_{\text{eff}} = n\,\frac{1 - \hat\rho_1}{1 + \hat\rho_1},\qquad
\bar d \pm t_{0.975,\ \max(n_{\text{eff}} - 1,\ 1)}\ \frac{s_d}{\sqrt{n_{\text{eff}}}},
$$

the number of independent cycles with the same variance of the mean under AR(1) errors (a
negative $\hat\rho_1$ never narrows the interval). Sensitivities are the cycle percentile
bootstrap that treats cycles as independent (`bias_ci_lo/hi_boot`, 2000) and the moving-block
bootstrap with blocks of 2 cycles (`bias_ci_lo/hi_mbb`, §1.3, drawn from the same generator
after the cycle bootstrap). LoA CIs come from the cycle percentile bootstrap of
$\bar d^* \pm 1.96 s^*_d$. Study seed.

### 17.2 Equivalence and the equivalence margin

Equivalent to bound $\Delta$ when the 95 % bias CI lies strictly inside it, $-\Delta < L$ and
$U < \Delta$, with $\Delta$ = 0.5 mm / 0.5° (metrology) and 2.0 mm / 1.2° (application)
(`TOL`). This is two one-sided tests (Schuirmann 1987) at level 0.025 each, more conservative
than the conventional version with a 90 % CI. The bound-free **equivalence margin** (VD13) is
the smallest symmetric bound the interval lies inside, $\max(\lvert L\rvert, \lvert U\rvert)$.
For waveforms it is the maximum over nodes of the 95 % band of the mean difference, which at
every node is the same effective-$n$ $t$-interval as the feature bias (§17.1, waveform bands
EV14). The cycle-bootstrap band is the sensitivity `equiv_margin_boot`, node 0 is excluded for
displacements, and `frac_inside_*` is the share of nodes whose band lies inside the bound.

### 17.3 Lin's CCC, ICC(A,1), Pearson r

- **Lin's concordance correlation** (`ccc`, Lin 1989), with **1/n moments** (concordance with
  1/n moments, EV9):

  $$
  \rho_c = \frac{2 s_{ab}}{s_a^2 + s_b^2 + (\bar a - \bar b)^2},\qquad
  s_{ab} = \frac1n\sum_j (a_j - \bar a)(b_j - \bar b),\ s_a^2 = \frac1n\sum_j (a_j - \bar a)^2,
  $$

  pairs with a NaN dropped, NaN below 3 pairs.
- **ICC(A,1)** (`icc_a1`, two-way, absolute agreement, single measurement, McGraw & Wong
  1996) for $n$ cycles × $k = 2$ systems:

  $$
  \mathrm{ICC}(A,1) = \frac{MS_R - MS_E}{MS_R + (k-1)MS_E + \frac{k}{n}(MS_C - MS_E)},
  $$

  with $MS_R = k\sum_j(\bar Y_{j\cdot} - \bar Y)^2/(n-1)$,
  $MS_C = n\sum_s(\bar Y_{\cdot s} - \bar Y)^2/(k-1)$ and $MS_E$ the residual mean square on
  $(n-1)(k-1)$ df, NaN below 3 cycles.
- Pearson $r$ (pandas `corr`).

### 17.4 Clock standard errors (`validation/sync.py`, an14 §3)

Newey–West HAC variance of a score sum $\sum_i u_i$ in time order (Newey & West 1987),

$$
\widehat{\mathrm{Var}}\Big(\sum_i u_i\Big) = \sum_i u_i^2 + 2\sum_{l=1}^{L}\Big(1 - \frac{l}{L+1}\Big)\sum_i u_i u_{i-l},
$$

with bandwidth $L = \min\big(n - 1,\ \max(\lceil 1.1447(\hat\alpha n)^{1/3}\rceil,\ \lfloor 4(n/100)^{2/9}\rfloor)\big)$,
$\hat\alpha = 4\hat\rho^2/((1-\hat\rho)^2(1+\hat\rho)^2)$ and $\hat\rho$ the lag-1
autocorrelation of $u$ clipped to $[0, 0.97]$ (Andrews 1991, Newey & West 1994). Per window
the lag is $\hat\delta = -\sum j_i r_i/\sum j_i^2$ with SE $\sqrt{\widehat{\mathrm{Var}}}/\sum j_i^2$,
where $r_i$ are the residuals and $j_i$ their derivatives (an14 §3). Clock offset and drift
come from a weighted least-squares line of the window lags on time with weights
$1/\mathrm{SE}^2$ (no rescaling). With at least 3 windows the delete-one-window jackknife SE
of the drift, $\sqrt{\frac{K-1}{K}\sum_w(\hat b_{(-w)} - \bar b)^2}$ over $K$ windows, is
reported too.

### 17.5 The n = 2 rule

Every systems-study result is reported per participant (T1, T2) plus their mean as a
descriptive summary ("mean (T1, T2)", per-participant values EV8). No interval, test or
equivalence verdict is given on the mean, frames or cycles of the two participants are never
pooled into one bootstrap or RMS, and where the mean is quoted, the worse participant is
stated with it. Participant is a fixed factor. One exception is the jaw-IMU lever arm (IMU
lever arm VD15), one physical constant estimated from both sessions.

## Thresholds and exclusions

Every rule that drops, masks or flags data, with its neighbouring thresholds (threshold
sensitivity, D29, fixed and never tuned). **F** flags and keeps the data, **R** removes it from
that analysis. "As coded" is the comparison as the code applies it. "Plan" is a section of
`experiments/dataset_study/analysis_plan.md` before the amendments, "none" means not in the
plan. The column *n* is a record, counted read-only on 2026-10-29 on the store frozen then
(`r9` as frozen on 2026-10-29, 14 participants, 13 with jaw-IMU data). Current counts are in the pinned stores
(`stats_timing.timing_usability`, the stage `coverage` tables). The start gate (301 of 472),
the burst criterion (28 of 472), the pooled-minimum exclusions (run r17a) and the 3 of 14
implausible condyles (run r17) were re-counted and are unchanged. The camera-free rows and
those of the order of muscle and motion events (an05 §3.3, fixed before any real-data run)
give the values of run r17a.

| Area | Rule | As coded | Plan / origin | Code, setting | F/R | n (record) | Neighbours |
|---|---|---|---|---|---|---|---|
| IMU | accuracy-0 samples | kept if `accuracy != 0` (quaternion and accelerometer separately), dropped before resampling | §3.3 "masked" | `imu/preprocess.py` (`load`) | R | 0 % (`qc.imu.acc0_frac`) | none |
| IMU | sample gap | NaN where the gap is `> gap_s` (0.05 s) | §3.3 "gaps > 50 ms" | `imu/preprocess.py`, `validation/fusion.py`, `stages.qc.imu.gap_s` | R | coverage 1.00 in every phase | none |
| IMU | quasi-static (tilt) | `\| \|a\| − g \| <= 0.05 g`, both IMUs | none (an04) | `jtsmm/imu/tilt.py`, `stages.imu.quasi_static_tol` | F (tilt only) | median share per task 0.68 to 0.87 | none |
| IMU | noise-limited bandwidth | `coh_band_hz < 2.0` Hz (contiguous 0.25 Hz bins from 0 Hz with bias-corrected C′ `>= 0.5`), True without coherence | movement bandwidth (D12), 0.5 only in an04 | `imu/analysis.py` (`MIN_COHERENT_BAND_HZ`, `COHERENCE_MIN`) | F, task leaves the bandwidth row | 32 of 78 rows (13 rest), 3 of 39 in the bandwidth tasks | < 1.5 Hz 2, < 3 Hz 13 of 39 |
| Optics | gap bridging | gaps `<= round(0.5 · fs)` frames bridged by SE(3) interpolation | §3.2 "≤ 0.5 s" | `kinematics/pose_chain.py`, `signals.kinematics.max_gap_s` | F | lock ≥ 0.93 in every phase | none |
| Optics | optical quality | `lock_frac` reported only | §3.2 | `qc/report.py` | report | none | none |
| Optics | systems reference gate | HP/MP marker missing or gap-filled, `dev_max_mm > 0.5`, `resid_max_mm > 1.0` | reference-quality gate of the validation plan | `validation/quality.py` | R, both reported | systems study | planned neighbour does not exist |
| EMG | low-frequency rule | 1–20 Hz RMS `> 10 ×` rest **and** `> 3 ×` in-band envelope, channel flag `mask_lowfreq_frac > 0.10` | §3.1, low-frequency artifact rule, flag since D14 | `emg/artifacts.py`, `signals.emg.mask.lf_*`, `stages.qc.usability.lowfreq_flag_frac` | F | 21 of 84 channels | run `lowfreq_mask` |
| EMG | envelope artifact | `env > 3 ×` own MVC/RVC p95 (off for a task reference) | §3.1 | `signals.emg.mask.env_factor` | R (dilated 0.1 s) | 0 % | none |
| EMG | rest usability | `rest_rms_uv > 20` µV, rest family separate | §3.1 | `stages.qc.usability.rest_noise_uv` | F | 2 of 84 | none |
| EMG | SNR | usable if `snr_db >= 6` dB | §3.1 | `stages.qc.usability.snr_min_db` | R (shape, amplitude) | 0 of 84 | none |
| EMG | reference masking | usable if `ref_mask_frac_effort <= 0.10` (envelope ≥ 25 % of p95) | §3.1, amplitude usability (D9) | `stages.qc.usability.ref_mask_max` | R (amplitude) | 0 of 84 | none |
| EMG | channel-cycle masking | `mask_frac > 0.10` → NaN | §3.1 | `stages.emg.cycle_mask_max` | R | 0 of 1524 | none |
| Timing | burst | usable if `burst_db >= 6.0` dB (50-ms peak envelope in the window over the rest median 150-ms envelope) | §3.1 | `timing/lead.py`, `stages.timing.burst_min_db` | R (row kept) | 28 of 472 TKEO opener channel-cycles | `burst_3db`, `burst_10db` |
| Timing | window finite | finite share of the window `> 0.9` | none | `stages.timing.min_finite_share` (the changepoint check keeps the literal, `timing/c2e.py`) | R | 14 (first), 26 (drive) of 472 | none |
| Timing | active at window start | median detector signal over the first 50 ms `> threshold` (rest under first / drive, first 0.3 s of the window under drive_taskbase) | none, in the code before any lead result | `timing/lead.py`, `stages.timing.k_sd` | R | 301 of 472 (first, drive), 0 (drive_taskbase) | `onset_ksd_5` (post hoc) |
| Timing | pooled minimum | `n_use >= 3` usable channel-cycles, also `n_null_usable >= 3` for the shift null | pooled opener channel-cycles | `stats/cohort_misc.py`, `stages.stats_timing.min_cycles` | R, counted | open-close / chewing excluded, first 4 / 4, drive 5 / 5, drive_taskbase 0 / 2 of 13 | `d15_min_cycles_2`, `_5` |
| EMG | relevance | active if task p95 `>= max(rest mean + 3 SD, 5 %)` | activity rule (D19), VD11, EV11 | `emg/relevance.py`, `stages.emg_relevance` | F | 50 of 420 cells inactive | none |
| Kinematics | cycle validity (`ok`) | untracked `> 0.1`, duration `< 0.4` s, phase edge, or `\|start − end\| > 0.2 ×` (peak − lower end) | cycle selection, an02 | `kinematics/cycles.py`, `stages.kinematics.cycles` | F, left out | 35 of 698 cycles | none |
| Kinematics | condyle plausibility | depth `>= 40` mm, `min(dist) >= 70` mm, `min(height) >= 5` mm | 70 mm plan, 5 mm condyle height check, 40 mm condyle depth check | `signals.kinematics.min_condyle_*` | F (all and plausible) | 3 of 14 (s02 shallow, s03 close, s11 low) | 30 mm 3, 50 mm 5 of 14 |
| Decoding | guard 0.35 s | blocked CV drops training windows within 0.35 s, few-shot and online score windows `> 0.35` s after calibration | blocked within-subject folds (D4) | `ml/protocols/folds.py`, `stages.ml_online.calibration.guard_s` | R | not stored | none |
| Decoding | label smoothing | enter `> 0.20 ×` the phase's p95 speed, leave `< 0.10 ×`, merge `< 0.10` s | none (an05) | `labels/auto_labels.py`, `stages.labels` | relabels | none | run `labels_p95` |
| Decoding | online smoothing | enter with `>= 2`, hold with `>= 1` of the last 3 windows | decoding in simulated real time | `stages.ml_online.smoothing` | relabels | none | none |
| Decoding | untracked labels | non-finite incisor → −1, windows with label `< 0` dropped | none | `ml/core/dataset.py` | R | 1 of 23 754 windows | none |
| Decoding | masked windows | any channel masked `> 0.2`, or non-finite features | none | `stages.ml_windows.window.max_masked` | R | 1999 of 23 754 non-finite | none |
| Camera-free | rest-pose detector | θ `<=` rest P90 + 1°, angular speed `< 5` °/s, for `>= 0.3` s | synthetic gate of the camera-free study | `stages.camerafree.closed` | F (anchors) | precision 0.125 (r17a) | none |
| Camera-free | heading identifiability | no relative heading fit when the head-tilt range is `< 10°` | an04 §7 | `PSI_MIN_TILT_RANGE_DEG` | F | none | none |
| Camera-free | task model | class with `< 2 s` of free motion not fitted | fixed before computing | `imu/stage_camerafree.py` | R (class) | every class fitted (r17a) | none |
| Order of events | usable per participant | test if `n_usable >= 5`, 3 to 4 flagged | fixed before computing | `stages.timing.c2e.min_usable`, `flag_usable` | R, counted | primary 12 + 1 flagged, open-close 12 + 0, chewing 7 + 4 (r17a) | none |
| Order of events | mixture locked share | μ NaN if π `< 0.1` or fewer than 5 leads | fixed before computing | `stages.timing.c2e.mixture.pi_min` | R (μ) | 2 and 1 of 13 (r17a) | none |
| Order of events | changepoint usable | change `>= 50` ms from both edges, variance ratio `>= burst_min_db`, finite share `> 0.9` | fixed before computing | `timing/changepoint.py`, `cp_min_seg_s` | R (row) | 316 of 944 (r17a) | burst variants |
| Order of events | window inside the phase | window [t − 0.6 s, t + 0.4 s] must stay in the phase | fixed before computing | `timing/c2e.py` (`inside`) | R | not stored | none |
| Systems | cycle return | `\|start − end\| > 0.2 ×` amplitude, in `ref_agreement` and `ref_emg` | validation plan, cycle-return fraction (EV10) | `validation/agreement.py` (`return_frac`) | F, left out | no comparison cycle dropped | none |

**Consistency.** The inventory of 2026-10-29 compared number, unit and direction of each rule
in code, settings, plan and captions. It found 16 mismatches, all in the wording of the text,
corrected by the wording corrections of the dataset change log and by the cycle-return
fraction and EMG relevance parameters of the validation change log. One made the 50 ms IMU gap
one parameter (no value change), one dropped the planned neighbour of the reference gate.

**Largest exclusion.** The active-at-start gate under `first` and `drive` (run r17a, 301 of
472 TKEO opener channel-cycles, 59 % in open-close and 70 % in chewing, disclosed with the
latency of the mechanical onset). It practically never fires under `drive_taskbase`, and the
threshold-free changepoint onsets recover these channel-cycles as a detector sensitivity.

**Without a stated rationale.** Accuracy-0, the 50 ms gap, the quasi-static tolerance,
bridging, the 6 dB value, cycle masking, window finite, active-at-start, the pooled minimum of
3, the cycle rules, the guard, label smoothing, the untracked and masked-window rules, the 0.5
coherence threshold and the 1.0 mm part of the reference gate.

## References

Standard methods named above. Andrews DWK (1991) Econometrica 59:817–858. · Berger RL (1982)
Technometrics 24:295–300. · Berger RL, Hsu JC (1996) Stat Sci 11:283–319. · Bland JM, Altman
DG (1986) Lancet 327:307–310, (1999) Stat Methods Med Res 8:135–160, (2007) J Biopharm Stat
17:571–582. · Cohen J (1960) Educ Psychol Meas 20:37–46. · David HA, Nagaraja HN (2003) Order
Statistics, 3rd ed., Wiley. · Davison AC, Hinkley DV (1997) Bootstrap Methods and their
Application, CUP. · Dmitrienko A, Offen WW, Westfall PH (2003) Stat Med 22:2387–2400. ·
Donner A, Zou GY (2012) Stat Methods Med Res 21:347–359. · Efron B (1987) J Am Stat Assoc
82:171–185. · Efron B, Tibshirani RJ (1993) An Introduction to the Bootstrap, Chapman & Hall.
· Friedman M (1937) J Am Stat Assoc 32:675–701. · Harrell FE, Davis CE (1982) Biometrika
69:635–640. · Hedges LV (1981) J Educ Stat 6:107–128. · Hodges JL, Lehmann EL (1963) Ann Math
Stat 34:598–611. · Hollander M, Wolfe DA, Chicken E (2014) Nonparametric Statistical Methods,
3rd ed., Wiley. · Holm S (1979) Scand J Stat 6:65–70. · Kadaba MP et al. (1989) J Orthop Res
7:849–860. · Künsch HR (1989) Ann Stat 17:1217–1241. · Laird NM, Ware JH (1982) Biometrics
38:963–974. · Lin LI (1989) Biometrics 45:255–268. · McGraw KO, Wong SP (1996) Psychol Methods
1:30–46. · Newey WK, West KD (1987) Econometrica 55:703–708, (1994) Rev Econ Stud 61:631–653.
· Nichols TE, Holmes AP (2002) Hum Brain Mapp 15:1–25. · Pataky TC (2012) Comput Methods
Biomech Biomed Engin 15:295–301. · Pataky TC, Vanrenterghem J, Robinson MA (2015) J Biomech
48:1277–1285. · Phipson B, Smyth GK (2010) Stat Appl Genet Mol Biol 9:39. · Rosenthal R (1991)
Meta-Analytic Procedures for Social Research, Sage. · Schuirmann DJ (1987) J Pharmacokinet
Biopharm 15:657–680. · Sen PK (1968) J Am Stat Assoc 63:1379–1389. · Shrout PE, Fleiss JL
(1979) Psychol Bull 86:420–428. · Simonsohn U, Simmons JP, Nelson LD (2020) Nat Hum Behav
4:1208–1214. · Weir JP (2005) J Strength Cond Res 19:231–240. · Westfall PH, Krishen A (2001)
J Stat Plan Inference 99:25–40. · Wilcoxon F (1945) Biometrics Bull 1:80–83. · Zou GY (2013)
Stat Methods Med Res 22:630–642.

## See also

- [Analysis README and glossary of codes](README.md#glossary-of-codes)
- [Seed inventory](j33_b7_seed_inventory.md): every declared seed and which results it feeds
- [an06](an06_uncertainty_and_validation.md): noise nulls of the fixed hinge
- [an05](an05_timing_and_onsets.md): leads, shift null, order of muscle and motion events, decoding
- [an14](an14_system_validation.md): systems study
- [Analysis plan](../../experiments/dataset_study/analysis_plan.md) §5 and the
  [dataset-study change log](../../experiments/dataset_study/change_log.md)

<!-- docs-reviewed: 2026-12-17 -->
