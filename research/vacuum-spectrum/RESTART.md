# Replacement run checkpoint

## Live launch update

The user authorized long-lived execution and aquarium visibility after the
checkpoint below. The solver service started on 2026-09-15 at 23:52:58 EDT;
the launch marker now exists. Both `vacuum-restart.service` and
`vacuum-aquarium.service` are enabled and run under the lingering user manager.
Open http://localhost:8765 on this machine for the read-only aquarium. It shows
the replacement database's committed checkpoints and live host process activity.
`restart-launch.json` is a point-in-time observation, not a current status file.

Routine operation:

```sh
systemctl --user show vacuum-restart.service vacuum-aquarium.service -p ActiveState -p MainPID
journalctl --user -u vacuum-restart.service -f
journalctl --user -u vacuum-aquarium.service -n 20
```

The aquarium has six passing tests, including simultaneous WAL reader/writer
behavior. Live desktop and mobile browser checks showed no JavaScript errors
or horizontal page overflow. Its service can restart independently of the
solver. Only the dashboard and this handoff changed after launch; registered
numerical source files remain frozen.

The remaining sections describe the earlier, unstarted checkpoint.

The interrupted selected run remains historical evidence: 21 completed SU(2)
cells, one interrupted U(1) cell, and 20 unattempted cells. No replacement
target cell has been executed. This checkpoint prepares a new, separately
registered 42-cell run on the new machine.

## Recovery and evidence

`restart-registration.json` pins the original target schedule and assessment
rules, the separate restart adapter, CPython 3.12.3, package versions, native
numerical libraries, and single-thread settings. It requires its complete Git
commit before replacement initialization or execution. The old registration
and numerical source files are unchanged.

The adapter preserves BDF history and cached factorization inputs at accepted
steps. Checkpoints are committed every 30 seconds or 1000 accepted steps,
whichever comes first, plus the current step. Completed preparation, raw
propagations and cell outcomes are retained. SQLite FULL/WAL transactions and
an exclusive worker lock protect recovery. Integrity or environment drift
stops the runner; numerical failures are retained and never silently retried.

Validation evidence:

- `restart-validation.txt`: all 11 restart tests passed. Coverage includes
  repeated restoration with bitwise output/counter equality, reference-solver
  and dense-spectrum comparisons, SIGKILL and cold-process restoration,
  graceful checkpoint stop, disk failure, corruption, exclusive locking,
  full-cell recovery/replay, frozen registration checks, failed controls,
  and terminal numerical failures without retry.
- `restart-service-probe.txt`: the real user service manager observed the
  calibration probe's deliberate SIGKILL, automatically restarted it, and
  the restarted process completed both cells with verified stored evidence.
- `restart-calibration/`: SQLite backup and frozen specification of that
  completed service probe. Both scientific outcomes are **unresolved**;
  verified recovery does not imply qualifying numerical evidence.
- `restart-historical-regression.txt`: 231 historical tests ran; 218 passed,
  one completion-only test skipped, and 12 errors reflect this new context.
  Eight completion-monitor tests require the old branch to match its origin
  upstream. Four historical draft-contract tests reject Python 3.12.3 because
  the archived environment pins 3.10.12. These contracts were not rewritten
  to make the historical suite green. The old publication monitor is not used
  by this replacement service.

Strict free fixtures can be extremely slow even early in integration (a
diagnostic checkpoint recorded over 300,000 steps by time 0.0078). The strict
free equivalence tests use a short calibration interval; deformed strict
tests retain the full interval. No target time, tolerance or error budget was
changed. Neither those tests nor the small service probe predicts production
runtime. Restart support limits lost BDF work, not total compute time.

## Machine setup and launch boundary

The machine-specific unit is `tools/restart_vacuum/vacuum-restart.service`.
`restart-machine-setup.json` records the checked registration commit, installed
service links, launch-guard test and empty replacement database inventory.
It uses `/home/nick/codex/vacuum-venv/bin/python`, persistent state under
`/home/nick/codex/vacuum-state/replacement`, and the registration commit in
`/home/nick/codex/vacuum-state/service.env`. User lingering is enabled, allowing
boot startup without login. The service requires a `launch-authorized` marker
in the state directory. This checkpoint leaves that marker absent.

After the registration commit is checked and the empty replacement store is
initialized, the launch commands are:

```sh
touch /home/nick/codex/vacuum-state/launch-authorized
systemctl --user start vacuum-restart.service
journalctl --user -u vacuum-restart.service -f
```

The enabled service resumes automatically after reboot while that marker
exists. To pause across boots, remove the marker and stop the service.
Stopping requests a checkpoint; after the 120-second service shutdown timeout,
an unfinished step may be killed and the preceding durable checkpoint remains.
Exit 78 is a configuration/integrity failure and prevents automatic retries.
No actual machine reboot was performed during validation; cold-process and
service-restart recovery were exercised.

Use the runner's `verify` command after completion. Its result is an independent
stored-arithmetic replay, not authentication of execution. Back up the stopped
database or use SQLite's backup API; copying the live main file without its WAL
is unsafe. Completed replacement results need their own report/publication
step; this service does not invoke the historical auto-publication monitor.

## Workflow reuse

The inspected quod main snapshot `262850735cdf87a705b83a247bd51ad3bb0e9591`
supports freezing sources before execution, computing status from gates, and
testing both positive and negative controls. Its corpus walker resumes from
durable records, but its policy of skipping a stalled declaration is not
appropriate for this fixed numerical schedule. Lemma's evidence-ledger and
censored-observation conventions reinforce retained failures and explicit
interruption status; its learned models are not part of this solver. No merge
of main or new learned stopping rule was introduced.

Finite rotor results remain separate from Lean theorem claims and establish
no uniform Yang–Mills gap proof.
