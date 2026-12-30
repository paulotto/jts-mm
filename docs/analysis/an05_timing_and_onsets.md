<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# an05 — Onsets, EMG-to-motion lead, intent labels and decoding

Does muscle activity start before the jaw moves, and can it tell which movement is intended? This
page explains how the dataset study answers both questions. It covers the onset detection, the
lead of muscle activity over motion, the movement labels and the decoding. A lead of the opening
muscles was **not confirmed**.

## At a glance

All values are from 13 adults (run r24a). A positive time means that the muscle comes first.

| Question | Answer | Section |
|---|---|---|
| Do the openers lead opening? | not confirmed, 108 / 49 ms<!-- \numLeadOpenFirst \numLeadOpenDrive --> with the two onset rules | 3 |
| What does the search window alone give? | 327 / 221 ms<!-- \numLeadOpenFirstNull \numLeadOpenDriveNull -->, more than observed | 3.0 |
| What changes first in opening? | the closers relax 70 ms<!-- \numReqCloserRelease --> before the onset | 3.1 |
| Can a real-time detector see this? | it finds 80 %<!-- \numXThreeDetectedOpenClose --> of the openings, chance finds 61 %<!-- \numXThreeChanceOpenClose --> | 3.2 |
| Do the closers lead closing? | not shown, −26 ms<!-- \numCTwoEHOne --> | 3.3 |
| Are the movement labels valid? | κ 0.72<!-- \numLabelKappaMedian -->, 0.93<!-- \numLabelKappaBoundary --> away from transitions | 4.1 |
| How well does decoding work? | see [ml05 §9](../ml/ml05_evaluation.md) | 5 |

The EMG is cleaned as described in [an03](an03_emg_processing.md). The digastrics are the
**openers**, masseter and temporalis the **closers**. The movement cycles come from
[an02](an02_frames_and_kinematics.md) and the IMU angle from [an04](an04_imu_processing.md).
Intervals and tests are explained in [an07](an07_statistics.md).

## 1. Onset detectors

**Question and idea.** When does a muscle switch on? The raw EMG swings around zero, so it is first
turned into a smooth, positive signal. The detector learns how large this signal is at rest. The
onset is the moment at which the signal rises clearly above that level and stays there.

The primary detector uses the Teager–Kaiser energy (TKEO). It grows with both the amplitude and the
frequency of a signal, so a burst stands out more sharply from the background than in the plain
amplitude. With $x[n]$ the cleaned EMG,

```math
\Psi[n] = x[n]^2 - x[n-1]\,x[n+1].
```

Two simpler detectors show how much a result depends on this choice.

| Detector | Signal | Onset within the run |
|---|---|---|
| `tkeo` (primary) | 20 ms moving mean of $\lvert\Psi\rvert$ | first unsmoothed $\lvert\Psi\rvert$ above its own threshold, within ±10 ms of the start |
| `hodges_bui` | rectified EMG, 50 Hz low-pass | start of the run |
| `envelope` | 50 ms moving RMS | start of the run + 25 ms |

**Threshold.** It is the mean plus 3 standard deviations (SD) of the detector signal in the `rest`
phase of the channel, $\eta = \bar s_\text{rest} + 3\thinspace \mathrm{SD}(s_\text{rest})$. At least 0.5 s of
valid rest is needed.

**Accepted runs.** A run is a stretch above the threshold without masked samples.

1. It must last at least 25 ms, so short spikes do not count.
2. At least 50 ms must have passed since the previous run.
3. It must not start in the first 50 ms of the window, where the filter settles. The offline
   detector also drops runs shorter than 50 ms at the end of the window.

**Offline and causal.** The offline detector looks at past and future samples and gives the best
estimate of the onset. The causal twin uses only the causal EMG chain and trailing filters. It decides
when the run has lasted 25 ms, as a real-time controller would. Its TKEO still reads one sample ahead.

**When it fails.** A muscle that is already active has no onset. The method also depends on a
representative rest phase.

## 2. Mechanical onset

**Question and idea.** When does the jaw start to move? The speed of the jaw rises gradually, so there
is no sharp start. The method begins at the peak of the movement, where the direction is certain, and
walks back in time until the signal drops below a small threshold. The onset is the first sample after
that.

The search runs per valid cycle and direction on the 200 Hz grid of the IMU. It starts 0.3 s before the
cycle for opening and 0.1 s before the opening peak for closing.

