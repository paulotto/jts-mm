<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# J33 B10: exact-bootstrap BCa interval of a cohort median (change log D40)

Prepared 2026-11-23 for the next planned re-run (r19 / r19a / v17), J33 B10, after the
authors' decision of 2026-11-23 to replace the Monte Carlo BCa interval of a median (4000
resamples, study seed) by the exact-bootstrap BCa. Nothing was re-run or frozen; the pinned
snapshots r18 / r18a / v16 are unchanged. The verdict check below ran **before** the call
sites were switched (read-only, r18a reporting_population, `BIOMECH_ALLOW_STALE_SNAPSHOT=1`).
Regenerate sections 1 to 3 with

    BIOMECH_ALLOW_STALE_SNAPSHOT=1 software/jtsmm/.venv/bin/python \
        scripts/audit_recompute/j33_b10_exact_bca.py [--snapshot r18a] [--out FILE]

(exit 1 on any verdict flip).

## Method

A bootstrap resample draws n values with replacement, so the resample median takes only
the order statistics (odd n) or the means of two of them (even n), and its distribution
follows from binomial counts, without resampling. With u the distinct sample values,
F(u) = P(X <= u) and F-(u) = P(X < u) of the empirical distribution:

- odd n, k = (n + 1) / 2: P(median* <= u_i) = P(Binomial(n, F(u_i)) >= k);
- even n, m = n / 2, median* = (Y(m) + Y(m+1)) / 2: the joint distribution of the two middle
  order statistics, enumerated exactly. For i < j, P(Y(m) = u_i, Y(m+1) = u_j) =
  P(Bin(n, F(u_i)) = m) (1 - (F-(u_i)/F(u_i))^m) [((1 - F-(u_j))/(1 - F(u_i)))^(n-m) -
  ((1 - F(u_j))/(1 - F(u_i)))^(n-m)], and P(Y(m) = Y(m+1) = u_i) = P(Bin(n, F-(u_i)) <= m-1)
  - P(Bin(n, F(u_i)) <= m) + C(n, m) F-(u_i)^m (1 - F(u_i))^(n-m). The median is defined as
  `np.median` defines it (mean of the two middle values), as before.

BCa on that distribution (`biomech.stats.core.median_bca_exact`):

- **bias correction** z0 = Phi^-1(P*(median* < median) + 0.5 P*(median* = median)). This is
  the mid-rank tie convention of the earlier implementation (scipy 1.18 `_bca_interval` /
  `_percentile_of_score`, kind "mean"), so the exact z0 is the limit of the Monte Carlo one;
- **acceleration** a from the jackknife (leave-one-out medians), scipy's formula,
  deterministic as before;
- **levels** alpha1,2 = Phi(z0 + (z0 + z) / (1 - a (z0 + z))), z = Phi^-1(0.025), Phi^-1(0.975);
- **ends**: the smallest bootstrap median whose cumulative probability reaches the level
  (left-continuous inverse of the discrete distribution). This is what the Monte Carlo
  quantile (scipy `stats.quantile`, linear interpolation) converges to whenever the level does
  not fall exactly on a jump; a cumulative probability within 1e-12 of the level counts as
  reaching it;
- **fallback** (E25 unchanged): where the jackknife medians are all equal (a = 0/0) the exact
  percentile interval (levels 0.025 / 0.975), flagged `ci_percentile`;
- unchanged rules: an interval only for n >= 4 and a non-constant sample.

`describe(stat="median")` now calls it; `n_boot` and `seed` are then unused. The mean keeps
the Monte Carlo BCa (`_boot_ci`), and every other interval (Hodges-Lehmann, ICC, cluster
bootstraps, the validation study's percentile bootstrap of per-cycle ratio medians in
`validation/sampling.py`) is unchanged. All median call sites go through `describe`
(`stats/cohort_camerafree`, `cohort_c2e`, `families.location_test` / `log_ratio_test`,
`requirements`, `cohort_kinematics`, `cohort_emg`, `cohort_misc`, and the export-time
derived tables and figure annotations in `viz/derived_dataset.py` and `viz/views/blocks.py`,
which call `describe` and so follow without an edit).

