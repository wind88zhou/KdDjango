"""Lightweight concurrent load-test engine plus Locust script export."""
import json
import statistics
import threading
import time

import requests

from django.conf import settings


def generate_locust_script(task):
    """Export an equivalent Locust file for distributed/full-featured load runs."""
    body = (task.body or '').replace('"""', '')
    return '''from locust import HttpUser, task, between

class PlatformUser(HttpUser):
    wait_time = between(0, 0.2)

    @task
    def request_target(self):
        headers = {headers}
        body = """{body}"""
        self.client.request("{method}", "{url}", headers=headers, data=body or None)
'''.format(method=task.method, url=task.url, headers=task.headers or '{}', body=body)


def run_load_test(task):
    """Run a real concurrent load test and return a metrics dict."""
    concurrency = max(1, min(int(task.concurrency or 10), settings.PERF_TEST_MAX_WORKERS))
    duration = max(1, min(int(task.duration or 10), 120))
    try:
        headers = json.loads(task.headers or '{}')
    except ValueError:
        headers = {}

    latencies = []
    successes = 0
    failures = 0
    lock = threading.Lock()
    end_time = time.time() + duration

    def worker():
        nonlocal successes, failures
        while time.time() < end_time:
            started = time.time()
            try:
                kwargs = {'headers': headers, 'timeout': 5}
                if task.body and task.method == 'POST':
                    try:
                        kwargs['json'] = json.loads(task.body)
                    except ValueError:
                        kwargs['data'] = task.body
                response = requests.request(task.method, task.url, **kwargs)
                elapsed_ms = (time.time() - started) * 1000
                ok = 200 <= response.status_code < 400
            except Exception:
                elapsed_ms = (time.time() - started) * 1000
                ok = False
            with lock:
                latencies.append(elapsed_ms)
                if ok:
                    successes += 1
                else:
                    failures += 1

    threads = [threading.Thread(target=worker, daemon=True) for _ in range(concurrency)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    total = successes + failures
    ordered = sorted(latencies)
    p95 = ordered[int(len(ordered) * 0.95)] if ordered else 0
    return {
        'total_requests': total,
        'success_requests': successes,
        'failed_requests': failures,
        'avg_ms': round(statistics.mean(latencies), 2) if latencies else 0,
        'p95_ms': round(p95, 2),
        'tps': round(total / duration, 2),
        'duration': duration,
        'error': '',
    }