| Onset | Motion signal | Threshold |
|---|---|---|
| $t_\omega$ | opening angular velocity of the IMU | 5 % of the peak, at least 3 SD of rest |
| $t_\text{acc}$ | relative acceleration of jaw and head | rest median + 3 × 1.4826 × MAD (median absolute deviation) |
| $t_\text{opt}$ | optical opening velocity, a cross-check | 5 % of the peak |
| $t_\alpha$ | angular acceleration, only in §3.3 | 5 % of the peak, at least 3 SD of rest |

The pre-specified mechanical onset is the earlier of the first two,

```math
t_\text{mech} = \min(t_\omega,\ t_\text{acc}).
```

The relative acceleration removes the motion of the head from that of the jaw. Both IMU readings are
turned into one world frame, gravity is subtracted, and the difference remains,

```math
a_\text{rel} = \bigl\lVert \mathbf R_z(\psi)\,(\mathbf R_\text{jaw}\mathbf f_\text{jaw} - g\,\mathbf e_z) - (\mathbf R_\text{head} \mathbf f_\text{head} - g\,\mathbf e_z) \bigr\rVert .
```

$\mathbf R$ is the orientation and $\mathbf f$ the accelerometer reading of each IMU. $\psi$ is the
heading offset between them ([an04](an04_imu_processing.md)), $g$ gravity and $\mathbf e_z$ the
vertical. For $t_\alpha$ the opening angle is low-passed at 15 Hz (zero phase) and differentiated twice.

> [!NOTE]
> $t_\text{mech}$ can be too early. The acceleration also reacts to tilt errors, head motion and the
> end of the previous closing. In an audit it came first in 58 % of the open-close cycles, and in
> about 20 % by more than 200 ms. An early mechanical onset shortens every lead. The leads
> against $t_\omega$ and $t_\text{opt}$ are therefore reported too.

**Latency chain.** Every sensor reports a little late. If the IMU is later than the EMG, the muscle
seems to come first by that difference. The recorded lead is about 5 to 8 ms too large for this reason.
This is stated as a bound and not subtracted.

| Source | Effect on the lead |
|---|---|
| EMG converter group delay | −0.4 ms |
| IMU accelerometer | about +5 ms |
| IMU orientation (game rotation vector) | about +9.5 ms against the camera trigger |
| 200 Hz onset grid | about +2.5 ms |

**Lag per take.** The jaw IMU lags the cameras by a median of 3.9 ms<!-- \numAcqImuLag -->. In
3<!-- \numAcqImuLagOutliers --> takes it is 9.1 ms larger<!-- \numAcqImuLagExcess --> for an unknown
reason ([an20](an20_acquisition_quality.md) §3). Without each participant's lag (run `imu_latency`) the
open-close leads are 134 / 20 ms<!-- \numLeadOpenFirstImuLat \numLeadOpenDriveImuLat -->, and the verdict stays.
Where the same burst is found, the lead falls by the lag, as expected. The search window moves with the
mechanical onset, though, and in about a third of the cases it then holds another burst. These cases
cause most of the change, and they move the two rules in opposite directions.

## 3. Lead and real-time budget

**Question and idea.** Muscles need some time to build up force, so their electrical activity should
come before the movement. An exoskeleton could use this head start. The lead is the mechanical onset
minus the EMG onset,

```math
L = t_\text{mech} - t_\text{on},
```

and a positive lead means that the muscle comes first. The pre-specified test asks whether the
digastrics lead opening (C2).

**Window.** EMG onsets are searched from 0.6 s before to 0.2 s after the mechanical onset.

**Onset rules.** Several bursts can lie in this window, so the rule matters.

| Rule | Selected onset | Role |
|---|---|---|
| `first` | the first onset in the window | confirmatory, pre-specified |
| `drive` | the last onset before the movement whose burst is on for at least half of the time until then, otherwise the first onset after it | confirmatory, added (D6) |
| `drive_taskbase` | as `drive`, threshold from the first 0.3 s of the window | sensitivity |

**Usable channel-cycles.** One channel in one cycle is a channel-cycle. It counts when all of these
hold.

1. An onset was found.
2. The muscle is quiet at the start. The median detector signal of the first 50 ms is not above the
   threshold.
3. The largest 50 ms envelope in the whole window is at least 6 dB above the rest level.
4. More than 90 % of the window is unmasked.

Only 134<!-- \numDataCTwoUsable --> of 472<!-- \numDataCTwoChannelCycles --> opener channel-cycles
are usable (28 %<!-- \numDataCTwoUsableShare -->), and 301<!-- \numDataCTwoActiveStart --> fail rule 2.
In back-to-back cycles the digastric does not return to rest before the next opening.

