"""Separately registered restartable execution; historical selected-run is read-only."""
import argparse
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timezone
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import signal
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
DIRECTORY = ROOT / 'research/vacuum-spectrum'
sys.path.insert(0, str(ROOT / 'scripts'))
import vacuum_registered_run as registered
import vacuum_run_envelope as core
import bdf
from store import Store, RecoveryError, digest, encoded, require, sync_directory, writer

THREADS = ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS')
STOPPING = False


def stop_requested(signum, frame):
    global STOPPING
    STOPPING = True


def source_hashes():
    paths = {ROOT / p for p in registered.sources()}
    paths.update(Path(__file__).parent.glob('*.py'))
    paths.update(Path(__file__).parent.glob('*.service'))
    paths.add(Path(__file__).parent / 'README.md')
    paths.update(DIRECTORY / n for n in registered.BASELINES)
    paths.add(DIRECTORY / 'selected-registration.json')
    return {str(p.relative_to(ROOT)): digest(p.read_bytes()) for p in sorted(paths)}


def environment():
    """Pin interpreter, native numerical libraries and BLAS as well as versions."""
    import numpy
    import scipy
    site = Path(numpy.__file__).resolve().parent.parent
    native = set()
    for name in ('numpy', 'scipy', 'numpy.libs', 'scipy.libs'):
        native.update((site / name).rglob('*.so*'))
    return {'python': platform.python_version(), 'implementation': platform.python_implementation(),
            'machine': platform.machine(), 'byteorder': sys.byteorder,
            'packages': {name: version(name) for name in
                         (*registered.contract.PACKAGES, 'sympy', 'mpmath')},
            'python_binary_sha256': digest(Path(sys.executable).resolve().read_bytes()),
            'native_sha256': {str(p.relative_to(site)): digest(p.read_bytes()) for p in sorted(native)},
            'bdf_implementation': bdf.implementation(),
            'threads': {name: os.environ.get(name) for name in THREADS}}


def schedule(scope):
    if scope == 'replacement':
        original = json.loads((DIRECTORY / 'selected-registration.json').read_text())
        return {k: deepcopy(original[k]) for k in ('cells', 'tau', 'tolerances', 'protocol')}
    require(scope == 'calibration', 'unknown execution scope')
    return {'cells': [{'id': theory + '-restart-calibration', 'theory': theory,
                       'g': '1', 'eta': '0', 'cutoffs': [4, 8], 'grids': [32, 64]}
                      for theory in ('SU2', 'U1')],
            'tau': ['0', '1/2', '1'], 'tolerances': [[1e-10, 1e-14]],
            'protocol': {'scope': 'fixed free calibration; no target observations'}}


def specification(scope, *, include_environment=True):
    require(all(os.environ.get(k) == '1' for k in THREADS), 'set all three BLAS/OpenMP thread variables to 1')
    return {'format': 'vacuum-restart-registration-v1', 'scope': scope,
            'schedule': schedule(scope), 'environment': environment() if include_environment else None,
            'sources': source_hashes(),
            'recovery': {'checkpoint_seconds': 30., 'checkpoint_steps': 1000,
                         'automatic_interruption_recovery': True,
                         'numerical_failures': 'terminal; never retried',
                         'checkpoint_loss_limit': '30 seconds or 1000 accepted steps, plus an in-flight solver step',
                         'storage': 'SQLite WAL synchronous FULL; immutable outcomes; latest BDF state plus hash journal'},
            'historical_evidence': {'path': 'research/vacuum-spectrum/selected-run',
                                    'policy': 'preserve; no mixed old/new qualification; replacement recomputes all 42 cells'},
            'qualification': 'existing whole-cell arithmetic replay and full schedule; no budget, clock or tolerance changes',
            'limitations': 'finite-rotor characterization; no uniform Yang-Mills gap proof; hashes are not execution authentication'}


def validate(spec, *, full_environment=True):
    # Reconstruct all policy and schedule fields; do not accept a mutable target list.
    if full_environment:
        expected = specification(spec['scope'])
    else:
        expected = dict(specification(spec['scope'], include_environment=False), environment=spec['environment'])
        require(all(os.environ.get(k) == '1' for k in THREADS), 'thread drift')
    require(spec == expected, 'registration/source/environment drift')


def committed(spec, path, commit):
    validate(spec)
    require(commit is not None and len(commit) == 40 and all(c in '0123456789abcdef' for c in commit),
            'full registration commit required for replacement execution')
    path = path.resolve()
    require(path.is_relative_to(ROOT), 'registration must be in this repository')
    def blob(p):
        return subprocess.check_output(['git', 'show', commit + ':' + str(p)], cwd=ROOT)
    require(blob(path.relative_to(ROOT)) == path.read_bytes(), 'registration is not identical to committed document')
    for p, sha in spec['sources'].items():
        require(digest(blob(p)) == sha, 'source absent from registration commit: ' + p)


