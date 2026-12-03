from django.db import connection
from django.shortcuts import render


def dashboard(request):
    """Platform home: aggregate counts from all six testing modules."""
    stats = {}
    module_tables = {
        'api_case': 'api_test_apicase',
        'ui_case': 'ui_test_uicase',
        'perf_task': 'perf_test_perftask',
        'test_case': 'case_mgmt_testcase',
        'ai_eval_case': 'ai_test_aievalcase',
        'label_task': 'data_label_labeltask',
    }
    with connection.cursor() as cursor:
        for key, table in module_tables.items():
            try:
                cursor.execute('SELECT COUNT(*) FROM {}'.format(table))
                stats[key] = cursor.fetchone()[0]
            except Exception:
                stats[key] = 0

    modules = [
        {'name': '接口测试', 'url': '/api-test/', 'icon': 'api', 'desc': 'HTTP 用例、断言校验、批量执行与报告', 'count': stats['api_case']},
        {'name': 'UI 自动化', 'url': '/ui-test/', 'icon': 'ui', 'desc': 'Playwright 步骤编排、脚本录制与执行', 'count': stats['ui_case']},
        {'name': '性能测试', 'url': '/perf-test/', 'icon': 'perf', 'desc': '并发压测任务、TPS/响应时间指标采集', 'count': stats['perf_task']},
        {'name': '用例与报告', 'url': '/case/', 'icon': 'case', 'desc': '用例库、测试计划、执行记录与看板', 'count': stats['test_case']},
        {'name': 'AI 测试', 'url': '/ai-test/', 'icon': 'ai', 'desc': '评测集、模型输出校验与质量评分', 'count': stats['ai_eval_case']},
        {'name': 'AI 数据标注', 'url': '/label/', 'icon': 'label', 'desc': '标注任务、数据分发与结果导出', 'count': stats['label_task']},
    ]
    return render(request, 'dashboard.html', {'modules': modules, 'total': sum(stats.values())})