**Real-time budget.** The *anticipation* is the mechanical onset minus the causal decision time of
the same burst. It is the time a controller would have before the movement.

**Statistics.** Each participant's lead is the median over the usable channel-cycles of both digastrics,
at least 3 of them (D15). The cohort value is the median with a 95 % confidence interval
(CI). A one-sided Wilcoxon signed-rank test compares it with zero. The two tasks and two
rules give four confirmatory tests with Holm correction. The lead counts as confirmed only if both rules reject.

| Task, rule | Lead [95 % CI] in ms | n, Holm p | Window alone (§3.0) |
|---|---|---|---|
| Open-close, `first` | 108<!-- \numLeadOpenFirst --> [14, 248]<!-- \numLeadOpenFirstCI --> | 9<!-- \numLeadOpenFirstN -->, 0.023<!-- \numLeadOpenFirstPHolm --> | 327<!-- \numLeadOpenFirstNull --> |
| Open-close, `drive` | 49<!-- \numLeadOpenDrive --> [−38, 67]<!-- \numLeadOpenDriveCI --> | 8<!-- \numLeadOpenDriveN -->, 0.23<!-- \numLeadOpenDrivePHolm --> | 221<!-- \numLeadOpenDriveNull --> |
| Chewing, `first` | 245<!-- \numLeadChewFirst --> [1, 364]<!-- \numLeadChewFirstCI --> | 9<!-- \numLeadChewFirstN -->, 0.023<!-- \numLeadChewFirstPHolm --> | 323<!-- \numLeadChewFirstNull --> |
| Chewing, `drive` | 38<!-- \numLeadChewDrive --> [−10, 188]<!-- \numLeadChewDriveCI --> | 8<!-- \numLeadChewDriveN -->, 0.055<!-- \numLeadChewDrivePHolm --> | 216<!-- \numLeadChewDriveNull --> |

**Reading.** The lead lies reliably above zero with the first-onset rule only, and never above what the
window alone produces.

- With the threshold from the window itself (`drive_taskbase`), every open-close median is negative,
  at most −18 ms<!-- \numLeadTaskbaseMedianMax -->. In chewing 5<!-- \numLeadTaskbaseChewingAboveN -->
  of the 12 combinations of detector and motion signal are positive, up to
  38 ms<!-- \numLeadTaskbaseChewingMax -->.
- In 9<!-- \numRobLeadChanged --> of 14<!-- \numRobRuns --> sensitivity runs at least one of the four
  decisions changes. In none does the lead exceed the window value.

### 3.0 Shift null of the lead and what it tests

**Question and idea.** How large a lead would appear if muscle and movement had nothing to do with
each other? The search window reaches further back than forward, so even an unrelated burst usually
falls before the movement. The shift null (D23) measures this **window bias**. The EMG is moved in time
against the motion, which destroys their relation but keeps the EMG itself unchanged.

**Procedure.** The EMG of a phase is shifted in a circle, so what leaves at the end returns at the start.
The shift is random, between 1 s and the phase length minus 1 s. For each of 200 shifts per participant
and task, one real mechanical onset is analysed with the same detectors, rules and usability checks.

**Test.** The observed lead minus the null lead is tested over the participants with a one-sided Wilcoxon
test and a sign-flip permutation test. The Holm correction is the same as for the main test.

**Meaning.** The null lead is 216 to 327 ms<!-- \numLeadChewDriveNull \numLeadOpenFirstNull -->. A true lead
of some tens of milliseconds lies below it, so this test has practically no power for physiological
leads. It shows the size of the window bias. Whether EMG and motion are coupled at all is the subject
of §3.3.

### 3.1 Group envelopes

**Question and idea.** What does the muscle activity around a movement look like on average? Single cycles
are noisy, and many have no clear onset. When all cycles are laid over each other at the start of the
movement, the noise averages out and the common pattern remains. No cycle has to be excluded for a
missing onset (exploratory, X2).

1. The 50 ms envelope of each channel is expressed in dB above its rest level.
2. It is aligned to the mechanical onset from −1 to +1 s in 5 ms steps and averaged over the channels
   of the group.
3. The participant's curve is the median over the cycles.
4. The baseline is the median from −600 to −300 ms. Two events are read off, if the change is at
   least 3 dB.

| Event | Muscles | Definition |
|---|---|---|
| Rise | those that drive the movement | the curve last crosses 25 % of the way from baseline to peak (peak within −300 to 800 ms) |
| Release | the opposing muscles | the curve first falls by half of its drop (minimum within −200 to 300 ms, search from −400 ms) |

