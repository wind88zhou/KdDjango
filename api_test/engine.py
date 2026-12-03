"""HTTP API execution engine, built on requests."""
import json
import time

import requests

from django.conf import settings


def resolve_path(data, dotted_path):
    """Resolve a dotted path such as 'data.list.0.name' into a JSON structure."""
    if not dotted_path:
        return data
    current = data
    for part in dotted_path.split('.'):
        if isinstance(current, dict):
            if part not in current:
                raise KeyError(part)
            current = current[part]
        elif isinstance(current, list):
            current = current[int(part)]
        else:
            raise KeyError(part)
    return current


def execute_case(case):
    """Execute one ApiCase and return an ApiRun instance (not saved)."""
    from .models import ApiRun

    started = time.time()
    run = ApiRun(case=case, result='error')
    try:
        kwargs = {
            'headers': case.headers_dict(),
            'timeout': case.timeout or settings.API_TEST_TIMEOUT,
        }
        method = case.method.upper()
        if case.body and method in ('POST', 'PUT', 'PATCH'):
            if case.body_type == 'json':
                try:
                    kwargs['json'] = json.loads(case.body)
                except ValueError:
                    kwargs['data'] = case.body
                    kwargs['headers'].setdefault('Content-Type', 'text/plain')
            elif case.body_type == 'form':
                try:
                    kwargs['data'] = json.loads(case.body)
                except ValueError:
                    kwargs['data'] = case.body
            else:
                kwargs['data'] = case.body
        elif case.body and method == 'GET':
            kwargs['params'] = {'body': case.body}

        response = requests.request(method, case.url, **kwargs)
        elapsed = int((time.time() - started) * 1000)
        run.status_code = response.status_code
        run.duration_ms = elapsed
        run.response_body = response.text[:20000]

        messages = []
        if response.status_code != case.expected_status:
            messages.append('状态码期望 {}，实际 {}'.format(case.expected_status, response.status_code))
        if case.assert_json_path:
            try:
                payload = response.json()
                actual = resolve_path(payload, case.assert_json_path)
                if case.assert_equals and str(actual) != case.assert_equals:
                    messages.append('字段 {} 期望 {}，实际 {}'.format(
                        case.assert_json_path, case.assert_equals, actual))
            except (ValueError, KeyError, IndexError, TypeError) as exc:
                messages.append('JSON 断言失败: {}'.format(exc))

        run.result = 'pass' if not messages else 'fail'
        run.message = '\n'.join(messages)
    except Exception as exc:
        run.duration_ms = int((time.time() - started) * 1000)
        run.message = '{}: {}'.format(type(exc).__name__, exc)
        run.result = 'error'
    return run
