import json

from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import LabelItem, LabelRecord, LabelTask


def index(request):
    return render(request, 'data_label/index.html', {'tasks': LabelTask.objects.all()})


@require_POST
def task_create(request):
    name = request.POST.get('name', '').strip()
    if name:
        LabelTask.objects.create(name=name, description=request.POST.get('description', ''),
                                 label_schema=request.POST.get('label_schema') or '[]')
    return redirect('data_label:index')


def task_detail(request, pk):
    task = get_object_or_404(LabelTask, pk=pk)
    items = task.items.all()
    labeled = items.filter(status='labeled').count()
    return render(request, 'data_label/task_detail.html', {
        'task': task, 'items': items[:100], 'total': items.count(), 'labeled': labeled,
    })


@require_POST
def import_items(request, pk):
    task = get_object_or_404(LabelTask, pk=pk)
    lines = (request.POST.get('content') or '').splitlines()
    created = 0
    for line in lines:
        line = line.strip()
        if not line:
            continue
        parts = line.split('\t', 1)
        LabelItem.objects.create(task=task, content=parts[0],
                                 gold_label=parts[1] if len(parts) > 1 else '')
        created += 1
    return JsonResponse({'created': created})


@require_POST
def submit_label(request, item_pk):
    item = get_object_or_404(LabelItem, pk=item_pk)
    label = request.POST.get('label', '').strip()
    if not label:
        return JsonResponse({'ok': False, 'error': '标签不能为空'})
    LabelRecord.objects.create(item=item, label=label,
                               annotator=request.POST.get('annotator', ''),
                               note=request.POST.get('note', ''))
    item.status = 'labeled'
    item.save(update_fields=['status'])
    return JsonResponse({'ok': True, 'label': label})


def export_data(request, pk):
    task = get_object_or_404(LabelTask, pk=pk)
    rows = []
    for item in task.items.select_related('task').all():
        for record in item.records.all():
            rows.append({
                'task': task.name,
                'content': item.content,
                'gold_label': item.gold_label,
                'label': record.label,
                'annotator': record.annotator,
                'note': record.note,
                'created_at': record.created_at.isoformat(),
            })
    response = HttpResponse(
        json.dumps(rows, ensure_ascii=False, indent=2),
        content_type='application/json; charset=utf-8',
    )
    response['Content-Disposition'] = 'attachment; filename="label_export_{}.json"'.format(pk)
    return response