**Result.** Opening starts with the closers letting go. In open-close they release
70 ms<!-- \numReqCloserRelease --> [10, 150]<!-- \numReqCloserReleaseCI --> before the onset, in 7 of the
8<!-- \numReqCloserReleaseN --> participants with an event. The digastrics rise
80 ms<!-- \numXTwoDigastricRise --> after it. Gravity and the inferior lateral pterygoid, which surface
EMG does not record, can start the movement.

**Limits.** The events share the early bias of $t_\text{mech}$ (§2). In back-to-back cycles the release
cannot be told apart from the end of the previous closing.

### 3.2 Causal closer-release detector

**Question and idea.** Could a real-time controller use the closer release as an early sign of opening?
The detector compares the closer activity now with that of a moment ago. A clear and lasting drop is
called a release. It sees only past samples, and its parameters were fixed before the pilot data were
analysed (exploratory, X3).

1. The envelope is the trailing 50 ms RMS of the causal EMG in dB above rest, averaged over the four
   closers.
2. The baseline is the median of the envelope from 0.6 to 0.3 s before the current sample.
3. A release is called when the envelope stays at least 3 dB below the baseline for 30 ms. The next
   call is possible after 0.3 s.
4. An opening counts as detected when a release falls between 0.6 s before and 0.2 s after its
   mechanical onset.
5. The chance level uses the same releases, shifted in a circle within the phase 200 times.

| Measure | Observed | Chance |
|---|---|---|
| Detected in open-close | 80 %<!-- \numXThreeDetectedOpenClose --> | 61 %<!-- \numXThreeChanceOpenClose --> |
| Detected in chewing | 78 %<!-- \numXThreeDetectedChewing --> | 67 %<!-- \numXThreeChanceChewing --> |
| Anticipation in open-close | 103 ms<!-- \numReqCausalRelease --> | 229 ms<!-- \numXThreeAnticipationChanceOpenClose --> |

**Meaning.** Only the detection rate carries a statement. The anticipation is *shorter* than by chance, so
it is no evidence of an early cue. False releases occur
26 / 21<!-- \numXThreeFalsePerMinOpenClose \numXThreeFalsePerMinChewing --> times per minute in open-close
and chewing.

### 3.3 Order of muscle and motion events (post hoc)

**Question and idea.** Are the closers active before closing, and do they release before opening? These are
the questions that physiology suggests. Two things must be shown. The muscle event must keep a steady
distance to the movement (**locking**), and this distance must be positive (**location**). Without
locking, an average lead means nothing, as the window bias of §3.0 shows.

This analysis was added after the main test (post hoc). Its definitions were fixed before it was run on
real data. The verdict of §3 does not change.

**What differs from §3.** The motion event is $t_\omega$, which avoids the early bias. The onset rule is
`drive_taskbase`, which also accepts cycles that start above the rest level. A participant needs 5 usable
channel-cycles.

**Part A, locking.** Leads that belong to the movement scatter less than leads of shifted EMG. The scatter is
the interquartile range (IQR). $\mathcal L_0$ are the observed leads and $\mathcal L_j$ those of the circular
shift $j$ of 200. A negative $\lambda$ means locked.

```math
\lambda = \log\frac{\mathrm{IQR}(\mathcal L_0)}{\mathrm{median}_{j}\ \mathrm{IQR}(\mathcal L_j)}
```

**Part B, location.** Some detected bursts belong to the movement and some are unrelated. A mixture model
separates the two groups and gives the position $\mu$ of the first group only, which is free of the window
bias,

```math
f(l) = \pi\,\mathrm{TN}(l;\ \mu, \sigma) + (1 - \pi)\,f_\text{bg}(l).
```

$f$ is the density of the leads $l$ and $\pi$ the share of locked bursts. TN is a normal density with
centre $\mu$ and width $\sigma$, cut off at the edges of the window. $f_\text{bg}$ is the density of the
leads of the shifted EMG. With a locked share below 0.1 there is no location.

**Test.** The location must exceed a margin $\delta$ = 17 ms<!-- \numCTwoEDelta -->. The margin covers the bias
of the fit (about 9 ms) and the latency chain (8 ms). A hypothesis holds only if A and B both reject
(intersection-union test, α = 0.05). H1 is tested first, H2 and H3 only if H1 is rejected.

