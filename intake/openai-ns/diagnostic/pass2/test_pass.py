"""Adversarial record/transfer checks; none assert mathematical truth."""
import copy
import io
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest

import package_pass
import verify_pass

HERE = Path(__file__).resolve().parent


class RecordBoundaries(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads((HERE / 'plan.json').read_text())
        self.assessment = json.loads((HERE / 'assessment.json').read_text())

    def test_unattributed_claim_cannot_enter_assessment(self):
        candidate = copy.deepcopy(self.assessment)
        candidate['assessments'][0]['claim_id'] = 'invented-universal-certification'
        with self.assertRaisesRegex(ValueError, 'exactly the frozen claims'):
            verify_pass.validate_assessment(self.plan, candidate)

    def test_reader_inference_cannot_be_marked_publisher_assertion(self):
        candidate = copy.deepcopy(self.assessment)
        candidate['assessments'][0]['interpretation_attributed_to_publisher'] = True
        with self.assertRaisesRegex(ValueError, 'promoted'):
            verify_pass.validate_assessment(self.plan, candidate)

    def test_missing_comparison_quantifiers_is_rejected(self):
        candidate = copy.deepcopy(self.assessment)
        del candidate['comparisons'][0]['quantifiers']
        with self.assertRaisesRegex(ValueError, 'quantifiers'):
            verify_pass.validate_assessment(self.plan, candidate)

    def test_deleted_comparisons_cannot_pass_vacuously(self):
        candidate = copy.deepcopy(self.assessment)
        candidate['comparisons'] = []
        with self.assertRaisesRegex(ValueError, 'exactly the two selected cases'):
            verify_pass.validate_assessment(self.plan, candidate)

    def test_duplicate_comparison_cannot_replace_other_case(self):
        candidate = copy.deepcopy(self.assessment)
        candidate['comparisons'][1] = copy.deepcopy(candidate['comparisons'][0])
        with self.assertRaisesRegex(ValueError, 'exactly the two selected cases'):
            verify_pass.validate_assessment(self.plan, candidate)


class TransferIntegrity(unittest.TestCase):
    def test_restore_script_can_bootstrap_outside_checkout(self):
        with tempfile.TemporaryDirectory(prefix='ns-bootstrap-') as tmp:
            script = Path(tmp) / 'restore.py'
            script.write_bytes((HERE / 'package_pass.py').read_bytes())
            result = subprocess.run(['python3', str(script), 'restore', '--help'],
                                    cwd=tmp, text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)

    def exercise(self, include_blob):
        with tempfile.TemporaryDirectory(prefix='ns-transfer-test-') as tmp:
            root = Path(tmp)
            archive = root / 'bundle.tar.gz'
            manifest = {'schema_version': 1, 'files': [
                {'path': 'example.txt', 'cid': '0' * 64,
                 'sha256': package_pass.digest(b'expected'), 'bytes': len(b'expected')}]}
            with tarfile.open(archive, 'w:gz') as tf:
                data = json.dumps(manifest).encode()
                info = tarfile.TarInfo('manifest.json')
                info.size = len(data)
                tf.addfile(info, io.BytesIO(data))
                if include_blob:
                    info = tarfile.TarInfo('blobs/' + '0' * 64)
                    data = b'tampered'
                    info.size = len(data)
                    tf.addfile(info, io.BytesIO(data))
            destination, store = root / 'destination', root / 'store'
            with self.assertRaises((ValueError, KeyError)):
                package_pass.restore(archive, destination, store)
            self.assertFalse(destination.exists())
            self.assertFalse(store.exists())

    def test_corrupt_blob_rejected_before_materialization(self):
        self.exercise(include_blob=True)

    def test_missing_blob_rejected_before_materialization(self):
        self.exercise(include_blob=False)


if __name__ == '__main__':
    unittest.main()
