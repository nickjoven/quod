# Liveness

A read-only, single-page local process dashboard with a sparse, 32-bit-inspired
palette, square controls, monospace typography, and CPU history charts.
Python 3.10+ on Linux or WSL; no packages, build step, or external assets.

## Process aquarium

The aquarium has a fixed isometric camera and stays in the viewport as the
page scrolls. It occupies a separate side column on desktop and docks at the
bottom on narrow screens, with page padding so the last rows remain reachable.
Up to 12 processes appear as fish, prioritizing the vacuum processes and then
CPU usage. Lime identifies the solver; gold identifies the aquarium or monitor.
Select a fish with the mouse or keyboard to filter the process register.

Swimming speed reflects sampled CPU usage with a small decorative idle drift;
it does not measure solver convergence. Stopped/zombie processes stay still.
Fish dim and freeze when the feed is stale or paused. The system reduced-motion
preference disables swimming. The tank is native SVG with a fixed projection,
not an external image or a rotatable 3D camera.

## Run

From the repository root:

```sh
python3 tools/liveness/server.py
```

Open http://localhost:8765. Stop the server with Ctrl+C.
Use `--port 8766` for another port or repeat `--pid 1234` to filter to selected
PIDs plus recognized vacuum processes. By default all readable processes
owned by the current user are listed. Run on the same host/process namespace
as the workload; an isolated sandbox cannot see host processes.

## Meaning of readings

CPU is the change in process CPU time between HTTP samples, with one core
equal to 100%; multithreaded processes can exceed 100%. The first reading is
unavailable. Memory is resident memory, not total allocation. Identity includes
the kernel start time to distinguish PID reuse. Charts retain 60 observations
in browser memory. Pause freezes the feed; it does not pause any process.

By default, vacuum counts and saved integration time come from the replacement
SQLite database under `/home/nick/codex/vacuum-state/replacement`. The reader
opens a read-only WAL snapshot without the solver's writer lock. It reads small
journal metadata, not the large BDF state arrays. The view shows retained cells,
checkpoint age, accepted steps, grid/tolerance, execution attempts, and the
latest saved stage. The progress bar covers one propagation, not total runtime;
it is not an ETA. This telemetry is not a full numerical or integrity audit.
Missing files and disconnected feeds are explicit. Use `--database PATH` for
another restart database, or `--legacy` for the old run index/monitor feed.
The app never invokes, restarts, samples stacks, or changes the solver.

`vacuum-aquarium.service` keeps the loopback dashboard running across logouts and
boots when installed as a user service with lingering enabled. It runs separately
from `vacuum-restart.service`; stopping the dashboard does not stop computation.

## Local access

The server binds only to IPv4 loopback, validates the Host header, exposes two
fixed read-only routes, and does not transmit command arguments or environment
variables. No external services or browser storage are used.

## Verify

```sh
python3 -m unittest discover -s tools/liveness -p 'test_*.py'
```
