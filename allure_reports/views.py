import io
import json
import shutil
import zipfile
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import engine
from .models import AllureReport


def index(request):
    return render(request, 'allure_reports/index.html', {
        'reports': AllureReport.objects.all(),
        'has_cli': shutil.which('allure') is not None,
    })


@require_POST
def generate(request):
    name = (request.POST.get('name') or 'Allure 测试报告').strip()
    results = engine.collect_results()
    report = AllureReport(name=name, total=len(results))
    report.save()  # obtain id for directory naming

    results_dir = engine.write_results(results, report.id)
    html_path = results_dir / 'report.html'
    html_path.write_text(engine.render_standalone_html(results, name), encoding='utf-8')

    native = engine.try_native_report(results_dir)
    report.passed = sum(1 for r in results if r['status'] == 'passed')
    report.failed = sum(1 for r in results if r['status'] == 'failed')
    report.broken = sum(1 for r in results if r['status'] == 'broken')
    report.skipped = sum(1 for r in results if r['status'] == 'skipped')
    report.results_dir = str(results_dir.relative_to(settings.BASE_DIR))
    report.html_file = str(html_path.relative_to(settings.BASE_DIR))
    report.native_generated = native is not None
    report.note = ('已生成原生 Allure HTML' if native else
                   '未检测到 allure CLI，已生成自包含 HTML；可用 allure serve 打开 results 目录')
    report.save()
    return redirect('allure_reports:detail', pk=report.id)


def detail(request, pk):
    report = get_object_or_404(AllureReport, pk=pk)
    return render(request, 'allure_reports/detail.html', {'report': report})


def view_html(request, pk):
    report = get_object_or_404(AllureReport, pk=pk)
    path = Path(settings.BASE_DIR) / report.html_file
    if not path.exists():
        return HttpResponse('报告文件不存在', status=404)
    return FileResponse(path.open('rb'), content_type='text/html; charset=utf-8')


def download_results(request, pk):
    report = get_object_or_404(AllureReport, pk=pk)
    results_dir = Path(settings.BASE_DIR) / report.results_dir
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
        for file in results_dir.glob('*.json'):
            zf.write(file, arcname=file.name)
    buffer.seek(0)
    response = HttpResponse(buffer.getvalue(), content_type='application/zip')
    response['Content-Disposition'] = 'attachment; filename="allure-results-{}.zip"'.format(report.id)
    return response


def download_html(request, pk):
    report = get_object_or_404(AllureReport, pk=pk)
    path = Path(settings.BASE_DIR) / report.html_file
    if not path.exists():
        return HttpResponse('报告文件不存在', status=404)
    response = FileResponse(path.open('rb'), content_type='text/html; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="allure-report-{}.html"'.format(report.id)
    return response


@require_POST
def delete(request, pk):
    report = get_object_or_404(AllureReport, pk=pk)
    if report.results_dir:
        shutil.rmtree(Path(settings.BASE_DIR) / report.results_dir, ignore_errors=True)
    report.delete()
    return redirect('allure_reports:index')
