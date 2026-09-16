"""Pinned SciPy 1.15.3 BDF continuation for the fixed linear vacuum operator.

Store accepted-step history, adaptive state, sample vectors, and the exact
matrix of the cached sparse LU. Rebuild that LU on restoration; do not reset
the integrator to order one. Never unpickle executable Python objects.
"""
import base64
import hashlib
import inspect
import time

import numpy as np
import scipy
from scipy.integrate import BDF
from scipy.sparse import csc_matrix, eye, kron

from store import RecoveryError, digest, encoded, require

SCALARS = ('t', 't_old', 'h_abs', 'h_abs_old', 'error_norm_old', 'order',
           'n_equal_steps', 'status', 'nfev', 'njev', 'nlu')
FORMAT = 'scipy-1.15.3-linear-csc-bdf-v1'


def implementation():
    require(scipy.__version__ == '1.15.3', 'BDF continuation requires SciPy 1.15.3')
    import scipy.integrate._ivp.base as base
    import scipy.integrate._ivp.common as common
    import scipy.integrate._ivp.bdf as module
    return {m.__name__: digest(inspect.getsource(m).encode()) for m in (base, common, module)}


def array(value):
    a = np.ascontiguousarray(value)
    require(a.dtype.kind in 'fi', 'numeric checkpoint arrays only')
    return {'dtype': a.dtype.str, 'shape': list(a.shape),
            'data': base64.b64encode(a.tobytes()).decode()}


def unarray(value):
    dtype = np.dtype(value['dtype'])
    require(dtype.kind in 'fi', 'invalid checkpoint dtype')
    return np.frombuffer(base64.b64decode(value['data'], validate=True), dtype=dtype).reshape(value['shape']).copy()


def sparse(matrix):
    matrix = matrix.tocsc(copy=True)
    return {'shape': list(matrix.shape), 'data': array(matrix.data),
            'indices': array(matrix.indices), 'indptr': array(matrix.indptr)}


def unsparse(value):
    return csc_matrix((unarray(value['data']), unarray(value['indices']),
                       unarray(value['indptr'])), shape=value['shape'])


def prepare(hamiltonian, e0, vectors, times, rtol, atol):
    vectors, times = np.asarray(vectors, dtype=float), np.asarray(times, dtype=float)
    if (vectors.ndim != 2 or vectors.shape[1] != 2
            or hamiltonian.shape != (len(vectors), len(vectors))
            or not np.isfinite(vectors).all() or not np.isfinite(hamiltonian.data).all()
            or not np.isfinite(e0) or not np.isfinite([rtol, atol]).all()
            or rtol <= 0 or atol <= 0):
        raise ValueError('invalid evolution inputs')
    if (times.ndim != 1 or len(times) < 2 or times[0] != 0
            or not np.isfinite(times).all() or not (np.diff(times) > 0).all()):
        raise ValueError('times must start at zero and strictly increase')
    norms = np.linalg.norm(vectors, axis=0)
    if not (norms > 0).all():
        raise ValueError('zero observable vector')
    generator = -(hamiltonian - e0 * eye(len(vectors), format='csc'))
    jacobian = kron(eye(2), generator, format='csc')
    initial = (vectors / norms).ravel(order='F')
    binding = digest(encoded({'hamiltonian': sparse(hamiltonian), 'e0': float(e0),
                              'vectors': array(vectors), 'times': array(times),
                              'rtol': float(rtol), 'atol': float(atol)}))
    return vectors, times, norms, jacobian, initial, binding