def memo(store, key, function):
    """Persist completed preparation/results and numerical failures before reuse."""
    def call(*args, **kwargs):
        inputs = core.certificates.encode({'args': args, 'kwargs': kwargs})
        signature = digest(encoded(inputs))
        record_key = 'cache/' + key + '/' + signature
        saved = store.get(record_key)
        if saved:
            require(saved['input_sha256'] == signature, 'cached input drift')
            if saved['status'] == 'failed':
                raise RuntimeError(saved['reason'])
            return deepcopy(saved['result'])
        require(not STOPPING, 'operator stop before next computation')
        try:
            result = core.certificates.encode(function(*args, **kwargs))
        except Exception as exc:
            store.put(record_key, {'status': 'failed', 'input_sha256': signature,
                                   'reason': f'{type(exc).__name__}: {exc}'})
            raise
        store.put(record_key, {'status': 'completed', 'input_sha256': signature, 'result': result})
        return deepcopy(result)
    return call


@contextmanager
def durable_kernels(store, cell_id, recovery):
    """Scoped to one sequential worker; frozen original modules stay unchanged."""
    replacements = [(core.scalar, 'run', 'scalar'),
                    (core.certificates, 'calculate', 'certificate'),
                    (core, 'retime', 'retime'),
                    (core.temporal, 'angle_refined', 'ground-su2'),
                    (core.temporal.u1, 'angle', 'ground-u1')]
    originals = []
    for module, name, label in replacements:
        original = getattr(module, name)
        originals.append((module, name, original))
        setattr(module, name, memo(store, cell_id + '/' + label, original))
    original_propagate = core.temporal.evolution.propagate
    ordinal = 0
    def propagate(*args, **kwargs):
        nonlocal ordinal
        # Fixed call order follows registered grid/tolerance order. Input identity
        # is additionally checked inside the checkpoint before any restoration.
        key = cell_id + '/' + str(ordinal)
        ordinal += 1
        return bdf.propagate(*args, **kwargs, store=store, key=key,
                             checkpoint_seconds=recovery['checkpoint_seconds'],
                             checkpoint_steps=recovery['checkpoint_steps'], stopping=lambda: STOPPING)
    core.temporal.evolution.propagate = propagate
    try:
        yield
    finally:
        core.temporal.evolution.propagate = original_propagate
        for module, name, original in reversed(originals):
            setattr(module, name, original)


def execute(store, spec):
    validate(spec)
    require(store.get('spec') == spec, 'database registration mismatch')
    manifest = spec['schedule']
    controls = store.get('controls')
    if controls is None:
        require(not STOPPING, 'operator stop')
        controls = core.control_preflight()
        store.put('controls', controls)
    check_controls(controls)
    # Every invocation records an operational attempt, including automatic boot
    # recovery. A prior unfinished attempt is not relabelled a numerical failure.
    attempt = len(store.keys('attempt/'))
    store.put(f'attempt/{attempt:06d}', {'utc': datetime.now(timezone.utc).isoformat(),
                                      'policy': 'automatic recovery authorized by frozen registration',
                                      'prior_attempts': attempt})
    for number, cell_spec in enumerate(manifest['cells']):
        validate(spec, full_environment=False)
        key = f'cell/{number:02d}'
        saved = store.get(key)
        if saved is not None:
            require(registered.assess(cell_spec, saved['cell'], manifest) == saved['verification'],
                    'completed cell fails independent replay')
            continue
        require(not STOPPING, 'operator stop before next cell')
        with durable_kernels(store, f'{number:02d}', spec['recovery']):
            def checkpoint(cell):
                value = core.certificates.encode(cell)
                # Deterministic reevaluation can revisit an earlier snapshot;
                # preserve it by content identity without replacing evidence.
                store.put('snapshot/' + f'{number:02d}/' + digest(encoded(value)), value)
            cell, verdict = registered.execute_cell(cell_spec, manifest, checkpoint)
        store.put(key, {'cell': cell, 'verification': verdict})
        require(verdict['status'] == 'verified', 'cell retained but arithmetic replay failed')
        print(json.dumps({'cell': number + 1, 'id': cell_spec['id'], 'outcome': verdict['outcome']}), flush=True)
    validate(spec)
    verdict = verify(store, spec)
    store.put('completion', verdict)
    return verdict


