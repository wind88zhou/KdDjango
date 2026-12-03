import json

from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import TestCase, TestPlan, TestReport


def dashboard(request):
    by_status = dict(TestCase.objects.values_list('status').annotate(n=Count('id')))
    by_priority = dict(TestCase.objects.values_list('priority').annotate(n=Count('id')))
    return render(request, 'case_mgmt/dashboard.html', {
        'plans': TestPlan.objects.all(),
        'reports': TestReport.objects.all()[:20],
        'by_status': by_status,
        'by_priority': by_priority,
        'total': TestCase.objects.count(),
    })


def case_list(request):
    return render(request, 'case_mgmt/case_list.html', {
        'cases': TestCase.objects.select_related('plan').all(),
        'plans': TestPlan.objects.all(),
    })


def case_form(request, pk=None):
    case = get_object_or_404(TestCase, pk=pk) if pk else TestCase()
    if request.method == 'POST':
        case.title = request.POST.get('title', '').strip()
        case.module = request.POST.get('module', '')
        case.precondition = request.POST.get('precondition', '')
        case.steps = request.POST.get('steps', '')
        case.expected = request.POST.get('expected', '')
        case.priority = request.POST.get('priority', 'medium')
        case.status = request.POST.get('status', 'not_run')
        case.actual = request.POST.get('actual', '')
        plan_id = request.POST.get('plan') or None
        case.plan_id = int(plan_id) if plan_id else None
        if case.title:
            case.save()
            return redirect('case_mgmt:case_list')
        error = '用例标题不能为空'
    else:
        error = None
    return render(request, 'case_mgmt/case_form.html', {
        'case': case, 'error': error, 'plans': TestPlan.objects.all(),
    })


def case_delete(request, pk):
    get_object_or_404(TestCase, pk=pk).delete()
    return redirect('case_mgmt:case_list')


@require_POST
def case_status(request, pk):
    case = get_object_or_404(TestCase, pk=pk)
    case.status = request.POST.get('status', case.status)
    case.actual = request.POST.get('actual', case.actual)
    case.save(update_fields=['status', 'actual'])
    return JsonResponse({'ok': True, 'status': case.status})


@require_POST
def plan_create(request):
    name = request.POST.get('name', '').strip()
    if name:
        TestPlan.objects.create(name=name, description=request.POST.get('description', ''),
                                owner=request.POST.get('owner', ''))
    return redirect('case_mgmt:dashboard')


@require_POST
def generate_report(request):
    """Aggregate current case statuses into a snapshot report."""
    cases = list(TestCase.objects.values('title', 'module', 'status', 'priority'))
    passed = sum(1 for c in cases if c['status'] == 'pass')
    failed = sum(1 for c in cases if c['status'] == 'fail')
    blocked = sum(1 for c in cases if c['status'] == 'block')
    report = TestReport.objects.create(
        name=request.POST.get('name') or '测试报告',
        total=len(cases), passed=passed, failed=failed, blocked=blocked,
        content=json.dumps(cases, ensure_ascii=False),
    )
    return redirect('case_mgmt:dashboard')