Verification (`software/biomech/tests/test_j33_b10_exact_bca.py`): the distribution equals the
enumeration of all n^n resamples for n = 3 to 7 (with and without ties); the interval equals
BCa computed on the enumerated distribution for n = 5, 6, 7; scipy's Monte Carlo BCa with
10^6 resamples gives the exact ends for n = 12 and 13 (three samples each, one with ties);
the independent rational-arithmetic implementation of the audit recipes
(`recipes/_common.median_bca_exact_ci`, multinomial sums written out) agrees exactly for
n = 4 to 14.

## 1. The 14 paper macros (printed intervals)

| Paper | Macro | n | Median | Stored BCa (MC, seed) | Exact BCa | Bound | Verdict stored | Verdict exact |
|---|---|---|---|---|---|---|---|---|
| ICORR | cfOpenEOne | 13 | 0.83 | [0.57, 0.93] | [0.57, 0.93] | 1.2 | within | within |
| ICORR | cfOpenETwoA | 13 | 0.78 | [0.74, 0.87] | [0.74, 0.87] | 1.2 | within | within |
| ICORR | cfOpenEThreeB | 13 | 0.88 | [0.77, 1.08] | [0.77, 1.08] | 1.2 | within | within |
| ICORR | cfGeoETwoA | 13 | 4.12 | [2.86, 5.84] | [2.86, 5.84] |  | - | - |
| ICORR | cfGeoEThree | 13 | 2.04 | [1.35, 2.64] | [1.35, 2.64] |  | - | - |
| ICORR | cfIncEFourOwnRot | 13 | 4.31 | [3.41, 6.52] | [3.41, 6.52] | 2 | exceeds | exceeds |
| ICORR | cfIncEFourGenRot | 13 | 5.31 | [4.15, 6.16] | [4.15, 6.16] | 2 | exceeds | exceeds |
| ICORR | cfIncEFourHingeRot | 13 | 5.85 | [4.48, 6.69] | [4.48, 6.69] | 2 | exceeds | exceeds |
| ICORR | cfOracleModel | 13 | 2.45 | [1.94, 2.75] | [1.94, 2.75] | 2 | inconclusive | inconclusive |
| ICORR | cfOracleRotation | 13 | 1.90 | [1.47, 2.31] | [1.47, 2.31] | 2 | compatible | compatible |
| ICORR | cfOracleTask | 13 | 4.28 | [3.60, 5.95] | [3.60, 5.95] | 2 | exceeds | exceeds |
| ICORR | cfFreeOpenETwoA | 13 | 1.08 | [0.81, 1.13] | [0.81, 1.13] | 1.2 | within | within |
| ICORR | cfFreeOpenEThree | 13 | 1.04 | [0.84, 1.37] | [0.84, 1.37] | 1.2 | compatible | compatible |
| JNER | reqImuRmse | 13 | 0.76 | [0.53, 1.23] | [0.53, 1.23] |  | - | - |

14 of 14 intervals identical (both ends, rtol 1e-12).

## 2. Every row of cf_cohort, cf_oracle_cohort and the free-motion table

