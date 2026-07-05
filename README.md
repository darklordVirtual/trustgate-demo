# Would you ship an AI decision you can't defend?

TrustGate is a working decision gate where every accept, every abstention and
every reported number can be traced to verified evidence — because its
guarantees were **imported, not asserted**: conformal prediction from a
machine-checked theorem library, self-monitoring from REMORA's audited
statistics. Edit one vendored line and the test suite fails. Change one
reported number and CI fails. That is the demo.

A demo of programming WITH the claims library: two guarantees from two
different gate-verified projects, composed into one running system, itself a
gated vericlaim project whose measurements feed back into the library.

**The composition:**
- Prediction sets from **split conformal prediction** — code vendored
  byte-exact from library claim `THM-CONF-004` (claimlib-seeds); the exact
  finite-sample coverage identity behind it is machine-checked in
  `THM-CONF-001`, and the founding literature is hash-locked in the bundle.
- Continuous self-monitoring via the **anytime-valid confidence sequence**
  from `CLAIM-011` (REMORA-research) — the REM-020 discipline reused as a
  library component, with the Ville/Howard/Ramdas literature attached.

Every import is hash-locked through this repo's own gate; editing any
vendored line fails `pytest`; every number below is bound to the run
artifact.

## The run (seeded, deterministic — `python3 trustgate.py`)

<!-- claim:DEMO-001 coverage_float misses n -->
Across 400 rounds the conformal intervals achieved empirical coverage of
<!-- v:DEMO-001.coverage_float -->0.9325 against the 0.9 target, with
<!-- v:DEMO-001.misses -->27 misses.

<!-- claim:DEMO-002 certified_round final_fa_upper_bound -->
The self-monitor certified the run at round
<!-- v:DEMO-002.certified_round -->94 — a data-dependent stopping time that
is statistically legal only because the bound is time-uniform — and the
miscoverage upper bound ended at
<!-- v:DEMO-002.final_fa_upper_bound -->0.121866.

<!-- claim:DEMO-003 n_trials -->
Provenance chain exercised end to end: the imported REMORA artifact (0 false
accepts in 168 cycles) reproduces exactly under the vendored code.

## Verify everything yourself

```
PYTHONPATH=<vericlaim> python3 -m vericlaim   # gate: register/artifacts/docs agree
python3 -m pytest tests/                      # binding tests: vendored code untouched
python3 trustgate.py                          # rerun the evidence
```
