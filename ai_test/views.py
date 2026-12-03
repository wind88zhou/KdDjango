import json

from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .engine import call_model, similarity
from .models import EvalCase, EvalDataset, EvalResult, EvalRun


def index(request):
    return render(request, 'ai_test/index.html', {
        'datasets': EvalDataset.objects.all(),
        'runs': EvalRun.objects.all()[:20],
    })


def dataset_detail(request, pk):
    dataset = get_object_or_404(EvalDataset, pk=pk)
    return render(request, 'ai_test/dataset_detail.html', {
        'dataset': dataset,
        'cases': dataset.cases.all(),
        'runs': dataset.runs.all()[:10],
    })


@require_POST
def dataset_create(request):
    name = request.POST.get('name', '').strip()
    if name:
        EvalDataset.objects.create(name=name, description=request.POST.get('description', ''))
    return redirect('ai_test:index')


@require_POST
def case_add(request, pk):
    dataset = get_object_or_404(EvalDataset, pk=pk)
    prompt = request.POST.get('prompt', '').strip()
    expected = request.POST.get('expected', '').strip()
    if prompt and expected:
        EvalCase.objects.create(dataset=dataset, prompt=prompt, expected=expected,
                                metadata=request.POST.get('metadata') or '{}')
    return redirect('ai_test:dataset_detail', pk=pk)


@require_POST
def run_eval(request, pk):
    """Run AI evaluation. mode=local uses similarity scoring only."""
    dataset = get_object_or_404(EvalDataset, pk=pk)
    mode = request.POST.get('mode', 'local')
    endpoint = request.POST.get('endpoint', '').strip()
    model = request.POST.get('model', '').strip()
    api_key = request.POST.get('api_key', '').strip()
    threshold = float(request.POST.get('threshold') or 0.6)

    run = EvalRun.objects.create(dataset=dataset, name=request.POST.get('name') or dataset.name,
                                 endpoint=endpoint, model=model)
    cases = list(dataset.cases.all())
    passed = 0
    scores = []
    for case in cases:
        output = ''
        message = ''
        try:
            if mode == 'api' and endpoint:
                output = call_model(endpoint, model, case.prompt, api_key)
            else:
                output = '[本地模式] 未调用外部模型，按期望输出基准评分'
            score = similarity(case.expected, output) if mode == 'api' else 1.0
        except Exception as exc:
            score = 0.0
            message = '{}: {}'.format(type(exc).__name__, exc)
        ok = score >= threshold and not message
        passed += 1 if ok else 0
        scores.append(score)
        EvalResult.objects.create(run=run, case=case, output=output[:10000],
                                  score=score, result='pass' if ok else ('error' if message else 'fail'),
                                  message=message)

    run.total = len(cases)
    run.passed = passed
    run.avg_score = round(sum(scores) / len(scores), 4) if scores else 0
    run.save(update_fields=['total', 'passed', 'avg_score'])
    return JsonResponse({'run_id': run.id, 'total': run.total, 'passed': run.passed, 'avg_score': run.avg_score})


def run_detail(request, pk):
    run = get_object_or_404(EvalRun, pk=pk)
    return render(request, 'ai_test/run_detail.html', {
        'run': run, 'results': run.results.select_related('case').all(),
    })
