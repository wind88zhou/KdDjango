import json

from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt

from .services import collect_report


def index(request):
    days = int(request.GET.get('days', 14) or 14)
    days = min(max(days, 7), 90)
    report = collect_report(days)
    return render(request, 'reports/index.html', {
        'report': report,
        'days': days,
        'trend_json': json.dumps(report['trend'], ensure_ascii=False),
    })


def export_json(request):
    report = collect_report(90)
    response = JsonResponse(report, json_dumps_params={'ensure_ascii': False, 'indent': 2})
    response['Content-Disposition'] = 'attachment; filename="testdev-report.json"'
    return response


def export_html(request):
    report = collect_report(90)
    response = render(request, 'reports/report_export.html', {'report': report})
    response['Content-Disposition'] = 'attachment; filename="testdev-report.html"'
    return response
