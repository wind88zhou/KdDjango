import json

from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .engine import execute_case
from .models import ApiCase, ApiRun


def index(request):
    cases = ApiCase.objects.all()
    runs = ApiRun.objects.select_related('case')[:30]
    return render(request, 'api_test/index.html', {'cases': cases, 'runs': runs})


def case_form(request, pk=None):
    case = get_object_or_404(ApiCase, pk=pk) if pk else ApiCase()
    if request.method == 'POST':
        case.name = request.POST.get('name', '').strip()
        case.method = request.POST.get('method', 'GET')
        case.url = request.POST.get('url', '').strip()
        case.headers = request.POST.get('headers') or '{}'
        case.body = request.POST.get('body', '')
        case.body_type = request.POST.get('body_type', 'json')
        case.expected_status = int(request.POST.get('expected_status') or 200)
        case.assert_json_path = request.POST.get('assert_json_path', '')
        case.assert_equals = request.POST.get('assert_equals', '')
        case.timeout = int(request.POST.get('timeout') or 10)
        case.enabled = request.POST.get('enabled') == 'on'
        if case.name and case.url:
            case.save()
            return redirect('api_test:index')
        error = '用例名称和请求地址为必填项'
    else:
        error = None
    return render(request, 'api_test/case_form.html', {'case': case, 'error': error})


def case_delete(request, pk):
    get_object_or_404(ApiCase, pk=pk).delete()
    return redirect('api_test:index')


@require_POST
def run_case(request, pk):
    case = get_object_or_404(ApiCase, pk=pk)
    run = execute_case(case)
    run.save()
    return JsonResponse({
        'result': run.result,
        'status_code': run.status_code,
        'duration_ms': run.duration_ms,
        'message': run.message,
        'response': run.response_body[:2000],
    })


@require_POST
def run_all(request):
    cases = ApiCase.objects.filter(enabled=True)
    results = []
    for case in cases:
        run = execute_case(case)
        run.save()
        results.append({
            'case': case.name,
            'result': run.result,
            'status_code': run.status_code,
            'duration_ms': run.duration_ms,
        })
    passed = sum(1 for r in results if r['result'] == 'pass')
    return JsonResponse({'total': len(results), 'passed': passed, 'results': results})


def export_report(request):
    """Export all runs as a JSON report (Allure-compatible raw data)."""
    runs = ApiRun.objects.select_related('case').all()
    data = [{
        'case': r.case.name,
        'method': r.case.method,
        'url': r.case.url,
        'status': r.result,
        'status_code': r.status_code,
        'duration_ms': r.duration_ms,
        'message': r.message,
        'run_at': r.run_at.isoformat(),
    } for r in runs]
    response = JsonResponse(data, safe=False, json_dumps_params={'ensure_ascii': False, 'indent': 2})
    response['Content-Disposition'] = 'attachment; filename="api_test_report.json"'
    return response
