"""Local, read-only Linux process dashboard. Python standard library only."""
import argparse
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import hashlib
import os
from pathlib import Path
import sqlite3
import threading
import time
import zlib
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUN = ROOT / 'research/vacuum-spectrum/selected-run/index.json'
MONITOR = Path('/tmp/quod-vacuum-completion-monitor/status.json')
RESTART = Path('/home/nick/codex/vacuum-state/replacement/run.sqlite3')
TICKS = os.sysconf('SC_CLK_TCK')
PAGE = os.sysconf('SC_PAGE_SIZE')


def parse_stat(raw):
    """The comm field can contain spaces and parentheses; fields start after it."""
    end = raw.rindex(')')
    fields = raw[end + 2:].split()
    return dict(name=raw[raw.index('(') + 1:end], state=fields[0],
                ticks=int(fields[11]) + int(fields[12]), start=int(fields[19]),
                rss=max(0, int(fields[21])) * PAGE)


def read_json(path):
    try:
        value = json.loads(path.read_text())
        if not isinstance(value, dict):
            raise ValueError('Expected an object')
        return value, None
    except (OSError, ValueError) as exc:
        return {}, type(exc).__name__


def restart_snapshot(path, running):
    """Read committed telemetry in one WAL snapshot; never acquire the writer lock.

    Only small journal metadata and terminal records are read, not BDF arrays.
    This is operational visibility, not a full evidence audit or numerical gate.
    """
    db = None
    try:
        db = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True, timeout=.1)
        db.execute('PRAGMA query_only=ON')
        db.execute('BEGIN')
        def record(key):
            row = db.execute('SELECT sha,payload FROM records WHERE key=?', (key,)).fetchone()
            if row is None:
                return None
            raw = zlib.decompress(row[1])
            if hashlib.sha256(raw).hexdigest() != row[0]:
                raise ValueError('record checksum mismatch')
            return json.loads(raw)
        spec = record('spec')
        cells = spec['schedule']['cells']
        keys = [r[0] for r in db.execute('SELECT key FROM records')]
        finished = {int(k.split('/')[1]) for k in keys if k.startswith('cell/')}
        attempts = sum(k.startswith('attempt/') for k in keys)
        completion = record('completion')
        event_row = db.execute('SELECT body FROM events ORDER BY seq DESC LIMIT 1').fetchone()
        latest = json.loads(event_row[0]) if event_row else None
        # Journal progress holds scalar telemetry; never decompress large BDF state.
        checkpoint_row = db.execute("SELECT body FROM events WHERE CAST(body AS TEXT) LIKE '%\"key\":\"bdf/%' ORDER BY seq DESC LIMIT 1").fetchone()
        checkpoint = json.loads(checkpoint_row[0]) if checkpoint_row else None
        count = db.execute("SELECT COUNT(*) FROM events WHERE CAST(body AS TEXT) LIKE '%\"key\":\"bdf/%'").fetchone()[0]
        def age(event):
            return max(0, time.time() - datetime.fromisoformat(event['utc']).timestamp()) if event else None
        next_index = next((i for i in range(len(cells)) if i not in finished), None)
        progress = dict(checkpoint['progress']) if checkpoint else None
        if progress:
            cell, slot = checkpoint['key'].split('/')[1:]
            cell = int(cell); slot = int(slot)
            progress.update(cell=cells[cell]['id'], slot=slot,
                            grid=cells[cell]['grids'][slot // len(spec['schedule']['tolerances'])],
                            tolerance=spec['schedule']['tolerances'][slot % len(spec['schedule']['tolerances'])],
                            current=cell == next_index and 'raw/' + checkpoint['key'][4:] not in keys)
        return dict(source='restart', state='complete' if completion else 'running' if running else 'stopped' if attempts else 'ready',
                    selected=len(cells), completed=len(finished), active=[cells[next_index]['id']] if next_index is not None and attempts else [],
                    checkpoints=count, checkpoint_age=age(checkpoint), event_age=age(latest),
                    last_event=latest['key'] if latest else None, attempts=attempts, recoveries=max(0, attempts-1),
                    progress=progress, completion=completion, error=None)
    except (OSError, sqlite3.Error, ValueError, KeyError, TypeError, IndexError, zlib.error) as exc:
        return dict(source='restart', state='unavailable', selected=None, completed=0, active=[],
                    checkpoints=0, checkpoint_age=None, error=type(exc).__name__)
    finally:
        if db is not None:
            db.close()


class Sampler:
    def __init__(self, pids, database=None):
        self.pids = pids
        self.database = database
        self.previous = {}
        self.lock = threading.Lock()

    def snapshot(self):
        with self.lock:
            return self._snapshot()

    def _snapshot(self):
        now = time.monotonic()
        uptime = float(Path('/proc/uptime').read_text().split()[0])
        rows, current = [], {}
        for entry in Path('/proc').iterdir():
            if not entry.name.isdigit():
                continue
            pid = int(entry.name)
            try:
                if entry.stat().st_uid != os.getuid():
                    continue
                stat = parse_stat((entry / 'stat').read_text())
                # Only identify known scripts; never expose command arguments or environment.
                args = (entry / 'cmdline').read_bytes().split(b'\0')
                scripts = [Path(os.fsdecode(a)).name for a in args[1:] if a.endswith(b'.py')]
                restart = any(Path(os.fsdecode(a)).parts[-3:] == ('tools', 'restart_vacuum', 'runner.py') for a in args[1:])
                aquarium = any(Path(os.fsdecode(a)).parts[-3:] == ('tools', 'liveness', 'server.py') for a in args[1:])
                role = ('vacuum solver' if restart or 'vacuum_registered_run.py' in scripts else
                        'aquarium' if aquarium else
                        'completion monitor' if 'vacuum_completion_monitor.py' in scripts else '')
                if self.pids and pid not in self.pids and not role:
                    continue
                key = (pid, stat['start'])
                old = self.previous.get(key)
                cpu = max(0, (stat['ticks'] - old[1]) / TICKS / (now - old[0]) * 100) if old and now > old[0] else None
                current[key] = (now, stat['ticks'])
                rows.append(dict(pid=pid, identity=f'{pid}:{stat["start"]}', name=stat['name'],
                                 role=role, state=stat['state'], cpu=cpu, rss=stat['rss'],
                                 cpu_seconds=stat['ticks'] / TICKS,
                                 elapsed=max(0, uptime - stat['start'] / TICKS)))
            except (OSError, ValueError, IndexError):
                continue  # Process exit or inaccessible entry during sampling.
        self.previous = current
        rows.sort(key=lambda r: (not bool(r['role']), -(r['cpu'] or 0), r['pid']))
        if self.database is not None:
            run = restart_snapshot(self.database, any(p['role'] == 'vacuum solver' and p['state'] not in ('Z', 'T', 't') for p in rows))
            return dict(observed_utc=datetime.now(timezone.utc).isoformat(), processes=rows,
                        missing_pids=sorted(set(self.pids) - {r['pid'] for r in rows}), run=run,
                        monitor=dict(phase='persistent service', heartbeat_age=None, error=None))
        run, run_error = read_json(RUN)
        monitor, monitor_error = read_json(MONITOR)
        cells = run.get('cells', [])
        try:
            checkpoint_age = max(0, time.time() - RUN.stat().st_mtime)
        except OSError:
            checkpoint_age = None
        try:
            heartbeat_age = max(0, time.time() - datetime.fromisoformat(monitor['observed_utc']).timestamp())
        except (KeyError, ValueError, TypeError):
            heartbeat_age = None
        return dict(observed_utc=datetime.now(timezone.utc).isoformat(), processes=rows,
                    missing_pids=sorted(set(self.pids) - {r['pid'] for r in rows}),
                    run=dict(state=run.get('state', 'unavailable'), selected=run.get('selected'),
                             completed=sum(bool(r.get('result')) for r in cells),
                             active=[r['id'] for r in cells if r.get('attempted') and not r.get('result')],
                             checkpoints=len(run.get('checkpoints', [])), checkpoint_age=checkpoint_age,
                             error=run_error),
                    monitor=dict(phase=monitor.get('phase', 'unavailable'), heartbeat_age=heartbeat_age,
                                 error=monitor_error))


def handler(sampler):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            # Loopback binding plus Host validation prevents DNS rebinding access.
            if self.headers.get('Host') not in {f'127.0.0.1:{self.server.server_port}', f'localhost:{self.server.server_port}'}:
                self.send_error(403)
                return
            route = urlsplit(self.path).path
            if route == '/api/status':
                body, kind = json.dumps(sampler.snapshot()).encode(), 'application/json'
            elif route == '/':
                body, kind = (HERE / 'index.html').read_bytes(), 'text/html; charset=utf-8'
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header('Content-Type', kind)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_):
            pass
    return Handler


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--pid', type=int, action='append', default=[], help='Filter to these PIDs plus vacuum processes; repeatable')
    parser.add_argument('--database', type=Path, default=RESTART, help='Restart database, opened read-only')
    parser.add_argument('--legacy', action='store_true', help='Read the historical selected-run index instead')
    args = parser.parse_args()
    server = ThreadingHTTPServer(('127.0.0.1', args.port), handler(Sampler(args.pid, None if args.legacy else args.database)))
    print(f'Liveness → http://localhost:{server.server_port}', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