| Hypothesis | Time before the event [95 % CI] in ms | n | Result |
|---|---|---|---|
| H1, closers lead closing (both tasks) | −26<!-- \numCTwoEHOne --> [−58, 113]<!-- \numCTwoEHOneCI --> | 12<!-- \numCTwoEHOneN --> | p 0.615<!-- \numCTwoEHOneP -->, not shown |
| H2, closers release before opening, open-close | 118<!-- \numCTwoEHTwo --> [48, 142]<!-- \numCTwoEHTwoCI --> | 12<!-- \numCTwoEHTwoN --> | not tested |
| H3, the same in chewing | 282<!-- \numCTwoEHThree --> [68, 360]<!-- \numCTwoEHThreeCI --> | 7<!-- \numCTwoEHThreeN --> | not tested |

For H2 and H3, part A compares the depth of the release with that of shifted EMG. A later sensitivity
analysis applies Holm to all three,
p 0.615 / 0.004 / 0.031<!-- \numCTwoEHOnePHolmFamily \numCTwoEHTwoPHolmFamily \numCTwoEHThreePHolmFamily -->.
This was not the pre-specified procedure.

**Supporting rows.** They look at the same question with other signals and carry no claim. The change-point
onset and the coupling lag are defined below the table. The first four rows give the location $\mu$ of part B.

| Row | Result in ms |
|---|---|
| Digastrics against the opening onset | −38<!-- \numCTwoEDigastric --> [−60, −22]<!-- \numCTwoEDigastricCI -->, after the onset as expected |
| Closers against the angular acceleration $t_\alpha$ | −8<!-- \numCTwoEAlpha --> [−59, 82]<!-- \numCTwoEAlphaCI --> |
| Closers against the optical onset | −37<!-- \numCTwoEOptical --> |
| Closers with the change-point onset | 118<!-- \numCTwoEChangepoint --> [−45, 344]<!-- \numCTwoEChangepointCI --> |
| Symmetric window ±0.4 s, median lead minus the median of the shifted EMG | 5<!-- \numCTwoESymmetric --> |
| Coupling lag, open-close | 10<!-- \numCTwoECouplingOpenClose --> [−20, 20]<!-- \numCTwoECouplingOpenCloseCI --> |
| Coupling lag, chewing | 15<!-- \numCTwoECouplingChewing --> [5, 95]<!-- \numCTwoECouplingChewingCI --> |

**Change-point onset.** When does the EMG become stronger, without choosing a threshold? Every sample $k$ of the
search window is tried as the border between a weak and a strong part. The border that explains the data best is
the onset (after Staude et al. 2001),

```math
\hat k = \arg\max_{k:\ s_2^2 > s_1^2}\ \tfrac12\bigl[\,n\log s_0^2 - n_1\log s_1^2(k) - n_2\log s_2^2(k)\,\bigr].
```

$s_0^2$, $s_1^2$ and $s_2^2$ are the mean squares of the EMG in the whole window, before $k$ and from $k$ on. $n$,
$n_1$ and $n_2$ are the numbers of valid samples in these parts. The border stays 50 ms away from both ends of the
window.

The onset is used when $10\log_{10}(s_2^2/s_1^2)$ is at least 6 dB and more than 90 % of the window is valid.
The method also works for a muscle that is already active at the start of the window. It always finds the *largest*
step, which can belong to another burst.

**Coupling lag.** By how much does the closing acceleration follow the closer EMG? Both curves are shifted against
each other, and the shift with the highest correlation is the lag. Every cycle has the same rough shape, which alone
would give a high correlation. The average cycle is therefore subtracted first, and only the differences between
cycles count.

```math
\rho(\ell) = \mathrm{corr}\bigl(e[i],\ a[i+\ell]\bigr),\qquad
\text{lag} = \Delta t\,\arg\max_{\lvert\ell\rvert\,\Delta t\,\le\,150\ \text{ms}} \rho(\ell)
```

$e$ is the rectified closer EMG (5 ms mean) and $a$ the closing acceleration, the negative second derivative of the
opening angle. Both are on the 200 Hz grid with step $\Delta t$, pass the same zero-phase 15 Hz low-pass and have
their average cycle (50 phase bins) removed. The acceleration within 50 ms of tooth contact is left out.

A positive
lag means that the EMG comes first. If the correlation is weak, its peak and thus the lag are uncertain. Each
participant's peak is therefore compared with those of 200 circular shifts of the EMG.

**Rhythm or movement (cycle shuffle).** Is the muscle tied to the coming movement, or does it only keep the beat?
In regular cycles both look alike. The cycle shuffle keeps the rhythm and breaks the tie to the single movement. The
delay from the last fixed point of the cycle (the anchor) to the EMG event is exchanged between cycles,