def propagate(hamiltonian, e0, vectors, times, rtol=1e-10, atol=1e-13, *,
              store, key, checkpoint_seconds=30., checkpoint_steps=1000,
              on_checkpoint=None, stopping=None):
    """Checkpoint after 30 seconds OR 1000 accepted steps (default).

    One solver.step() may itself take arbitrarily long: the wall-clock loss
    bound is the interval plus that in-flight step, not a hard 30s guarantee.
    on_checkpoint is a test/diagnostic hook called after a durable commit.
    """
    require(checkpoint_seconds > 0 and checkpoint_steps > 0, 'positive checkpoint cadence required')
    impl = implementation()
    vectors, times, norms, jacobian, initial, binding = prepare(
        hamiltonian, e0, vectors, times, rtol, atol)
    result_key, state_key = 'raw/' + key, 'bdf/' + key
    saved_result = store.get(result_key)
    if saved_result:
        require(saved_result['input_sha256'] == binding, 'completed propagation input drift')
        if saved_result['status'] == 'failed':
            raise RuntimeError(saved_result['reason'])
        return saved_result['result']
    saved = store.get(state_key)
    if saved:
        require(saved['format'] == FORMAT and saved['implementation'] == impl
                and saved['input_sha256'] == binding, 'BDF checkpoint input or implementation drift')
    solver = BDF(lambda t, y: jacobian @ y, 0., initial, times[-1],
                 jac=jacobian, rtol=rtol, atol=atol)
    # Unused history is uninitialized in SciPy; zero it before ever serializing.
    solver.D[2:] = 0
    factor = {'matrix': None}
    original_lu = solver.lu

    def tracked_lu(matrix):
        factor['matrix'] = matrix.copy()
        return original_lu(matrix)

    solver.lu = tracked_lu
    samples, steps, restores = [], 0, 0
    if saved:
        state = saved['solver']
        require(set(state) == set(SCALARS) | {'y', 'D', 'lu_matrix'}, 'BDF state inventory mismatch')
        for name in SCALARS:
            setattr(solver, name, state[name])
        solver.y, solver.D = unarray(state['y']), unarray(state['D'])
        require(solver.y.shape == initial.shape and solver.D.shape == (8, len(initial))
                and np.isfinite(solver.y).all() and np.isfinite(solver.D).all(), 'invalid BDF history')
        require(solver.status in ('running', 'finished') and 0 < solver.t <= times[-1]
                and 1 <= solver.order <= 5 and solver.h_abs > 0, 'invalid BDF progress')
        if state['lu_matrix'] is not None:
            matrix = unsparse(state['lu_matrix'])
            require(matrix.shape == jacobian.shape and np.isfinite(matrix.data).all(), 'invalid cached LU matrix')
            solver.LU = tracked_lu(matrix)
            solver.nlu = state['nlu']  # restoration work is recorded separately
        samples = [unarray(y) for y in saved['samples']]
        require(len(samples) == np.searchsorted(times, solver.t, side='right')
                and all(y.shape == initial.shape and np.isfinite(y).all() for y in samples),
                'checkpoint sample coverage mismatch')
        steps, restores = saved['accepted_steps'], saved['restores'] + 1
    last_save, last_steps = time.monotonic(), steps

    def checkpoint():
        nonlocal last_save, last_steps
        state = {name: getattr(solver, name) for name in SCALARS}
        state = {k: v.item() if isinstance(v, np.generic) else v for k, v in state.items()}
        state.update(y=array(solver.y), D=array(solver.D),
                     lu_matrix=sparse(factor['matrix']) if solver.LU is not None else None)
        value = dict(format=FORMAT, implementation=impl, input_sha256=binding,
                     solver=state, samples=[array(y) for y in samples],
                     accepted_steps=steps, restores=restores)
        store.put(state_key, value, replace=True,
                  progress={'t': float(solver.t), 't_bound': float(times[-1]),
                            'steps': steps, 'restores': restores})
        last_save, last_steps = time.monotonic(), steps
        if on_checkpoint:
            on_checkpoint(value)

    try:
        while solver.status == 'running':
            message = solver.step()
            if solver.status == 'failed':
                raise RuntimeError('incomplete BDF evolution: ' + str(message))
            steps += 1
            stop = int(np.searchsorted(times, solver.t, side='right'))
            if stop > len(samples):
                interpolated = solver.dense_output()(times[len(samples):stop])
                samples.extend(y.copy() for y in interpolated.T)
            if (solver.status == 'finished' or steps - last_steps >= checkpoint_steps
                    or time.monotonic() - last_save >= checkpoint_seconds or (stopping and stopping())):
                checkpoint()
            if stopping and stopping():
                raise RecoveryError('operator stop; accepted-step checkpoint saved')
        values = np.asarray(samples)
        if values.shape != (len(times), vectors.size) or not np.isfinite(values).all():
            raise RuntimeError('incomplete/nonfinite BDF sample output')
        evolved = np.stack([y.reshape(vectors.shape, order='F') * norms for y in values])
        correlations = np.einsum('ni,tnj->tij', vectors, evolved)
        if not np.isfinite(correlations).all():
            raise RuntimeError('nonfinite correlations')
        result = {'correlations': correlations.tolist(), 'rtol': rtol, 'atol': atol,
                  'nfev': solver.nfev, 'njev': solver.njev, 'nlu': solver.nlu,
                  'message': 'The solver successfully reached the end of the integration interval.',
                  'max_symmetry_defect': float(np.max(abs(correlations - correlations.transpose(0, 2, 1)))),
                  'minimum_symmetric_eigenvalue': float(np.linalg.eigvalsh(
                      (correlations + correlations.transpose(0, 2, 1)) / 2).min()),
                  'initial_covariance_defect': float(np.max(abs(correlations[0] - vectors.T @ vectors))),
                  'integration_error_bound': None}
        store.put(result_key, {'status': 'completed', 'input_sha256': binding,
                              'result': result, 'accepted_steps': steps, 'restores': restores})
        return result
    except Exception as exc:
        store.put(result_key, {'status': 'failed', 'input_sha256': binding,
                              'reason': f'{type(exc).__name__}: {exc}',
                              'accepted_steps': steps, 'restores': restores})
        raise