| Table | Estimator | Outcome | n | Median | Stored | Exact | Bound | Verdict stored | Verdict exact |
|---|---|---|---|---|---|---|---|---|---|
| cf_cohort | E1 | rmse_open_deg | 13 | 0.827 | [0.567, 0.935] | [0.567, 0.935] | 1.2 | within | within |
| cf_cohort | E2a | rmse_open_deg | 13 | 0.778 | [0.740, 0.875] | [0.740, 0.875] | 1.2 | within | within |
| cf_cohort | E2b | rmse_open_deg | 13 | 0.816 | [0.740, 0.875] | [0.740, 0.875] | 1.2 | within | within |
| cf_cohort | E3a | rmse_open_deg | 13 | 0.877 | [0.783, 1.070] | [0.783, 1.070] | 1.2 | within | within |
| cf_cohort | E3a_slerp | rmse_open_deg | 13 | 0.821 | [0.786, 1.062] | [0.786, 1.062] | 1.2 | within | within |
| cf_cohort | E3b | rmse_open_deg | 13 | 0.877 | [0.767, 1.080] | [0.767, 1.080] | 1.2 | within | within |
| cf_cohort | E3b_slerp | rmse_open_deg | 13 | 0.821 | [0.786, 1.044] | [0.786, 1.044] | 1.2 | within | within |
| cf_cohort | E1 | rmse_geo_deg | 13 | 5.279 | [3.036, 8.249] | [3.036, 8.249] |  | - | - |
| cf_cohort | E2a | rmse_geo_deg | 13 | 4.119 | [2.862, 5.845] | [2.862, 5.845] |  | - | - |
| cf_cohort | E2b | rmse_geo_deg | 13 | 4.430 | [2.858, 5.836] | [2.858, 5.836] |  | - | - |
| cf_cohort | E3a | rmse_geo_deg | 13 | 1.851 | [1.352, 2.630] | [1.352, 2.630] |  | - | - |
| cf_cohort | E3a_slerp | rmse_geo_deg | 13 | 1.293 | [1.015, 1.894] | [1.015, 1.894] |  | - | - |
| cf_cohort | E3b | rmse_geo_deg | 13 | 2.042 | [1.352, 2.640] | [1.352, 2.640] |  | - | - |
| cf_cohort | E3b_slerp | rmse_geo_deg | 13 | 1.367 | [0.975, 2.118] | [0.975, 2.118] |  | - | - |
| cf_cohort | E4gen | rmse_inc_mm | 13 | 5.203 | [4.287, 6.344] | [4.287, 6.344] | 2 | exceeds | exceeds |
| cf_cohort | E4hinge | rmse_inc_mm | 13 | 4.978 | [4.483, 6.718] | [4.483, 6.718] | 2 | exceeds | exceeds |
| cf_cohort | E4own | rmse_inc_mm | 13 | 4.819 | [3.631, 6.087] | [3.631, 6.087] | 2 | exceeds | exceeds |
| cf_cohort | E5 | rmse_inc_mm | 13 | 126.753 | [53.601, 652.671] | [53.601, 652.671] | 2 | exceeds | exceeds |
| cf_cohort | E5_causal | rmse_inc_mm | 13 | 1596.585 | [908.510, 9174.483] | [908.510, 9174.483] | 2 | exceeds | exceeds |
| cf_cohort | E6 | rmse_inc_mm | 13 | 4.280 | [3.823, 5.940] | [3.823, 5.940] | 2 | exceeds | exceeds |
| cf_cohort | E6_causal | rmse_inc_mm | 13 | 6.730 | [5.329, 8.174] | [5.329, 8.174] | 2 | exceeds | exceeds |
| cf_cohort | E4gen | rmse_inc_mm_rot | 13 | 5.309 | [4.146, 6.156] | [4.146, 6.156] | 2 | exceeds | exceeds |
| cf_cohort | E4hinge | rmse_inc_mm_rot | 13 | 5.849 | [4.483, 6.685] | [4.483, 6.685] | 2 | exceeds | exceeds |
| cf_cohort | E4own | rmse_inc_mm_rot | 13 | 4.313 | [3.409, 6.522] | [3.409, 6.522] | 2 | exceeds | exceeds |
| cf_cohort | E5 | rmse_inc_mm_rot | 13 | 126.753 | [67.089, 675.591] | [67.089, 675.591] | 2 | exceeds | exceeds |
| cf_cohort | E5_causal | rmse_inc_mm_rot | 13 | 1197.282 | [810.714, 38074.285] | [810.714, 38074.285] | 2 | exceeds | exceeds |
| cf_cohort | E6 | rmse_inc_mm_rot | 13 | 4.154 | [3.135, 6.246] | [3.135, 6.246] | 2 | exceeds | exceeds |
| cf_cohort | E6_causal | rmse_inc_mm_rot | 13 | 5.748 | [4.626, 7.848] | [4.626, 7.848] | 2 | exceeds | exceeds |
| cf_cohort | E4gen | rmse_inc_mm_trans | 13 | 5.587 | [4.888, 6.632] | [4.888, 6.632] | 2 | exceeds | exceeds |
| cf_cohort | E4hinge | rmse_inc_mm_trans | 13 | 4.927 | [4.555, 6.618] | [4.555, 6.618] | 2 | exceeds | exceeds |
| cf_cohort | E4own | rmse_inc_mm_trans | 13 | 5.115 | [4.288, 6.736] | [4.288, 6.736] | 2 | exceeds | exceeds |
| cf_cohort | E5 | rmse_inc_mm_trans | 13 | 208.129 | [69.676, 652.671] | [69.676, 652.671] | 2 | exceeds | exceeds |
| cf_cohort | E5_causal | rmse_inc_mm_trans | 13 | 2506.045 | [699.582, 9174.483] | [699.582, 9174.483] | 2 | exceeds | exceeds |
| cf_cohort | E6 | rmse_inc_mm_trans | 13 | 5.203 | [3.960, 6.404] | [3.960, 6.404] | 2 | exceeds | exceeds |
| cf_cohort | E6_causal | rmse_inc_mm_trans | 13 | 7.764 | [6.248, 8.964] | [6.248, 8.964] | 2 | exceeds | exceeds |
| cf_cohort | E3 | rmse_open_deg | 13 | 0.877 | [0.767, 1.080] | [0.767, 1.080] | 1.2 | within | within |
| cf_cohort | E3 | rmse_geo_deg | 13 | 2.042 | [1.352, 2.640] | [1.352, 2.640] |  | - | - |
| cf_cohort | E3b | det_sensitivity | 11 | 0.938 | [0.667, 1.000] | [0.667, 1.000] |  | - | - |
| cf_cohort | E3b | det_precision | 13 | 0.125 | [0.000, 0.267] | [0.000, 0.267] |  | - | - |
| cf_cohort | E1 | drift_slope_ref_dpm | 13 | -0.167 | [-0.400, 0.322] | [-0.400, 0.322] |  | - | - |
| cf_cohort | E2a | drift_slope_ref_dpm | 13 | 0.107 | [-0.216, 0.667] | [-0.216, 0.667] |  | - | - |
| cf_cohort | E2b | drift_slope_ref_dpm | 13 | 0.107 | [-0.309, 0.667] | [-0.309, 0.667] |  | - | - |
| cf_cohort | E3 | drift_slope_ref_dpm | 13 | 0.251 | [-0.116, 0.494] | [-0.031, 0.494] |  | - | - |
| cf_cohort | E3a | drift_slope_ref_dpm | 13 | 0.029 | [-0.371, 0.508] | [-0.371, 0.508] |  | - | - |
| cf_cohort | E3b | drift_slope_ref_dpm | 13 | 0.251 | [-0.116, 0.494] | [-0.031, 0.494] |  | - | - |
| cf_cohort | E1 | drift_slope_anchor_dpm | 13 | 0.126 | [-2.859, 2.433] | [-2.859, 2.433] |  | - | - |
| cf_cohort | E2a | drift_slope_anchor_dpm | 13 | 0.900 | [-1.143, 2.058] | [-1.143, 2.058] |  | - | - |
| cf_cohort | E2b | drift_slope_anchor_dpm | 13 | 0.900 | [-1.143, 2.058] | [-1.143, 2.058] |  | - | - |
| cf_cohort | E3 | drift_slope_anchor_dpm | 13 | 3.389 | [0.973, 3.644] | [0.973, 3.644] |  | - | - |
| cf_cohort | E3a | drift_slope_anchor_dpm | 13 | 3.238 | [0.958, 3.580] | [0.958, 3.580] |  | - | - |
| cf_cohort | E3b | drift_slope_anchor_dpm | 13 | 3.389 | [0.973, 3.644] | [0.973, 3.644] |  | - | - |
| cf_oracle_cohort | E4own | rmse_inc_mm | 13 | 4.819 | [3.631, 6.087] | [3.631, 6.087] | 2 | exceeds | exceeds |
| cf_oracle_cohort | X5b_model | rmse_inc_mm | 13 | 2.453 | [1.942, 2.753] | [1.942, 2.753] | 2 | inconclusive | inconclusive |
| cf_oracle_cohort | X5b_rotation | rmse_inc_mm | 13 | 1.900 | [1.474, 2.309] | [1.474, 2.309] | 2 | compatible | compatible |
| cf_oracle_cohort | X5c | rmse_inc_mm | 13 | 4.280 | [3.598, 5.947] | [3.598, 5.947] | 2 | exceeds | exceeds |
| cf_oracle_cohort | E4own | rmse_inc_mm_rot | 13 | 4.313 | [3.409, 6.522] | [3.409, 6.522] | 2 | exceeds | exceeds |
| cf_oracle_cohort | X5b_model | rmse_inc_mm_rot | 13 | 2.590 | [1.942, 2.909] | [1.942, 2.909] | 2 | inconclusive | inconclusive |
| cf_oracle_cohort | X5b_rotation | rmse_inc_mm_rot | 13 | 1.900 | [1.491, 2.309] | [1.491, 2.309] | 2 | compatible | compatible |
| cf_oracle_cohort | X5c | rmse_inc_mm_rot | 13 | 4.517 | [2.976, 6.539] | [2.976, 6.539] | 2 | exceeds | exceeds |
| cf_oracle_cohort | E4own | rmse_inc_mm_trans | 13 | 5.115 | [4.288, 6.736] | [4.288, 6.736] | 2 | exceeds | exceeds |
| cf_oracle_cohort | X5b_model | rmse_inc_mm_trans | 13 | 3.150 | [2.712, 3.556] | [2.712, 3.556] | 2 | exceeds | exceeds |
| cf_oracle_cohort | X5b_rotation | rmse_inc_mm_trans | 13 | 2.202 | [1.670, 3.012] | [1.670, 3.012] | 2 | inconclusive | inconclusive |
| cf_oracle_cohort | X5c | rmse_inc_mm_trans | 13 | 5.618 | [4.280, 6.767] | [4.280, 6.767] | 2 | exceeds | exceeds |
| cf_oracle_cohort | E4own | rmse_inc_mm__open_close | 13 | 2.862 | [2.453, 3.631] | [2.453, 3.631] |  | - | - |
| cf_oracle_cohort | X5b_model | rmse_inc_mm__open_close | 13 | 2.351 | [2.111, 3.575] | [2.111, 3.575] |  | - | - |
| cf_oracle_cohort | X5b_rotation | rmse_inc_mm__open_close | 13 | 1.156 | [1.047, 1.508] | [1.047, 1.508] |  | - | - |
| cf_oracle_cohort | X5c | rmse_inc_mm__open_close | 13 | 3.467 | [2.419, 4.204] | [2.419, 4.204] |  | - | - |
| cf_oracle_cohort | E4own | rmse_inc_mm__protrusion_retrusion | 13 | 4.943 | [4.210, 5.498] | [4.210, 5.498] |  | - | - |
| cf_oracle_cohort | X5b_model | rmse_inc_mm__protrusion_retrusion | 13 | 3.881 | [3.302, 4.557] | [3.302, 4.557] |  | - | - |
| cf_oracle_cohort | X5b_rotation | rmse_inc_mm__protrusion_retrusion | 13 | 1.255 | [1.028, 1.746] | [1.028, 1.746] |  | - | - |
| cf_oracle_cohort | X5c | rmse_inc_mm__protrusion_retrusion | 13 | 5.043 | [3.919, 5.614] | [3.919, 5.614] |  | - | - |
| cf_oracle_cohort | E4own | rmse_inc_mm__left_right | 13 | 6.172 | [3.647, 8.643] | [3.647, 8.643] |  | - | - |
| cf_oracle_cohort | X5b_model | rmse_inc_mm__left_right | 13 | 1.895 | [1.742, 2.471] | [1.742, 2.471] |  | - | - |
| cf_oracle_cohort | X5b_rotation | rmse_inc_mm__left_right | 13 | 2.667 | [2.115, 4.431] | [2.115, 4.431] |  | - | - |
| cf_oracle_cohort | X5c | rmse_inc_mm__left_right | 13 | 5.073 | [3.364, 9.934] | [3.364, 9.934] |  | - | - |
| cf_oracle_cohort | E4own | rmse_inc_mm__chewing | 13 | 4.775 | [3.117, 9.129] | [3.117, 9.129] |  | - | - |
| cf_oracle_cohort | X5b_model | rmse_inc_mm__chewing | 13 | 2.215 | [1.773, 2.703] | [1.773, 2.703] |  | - | - |
| cf_oracle_cohort | X5b_rotation | rmse_inc_mm__chewing | 13 | 2.094 | [1.844, 3.551] | [1.844, 3.551] |  | - | - |
| cf_oracle_cohort | X5c | rmse_inc_mm__chewing | 13 | 4.521 | [3.103, 6.670] | [3.103, 6.670] |  | - | - |
| cf_free_motion | E5 | rmse_inc_mm | 13 | 2744.228 | [187.245, 9250.946] | [187.245, 9250.946] | 2 | exceeds | exceeds |
| cf_free_motion | E4gen | rmse_inc_mm | 13 | 6.173 | [4.625, 7.587] | [4.625, 7.587] | 2 | exceeds | exceeds |
| cf_free_motion | E4hinge | rmse_inc_mm | 13 | 5.446 | [5.177, 6.557] | [5.177, 6.557] | 2 | exceeds | exceeds |
| cf_free_motion | E4own | rmse_inc_mm | 13 | 5.142 | [3.510, 6.523] | [3.510, 6.523] | 2 | exceeds | exceeds |
| cf_free_motion | E6 | rmse_inc_mm | 13 | 4.603 | [3.730, 6.474] | [3.730, 6.474] | 2 | exceeds | exceeds |
| cf_free_motion | E1 | rmse_open_deg | 13 | 0.619 | [0.485, 0.668] | [0.485, 0.668] | 1.2 | within | within |
| cf_free_motion | E3 | rmse_open_deg | 13 | 1.037 | [0.844, 1.373] | [0.844, 1.373] | 1.2 | compatible | compatible |
| cf_free_motion | E2a | rmse_open_deg | 13 | 1.085 | [0.809, 1.128] | [0.809, 1.128] | 1.2 | within | within |
| cf_free_motion | E2b | rmse_open_deg | 13 | 0.987 | [0.809, 1.131] | [0.809, 1.131] | 1.2 | within | within |

