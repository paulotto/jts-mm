<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# an07 — Statistics

This page explains every statistical method of the analysis. For each one it gives the question, the
idea, the formula and the limits. Each participant counts as one observation. Most cohort results are
a median with a 95 % bootstrap interval, tested with a signed-rank test.

## At a glance

| Question | Section |
|---|---|
| Who is in the reported results? | [Reporting population](#reporting-population) |
| Which tests belong together? | [Families and multiplicity](#families-and-multiplicity) |
| How sure is a mean or a median? | §1 |
| Is an effect more than chance? | §2 to §4 |
| Which values should a device be designed for? | §13 |
| How well do two systems agree? | §9 and §17 |
| Which data are dropped or flagged? | [Thresholds and exclusions](#thresholds-and-exclusions) |

**Conventions.** Every statistic uses finite values only, and $n$ counts them. Standard deviations
divide by $n-1$. The level is $\alpha=0.05$, two-sided unless stated. $\Phi$ is the normal distribution
function and $z_q$ its $q$-quantile. $Q_q$ is a sample quantile with linear interpolation.

## Reporting population

The dataset papers report 13 adults (D35). Fourteen people were analysed, and one of them was
recorded outside the protocol.

- **Analysis of record.** It keeps all 14 participants. No paper item reads it.
- **Paper store.** The variant `reporting_population` recomputes every cohort statistic with the 13 adults.
  Every sensitivity run that a paper quotes starts from it.

## Evaluation stance

- **Decisions come first.** Each criterion is fixed before the real data are analysed. A near miss in a
  simulated check is repeated with more simulations, not with another method.
- **Intervals decide, not digits.** A median whose interval includes the bound is "compatible" or
  "inconclusive", not passed or failed.

## Families and multiplicity

A family is a group of tests that supports one claim. The more tests a family has, the more likely
one of them looks positive by chance. The p values are therefore adjusted within each family (§4).

| Family | Tests | Adjustment |
|---|---|---|
| Fixed hinge (C1), pre-specified | participants above their noise null (§14) | none, one rule |
| Lead of muscle activity over motion (C2), confirmatory | two onset rules in two tasks (§7) | Holm over 4 |
| Lead against the shift null | the same leads minus chance | Holm, same families |
| Other leads, exploratory | all other tested rows | Holm per metric |
| Order of muscle and motion events, post hoc | one primary, two secondary hypotheses (§4.2) | gatekeeping |
| Closer release | anticipation against chance (§7) | none |
| Waveforms, confirmatory | two comparisons (§10) | Holm over 2 |
| Decoding | sensor inputs, calibration amounts (§6) | Holm each |
| Camera-free tracking | steps of each family (§15) | Holm each |
| Electrode impedance | associations (§16.1) | Holm in 2 groups |

## 1. Descriptives and bootstrap intervals

### 1.1 Summary of a cohort

Every summary gives $n$, mean, standard deviation, median, quartiles and range. It adds a 95 % interval
of the mean (reference values, EMG indices) or the median (all other results). The interval needs at
least 4 values that are not all equal.

### 1.2 BCa interval

How much would the result change with another group of participants? The bootstrap answers this by
drawing new groups from the measured one, with repetition, and computing the result for each. The
spread of these results gives the interval. The bias-corrected and accelerated (BCa) version also
corrects for bias and skew.

With $\hat\theta$ the result, $\hat\theta^\ast_b$ the result of resample $b=1,\dots,B$ and
$\hat\theta_{(-i)}$ the result without participant $i$ (mean $\bar\theta_{(\cdot)}$), the bias
correction and the acceleration are

```math
\hat z_0 = \Phi^{-1}\!\left(\frac{\#\{b:\hat\theta^*_b < \hat\theta\} + \#\{b:\hat\theta^*_b \le \hat\theta\}}{2B}\right),\qquad
\hat a = \frac{\sum_i \left(\bar\theta_{(\cdot)} - \hat\theta_{(-i)}\right)^3}
              {6\left[\sum_i \left(\bar\theta_{(\cdot)} - \hat\theta_{(-i)}\right)^2\right]^{3/2}} .
```

The interval ends are the quantiles $Q_{\alpha_1}$ and $Q_{\alpha_2}$ of the resampled results, with

```math
\alpha_{1,2} = \Phi\!\left(\hat z_0 + \frac{\hat z_0 + z}{1 - \hat a(\hat z_0 + z)}\right),\qquad
z = z_{0.025}\ \text{and}\ z_{0.975} .
```

**Mean.** 4000 random resamples with the study seed.

**Median.** The exact bootstrap distribution, without random numbers. The median of a resample is one
sample value, or the mean of two for even $n$. For odd $n$ and $k=(n+1)/2$, its probabilities follow
from binomial counts:

```math
P(\tilde x^* \le u) = P\big(\mathrm{Bin}(n, F(u)) \ge k\big)
```

$F(u)$ is the share of sample values up to $u$. For even $n$ the two middle values are enumerated
together.

**Limits.** The participants must be a fair sample of the population. With 13 of them the interval of a
median moves in steps from one participant's value to the next, so a result near a bound needs caution.
Where the BCa interval is undefined, the percentile interval $[Q_{0.025}, Q_{0.975}]$ is used, and the
column `ci_percentile` marks the row.

### 1.3 Other bootstraps

What is resampled must match what varies independently. Cycles of one participant resemble each other,
so whole participants or blocks are drawn. All these intervals are 95 % percentile intervals.

| Resampled unit | Resamples | Used for |
|---|---|---|
| each group separately | 4000 | Hedges *g* (§5) |
| participants with all their cycles or channels | 2000 | agreement (§9), impedance (§16.1) |
| cycles of one participant | 2000 | cycles needed (§11), systems agreement (§17) |
| blocks of 2 successive cycles | 2000 | systems bias, sensitivity (§17.1) |
| 1-s blocks of frames | 1000 | frame differences between systems |
| openings with shifted landmarks | 100 | observed hinge residual ([an06](an06_uncertainty_and_validation.md)) |

## 2. Signed-rank tests and the Hodges–Lehmann estimate

### 2.1 Wilcoxon signed-rank test

Do the participants share a direction, for example a lead above 0? The test ranks the values by size,
ignoring the sign, and adds the ranks of the positive ones. If only chance were at work, positive and
negative ranks would balance. The test needs no normal distribution, which suits small groups.

The statistic $T^+$ is the sum of the ranks of $\lvert d_i\rvert$ over the positive differences $d_i$.
Zeros are dropped, which leaves $n'$ values. A margin is tested by subtracting it first.

- **No ties and no zeros.** The p value is exact, from all $2^{n'}$ sign patterns.
- **Ties or zeros, lead and decoding tests.** Up to 13 values the p value comes from all sign
  patterns, above that from the normal approximation.
- **Ties or zeros, other tests.** They use the normal approximation, with $t_g$ the size of tie
  group $g$ and no continuity correction:

```math
z = \frac{T^+ - n'(n'+1)/4}{\sqrt{\dfrac{n'(n'+1)(2n'+1)}{24} - \dfrac{\sum_g (t_g^3 - t_g)}{48}}}
```

**Limits.** The participants must be independent, and the differences symmetric if there is no effect. A
small group can miss a real effect. Lead, decoding and event order need 5 participants, impedance needs 6.

### 2.2 Effect size

The p value does not say how large an effect is. The effect size $r=z/\sqrt{n'}$, with $z$ from §2.1,
lies between −1 and 1 and is positive when the values lie above 0.

### 2.3 Hodges–Lehmann estimate

How large is the difference that the signed-rank test found? The estimate takes the mean of every pair
of participant differences and reports the median of these means. The camera-free contrasts use it.

```math
\hat\Delta_{\mathrm{HL}} = \mathrm{median}\left\{\frac{d_i + d_j}{2} : 1 \le i \le j \le n\right\}
```

The interval contains every value that the exact test would not reject. With
$W_{(1)} \le \dots \le W_{(M)}$ the sorted pairwise means and $c$ the largest value with
$P(T^+ \le c) \le 0.025$, it is

```math
\left[W_{(c+1)},\ W_{(M-c)}\right],\qquad M = n(n+1)/2 .
```

It covers at least 95 % and exists from $n=6$ on.

## 3. Monte Carlo and permutation p values

### 3.1 Monte Carlo p value

What if no formula describes the result of pure chance? Then chance is simulated many times, for
example as a perfect hinge plus noise. The p value is the share of simulations that look at least as
extreme as the data. The data count as one more simulation, so p is never 0.

With $T^\ast_b$ the simulated and $T_{\text{obs}}$ the observed statistic,

```math
p = \frac{1 + \#\{b : T^*_b \ge T_{\text{obs}}\}}{N + 1} .
```

The smallest possible value is $1/(N+1)$. The p value is only as good as the simulation behind it.

There are 1000 draws for the hinge ([an06](an06_uncertainty_and_validation.md)), 200 for the order of events
([an05](an05_timing_and_onsets.md)) and 100 for decoding, where the labels are shifted in time.

### 3.2 Sign-flip permutation test

This is the second test of the lead against its chance level. If there were no effect, each difference
could as well have the opposite sign. The test flips the signs at random 10 000 times and asks how often
the mean difference is as large as the observed one. The p value has the form of §3.1. It is one-sided
and needs 5 participants.

## 4. Multiplicity

### 4.1 Holm

How can several tests be read together without false alarms? Holm's method multiplies the smallest p value
by the number of tests, the next one by one less, and so on. It keeps the chance of any false positive in the
family at 5 %, whatever the dependence of the tests.

With $m$ finite p values in ascending order,

```math
\tilde p_{(j)} = \max_{l \le j}\ \min\left\{1,\ (m - l + 1)\,p_{(l)}\right\} .
```

Missing p values stay missing and are not counted. The price is that weak effects are missed more often.

### 4.2 Intersection-union test and gatekeeping

These methods serve the order of muscle and motion events ([an05](an05_timing_and_onsets.md) §3.3).

**Intersection-union test.** Some hypotheses hold only if every part holds. The primary one says that the
closer onsets are locked to closing and also lie before it. A chain is as strong as its weakest link, so the p
value is the largest p value of the parts. It needs no further adjustment.

**Serial gatekeeping.** The two secondary hypotheses are tested only if the primary one is rejected. They are
then Holm-adjusted. Supporting rows are adjusted within their block and carry no claim.

**Decision.** The result reads "shown (post hoc)" only if all of these hold.

1. The primary hypothesis is rejected.
2. The lower interval end of the median location exceeds the bias margin of 17 ms.
3. No supporting row vetoes, which means an interval entirely below 0.
4. The checks on synthetic data have passed.

### 4.3 Log-ratio and location tests

Is a value larger than its own reference, for example the residual than the noise? The signed-rank test is applied to
$\log(\text{observed}/\text{reference})$, because doubling and halving count the same on the log scale. A location
test applies it to $x_i-\delta$ with a margin $\delta$.

## 5. Effect sizes (exploratory)

These measures describe the reference values and support no claim.

**Sex difference.** Hedges *g* gives the difference of two group means in units of their common standard
deviation $s_p$. The first factor corrects for small groups. A value of 1 means that the means (female minus
male) lie one standard deviation apart.

```math
g = \left(1 - \frac{3}{4(n_F + n_M) - 9}\right)\frac{\bar x_F - \bar x_M}{s_p},\qquad
s_p = \sqrt{\frac{(n_F - 1)s_F^2 + (n_M - 1)s_M^2}{n_F + n_M - 2}}
```

**Age.** Spearman's rank correlation shows whether a value rises or falls with age. It is also used for
decoding accuracy.

**Influence.** The change of the cohort mean when one of the three older participants is left out.

## 6. Models

**Linear mixed model.** How does muscle activity depend on the task and the muscle? Some people have higher
values in every task. The model gives each participant their own base level $u_i$, so that task and muscle effects
are compared within people. For activation $y$, participant $i$, task $j$ and muscle $k$,

```math
\log y_{ijk} = \beta_0 + \tau_j + \gamma_k + (\tau\gamma)_{jk} + u_i + \varepsilon_{ijk},\qquad
u_i \sim \mathcal N(0, \sigma_u^2),\ \varepsilon_{ijk} \sim \mathcal N(0, \sigma^2) .
```

$\tau$ and $\gamma$ are the effects of task and muscle, $\tau\gamma$ their interaction and $\varepsilon$ the
remaining scatter. On the log scale an effect is a factor. Activation is floored at 0.1 %. The fit uses
restricted maximum likelihood and Wald tests, needs 5 participants and leaves out rest. If no optimizer gives a
usable fit, the table says `not converged`.

**Decoding.** Which sensors predict the movement best? A Friedman test ranks the inputs within each participant
and asks whether any input differs. Two-sided signed-rank tests then compare EMG + IMU with each other input. The
few-shot test compares EMG + IMU with IMU alone per calibration amount.

## 7. Timing families of the lead

Does the muscle start before the jaw moves? The lead is the time from muscle onset to motion onset
([an05](an05_timing_and_onsets.md) §3). A search window that reaches further back than forward finds a positive
lead even in random data. The lead is therefore also tested against this chance level, the shift null.

- **Participant value.** The median lead over all usable cycles of all opener channels (D15). A participant
  needs at least 3 of them.
- **Test.** One-sided signed-rank test for a lead above 0. The confirmatory rows use the `tkeo` detector with the
  onset rules `first` and `drive` in open-close and chewing.
- **Shift null.** A second test subtracts the chance lead (D23). It does not replace the test against 0.
- **Verdict.** The lead is **not confirmed**, because both onset rules would have to agree.
- **Closer release.** Its anticipation is compared with chance in a two-sided signed-rank test. Only
  the detection rate above chance carries a statement.

## 8. Reliability

Would the same person give the same value again? The intraclass correlation (ICC) compares the differences
between people with the scatter within a person. It is 1 when repeated cycles agree perfectly. The standard error
of measurement (SEM) gives the scatter in the unit of the value. The minimal detectable change
($\mathrm{MDC}_{95}$) is the smallest change that is more than this scatter.

```math
\mathrm{ICC}(3,1) = \frac{MS_R - MS_E}{MS_R + (k-1)MS_E},\qquad
\mathrm{SEM} = s\sqrt{1 - \mathrm{ICC}},\qquad
\mathrm{MDC}_{95} = 1.96\sqrt2\,\mathrm{SEM}
```

$MS_R$ is the mean square between participants, $MS_E$ the residual mean square and $s$ the standard deviation of
all values. The first $k=8$ valid cycles count, for opening, opening angle, opening velocity, protrusion and
laterotrusion per side. Participants with fewer cycles are left out, and at least 3 must remain.

**Limits.** The ICC is low when all people are alike, even if the measurement is precise. It describes one
session.

## 9. Bland–Altman limits of agreement (dataset)

How far may two methods differ in a single cycle? The bias is their mean difference. The limits enclose about
95 % of the differences. Cycles of one participant resemble each other, so the limits combine the variance within
and between participants (D7). Treating all cycles as independent would make the limits too narrow.

Participant $i$ of $k$ has $m_i$ differences $d_{ij}$ with mean $\bar d_i$. $N$ is the number of all
cycles and $\bar d$ their mean, the bias.

```math
MS_B = \frac{\sum_i m_i(\bar d_i - \bar d)^2}{k-1},\qquad
MS_W = \frac{\sum_i\sum_j (d_{ij} - \bar d_i)^2}{N-k},\qquad
D = \frac{N^2 - \sum_i m_i^2}{(k-1)N}
```

```math
\hat\sigma_B^2 = \max\!\left(\frac{MS_B - MS_W}{D},\ 0\right),\qquad
s = \sqrt{\hat\sigma_B^2 + MS_W},\qquad
\text{limits} = \bar d \pm 1.96\,s
```

Intervals of the bias, the limits and the proportional bias come from resampled participants (§1.3). The
proportional bias is the slope of the difference on the mean of both methods. It shows whether the error grows
with the size of the movement.

**Largest absolute limit.** This is the difference that a user must expect:

```math
\theta = \lvert\bar d\rvert + 1.96\,s
```

Its interval uses the MOVER method (method of variance estimates recovery). The idea is to build the interval of a
sum from the intervals of its parts, here $[l_\mu, u_\mu]$ of $\lvert\bar d\rvert$ and $[l_s, u_s]$ of $s$:

```math
\theta_L = \theta - \sqrt{(\lvert\bar d\rvert - l_\mu)^2 + 1.96^2(s - l_s)^2},\qquad
\theta_U = \theta + \sqrt{(u_\mu - \lvert\bar d\rvert)^2 + 1.96^2(u_s - s)^2}
```

The bias has a *t* interval with $k-1$ degrees of freedom and the standard error
$\sqrt{\hat\sigma_B^2\sum_i m_i^2/N^2 + MS_W/N}$. $l_\mu$ and $u_\mu$ are the smaller and the larger
absolute value of its ends, and $l_\mu=0$ if the interval contains 0.

The variance splits into $c_1=MS_B/D$ and $c_2=(1-1/D)MS_W$ with $\nu_1=k-1$ and $\nu_2=N-k$ degrees of freedom:

```math
[l_r, u_r] = \left[\frac{c_r\nu_r}{\chi^2_{0.975,\nu_r}},\ \frac{c_r\nu_r}{\chi^2_{0.025,\nu_r}}\right],\qquad
l_s^2 = s^2 - \sqrt{\textstyle\sum_r (c_r - l_r)^2},\qquad
u_s^2 = s^2 + \sqrt{\textstyle\sum_r (u_r - c_r)^2}
```

A negative $l_s^2$ is set to 0. If $\hat\sigma_B^2=0$, only $MS_W$ is used. The bootstrap interval is kept as a
sensitivity, because it is too narrow with few participants. In a simulation with 13 participants it covered 85 %
and MOVER 97 %.

<a id="10-waveforms-spm1d-04-statswaveformspy-statscohort_emgpyspm_tests"></a>

## 10. Waveforms

**Statistical parametric mapping (SPM).** Where in the cycle do two curves differ? Separate tests at
all 101 points would raise false alarms. Adjusting for 101 independent tests would be too strict, because
neighbouring points resemble each other. SPM computes the *t* value at each point and uses one threshold for the
whole curve. The smoother the curves, the lower this threshold.

For $n$ participants with the mean difference $\bar d(q)$ and its standard deviation $s_d(q)$ at point $q$,

```math
t(q) = \frac{\bar d(q)}{s_d(q)/\sqrt n},\qquad P\big(\max_q t(q) > t^*\big) = \alpha/2 .
```

The curves differ where $\lvert t(q)\rvert$ passes the threshold $t^\ast$. Each such stretch, a cluster, gets a p
value. A missing cluster does not prove that the curves are equal.

Two tests are confirmatory. Each uses one mean curve per participant and needs 5 participants. Holm is applied to
the smallest cluster p values, and a test without a cluster counts as $p=1$. Cycles with a missing point are left out.

1. Left against right masseter in chewing, in percent of the largest activity recorded (D11).
2. Openers against closers in open-close, each curve divided by its maximum.

| Other analysis | What it answers |
|---|---|
| One-way ANOVA across participants | where in the cycle people differ (descriptive) |
| Permutation test in one participant | left against right masseter, from 6 cycles, up to 1000 sign flips |
| Spectral SPM | the same along the frequency axis (exploratory) |
| Welch SPM | two sessions in the systems study |
| Variance ratio | variance between people over variance within, per point |

**Coefficient of multiple correlation (CMC).** How similar are several curves in shape and level? The CMC compares
the scatter around the mean curve with the scatter around the grand mean. It is 1 for identical curves. For $m$
curves of $n$ points, with $\bar Y_q$ the mean at point $q$ and $\bar Y$ the grand mean,

```math
\mathrm{CMC} = \sqrt{1 - \frac{\sum_j\sum_q (Y_{jq} - \bar Y_q)^2 / \big(n(m-1)\big)}
                           {\sum_j\sum_q (Y_{jq} - \bar Y)^2 / (mn - 1)}} .
```

It is undefined when the curves differ from each other more than they vary over the cycle.

## 11. Variability and data-collection requirements

**Specification curve.** How much does a result depend on processing choices? The analysis is repeated with every
reasonable choice. The range of the cohort means $\mu_v$ over the variants $v$ is then compared with the standard
deviation between participants in the primary variant:

```math
\text{relative spread} = \frac{\max_v \mu_v - \min_v \mu_v}{s_{\text{primary}}}
```

Above 1, the choice of method moves the result by more than one standard deviation between people. The curve covers
mouth opening, EMG activation and the lead. The lead has 36 variants (3 detectors, 4 motion signals, 3 onset rules).

**Cycles needed.** How many cycles must be recorded for a stable mean? The answer is the smallest number for which
half the width of the bootstrap interval is at most half the $\mathrm{MDC}_{95}$ of §8. It needs 4 cycles and never
extrapolates beyond the recorded ones.

**Differences between the recordings.** The movements were self-paced, so participants differ in the length of
each phase and in the number and speed of the cycles. The table `variability.protocol` lists the minimum, median
and maximum of these values over the participants. It also holds the largest share of a reference contraction that
the artifact mask removed. For participant s02 a second day was recorded. The variant `s02_day2` repeats the
analysis with that day in place of the first.

## 12. Literature norms

Does a participant move like the people in published studies? Each value $x$ is compared with the published mean
for the participant's sex, or with the pooled mean if there is none. The score
$z=(x-\mu_{\text{ref}})/\sigma_{\text{ref}}$ gives the distance in published standard deviations. The sources are in
`norms/norms.yaml`.

## 13. Derived requirements

Which range must a device allow so that it fits 95 % of its users? The design value is the 95th percentile across
participants (E31). With 13 participants the sample percentile lies between the two largest ones, so it is uncertain. The table
therefore gives a careful estimate, a lower bound and the largest participant.

| Column | Meaning |
|---|---|
| `value` | Harrell–Davis estimate of the 95th percentile |
| `ci_lo` | exact lower 95 % bound, one-sided |
| `ci_hi` | empty, no finite upper bound at this sample size |
| `sample_max` | largest participant |

**Harrell–Davis estimate.** It is a weighted mean of all sorted values $X_{(i)}$, with the most weight near the
percentile. This is steadier than reading off one or two values. $I_x(a,b)$ is the regularized incomplete beta
function and $p=0.95$:

```math
\hat Q_p = \sum_{i=1}^n w_i X_{(i)},\qquad
w_i = I_{i/n}(a, b) - I_{(i-1)/n}(a, b),\quad a = p(n+1),\ b = (1-p)(n+1)
```

**Lower bound.** It is the sorted value $X_{(k)}$ with the largest $k$ for which
$P(\mathrm{Bin}(n,0.95)\ge k)\ge0.95$. For 13 participants this is value 11<!-- \numReqLowerOrder -->, with a
confidence of 0.975. It assumes no distribution.

**No upper bound.** The largest of 13 participants exceeds the population percentile only with probability
0.49<!-- \numReqMaxAboveConf -->. A finite bound needs at least 59<!-- \numReqUpperMinN --> participants. The
maximum exceeds the 80th percentile of the population with confidence 0.945<!-- \numReqMaxConf -->.

> [!NOTE]
> Workspace values are lower bounds. The participants opened at their own pace, and no maximal opening
> was recorded.

Misalignment, leads, release and IMU angle error are not design ranges. They are cohort medians with BCa
intervals. The IMU opening row is the largest absolute limit of agreement (§9).

**Evidence.** Every row carries its level in the column `evidence`.

| Level | Rows |
|---|---|
| `confirmatory` | best-fit hinge misalignment |
| `primary` | IMU opening, generic model |
| `descriptive` | workspace, peak opening velocity, IMU angle error, IMU opening with own model |
| `not_confirmed`, `not_confirmed_posthoc_rule` | leads with the rule `first` and `drive` |
| `secondary_post_hoc` | hinge at the joint |
| `exploratory` | movement bandwidth, closer release, causal detection |
| `post_hoc`, `post_hoc_descriptive` | order of events, dynamic limits (X7) |

**Sample size of a future study (X8).** The largest of $n$ participants exceeds the population
$q$-quantile with probability $1-q^n$. The table lists $n$ from 13 to 30 for $q$ = 0.80 and 0.90.

## 14. Fixed hinge against the noise nulls

Does the jaw move like a hinge? Even a perfect hinge leaves a residual when it is measured with noise. The
primary result is therefore the number of participants whose residual exceeds the 99th percentile of a simulated
perfect hinge with their own noise. [an06](an06_uncertainty_and_validation.md) §3 explains the simulation and
gives all values.

For the cohort, the median ratio with its BCa interval and a one-sided signed-rank test of the log ratio (§4.3) are
added per null, without adjustment. The plan set no threshold for the count. The test against the
participant's own rest noise was added before it was computed (D24), and the JNER paper counts C1 as
confirmed when this test is significant. All results that rest on the palpated
condyles are repeated for participants with plausible condyle points.

## 15. Camera-free study

How well can the jaw be tracked without cameras? The study removes the cameras step by step and compares each step
with the optical jaw pose. The steps are explained in [an04](an04_imu_processing.md) §7. The participant value is the
median error over the scored tasks.

**Verdict.** The cohort interval $[L, U]$ and the median are compared with a bound, in this order:

1. *Within* if $U$ lies below the bound.
2. *Exceeds* if $L$ lies above the bound.
3. *Compatible* if the median lies below the bound, otherwise *inconclusive*.

| Error (13 adults) | Median [95 % interval] | Verdict |
|---|---|---|
| **Opening angle**, bound | 1.2°<!-- \numCfOpenBound --> | |
| In-take fit (`E1`) | 0.83°<!-- \numCfOpenEOne --> [0.57, 0.93]<!-- \numCfOpenEOneCI --> | within |
| Optical heading (`E2a`) | 0.78°<!-- \numCfOpenETwoA --> [0.74, 0.87]<!-- \numCfOpenETwoACI --> | within |
| Resets at rest poses (`E3b`, called `E3` in the stored tables) | 0.88°<!-- \numCfOpenEThreeB --> [0.77, 1.08]<!-- \numCfOpenEThreeBCI --> | within |
| **Incisor position**, bound | 2.0 mm<!-- \numCfIncBound --> | |
| Own model, open-close and chewing (primary) | 4.3 mm<!-- \numCfIncEFourOwnRot --> [3.4, 6.5]<!-- \numCfIncEFourOwnRotCI --> | exceeds |
| Own model (`E4own`) | 4.8 mm<!-- \numCfIncEFourOwn --> [3.6, 6.1]<!-- \numCfIncEFourOwnCI --> | exceeds |
| Generic model (`E4gen`) | 5.2 mm<!-- \numCfIncEFourGen --> [4.3, 6.3]<!-- \numCfIncEFourGenCI --> | exceeds |
| Condyle hinge (`E4hinge`) | 5.0 mm<!-- \numCfIncEFourHinge --> [4.5, 6.7]<!-- \numCfIncEFourHingeCI --> | exceeds |
| Accelerometers and own model (`E6`) | 4.3 mm<!-- \numCfIncESix --> [3.8, 5.9]<!-- \numCfIncESixCI --> | exceeds |

**Contrasts.** Steps are compared with the two-sided signed-rank test and the Hodges–Lehmann estimate.
Holm is applied within each family.

| Contrast | Estimate | Holm p |
|---|---|---|
| Resets minus optical heading | 0.15°<!-- \numCfConRotEThreeETwoA --> | 0.098<!-- \numCfConRotEThreeETwoAPHolm --> |
| Accelerometers minus own model | 329 mm<!-- \numCfConTransEFiveEFourOwn --> | 0.001<!-- \numCfConTransEFiveEFourOwnPHolm --> |
| Drift, resets minus optical heading | 2.67 °/min<!-- \numCfConDriftEThreeETwoA --> | 0.001<!-- \numCfConDriftEThreeETwoAPHolm --> |
| Task model minus own model | −0.08 mm<!-- \numCfOracleConTaskOwn --> | 1.000<!-- \numCfOracleConTaskOwnPHolm --> |

**Where the error comes from.** These analyses use optical data on purpose and are never camera-free results. The
translation model alone gives 2.5 mm<!-- \numCfOracleModel --> [1.9, 2.8]<!-- \numCfOracleModelCI -->, the rotation
alone 1.9 mm<!-- \numCfOracleRotation --> [1.5, 2.3]<!-- \numCfOracleRotationCI -->. A model per task gives
4.3 mm<!-- \numCfOracleTask --> [3.6, 5.9]<!-- \numCfOracleTaskCI -->.

**Drift** is the slope of a straight line through the opening error over time, per participant. The generic model is
trained on all other participants.

## 16. Other procedures

### 16.1 Rank association with fixed effects

Does the impedance check before the recording predict the noise at rest? Some people and some muscles have higher
values in both, which looks like a relation even if there is none. The method therefore compares channels within the
same participant and muscle. It works on ranks $r$, so single extreme values have little weight.

For channel $c$ with participant $p$ and muscle $m$, the result to read is the slope $\beta_1$:

```math
r(y)_c = \beta_0 + \beta_1\,r(x)_c + \gamma_{p(c)} + \eta_{m(c)} + e_c
```

It has a two-sided *t* test and needs 6 channels. The change between the first and second take uses the signed-rank
test on participant medians.

### 16.2 Order of muscle and motion events

These are the values per participant that §4.2 tests. The nulls are in
[an05](an05_timing_and_onsets.md) §3.3.

**Locking.** Does the muscle start at a steady time relative to the motion? If so, the leads scatter less than in
shifted data. The measure is the log ratio of the interquartile range of the leads to the median range of the shifted
surrogates. A negative value means locked.

**Location.** When does the locked activity start? Some detected onsets are random. The model splits the leads into a
locked part with centre $\mu$ and a random background, fitted by maximum likelihood:

```math
f(\ell) = \pi\,\mathrm{TN}(\ell;\mu,\sigma) + (1-\pi)\,f_{bg}(\ell)
```

TN is a normal distribution cut to the search window, with $\sigma$ from 5 to 150 ms. The background $f_{bg}$ is the
smoothed density of the surrogate leads (bandwidth 20 ms, 2 % uniform). A locked share $\pi$ below 0.1 or fewer than
5 leads give no location.

**Release slope.** When the motion comes later, does the muscle release come later too? The Theil–Sen slope is the median of
all pairwise slopes of EMG time on motion time, which makes it robust against outliers.

### 16.3 Cohen's kappa

Do two labellings of the same frames agree more than by chance? With $p_o$ the share of equal labels and $p_e$ the share
expected by chance,

```math
\kappa = \frac{p_o - p_e}{1 - p_e} .
```

A value of 1 is perfect agreement and 0 is chance level.

### 16.4 Coupling summary

How far do the condyles move forward per degree of opening? This post hoc description (X9) gives the
Theil–Sen slope from 5° to 15° per participant. The root mean square difference from the median curve of the other
participants shows what a generic model would miss. Both rest on the palpated condyle points.

## 17. Agreement statistics of the systems study

The study with Qualisys and Delsys compares both systems within each of two participants. Its design is
in [an14](an14_system_validation.md).

### 17.1 Within-participant Bland–Altman over cycles

How large is the mean difference between the systems in one person, and how sure is it? Successive cycles resemble each
other, so 20 cycles carry less information than 20 independent values. The interval uses an effective number of cycles
instead.

With $d_j$ the difference (JTS-MM minus reference) of cycle $j$ in time order and $\hat\rho_1$ the correlation of
successive differences, limited to 0 to 0.99,

```math
n_{\text{eff}} = n\,\frac{1 - \hat\rho_1}{1 + \hat\rho_1},\qquad
\bar d \pm t_{0.975,\ \max(n_{\text{eff}} - 1,\ 1)}\ \frac{s_d}{\sqrt{n_{\text{eff}}}} .
```

The limits of agreement are $\bar d\pm1.96\thinspace s_d$, with intervals from resampled cycles. At least 3 cycles are needed. Two
bootstraps of the bias are stored as sensitivities (§1.3).

### 17.2 Equivalence and the equivalence margin

Are the systems close enough for practice? A non-significant difference does not show that. Two systems are equivalent
only when the whole 95 % interval $[L, U]$ of the bias lies inside a fixed bound. This is stricter than the usual test
with a 90 % interval (Schuirmann 1987).

| Bound | Length | Angle |
|---|---|---|
| Metrology | 0.5 mm | 0.5° |
| Application | 2.0 mm | 1.2° |

The equivalence margin needs no bound. It is the smallest symmetric bound that contains the interval,
$\max(\lvert L\rvert,\lvert U\rvert)$. For waveforms it is the largest margin over all points.

### 17.3 Lin's CCC, ICC(A,1), Pearson r

Do both systems give the same values? Pearson's $r$ only asks whether they rise together and misses a constant offset.
The concordance correlation (CCC) and the intraclass correlation for absolute agreement drop when an offset exists. All
are 1 at best and need 3 cycles. They look poor when the cycles hardly vary.

Lin's CCC of the systems $a$ and $b$ uses variances and a covariance that divide by $n$:

```math
\rho_c = \frac{2 s_{ab}}{s_a^2 + s_b^2 + (\bar a - \bar b)^2}
```

The intraclass correlation has $k=2$ systems, with $MS_R$, $MS_C$ and $MS_E$ the mean squares of cycles, systems and
residuals:

```math
\mathrm{ICC}(A,1) = \frac{MS_R - MS_E}{MS_R + (k-1)MS_E + \frac{k}{n}(MS_C - MS_E)}
```

### 17.4 Clock standard errors

How precisely are the clocks of the two systems aligned? Errors of successive frames are similar, so the usual standard
error would be too small. The Newey–West method adds the products of neighbouring errors, with less weight at larger
distance. With $u_i$ the contribution of frame $i$ to the fit,

```math
\widehat{\mathrm{Var}}\Big(\sum_i u_i\Big) = \sum_i u_i^2 + 2\sum_{l=1}^{L}\Big(1 - \frac{l}{L+1}\Big)\sum_i u_i u_{i-l} .
```

The number of neighbours $L$ follows from the correlation $\hat\rho$ of successive $u$, limited to 0 to 0.97:

```math
L = \min\big(n - 1,\ \max(\lceil 1.1447(\hat\alpha n)^{1/3}\rceil,\ \lfloor 4(n/100)^{2/9}\rfloor)\big),\qquad
\hat\alpha = \frac{4\hat\rho^2}{(1-\hat\rho)^2(1+\hat\rho)^2}
```

Clock offset and drift come from a line through the lags of all time windows, weighted by $1/\mathrm{SE}^2$.

### 17.5 The n = 2 rule

Two people cannot stand for a population. Every result is given for T1 and T2 and as their mean. The mean gets no
interval, no test and no verdict. Data of the two participants are never pooled. The one exception is the lever arm of the
jaw IMU, a constant of the hardware.

## Seeds

Every random number derives from one study seed, `seed: 42`, so a run can be repeated exactly.

| Procedure | Seed |
|---|---|
| Cohort bootstraps and permutations | study seed, new generator per call |
| Nulls per participant | study seed and participant id, plus an offset per null |
| Permutation SPM of one participant | participant id only |
| Calibration starts, label checks, systems study | one stream per key of the block `seeds:` |

The [seed inventory](j33_b7_seed_inventory.md) lists every key.

## Thresholds and exclusions

These are the rules that drop, mask or flag data. **F** flags the data and keeps them. **R** removes them
from that analysis only. The thresholds are fixed and were never tuned. Most are set in `etc/biomech.yaml` and
`study.yaml`.

| Kinematics and IMU | Threshold | Effect |
|---|---|---|
| Optical gap | up to 0.5 s | bridged, F |
| Cycle validity | > 10 % untracked, < 0.4 s, cut by the phase, or return error > 20 % of amplitude | F, left out |
| Condyle plausibility (D18) | depth ≥ 40 mm, distance ≥ 70 mm, height ≥ 5 mm | F |
| Reference gate (systems study) | missing or filled marker, deviation > 0.5 mm, residual > 1.0 mm | R, both reported |
| IMU accuracy | accuracy 0 | R |
| IMU gap | > 0.05 s | R |
| Quasi-static tilt | acceleration within 5 % of gravity | F |
| Noise-limited bandwidth | coherent band < 2 Hz | F, leaves the bandwidth row |
| Heading of the jaw IMU | head tilt range < 10° | F, no heading fit |
| Rest-pose detector | opening ≤ rest P90 + 1°, < 5 °/s, ≥ 0.3 s | F, resets |
| Task model | < 2 s of free motion | R |

| EMG and timing | Threshold | Effect |
|---|---|---|
| Low-frequency artifact (D14) | 1–20 Hz level > 10 × rest and > 3 × envelope, in > 10 % of samples | F |
| Envelope artifact | > 3 × reference contraction | R, 0.1 s wider |
| Rest noise | > 20 µV | F |
| Signal-to-noise ratio | < 6 dB | R |
| Masked reference effort (D9) or channel-cycle | > 10 % | R, reference only for amplitude |
| Active muscle (D19) | ≥ rest mean + 3 SD and ≥ 5 % | F |
| Burst | < 6 dB above rest | R |
| Window finite | ≤ 90 % of samples | R |
| Active at window start | median of first 50 ms above onset threshold | R |
| Pooled minimum (D15) | < 3 usable channel-cycles | R, counted |
| Order of events, participant | < 5 usable, 3 to 4 flagged | R, counted |
| Order of events, window | leaves the phase | R |
| Changepoint | < 50 ms from an edge, < 6 dB, or ≤ 90 % finite | R |

| Decoding | Threshold | Effect |
|---|---|---|
| Guard between training and test | 0.35 s | R |
| Label smoothing | enter > 20 %, leave < 10 % of peak speed, merge < 0.1 s | relabels |
| Online smoothing | enter with 2, hold with 1 of 3 windows | relabels |
| Untracked label | incisor not tracked | R |
| Masked window | any channel > 20 % masked, or features not finite | R |

**Largest exclusion.** The rule "active at window start" removes 301 of 472 opener channel-cycles, because
the muscle is already active when the search begins (run r17a).

**Neighbouring thresholds.** Limits that decide a result are varied in fixed steps (D29). These are the
burst at 3 and 10 dB, the pooled minimum at 2 and 5, the condyle depth at 30 and 50 mm and the coherent
band at 1.5 and 3 Hz. A stricter onset threshold of 5 SD was added post hoc.

## Where it is in the code

| Topic | File in `software/biomech/biomech/` |
|---|---|
| Summaries, intervals, shared tests | `stats/core.py`, `stats/families.py` |
| Lead, MOVER, specification curve | `stats/cohort_misc.py` |
| Waveforms | `stats/waveforms.py` |
| Requirements, evidence levels | `stats/requirements.py`, `stats/evidence.py` |
| Cohort tables per topic | `stats/cohort_*.py` |
| Impedance | `qc/impedance.py` |
| Systems study | `validation/agreement.py`, `validation/sync.py` |

The decoding tests are in the package `software/ml`.

## References

| Method | Source |
|---|---|
| BCa bootstrap | Efron & Tibshirani 1993, *An Introduction to the Bootstrap* |
| Hodges–Lehmann | Hodges & Lehmann 1963, Ann Math Stat 34:598 |
| Monte Carlo p | Phipson & Smyth 2010, Stat Appl Genet Mol Biol 9:39 |
| Holm | Holm 1979, Scand J Stat 6:65 |
| Intersection-union | Berger & Hsu 1996, Stat Sci 11:283 |
| Gatekeeping | Westfall & Krishen 2001, J Stat Plan Inference 99:25 |
| ICC, SEM | McGraw & Wong 1996, Psychol Methods 1:30. Weir 2005, J Strength Cond Res 19:231 |
| Limits of agreement | Bland & Altman 2007, J Biopharm Stat 17:571 |
| MOVER | Zou 2013, Stat Methods Med Res 22:630 |
| SPM | Pataky 2012, Comput Methods Biomech Biomed Engin 15:295 |
| CMC | Kadaba 1989, J Orthop Res 7:849 |
| Specification curve | Simonsohn 2020, Nat Hum Behav 4:1208 |
| Harrell–Davis | Harrell & Davis 1982, Biometrika 69:635 |
| CCC | Lin 1989, Biometrics 45:255 |
| Newey–West | Newey & West 1987, Econometrica 55:703. Andrews 1991, Econometrica 59:817 |

## See also

- [an05](an05_timing_and_onsets.md), onsets, leads and decoding
- [an06](an06_uncertainty_and_validation.md), noise nulls of the fixed hinge
- [an14](an14_system_validation.md), the systems study
- [Analysis plan](../../experiments/dataset_study/analysis_plan.md)
- [Glossary of codes](README.md#glossary-of-codes)

<!-- docs-reviewed: 2026-12-30 -->
