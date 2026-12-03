import json

from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .engine import execute_case, generate_script
from .models import UiCase, UiRun


def index(request):
    return render(request, 'ui_test/index.html', {
        'cases': UiCase.objects.all(),
        'runs': UiRun.objects.select_related('case')[:30],
    })


def case_form(request, pk=None):
    case = get_object_or_404(UiCase, pk=pk) if pk else UiCase()
    error = None
    if request.method == 'POST':
        case.name = request.POST.get('name', '').strip()
        case.url = request.POST.get('url', '').strip()
        case.steps = request.POST.get('steps') or '[]'
        case.browser = request.POST.get('browser', 'chromium')
        case.headless = request.POST.get('headless') == 'on'
        case.enabled = request.POST.get('enabled') == 'on'
        try:
            json.loads(case.steps)
        except ValueError:
            error = '步骤不是合法的 JSON'
        if case.name and case.url and not error:
            case.save()
            return redirect('ui_test:index')
    return render(request, 'ui_test/case_form.html', {'case': case, 'error': error})


def case_delete(request, pk):
    get_object_or_404(UiCase, pk=pk).delete()
    return redirect('ui_test:index')


@require_POST
def run_case(request, pk):
    case = get_object_or_404(UiCase, pk=pk)
    result, duration, log, screenshot = execute_case(case)
    run = UiRun.objects.create(case=case, result=result, duration_ms=duration,
                               log=log, screenshot=screenshot)
    return JsonResponse({'result': result, 'duration_ms': duration, 'log': log})


def download_script(request, pk):
    case = get_object_or_404(UiCase, pk=pk)
    response = HttpResponse(generate_script(case), content_type='text/plain; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="ui_case_{}.py"'.format(pk)
    return response