```math
e^{\ast}_k = a_k + \bigl(e_{\pi(k)} - a_{\pi(k)}\bigr).
```

$e_k$ is the EMG event of cycle $k$, $a_k$ its anchor and $\pi$ a random order of the cycles (200 per participant).
The anchor is the end of the previous cycle for opening, and the opening onset $t_\omega$ for closing. Two measures
use it.

- **Locking beyond the rhythm** compares the scatter of the leads with that after the shuffle,
  $\log\bigl(\mathrm{IQR}(\mathcal L_0)/\mathrm{median}\thinspace \mathrm{IQR}(\mathcal L^{\ast})\bigr)$. It is computed for the
  closers before closing and averaged over the two tasks. A negative value means that the EMG follows the single
  movement more closely than the rhythm.
- **Release slope** $b$ is the median slope over all pairs of cycles (Theil–Sen) of the delay anchor to closer
  release on the delay anchor to opening,

```math
b = \mathrm{median}_{i<j}\ \frac{y_j - y_i}{x_j - x_i},\qquad x_k = t_{\omega,k} - a_k,\quad y_k = t_{\text{release},k} - a_k .
```

A slope near 1 means that the release moves with the coming opening. A slope near 0 means that it stays tied to the
end of the previous closing.

| Row (descriptive, no cohort p) | Result |
|---|---|
| Closer locking beyond the rhythm | −0.41<!-- \numCTwoEStructureLocking --> [−0.69, −0.31]<!-- \numCTwoEStructureLockingCI --> |
| Release slope $b$, open-close / chewing | 0.94 / 1.02<!-- \numCTwoEReleaseSlopeOpenClose \numCTwoEReleaseSlopeChewing --> |

These values are no proof. The shuffle has power only if the delay from anchor to movement varies enough between
cycles (SD of about 230 ms), which back-to-back cycles do not reach. "Closers lead closing" can therefore not be
separated from "closer activity keeps the rhythm".

> [!NOTE]
> **Wording rule.** Statements are about the order within the cycle, for example "closer activity
> precedes the closing onset". They never claim that the activity causes the movement.

**Decision rule.** "Shown (post hoc)" needs four things. H1 is rejected, the lower CI bound of $\mu$ lies
above $\delta$, no supporting row contradicts it, and the synthetic checks passed. The decision is "not
shown".

**Synthetic checks** (fixed on 2026-10-30, before any real data). Artificial recordings with a known answer
show whether the method finds what is there and nothing else.

| Check | Result | Status |
|---|---|---|
| G1 calibration | false rejections of H1 in 5.5 % of cohorts without an effect | passed |
| G2 cycle shuffle | 4.6 % false rejections per task, 9.5 % in the cohort | cohort p withheld |
| G3 power | 0.95 to 1.0 for true leads of 20 to 80 ms | passed |
| G4 bias and coverage | bias 8.4 to 9.1 ms, CI coverage 0.89 to 0.93 | small deviation from 0.90 accepted |
| G5 artefacts | head motion moves $t_\omega$ and $t_\alpha$ by 0 ms, motion artefact gives a lag of −12.5 ms | deviation from 10 ms accepted |
| G6 release | median error −10 ms | passed, cycle shuffle without power in back-to-back cycles |

### 3.4 Checks of the onset analysis

The onset analysis was checked once more on 2026-11-02. The verdict did not change.

- The four lead tests and H1 to H3 were recomputed independently from the stored onsets and agree.
- The code was read again without finding a defect.
- A threshold of 5 SD instead of 3 SD (run `onset_ksd_5`, post hoc) gives open-close leads of
  49 / −18 ms<!-- \numKsdFiveLeadFirst \numKsdFiveLeadDrive -->.
- No onsets were marked by hand, so the detectors are not validated against a visual onset.

## 4. Intent labels

**Question and idea.** Which movement is the jaw making at each moment? The decoder needs this answer as
ground truth, and nobody labelled by hand. The labels come from the cameras. When the lower incisors move
fast enough along the axis of the task, the direction gives the class. Otherwise the label is `REST`.

A label is given for every camera frame (40 Hz), from the path of the incisal point in the frame of the upper
jaw.

1. **Velocity.** The path is low-passed at 4 Hz (zero phase) and differentiated. Frames without tracking
   get no label.
2. **Axis.** The task sets the axis and the two classes (table below).
3. **Movement.** It starts when the speed exceeds 20 % of the phase's 95th percentile and ends below
   10 %. Two thresholds keep the label from flickering.
