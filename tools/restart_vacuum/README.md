# Restartable vacuum execution

This separate instrument preserves the historical selected run. A replacement
recomputes all 42 cells with the original schedule, clocks, grids, tolerances
and assessment rules. It does not combine historical and new qualification.

Each BDF checkpoint stores accepted-step history, adaptive state, sample vectors
and the matrix used by the cached LU factorization. Restoration rebuilds that
factorization without resetting the integrator order. SciPy 1.15.3 is required;
the registration pins source, interpreter, dependencies and native libraries.

SQLite WAL with synchronous FULL atomically publishes checkpoints. Only the
latest BDF state is replaceable; completed evidence is immutable and a hash
journal records replacements. One worker holds a filesystem lock. Numerical
failures are terminal; operational interruption permits automatic recovery.
Corruption or source/environment drift stops execution. Hashes detect drift,
not deliberate rewriting. Storage must honor fsync; use persistent local disk.
Back up a stopped run or use SQLite's backup API, never copy only the live main
database while omitting its WAL.

Checkpoints occur after 30 seconds or 1000 accepted steps, whichever comes first,
at an accepted-step boundary. One in-flight step can take longer. SIGINT/SIGTERM
requests a checkpoint after the current step. A hard kill loses work since the
last committed checkpoint. Ground preparation and certificates are cached on
completion; unfinished preparation is recomputed. This is not a hard bound on
lost wall time outside BDF.

Run from the repository root with the pinned virtual environment:

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
/home/nick/codex/vacuum-venv/bin/python -m unittest discover -s tools/restart_vacuum -p 'test_*.py' -v
/home/nick/codex/vacuum-venv/bin/python tools/restart_vacuum/runner.py prepare --scope calibration --spec /tmp/vacuum-calibration.json
/home/nick/codex/vacuum-venv/bin/python tools/restart_vacuum/runner.py init --spec /tmp/vacuum-calibration.json --directory /tmp/vacuum-calibration
/home/nick/codex/vacuum-venv/bin/python tools/restart_vacuum/runner.py run --spec /tmp/vacuum-calibration.json --directory /tmp/vacuum-calibration
/home/nick/codex/vacuum-venv/bin/python tools/restart_vacuum/runner.py verify --spec /tmp/vacuum-calibration.json --directory /tmp/vacuum-calibration
```

Use fresh paths for prepare/init. To recover, repeat run against the same
specification and directory. A finished run replays retained cells without
integrating again. Verify checks the complete inventory and stored arithmetic.
An incomplete run cannot acquire a complete verification verdict.

Replacement prepare uses `--scope replacement`. Commit that registration and
all pinned files before check/init/run; supply the full commit with
`--registration-commit`. State must be outside /tmp and /run. The historical
selected-run directory is forbidden. A service must invoke run on the existing
directory, never init on every boot. Exit 78 denotes a recovery integrity or
configuration failure and must not be automatically retried.

`vacuum-restart.service` is the machine-specific user service. Its environment
file at `/home/nick/codex/vacuum-state/service.env` records
`VACUUM_REGISTRATION_COMMIT=<full commit>`. Install and enable the unit and keep
user lingering enabled for startup without login. The unit deliberately requires
`/home/nick/codex/vacuum-state/launch-authorized` before it can compute. Once the
registration is checked and the replacement database initialized, creating that
marker and starting the service launches the run. Keep the marker for automatic
boot recovery. Remove it and stop the service to keep the run paused across boots.
`systemctl --user stop vacuum-restart` requests graceful checkpointing; after
120 seconds shutdown may kill the current step and retain the preceding checkpoint.
Inspect `journalctl --user -u vacuum-restart` for logs. Exit 78 stops retrying;
diagnose the integrity/configuration failure before any explicit restart.

Calibration and restart tests do not predict target runtime. These are finite
rotor observations, not a uniform Yang–Mills gap proof.

Strict free fixtures exhibit very small accepted steps even at early times.
The equivalence tests use a short free strict calibration interval, with full
interval deformed strict comparisons. They do not establish practical runtime
for the target schedule. `demonstrate.py DIRECTORY` is a calibration-only
service probe: after its first durable checkpoint it deliberately sends itself
SIGKILL; the next invocation resumes, verifies and exits successfully. Run it
only against a freshly initialized calibration database, under a service with
Restart=on-failure and RestartPreventExitStatus=78.
