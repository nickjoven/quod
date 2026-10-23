# Reproduce the NS second pass

The public evidence package lives outside Git at
`/home/nick/codex/ns-audit-cache/pass2-evidence.tar.gz`. Its exact hash, CID,
restoration test and exclusions are in [delivery.json](delivery.json).
That receipt is external to the archive it identifies, avoiding self-reference.
Copy both the archive and receipt when moving to another machine. A CID alone
does not transfer the blobs. This is a local deliverable, not a published URL.

Requirements: Python 3 standard library, tar/gzip support, and the installed
`ket` CLI. No model, GPU, Lean build, network, original source store or source
checkout is needed for the restoration and mechanical checks below. Mathematical
comparison still requires reading the included PDF and source; it is not
automated by these commands.

Verify the archive against the receipt before restoring. Run this from the
audit checkout (adjust `archive` and `receipt` after copying):

```sh
python3 - <<'PY'
import hashlib, json
from pathlib import Path
archive = Path('/home/nick/codex/ns-audit-cache/pass2-evidence.tar.gz')
receipt = Path('intake/openai-ns/diagnostic/pass2/delivery.json')
expected = json.loads(receipt.read_text())['package']['sha256']
assert hashlib.sha256(archive.read_bytes()).hexdigest() == expected
print('Archive hash matches delivery receipt')
PY
```

Use previously nonexistent paths for both destination and store:

```sh
python3 intake/openai-ns/diagnostic/pass2/package_pass.py restore --bundle /home/nick/codex/ns-audit-cache/pass2-evidence.tar.gz --destination /tmp/ns-pass2-reader --store /tmp/ns-pass2-reader-ket
python3 /tmp/ns-pass2-reader/intake/openai-ns/diagnostic/pass2/verify_pass.py
python3 /tmp/ns-pass2-reader/intake/openai-ns/diagnostic/inspect_sources.py --repo /tmp/ns-pass2-reader/intake/openai-ns/repo --output /tmp/ns-reader-inspection.json
cmp /tmp/ns-pass2-reader/intake/openai-ns/diagnostic/source-inspection.json /tmp/ns-reader-inspection.json
```

A reader without this checkout can bootstrap the restore script from the package
after checking the archive hash against the separately copied delivery receipt:

```sh
python3 - <<'PY'
import hashlib, json, subprocess, tarfile, tempfile
from pathlib import Path
archive = Path('/home/nick/codex/ns-audit-cache/pass2-evidence.tar.gz')
with tarfile.open(archive) as tf:
    manifest = json.load(tf.extractfile('manifest.json'))
    row = next(r for r in manifest['files'] if r['path'].endswith('/package_pass.py'))
    data = tf.extractfile('blobs/' + row['cid']).read()
assert hashlib.sha256(data).hexdigest() == row['sha256']
with tempfile.TemporaryDirectory() as tmp:
    script = Path(tmp) / 'restore.py'
    script.write_bytes(data)
    subprocess.run(['python3', str(script), 'restore', '--bundle', str(archive),
                    '--destination', '/tmp/ns-pass2-reader',
                    '--store', '/tmp/ns-pass2-reader-ket'], check=True)
PY
```

Then run the `verify_pass.py`, source inspection and `cmp` commands above.
Archive manifests are integrity evidence, not independent authentication of
the publisher or analyst. Use fresh destination paths on each restoration.

The bundle materializes the pinned upstream source archive and the intake files,
including the old summary and retained evidence. It explicitly includes the
required public blobs rather than expecting ket to follow arbitrary embedded
CID references. The historical generated port and build log remain unavailable,
as already recorded; this pass does not claim to reconstruct the historical build.

To regenerate the package after an approved report revision:

```sh
python3 intake/openai-ns/diagnostic/pass2/package_pass.py pack --store /home/nick/codex/quod-ns-audit/.ket --output /home/nick/codex/ns-audit-cache/pass2-evidence.tar.gz
```

Then rerun the empty-store restore, record the new archive hash/CID and checks,
and get review for substantive findings changes. The frozen plan and original
review must not be silently rewritten.