4. **Short segments.** Segments shorter than 0.1 s take the label of their left neighbour.

| Task | Axis | Classes |
|---|---|---|
| Open-close, chewing | vertical | `OPEN`, `CLOSE` |
| Protrusion-retrusion | anteroposterior | `PROTRUSION`, `RETRUSION` |
| Laterotrusion | mediolateral | `LEFT`, `RIGHT` |
| Free motion | the axis with the largest scaled speed | all six |

In free motion each axis is scaled by its own 95th percentile, but by no less than a quarter of the
largest one. This keeps a hardly used axis from producing false labels (D16).

### 4.1 Label validity, kappa against a second rule

**Question and idea.** Can the automatic labels be trusted? A second rule that uses other signals and shares
no code labels the same recordings. If both agree, the labels do not hang on one definition. Cohen's κ
measures the agreement beyond chance. It is 1 for full agreement and 0 for chance level,

```math
\kappa = \frac{p_o - p_e}{1 - p_e},
```

with the observed share of agreement $p_o$ and the share $p_e$ expected by chance.

| Phase | Second rule |
|---|---|
| Open-close, chewing | opening-angle rate beyond ±10 °/s |
| Protrusion, laterotrusion | incisor velocity along the axis beyond ±5 mm/s |
| Free motion, rest | incisor speed above 8 mm/s, class from the largest component |

The rates are Savitzky–Golay derivatives (order 2, 11 frames). κ is computed on 10 random 2 s windows
per participant and phase.

**Result.** The median κ over the participants is 0.72<!-- \numLabelKappaMedian -->, with a range of
0.65 to 0.85<!-- \numLabelKappaMin \numLabelKappaMax -->. This is below the planned 0.8. Without the rest
phase and the frames within 50 ms of a label change, κ over all frames is
0.93<!-- \numLabelKappaBoundary -->. The two rules thus disagree mainly on *when* a movement starts, not on
*which* movement it is.

| Variant or phase | κ |
|---|---|
| Thresholds raised to each participant's rest noise | 0.69<!-- \numLabelKappaRestFloor --> |
| Open-close / chewing | 0.85 / 0.72<!-- \numLabelKappaOpenClose \numLabelKappaChewing --> |
| Laterotrusion / protrusion | 0.79 / 0.79<!-- \numLabelKappaLaterotrusion \numLabelKappaProtrusion --> |
| Free motion | 0.68<!-- \numLabelKappaFreeMotion --> |

## 5. Decoding

**Question and idea.** Can a computer tell the intended movement from the last 200 ms of EMG and IMU data?
Each short window is described by a few numbers (features), for example how strong and how fast the EMG
swings. A classifier learns from labelled windows which features belong to which movement. It is then
tested on a person it has never seen.

This section holds the formulas. Everything else is in the [ml docs](../ml/README.md).

**Windows.** Trailing windows of 200 ms move in steps of 50 ms. A window gets the label at its end. The
EMG passes the causal chain (an03 §2.9) and is scaled to % of the channel reference.

**EMG features.** Three features describe the strength of the signal, three count how often it changes. A bar
is the average over the window, $W_i$ a sample, $d_i = W_{i+1} - W_i$ and $\vartheta$ the SD of the
differences at rest.

```math
\begin{aligned}
\mathrm{MAV} &= \overline{\lvert W_i\rvert}, &
\mathrm{RMS} &= \sqrt{\overline{W_i^2}}, &
\mathrm{WL} &= \overline{\lvert d_i\rvert},
\\ \mathrm{ZC} &= \overline{\mathbb 1[W_i W_{i+1} < 0 \wedge \lvert d_i\rvert \ge \vartheta]}, &
\mathrm{SSC} &= \overline{\mathbb 1[d_i d_{i+1} < 0 \wedge \max(\lvert d_i\rvert, \lvert d_{i+1}\rvert) \ge \vartheta]}, &
\mathrm{WAMP} &= \overline{\mathbb 1[\lvert d_i\rvert \ge \vartheta]}.
\end{aligned}
```

These are the mean absolute value, the RMS and the waveform length (used as logarithms), and the rates of zero
crossings, slope sign changes and large steps (Willison amplitude). Five spectral features follow from the
Hann-windowed spectrum. They are the power shares of 20–50, 50–100, 100–200 and 200–450 Hz and the mean
frequency.

**Relative to rest.** EMG strength differs between people because of skin and electrodes. Each EMG feature is
therefore expressed relative to the participant's `rest` phase (D13). Logarithmic features have the rest median
subtracted. The others are centred on the rest mean and divided by the rest SD.

