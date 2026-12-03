"""REST-style JSON API for CI/CD integration.

Authentication: send header ``Authorization: Bearer <token>``.
All responses are JSON; execution endpoints run the real engines synchronously.
"""
import functools
import json

from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .models import ApiToken


def _error(message, status=400):
    return JsonResponse({'ok': False, 'error': message}, status=status)


def token_required(view):
    @functools.wraps(view)
    def wrapped(request, *args, **kwargs):
        header = request.headers.get('Authorization', '')
        if not header.startswith('Bearer '):
            return _error('缺少 Authorization: Bearer <token> 请求头', 401)
        key = header[7:].strip()
        token = ApiToken.objects.filter(key=key, enabled=True).first()
        if not token:
            return _error('令牌无效或已禁用', 401)
        token.touch()
        request.api_token = token
        return view(request, *args, **kwargs)
    return wrapped


def docs(request):
    tokens = ApiToken.objects.all()
    return render(request, 'openapi/index.html', {'tokens': tokens})


@csrf_exempt
@require_http_methods(['POST'])
def create_token(request):
    name = (request.POST.get('name') or 'CI Token').strip()
    token = ApiToken.issue(name)
    return JsonResponse({'ok': True, 'name': token.name, 'token': token.key})


@require_http_methods(['POST'])
def revoke_token(request, token_id):
    updated = ApiToken.objects.filter(id=token_id).update(enabled=False)
    return JsonResponse({'ok': bool(updated)})


@token_required
def status(request):
    from reports.services import collect_report
    report = collect_report(7)
    return JsonResponse({'ok': True, 'data': {
        'overall': report['overall'],
        'modules': [{'name': m['name'], 'rate': m['rate'], 'total': m['total']}
                    for m in report['modules']],
    }})


@token_required
def cases(request, module):
    from api_test.models import ApiCase
    from ui_test.models import UiCase
    from case_mgmt.models import TestCase
    from ai_test.models import EvalCase

    if module == 'api':
        items = [{'id': c.id, 'name': c.name, 'method': c.method, 'url': c.url,
                  'enabled': c.enabled} for c in ApiCase.objects.all()]
    elif module == 'ui':
        items = [{'id': c.id, 'name': c.name, 'url': c.url, 'enabled': c.enabled}
                 for c in UiCase.objects.all()]
    elif module == 'case':
        items = [{'id': c.id, 'title': c.title, 'module': c.module,
                  'priority': c.priority, 'status': c.status}
                 for c in TestCase.objects.all()]
    elif module == 'ai':
        items = [{'id': c.id, 'dataset_id': c.dataset_id, 'prompt': c.prompt}
                 for c in EvalCase.objects.all()]
    else:
        return _error('未知模块，可选: api / ui / case / ai', 404)
    return JsonResponse({'ok': True, 'module': module, 'count': len(items), 'items': items})


@csrf_exempt
@token_required
@require_http_methods(['POST'])
def run_api_case(request, case_id):
    from api_test.models import ApiCase
    from api_test.engine import execute_case

    case = ApiCase.objects.filter(id=case_id).first()
    if not case:
        return _error('用例不存在', 404)
    result = execute_case(case)
    result.save()
    return JsonResponse({'ok': True, 'data': {
        'case_id': case.id, 'result': result.result,
        'status_code': result.status_code, 'duration_ms': result.duration_ms,
        'message': result.message,
    }})


@csrf_exempt
@token_required
@require_http_methods(['POST'])
def run_ui_case(request, case_id):
    from ui_test.models import UiCase
    from ui_test.engine import execute_case

    case = UiCase.objects.filter(id=case_id).first()
    if not case:
        return _error('用例不存在', 404)
    from ui_test.models import UiRun
    result, duration, log, screenshot = execute_case(case)
    run = UiRun.objects.create(case=case, result=result, duration_ms=duration,
                               log=log, screenshot=screenshot)
    return JsonResponse({'ok': True, 'data': {
        'run_id': run.id, 'case_id': case.id, 'result': result,
        'duration_ms': duration, 'log': log,
    }})


@csrf_exempt
@token_required
@require_http_methods(['POST'])
def run_perf_task(request, task_id):
    from perf_test.models import PerfTask, PerfRun
    from perf_test.engine import run_load_test

    task = PerfTask.objects.filter(id=task_id).first()
    if not task:
        return _error('任务不存在', 404)
    metrics = run_load_test(task)
    run = PerfRun.objects.create(perf_task=task, **metrics)
    return JsonResponse({'ok': True, 'data': {
        'run_id': run.id, 'task_id': task.id,
        'total_requests': run.total_requests,
        'success_requests': run.success_requests,
        'failed_requests': run.failed_requests,
        'tps': run.tps, 'p95_ms': run.p95_ms, 'avg_ms': run.avg_ms,
    }})
