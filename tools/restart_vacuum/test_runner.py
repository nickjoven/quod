"""Whole-cell recovery uses real calibration kernels and independent replay."""
from copy import deepcopy
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import runner
from store import Store, RecoveryError, writer


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {k: '1' for k in runner.THREADS})
        self.env.start()
        self.temp = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp.name) / 'run'
        self.spec = runner.specification('calibration')
        self.store = Store(self.directory, create=True, spec=self.spec)
        runner.STOPPING = False

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()
        self.env.stop()
        runner.STOPPING = False

    def test_cold_process_recovery_and_solver_free_completed_replay(self):
        with self.assertRaisesRegex(RecoveryError, 'control preflight'):
            runner.verify(self.store, self.spec)
        child = subprocess.run([sys.executable, __file__, '--kill-worker', str(self.directory)],
                               capture_output=True, timeout=120)
        self.assertEqual(child.returncode, -signal.SIGKILL, child.stderr.decode())
        self.assertEqual(len(self.store.keys('bdf/')), 1)
        self.assertEqual(self.store.keys('cell/'), [])
        result = runner.execute(self.store, self.spec)
        self.assertEqual(result['status'], 'verified')
        self.assertEqual(result['cells'], 2)
        self.assertEqual(self.store.get('raw/00/0')['restores'], 1)
        with patch.object(runner.bdf, 'BDF', side_effect=AssertionError('no integration')):
            self.assertEqual(runner.verify(self.store, self.spec), result)
            self.assertEqual(runner.execute(self.store, self.spec), result)
        self.assertEqual(len(self.store.keys('attempt/')), 3)

    def test_registration_drift_and_commit_gate(self):
        changed = deepcopy(self.spec)
        changed['schedule']['cells'][0]['grids'] = [600]
        with self.assertRaisesRegex(RecoveryError, 'drift'):
            runner.validate(changed)
        with self.assertRaisesRegex(RecoveryError, 'full registration commit'):
            runner.committed(self.spec, Path('unused'), None)
        with patch.dict(os.environ, {'OMP_NUM_THREADS': '2'}):
            with self.assertRaises(RecoveryError):
                runner.validate(self.spec)

    def test_terminal_numerical_failures_replay_without_retry(self):
        with patch.object(runner.bdf.BDF, 'step', side_effect=RuntimeError('injected failure')):
            result = runner.execute(self.store, self.spec)
        self.assertEqual(result['outcomes'], {'failure': 2})
        self.assertEqual(len(self.store.keys('raw/')), 4)
        with patch.object(runner.bdf, 'BDF', side_effect=AssertionError('must not retry')):
            self.assertEqual(runner.execute(self.store, self.spec), result)

    def test_stop_is_operational_and_failed_preflight_prevents_work(self):
        runner.STOPPING = True
        with self.assertRaisesRegex(RecoveryError, 'operator stop'):
            runner.execute(self.store, self.spec)
        self.assertEqual(self.store.keys(), ['spec'])
        runner.STOPPING = False
        with patch.object(runner.core, 'control_preflight', return_value={}), patch.object(
                runner.registered.replay, 'control_verdict', return_value=False), patch.object(
                runner.registered, 'execute_cell', side_effect=AssertionError('no cells')):
            with self.assertRaisesRegex(RecoveryError, 'control preflight'):
                runner.execute(self.store, self.spec)


if __name__ == '__main__':
    if '--kill-worker' in sys.argv:
        with writer(Path(sys.argv[2])):
            store = Store(sys.argv[2])
            original = runner.bdf.propagate
            def interrupt(*args, **kwargs):
                kwargs['checkpoint_steps'] = 1
                kwargs['on_checkpoint'] = lambda state: os.kill(os.getpid(), signal.SIGKILL)
                return original(*args, **kwargs)
            with patch.object(runner.bdf, 'propagate', side_effect=interrupt):
                runner.execute(store, store.get('spec'))
    else:
        unittest.main()