def check_controls(controls):
    try:
        require(controls is not None and registered.replay.control_verdict(controls),
                'control preflight failed; no target work allowed')
    except Exception as exc:
        raise RecoveryError('control preflight evidence invalid') from exc


def verify(store, spec):
    """Complete-run gate; incomplete prefixes never acquire completed status."""
    validate(spec)
    store.audit()
    require(store.get('spec') == spec, 'database registration mismatch')
    check_controls(store.get('controls'))
    manifest = spec['schedule']
    require(store.keys('cell/') == [f'cell/{i:02d}' for i in range(len(manifest['cells']))],
            'incomplete or unexpected cell inventory')
    outcomes = []
    for i, cell_spec in enumerate(manifest['cells']):
        record = store.get(f'cell/{i:02d}')
        verdict = registered.assess(cell_spec, record['cell'], manifest)
        require(verdict['status'] == 'verified' and verdict == record['verification'], 'cell replay mismatch')
        # Link every retained propagation to the exact slot in the cell.
        ordinal = 0
        for rung in record['cell']['stages']['temporal']['result']['rungs']:
            for slot in rung['evolutions']:
                if 'propagation_status' not in slot:
                    continue
                raw = store.get(f'raw/{i:02d}/{ordinal}')
                ordinal += 1
                require(raw is not None, 'missing raw propagation evidence')
                if slot['propagation_status'] == 'completed':
                    require(raw['status'] == 'completed' and raw['result'] == slot['result'], 'raw/assessment mismatch')
                else:
                    require(raw['status'] == 'failed', 'failed propagation discards completed raw output')
        require(store.keys(f'raw/{i:02d}/') == sorted(f'raw/{i:02d}/{j}' for j in range(ordinal)),
                'unexpected raw propagation inventory')
        outcomes.append(verdict['outcome'])
    return {'status': 'verified', 'scope': spec['scope'], 'cells': len(outcomes),
            'outcomes': {s: outcomes.count(s) for s in sorted(set(outcomes))},
            'registration_sha256': digest(encoded(spec)),
            'replay_scope': 'stored arithmetic and evidence integrity; not execution authentication'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'check', 'init', 'run', 'verify', 'status'))
    parser.add_argument('--scope', choices=('calibration', 'replacement'), default='calibration')
    parser.add_argument('--spec', type=Path, required=True)
    parser.add_argument('--directory', type=Path)
    parser.add_argument('--registration-commit')
    args = parser.parse_args()
    if args.action == 'prepare':
        value = specification(args.scope)
        with args.spec.open('xb') as stream:
            stream.write(encoded(value) + b'\n'); stream.flush(); os.fsync(stream.fileno())
        sync_directory(args.spec.parent)
        print('Prepared separate registration: ' + str(args.spec))
        return
    spec = json.loads(args.spec.read_text())
    validate(spec)
    if spec['scope'] == 'replacement' and args.action in ('check', 'init', 'run'):
        committed(spec, args.spec, args.registration_commit)
    if args.action == 'check':
        print('Registration and environment verified.'); return
    require(args.directory is not None, '--directory required')
    directory = args.directory.resolve()
    require(not directory.is_relative_to((DIRECTORY / 'selected-run').resolve()), 'historical evidence directory forbidden')
    require(not directory.is_relative_to(Path('/tmp')) and not directory.is_relative_to(Path('/run'))
            if spec['scope'] == 'replacement' else True, 'replacement state must use persistent disk')
    if args.action == 'init':
        store = Store(directory, create=True, spec=spec)
        store.close(); print('Initialized ' + str(directory)); return
    signal.signal(signal.SIGTERM, stop_requested)
    signal.signal(signal.SIGINT, stop_requested)
    with writer(directory):
        store = Store(directory)
        try:
            require(store.get('spec') == spec, 'database registration mismatch')
            if args.action == 'run':
                result = execute(store, spec)
            elif args.action == 'verify':
                result = verify(store, spec)
            else:
                result = {'integrity': store.audit(), 'completion': store.get('completion'),
                          'completed_cells': len(store.keys('cell/')),
                          'checkpoints': {k: {x: store.get(k)[x] for x in ('accepted_steps', 'restores')}
                                          for k in store.keys('bdf/')}}
            print(json.dumps(result, indent=2))
        finally:
            store.close()


if __name__ == '__main__':
    try:
        main()
    except RecoveryError as exc:
        print('Recovery stopped: ' + str(exc), file=sys.stderr, flush=True)
        sys.exit(75 if STOPPING else 78)
    except Exception as exc:
        print(f'Recovery stopped: {type(exc).__name__}: {exc}', file=sys.stderr, flush=True)
        sys.exit(78)