88 rows, 88 with the same verdict; 86 of 88 intervals identical (both ends, rtol 1e-12).

## 3. C2-E cohort table (stats_timing:c2e_cohort)

| Key | n | Median | Stored | Exact | Veto stored | Veto exact |
|---|---|---|---|---|---|---|
| h1 | 12 | -25.938 | [-52.404, 166.544] | [-58.306, 113.087] | False | False |
| h2 | 12 | 117.500 | [47.500, 142.500] | [47.500, 142.500] | False | False |
| h3 | 7 | 282.500 | [67.500, 360.000] | [67.500, 360.000] | False | False |
| p4_alpha | 11 | -8.178 | [-58.792, 81.529] | [-58.792, 81.529] | False | False |
| p6_changepoint | 12 | 118.229 | [-44.567, 344.305] | [-44.567, 344.305] | False | False |
| optical | 10 | -36.727 | [-69.582, 155.407] | [-67.030, 155.407] | False | False |
| symmetric_window | 12 | 4.696 | [-44.353, 28.494] | [-44.353, 28.494] | False | False |
| p5_chewing | 13 | 15.000 | [5.000, 95.000] | [5.000, 95.000] | False | False |
| p5_open_close | 13 | 10.000 | [-20.000, 20.000] | [-20.000, 20.000] | False | False |
| digastric | 13 | -38.182 | [-60.000, -22.026] | [-60.000, -22.026] | False | False |
| s2_h1 | 12 | -0.407 | [-0.685, -0.313] | [-0.685, -0.313] | False | False |
| s2_release_open_close | 12 | 0.943 | [0.538, 1.047] | [0.450, 1.047] | False | False |
| s2_release_chewing | 11 | 1.023 | [-0.034, 1.060] | [-0.034, 1.060] | False | False |
| decision | | | not shown | not shown | | |

