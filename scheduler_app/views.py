from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .engine import execute_schedule
from .models import Schedule, ScheduleLog


def index(request):
    return render(request, 'scheduler_app/index.html', {
        'schedules': Schedule.objects.all(),
        'logs': ScheduleLog.objects.select_related('schedule')[:30],
        'targets': {
            'api': [], 'ui': [], 'perf': [], 'ai': [],
        },
    })


def targets(request, task_type):
    from api_test.models import ApiCase
    from ui_test.models import UiCase
    from perf_test.models import PerfTask
    from ai_test.models import EvalDataset

    mapping = {
        'api': ApiCase.objects.filter(enabled=True).values_list('id', 'name'),
        'ui': UiCase.objects.filter(enabled=True).values_list('id', 'name'),
        'perf': PerfTask.objects.values_list('id', 'name'),
        'ai': EvalDataset.objects.values_list('id', 'name'),
    }
    items = [{'id': i, 'name': n} for i, n in mapping.get(task_type, [])]
    return JsonResponse({'ok': True, 'items': items})


@require_POST
def create(request):
    name = (request.POST.get('name') or '').strip()
    task_type = request.POST.get('task_type', 'api')
    try:
        target_id = int(request.POST.get('target_id') or 0)
    except ValueError:
        target_id = 0
    if not name or not target_id:
        return JsonResponse({'ok': False, 'error': '名称与目标不能为空'}, status=400)
    schedule = Schedule(
        name=name, task_type=task_type, target_id=target_id,
        mode=request.POST.get('mode', 'interval'),
        interval_seconds=max(10, int(request.POST.get('interval_seconds') or 300)),
        cron_expr=request.POST.get('cron_expr', ''),
        enabled=request.POST.get('enabled') == 'on',
    )
    schedule.next_run_at = schedule.compute_next_run()
    schedule.save()
    return JsonResponse({'ok': True, 'id': schedule.id,
                         'next_run_at': schedule.next_run_at.isoformat() if schedule.next_run_at else None})


@require_POST
def toggle(request, pk):
    schedule = get_object_or_404(Schedule, pk=pk)
    schedule.enabled = not schedule.enabled
    if schedule.enabled:
        schedule.next_run_at = schedule.compute_next_run()
        schedule.status = 'idle'
    schedule.save()
    return JsonResponse({'ok': True, 'enabled': schedule.enabled})


@require_POST
def run_now(request, pk):
    schedule = get_object_or_404(Schedule, pk=pk)
    status, message, duration_ms = execute_schedule(schedule)
    ScheduleLog.objects.create(schedule=schedule, status=status,
                               message=message, duration_ms=duration_ms)
    schedule.last_run_at = timezone.now()
    schedule.last_result = status
    schedule.status = 'idle' if status == 'pass' else 'error'
    schedule.next_run_at = schedule.compute_next_run()
    schedule.save()
    return JsonResponse({'ok': True, 'status': status, 'message': message,
                         'duration_ms': duration_ms})


@require_POST
def delete(request, pk):
    get_object_or_404(Schedule, pk=pk).delete()
    return redirect('scheduler_app:index')


def logs_json(request, pk):
    logs = ScheduleLog.objects.filter(schedule_id=pk).values(
        'id', 'started_at', 'status', 'message', 'duration_ms')
    return JsonResponse({'ok': True, 'items': list(logs[:50])})