**IMU features.** For both IMUs the mean and SD of the angular velocity and of the gravity-free
acceleration (three axes each), plus the mean angular speed of the jaw. These are 25 features, and none
needs a hand-eye calibration.

**Scaling.** Each feature is standardized with the mean $\bar x_j$ and SD $s_j$ of the training data. It is then
weighted so that EMG and IMU contribute the same variance, although they have different numbers of features,

```math
z_j = \frac{x_j - \bar x_j}{s_j}\sqrt{\frac{d}{B\,d_b}},
```

with $d$ features in total, $B$ blocks (EMG, IMU) and $d_b$ features in the block.

**Classifier.** The primary model is a support vector machine. It draws the border between two classes so that
the gap to the nearest windows is as wide as possible. The kernel $K$ measures how similar two windows are,
which allows curved borders,

```math
K(\mathbf z, \mathbf z') = \exp\bigl(-\gamma\lVert\mathbf z - \mathbf z'\rVert^2\bigr),\qquad
\gamma = \frac{m}{d\,\mathrm{Var}(\mathbf Z)}.
```

$\mathbf Z$ are the scaled training windows. $C \in \lbrace 0.01, 0.1, 1, 10\rbrace$ sets the penalty for errors and
$m \in \lbrace 0.25, 1, 4\rbrace$ the reach of the kernel. An inner three-fold search, grouped by participant, chooses
both. Classes are weighted equally. Linear discriminant analysis (LDA) and a small neural network are compared.

**Evaluation.** The main protocol trains on all other participants and tests on the one left out. The
measure is the balanced accuracy, the average share of correct windows per class. Most windows are `REST`, and
this measure keeps them from dominating,

```math
\mathrm{BA} = \frac{1}{\lvert\mathcal C\rvert}\sum_{c \in \mathcal C} \frac{\mathrm{TP}_c}{\mathrm{TP}_c + \mathrm{FN}_c},
```

with the classes $\mathcal C$ in the test data, true positives TP and false negatives FN.

**Better than chance?** The label sequence of each participant is shifted in a circle, which breaks its relation
to the features. LDA on EMG and IMU is then trained and tested again, 100 times. The p value is the share of
shifted runs that are as good as the real one. $\overline{\mathrm{BA}}$ is the cohort mean of the real run and
$\overline{\mathrm{BA}}{}^{\ast}_b$ that of shift $b$.

```math
p = \frac{1 + \#\{b : \overline{\mathrm{BA}}{}^{\ast}_b \ge \overline{\mathrm{BA}}\}}{1 + 100}
```

**Does EMG help?** A Friedman test compares the feature sets. Two-sided Wilcoxon tests then compare EMG + IMU
with each other set, with Holm correction.

**Exploratory parts.** Calibration with a few windows of the new user is described in
[ml05](../ml/ml05_evaluation.md) §6. The replay in simulated real time is in [ml08](../ml/ml08_online.md).
There the release detector of §3.2 finds 89 %<!-- \numXFourDetectedOpenClose --> of the openings in
open-close against 62 %<!-- \numXFourChanceOpenClose --> by chance.

## Where it is in the code

Paths are relative to `software/biomech/biomech/`. The settings are in `etc/biomech.yaml` under
`stages.timing`, `stages.stats_timing`, `stages.labels` and `stages.ml_*`.

| Step | File |
|---|---|
| Onset detectors | `software/jtsmm/jtsmm/emg/onset.py` |
| Mechanical onset, lead, shift null | `timing/lead.py`, `timing/surrogates.py` |
| Group envelopes, release detector | `timing/ensemble.py`, `timing/release.py` |
| Order of events | `timing/c2e.py`, `timing/locking.py`, `timing/coupling.py`, `timing/changepoint.py` |
| Cohort tests | `stats/cohort_misc.py`, `stats/cohort_c2e.py`, `stats/families.py` |
| Labels and their check | `labels/auto_labels.py`, `labels/kappa.py` |
| Decoding | `software/ml/ml/core/`, `software/ml/ml/protocols/`, `software/ml/ml/online/` |

## See also

- [an03 EMG processing](an03_emg_processing.md), cleaning and montage
- [an04 IMU processing](an04_imu_processing.md), opening angle and velocity
- [an07 statistics](an07_statistics.md), tests and corrections
- [ml docs](../ml/README.md), decoding in detail
- [Glossary of codes](README.md#glossary)

<!-- docs-reviewed: 2026-12-30 -->