H1 lower bound against delta = 17 ms: stored False, exact False.

## Verdict flips

none

## Reading

- **No verdict flips.** All 14 printed intervals (JNER `reqImuRmse`, the 13 ICORR `cf*`
  macros) are identical to the stored Monte Carlo ones at full precision: with 4000
  resamples and the study seed the Monte Carlo ends had landed on the same order statistics
  as the limit. Every ICORR verdict against 1.2 deg / 2.0 mm (section II-E) stays: E1, E2a,
  E3b and the free-motion E2a within, free-motion E3 compatible, the incisor steps exceed,
  the oracle rows inconclusive / compatible.
- Of the 102 checked stored intervals, 5 change at one end, none printed in a paper:
  the E3 (= E3b) drift slope against the reference clock (lower end -0.116 -> -0.031 deg/min,
  descriptive), and three C2-E rows: H1 [-52.4, 166.5] -> [-58.3, 113.1] ms, the optical
  cross-check lower end -69.6 -> -67.0 ms and the open-close release slope lower end
  0.538 -> 0.450. The C2-E decision ("not shown"), the H1 lower bound against delta =
  17 ms and every veto are unchanged. The C2-E table is in the release folder
  `supplementary_results/` (not in the JNER text); its H1 interval changes at r19.
- The note of j33_b7_seed_inventory.md section 5 compared with the distribution-free
  order-statistic interval [X(3), X(11)] (wider, two verdict flips); that alternative was not
  adopted. The exact BCa keeps the method the papers describe (BCa, Efron 1987) and removes
  only its resampling noise.

