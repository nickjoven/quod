"""Calibration-only service recovery probe: kill once, then resume and verify."""
import os
from pathlib import Path
import signal
import sys
from unittest.mock import patch

import runner
from store import Store, RecoveryError, require, writer


def main(directory):
    with writer(directory):
        store = Store(directory)
        try:
            spec = store.get('spec')
            require(spec['scope'] == 'calibration', 'probe forbids replacement targets')
            original = runner.bdf.propagate
            def kill_once(*args, **kwargs):
                kwargs['checkpoint_steps'] = 1
                def kill(state):
                    print('Durable BDF checkpoint committed; injecting SIGKILL', flush=True)
                    os.kill(os.getpid(), signal.SIGKILL)
                kwargs['on_checkpoint'] = kill
                return original(*args, **kwargs)
            if not store.keys('bdf/'):
                with patch.object(runner.bdf, 'propagate', side_effect=kill_once):
                    runner.execute(store, spec)
                raise RecoveryError('probe did not reach propagation')
            result = runner.execute(store, spec)
            require(store.get('raw/00/0')['restores'] >= 1, 'probe did not restore BDF state')
            print(runner.encoded(result).decode(), flush=True)
        finally:
            store.close()


if __name__ == '__main__':
    try:
        main(Path(sys.argv[1]))
    except (RecoveryError, Exception) as exc:
        print(str(exc), file=sys.stderr, flush=True)
        sys.exit(78)
