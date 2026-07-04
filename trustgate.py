# SPDX-License-Identifier: Apache-2.0
"""TrustGate — a decision gatekeeper composed from library-backed guarantees.

Two guarantees, two provenances, one running system:

- SET CONSTRUCTION: split conformal prediction from the claims library
  (THM-CONF-004, vendored byte-exact in lib/thm_conf_004/ — the exact
  finite-sample coverage identity behind it is machine-checked in
  THM-CONF-001). Every answer ships as an interval that covers the truth
  with probability >= 1 - alpha under exchangeability.
- SELF-MONITORING: the anytime-valid confidence sequence from
  REMORA-research (CLAIM-011, vendored byte-exact in lib/claim_011/).
  TrustGate watches its OWN miscoverage rate continuously and may alarm at
  any data-dependent time without breaking validity — the peeking problem
  the REM-020 gate solved, now reused as a library component.

The run is fully deterministic (seeded), writes its evidence artifact, and
this repo's own vericlaim gate binds every reported number to it. The demo
also recomputes CLAIM-011's registered bound from the imported artifact with
the vendored code — the provenance chain exercised end to end.

    python3 trustgate.py
"""
from __future__ import annotations

import json
import random
import sys
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "lib" / "thm_conf_004" / "theorems"))
sys.path.insert(0, str(HERE / "lib" / "claim_011" / "remora" / "selective"))
from confidence_sequence import (  # noqa: E402  (REMORA CLAIM-011, vendored)
    bernoulli_upper_confidence_sequence,
)
from conformal import conformal_quantile  # noqa: E402  (THM-CONF-004, vendored)

ALPHA = Fraction(1, 10)      # conformal miscoverage target
MONITOR_ALPHA = 0.05         # anytime-valid confidence level
CERTIFY_THRESHOLD = 0.20     # certify once the FA-rate upper bound drops below
ALARM_THRESHOLD = 0.50       # alarm if we cannot even rule out a coin-flip rate
N_CAL, N_ROUNDS, SEED = 99, 400, 20260705


def model_predict(x: float) -> float:
    """The 'model' under guard: a fixed linear predictor (never refit —
    refitting on calibration data would void exchangeability)."""
    return 2.0 * x + 1.0


def draw(rng: random.Random) -> tuple[float, float]:
    x = rng.uniform(0, 10)
    y = 2.0 * x + 1.0 + rng.gauss(0, 1.5)   # truth = model + noise
    return x, y


def main() -> int:
    rng = random.Random(SEED)
    cal_scores = []
    for _ in range(N_CAL):
        x, y = draw(rng)
        cal_scores.append(abs(y - model_predict(x)))
    q = conformal_quantile(cal_scores, ALPHA)
    assert q is not None

    misses = 0
    bound_path = []
    certified_round = None   # first data-dependent time the gate may close —
    alarm_round = None       # legal to decide here ONLY because the bound is
    for n in range(1, N_ROUNDS + 1):        # time-uniform (CLAIM-011's point)
        x, y = draw(rng)
        interval = (model_predict(x) - q, model_predict(x) + q)
        covered = interval[0] <= y <= interval[1]
        if not covered:
            misses += 1
        ub = bernoulli_upper_confidence_sequence(k=misses, n=n,
                                                 alpha=MONITOR_ALPHA)
        bound_path.append(round(ub, 6))
        if certified_round is None and ub < CERTIFY_THRESHOLD:
            certified_round = n
        if alarm_round is None and ub > ALARM_THRESHOLD and n >= 30:
            alarm_round = n

    coverage = Fraction(N_ROUNDS - misses, N_ROUNDS)

    # provenance cross-check: recompute CLAIM-011's registered number from
    # the IMPORTED artifact using the VENDORED code — must match exactly.
    imported = json.loads((HERE / "claims" / "imported"
                           / "CLAIM-011-724d6fe765b0" / "artifacts" / "results"
                           / "far_confidence_sequence_v1.json").read_text())
    recomputed = bernoulli_upper_confidence_sequence(
        k=imported["k_events"], n=imported["n_trials"],
        alpha=imported["alpha"])
    if abs(recomputed - imported["time_uniform_upper_bound"]) > 1e-12:
        print("[FAIL] imported CLAIM-011 artifact does not reproduce")
        return 1

    artifact = {
        "schema": "trustgate_run_v1",
        "seed": SEED,
        "alpha_conformal": str(ALPHA),
        "alpha_monitor": MONITOR_ALPHA,
        "n_calibration": N_CAL,
        "n_rounds": N_ROUNDS,
        "conformal_quantile": round(q, 6),
        "misses": misses,
        "coverage": str(coverage),
        "coverage_float": round(float(coverage), 4),
        "coverage_target": str(1 - ALPHA),
        "coverage_met": coverage >= 1 - ALPHA,
        "final_fa_upper_bound": bound_path[-1],
        "certify_threshold": CERTIFY_THRESHOLD,
        "certified_round": certified_round,
        "alarm_threshold": ALARM_THRESHOLD,
        "alarm_round": alarm_round,
        "claim011_crosscheck_exact": True,
    }
    out = HERE / "artifacts" / "trustgate_run.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(artifact, indent=2, sort_keys=True) + "\n")
    try:
        sys.path.insert(0, "/Users/stian/vericlaim")
        from vericlaim.provenance import stamp
        stamp(out, script="python3 trustgate.py")
    except ImportError:
        pass
    print(f"[OK] {N_ROUNDS} rounds: coverage {coverage} "
          f"(target >= {1 - ALPHA}), misses {misses}, final anytime FA "
          f"bound {bound_path[-1]}, certified at round {certified_round}, "
          f"alarm: {'round ' + str(alarm_round) if alarm_round else 'never'}")
    print("[OK] CLAIM-011 artifact recomputed exactly with vendored code")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
