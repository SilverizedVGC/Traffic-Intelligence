

import argparse
import csv
import io
import json
import math
import platform
import statistics
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.request import ProxyHandler, build_opener

ROOT = Path(__file__).resolve().parents[1]
GARAGES = ['north-garage', 'south-garage', 'west-garage', 'south-campus-garage']
FEED = b'<html><body>Simulated parking feed for load testing</body></html>'
PATHS = ['/parking.html', '/api/parking'] + [
    f'/api/predictions?garageId={garage}&time=1200' for garage in GARAGES
]


def request(base_url, path):
    start = time.perf_counter()
    status, error = '', ''
    try:
        # Bypass proxies: all requests are to the local test server.
        with build_opener(ProxyHandler({})).open(base_url + path, timeout=15) as response:
            status = response.status
            body = response.read()
        if path.startswith('/api/predictions'):
            data = json.loads(body)
            garage = path.split('garageId=')[1].split('&')[0]
            if (data['garageId'] != garage or len(data['predictions']) != 5
                    or not all(0 <= p['occupancyPercent'] <= 100 for p in data['predictions'])):
                raise ValueError('Invalid prediction response')
        elif path == '/api/parking' and body != FEED:
            raise ValueError('Unexpected parking feed response')
        elif not body:
            raise ValueError('Empty response')
    except Exception as exc:
        status = getattr(exc, 'code', status)
        error = f'{type(exc).__name__}: {exc}'
    return {'endpoint': path, 'status': status, 'success': status == 200 and not error,
            'response_ms': round((time.perf_counter() - start) * 1000, 3), 'error': error}


def run_level(base_url, users):
    # Each virtual user makes six sequential requests; users start together.
    barrier = threading.Barrier(users + 1)

    def user_requests(user):
        barrier.wait()
        # Rotate order to exercise different endpoints at the same time.
        paths = PATHS[user % len(PATHS):] + PATHS[:user % len(PATHS)]
        return [dict(concurrent_users=users, user=user + 1, **request(base_url, path))
                for path in paths]

    with ThreadPoolExecutor(max_workers=users) as pool:
        futures = [pool.submit(user_requests, user) for user in range(users)]
        start = time.perf_counter()
        barrier.wait()
        rows = [row for future in futures for row in future.result()]
        elapsed = time.perf_counter() - start
    times = sorted(row['response_ms'] for row in rows)
    passed = sum(row['success'] for row in rows)
    summary = {
        'concurrent_users': users, 'requests': len(rows), 'successful': passed,
        'failed': len(rows) - passed, 'success_percent': round(100 * passed / len(rows), 2),
        'average_ms': round(statistics.mean(times), 2),
        'p95_ms': round(times[math.ceil(0.95 * len(times)) - 1], 2),
        'max_ms': round(max(times), 2), 'elapsed_seconds': round(elapsed, 3),
        'requests_per_second': round(len(rows) / elapsed, 2),
    }
    return rows, summary


def save_csv(path, rows):
    with path.open('w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--users', nargs='+', type=int, default=[1, 10, 25, 50])
    parser.add_argument('--output', type=Path, default=ROOT / 'tests' / 'load_results')
    args = parser.parse_args()
    if any(not 1 <= users <= 100 for users in args.users):
        parser.error('Choose between 1 and 100 concurrent users per level.')

    # Load the actual application. Replace only the external network request.
    sys.path.insert(0, str(ROOT / 'frontend'))
    import server
    server.urlopen = lambda *args, **kwargs: io.BytesIO(FEED)

    class QuietHandler(server.ParkingRequestHandler):
        def log_message(self, *args):
            pass

    httpd = ThreadingHTTPServer(('127.0.0.1', 0), QuietHandler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    base_url = f'http://127.0.0.1:{httpd.server_port}'
    all_rows, summaries = [], []
    started = datetime.now(timezone.utc).isoformat()
    try:
        # Warm up the models before measuring steady-state performance.
        for path in PATHS:
            result = request(base_url, path)
            if not result['success']:
                raise SystemExit(f"Warm-up failed: {path}: {result['status']} {result['error']}")
        for users in args.users:
            rows, summary = run_level(base_url, users)
            all_rows.extend(rows)
            summaries.append(summary)
            print(f"{users:3} users | {summary['successful']}/{summary['requests']} successful | "
                  f"avg {summary['average_ms']:.2f} ms | p95 {summary['p95_ms']:.2f} ms | "
                  f"max {summary['max_ms']:.2f} ms | {summary['requests_per_second']:.2f} req/s", flush=True)
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join()

    args.output.mkdir(parents=True, exist_ok=True)
    save_csv(args.output / 'summary.csv', summaries)
    save_csv(args.output / 'requests.csv', all_rows)
    (args.output / 'environment.txt').write_text(
        f'Started UTC: {started}\nPython: {sys.version}\nPlatform: {platform.platform()}\n'
        f'Logical CPUs: {__import__("os").cpu_count()}\n'
        'Server and clients: same local machine; models warmed before measurement.\n'
        'Upstream parking feed: simulated; no live SJSU requests or camera processing.\n'
        'North: saved occupancy count; South, West and South Campus: existing mock data/models.\n'
        'Each user sends six sequential requests; users start together.\n'
        'Latency and throughput include failed attempts, if any; no retries.\n', encoding='utf-8')
    print(f'Results saved in {args.output}')
    return int(any(row['failed'] for row in summaries))


if __name__ == '__main__':
    sys.exit(main())
