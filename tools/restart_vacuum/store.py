"""Crash-atomic local storage. Only integration state is replaceable.

SQLite FULL/WAL commits retain either the old or new checkpoint after a crash.
An append-only hash journal records every replacement; completed evidence is
immutable. Hashes detect corruption, not deliberate rewriting of the database.
"""
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import zlib


class RecoveryError(BaseException):
    """Operational failures must bypass numerical Exception handlers."""


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def require(condition, message):
    if not condition:
        raise RecoveryError(message)


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


@contextmanager
def writer(directory):
    """Held for the entire computation, not merely during database writes."""
    with (Path(directory) / 'writer.lock').open('a') as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RecoveryError('another worker holds this run lock') from exc
        yield


class Store:
    def __init__(self, directory, create=False, spec=None):
        self.directory = Path(directory)
        if create:
            self.directory.mkdir()  # never adopt an existing directory
            sync_directory(self.directory.parent)
        require(self.directory.is_dir(), 'initialize a new run directory first')
        path = self.directory / 'run.sqlite3'
        if not create:
            require(path.is_file(), 'run database missing; refusing implicit initialization')
        self.db = sqlite3.connect(f'file:{path}?mode={"rwc" if create else "rw"}',
                                  uri=True, timeout=0)
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('PRAGMA synchronous=FULL')
        if create:
            with self.db:
                self.db.execute('CREATE TABLE records (key TEXT PRIMARY KEY, sha TEXT NOT NULL, payload BLOB NOT NULL)')
                self.db.execute('CREATE TABLE events (seq INTEGER PRIMARY KEY, body BLOB NOT NULL, sha TEXT NOT NULL)')
            self.put('spec', spec)
            sync_directory(self.directory)
        self.audit()

    def close(self):
        self.db.close()

    def get(self, key):
        row = self.db.execute('SELECT sha,payload FROM records WHERE key=?', (key,)).fetchone()
        if row is None:
            return None
        try:
            raw = zlib.decompress(row[1])
            require(digest(raw) == row[0], 'record checksum mismatch: ' + key)
            return json.loads(raw)
        except Exception as exc:
            raise RecoveryError('unreadable record: ' + key) from exc

    def keys(self, prefix=''):
        return [r[0] for r in self.db.execute('SELECT key FROM records ORDER BY key')
                if r[0].startswith(prefix)]

    def put(self, key, value, *, replace=False, progress=None):
        require(not replace or key.startswith('bdf/'), 'only BDF recovery state may be replaced')
        try:
            raw = encoded(value)
            sha = digest(raw)
            with self.db:
                old = self.db.execute('SELECT sha FROM records WHERE key=?', (key,)).fetchone()
                if old and not replace:
                    require(old[0] == sha, 'immutable evidence differs: ' + key)
                    require(self.get(key) == value, 'immutable evidence corrupt: ' + key)
                    return
                last = self.db.execute('SELECT seq,sha FROM events ORDER BY seq DESC LIMIT 1').fetchone()
                event = dict(sequence=last[0] + 1 if last else 0,
                             previous=last[1] if last else None, key=key, sha256=sha,
                             replaces=old[0] if old else None,
                             utc=datetime.now(timezone.utc).isoformat(), progress=progress)
                body = encoded(event)
                self.db.execute('INSERT OR REPLACE INTO records VALUES (?,?,?)',
                                (key, sha, zlib.compress(raw)))
                self.db.execute('INSERT INTO events VALUES (?,?,?)',
                                (event['sequence'], body, digest(body)))
        except RecoveryError:
            raise
        except Exception as exc:
            raise RecoveryError('durable commit failed; stop work: ' + str(exc)) from exc

    def audit(self):
        try:
            require(self.db.execute('PRAGMA quick_check').fetchone()[0] == 'ok', 'database integrity failure')
            previous, latest, count = None, {}, 0
            for seq, body, sha in self.db.execute('SELECT seq,body,sha FROM events ORDER BY seq'):
                event = json.loads(body)
                require(seq == count and digest(body) == sha and event['sequence'] == seq
                        and event['previous'] == previous, 'journal chain mismatch')
                key = event['key']
                require(event['replaces'] == latest.get(key), 'journal replacement mismatch')
                require(key not in latest or key.startswith('bdf/'), 'immutable evidence replaced')
                latest[key] = event['sha256']
                previous, count = sha, count + 1
            require(set(latest) == set(self.keys()), 'record inventory mismatch')
            for key, sha in latest.items():
                require(digest(encoded(self.get(key))) == sha, 'journal/record mismatch: ' + key)
            require('spec' in latest, 'missing run specification')
            return {'events': count, 'records': len(latest), 'journal_head': previous}
        except RecoveryError:
            raise
        except Exception as exc:
            raise RecoveryError('database audit failed: ' + str(exc)) from exc
