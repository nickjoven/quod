import http.client
import json
import hashlib
import os
from pathlib import Path
import tempfile
import sqlite3
import threading
import unittest
import zlib
from datetime import datetime, timezone
from http.server import ThreadingHTTPServer

from server import PAGE, Sampler, handler, parse_stat, read_json, restart_snapshot


class Tests(unittest.TestCase):
    def test_restart_snapshot_reads_committed_wal_without_writer_lock(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'run.sqlite3'
            db = sqlite3.connect(path)
            db.execute('PRAGMA journal_mode=WAL')
            db.execute('CREATE TABLE records (key TEXT PRIMARY KEY, sha TEXT, payload BLOB)')
            db.execute('CREATE TABLE events (seq INTEGER PRIMARY KEY, body BLOB)')
            def put(key, value):
                raw = json.dumps(value).encode()
                db.execute('INSERT INTO records VALUES (?,?,?)', (key,hashlib.sha256(raw).hexdigest(),zlib.compress(raw)))
            put('spec', {'schedule':{'cells':[{'id':'SU2:test','grids':[32]}], 'tolerances':[[1e-10,1e-14]]}})
            put('attempt/000000', {})
            event = {'key':'bdf/00/0','utc':datetime.now(timezone.utc).isoformat(),
                     'progress':{'t':.25,'t_bound':1.,'steps':100,'restores':0}}
            db.execute('INSERT INTO events VALUES (?,?)',(0,json.dumps(event,separators=(',',':')).encode()))
            db.commit()
            put('cell/00', {})
            value=restart_snapshot(path,True)
            self.assertIsNone(value['error'])
            self.assertEqual(value['completed'],0)
            self.assertEqual(value['checkpoints'],1)
            self.assertEqual(value['progress']['grid'],32)
            self.assertEqual(value['progress']['t'],.25)
            self.assertEqual(value['state'],'running')
            db.commit()
            value=restart_snapshot(path,False)
            self.assertEqual(value['completed'],1)
            self.assertEqual(value['state'],'stopped')
            db.close()

    def test_missing_restart_database_is_not_created(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'missing.sqlite3'
            self.assertIsNotNone(restart_snapshot(path,False)['error'])
            self.assertFalse(path.exists())

    def test_stat_with_parentheses_and_spaces(self):
        fields = ['0'] * 22
        fields[0] = 'S'
        fields[11:13] = ['10', '20']
        fields[19] = '500'
        fields[21] = '3'
        value = parse_stat('123 (name ) with spaces) ' + ' '.join(fields))
        self.assertEqual(value, dict(name='name ) with spaces', state='S', ticks=30, start=500, rss=3 * PAGE))

    def test_missing_and_partial_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'index.json'
            self.assertEqual(read_json(path)[1], 'FileNotFoundError')
            path.write_text('{')
            self.assertEqual(read_json(path)[1], 'JSONDecodeError')
            path.write_text('[]')
            self.assertEqual(read_json(path)[1], 'ValueError')

    def test_live_sampler_identity_and_cpu_warmup(self):
        sampler = Sampler([os.getpid(), 2147483647])
        first = sampler.snapshot()
        process = next(p for p in first['processes'] if p['pid'] == os.getpid())
        self.assertIsNone(process['cpu'])
        self.assertIn(2147483647, first['missing_pids'])
        second = next(p for p in sampler.snapshot()['processes'] if p['pid'] == os.getpid())
        self.assertEqual(process['identity'], second['identity'])
        self.assertGreaterEqual(second['cpu'], 0)
        self.assertNotIn('cmdline', process)

    def test_http_routes_and_host_guard(self):
        server = ThreadingHTTPServer(('127.0.0.1', 0), handler(Sampler([os.getpid()])))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            client = http.client.HTTPConnection('127.0.0.1', server.server_port)
            for path, expected in [('/', 200), ('/api/status', 200), ('/../server.py', 404)]:
                client.request('GET', path)
                response = client.getresponse()
                self.assertEqual(response.status, expected)
                body = response.read()
                if path == '/api/status':
                    self.assertIn('processes', json.loads(body))
                if path == '/':
                    self.assertIn(b'LIVENESS', body)
            client.request('GET', '/api/status', headers={'Host': 'untrusted.example'})
            response = client.getresponse()
            self.assertEqual(response.status, 403)
            response.read()
            client.close()
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == '__main__':
    unittest.main()
