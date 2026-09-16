"""Restart semantics, stored-state corruption and independent numerical checks."""
from copy import deepcopy
import json
import os
from pathlib import Path
import signal
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
import numpy as np
from scipy.linalg import eigh
import vacuum_semigroup as old
import vacuum_u1_design as u1
import bdf
from store import Store, RecoveryError, writer


def fixture(theory='U1', eta=0.5, strict=False):
    matrix, obs = (u1.periodic_matrix if theory == 'U1' else old.angle_matrix)(.7, eta, 32)
    energies, states = eigh(matrix.toarray())
    vectors = old.centered_vectors(states[:, 0], obs)
    times = np.array([0., .125, .25, .5, 1., 2., 4., 8.])
    # Strict free fixtures take tiny steps even early (near-zero components).
    # Exercise that regime over a short calibration interval; deformed strict
    # fixtures still span the full interval. Target schedules are unchanged.
    if eta == 0. and strict:
        times = times * 1e-5
    return (matrix, energies[0], vectors, times, 1e-10, 1e-20 if strict else 1e-14)


class BDFTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp.name) / 'run'
        self.store = Store(self.directory, create=True, spec={'test': True})

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def test_uninterrupted_matches_existing_solver_and_dense_spectrum(self):
        for theory in ('SU2', 'U1'):
            for eta in (0., .5):
                for strict in (False, True):
                    args = fixture(theory, eta, strict)
                    key = f'{theory}:{eta}:{strict}'
                    print('Checking ' + key, flush=True)
                    result = bdf.propagate(*args, store=self.store, key=key, checkpoint_steps=37)
                    self.assertEqual(result, old.propagate(*args))
                    matrix, e0, vectors, times, _, _ = args
                    energies, states = eigh(matrix.toarray())
                    amplitudes = states.T @ vectors
                    exact = np.einsum('ki,tk,kj->tij', amplitudes,
                                      np.exp(-np.outer(times, energies-e0)), amplitudes)
                    self.assertLess(float(np.max(abs(exact-result['correlations']))), 2e-9)

    def test_repeated_restoration_is_bitwise_equal_including_counters(self):
        args = fixture(strict=True)
        reference = old.propagate(*args)
        # Exercise early startup, nonempty LU cache, changes in BDF order,
        # multiple restorations and a finished snapshot before raw publication.
        for _ in range(4):
            def interrupt(state):
                raise KeyboardInterrupt
            with self.assertRaises(KeyboardInterrupt):
                bdf.propagate(*args, store=self.store, key='repeat', checkpoint_steps=13,
                              on_checkpoint=interrupt)
            self.store.close()
            self.store = Store(self.directory)
        restored = bdf.propagate(*args, store=self.store, key='repeat', checkpoint_steps=13)
        self.assertEqual(restored, reference)
        self.assertEqual(self.store.get('raw/repeat')['restores'], 4)
        with patch.object(bdf, 'BDF', side_effect=AssertionError('must reuse raw')):
            self.assertEqual(bdf.propagate(*args, store=self.store, key='repeat'), reference)

    def test_finished_checkpoint_before_raw_and_input_drift(self):
        args = fixture()
        reference = old.propagate(*args)
        def interrupt(state):
            if state['solver']['status'] == 'finished':
                raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            bdf.propagate(*args, store=self.store, key='end', on_checkpoint=interrupt)
        changed = list(args); changed[-1] *= 2
        with self.assertRaisesRegex(RecoveryError, 'input or implementation drift'):
            bdf.propagate(*changed, store=self.store, key='end')
        with patch.object(bdf.BDF, 'step', side_effect=AssertionError('already finished')):
            self.assertEqual(bdf.propagate(*args, store=self.store, key='end'), reference)

    def test_disk_failure_escapes_numerical_catch_and_terminal_failure_not_retried(self):
        with patch.object(self.store, 'put', side_effect=RecoveryError('disk full')):
            with self.assertRaisesRegex(RecoveryError, 'disk full'):
                bdf.propagate(*fixture(), store=self.store, key='disk', checkpoint_steps=1)
        self.assertIsNone(self.store.get('raw/disk'))
        with patch.object(bdf.BDF, 'step', side_effect=RuntimeError('solver failed')):
            with self.assertRaises(RuntimeError):
                bdf.propagate(*fixture(), store=self.store, key='failure')
        with patch.object(bdf, 'BDF', side_effect=AssertionError('terminal failure retry')):
            with self.assertRaisesRegex(RuntimeError, 'solver failed'):
                bdf.propagate(*fixture(), store=self.store, key='failure')

    def test_graceful_stop_commits_then_resumes(self):
        args = fixture()
        with self.assertRaisesRegex(RecoveryError, 'operator stop'):
            bdf.propagate(*args, store=self.store, key='stop', stopping=lambda: True)
        self.assertEqual(self.store.get('bdf/stop')['accepted_steps'], 1)
        self.assertIsNone(self.store.get('raw/stop'))
        self.assertEqual(bdf.propagate(*args, store=self.store, key='stop'), old.propagate(*args))

    def test_corrupt_or_missing_state_rejected_and_single_writer(self):
        self.store.put('result', {'value': 1})
        with self.assertRaisesRegex(RecoveryError, 'immutable'):
            self.store.put('result', {'value': 2})
        with writer(self.directory):
            with self.assertRaisesRegex(RecoveryError, 'another worker'):
                with writer(self.directory):
                    pass
        self.store.db.execute("UPDATE records SET payload=x'01' WHERE key='result'")
        self.store.db.commit()
        with self.assertRaises(RecoveryError):
            self.store.audit()

    def test_sigkill_mid_integration_and_cold_process_resume(self):
        script = Path(__file__).resolve()
        environment = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
        killed = subprocess.run([sys.executable, str(script), '--worker', str(self.directory), 'kill'],
                                env=environment, capture_output=True, timeout=30)
        self.assertEqual(killed.returncode, -signal.SIGKILL, killed.stderr.decode())
        checkpoint = self.store.get('bdf/cold')
        self.assertEqual(checkpoint['accepted_steps'], 17)
        self.assertEqual(checkpoint['solver']['status'], 'running')
        resumed = subprocess.run([sys.executable, str(script), '--worker', str(self.directory), 'resume'],
                                 env=environment, capture_output=True, timeout=30)
        self.assertEqual(resumed.returncode, 0, resumed.stderr.decode())
        self.assertEqual(self.store.get('raw/cold')['result'], old.propagate(*fixture(strict=True)))
        self.assertEqual(self.store.get('raw/cold')['restores'], 1)
        self.store.audit()


if __name__ == '__main__':
    if '--worker' in sys.argv:
        with writer(Path(sys.argv[2])):
            store = Store(sys.argv[2])
            def hook(state):
                if sys.argv[3] == 'kill':
                    os.kill(os.getpid(), signal.SIGKILL)
            bdf.propagate(*fixture(strict=True), store=store, key='cold',
                          checkpoint_steps=17, on_checkpoint=hook)
            store.close()
    else:
        unittest.main()
