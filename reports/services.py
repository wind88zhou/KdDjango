"""Cross-module aggregation for the unified test report center.

All queries are defensive: a module that has not produced data yet simply
contributes zero counts instead of breaking the whole dashboard.
"""
from datetime import date, timedelta

from django.db.models import Avg, Sum
from django.utils import timezone


def _rate(passed, total):
    return round(passed * 100.0 / total, 1) if total else 0.0


def _day_counts(model, date_field, day, result_field='result', pass_value='pass'):
    """Return (passed, failed) for one model on one calendar day."""
    qs = model.objects.filter(**{'{}__date'.format(date_field): day})
    passed = qs.filter(**{result_field: pass_value}).count()
    failed = qs.exclude(**{result_field: pass_value}).count()
    return passed, failed


def collect_report(days=14):
    """Build a single report dictionary consumed by the view and exports."""
    from api_test.models import ApiRun
    from ui_test.models import UiRun
    from perf_test.models import PerfRun
    from case_mgmt.models import TestCase, TestReport
    from ai_test.models import EvalRun, EvalResult
    from data_label.models import LabelItem, LabelRecord

    modules = []

    # Interface automation
    api_total = ApiRun.objects.count()
    api_pass = ApiRun.objects.filter(result='pass').count()
    api_avg = ApiRun.objects.aggregate(v=Avg('duration_ms'))['v'] or 0
    modules.append({
        'key': 'api', 'name': '接口测试', 'total': api_total,
        'passed': api_pass, 'failed': api_total - api_pass,
        'rate': _rate(api_pass, api_total), 'extra': '平均耗时 {} ms'.format(int(api_avg)),
    })

    # UI automation
    ui_total = UiRun.objects.count()
    ui_pass = UiRun.objects.filter(result='pass').count()
    ui_avg = UiRun.objects.aggregate(v=Avg('duration_ms'))['v'] or 0
    modules.append({
        'key': 'ui', 'name': 'UI 自动化', 'total': ui_total,
        'passed': ui_pass, 'failed': ui_total - ui_pass,
        'rate': _rate(ui_pass, ui_total), 'extra': '平均耗时 {} ms'.format(int(ui_avg)),
    })

    # Performance testing: success ratio across all recorded requests
    perf_agg = PerfRun.objects.aggregate(
        total=Sum('total_requests'), success=Sum('success_requests'),
        tps=Avg('tps'), p95=Avg('p95_ms'))
    perf_total = perf_agg['total'] or 0
    perf_success = perf_agg['success'] or 0
    modules.append({
        'key': 'perf', 'name': '性能测试', 'total': perf_total,
        'passed': perf_success, 'failed': perf_total - perf_success,
        'rate': _rate(perf_success, perf_total),
        'extra': '平均 TPS {} / P95 {} ms'.format(
            round(perf_agg['tps'] or 0, 1), round(perf_agg['p95'] or 0, 1)),
    })

    # Manual cases (only executed ones count toward pass rate)
    executed = TestCase.objects.exclude(status='not_run').count()
    case_pass = TestCase.objects.filter(status='pass').count()
    all_cases = TestCase.objects.count()
    modules.append({
        'key': 'case', 'name': '用例管理', 'total': executed,
        'passed': case_pass, 'failed': executed - case_pass,
        'rate': _rate(case_pass, executed),
        'extra': '用例库共 {} 条 / 报告 {} 份'.format(all_cases, TestReport.objects.count()),
    })

    # AI evaluation results
    ai_total = EvalResult.objects.count()
    ai_pass = EvalResult.objects.filter(result='pass').count()
    ai_score = EvalRun.objects.aggregate(v=Avg('avg_score'))['v'] or 0
    modules.append({
        'key': 'ai', 'name': 'AI 测试', 'total': ai_total,
        'passed': ai_pass, 'failed': ai_total - ai_pass,
        'rate': _rate(ai_pass, ai_total), 'extra': '平均相似度 {:.3f}'.format(ai_score),
    })

    # Data labelling: accuracy against gold labels where available
    label_records = LabelRecord.objects.select_related('item')
    correct = sum(1 for r in label_records
                  if r.item.gold_label and r.label == r.item.gold_label)
    graded = LabelRecord.objects.exclude(item__gold_label='').count()
    modules.append({
        'key': 'label', 'name': 'AI 数据标注', 'total': graded,
        'passed': correct, 'failed': graded - correct,
        'rate': _rate(correct, graded),
        'extra': '已标注 {} / 全部 {} 项'.format(
            LabelItem.objects.filter(status='labeled').count(), LabelItem.objects.count()),
    })

    overall_total = sum(m['total'] for m in modules)
    overall_passed = sum(m['passed'] for m in modules)
    overall = {
        'total': overall_total, 'passed': overall_passed,
        'failed': overall_total - overall_passed,
        'rate': _rate(overall_passed, overall_total),
    }

    # Daily trend over the requested window
    today = date.today()
    trend = []
    for offset in range(days - 1, -1, -1):
        day = today - timedelta(days=offset)
        a_pass, a_fail = _day_counts(ApiRun, 'run_at', day)
        u_pass, u_fail = _day_counts(UiRun, 'run_at', day)
        i_pass, i_fail = _day_counts(EvalResult, 'run__created_at', day)
        l_pass, l_fail = 0, 0
        for record in LabelRecord.objects.filter(created_at__date=day).select_related('item'):
            if record.item.gold_label:
                if record.label == record.item.gold_label:
                    l_pass += 1
                else:
                    l_fail += 1
        trend.append({
            'date': day.isoformat(),
            'passed': a_pass + u_pass + i_pass + l_pass,
            'failed': a_fail + u_fail + i_fail + l_fail,
        })

    # Recent execution feed across modules
    recent = []
    for run in ApiRun.objects.select_related('case')[:8]:
        recent.append({'module': '接口测试', 'name': run.case.name,
                       'result': run.result, 'at': run.run_at, 'duration': run.duration_ms})
    for run in UiRun.objects.select_related('case')[:8]:
        recent.append({'module': 'UI 自动化', 'name': run.case.name,
                       'result': run.result, 'at': run.run_at, 'duration': run.duration_ms})
    for run in PerfRun.objects.select_related('perf_task')[:5]:
        recent.append({
            'module': '性能测试', 'name': run.perf_task.name,
            'result': 'pass' if not run.error and run.failed_requests == 0 else 'fail',
            'at': run.started_at, 'duration': run.duration * 1000,
        })
    for run in EvalRun.objects.all()[:5]:
        recent.append({'module': 'AI 测试', 'name': run.name,
                       'result': 'pass' if run.passed == run.total else 'fail',
                       'at': run.created_at, 'duration': 0})
    recent.sort(key=lambda x: x['at'], reverse=True)
    recent = recent[:20]

    return {
        'generated_at': timezone.now().isoformat(timespec='seconds'),
        'window_days': days,
        'overall': overall,
        'modules': modules,
        'trend': trend,
        'recent': recent,
    }