## Audit recipes

`scripts/audit_recompute/recipes/_common.py`: own exact implementation
(`median_boot_pmf_exact`, `median_bca_exact_ci`; rational arithmetic, no pipeline import);
`Recorder.median_ci` and the new `Recorder.median_interval` (also used by `kin._cohort_median`)
compare the interval exactly (`kind="exact"`). On a store computed before D40
(`mc_median_store`: r <= 18, v <= 16, letter suffixes included) an interval that the exact
one does not reproduce falls back to the earlier Monte Carlo check (PASS-MC); from r19 / v17
on a mismatch is a FAIL. The `seed_sensitive` list in `recompute_map.yaml` stays and then only
acts on the earlier stores. Gate on r18a after the change (`recompute_used.py`, own CSVs in the
scratchpad, the store's audit files untouched):

- ICORR 81 macros: 81 PASS (before 52 PASS, 28 PASS-MC, 1 PASS-SEED42); every BCa median
  reproduces exactly, including `cfDetPrecision`.
- JNER 238 macros: 210 PASS, 2 PASS-MC, 3 PASS-SEED42, 15 NO-RECOMPUTE-NEEDED, **8 FAIL**
  (before 199 PASS, 20 PASS-MC, 4 PASS-SEED42, 15 NO-RECOMPUTE-NEEDED). 18 BCa-median keys
  went from PASS-MC / PASS-SEED42 to exact PASS (`reqImuRmse`, `latLosoEmgImu`, ...); the
  remaining PASS-SEED42 keys (`leadOpenFirst`, `leadChewDrive`, `tmjInvivoPlausibleRatio`)
  are the r18a intervals the exact one does not reproduce, checked by the fallback. The 8
  FAIL are the `leadNull*` keys: their J32 check re-runs `scripts/audit_recompute/
  c2_null_period.py` with the current code and requires the stored audit file
  `c2_null_period_r18a.parquet` to come out identical; that script calls `describe(stat=
  "median")` for its `mn_ci_lo` / `mn_ci_hi` columns, and 3 of 72 cells now change by one
  order statistic. The macros themselves read `c2_null_period_desc` (medians, no interval)
  and are unchanged. These FAILs clear when the audit file is regenerated for r19a; the
  check was not relaxed.
- Sensors 177 macros: no BCa-median key; counts unchanged except `clockDriftPOne` /
  `clockDriftPTwo` (NO-RECOMPUTE-NEEDED -> PASS, parallel J33 work). The 16 transport FAIL
  (`const` stage of the bound macros) and 16 TODO are in the stored v16 audit file as well.

## Addendum 2026-11-25

The tables checked above did not include `requirements:requirements`. Its row `lead_first_ms`
(the opening-lead design value of tabRequirementsIntent) changed in the r19a re-run at the lower
end of its interval, from 74.4 to 13.6 ms (upper end unchanged). That table is in the release's
supplementary results and is not printed in a manuscript, and no bound or verdict uses that
interval. The change-log entry D40 names it.
