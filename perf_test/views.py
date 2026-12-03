from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .engine import generate_locust_script, run_load_test
from .models import PerfRun, PerfTask


def index(request):
    return render(request, 'perf_test/index.html', {
        'tasks': PerfTask.objects.all(),
        'runs': PerfRun.objects.select_related('perf_task')[:20],
    })


def task_form(request, pk=None):
    task = get_object_or_404(PerfTask, pk=pk) if pk else PerfTask()
    if request.method == 'POST':
        task.name = request.POST.get('name', '').strip()
        task.url = request.POST.get('url', '').strip()
        task.method = request.POST.get('method', 'GET')
        task.body = request.POST.get('body', '')
        task.headers = request.POST.get('headers') or '{}'
        task.concurrency = int(request.POST.get('concurrency') or 10)
        task.duration = int(request.POST.get('duration') or 10)
        if task.name and task.url:
            task.save()
            return redirect('perf_test:index')
        error = '任务名称和压测地址为必填项'
    else:
        error = None
    return render(request, 'perf_test/task_form.html', {'task': task, 'error': error})


def task_delete(request, pk):
    get_object_or_404(PerfTask, pk=pk).delete()
    return redirect('perf_test:index')


@require_POST
def run_task(request, pk):
    task = get_object_or_404(PerfTask, pk=pk)
    metrics = run_load_test(task)
    run = PerfRun.objects.create(perf_task=task, **metrics)
    return JsonResponse({
        'id': run.id,
        'total_requests': run.total_requests,
        'success_requests': run.success_requests,
        'failed_requests': run.failed_requests,
        'avg_ms': run.avg_ms,
        'p95_ms': run.p95_ms,
        'tps': run.tps,
        'duration': run.duration,
    })


def locust_script(request, pk):
    task = get_object_or_404(PerfTask, pk=pk)
    response = HttpResponse(generate_locust_script(task), content_type='text/plain; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="locustfile_{}.py"'.format(pk)
    return response
