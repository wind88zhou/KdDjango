"""Generate Allure2-compatible results and a self-contained HTML report.

Each execution record from the six testing modules is converted into an
Allure ``*-result.json`` file. A summary JSON and a standalone HTML report
are written alongside, so the results can be consumed either by the Allure
CLI (``allure serve <dir>``) or viewed directly in a browser.
"""
import html
import json
import os
import shutil
import time
import uuid
from pathlib import Path

from django.conf import settings

STATUS_MAP = {
    'pass': 'passed',
    'fail': 'failed',
    'error': 'broken',
    'not_run': 'skipped',
    'block': 'skipped',
}


def _labels(suite, feature, module, severity='normal'):
    return [
        {'name': 'suite', 'value': suite},
        {'name': 'feature', 'value': feature},
        {'name': 'submodule', 'value': module},
        {'name': 'severity', 'value': severity},
        {'name': 'language', 'value': 'zh'},
        {'name': 'framework', 'value': 'TestDev Platform'},
    ]


def _result(name, status, suite, feature, module, start_ms, duration_ms,
            description='', steps=None, status_message=''):
    rid = uuid.uuid4().hex
    status = STATUS_MAP.get(status, status)
    result = {
        'uuid': rid,
        'historyId': uuid.uuid5(uuid.NAMESPACE_URL, name + module).hex,
        'testCaseId': uuid.uuid5(uuid.NAMESPACE_URL, name).hex,
        'fullName': '{}.{}.{}'.format(suite, feature, name),
        'name': name,
        'status': status,
        'stage': 'finished',
        'start': int(start_ms),
        'stop': int(start_ms + duration_ms),
        'description': description,
        'labels': _labels(suite, feature, module),
        'links': [],
        'steps': steps or [],
        'attachments': [],
    }
    if status_message:
        result['statusDetails'] = {'message': status_message, 'trace': status_message}
    return result


def collect_results():
    """Convert all module execution records into Allure result dicts."""
    from api_test.models import ApiRun
    from ui_test.models import UiRun
    from perf_test.models import PerfRun
    from case_mgmt.models import TestCase
    from ai_test.models import EvalResult
    from data_label.models import LabelRecord

    results = []

    for run in ApiRun.objects.select_related('case').all():
        start = run.run_at.timestamp() * 1000 if run.run_at else time.time() * 1000
        results.append(_result(
            name=run.case.name, status=run.result,
            suite='接口测试', feature=run.case.method + ' 接口用例', module='api_test',
            start_ms=start, duration_ms=run.duration_ms,
            description='{} {}'.format(run.case.method, run.case.url),
            steps=[{'name': '发送 {} 请求'.format(run.case.method), 'status': STATUS_MAP.get(run.result, 'passed'),
                    'stage': 'finished', 'start': int(start), 'stop': int(start + run.duration_ms)}],
            status_message=run.message,
        ))

    for run in UiRun.objects.select_related('case').all():
        start = run.run_at.timestamp() * 1000 if run.run_at else time.time() * 1000
        steps = []
        for line in (run.log or '').splitlines()[:50]:
            steps.append({'name': line.strip()[:200], 'status': 'passed',
                          'stage': 'finished', 'start': int(start), 'stop': int(start)})
        results.append(_result(
            name=run.case.name, status=run.result,
            suite='UI 自动化', feature='{} 浏览器用例'.format(run.case.browser), module='ui_test',
            start_ms=start, duration_ms=run.duration_ms,
            description='起始 URL: {}'.format(run.case.url), steps=steps,
            status_message=(run.log or '')[-500:],
        ))

    for run in PerfRun.objects.select_related('perf_task').all():
        start = run.started_at.timestamp() * 1000 if run.started_at else time.time() * 1000
        duration = (run.duration or 0) * 1000
        status = 'pass' if not run.error and run.failed_requests == 0 else 'fail'
        results.append(_result(
            name=run.perf_task.name, status=status,
            suite='性能测试', feature='并发压测', module='perf_test',
            start_ms=start, duration_ms=duration,
            description='总请求 {} / 成功 {} / 失败 {} / TPS {} / P95 {}ms'.format(
                run.total_requests, run.success_requests, run.failed_requests, run.tps, run.p95_ms),
            status_message=run.error,
        ))

    for case in TestCase.objects.all():
        start = case.created_at.timestamp() * 1000 if case.created_at else time.time() * 1000
        results.append(_result(
            name=case.title, status=case.status,
            suite='用例管理', feature=case.module or '未分类', module='case_mgmt',
            start_ms=start, duration_ms=0,
            description='优先级: {}\n步骤: {}\n预期: {}'.format(
                case.get_priority_display(), case.steps, case.expected),
            status_message=case.actual,
        ))

    for result in EvalResult.objects.select_related('case', 'run').all():
        start = result.run.created_at.timestamp() * 1000 if result.run.created_at else time.time() * 1000
        results.append(_result(
            name=result.case.prompt[:120], status=result.result,
            suite='AI 测试', feature=result.run.name or '模型评测', module='ai_test',
            start_ms=start, duration_ms=0,
            description='期望: {}\n输出: {}\n相似度: {:.3f}'.format(
                result.case.expected, result.output[:500], result.score),
            status_message=result.message,
        ))

    for record in LabelRecord.objects.select_related('item').all():
        gold = record.item.gold_label
        status = 'not_run'
        if gold:
            status = 'pass' if record.label == gold else 'fail'
        start = record.created_at.timestamp() * 1000 if record.created_at else time.time() * 1000
        results.append(_result(
            name='标注: {}'.format(record.item.content[:80]), status=status,
            suite='AI 数据标注', feature=record.item.task.name, module='data_label',
            start_ms=start, duration_ms=0,
            description='标注结果: {}\n标准答案: {}'.format(record.label, gold or '未提供'),
        ))

    return results


