# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""J33 B4/B7: the audit intermediates the validation stages store next to their results
(ref_sync's clock windows are covered in test_v_study), and the study seed in place of the
literal seeds."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from biomech.validation import evaluate as EV
from biomech.validation import fusion as VF
from biomech.validation import selection as SEL
from biomech.validation import trueness as TR
from biomech.validation.kinematics import mask_of


# -- ref_fusion -------------------------------------------------------------------------------
def test_dropout_gap_ids_number_the_runs():
    t = np.arange(0.0, 20.0, 0.025)
    dm = VF.dropout_masks(t, [(1.0, 9.0)], lengths=(0.5,))[0.5]
    gid = EV._dropout_gap_ids(dm, offset=3)
    assert (gid[~dm] == -1).all() and (gid[dm] >= 3).all()
    runs = np.flatnonzero(np.diff(np.r_[0, dm.astype(int), 0]))
    assert len(np.unique(gid[dm])) == len(runs) // 2
    for k, (a, b) in enumerate(zip(runs[::2], runs[1::2])):
        assert (gid[a:b] == 3 + k).all()


@pytest.fixture(scope="module")
def fusion_ctx():
    from test_v_fusion import T0_US, _FakeSession

    sd = _FakeSession()
    tf = sd.t_rel + T0_US * 1e-6
    ct_ok = np.isfinite(sd._opt.poses["ct"].reshape(len(tf), -1)).all(1)
    win = SEL.sync_windows(sd.phases, tf, ct_ok)
    held = SEL.movement_intervals(sd.phases, tf, ct_ok)
    chew = [h for h in held if h.name == "chewing"][0]
    train = win + [h for h in held if h.name in ("open_close", "free_motion")]
    return VF.prepare(sd, {"seed": 0}, lambda t: mask_of(t, train),
                      lambda t: mask_of(t, [chew]))


def test_heading_residual_series_carries_the_fitted_drift(fusion_ctx):
    """The per-frame heading residual with the drift left out has the slope that the fit's
    ``drift_heading_deg_min`` reports (the fit is joint and robust: a check, not an
    identity), on the training frames only."""
    ctx = fusion_ctx
    for name, b in ctx.bodies.items():
        cal = b.calibration
        t, h = EV.heading_residual_series(cal, ctx.t_frames_s, b.R_opt, b.imu, ctx.train_mask)
        assert len(t) == len(h) > 100 and np.isfinite(h).mean() > 0.9
        assert set(np.searchsorted(ctx.t_frames_s, t)) <= set(np.flatnonzero(ctx.train_mask))
        assert len(t) == cal.n_train                     # before calibrate's subsample
        tau, ok = t - cal.t_ref_s, np.isfinite(h)
        for _ in range(3):                               # line with 5-MAD rejection (flips)
            c = np.polyfit(tau[ok], h[ok], 1)
            r = h - np.polyval(c, tau)
            ok = np.isfinite(h) & (np.abs(r) < 5 * 1.4826 * np.nanmedian(np.abs(r[ok])))
        assert abs(cal.drift_heading_deg_min) > 1.0                          # simulated 1.5
        assert c[0] * 60.0 == pytest.approx(cal.drift_heading_deg_min, abs=0.05), name


# -- ref_trueness -----------------------------------------------------------------------------
def test_pnp_precision_samples_reproduce_the_precision_table():
    rng = np.random.default_rng(3)
    takes = []
    for i, (ori, dist) in enumerate((("frontal", "far"), ("lateral", "far"), ("frontal", "near"))):
        t = np.arange(0.0, 30.0, 0.025)
        p = np.array([0.0, 0.0, 400.0]) + 0.01 * t[:, None] + rng.normal(0, 0.05 * (i + 1),
                                                                         (len(t), 3))
        p[rng.random(len(t)) < 0.05] = np.nan                                # lost frames
        takes.append(TR.PrecisionSamples("jtsmm_pnp", dist, t, p, ori, f"leaf_{i}"))
    takes.append(TR.PrecisionSamples("jtsmm_pnp", "far", np.arange(5.0), np.zeros((5, 3)),
                                     "lateral", "short"))                    # < 10 samples
    tab, _ = TR.precision_metrics(takes, 1.0)
    pk, arr = TR.pnp_precision_samples(takes)
    assert list(pk["take"]) == list(range(len(takes))) and list(pk["source"]) == list(tab["source"])
    redo = [TR.PrecisionSamples(r.system, r.distance, arr[f"{r.array_key}__t_s"],
                                arr[f"{r.array_key}__p_mm"], r.orientation, r.source)
            for r in pk.itertuples()]
    tab2, _ = TR.precision_metrics(redo, 1.0)
    pd.testing.assert_frame_equal(tab, tab2)                                 # exact
    assert arr["pnp_precision__00__p_mm"].dtype == np.float64


# -- B7: literal seeds replaced by the study seed ----------------------------------------------
def test_mounting_audit_needs_the_seed():
    from biomech.validation import diagnostics as DG
    from biomech.qc import stereo_cal as SC

    # J33 B7 (2026-11-23): the stereo thinning seed is seeds.stereo_thin, not a stage parameter
    assert DG.DEFAULTS["seed"] is None and "seed" not in SC.DEFAULTS
    with pytest.raises(ValueError, match="seed"):
        DG._seed(dict(DG.DEFAULTS))
    assert DG._seed({**DG.DEFAULTS, "seed": 42}) == 42


def test_ref_fusion_requires_the_study_seed():
    import inspect

    sig = inspect.signature(EV.run_ref_fusion)
    for name in ("seed", "align_seed"):
        assert sig.parameters[name].default is inspect.Parameter.empty
        assert sig.parameters[name].kind is inspect.Parameter.KEYWORD_ONLY
