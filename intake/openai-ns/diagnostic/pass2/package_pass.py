#!/usr/bin/env python3
"""Pack explicitly enumerated public evidence; restore it without source-store access.

This is an NS-specific transfer workaround, not general reference-graph closure.
Requires Python's standard library and the installed ket CLI. Does not run Lean.
The external delivery receipt is deliberately excluded to avoid self-reference.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import subprocess
import tarfile
import tempfile

PARENTS = Path(__file__).resolve().parents
# A reader may bootstrap this script into a shallow temporary directory.
ROOT = PARENTS[4] if len(PARENTS) > 4 else Path.cwd()
PREFIX = 'intake/openai-ns/diagnostic/pass2/'
OLD_PACKET = 'da42cab7ce13657d85db19e4654bc80a2e556240e5d39f5cff23d0c24459b0c5'


def run(*args):
    return subprocess.check_output(list(args), stderr=subprocess.PIPE)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def valid_path(name):
    path = PurePosixPath(name)
    if not name or path.is_absolute() or '..' in path.parts or '\\' in name:
        raise ValueError(f'Unsafe evidence path: {name}')
    return path


def pack(root, store, output):
    paths = run('git', '-C', str(root), 'ls-files', '-co', '--exclude-standard',
                'intake/openai-ns').decode().splitlines()
    files = {name: (root / name).read_bytes() for name in sorted(set(paths))
             if not name.endswith('/delivery.json') and '__pycache__' not in name}
    sources = json.loads((root / 'intake/openai-ns/diagnostic/sources.json').read_text())
    for name, row in sources['documents'].items():
        if 'path' in row:
            data = Path(row['path']).read_bytes()
            if digest(data) != row['sha256']:
                raise ValueError(f'Source cache changed: {name}')
            files['public-sources/' + name] = data
    archive = sources['source_archive']
    data = Path(archive['local_path']).read_bytes()
    if digest(data) != archive['sha256']:
        raise ValueError('Upstream archive changed')
    files['public-sources/upstream.tar.gz'] = data
    with tempfile.TemporaryDirectory(prefix='ns-export-') as tmp:
        graph = Path(tmp) / 'graph.json'
        run('ket', '--home', str(store), 'export', OLD_PACKET, '-o', str(graph))
        files['public-sources/handoff-graph.json'] = graph.read_bytes()
    blobs, rows = {}, []
    with tempfile.TemporaryDirectory(prefix='ns-put-') as tmp:
        path = Path(tmp) / 'content'
        for name, data in sorted(files.items()):
            valid_path(name)
            path.write_bytes(data)
            cid = json.loads(run('ket', '--home', str(store), '--json', 'put', str(path)))['cid']
            blobs[cid] = data
            rows.append({'path': name, 'cid': cid, 'sha256': digest(data), 'bytes': len(data)})
    old = json.loads((root / 'intake/openai-ns/diagnostic/audit-record.json').read_text())
    required = {x['cid'] for x in (*old['artifacts'].values(), *old['public_source_blobs'].values())}
    if not required.issubset(blobs):
        raise ValueError('Some original evidence blobs are missing from the package')
    manifest = {'schema_version': 1, 'kind': 'explicit_NS_public_evidence_bundle',
                'old_packet_cid': OLD_PACKET, 'files': rows,
                'excluded': ['delivery.json: external receipt for the final archive'],
                'coverage': 'Enumerated files only, not arbitrary semantic references or missing historical blobs.'}
    def add(tf, name, value):
        info = tarfile.TarInfo(name)
        info.size, info.mode, info.mtime = len(value), 0o644, 0
        tf.addfile(info, io.BytesIO(value))
    with tarfile.open(output, 'w:gz') as tf:
        add(tf, 'manifest.json', json.dumps(manifest, indent=2).encode() + b'\n')
        for cid, value in sorted(blobs.items()):
            add(tf, 'blobs/' + cid, value)
    return {'archive': str(output), 'sha256': digest(output.read_bytes()),
            'files': len(rows), 'distinct_blobs': len(blobs), 'original_evidence_blobs': len(required)}


def restore(bundle, destination, store):
    # A fresh destination avoids silently overwriting a reader's files.
    if destination.exists() or store.exists():
        raise ValueError('Restore destination and store must both be absent')
    with tarfile.open(bundle, 'r:gz') as tf:
        members = tf.getmembers()
        if any(not m.isfile() for m in members) or len({m.name for m in members}) != len(members):
            raise ValueError('Non-regular or duplicate archive members')
        for member in members:
            valid_path(member.name)
        manifest = json.load(tf.extractfile('manifest.json'))
        if manifest['schema_version'] != 1:
            raise ValueError('Unsupported bundle schema')
        payloads = {}
        names = set()
        for row in manifest['files']:
            valid_path(row['path'])
            if row['path'] in names or len(row['cid']) != 64 or any(c not in '0123456789abcdef' for c in row['cid']):
                raise ValueError('Duplicate path or malformed CID')
            names.add(row['path'])
            value = tf.extractfile('blobs/' + row['cid']).read()
            if len(value) != row['bytes'] or digest(value) != row['sha256']:
                raise ValueError('Corrupt evidence blob: ' + row['path'])
            payloads[row['path']] = value
    # Sizes and SHA-256 are checked before writes; ket checks CID identity during
    # materialization. A later failure may leave partial output, never a success receipt.
    run('ket', '--home', str(store), 'init')
    destination.mkdir(parents=True)
    for row in manifest['files']:
        path = destination / row['path']
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payloads[row['path']])
        actual = json.loads(run('ket', '--home', str(store), '--json', 'put', str(path)))['cid']
        if actual != row['cid']:
            raise ValueError('CID mismatch: ' + row['path'])
        run('ket', '--home', str(store), 'verify', actual)
    run('ket', '--home', str(store), 'import', str(destination / 'public-sources/handoff-graph.json'))
    # Materialize only regular source files from the pinned source archive.
    source = destination / 'intake/openai-ns/repo'
    with tarfile.open(destination / 'public-sources/upstream.tar.gz') as tf:
        for member in tf:
            if not member.isfile():
                continue
            path = PurePosixPath(member.name)
            relative = PurePosixPath(*path.parts[1:])
            valid_path(str(relative))
            target = source / str(relative)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(tf.extractfile(member).read())
    return {'restored_files': len(manifest['files']), 'destination': str(destination),
            'store': str(store), 'network_required': False,
            'source_store_required': False, 'kernel_replay_performed': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    build = sub.add_parser('pack')
    build.add_argument('--root', type=Path, default=ROOT)
    build.add_argument('--store', type=Path, required=True)
    build.add_argument('--output', type=Path, required=True)
    unpack = sub.add_parser('restore')
    unpack.add_argument('--bundle', type=Path, required=True)
    unpack.add_argument('--destination', type=Path, required=True)
    unpack.add_argument('--store', type=Path, required=True)
    args = parser.parse_args()
    result = pack(args.root, args.store, args.output) if args.action == 'pack' else restore(args.bundle, args.destination, args.store)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