def write_results(results, report_id):
    """Write result JSON files into a per-report directory and return its path."""
    base = Path(settings.BASE_DIR) / 'allure_results' / str(report_id)
    base.mkdir(parents=True, exist_ok=True)
    for item in results:
        path = base / '{}-result.json'.format(item['uuid'])
        path.write_text(json.dumps(item, ensure_ascii=False, indent=2), encoding='utf-8')
    summary = base / 'summary.json'
    summary.write_text(json.dumps({
        'total': len(results),
        'passed': sum(1 for r in results if r['status'] == 'passed'),
        'failed': sum(1 for r in results if r['status'] == 'failed'),
        'broken': sum(1 for r in results if r['status'] == 'broken'),
        'skipped': sum(1 for r in results if r['status'] == 'skipped'),
    }, ensure_ascii=False), encoding='utf-8')
    return base


def try_native_report(results_dir):
    """Generate native Allure HTML if the CLI is available; return the path."""
    binary = shutil.which('allure')
    if not binary:
        return None
    import subprocess
    out_dir = results_dir.parent / 'native_html'
    try:
        subprocess.run([binary, 'generate', '--clean', '-o', str(out_dir), str(results_dir)],
                       check=True, timeout=180, capture_output=True)
        return out_dir / 'index.html'
    except (subprocess.SubprocessError, OSError):
        return None


def render_standalone_html(results, name):
    """Build a self-contained Allure-style HTML report (no external deps)."""
    counts = {k: sum(1 for r in results if r['status'] == k)
              for k in ('passed', 'failed', 'broken', 'skipped')}
    total = len(results)
    rate = round(counts['passed'] * 100.0 / total, 1) if total else 0.0
    rows = []
    for r in results:
        status = r['status']
        badge = {'passed': '#16a34a', 'failed': '#dc2626',
                 'broken': '#d97706', 'skipped': '#64748b'}.get(status, '#64748b')
        label = {'passed': '通过', 'failed': '失败', 'broken': '异常', 'skipped': '跳过'}.get(status, status)
        steps = ''.join('<li>{}</li>'.format(html.escape(s['name'])) for s in r.get('steps', [])[:10])
        detail = html.escape(r.get('description', '') or '')
        detail_msg = html.escape((r.get('statusDetails') or {}).get('message', ''))
        rows.append(
            '<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td>'
            '<td><span style="background:{};color:#fff;padding:2px 8px;border-radius:10px;font-size:12px">{}</span></td>'
            '<td><small>{}<br>{}</small><details><summary>详情</summary><div>{}<ol>{}</ol></div></details></td></tr>'.format(
                html.escape(r['fullName']), html.escape(r['name']),
                html.escape([l['value'] for l in r['labels'] if l['name'] == 'suite'][0] if r['labels'] else ''),
                html.escape([l['value'] for l in r['labels'] if l['name'] == 'submodule'][0] if r['labels'] else ''),
                int((r['stop'] - r['start'])), badge, label,
                html.escape(time.strftime('%Y-%m-%d %H:%M', time.localtime(r['start'] / 1000))),
                detail_msg[:160], detail[:500], steps)
        )
    return '''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>{name} - Allure Report</title>
<style>
body{{font-family:-apple-system,"Microsoft YaHei",sans-serif;margin:0;background:#f5f7fb;color:#0f172a}}
header{{background:#1e293b;color:#fff;padding:24px 40px}} h1{{margin:0;font-size:24px}}
.meta{{color:#cbd5e1;font-size:13px;margin-top:6px}}
.stats{{display:flex;gap:16px;padding:24px 40px}}
.box{{background:#fff;border-radius:10px;padding:16px 24px;box-shadow:0 1px 3px rgba(15,23,42,.08);min-width:120px}}
.box b{{display:block;font-size:28px}} .box span{{font-size:12px;color:#64748b}}
.content{{padding:0 40px 40px}} table{{width:100%;border-collapse:collapse;background:#fff;font-size:13px;box-shadow:0 1px 3px rgba(15,23,42,.08)}}
th,td{{border-bottom:1px solid #eef2f7;padding:10px 12px;text-align:left;vertical-align:top}} th{{background:#f8fafc}}
details{{margin-top:4px}} summary{{cursor:pointer;color:#2563eb;font-size:12px}}
</style></head><body>
<header><h1>{name}</h1><div class="meta">Allure2 兼容报告 · 生成于 {generated}</div></header>
<div class="stats">
<div class="box"><b>{total}</b><span>结果总数</span></div>
<div class="box"><b style="color:#16a34a">{passed}</b><span>通过</span></div>
<div class="box"><b style="color:#dc2626">{failed}</b><span>失败</span></div>
<div class="box"><b style="color:#d97706">{broken}</b><span>异常</span></div>
<div class="box"><b style="color:#64748b">{skipped}</b><span>跳过</span></div>
<div class="box"><b>{rate}%</b><span>通过率</span></div>
</div>
<div class="content"><table><thead><tr><th>全名</th><th>名称</th><th>套件</th><th>模块</th><th>耗时(ms)</th><th>状态</th><th>详情</th></tr></thead>
<tbody>{rows}</tbody></table></div></body></html>'''.format(
        name=html.escape(name), generated=time.strftime('%Y-%m-%d %H:%M:%S'),
        total=total, passed=counts['passed'], failed=counts['failed'],
        broken=counts['broken'], skipped=counts['skipped'], rate=rate, rows=''.join(rows))
